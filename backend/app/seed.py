"""Fictional one-day roster and cases; not a clinical dataset."""

from .schemas import Nurse, Principal, VisitCase

SLOTS = {"morning": (10, 12), "afternoon": (13, 15), "late": (15, 17)}
NURSES = (
    Nurse(
        id="N-01",
        name="Maya Chen",
        region="North",
        verified=True,
        slots=["morning", "afternoon", "late"],
    ),
    Nurse(
        id="N-02", name="Leah Patel", region="North", verified=False, slots=["morning", "afternoon"]
    ),
    Nurse(
        id="N-03", name="Avery Brooks", region="South", verified=True, slots=["afternoon", "late"]
    ),
    Nurse(id="N-04", name="Jordan Ellis", region="West", verified=False, slots=["morning", "late"]),
    Nurse(id="N-05", name="Sam Rivera", region="North", verified=True, slots=["afternoon", "late"]),
)
PERSONAS = {
    "coordinator": Principal(id="demo-coordinator", role="coordinator", display_name="Alex Morgan"),
    "fulfillment": Principal(id="demo-fulfillment", role="fulfillment", display_name="Taylor Reed"),
    "nurse": Principal(id="demo-nurse", role="nurse", scope="N-01", display_name="Maya Chen"),
    "patient": Principal(
        id="demo-patient", role="patient", scope="HV-101", display_name="Patient A"
    ),
}


def demo_cases() -> list[VisitCase]:
    base = {
        "delivery": "delivered",
        "temperature": "within_policy",
        "quality": "clear",
        "authorization": "verified",
    }
    rows = [
        {
            "id": "HV-101",
            "patient": "Patient A",
            "title": "Standard home visit",
            "region": "North",
            "slot": "morning",
        },
        {
            "id": "HV-102",
            "patient": "Patient B",
            "title": "Shipment delay",
            "region": "South",
            "slot": "afternoon",
            "delivery": "delayed",
        },
        {
            "id": "HV-103",
            "patient": "Patient C",
            "title": "Cold-chain exception",
            "region": "North",
            "slot": "afternoon",
            "temperature": "excursion",
            "quality": "hold",
        },
        {
            "id": "HV-104",
            "patient": "Patient D",
            "title": "Staffing exception",
            "region": "West",
            "slot": "late",
        },
        {
            "id": "HV-105",
            "patient": "Patient E",
            "title": "Authorization pending",
            "region": "North",
            "slot": "afternoon",
            "authorization": "pending",
        },
    ]
    return [VisitCase.model_validate({**base, **row}) for row in rows]
