"""Typed legal-tech intake and retention decision."""

from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class MatterRequest:
    matter_id: str
    workflow: str
    object_key: str
    created_at: datetime


@dataclass(frozen=True)
class RetentionDecision:
    matter_id: str
    action: str
    expires_at: datetime
    reason: str


TTL_DAYS = {"matter_intake": 14, "signed_document_delivery": 30, "deadline_follow_up": 7}


def decide_retention(request: MatterRequest, now: datetime) -> RetentionDecision:
    if request.workflow not in TTL_DAYS:
        raise ValueError("workflow must be matter_intake, signed_document_delivery, or deadline_follow_up")
    expires_at = request.created_at + timedelta(days=TTL_DAYS[request.workflow])
    expired = now >= expires_at
    return RetentionDecision(
        matter_id=request.matter_id,
        action="expire" if expired else "retain",
        expires_at=expires_at,
        reason=f"{request.workflow} retention is {TTL_DAYS[request.workflow]} days",
    )
