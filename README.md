# DRG: Digital Resilience Group

Digital Resilience Group (DRG) is a nonprofit organization dedicated to winning the "Influence War" by strengthening the psychological foundations of individuals and societies.

## 🌍 The Mission: Winning the Influence War

Antisemitism, polarization, and extremism are exploding as malicious actors exploit basic psychological vulnerabilities to fuel hatred and "black-and-white" thinking. While most systems fight the symptoms of this influence war, DRG (Digital Resilience Group) targets the cause: the inner architecture of how people process information.

Our nonprofit platform combines cutting-edge AI with developmental psychology to strengthen critical thinking, empathy, and resilience at scale. We are building the infrastructure for long-term societal healing by developing tools that:

- Contextual Intelligence: Interpret not just the text of a post, but the cultural and psychological context behind it to understand how a person is making sense of the world.
- Extract Psychological Profiles: Analyze social media posts to identify cognitive traits—such as "black-and-white" thinking or fear-based reasoning—that signal vulnerability to radicalization.
- Tailored Intervention: Deploy real-time, culturally attuned messaging that promotes psychological growth, nuance, and critical thinking.

## ✨ Key Features

- **🧠 Autonomous Graph Orchestration**: Leverages LangGraph to manage multi-step agent workflows. Unlike linear bots, our agents use a Planner-Executor-Aggregator loop to recursively analyze psychological profiles and refine interventions.

- **💾 Hybrid Persistence Layer**:
    - Redis (Short-Term): Manages high-speed state transitions and graph checkpointing to ensure zero "memory loss" during active user interactions.
    - PostgreSQL (Long-Term): Acts as a permanent "Cognitive Ledger," storing infinite tracing and analytical data to track psychological growth and system impact over time.

- **� Full Containerization**: Modular architecture with **Docker Compose**, separating Frontend, Backend, and Data Stores for easy deployment.

- **⚡ Asynchronous Core**: Built on `asyncio` and `asyncpg` for high-performance, non-blocking execution.

- **🖥️ Streamlit Frontend**: Includes a user-friendly UI for interacting with agents and visualizing run states.

## Key Architecture Components

- **Async-First Persistence**: Designed for zero-latency impact on agent execution. All heavy database writes to PostgreSQL occur asynchronously after run completion via batch ingestion, ensuring the user interaction remains fluid.

- **Redis Checkpointing**: We utilize LangGraph's AsyncRedisSaver to allow for full state recovery. If a container crashes or an API call times out, the agent can resume exactly where it left off without losing the user's psychological context.

- **Prompt Assembly Pipeline**: Instead of static strings, we use a modular construction via core/assembly.py. This allows the system to dynamically inject global context, subskill prompts, and few-shot examples based on the detected psychological profile.

- **Dependency Injection Pattern**: For maximum testability, all graph nodes accept AgentDependencies. This allows us to inject "fake" services during testing while using real APIs and databases in production.

- **Node Registry**: Centralized configuration in core/node_registry.py maps canonical nodes to their specific schemas and available tools, ensuring a strictly typed and predictable graph flow.

## 🛠️ Tech Stack

### Core
- **Language**: Python 3.13+
- **Agent Framework**: LangChain / LangGraph
- **Search Engine**: Tavily API
- **LLMs**: Google (Gemini), OpenAI (GPT-4)

### Infrastructure
- **Containerization**: Docker & Docker Compose
- **Database (Relational)**: PostgreSQL (`asyncpg`, `SQLAlchemy`)
- **Database (Key-Value)**: Redis (`redis-stack`)
- **Frontend**: Streamlit

## 📂 Project Structure

```
DRG/
├── .github/                # CI/CD Operations
├── backend/                # Core Agent Logic & API
│   ├── src/
│   │   ├── agents/         # Specific Agent Implementations
│   │   ├── core/           # Configuration, Constants & State Management
│   │   ├── graph/          # LangGraph Nodes & Edges (main logic)
│   │   ├── llms/           # LLM Provider Factories
│   │   ├── prompts/        # Prompt Templates & Few-Shot Examples (Markdown/Jinja2)
│   │   ├── schemas/        # Shared Pydantic Models
│   │   ├── storage/        # Database Models & Asynchronous Ingestion
│   │   ├── tools/          # Agent Tools
│   │   └── utils/          # Logging, Tracing & Metrics
│   ├── tests/              # Unit & Integration Tests
│   ├── scripts/            # Utility Scripts
│   ├── main.py             # Application Entry Point
│   ├── Dockerfile          # Backend Container Config
│   └── requirements.txt    # Backend Dependencies
├── frontend/               # User Interface
│   ├── app.py              # Streamlit Application
│   ├── Dockerfile          # Frontend Container Config
│   └── requirements.txt    # Frontend Dependencies
├── logs/                   # Execution Logs & Traces (GitIgnored)
└── docker-compose.yml      # Orchestration Service Definition
```

## 🔄 Logic Flow

1.  **Input**: The user invokes the agent via the **Frontend** or API, providing an initial prompt/task.
2.  **Orchestration**: The **Backend** receives the request and initializes a `LangGraph` workflow.
3.  **Execution Loop**:
    - The **Planner** node analyzes the request and breaks it down.
    - **Executor** nodes perform specific actions (search, code, analysis).
    - The **Aggregator** compiles results.
4.  **State Management**: At every step, the graph state is checkpointed to **Redis** to ensure resilience.
5.  **Persistence**: Upon completion (or failure), the `ingestor` service asynchronously flushes all logs, traces, and run metadata to **PostgreSQL** for permanent storage. 