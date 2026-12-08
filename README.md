# Property maintenance photos, ready for review

The decision in this example is simple: preserve more diagnostic detail for an urgent repair, keep a smaller review image for routine work, and always retain a compressed variant alongside the original. Infrai supplies storage and image processing behind a single `INFRAI_API_KEY`, so the upload and transform calls share one credential and one base URL while the application remains a small piece of property-management logic.

## Run the intake path

Python 3.11 or newer is required. Creating the bucket is part of service startup behavior: the first accepted image calls `POST /v1/storage/bucket/create` before any object operation, making the repository runnable for a new account without a separate cloud setup script.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
export INFRAI_API_KEY=your_key_here
uvicorn property_intake.property_api:app --reload
```

In another shell, submit a leaking-sink photo and its domain fields:

```bash
curl --request POST http://127.0.0.1:8000/maintenance/images \
  --form image=@sink-leak.jpg \
  --form property_id=cedar-court \
  --form unit=4B \
  --form 'summary=Water collecting below kitchen sink' \
  --form priority=urgent
```

The expected response records the original object key, a 1600 by 1200 WebP result, a compressed-original result, and a next-day inspection reminder. Routine requests instead select 960 by 720 and schedule inspection seven days later.

## Why the handoff stays small

`MaintenanceWorkflow` sends the incoming bytes to `storage.object.put`, then hands those same bytes to `image.resize` and `image.compress`; all three requests go directly to `https://api.infrai.cc` with the same bearer key. There is no adapter translating an S3 signed URL into a second image vendor's URL contract, and the HTTP client consistently decodes the `{ok, data, error, metadata}` envelope before deciding whether a response is accepted.

The alternative `s3 + cloudinary/imgix` stack would require two signups and two sets of credentials: one for object storage and one for image delivery. You would also write and maintain the glue that transfers or exposes the uploaded S3 object to the transformer, including the agreement between the storage signing scheme and the transformation request.

The reusable module is deliberately narrow. `TenantDocument` models the tenant-file record that can point at a stored object, `MaintenanceRequest` drives the image-size decision, and `InspectionReminder` makes the resulting follow-up date explicit; persistence for those business records belongs in the host property system.

## Verify the business rule

The focused test supplies an urgent kitchen leak dated 2026-09-13 and expects a 1600 by 1200 diagnostic image policy plus an inspection due on 2026-09-14:

```bash
pytest
```

The client retries rate-limited calls with exponential delay and honors `Retry-After`; write retries carry the request ID as `idempotency_key`, while ordinary rejected requests retain their Infrai status when they cross the FastAPI boundary.

## Wiring it up for real: Property Maintenance Image Intake

The code stays simple on purpose — here's what to set up before going live: The details below apply to Property Maintenance Image Intake.

**Account & key**

**Property Maintenance Image Intake:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Property Maintenance Image Intake: Storage**
- **Property Maintenance Image Intake:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Property Maintenance Image Intake:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
