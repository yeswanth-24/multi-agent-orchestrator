import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
from datetime import datetime, timezone

from core.messaging import MONITOR_CHANNEL, RECOVERY_CHANNEL, publish, subscribe
from core.models import StepStatus, TaskStatus
from core.storage import update_step_status, update_task_status


def _is_valid_step_status(s):
    return s in {m.value for m in StepStatus}


def _is_valid_task_status(s):
    return s in {m.value for m in TaskStatus}


def handle_step_event(event):
    task_id = event["task_id"]
    step_id = event["step_id"]
    status  = event["status"]
    message = event["message"]

    print(f"[Monitor] Step {step_id} task {task_id}: {status} -- {message}")

    if _is_valid_step_status(status):
        update_step_status(step_id, StepStatus(status))

    if status == StepStatus.FAILED.value:
        print(f"[Monitor] Step {step_id} FAILED -- triggering recovery")
        publish(RECOVERY_CHANNEL, {
            "task_id":   task_id,
            "step_id":   step_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })


def handle_task_event(event):
    task_id = event["task_id"]
    status  = event["status"]
    message = event["message"]

    print(f"[Monitor] Task {task_id}: {status} -- {message}")

    if _is_valid_task_status(status):
        update_task_status(task_id, TaskStatus(status))


def main():
    print("[Monitor] started.")
    sub = subscribe(MONITOR_CHANNEL)

    for msg in sub.listen():
        if msg["type"] != "message":
            continue
        event = json.loads(msg["data"])
        if event.get("step_id"):
            handle_step_event(event)
        else:
            handle_task_event(event)


if __name__ == "__main__":
    main()
