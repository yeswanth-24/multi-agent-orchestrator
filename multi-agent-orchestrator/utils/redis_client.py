# redis_client.py
# Thin wrapper around redis.Redis that respects REDIS_URL from config.

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import redis

from config import REDIS_URL


def get_redis():
    """Return a Redis client built from REDIS_URL."""
    return redis.Redis.from_url(REDIS_URL, decode_responses=True)
