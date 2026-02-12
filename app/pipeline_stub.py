from app.schemas import (
    Evidence,
    IssueType,
    RetrievedDoc,
    Severity,
    Ticket,
    TriageResult,
)


def triage_stub(ticket: Ticket) -> TriageResult:
    text = ticket.free_text.lower()

    if "payment" in text:
        issue_type = IssueType.payment
        severity = Severity.P1
        confidence = 0.75
        escalate = True
        reason = "Payment issue needs human verification."
        action_plan = [
            "Collect transaction reference.",
            "Check payment logs.",
            "Escalate to billing team."
        ]
    elif "login" in text or "otp" in text:
        issue_type = IssueType.login
        severity = Severity.P2
        confidence = 0.7
        escalate = False
        reason = None
        action_plan = [
            "Verify user email or phone.",
            "Resend OTP.",
            "Try password reset."
        ]
    else:
        issue_type = IssueType.other
        severity = Severity.P3
        confidence = 0.5
        escalate = True
        reason = "Unclear issue."
        action_plan = [
            "Ask for more details.",
            "Escalate to human support."
        ]

    evidence = Evidence(
        telemetry_summary="basic telemetry summary",
        key_log_lines=[],
        retrieved_docs=[]
    )

    return TriageResult(
        ticket_id=ticket.ticket_id,
        issue_type=issue_type,
        severity=severity,
        confidence=confidence,
        action_plan=action_plan,
        escalation_required=escalate,
        escalation_reason=reason,
        evidence=evidence,
    )
