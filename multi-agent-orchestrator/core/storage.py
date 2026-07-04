import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional

from config import DB_PATH
from core.models import Step, StepStatus, Task, TaskStatus


def _now():
    return datetime.now(timezone.utc).isoformat()


def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id TEXT PRIMARY KEY,
        description TEXT NOT NULL,
        status TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS plans (
        id TEXT PRIMARY KEY,
        task_id TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY(task_id) REFERENCES tasks(id)
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS steps (
        id TEXT PRIMARY KEY,
        plan_id TEXT NOT NULL,
        name TEXT NOT NULL,
        command TEXT NOT NULL,
        status TEXT NOT NULL,
        metadata TEXT,
        FOREIGN KEY(plan_id) REFERENCES plans(id)
    )
    """)

    conn.commit()
    conn.close()


# -----------------------------
# Tasks
# -----------------------------
def create_task(description: str) -> str:
    task_id = str(uuid.uuid4())
    now = _now()

    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO tasks (id, description, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
        (task_id, description, TaskStatus.PENDING.value, now, now),
    )
    conn.commit()
    conn.close()
    return task_id


def update_task_status(task_id: str, status: TaskStatus):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "UPDATE tasks SET status = ?, updated_at = ? WHERE id = ?",
        (status.value, _now(), task_id),
    )
    conn.commit()
    conn.close()


def get_next_pending_task() -> Optional[Task]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, description, status, created_at, updated_at FROM tasks "
        "WHERE status = ? ORDER BY created_at ASC LIMIT 1",
        (TaskStatus.PENDING.value,),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return Task(
        id=row[0],
        description=row[1],
        status=TaskStatus(row[2]),
        created_at=datetime.fromisoformat(row[3]),
        updated_at=datetime.fromisoformat(row[4]),
    )


# -----------------------------
# Plans
# -----------------------------
def save_plan(task_id: str, steps: List[Dict]) -> str:
    plan_id = str(uuid.uuid4())
    now = _now()

    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO plans (id, task_id, created_at) VALUES (?, ?, ?)",
        (plan_id, task_id, now),
    )
    for s in steps:
        step_id = str(uuid.uuid4())
        cur.execute(
            "INSERT INTO steps (id, plan_id, name, command, status, metadata) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                step_id,
                plan_id,
                s["name"],
                s["command"],
                StepStatus.PENDING.value,
                "{}",
            ),
        )
    conn.commit()
    conn.close()
    return plan_id


# -----------------------------
# Steps
# -----------------------------
def update_step_status(step_id: str, status: StepStatus):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "UPDATE steps SET status = ? WHERE id = ?",
        (status.value, step_id),
    )
    conn.commit()
    conn.close()


def update_step_metadata(step_id: str, metadata: Dict):
    """Replace the JSON metadata blob for a step. Used by the Recovery agent
    to persist the retry counter across attempts."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "UPDATE steps SET metadata = ? WHERE id = ?",
        (json.dumps(metadata), step_id),
    )
    conn.commit()
    conn.close()


def get_next_pending_step(plan_id: str) -> Optional[Step]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, name, command, status, metadata FROM steps "
        "WHERE plan_id = ? AND status = ? ORDER BY rowid ASC LIMIT 1",
        (plan_id, StepStatus.PENDING.value),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return Step(
        id=row[0],
        name=row[1],
        command=row[2],
        status=StepStatus(row[3]),
        metadata={},
    )


# -----------------------------
# Task + Plan + Steps (read)
# -----------------------------
def get_task_with_plan(task_id: str):
    conn = get_conn()
    cur = conn.cursor()

    cur.execute(
        "SELECT id, description, status, created_at, updated_at FROM tasks WHERE id = ?",
        (task_id,),
    )
    t = cur.fetchone()
    if not t:
        conn.close()
        return None

    task = {
        "id": t[0],
        "description": t[1],
        "status": t[2],
        "created_at": t[3],
        "updated_at": t[4],
        "plan": None,
    }

    cur.execute("SELECT id, created_at FROM plans WHERE task_id = ?", (task_id,))
    p = cur.fetchone()
    if not p:
        conn.close()
        return task

    plan_id = p[0]
    plan = {"id": plan_id, "created_at": p[1], "steps": []}

    cur.execute(
        "SELECT id, name, command, status, metadata FROM steps "
        "WHERE plan_id = ? ORDER BY rowid ASC",
        (plan_id,),
    )
    for s in cur.fetchall():
        plan["steps"].append({
            "id": s[0],
            "name": s[1],
            "command": s[2],
            "status": s[3],
            "metadata": s[4],
        })

    task["plan"] = plan
    conn.close()
    return task
