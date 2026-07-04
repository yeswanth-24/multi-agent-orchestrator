import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
import random
import time
from datetime import datetime, timezone

from config import EXECUTION_DELAY_MAX, EXECUTION_DELAY_MIN, FAILURE_PROBABILITY
from core.messaging import EXECUTOR_CHANNEL, MONITOR_CHANNEL, publish, subscribe
from core.models import StepStatus, TaskStatus
from core.storage import get_task_with_plan, update_step_status, update_task_status


def simulate_execution(command: str) -> bool:
    time.sleep(random.uniform(EXECUTION_DELAY_MIN, EXECUTION_DELAY_MAX))
    return random.random() >= FAILURE_PROBABILITY


def emit_monitor_event(task_id, step_id, status, message):
    publish(MONITOR_CHANNEL, {
        "task_id":   task_id,
        "step_id":   step_id,
        "status":    status,
        "message":   message,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })


def all_steps_success(task_id):
    data = get_task_with_plan(task_id)
    if not data or not data.get("plan"):
        return False
    return all(s["status"] == StepStatus.SUCCESS.value for s in data["plan"]["steps"])


def main():
    print("[Executor] started.")
    sub = subscribe(EXECUTOR_CHANNEL)

    for msg in sub.listen():
        if msg["type"] != "message":
            continue
        payload = json.loads(msg["data"])
        task_id = payload["task_id"]
        step_id = payload["step_id"]
        command = payload["command"]

        print(f"[Executor] Running step {step_id} for task {task_id}: {command}")

        update_step_status(step_id, StepStatus.RUNNING)
        emit_monitor_event(task_id, step_id, StepStatus.RUNNING.value, f"Started: {command}")

        if simulate_execution(command):
            update_step_status(step_id, StepStatus.SUCCESS)
            emit_monitor_event(task_id, step_id, StepStatus.SUCCESS.value, f"Completed: {command}")
        else:
            update_step_status(step_id, StepStatus.FAILED)
            emit_monitor_event(task_id, step_id, StepStatus.FAILED.value, f"Failed: {command}")
            continue  # let monitor + recovery handle it

        if all_steps_success(task_id):
            print(f"[Executor] All steps successful for task {task_id}")
            update_task_status(task_id, TaskStatus.COMPLETED)
            emit_monitor_event(task_id, "", TaskStatus.COMPLETED.value, "Task completed")


if __name__ == "__main__":
    main()
