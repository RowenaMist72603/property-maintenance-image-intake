from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from .infrai_client import InfraiClient, InfraiError
from .maintenance_workflow import MaintenanceWorkflow
from .models import MaintenanceIntakeResult, MaintenanceRequest, Priority


gateway = InfraiClient()
workflow = MaintenanceWorkflow(gateway)


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    await gateway.close()


app = FastAPI(title="Property image intake", lifespan=lifespan)


@app.post("/maintenance/images", response_model=MaintenanceIntakeResult)
async def upload_maintenance_image(
    image: UploadFile = File(),
    property_id: str = Form(),
    unit: str = Form(),
    summary: str = Form(),
    priority: Priority = Form(),
) -> MaintenanceIntakeResult:
    request = MaintenanceRequest(
        property_id=property_id, unit=unit, summary=summary, priority=priority
    )
    content = await image.read()
    content_type = image.content_type or "application/octet-stream"
    try:
        return await workflow.accept_image(
            request, image.filename or "maintenance-image", content_type, content
        )
    except InfraiError as exc:
        status = exc.status_code if 400 <= exc.status_code < 500 else 502
        raise HTTPException(
            status_code=status, detail={"code": exc.code, "error": exc.detail}
        ) from exc
