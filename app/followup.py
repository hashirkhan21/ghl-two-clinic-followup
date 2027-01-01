"""Who gets which follow-up, on which channel, and when.

In production the messages are sent by GoHighLevel workflows (see docs/ghl-build.md).
This module holds the same rules in code so they can be tested, and so a dry run can
show staff exactly who would be enrolled and what they would receive before anything
goes live.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from .models import CONSULT, DISCOVERY, Appointment, Contact, Dataset
from .normalize import email_ok, phone_e164
from .routing import route
from .templates import render

DS_TAG = "ds-no-consult"
REENGAGE_TAG = "reengage"
NEEDS_CONSENT_TAG = "needs-consent"
DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

# Carrier and FCC opt-out words. Any of these as the whole reply stops all texts.
OPT_OUT_WORDS = {"stop", "stopall", "unsubscribe", "cancel", "end", "quit", "revoke", "optout", "opt out", "stop please"}


def is_opt_out_reply(text: str) -> bool:
    return " ".join((text or "").strip().lower().replace(".", "").replace("!", "").split()) in OPT_OUT_WORDS


def can_sms(c: Contact) -> bool:
    return c.sms_consent and not c.sms_opted_out and phone_e164(c.phone) is not None


def can_email(c: Contact) -> bool:
    return email_ok(c.email) and not c.email_opt_out


def next_send_time(when: datetime, config: dict) -> datetime:
    """Move a send time into the clinic's send window (local time, allowed days)."""
    tz = ZoneInfo(config["timezone"])
    win = config["send_window"]
    local = when.astimezone(tz)
    for _ in range(8):
        allowed_day = DAY_NAMES[local.weekday()] in win["days"]
        if allowed_day and local.hour < win["start_hour"]:
            return datetime.combine(local.date(), time(win["start_hour"]), tz)
        if allowed_day and local.hour < win["end_hour"]:
            return local
        local = datetime.combine(local.date() + timedelta(days=1), time(win["start_hour"]), tz)
    raise ValueError("send window has no allowed days")


@dataclass
class Step:
    day: int
    channel: str
    template: str
    send_at: datetime | None
    status: str  # scheduled | skipped: <reason>
    message: dict[str, str] = field(default_factory=dict)


@dataclass
class Enrollment:
    contact_id: str
    name: str
    clinic: str
    sequence: str  # ds_no_consult | reengage
    tag: str
    workflow_id: str
    anchor: datetime
    steps: list[Step]


@dataclass
class Plan:
    enrollments: list[Enrollment]
    needs_consent: list[tuple[str, str]]  # (contact_id, reason)
    skipped: list[tuple[str, str]]  # (contact_id, reason)


def last_discovery_without_consult(appts: list[Appointment]) -> Appointment | None:
    shows = [a for a in appts if a.type == DISCOVERY and a.status == "showed"]
    if not shows:
        return None
    ds = shows[-1]
    for a in appts:
        if a.type == CONSULT and a.status in {"booked", "showed"} and a.start >= ds.start:
            return None
    return ds


def _schedule(c: Contact, clinic_key: str, clinic: dict, steps_cfg: list, anchor: datetime, as_of: datetime, config: dict) -> list[Step]:
    out: list[Step] = []
    for s in steps_cfg:
        due = anchor + timedelta(days=s["day"])
        if due < as_of:
            out.append(Step(s["day"], s["channel"], s["template"], None, "skipped: already past"))
            continue
        if s["channel"] == "sms" and not can_sms(c):
            out.append(Step(s["day"], "sms", s["template"], None, "skipped: no SMS consent"))
            continue
        if s["channel"] == "email" and not can_email(c):
            out.append(Step(s["day"], "email", s["template"], None, "skipped: no usable email"))
            continue
        msg = render(s["template"], s["channel"], first=c.first_name, clinic=clinic, clinic_key=clinic_key)
        out.append(Step(s["day"], s["channel"], s["template"], next_send_time(due, config), "scheduled", msg))
    return out


def build_plan(data: Dataset, config: dict, as_of: datetime, skip_ids: set[str] | None = None) -> Plan:
    """skip_ids: contacts to leave out, e.g. duplicates found by the audit."""
    clinics = config["clinics"]
    skip_ids = skip_ids or set()
    plan = Plan([], [], [])
    ds_cfg, re_cfg = config["ds_followup"], config["reengage"]

    for c in data.contacts:
        if c.id in skip_ids:
            plan.skipped.append((c.id, "duplicate, follow up on the main record"))
            continue
        appts = data.by_contact.get(c.id, [])
        r = route(c, appts, clinics)
        ds = last_discovery_without_consult(appts)
        inactive_since = c.last_activity_at or c.created_at

        if ds is not None:
            sequence, anchor, steps_cfg, tag = "ds_no_consult", ds.start, ds_cfg["steps"], DS_TAG
            if as_of - ds.start > timedelta(days=ds_cfg["max_days_since_discovery"]):
                plan.skipped.append((c.id, "Discovery Session over 60 days ago, goes to re-engagement review"))
                continue
        elif not appts and as_of - inactive_since > timedelta(days=re_cfg["inactive_days"]):
            if as_of - c.created_at > timedelta(days=re_cfg["max_lead_age_days"]):
                plan.skipped.append((c.id, "lead older than 18 months"))
                continue
            sequence, anchor, steps_cfg, tag = "reengage", as_of, re_cfg["steps"], REENGAGE_TAG
        else:
            continue

        if not r.clinic:
            plan.skipped.append((c.id, "no clinic assigned, staff review first"))
            continue
        if not can_sms(c) and not can_email(c):
            plan.needs_consent.append((c.id, "no SMS consent and no usable email"))
            continue

        clinic = clinics[r.clinic]
        steps = _schedule(c, r.clinic, clinic, steps_cfg, anchor, as_of, config)
        if sequence == "ds_no_consult" and not any(s.status == "scheduled" for s in steps):
            # Every step is already past: send one catch-up instead of nothing.
            channel = "sms" if can_sms(c) else "email"
            template = "ds_catchup" if channel == "sms" else "ds_email_2"
            msg = render(template, channel, first=c.first_name, clinic=clinic, clinic_key=r.clinic)
            steps.append(Step(0, channel, template, next_send_time(as_of, config), "scheduled", msg))
        plan.enrollments.append(
            Enrollment(c.id, f"{c.first_name} {c.last_name}".strip(), r.clinic, sequence, tag,
                       clinic["workflows"][sequence], anchor, steps)
        )
    return plan


def should_stop(c: Contact, appts: list[Appointment], enrollment: Enrollment) -> str | None:
    """Reasons to end a sequence early. In GoHighLevel these are workflow goals and filters."""
    if enrollment.sequence == "ds_no_consult":
        for a in appts:
            if a.type == CONSULT and a.status in {"booked", "showed"} and a.start >= enrollment.anchor:
                return "consultation booked"
    if enrollment.sequence == "reengage" and any(a.status in {"booked", "showed"} for a in appts):
        return "appointment booked"
    if not can_sms(c) and not can_email(c):
        return "opted out of every channel"
    return None
