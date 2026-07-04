# config.py
# Centralized env-driven settings for every process in this repo.

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # optional

ROOT = Path(__file__).resolve().parent

# Storage
DB_PATH = os.environ.get("DB_PATH", str(ROOT / "orchestrator.db"))

# Redis
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

# Recovery
MAX_RETRIES          = int(os.environ.get("MAX_RETRIES", "3"))
BASE_BACKOFF_SECONDS = int(os.environ.get("BASE_BACKOFF_SECONDS", "2"))

# Executor
FAILURE_PROBABILITY = float(os.environ.get("FAILURE_PROBABILITY", "0.1"))
EXECUTION_DELAY_MIN = float(os.environ.get("EXECUTION_DELAY_MIN", "0.5"))
EXECUTION_DELAY_MAX = float(os.environ.get("EXECUTION_DELAY_MAX", "2.0"))
