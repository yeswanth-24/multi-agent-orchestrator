import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
import time
from datetime import datetime, timezone

from config import BASE_BACKOFF_SECONDS, MAX_RETRIES
from core.messaging import EXECUTOR_CHANNEL, MONITOR_CHANNEL, RECOVERY_CHANNEL, publish, subscribe
from core.models import TaskStatus
from core.storage import get_task_with_plan, update_step_metadata, update_task_status


def emit_monitor_event(task_id, step_id, status, message):
    publish(MONITOR_CHANNEL, {
        "task_id":   task_id,
        "step_id":   step_id,
        "status":    status,
        "message":   message,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })


def _parse_metadata(meta_str):
    try:
        return json.loads(meta_str) if meta_str else {}
    except Exception:
        return {}


def main():
    print("[Recovery] started.")
    sub = subscribe(RECOVERY_CHANNEL)

    for msg in sub.listen():
        if msg["type"] != "message":
            continue
        event = json.loads(msg["data"])
        task_id = event["task_id"]
        step_id = event["step_id"]

        print(f"[Recovery] Received recovery for task {task_id}, step {step_id}")

        task_data = get_task_with_plan(task_id)
        if not task_data or not task_data.get("plan"):
            print(f"[Recovery] ERROR: No plan found for task {task_id}")
            continue

        step_entry = next((s for s in task_data["plan"]["steps"] if s["id"] == step_id), None)
        if step_entry is None:
            print(f"[Recovery] ERROR: Step {step_id} not found in task {task_id}")
            continue

        meta = _parse_metadata(step_entry.get("metadata"))
        retries = int(meta.get("retries", 0))

        if retries >= MAX_RETRIES:
            print(f"[Recovery] Step {step_id} exceeded max retries. Failing task {task_id}.")
            update_task_status(task_id, TaskStatus.FAILED)
            emit_monitor_event(
                task_id, step_id, TaskStatus.FAILED.value,
                "Max retries exceeded. Task failed.",
            )
            continue

        backoff = BASE_BACKOFF_SECONDS * (2 ** retries)
        print(f"[Recovery] Retrying step {step_id} attempt {retries + 1}/{MAX_RETRIES} after {backoff}s")
        emit_monitor_event(
            task_id, step_id, "RECOVERING",
            f"Retrying step after {backoff}s (attempt {retries + 1})",
        )

        time.sleep(backoff)

        # Persist the retry counter so subsequent failures actually escalate.
        meta["retries"] = retries + 1
        update_step_metadata(step_id, meta)

        publish(EXECUTOR_CHANNEL, {
            "task_id":   task_id,
            "step_id":   step_id,
            "command":   step_entry["command"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })


if __name__ == "__main__":
    main()
