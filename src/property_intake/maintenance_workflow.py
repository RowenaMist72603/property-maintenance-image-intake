from datetime import UTC, date, datetime, timedelta
from pathlib import PurePosixPath
from typing import Any
from uuid import uuid4

from .models import (
    ImageVariant,
    InspectionReminder,
    MaintenanceIntakeResult,
    MaintenanceRequest,
    Priority,
    StoredAsset,
)
def variant_dimensions(priority: Priority) -> tuple[int, int]:
    """Urgent requests retain more visual detail for diagnosis."""
    if priority is Priority.URGENT:
        return 1600, 1200
    return 960, 720


def reminder_for(request: MaintenanceRequest, today: date) -> InspectionReminder:
    lead_days = 1 if request.priority is Priority.URGENT else 7
    return InspectionReminder(
        property_id=request.property_id,
        due_on=today + timedelta(days=lead_days),
        reason=f"Inspect unit {request.unit}: {request.summary}",
    )


class MaintenanceWorkflow:
    def __init__(self, infrai: Any, bucket: str = "property-maintenance") -> None:
        self.infrai = infrai
        self.bucket = bucket
        self._bucket_ready = False

    async def _ensure_bucket(self) -> None:
        if not self._bucket_ready:
            await self.infrai.create_bucket(self.bucket)
            self._bucket_ready = True

    async def accept_image(
        self,
        request: MaintenanceRequest,
        filename: str,
        content_type: str,
        content: bytes,
    ) -> MaintenanceIntakeResult:
        await self._ensure_bucket()
        request_id = uuid4().hex
        clean_name = PurePosixPath(filename).name
        object_key = f"{request.property_id}/{request_id}/{clean_name}"
        await self.infrai.put_object(
            self.bucket,
            object_key,
            content,
            content_type,
            idempotency_key=request_id,
        )

        width, height = variant_dimensions(request.priority)
        resized = await self.infrai.resize_image(
            content, clean_name, content_type, width, height
        )
        compressed = await self.infrai.compress_image(content, clean_name, content_type)
        now = datetime.now(UTC)
        return MaintenanceIntakeResult(
            request_id=request_id,
            accepted_at=now,
            original=StoredAsset(object_key=object_key, content_type=content_type),
            variants=[
                ImageVariant(
                    kind="diagnostic-webp", width=width, height=height, result=resized
                ),
                ImageVariant(kind="compressed-original", result=compressed),
            ],
            inspection_reminder=reminder_for(request, now.date()),
        )
