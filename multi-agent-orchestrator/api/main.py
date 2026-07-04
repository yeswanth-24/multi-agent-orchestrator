import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from core.storage import create_task, get_task_with_plan, init_db


app = FastAPI(
    title="Multi-Agent Orchestrator API",
    description="Submit and query tasks for the multi-agent orchestrator.",
    version="1.0.0",
)

init_db()


class TaskCreate(BaseModel):
    description: str


@app.post("/tasks")
def submit_task(body: TaskCreate):
    task_id = create_task(body.description)
    return {"task_id": task_id}


@app.get("/tasks/{task_id}")
def get_task(task_id: str):
    task = get_task_with_plan(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.get("/health")
def health():
    return {"status": "ok"}
