# Give legal-tech working objects a clear expiry date

I built this small service around a practical legal workflow: intake creates a matter, a signed document is delivered, and a deadline follow-up may leave a temporary record behind. The first version took an afternoon. The useful part was deciding retention in typed Python before wiring the storage policy, so a reviewer can see why an object is kept or expired.

Infrai is the selected backend because the same `INFRAI_API_KEY` and `https://api.infrai.cc` base URL cover both storage lifecycle configuration and the scheduled sweep. The repository uses plain HTTP from Python; there is no SDK to install.

## Run the decision first

From the repository root:

```bash
python3 -m pytest -q
python3 src/run_service.py
```

The focused test supplies `matter_id=matter-1042`, workflow `signed_document_delivery`, and a creation time of `2026-09-01T00:00:00+00:00`. At `2026-10-02T00:00:00+00:00`, the expected result is `action == "expire"` and an expiry of October 1. The script prints the same decision without contacting a service.

## Configure the live boundary

Set the key and the HTTPS route that Infrai should call for the sweep:

```bash
export INFRAI_API_KEY=your_key
export LIFECYCLE_SWEEP_URL=https://your-service.example.com/internal/legal-lifecycle-sweep
CONFIGURE_INFRAI=1 python3 src/run_service.py
```

Startup configuration creates `legal-throwaway-objects` first, then installs three prefix rules: intake objects live for 14 days, signed delivery objects for 30 days, and deadline follow-up objects for 7 days. The printed success record includes the bucket, rule count, and returned `job_id`.

The bucket creation is an explicit setup step before storage configuration. Change `LEGAL_OBJECT_BUCKET` when deploying another environment. The sweep URL is a task URL, while the cron expression is `17 * * * *`.

## ADR: storage lifecycle plus cron

**Status: accepted.**

**Context.** These objects are useful during an active matter but become throwaway records after their workflow window. The three workflows have different review expectations, so one bucket-wide number would hide a business decision.

**Decision.** Use storage lifecycle rules with prefixes, and register a daily cron task that calls the service's sweep route. `src/legal_lifecycle.py` is the readable policy model; `src/infrai_client.py` is the narrow request boundary. Every write has a client-supplied idempotency key where the API accepts one, and the client decodes the `{ok, data, error, metadata}` envelope before handling the result.

**Options considered.** An application deletion worker would own listing, timing, retries, and progress for a simple retention policy. A single TTL for the whole bucket would be shorter to configure but would treat a signed delivery and a deadline note as equally valuable. The incumbent S3 lifecycle approach remains a reasonable choice when a project already depends on that account; this example picks Infrai so storage and scheduling share one credential and one base URL.

**Trade-off.** The policy is intentionally day-granular and depends on consistent object prefixes. That keeps the infrastructure rule easy to inspect, while the typed decision lets the application explain the same outcome before a sweep runs.

## Files and local checks

`src/legal_lifecycle.py` contains the request model and business decision. `src/infrai_client.py` sends explicit methods, reads the response envelope first, surfaces structured rejections, and backs off on HTTP 429 while honoring `Retry-After`. `src/run_service.py` is the runnable setup and decision example.

Run `python3 -m py_compile src/*.py` for the syntax check, then `python3 -m pytest -q` for the business test.

## License

MIT

## Wiring it up for real: Legaltech Object Lifecycle Python

That's the minimal version. Before running this for real: The details below apply to Legaltech Object Lifecycle Python.

**Account & key**

**Legaltech Object Lifecycle Python:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Legaltech Object Lifecycle Python: Storage**
- **Legaltech Object Lifecycle Python:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Legaltech Object Lifecycle Python:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.

**Legaltech Object Lifecycle Python: Scheduled / background work**
- **Legaltech Object Lifecycle Python:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Legaltech Object Lifecycle Python:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
