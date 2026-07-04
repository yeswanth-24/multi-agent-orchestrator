import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json

from utils.redis_client import get_redis


redis = get_redis()


PLANNER_CHANNEL    = "planner_tasks"
DECOMPOSER_CHANNEL = "decomposer_tasks"
EXECUTOR_CHANNEL   = "executor_steps"
MONITOR_CHANNEL    = "monitor_events"
RECOVERY_CHANNEL   = "recovery_events"


def publish(channel: str, payload: dict):
    redis.publish(channel, json.dumps(payload))


def subscribe(channel: str):
    pubsub = redis.pubsub()
    pubsub.subscribe(channel)
    return pubsub
