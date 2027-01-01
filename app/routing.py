"""Decide which clinic a contact belongs to, and say why.

Order of evidence, strongest first:
1. the contact's own clinic field
2. the clinic of their most recent appointment (where they actually went)
3. the "preferred location" answer on a Facebook or Instagram lead form
4. a clinic tag already on the contact ("Cincy", "clinic-dayton", ...)
5. their ZIP code (450-452 Cincinnati area, 453-454 Dayton area)

Anything that matches none of these goes to a staff review queue rather than a guess.
"""
from __future__ import annotations

from dataclasses import dataclass

from .models import Appointment, Contact
from .normalize import clinic_from_text

UNASSIGNED_TAG = "clinic-unassigned"


@dataclass
class Route:
    clinic: str | None
    reason: str
    conflict: str = ""


def route(contact: Contact, appointments: list[Appointment], clinics: dict) -> Route:
    found: list[tuple[str, str]] = []

    c = clinic_from_text(contact.clinic, clinics)
    if c:
        found.append((c, "clinic field"))
    booked = [a for a in appointments if a.clinic in clinics]
    if booked:
        found.append((booked[-1].clinic, "latest appointment"))
    c = clinic_from_text(contact.preferred_location, clinics)
    if c:
        found.append((c, "lead form answer"))
    for tag in contact.tags:
        c = clinic_from_text(tag, clinics)
        if c:
            found.append((c, f"tag '{tag}'"))
            break
    z = contact.zip[:3]
    for key, cfg in clinics.items():
        if z and z in cfg["zip_prefixes"]:
            found.append((key, f"ZIP {contact.zip}"))
            break

    if not found:
        return Route(None, "no clinic evidence")
    clinic, reason = found[0]
    others = sorted({k for k, _ in found if k != clinic})
    conflict = f"also points to {', '.join(others)}" if others else ""
    return Route(clinic, reason, conflict)
