# Multi-Agent Task Orchestrator

A fully autonomous multi-agent orchestration system. Five specialized agents collaborate over Redis Pub/Sub to plan, decompose, execute, monitor, and recover complex tasks. SQLite persists state, FastAPI accepts submissions, Streamlit renders a live Gantt timeline of every step's lifecycle.

## Architecture

```
              User / Dashboard
                     │
                     ▼
           ┌─────────────────────┐
           │     FastAPI API      │   POST /tasks   GET /tasks/{id}
           └──────────┬──────────┘
                      │
                      ▼
           ┌─────────────────────┐
           │   SQLite storage     │   tasks / plans / steps
           └──────────┬──────────┘
                      │
                      ▼
           ┌─────────────────────┐
           │     Orchestrator     │   picks up PENDING tasks
           └──────────┬──────────┘
                      │ Redis Pub/Sub
   ┌──────────────────┼──────────────────┬──────────────────┐
   ▼                  ▼                  ▼                  ▼
Planner          Decomposer           Executor      Monitor / Recovery
   │                  │                  │                  │
   │  builds plan     │  saves plan      │  runs steps,     │  watches events,
   │                  │  dispatches      │  emits events    │  retries failures
   ▼                  ▼                  ▼                  ▼
                       (steps stream into the dashboard's event viewer)
```

## Agents

| Agent       | Responsibility                                                  |
| ----------- | --------------------------------------------------------------- |
| Planner     | Converts the task description into a structured plan (3 steps). |
| Decomposer  | Persists plan + steps, marks task RUNNING, dispatches each step. |
| Executor    | Simulates execution with a configurable failure rate.            |
| Monitor     | Updates DB on every status event; triggers recovery on FAILED.   |
| Recovery    | Exponential-backoff retries; marks task FAILED after MAX_RETRIES. |

## Repo layout

```
multi-agent-orchestrator/
├── config.py             Env-driven settings (REDIS_URL, DB_PATH, thresholds)
├── requirements.txt
├── .env.example
├── api/main.py           FastAPI: POST /tasks, GET /tasks/{id}, GET /health
├── orchestrator/orchestrator.py   Polls DB for PENDING tasks, kicks off planning
├── agents/
│   ├── planner.py
│   ├── decomposer.py
│   ├── executor.py
│   ├── monitor.py
│   └── recovery.py
├── core/
│   ├── models.py         TaskStatus, StepStatus, dataclasses
│   ├── messaging.py      Redis Pub/Sub channels + helpers
│   └── storage.py        SQLite CRUD (tasks, plans, steps, metadata)
├── dashboard/app.py      Streamlit live view + Gantt timeline (plotly)
└── utils/redis_client.py Redis.from_url(REDIS_URL)
```

## Prerequisites

- **Redis** running locally on `localhost:6379` (or set `REDIS_URL`).
  - Easiest on Windows: Docker — `docker run -d -p 6379:6379 redis:7-alpine`
  - Easiest on macOS: `brew install redis && brew services start redis`
  - Ubuntu: `sudo apt install redis-server && sudo systemctl start redis`
- Python 3.10+

## Quick start

```bash
cd multi-agent-orchestrator

python -m venv .venv
```

Activate the venv:

```bash
# macOS / Linux / Git Bash / WSL
source .venv/bin/activate

# Windows Command Prompt
.venv\Scripts\activate.bat

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install deps and configure:

```bash
pip install -r requirements.txt
cp .env.example .env     # edit REDIS_URL or thresholds if you want
```

Then start each process in its own terminal (all with the venv activated):

```bash
# Terminal A — orchestrator (polls DB for new PENDING tasks)
python orchestrator/orchestrator.py

# Terminal B — planner
python agents/planner.py

# Terminal C — decomposer
python agents/decomposer.py

# Terminal D — executor
python agents/executor.py

# Terminal E — monitor
python agents/monitor.py

# Terminal F — recovery
python agents/recovery.py

# Terminal G — API
uvicorn api.main:app --reload --port 8000

# Terminal H — dashboard
streamlit run dashboard/app.py
```

> Yes, that's eight terminals. On Linux/macOS you can launch them all with `tmux`. On Windows, Windows Terminal panes are convenient.

## Submitting a task

Either through the dashboard sidebar (easiest) or with curl:

```bash
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d "{\"description\": \"Back up all services and verify integrity\"}"
```

You'll see logs cascade through each agent terminal, the dashboard's task table populate, and the Gantt timeline draw each step's RUNNING → SUCCESS (or FAILED → RECOVERING → SUCCESS) transitions.

## Configuration

All knobs live in `.env` (loaded automatically by `python-dotenv`):

| Variable               | Default                     | Purpose                                  |
| ---------------------- | --------------------------- | ---------------------------------------- |
| `REDIS_URL`            | `redis://localhost:6379/0`  | Where to find Redis                      |
| `DB_PATH`              | `orchestrator.db`           | SQLite file path                         |
| `MAX_RETRIES`          | `3`                         | Recovery cap before marking task FAILED  |
| `BASE_BACKOFF_SECONDS` | `2`                         | Recovery backoff = `BASE * 2^attempt`    |
| `FAILURE_PROBABILITY`  | `0.1`                       | Executor's simulated 10% failure rate    |
| `EXECUTION_DELAY_MIN`  | `0.5`                       | Min simulated step duration (seconds)    |
| `EXECUTION_DELAY_MAX`  | `2.0`                       | Max simulated step duration              |

## Notes

- `orchestrator.db` is gitignored and auto-created on first run by either the orchestrator or the API.
- The recovery agent now persists `retries` into each step's `metadata` column (`update_step_metadata`). Previously the counter only lived in memory, so a persistently failing step would retry forever instead of escalating to FAILED.
- The dashboard subscribes to the `monitor_events` channel once and drains messages on every rerun (`st.rerun()` cadence controlled by the sidebar slider) — no more `while True` loop.

## License

[MIT](LICENSE)
