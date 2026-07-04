import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import time

from core.messaging import PLANNER_CHANNEL, publish
from core.models import TaskStatus
from core.storage import get_next_pending_task, init_db, update_task_status


def main():
    print("[Orchestrator] started.")
    init_db()

    while True:
        task = get_next_pending_task()
        if not task:
            time.sleep(1)
            continue

        print(f"[Orchestrator] Planning task {task.id}: {task.description}")
        update_task_status(task.id, TaskStatus.PLANNING)

        publish(PLANNER_CHANNEL, {"task_id": task.id, "description": task.description})
        time.sleep(0.5)


if __name__ == "__main__":
    main()
