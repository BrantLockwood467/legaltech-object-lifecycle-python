from datetime import datetime, timezone

from src.legal_lifecycle import MatterRequest, decide_retention


def test_signed_delivery_expires_after_thirty_days() -> None:
    request = MatterRequest(
        matter_id="matter-1042",
        workflow="signed_document_delivery",
        object_key="matters/signed/matter-1042/agreement.pdf",
        created_at=datetime(2026, 9, 1, tzinfo=timezone.utc),
    )

    decision = decide_retention(request, datetime(2026, 10, 2, tzinfo=timezone.utc))

    assert decision.action == "expire"
    assert decision.expires_at.isoformat() == "2026-10-01T00:00:00+00:00"
