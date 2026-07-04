import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json
from datetime import datetime, timezone

from core.messaging import (
    DECOMPOSER_CHANNEL, EXECUTOR_CHANNEL, publish, subscribe,
)
from core.models import TaskStatus
from core.storage import get_task_with_plan, save_plan, update_task_status


def main():
    print("[Decomposer] started.")
    sub = subscribe(DECOMPOSER_CHANNEL)

    for msg in sub.listen():
        if msg["type"] != "message":
            continue
        payload = json.loads(msg["data"])
        task_id = payload["task_id"]
        steps = payload["steps"]

        print(f"[Decomposer] Received plan for task {task_id} with {len(steps)} steps")

        plan_id = save_plan(task_id, steps)
        print(f"[Decomposer] Saved plan {plan_id} for task {task_id}")

        # Read back to get step IDs
        task_data = get_task_with_plan(task_id)
        if not task_data or not task_data.get("plan"):
            print(f"[Decomposer] ERROR: No plan after save for task {task_id}")
            continue

        update_task_status(task_id, TaskStatus.RUNNING)

        for step in task_data["plan"]["steps"]:
            publish(
                EXECUTOR_CHANNEL,
                {
                    "task_id":   task_id,
                    "step_id":   step["id"],
                    "command":   step["command"],
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                },
            )
            print(f"[Decomposer] Dispatched step {step['id']} for task {task_id}")


if __name__ == "__main__":
    main()
