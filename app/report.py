"""Per-clinic funnel: leads, Discovery Sessions, Comprehensive Consultations.

The same numbers map to GoHighLevel dashboard widgets (docs/ghl-build.md, section 6).
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime

from .followup import Plan, can_email, can_sms
from .models import CONSULT, DISCOVERY, Dataset
from .normalize import SOURCE_FIELD
from .routing import route


def _pct(n: int, d: int) -> str:
    return f"{round(100 * n / d)}%" if d else "n/a"


def funnel(data: Dataset, config: dict, start: datetime, end: datetime, plan: Plan | None = None) -> dict[str, Counter]:
    """Leads created between start and end, and what happened to them, per clinic."""
    clinics = config["clinics"]
    out: dict[str, Counter] = {k: Counter() for k in [*clinics, "unassigned"]}
    in_plan = {e.contact_id: e.sequence for e in (plan.enrollments if plan else [])}
    for c in data.contacts:
        if not (start <= c.created_at < end):
            continue
        appts = data.by_contact.get(c.id, [])
        key = route(c, appts, clinics).clinic or "unassigned"
        row = out[key]
        row["leads"] += 1
        src = SOURCE_FIELD.get(c.source.lower(), "src-other").removeprefix("src-")
        row[f"source:{src}"] += 1
        if any(a.type == DISCOVERY and a.status != "cancelled" for a in appts):
            row["ds_booked"] += 1
        if any(a.type == DISCOVERY and a.status == "showed" for a in appts):
            row["ds_showed"] += 1
        if any(a.type == DISCOVERY and a.status == "no_show" for a in appts):
            row["ds_no_show"] += 1
        if any(a.type == CONSULT and a.status in {"booked", "showed"} for a in appts):
            row["consult_booked"] += 1
        if any(a.type == CONSULT and a.status == "showed" for a in appts):
            row["consult_showed"] += 1
        if in_plan.get(c.id) == "ds_no_consult":
            row["in_ds_followup"] += 1
        if in_plan.get(c.id) == "reengage":
            row["in_reengage"] += 1
        if not can_sms(c) and not can_email(c):
            row["unreachable"] += 1
    return out


def markdown(f: dict[str, Counter], start: datetime, end: datetime) -> str:
    cols = [k for k in f if f[k]["leads"] or k != "unassigned"]
    lines = [
        f"Leads created {start:%b %d, %Y} to {end:%b %d, %Y}",
        "",
        "| | " + " | ".join(k.title() for k in cols) + " |",
        "|---|" + "---|" * len(cols),
    ]

    def row(label: str, fn) -> None:
        lines.append(f"| {label} | " + " | ".join(str(fn(f[k])) for k in cols) + " |")

    row("Leads", lambda r: r["leads"])
    row("from Facebook", lambda r: r["source:facebook"])
    row("from Instagram", lambda r: r["source:instagram"])
    row("from website / referral / other", lambda r: r["source:website"] + r["source:referral"] + r["source:other"])
    row("Discovery Sessions booked", lambda r: r["ds_booked"])
    row("Discovery Sessions attended", lambda r: r["ds_showed"])
    row("Consultations booked", lambda r: r["consult_booked"])
    row("Consultations attended", lambda r: r["consult_showed"])
    row("Lead to Discovery Session", lambda r: _pct(r["ds_booked"], r["leads"]))
    row("Discovery Session to Consultation", lambda r: _pct(r["consult_booked"], r["ds_showed"]))
    row("In Discovery follow-up now", lambda r: r["in_ds_followup"])
    row("In re-engagement now", lambda r: r["in_reengage"])
    row("Can't be contacted (no consent)", lambda r: r["unreachable"])
    return "\n".join(lines)
