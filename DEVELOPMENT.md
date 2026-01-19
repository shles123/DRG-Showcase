# DRG Development Guide

> **Last Updated**: 2026-01-18
> **Purpose**: Development workflows, debugging guides, and troubleshooting for the Digital Resilience Group

For architecture details, see [ARCHITECTURE.md](ARCHITECTURE.md). For AI agent context, see [AGENTS.md](AGENTS.md).

---

## Table of Contents
1. [Environment Setup](#environment-setup)
2. [Common Commands](#common-commands)
3. [Debugging Workflows](#debugging-workflows)
4. [Troubleshooting Guide](#troubleshooting-guide)
5. [Performance Profiling](#performance-profiling)
6. [Database Management](#database-management)
7. [Testing & CI/CD](#testing--cicd)

---

## Environment Setup

### Prerequisites

- **Docker Desktop** (for Mac/Windows) or **Docker Engine** (for Linux)
- **Node.js 18+** (for local backend/frontend development)
- **Python 3.13+** (for local engine development)
- **Git** (for version control)

### Initial Setup (From Scratch)

```bash
# 1. Clone repository
git clone https://github.com/your-org/DRG.git
cd DRG

# 2. Create .env files
# Engine
cat > engine/.env << EOF
GOOGLE_API_KEY=your_gemini_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
TAVILY_API_KEY=your_tavily_api_key_here
DATABASE_URL=postgresql://postgres:postgres@db:5432/drg
REDIS_URL=redis://redis:6379
LANGFUSE_PUBLIC_KEY=your_langfuse_key_here  # Optional
LANGFUSE_SECRET_KEY=your_langfuse_secret_here  # Optional
EOF

# Backend
cat > backend/.env << EOF
DATABASE_URL=postgresql://postgres:postgres@db:5432/drg
PORT=5001
EOF

# Frontend
cat > frontend/.env << EOF
NEXT_PUBLIC_API_URL=http://localhost:5001
EOF

# 3. Build and start all services
docker compose -f docker-compose.dev.yml up --build

# 4. Wait for services to be healthy (check logs)
# You should see:
# - "Backend server running on port 5001"
# - "Engine ready for requests"
# - "PostgreSQL ready to accept connections"

# 5. Run initial database migration
docker compose exec engine alembic -c /app/../db/alembic.ini upgrade head

# 6. Sync Prisma (backend)
cd backend
npx prisma db pull
npx prisma generate
cd ..
```

### Verify Installation

```bash
# Check all services are running
docker compose ps

# Should show:
# - frontend (healthy, port 3000)
# - backend (healthy, port 5001)
# - engine (healthy, port 8000)
# - dashboard (healthy, port 8501)
# - db (healthy, port 5432)
# - redis (healthy, port 6379)

# Test engine
curl http://localhost:8000/health
# Should return: {"status": "ok"}

# Test backend
curl http://localhost:5001/health
# Should return: {"status": "ok"}

# Open dashboard
open http://localhost:8501
```

---

## Common Commands

### Docker Operations

```bash
# Start all services
docker compose -f docker-compose.dev.yml up

# Start specific service
docker compose -f docker-compose.dev.yml up backend

# Rebuild after code changes
docker compose -f docker-compose.dev.yml up --build

# Stop all services
docker compose -f docker-compose.dev.yml down

# Stop and remove volumes (CAUTION: deletes DB data)
docker compose -f docker-compose.dev.yml down -v

# View logs
docker compose logs -f engine          # Follow engine logs
docker compose logs --tail=100 backend # Last 100 lines

# Execute commands in container
docker compose exec engine bash        # Shell into engine
docker compose exec backend npm run test
```

### Testing

```bash
# Engine tests (Python)
docker compose exec engine pytest tests/ -v

# Run specific test file
docker compose exec engine pytest tests/unit/agents/test_research_orchestrator.py -v

# Run with coverage
docker compose exec engine pytest tests/ --cov=src --cov-report=term-missing

# Run integration tests only
docker compose exec engine pytest tests/integration/ -v

# Backend tests (TypeScript) - currently none, but would be:
cd backend && npm test
```

### Database Operations

```bash
# Create new migration
docker compose exec engine alembic -c /app/../db/alembic.ini revision --autogenerate -m "add new column"

# Apply migrations
docker compose exec engine alembic -c /app/../db/alembic.ini upgrade head

# Rollback one migration
docker compose exec engine alembic -c /app/../db/alembic.ini downgrade -1

# View migration history
docker compose exec engine alembic -c /app/../db/alembic.ini history

# Sync Prisma after Alembic migration
cd backend
npx prisma db pull
npx prisma generate

# View current schema
docker compose exec db psql -U postgres -d drg -c "\d agent_runs"
```

### Code Formatting & Linting

```bash
# Engine (Python)
docker compose exec engine black src/
docker compose exec engine ruff check src/

# Backend (TypeScript)
cd backend
npm run lint
npm run format

# Frontend (TypeScript)
cd frontend
npm run lint
```

---

## Debugging Workflows

### Debugging the Engine (Python)

**VSCode Configuration** (already in `.vscode/launch.json`):

```json
{
  "name": "Engine",
  "type": "debugpy",
  "request": "attach",
  "connect": {
    "host": "localhost",
    "port": 5678
  },
  "pathMappings": [
    {
      "localRoot": "${workspaceFolder}/engine",
      "remoteRoot": "/app"
    }
  ]
}
```

**Steps:**
1. Start services: `docker compose -f docker-compose.dev.yml up`
2. Engine automatically starts debugpy on port 5678
3. In VSCode: Run → Start Debugging → Select "Engine"
4. Set breakpoints in `engine/src/` files
5. Trigger execution (run main.py or hit API endpoint)
6. VSCode will pause at breakpoints

**Common Breakpoint Locations:**
- `engine/main.py:65` - Start of graph execution
- `engine/src/graph/nodes/planner.py` - Planner node entry
- `engine/src/graph/nodes/executor.py` - Executor node entry
- `engine/src/graph/nodes/aggregator.py` - Aggregator node entry
- `engine/src/graph/nodes/supervisors.py` - Supervisor decisions

### Debugging the Backend (Node.js)

**VSCode Configuration:**

```json
{
  "name": "Backend",
  "type": "node",
  "request": "attach",
  "port": 9229,
  "address": "localhost",
  "localRoot": "${workspaceFolder}/backend",
  "remoteRoot": "/app",
  "protocol": "inspector"
}
```

**Steps:**
1. Backend automatically starts with `--inspect=0.0.0.0:9229`
2. In VSCode: Run → Start Debugging → Select "Backend"
3. Set breakpoints in `backend/src/` files
4. Make API request to trigger breakpoint

### Viewing LLM Traces

**Method 1: JSONL Logs**
```bash
# Find latest run log
ls -lt engine/logs/*.jsonl | head -1

# View log (pretty-printed)
cat engine/logs/run_abc-123.jsonl | jq .

# Filter to specific expert
cat engine/logs/run_abc-123.jsonl | jq 'select(.cur_expert == "crp_researcher")'

# Extract all prompts
cat engine/logs/run_abc-123.jsonl | jq '.interaction.input'
```

**Method 2: Dashboard**
```bash
# Open Streamlit dashboard
open http://localhost:8501

# Features:
# - Run selector (by status, date)
# - Token usage metrics
# - Trace timeline (expandable)
# - State snapshot viewer
# - Cost estimates
```

**Method 3: Langfuse (if enabled)**
```bash
# Check Langfuse UI at configured URL
# Shows:
# - Trace tree (nested LLM calls)
# - Latency waterfall
# - Token consumption over time
```

### Inspecting Redis Checkpoints

**RedisInsight UI:**
```bash
# Open RedisInsight
open http://localhost:8001

# Search for thread_id
# Key format: langgraph:thread:{thread_id}:checkpoint_id

# View raw checkpoint data (binary pickle)
# Use Python to decode:
docker compose exec engine python -c "
import pickle, redis
r = redis.Redis(host='redis', port=6379)
data = r.get('langgraph:thread:YOUR_THREAD_ID:latest')
checkpoint = pickle.loads(data)
print(checkpoint['values']['cur_expert'])
"
```

**CLI Commands:**
```bash
# List all checkpoints
docker compose exec redis redis-cli KEYS "langgraph:*"

# Get checkpoint TTL
docker compose exec redis redis-cli TTL "langgraph:thread:abc-123:latest"

# Delete checkpoint (force fresh start)
docker compose exec redis redis-cli DEL "langgraph:thread:abc-123:latest"
```

### Debugging Stuck Executions

**Symptom:** Graph execution hangs or loops infinitely

**Diagnostic Steps:**

1. **Check current state:**
```python
# In Python debugger or new script
from graph.builder import build_graph

app = build_graph()
config = {"configurable": {"thread_id": "stuck-run-id"}}
snapshot = await app.aget_state(config)

print(f"Current phase: {snapshot.values['cur_phase']}")
print(f"Current expert: {snapshot.values['cur_expert']}")
print(f"Step order: {snapshot.values['step_order']}")
```

2. **Check recursion limit:**
```bash
# main.py sets recursion_limit: 75
# If step_order >= 75, execution is halted
grep "recursion_limit" engine/logs/run_*.jsonl
```

3. **Check critique scores:**
```bash
# Low scores cause retries
cat engine/logs/run_abc-123.jsonl | jq 'select(.node == "aggregator" and .expert | contains("critiquer")) | .output.score'
```

4. **Force progress:**
```python
# Manually set phase to "done" in Redis
# (Last resort, only for debugging)
```

---

## Troubleshooting Guide

### Common Issues & Solutions

#### Issue 1: "Agent stuck in loop at critiquer"

**Symptom:**
- Critique score always below 7.0
- retry_count keeps incrementing
- Execution never completes

**Diagnosis:**
```bash
# Check critique scores
cat logs/run_*.jsonl | jq 'select(.expert | contains("critiquer")) | .output.score'
# Output: 5.2, 5.5, 5.8 (all below threshold)
```

**Causes:**
1. Prompt quality issues (critiquer too strict)
2. LLM output not matching expectations
3. Required fields missing from state

**Solutions:**
```bash
# 1. Check critique prompt
cat engine/src/prompts/experts/crp_critiquer/aggregator_instructions.md

# 2. Review critique reasoning
cat logs/run_*.jsonl | jq 'select(.expert == "crp_critiquer") | .output.weaknesses'

# 3. Temporarily lower threshold (for testing)
# Edit engine/src/core/constants.py:
DEFAULT_CRITIQUE_THRESHOLD = 5.0  # Down from 7.0

# 4. Increase max retries
# Edit engine/src/graph/nodes/supervisors.py:
if threshold >= 7.0 or phase_state.retry_count >= 2:  # Up from 1
```

---

#### Issue 2: "Prompt caching not working - high costs"

**Symptom:**
- High input token counts (~5000 tokens per call)
- cached_tokens = 0 in logs
- Slow execution (~3s per LLM call)

**Diagnosis:**
```bash
# Check cache hit rate
cat logs/run_*.jsonl | jq '[.metrics.cached_tokens] | add / ([.metrics.prompt_tokens] | add)'
# Output: 0.0 (should be 0.8-0.9 for good caching)
```

**Causes:**
1. Dynamic content in SystemMessage (breaks cache)
2. Message order changed
3. Prompt template modified

**Solutions:**
```bash
# 1. Verify 3-layer structure
# Check assembly.py - should be:
# [SystemMessage(global), SystemMessage(static), HumanMessage(dynamic)]

# 2. Review recent prompt changes
git diff HEAD~1 engine/src/prompts/

# 3. Check for accidental f-strings in SystemMessages
rg 'SystemMessage.*f"' engine/src/core/assembly.py
# Should return nothing

# 4. Force cache invalidation (if needed)
# Restart Redis to clear all cached prompts
docker compose restart redis
```

---

#### Issue 3: "Database schema out of sync"

**Symptom:**
- Prisma queries fail with "column does not exist"
- Backend returns 500 errors on `/api/telemetry/run`

**Diagnosis:**
```bash
# Check Alembic vs Prisma schema
docker compose exec db psql -U postgres -d drg -c "\d agent_runs"
# Compare to backend/prisma/schema.prisma
```

**Causes:**
1. Alembic migration applied but Prisma not synced
2. Manual DB changes (bypassing Alembic)

**Solutions:**
```bash
# 1. Sync Prisma from database
cd backend
npx prisma db pull  # Introspects DB → schema.prisma
npx prisma generate # Generates Prisma client

# 2. If schema.prisma is correct but client is stale
npx prisma generate --force

# 3. If Alembic and DB are out of sync
docker compose exec engine alembic -c /app/../db/alembic.ini upgrade head

# 4. Nuclear option: Reset DB (CAUTION: loses data)
docker compose down -v
docker compose up -d db
docker compose exec engine alembic -c /app/../db/alembic.ini upgrade head
cd backend && npx prisma db pull && npx prisma generate
```

---

#### Issue 4: "LLM rate limit errors"

**Symptom:**
- Errors: "429 Too Many Requests"
- Execution fails mid-graph

**Diagnosis:**
```bash
# Check LLM call frequency
cat logs/run_*.jsonl | jq '.timestamp' | head -20
# If timestamps are milliseconds apart → too fast
```

**Causes:**
1. Multiple LLM clients created (not using LLMManager)
2. Concurrent subskill execution overwhelming API
3. Gemini rate limits (~10 requests/sec)

**Solutions:**
```bash
# 1. Verify LLMManager usage
rg "ChatGoogleGenerativeAI\(" engine/src/ --type py
# Should only appear in llms/llm_manager.py

# 2. Add rate limiting to LLMManager
# Edit llms/llm_manager.py to add asyncio.sleep(0.1)

# 3. Switch to higher-tier API key
# Or use OpenAI (higher rate limits)

# 4. Reduce subskill count
# Edit node_registry.py:
# min_subskills = 1, max_subskills = 2  # Down from 2-3
```

---

#### Issue 5: "Docker build fails with dependency errors"

**Symptom:**
- `npm install` or `pip install` fails during build
- Missing packages or version conflicts

**Diagnosis:**
```bash
# Check build logs
docker compose -f docker-compose.dev.yml up --build 2>&1 | tee build.log
grep "ERROR" build.log
```

**Causes:**
1. Outdated lockfiles (package-lock.json, requirements.txt)
2. Network issues (npm/pypi unavailable)
3. Platform-specific dependencies (M1 Mac vs x86)

**Solutions:**
```bash
# 1. Rebuild without cache
docker compose -f docker-compose.dev.yml build --no-cache backend

# 2. Update dependencies
cd backend
npm update
npm install

cd ../engine
pip install --upgrade -r requirements.txt

# 3. Platform-specific issues (M1 Mac)
# Add to docker-compose.dev.yml:
platform: linux/amd64

# 4. Clean Docker system
docker system prune -a --volumes
```

---

#### Issue 6: "ValidationError: Pydantic schema mismatch"

**Symptom:**
- LLM output fails validation
- Error: "Field required: X"

**Diagnosis:**
```bash
# Check exact error
cat logs/run_*.jsonl | jq 'select(.error) | .error'

# View LLM raw output
cat logs/run_*.jsonl | jq 'select(.node == "executor") | .interaction.output'
```

**Causes:**
1. LLM not following schema
2. Schema changed but prompts not updated
3. Few-shot examples outdated

**Solutions:**
```bash
# 1. Check schema definition
cat engine/src/schemas/executor.py

# 2. Verify prompt includes schema
cat engine/src/prompts/templates/executor_template.md

# 3. Update few-shot examples
# Edit expert-specific few-shot files to match new schema

# 4. Use stricter LLM (Gemini Pro vs Flash)
# Edit core/constants.py:
ACTIVE_MODEL = PRO_MODEL  # More accurate for schema following
```

---

## Performance Profiling

### Identifying Bottlenecks

**Step 1: Measure Overall Run Time**
```bash
# Check run duration in dashboard or logs
cat logs/run_*.jsonl | jq -r '[.timestamp] | sort | .[0], .[-1]'
# Calculate: end_time - start_time
```

**Step 2: Profile Node-by-Node Latency**
```bash
# Extract latency per node
cat logs/run_*.jsonl | jq -r '"\(.node)\t\(.expert)\t\(.latency_sec)s"' | sort -k3 -n

# Expected ranges:
# - Supervisor: 0.01s
# - Planner: 1-3s
# - Executor: 2-5s (per subskill)
# - Aggregator: 1-2s
```

**Step 3: Identify Slow LLM Calls**
```bash
# Find calls over 5 seconds
cat logs/run_*.jsonl | jq 'select(.latency_sec > 5) | {expert, node, latency: .latency_sec}'

# Common causes:
# - Long prompts (>10k tokens)
# - Cache misses (cold starts)
# - Complex reasoning (Pro model)
```

### Optimization Strategies

**1. Reduce Prompt Size**
```bash
# Check prompt token counts
cat logs/run_*.jsonl | jq '.metrics.prompt_tokens' | jq -s 'add / length'

# If average > 3000 tokens:
# - Remove unnecessary context from required_fields
# - Shorten few-shot examples
# - Simplify planner instructions
```

**2. Increase Cache Hits**
```bash
# Ensure static content is in SystemMessages
# Dynamic content (state fields) in HumanMessage
# See .cursorrules for pattern
```

**3. Parallelize Where Possible**
```bash
# Currently sequential: planner → executor → aggregator
# Executor COULD parallelize subskills (future optimization)
# Would require asyncio.gather in executor_node
```

**4. Use Faster Model for Non-Critical Nodes**
```python
# In llm_manager.py, allow per-node model override
# Use Flash for aggregators, Pro for executors
```

---

## Database Management

### Backup & Restore

**Create Backup:**
```bash
# Full database dump
docker compose exec db pg_dump -U postgres drg > backup_$(date +%Y%m%d).sql

# Specific table
docker compose exec db pg_dump -U postgres -t agent_runs drg > agent_runs_backup.sql
```

**Restore from Backup:**
```bash
# Stop services first
docker compose down

# Start only DB
docker compose up -d db

# Restore
cat backup_20260118.sql | docker compose exec -T db psql -U postgres drg

# Restart all services
docker compose up -d
```

### Inspecting Data

```bash
# Connect to PostgreSQL
docker compose exec db psql -U postgres drg

# Useful queries:
\dt                    # List tables
SELECT COUNT(*) FROM agent_runs;
SELECT * FROM agent_runs ORDER BY start_time DESC LIMIT 5;
SELECT node_name, AVG(latency_ms) FROM llm_traces GROUP BY node_name;

# View run details
SELECT r.run_id, r.status, COUNT(t.trace_id) as trace_count
FROM agent_runs r
LEFT JOIN llm_traces t ON r.run_id = t.run_id
GROUP BY r.run_id, r.status;
```

### Cleaning Old Data

```bash
# Delete runs older than 30 days
docker compose exec db psql -U postgres drg -c "
DELETE FROM agent_runs WHERE start_time < NOW() - INTERVAL '30 days';
"

# Delete failed runs (keep successful for analytics)
docker compose exec db psql -U postgres drg -c "
DELETE FROM agent_runs WHERE status = 'FAILED';
"
```

---

## Testing & CI/CD

### Running Tests Locally

**Engine Unit Tests:**
```bash
# All tests
docker compose exec engine pytest tests/unit/ -v

# Specific module
docker compose exec engine pytest tests/unit/core/test_assembly.py -v

# With coverage report
docker compose exec engine pytest tests/ --cov=src --cov-report=html
# View: open engine/htmlcov/index.html
```

**Engine Integration Tests:**
```bash
# Requires database and Redis
docker compose exec engine pytest tests/integration/ -v

# Test full graph execution
docker compose exec engine pytest tests/integration/test_full_graph.py -v
```

### CI/CD Pipeline (GitHub Actions)

**Current Workflow** (`.github/workflows/test.yml`):
1. Lint Python code (black, ruff)
2. Run engine unit tests
3. Build Docker images
4. Run integration tests
5. (Future) Deploy to staging

**Local CI Simulation:**
```bash
# Run what CI runs
docker compose -f docker-compose.dev.yml build --no-cache
docker compose exec engine black --check src/
docker compose exec engine ruff check src/
docker compose exec engine pytest tests/ -v
```

---

## Quick Reference

| Task | Command |
|------|---------|
| **Start all services** | `docker compose -f docker-compose.dev.yml up` |
| **View engine logs** | `docker compose logs -f engine` |
| **Run tests** | `docker compose exec engine pytest tests/ -v` |
| **Create migration** | `docker compose exec engine alembic -c /app/../db/alembic.ini revision --autogenerate -m "msg"` |
| **Apply migration** | `docker compose exec engine alembic -c /app/../db/alembic.ini upgrade head` |
| **Sync Prisma** | `cd backend && npx prisma db pull && npx prisma generate` |
| **Debug engine** | VSCode → Run → "Engine" (port 5678) |
| **Debug backend** | VSCode → Run → "Backend" (port 9229) |
| **View dashboard** | `open http://localhost:8501` |
| **View Redis** | `open http://localhost:8001` |
| **Shell into engine** | `docker compose exec engine bash` |
| **Database shell** | `docker compose exec db psql -U postgres drg` |
| **Clean Docker** | `docker compose down -v && docker system prune -a` |

---

## Getting Help

**Documentation:**
- [ARCHITECTURE.md](ARCHITECTURE.md) - System architecture
- [engine/DATAFLOW.md](engine/DATAFLOW.md) - State flow diagrams
- [.cursorrules](.cursorrules) - Coding standards

**Common Files to Check:**
- `engine/main.py` - Entry point, error handling
- `engine/src/graph/builder.py` - Graph structure
- `engine/src/core/assembly.py` - Prompt construction
- `backend/src/index.ts` - API routes

**When Stuck:**
1. Check logs: `docker compose logs -f engine`
2. View dashboard: http://localhost:8501
3. Inspect latest JSONL: `ls -lt engine/logs/*.jsonl | head -1`
4. Check Redis: http://localhost:8001
5. Review recent git changes: `git log --oneline -10`
