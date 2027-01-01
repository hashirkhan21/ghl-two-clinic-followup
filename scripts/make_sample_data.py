"""Write samples/contacts.csv and samples/appointments.csv.

Every person here is invented. Emails use example.com and phone numbers use the
555-01xx range that is reserved for fiction. The first rows are hand-written edge
cases; the rest are generated with a fixed seed so the output never changes.
"""
from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

OUT = Path(__file__).resolve().parent.parent / "samples"
TZ = ZoneInfo("America/New_York")
AS_OF = datetime(2027, 1, 4, 10, 0, tzinfo=TZ)

C_FIELDS = ["id", "first_name", "last_name", "email", "phone", "source", "tags", "zip", "clinic",
            "preferred_location", "sms_consent", "email_opt_out", "sms_opted_out", "created_at", "last_activity_at"]
A_FIELDS = ["contact_id", "clinic", "type", "start", "status"]

FIRST = ["Ava", "Liam", "Maya", "Noah", "Ella", "Owen", "Zoe", "Evan", "Ruby", "Cole", "Nora", "Jude", "Iris", "Miles",
         "Lena", "Reid", "Cora", "Dean", "Tess", "Grant", "Vera", "Troy", "June", "Blake", "Hazel", "Wade"]
LAST = ["Sample", "Tester", "Demo", "Example", "Placeholder", "Fictional", "Mock", "Specimen"]


def ago(days: float, hour: int = 11) -> datetime:
    d = AS_OF - timedelta(days=days)
    return d.replace(hour=hour, minute=0)


def iso(d: datetime | None) -> str:
    return d.isoformat() if d else ""


def contact(i, first, last, *, phone="", email=None, source="", tags="", zip="", clinic="", pref="",
            sms="yes", email_out="no", sms_out="no", created=30, active=None):
    return {
        "id": f"c{i:03d}", "first_name": first, "last_name": last,
        "email": f"{first.lower()}.{last.lower()}{i}@example.com" if email is None else email,
        "phone": phone, "source": source, "tags": tags, "zip": zip, "clinic": clinic,
        "preferred_location": pref, "sms_consent": sms, "email_opt_out": email_out, "sms_opted_out": sms_out,
        "created_at": iso(ago(created)), "last_activity_at": iso(ago(active)) if active is not None else "",
    }


def appt(cid, clinic, kind, days_ago, status, hour=14):
    return {"contact_id": cid, "clinic": clinic, "type": kind, "start": iso(ago(days_ago, hour)), "status": status}


DS, CON = "discovery_session", "comprehensive_consultation"

contacts = [
    contact(1, "Ava", "Sample", phone="(937) 555-0101", source="Facebook Lead Ad", tags="Dayton;FB Lead", zip="45419", created=12),
    contact(2, "Liam", "Tester", phone="513-555-0102", email="", source="Instagram Lead Ad", tags="Cincy", zip="45202", created=9),
    contact(3, "Maya", "Demo", phone="937.555.0103", source="Website", tags="clinic-dayton", zip="45440", created=20),
    contact(4, "Noah", "Example", phone="5135550104", source="Facebook Lead Ad", pref="Cincinnati", zip="45241", created=40),
    contact(5, "Ella", "Placeholder", phone="513 555 0105", source="Referral", clinic="Cincinnati", zip="45069", created=120),
    contact(6, "Owen", "Fictional", phone="937-555-0106", source="Facebook Lead Ad", tags="DAYTON OH", zip="45459", created=25),
    contact(7, "Zoe", "Mock", phone="513-555-0107", source="Instagram Lead Ad", tags="cincinnati;instagram", zip="45209",
            sms="yes", sms_out="yes", email_out="yes", created=15),
    contact(8, "Maya", "Demo", phone="", email="MAYA.DEMO3@EXAMPLE.COM", source="Facebook Lead Ad", tags="fb", zip="45440", created=6),
    contact(9, "Evan", "Specimen", phone="937-555-0109", source="Facebook Lead Ad", tags="facebook", zip="45420",
            created=160, active=100),
    contact(10, "Ruby", "Sample", phone="513-555-0110", source="Website", zip="45230", created=700, active=650),
    contact(11, "Cole", "Tester", phone="937-555-0111", source="Instagram Lead Ad", tags="IG", zip="45429", created=10),
    contact(12, "Nora", "Demo", phone="614-555-0112", source="Website", zip="43215", created=80, active=70),
    contact(13, "Jude", "Example", phone="513-555-0113", source="Facebook Lead Ad", tags="Dayton", zip="45227", created=18),
    contact(14, "Iris", "Placeholder", phone="555-0114", email="iris.placeholder@example", source="Referral",
            clinic="dayton", zip="45402", created=70, active=60),
    contact(15, "Miles", "Fictional", phone="937-555-0115", source="Facebook Lead Ad", tags="fb-lead;kettering", zip="45429",
            sms="no", created=150, active=90),
]
appointments = [
    appt("c001", "dayton", DS, 3, "showed"),
    appt("c002", "cincinnati", DS, 1, "showed"),
    appt("c003", "dayton", DS, 5, "showed"), appt("c003", "dayton", CON, -4, "booked"),
    appt("c004", "cincinnati", DS, 20, "showed"),
    appt("c005", "cincinnati", DS, 90, "showed"),
    appt("c006", "dayton", DS, 2, "no_show"),
    appt("c007", "cincinnati", DS, 4, "showed"),
    appt("c011", "dayton", DS, 6, "showed"), appt("c011", "dayton", CON, 2, "cancelled"),
    appt("c013", "cincinnati", DS, 8, "showed"),
]

rng = random.Random(7)
sources = ["Facebook Lead Ad"] * 5 + ["Instagram Lead Ad"] * 3 + ["Website"] * 2 + ["Referral"]
for i in range(16, 76):
    clinic = rng.choice(["dayton", "dayton", "cincinnati", "cincinnati", "cincinnati"])
    area, zips = ("937", ["45402", "45419", "45429", "45440", "45459"]) if clinic == "dayton" else \
        ("513", ["45202", "45209", "45230", "45241", "45069"])
    tag_style = rng.choice(["", clinic, clinic.upper(), f"clinic-{clinic}", "cincy" if clinic == "cincinnati" else "dtn"])
    created = rng.randint(1, 85)
    contacts.append(contact(
        i, rng.choice(FIRST), rng.choice(LAST), phone=f"{area}-555-01{i % 100:02d}", source=rng.choice(sources),
        tags=tag_style, zip=rng.choice(zips), sms="yes" if rng.random() < 0.8 else "no", created=created,
    ))
    cid = f"c{i:03d}"
    roll = rng.random()
    if roll < 0.55:
        ds_day = rng.randint(0, created - 1) if created > 1 else 0
        status = rng.choices(["showed", "no_show", "booked"], [0.75, 0.15, 0.10])[0]
        if status == "booked":
            ds_day = -rng.randint(1, 6)
        appointments.append(appt(cid, clinic, DS, ds_day, status))
        if status == "showed" and rng.random() < 0.5:
            con_day = ds_day - rng.randint(2, 10)
            appointments.append(appt(cid, clinic, CON, con_day, "showed" if con_day > 0 else "booked"))


def write(path: Path, fields: list[str], rows: list[dict]) -> None:
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    write(OUT / "contacts.csv", C_FIELDS, contacts)
    write(OUT / "appointments.csv", A_FIELDS, appointments)
    print(f"{len(contacts)} contacts, {len(appointments)} appointments, as of {AS_OF.isoformat()}")
