# 🤖 Multi‑Agent Task Orchestrator

A fully autonomous **multi‑agent orchestration system** where multiple specialized agents collaborate to plan, decompose, execute, monitor, and recover complex tasks.

This project demonstrates real distributed‑system patterns:
- Multi‑agent collaboration  
- Event‑driven architecture  
- Task planning & decomposition  
- Execution pipelines  
- Monitoring & recovery  
- Real‑time dashboard with Gantt timeline  

---

## 🚀 Features

- **Task Orchestrator** — central brain that dispatches tasks  
- **Planner Agent** — converts a description into a high‑level plan  
- **Decomposer Agent** — persists the plan & dispatches steps  
- **Executor Agent** — runs steps with simulated success/failure  
- **Monitor Agent** — observes events & updates state  
- **Recovery Agent** — retries failed steps with exponential backoff  
- **Streamlit Dashboard**  
  - Task creation UI  
  - Color‑coded status badges  
  - Real‑time event stream viewer  
  - Gantt timeline for step execution  

---

## 🏗️ Architecture Overview

User / Dashboard
│
▼
┌───────────────────────┐
│       FastAPI API      │
│  - submit tasks        │
│  - query status        │
└─────────┬─────────────┘
│
▼
┌───────────────────────┐
│     SQLite Storage     │
│ tasks / plans / steps  │
└─────────┬─────────────┘
│
▼
┌───────────────────────────────┐
│          Orchestrator         │
│  - picks pending tasks        │
│  - sends to Planner           │
└─────────┬─────────────────────┘
│ Redis Pub/Sub
▼
┌──────────────┬──────────────┬──────────────┬──────────────┐
▼              ▼              ▼              ▼
Planner     Decomposer      Executor       Monitor / Recovery

build     - persist       - run steps    - observe events
plan        plan/steps      - emit events  - retry failures


---

## 🧠 Agent Responsibilities

### **Planner Agent**
- Converts a natural‑language task into a structured plan  
- Emits steps to the Decomposer  

### **Decomposer Agent**
- Saves plan + steps to DB  
- Dispatches each step to Executor  

### **Executor Agent**
- Simulates execution  
- Emits success/failure events  

### **Monitor Agent**
- Tracks all events  
- Updates DB  
- Triggers recovery  

### **Recovery Agent**
- Retries failed steps  
- Applies exponential backoff  
- Marks task FAILED if retries exhausted  

---

## 📊 Dashboard

The Streamlit dashboard provides:

- Task creation  
- Task table with color‑coded statuses  
- Step table with badges  
- Real‑time event stream viewer  
- Gantt timeline for step execution  

