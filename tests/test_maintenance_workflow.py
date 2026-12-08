from datetime import date

from property_intake.maintenance_workflow import reminder_for, variant_dimensions
from property_intake.models import MaintenanceRequest, Priority


def test_urgent_leak_keeps_diagnostic_detail_and_prompts_next_day_inspection() -> None:
    request = MaintenanceRequest(
        property_id="cedar-court",
        unit="4B",
        summary="Water collecting below kitchen sink",
        priority=Priority.URGENT,
    )

    assert variant_dimensions(request.priority) == (1600, 1200)
    reminder = reminder_for(request, date(2026, 9, 13))
    assert reminder.due_on == date(2026, 9, 14)
    assert reminder.reason == "Inspect unit 4B: Water collecting below kitchen sink"
