import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.models import Appointment, Contact, Dataset, load_config, load_dataset  # noqa: E402

TZ = ZoneInfo("America/New_York")
AS_OF = datetime(2027, 1, 4, 10, 0, tzinfo=TZ)


@pytest.fixture
def config():
    return load_config()


@pytest.fixture
def sample():
    return load_dataset(ROOT / "samples" / "contacts.csv", ROOT / "samples" / "appointments.csv")


def make_contact(cid="x1", **kw) -> Contact:
    base = dict(
        id=cid, first_name="Test", last_name="Person", email=f"{cid}@example.com", phone="937-555-0100",
        source="Facebook Lead Ad", tags=[], zip="", clinic="", preferred_location="", sms_consent=True,
        email_opt_out=False, sms_opted_out=False, created_at=datetime(2026, 12, 1, 9, tzinfo=TZ), last_activity_at=None,
    )
    base.update(kw)
    return Contact(**base)


def make_appt(cid, kind, start, status, clinic="dayton") -> Appointment:
    return Appointment(cid, clinic, kind, start, status)


def dataset(contacts, appts=()):
    return Dataset(list(contacts), list(appts))
