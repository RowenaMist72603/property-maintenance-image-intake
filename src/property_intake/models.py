from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class Priority(StrEnum):
    ROUTINE = "routine"
    URGENT = "urgent"


class MaintenanceRequest(BaseModel):
    property_id: str = Field(min_length=1)
    unit: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    priority: Priority


class TenantDocument(BaseModel):
    tenant_id: str = Field(min_length=1)
    category: str = Field(min_length=1)
    object_key: str


class InspectionReminder(BaseModel):
    property_id: str
    due_on: date
    reason: str


class StoredAsset(BaseModel):
    object_key: str
    content_type: str


class ImageVariant(BaseModel):
    kind: str
    width: int | None = None
    height: int | None = None
    result: dict[str, object]


class MaintenanceIntakeResult(BaseModel):
    request_id: str
    accepted_at: datetime
    original: StoredAsset
    variants: list[ImageVariant]
    inspection_reminder: InspectionReminder
