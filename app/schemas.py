from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, ConfigDict, field_validator


class IssueType(str, Enum):
    login = "login"
    payment = "payment"
    content = "content"
    bug = "bug"
    exam_confusion = "exam_confusion"
    other = "other"


class Severity(str, Enum):
    P0 = "P0"
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"


class UserEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event: str = Field(min_length=1, max_length=80)
    ts: datetime
    metadata: Dict[str, Any] = Field(default_factory=dict)


class LogLine(BaseModel):
    model_config = ConfigDict(extra="forbid")

    service: str = Field(min_length=1, max_length=50)
    level: str = Field(min_length=1, max_length=10)
    code: Optional[str] = Field(default=None, max_length=40)
    msg: str = Field(min_length=1, max_length=400)
    ts: datetime


class Ticket(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket_id: str = Field(min_length=3, max_length=60)
    user_id_hash: str = Field(min_length=8, max_length=128)
    timestamp: datetime

    free_text: str = Field(min_length=3, max_length=5000)

    app_version: str = Field(min_length=1, max_length=30)
    platform: str = Field(min_length=1, max_length=20)
    locale: str = Field(min_length=2, max_length=10)

    exam_context: Optional[str] = Field(default=None, max_length=30)
    module: Optional[str] = Field(default=None, max_length=60)

    user_events: List[UserEvent] = Field(default_factory=list)
    logs: List[LogLine] = Field(default_factory=list)

    @field_validator("platform")
    @classmethod
    def platform_known(cls, v: str) -> str:
        allowed = {"ios", "android", "web"}
        v2 = v.strip().lower()
        if v2 not in allowed:
            raise ValueError(f"platform must be one of {sorted(allowed)}")
        return v2

    @field_validator("locale")
    @classmethod
    def locale_shape(cls, v: str) -> str:
        v2 = v.strip()
        if len(v2) < 2:
            raise ValueError("locale too short")
        return v2


class RetrievedDoc(BaseModel):
    model_config = ConfigDict(extra="forbid")

    doc_id: str
    source: str
    title: str
    snippet: str
    score: float


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    telemetry_summary: str
    key_log_lines: List[str] = Field(default_factory=list)
    retrieved_docs: List[RetrievedDoc] = Field(default_factory=list)


class TriageResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket_id: str
    issue_type: IssueType
    severity: Severity
    confidence: float

    action_plan: List[str]
    escalation_required: bool
    escalation_reason: Optional[str] = None

    evidence: Evidence

    @field_validator("escalation_reason")
    @classmethod
    def reason_required_if_escalate(cls, v, info):
        esc = info.data.get("escalation_required")
        if esc and (v is None or not str(v).strip()):
            raise ValueError(
                "escalation_reason required when escalation_required=True"
            )
        return v
