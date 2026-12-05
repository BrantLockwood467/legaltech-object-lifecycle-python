"""Configure the bucket and schedule, or print a local decision."""

from datetime import datetime, timezone
import os

from infrai_client import InfraiClient
from legal_lifecycle import MatterRequest, decide_retention


BUCKET = os.environ.get("LEGAL_OBJECT_BUCKET", "legal-throwaway-objects")
SWEEP_URL = os.environ.get("LIFECYCLE_SWEEP_URL", "https://example.com/internal/legal-lifecycle-sweep")


def configure() -> None:
    client = InfraiClient()
    client.create_bucket(BUCKET)
    rules = [
        {"prefix": "matters/intake/", "expire_days": 14},
        {"prefix": "matters/signed/", "expire_days": 30},
        {"prefix": "matters/deadline/", "expire_days": 7},
    ]
    client.set_lifecycle(BUCKET, rules, f"legal-lifecycle-v1:{BUCKET}")
    schedule = client.schedule_sweep(SWEEP_URL)
    print({"bucket": BUCKET, "rule_count": len(rules), "job_id": schedule["job_id"]})


def main() -> None:
    request = MatterRequest(
        matter_id="matter-1042",
        workflow="signed_document_delivery",
        object_key="matters/signed/matter-1042/agreement.pdf",
        created_at=datetime(2026, 9, 1, tzinfo=timezone.utc),
    )
    decision = decide_retention(request, datetime(2026, 10, 2, tzinfo=timezone.utc))
    print({"matter_id": decision.matter_id, "action": decision.action, "expires_at": decision.expires_at.isoformat()})
    if os.environ.get("CONFIGURE_INFRAI") == "1":
        configure()


if __name__ == "__main__":
    main()
