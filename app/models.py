"""Plain data shapes for a GoHighLevel contact export and its appointments."""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "config" / "clinics.json"

DISCOVERY = "discovery_session"
CONSULT = "comprehensive_consultation"


def _yes(value: str) -> bool:
    return (value or "").strip().lower() in {"yes", "y", "true", "1"}


def _dt(value: str) -> datetime | None:
    value = (value or "").strip()
    return datetime.fromisoformat(value) if value else None


@dataclass
class Contact:
    id: str
    first_name: str
    last_name: str
    email: str
    phone: str
    source: str
    tags: list[str]
    zip: str
    clinic: str
    preferred_location: str
    sms_consent: bool
    email_opt_out: bool
    sms_opted_out: bool
    created_at: datetime
    last_activity_at: datetime | None

    @classmethod
    def from_row(cls, row: dict[str, str]) -> Contact:
        return cls(
            id=row["id"].strip(),
            first_name=row.get("first_name", "").strip(),
            last_name=row.get("last_name", "").strip(),
            email=row.get("email", "").strip(),
            phone=row.get("phone", "").strip(),
            source=row.get("source", "").strip(),
            tags=[t.strip() for t in row.get("tags", "").split(";") if t.strip()],
            zip=row.get("zip", "").strip(),
            clinic=row.get("clinic", "").strip(),
            preferred_location=row.get("preferred_location", "").strip(),
            sms_consent=_yes(row.get("sms_consent", "")),
            email_opt_out=_yes(row.get("email_opt_out", "")),
            sms_opted_out=_yes(row.get("sms_opted_out", "")),
            created_at=_dt(row["created_at"]),
            last_activity_at=_dt(row.get("last_activity_at", "")),
        )


@dataclass
class Appointment:
    contact_id: str
    clinic: str
    type: str
    start: datetime
    status: str  # booked | showed | no_show | cancelled

    @classmethod
    def from_row(cls, row: dict[str, str]) -> Appointment:
        return cls(
            contact_id=row["contact_id"].strip(),
            clinic=row.get("clinic", "").strip().lower(),
            type=row["type"].strip(),
            start=_dt(row["start"]),
            status=row["status"].strip().lower(),
        )


@dataclass
class Dataset:
    contacts: list[Contact]
    appointments: list[Appointment]
    by_contact: dict[str, list[Appointment]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for appt in sorted(self.appointments, key=lambda a: a.start):
            self.by_contact.setdefault(appt.contact_id, []).append(appt)


def load_config(path: Path | str = DEFAULT_CONFIG) -> dict:
    return json.loads(Path(path).read_text())


def load_dataset(contacts_csv: Path | str, appointments_csv: Path | str) -> Dataset:
    with open(contacts_csv, newline="") as f:
        contacts = [Contact.from_row(r) for r in csv.DictReader(f)]
    with open(appointments_csv, newline="") as f:
        appointments = [Appointment.from_row(r) for r in csv.DictReader(f)]
    return Dataset(contacts, appointments)
