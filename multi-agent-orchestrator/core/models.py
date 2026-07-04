from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List


class TaskStatus(str, Enum):
    PENDING = "PENDING"
    PLANNING = "PLANNING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class StepStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


def _utcnow():
    return datetime.now(timezone.utc)


@dataclass
class Step:
    id: str
    name: str
    command: str
    status: StepStatus = StepStatus.PENDING
    metadata: Dict = field(default_factory=dict)


@dataclass
class Plan:
    id: str
    task_id: str
    steps: List[Step]
    created_at: datetime = field(default_factory=_utcnow)


@dataclass
class Task:
    id: str
    description: str
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = field(default_factory=_utcnow)
    updated_at: datetime = field(default_factory=_utcnow)
