# AGENTS.md — Backend Service

> Backend-specific context for AI coding agents. See root [/AGENTS.md](../AGENTS.md) for project overview.

---

## Module Map

```
backend/
├── src/
│   ├── index.ts                  # ⭐ Express app entry point
│   ├── modules/                  # ⭐ Feature modules (controllers)
│   │   ├── contact/              # Contact form handling
│   │   ├── telemetry/            # ⭐ Telemetry persistence from engine
│   │   ├── login/                # Authentication (future)
│   │   └── engine/               # Engine trigger endpoint (future)
│   ├── shared/
│   │   └── db.ts                 # ⭐ Prisma client singleton
│   └── generated/
│       └── prisma/               # ⭐ Auto-generated Prisma client (DO NOT EDIT)
├── prisma/
│   └── schema.prisma             # ⭐ Database schema (introspected from Alembic)
├── package.json
├── tsconfig.json
└── Dockerfile
```

---

## Core Responsibilities

### 1. Telemetry Persistence
- Receives run data from engine via HTTP POST
- Persists to PostgreSQL (agent_runs, llm_traces, state_snapshots)
- Uses Prisma ORM for database operations

### 2. API Server
- Express.js REST API
- CORS enabled for frontend access
- JSON body parsing (50MB limit for large traces)

### 3. Contact Form (future public-facing feature)
- Handles `/api/contact` endpoint
- Email notifications (future)

### 4. Authentication (future)
- Login endpoint `/api/auth/login`
- JWT tokens (future)

---

## API Routes

### Telemetry Routes

#### POST `/api/telemetry/run`
**Purpose:** Persist engine run data to PostgreSQL

**Request Body:**
```typescript
{
  run_id: string;          // UUID
  thread_id: string;       // UUID
  start_time: string;      // ISO timestamp
  end_time: string;        // ISO timestamp
  status: "SUCCESS" | "FAILED" | "CRASHED" | "INTERRUPTED";
  total_tokens: number;
  metadata_info: object;   // JSON metadata
  traces: Array<{
    trace_id: string;
    timestamp: string;
    node_name: string;     // e.g., "crp_researcher"
    node_type: string;     // "planner" | "executor" | "aggregator"
    subskill: string | null;
    model: string;
    latency_ms: number;
    input_tokens: number;
    output_tokens: number;
    cached_tokens: number;
    checkpoint_id: string;
    messages: any[];       // LLM input messages
    response_data: object; // LLM output
  }>;
  snapshots: Array<{
    snapshot_id: string;
    timestamp: string;
    step_order: number;
    state_data: object;    // Full MainState
    checkpoint_id: string;
  }>;
}
```

**Response:**
```typescript
// Success (201)
{
  status: "success",
  run_id: string
}

// Error (500)
{
  error: "Failed to save run data",
  details: string
}
```

**Implementation:** [src/modules/telemetry/telemetry.controller.ts](src/modules/telemetry/telemetry.controller.ts)

**Key Logic:**
```typescript
// Nested writes (Prisma)
await prisma.agent_runs.create({
  data: {
    run_id,
    thread_id,
    start_time,
    end_time,
    status: status.toUpperCase(), // Normalize to enum
    total_tokens,
    metadata_info,
    llm_traces: {
      create: traces.map(t => ({...}))  // Nested insert
    },
    state_snapshots: {
      create: snapshots.map(s => ({...}))  // Nested insert
    }
  }
});
```

---

### Contact Routes

#### POST `/api/contact`
**Purpose:** Handle contact form submissions

**Request Body:**
```typescript
{
  name: string;
  email: string;
  message: string;
}
```

**Response:**
```typescript
{
  status: "success"
}
```

**Implementation:** [src/modules/contact/contact.controller.ts](src/modules/contact/contact.controller.ts)

---

### Health Check

#### GET `/health`
**Purpose:** Health check for Docker healthcheck

**Response:**
```typescript
{
  status: "ok"
}
```

---

## Database Models

### Schema Source of Truth
**IMPORTANT:** Alembic (in `/db`) owns the schema. Backend **introspects** it.

**Workflow:**
1. Create Alembic migration: `docker compose exec engine alembic -c /app/../db/alembic.ini revision --autogenerate -m "message"`
2. Apply migration: `docker compose exec engine alembic -c /app/../db/alembic.ini upgrade head`
3. Sync Prisma: `npx prisma db pull` (introspects schema)
4. Generate client: `npx prisma generate` (generates TypeScript types)

### Core Models (from schema.prisma)

**agent_runs** (Run metadata):
```prisma
model agent_runs {
  run_id        String           @id @db.Uuid
  thread_id     String?          @db.Uuid
  start_time    DateTime?        @db.Timestamptz(6)
  end_time      DateTime?        @db.Timestamptz(6)
  status        agent_runs_status? // Enum: SUCCESS, FAILED, CRASHED, INTERRUPTED
  total_tokens  Int?
  metadata_info Json?
  llm_traces    llm_traces[]     // One-to-many relation
  state_snapshots state_snapshots[] // One-to-many relation
}
```

**llm_traces** (Individual LLM calls):
```prisma
model llm_traces {
  trace_id       String      @id @db.Uuid
  run_id         String?     @db.Uuid
  checkpoint_id  String?
  timestamp      DateTime?   @db.Timestamptz(6)
  node_name      String?
  node_type      String?
  subskill       String?
  model          String?
  latency_ms     Int?
  input_tokens   Int?
  output_tokens  Int?
  cached_tokens  Int?
  messages       Json?       // Input messages array
  response_data  Json?       // Output data
  agent_runs     agent_runs? @relation(fields: [run_id], references: [run_id])
}
```

**state_snapshots** (Graph state at each step):
```prisma
model state_snapshots {
  snapshot_id   String      @id @db.Uuid
  run_id        String?     @db.Uuid
  step_order    Int?
  timestamp     DateTime?   @db.Timestamptz(6)
  state_data    Json?       // Full MainState
  checkpoint_id String?
  agent_runs    agent_runs? @relation(fields: [run_id], references: [run_id])
}
```

### Querying with Prisma

**Example queries:**

```typescript
// Get all runs
const runs = await prisma.agent_runs.findMany({
  orderBy: { start_time: 'desc' },
  take: 10
});

// Get run with traces and snapshots
const runWithDetails = await prisma.agent_runs.findUnique({
  where: { run_id: 'abc-123' },
  include: {
    llm_traces: true,
    state_snapshots: {
      orderBy: { step_order: 'asc' }
    }
  }
});

// Get average latency by node
const avgLatency = await prisma.llm_traces.groupBy({
  by: ['node_name'],
  _avg: { latency_ms: true }
});

// Filter by status
const failedRuns = await prisma.agent_runs.findMany({
  where: { status: 'FAILED' }
});
```

---

## Prisma Workflow

### Schema Management

**DO:**
- ✅ Always use Alembic for schema changes
- ✅ Run `prisma db pull` after Alembic migrations
- ✅ Run `prisma generate` after `db pull`
- ✅ Commit `schema.prisma` to git

**DON'T:**
- ❌ Never manually edit `schema.prisma`
- ❌ Never use `prisma migrate` (conflicts with Alembic)
- ❌ Never modify generated client in `src/generated/prisma/`

### Common Commands

```bash
# Sync schema from database (after Alembic migration)
npx prisma db pull

# Generate TypeScript client
npx prisma generate

# Open Prisma Studio (DB GUI)
npx prisma studio
# Opens at http://localhost:5555

# Validate schema
npx prisma validate

# Format schema.prisma
npx prisma format
```

---

## Adding a New Endpoint

### Step 1: Create Controller

**File:** `src/modules/my_feature/my_feature.controller.ts`

```typescript
import { Request, Response } from 'express';
import prisma from '../../shared/db';

export const handleMyFeature = async (req: Request, res: Response) => {
  try {
    const { field1, field2 } = req.body;

    // Validation
    if (!field1) {
      return res.status(400).json({ error: "Missing field1" });
    }

    // Business logic
    const result = await prisma.my_table.create({
      data: { field1, field2 }
    });

    res.status(201).json({ status: "success", data: result });

  } catch (error) {
    console.error("Error in my_feature:", error);
    res.status(500).json({
      error: "Failed to process request",
      details: String(error)
    });
  }
};
```

### Step 2: Add Route

**File:** `src/index.ts`

```typescript
import { handleMyFeature } from './modules/my_feature/my_feature.controller';

// ... existing code ...

app.post('/api/my_feature', handleMyFeature);
```

### Step 3: Test Endpoint

```bash
# Rebuild backend
docker compose up --build backend

# Test with curl
curl -X POST http://localhost:5001/api/my_feature \
  -H "Content-Type: application/json" \
  -d '{"field1": "value1", "field2": "value2"}'
```

---

## Common Tasks

### Task 1: Add New Database Table

```bash
# 1. Create Alembic migration (from project root)
docker compose exec engine alembic -c /app/../db/alembic.ini revision --autogenerate -m "add my_table"

# 2. Review migration file
cat db/versions/XXXX_add_my_table.py

# 3. Apply migration
docker compose exec engine alembic -c /app/../db/alembic.ini upgrade head

# 4. Sync Prisma (from backend directory)
cd backend
npx prisma db pull
npx prisma generate

# 5. Verify schema
cat prisma/schema.prisma | grep my_table
```

### Task 2: Query Run Data

**Get latest 10 runs:**
```typescript
const runs = await prisma.agent_runs.findMany({
  orderBy: { start_time: 'desc' },
  take: 10,
  select: {
    run_id: true,
    status: true,
    total_tokens: true,
    start_time: true
  }
});
```

**Get run with all traces:**
```typescript
const runWithTraces = await prisma.agent_runs.findUnique({
  where: { run_id: req.params.run_id },
  include: {
    llm_traces: {
      orderBy: { timestamp: 'asc' }
    }
  }
});
```

**Calculate total tokens across all runs:**
```typescript
const totalTokens = await prisma.agent_runs.aggregate({
  _sum: { total_tokens: true }
});
```

### Task 3: Add Middleware

**Example: Request logging middleware**

**File:** `src/middleware/logger.ts`

```typescript
import { Request, Response, NextFunction } from 'express';

export const requestLogger = (req: Request, res: Response, next: NextFunction) => {
  console.log(`${req.method} ${req.path} - ${new Date().toISOString()}`);
  next();
};
```

**File:** `src/index.ts`

```typescript
import { requestLogger } from './middleware/logger';

app.use(requestLogger); // Add before routes
```

### Task 4: Error Handling Middleware

**File:** `src/middleware/errorHandler.ts`

```typescript
import { Request, Response, NextFunction } from 'express';

export const errorHandler = (
  err: Error,
  req: Request,
  res: Response,
  next: NextFunction
) => {
  console.error("Unhandled error:", err);
  res.status(500).json({
    error: "Internal server error",
    message: err.message
  });
};
```

**File:** `src/index.ts`

```typescript
import { errorHandler } from './middleware/errorHandler';

// Add AFTER all routes
app.use(errorHandler);
```

---

## Testing

### Manual Testing with curl

```bash
# Health check
curl http://localhost:5001/health

# Telemetry (example payload)
curl -X POST http://localhost:5001/api/telemetry/run \
  -H "Content-Type: application/json" \
  -d '{
    "run_id": "test-123",
    "thread_id": "thread-123",
    "start_time": "2026-01-18T10:00:00Z",
    "end_time": "2026-01-18T10:05:00Z",
    "status": "SUCCESS",
    "total_tokens": 5000,
    "metadata_info": {"test": true},
    "traces": [],
    "snapshots": []
  }'

# Contact form
curl -X POST http://localhost:5001/api/contact \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test User",
    "email": "test@example.com",
    "message": "Test message"
  }'
```

### Unit Tests (Future)

**Example test structure:**

```typescript
// tests/telemetry.test.ts
import { describe, it, expect } from '@jest/globals';
import request from 'supertest';
import app from '../src/index';

describe('POST /api/telemetry/run', () => {
  it('should return 400 if run_id is missing', async () => {
    const response = await request(app)
      .post('/api/telemetry/run')
      .send({ thread_id: 'abc' });

    expect(response.status).toBe(400);
    expect(response.body.error).toBe("Missing run_id");
  });

  it('should save run data successfully', async () => {
    const payload = {
      run_id: 'test-123',
      thread_id: 'thread-123',
      // ... full payload
    };

    const response = await request(app)
      .post('/api/telemetry/run')
      .send(payload);

    expect(response.status).toBe(201);
    expect(response.body.status).toBe("success");
  });
});
```

---

## Environment Variables

### Required `.env` File

**Location:** `backend/.env`

```bash
# Database connection (required)
DATABASE_URL=postgresql://postgres:postgres@db:5432/drg

# Server port (optional, defaults to 5001)
PORT=5001

# CORS origin (optional, defaults to allow all)
CORS_ORIGIN=http://localhost:3000

# Node environment (optional)
NODE_ENV=development
```

### Accessing in Code

```typescript
// src/config.ts
export const config = {
  port: process.env.PORT || 5001,
  databaseUrl: process.env.DATABASE_URL,
  corsOrigin: process.env.CORS_ORIGIN || '*'
};
```

---

## Debugging

### VSCode Debug Configuration

**File:** `.vscode/launch.json`

```json
{
  "name": "Backend",
  "type": "node",
  "request": "attach",
  "port": 9229,
  "address": "localhost",
  "localRoot": "${workspaceFolder}/backend",
  "remoteRoot": "/app",
  "protocol": "inspector",
  "restart": true
}
```

**Usage:**
1. Start backend: `docker compose up backend`
2. VSCode: Run → Start Debugging → "Backend"
3. Set breakpoints in `src/` files
4. Make API request → breakpoint hits

### Common Breakpoint Locations

- `src/index.ts:24` - Telemetry endpoint entry
- `src/modules/telemetry/telemetry.controller.ts:5` - Telemetry handler
- `src/shared/db.ts` - Prisma client initialization

### View Logs

```bash
# Follow backend logs
docker compose logs -f backend

# Last 100 lines
docker compose logs --tail=100 backend

# Search for errors
docker compose logs backend | grep ERROR
```

---

## Performance Considerations

### Connection Pooling

Prisma automatically manages connection pooling.

**Default pool size:** 10 connections

**Override in DATABASE_URL:**
```bash
DATABASE_URL=postgresql://user:pass@db:5432/drg?connection_limit=20
```

### Large Payloads

Telemetry payloads can be large (50MB+) due to state snapshots.

**Current limit:** 50MB (set in `index.ts`)

```typescript
app.use(express.json({ limit: '50mb' }));
```

**If exceeded:**
- Increase limit: `{ limit: '100mb' }`
- Or compress payload (gzip) before sending

### Query Optimization

**Use `select` to fetch only needed fields:**

```typescript
// ❌ Fetches all fields (slow)
const runs = await prisma.agent_runs.findMany();

// ✅ Fetches only needed fields (fast)
const runs = await prisma.agent_runs.findMany({
  select: {
    run_id: true,
    status: true,
    total_tokens: true
  }
});
```

**Use `include` carefully:**

```typescript
// ❌ Fetches ALL traces (could be thousands)
const run = await prisma.agent_runs.findUnique({
  where: { run_id: 'abc' },
  include: { llm_traces: true }
});

// ✅ Limit traces with take
const run = await prisma.agent_runs.findUnique({
  where: { run_id: 'abc' },
  include: {
    llm_traces: {
      take: 10,
      orderBy: { timestamp: 'desc' }
    }
  }
});
```

---

## Conventions

### Naming

- **Files:** `camelCase.ts` (e.g., `telemetry.controller.ts`)
- **Functions:** `camelCase` (e.g., `handleTelemetryRun`)
- **Types/Interfaces:** `PascalCase` (e.g., `TelemetryPayload`)
- **Constants:** `UPPER_SNAKE_CASE` (e.g., `MAX_PAYLOAD_SIZE`)

### Code Organization

```
modules/
  feature_name/
    feature_name.controller.ts   # Route handlers
    feature_name.service.ts      # Business logic (future)
    feature_name.types.ts        # TypeScript types (future)
```

### Error Handling

**Pattern:**
```typescript
try {
  // Business logic
  const result = await doSomething();
  res.status(200).json({ status: "success", data: result });
} catch (error) {
  console.error("Error message:", error);
  res.status(500).json({
    error: "Human-readable error",
    details: String(error)  // For debugging (safe for internal tool)
  });
}
```

---

## Quick Reference

| Task | Command |
|------|---------|
| **Start backend** | `docker compose up backend` |
| **Rebuild backend** | `docker compose up --build backend` |
| **View logs** | `docker compose logs -f backend` |
| **Shell into backend** | `docker compose exec backend sh` |
| **Sync Prisma schema** | `npx prisma db pull` |
| **Generate Prisma client** | `npx prisma generate` |
| **Open Prisma Studio** | `npx prisma studio` (port 5555) |
| **Test endpoint** | `curl http://localhost:5001/api/...` |
| **Debug in VSCode** | Run → "Backend" (port 9229) |

---

## Additional Resources

- **Prisma Docs**: https://www.prisma.io/docs
- **Express Docs**: https://expressjs.com/
- **TypeScript Handbook**: https://www.typescriptlang.org/docs/

**Related Docs:**
- [../AGENTS.MD](../AGENTS.md) - Cross-service overview
- [../ARCHITECTURE.md](../ARCHITECTURE.md) - Technical architecture
- [../DEVELOPMENT.md](../DEVELOPMENT.md) - Development workflows
