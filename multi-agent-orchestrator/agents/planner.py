import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json

from core.messaging import DECOMPOSER_CHANNEL, PLANNER_CHANNEL, publish, subscribe


def build_plan(description: str):
    # Naive deterministic plan with 3 steps. Swap in a real LLM call if you want.
    return [
        {"name": "analyze_task",  "command": f"analyze: {description}"},
        {"name": "execute_main",  "command": f"execute: {description}"},
        {"name": "verify",        "command": f"verify:  {description}"},
    ]


def main():
    print("[Planner] started.")
    sub = subscribe(PLANNER_CHANNEL)
    for msg in sub.listen():
        if msg["type"] != "message":
            continue
        payload = json.loads(msg["data"])
        task_id = payload["task_id"]
        description = payload["description"]

        print(f"[Planner] Building plan for task {task_id}")
        publish(DECOMPOSER_CHANNEL, {"task_id": task_id, "steps": build_plan(description)})


if __name__ == "__main__":
    main()
