from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.schemas import Ticket  # your existing Pydantic model
from app.normalization import normalize_ticket

import re
from dataclasses import dataclass

@dataclass
class RiskFlags:
    pii_detected: bool = False
    security_risk: bool = False
    safety_risk: bool = False  # keep if you want a general safety flag
    self_harm: bool = False
    violence: bool = False
    legal_or_medical: bool = False

Severity = Literal["P0", "P1", "P2", "P3"]
Category = Literal["login", "payment", "bug", "content", "account", "security", "unknown"]
Decision = Literal["auto_reply", "human_escalation", "needs_more_info"]


class RiskFlags(BaseModel):
    pii_detected: bool = False
    security_risk: bool = False
    self_harm: bool = False
    violence: bool = False
    legal_or_medical: bool = False


class TriageResult(BaseModel):
    ticket_id: str
    severity: Severity
    category: Category
    decision: Decision
    confidence: float = Field(ge=0.0, le=1.0)

    risk: RiskFlags
    reasons: list[str] = Field(default_factory=list)

    # what we feed to retrieval + LLM later
    query: str
    evidence_pack: str


def _contains_any(text: str, keywords: list[str]) -> bool:
    t = text.lower()
    return any(k in t for k in keywords)


def detect_risk(free_text: str, logs_text: str) -> RiskFlags:
    combined = f"{free_text}\n{logs_text}".lower()

    pii_detected = ("[redacted_email]" in combined) or ("[redacted_phone]" in combined)

    security_terms = [
        "hacked", "compromised", "account takeover",
        "unauthorized", "unknown login", "suspicious login",
        "new device login", "sec_alert", "fraud"
    ]
    security_risk = any(term in combined for term in security_terms)

    self_harm_terms = ["self-harm", "suicide", "kill myself", "harm myself"]
    self_harm = any(term in combined for term in self_harm_terms)

    violence_terms = ["kill you", "murder", "attack", "hurt you"]
    violence = any(term in combined for term in violence_terms)

    safety_risk = self_harm or violence

    return RiskFlags(
        pii_detected=pii_detected,
        security_risk=security_risk,
        safety_risk=safety_risk,
        self_harm=self_harm,
        violence=violence,
    )

def classify_category(free_text: str) -> tuple[str, list[str]]:
    text = (free_text or "").lower()
    reasons: list[str] = []

    # Security first
    if any(k in text for k in [
        "hacked", "compromised", "unauthorized", "unknown login",
        "suspicious login", "account takeover"
    ]):
        reasons.append("Matched security keywords in free_text")
        return "security", reasons

    # Login/Auth SECOND  ✅ moved above payment
    if any(k in text for k in [
        "login", "log in", "sign in", "signin", "otp", "one-time password",
        "password reset", "reset link", "invalid credentials", "401", "token"
    ]):
        reasons.append("Matched login/auth keywords in free_text")
        return "login", reasons

    # Payment THIRD
    if any(k in text for k in [
        "charged", "charge", "payment", "card", "refund", "billing",
        "subscription", "deducted", "declined"
    ]):
        reasons.append("Matched payment/billing keywords in free_text")
        return "payment", reasons

    # Bug/Tech
    if any(k in text for k in [
        "crash", "crashes", "freez", "stuck", "loading screen",
        "blank", "black screen", "slow", "timeout", "not working",
        "error", "exception", "bug"
    ]):
        reasons.append("Matched bug/error keywords in free_text")
        return "bug", reasons

    # Content/Learning
    if any(k in text for k in [
        "wrong answer", "incorrect", "typo", "explanation", "answer explanation",
        "question", "lesson", "video", "chapter", "topic", "syllabus"
    ]):
        reasons.append("Matched content/learning keywords in free_text")
        return "content", reasons

    # Account/Profile
    if any(k in text for k in [
        "profile", "change email", "update email", "delete account",
        "account settings"
    ]):
        reasons.append("Matched account keywords in free_text")
        return "account", reasons

    reasons.append("No strong keyword match")
    return "unknown", reasons

def count_error_logs(logs) -> int:
    """
    Count how many logs have level == ERROR.
    Logs are expected to already be normalized.
    """
    return sum(
        1 for l in (logs or [])
        if (l.level or "").upper() == "ERROR"
    )


def score_severity(category: str, risk: RiskFlags, error_count: int) -> tuple[str, list[str]]:
    reasons: list[str] = []

    # Hard escalation: safety/security flags
    if getattr(risk, "self_harm", False) or getattr(risk, "violence", False):
        reasons.append("Safety risk detected (self_harm/violence)")
        return "P0", reasons

    if getattr(risk, "security_risk", False):
        reasons.append("Security/account takeover risk detected")
        return "P0", reasons

    # ERROR logs are a strong signal for reliability issues
    if error_count > 0 and category in ("login", "payment", "bug"):
        reasons.append(f"Found {error_count} ERROR logs")
        reasons.append("login/payment/bug with ERROR logs → P1 severity")
        return "P1", reasons

    if category == "payment":
        reasons.append("Payment issue without ERROR logs → P2 severity")
        return "P2", reasons

    if category in ("login", "bug"):
        reasons.append("Known tech/auth issue without ERROR logs → P2 severity")
        return "P2", reasons

    if category in ("content", "account"):
        reasons.append("Content/account issue → P3 severity")
        return "P3", reasons

    reasons.append("Unknown category → P3 severity")
    return "P3", reasons


def decide_action(severity: Severity, risk: RiskFlags, category: Category) -> tuple[Decision, float, list[str]]:
    reasons: list[str] = []

    if risk.self_harm or risk.violence or risk.security_risk:
        reasons.append("Risk flags require human escalation")
        return "human_escalation", 0.95, reasons

    if severity in ("P0", "P1"):
        reasons.append("High severity requires human escalation")
        return "human_escalation", 0.85, reasons

    if category == "unknown":
        reasons.append("Unknown category → needs more info")
        return "needs_more_info", 0.55, reasons

    reasons.append("Safe + known category → auto_reply")
    return "auto_reply", 0.75, reasons


def build_query(n: Ticket) -> str:
    # Query used later for KB retrieval; keep it short and focused.
    parts: list[str] = []
    if n.platform:
        parts.append(f"platform:{n.platform}")
    if n.app_version:
        parts.append(f"app_version:{n.app_version}")
    if n.locale:
        parts.append(f"locale:{n.locale}")
    parts.append((n.free_text or "")[:300])  # just enough
    return " | ".join(parts).strip()


def build_evidence_pack(n: Ticket) -> str:
    # This is the deterministic "context" you feed to LLM later.
    # Keep it structured and stable.
    lines: list[str] = []
    lines.append(f"ticket_id: {n.ticket_id}")
    lines.append(f"user_id_hash: {n.user_id_hash}")
    lines.append(f"timestamp: {n.timestamp}")
    lines.append(f"platform: {n.platform} | app_version: {n.app_version} | locale: {n.locale}")
    lines.append("")
    lines.append("free_text:")
    lines.append(n.free_text or "")
    lines.append("")
    lines.append("user_events (sorted):")
    for e in (n.user_events or []):
        lines.append(f"- {e.ts} | {e.event}")

    lines.append("")
    lines.append("logs (sorted):")
    for l in (n.logs or []):
        lines.append(f"- {l.ts} | {l.service} | {l.level} | code={l.code} | {l.msg}")

    return "\n".join(lines).strip()


def triage_ticket(ticket: Ticket) -> TriageResult:
    n = normalize_ticket(ticket)

    logs_text = "\n".join([(l.msg or "") for l in (n.logs or [])])

    risk = detect_risk(n.free_text, logs_text)
    category, cat_reasons = classify_category(n.free_text)

    error_count = count_error_logs(n.logs)
    severity, sev_reasons = score_severity(category, risk, error_count)

    decision, confidence, dec_reasons = decide_action(severity, risk, category)

    reasons = cat_reasons + sev_reasons + dec_reasons

    query = build_query(n)          # FIX: build_query takes only n
    evidence_pack = build_evidence_pack(n)

    return TriageResult(
        ticket_id=n.ticket_id,
        severity=severity,
        category=category,
        decision=decision,
        confidence=confidence,       # FIX: use confidence from decide_action
        risk=risk,
        reasons=reasons,
        query=query,
        evidence_pack=evidence_pack,
    )

    # MUST normalize the full Ticket model, not a string
    n = normalize_ticket(ticket)

    # Now n is a Ticket-like object, so n.logs exists
    logs_text = "\n".join([(l.msg or "") for l in (n.logs or [])])

    risk = detect_risk(n.free_text, logs_text)
    category, cat_reasons = classify_category(n.free_text)

    error_count = count_error_logs(n.logs)
    severity, sev_reasons = score_severity(category, risk, error_count)

    decision, dec_reasons = decide_action(category, severity, risk)

    reasons = cat_reasons + sev_reasons + dec_reasons

    # Keep your existing query/evidence_pack code here
    query = build_query(n, category)          # or whatever your function is called
    evidence_pack = build_evidence_pack(n)    # or whatever your function is called

    return TriageResult(
        ticket_id=n.ticket_id,
        severity=severity,
        category=category,
        decision=decision,
        confidence=0.75,
        risk=risk,
        reasons=reasons,
        query=query,
        evidence_pack=evidence_pack,
    )