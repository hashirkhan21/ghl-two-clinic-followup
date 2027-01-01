"""Audit of an exported contact list: duplicates, bad data, messy tags, missing clinic.

Nothing here deletes or merges anything. It produces a list of proposed changes
that staff can review before any of it is pushed to GoHighLevel.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .models import Dataset
from .normalize import SOURCE_FIELD, clinic_from_text, email_key, email_ok, phone_e164, source_tag_for
from .routing import UNASSIGNED_TAG, route


@dataclass
class ContactAudit:
    contact_id: str
    name: str
    clinic: str | None
    clinic_reason: str
    add_tags: list[str] = field(default_factory=list)
    remove_tags: list[str] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    duplicate_of: str = ""


@dataclass
class AuditReport:
    rows: list[ContactAudit]

    def counts(self) -> Counter:
        c: Counter = Counter()
        for r in self.rows:
            c["contacts"] += 1
            c[f"clinic:{r.clinic or 'unassigned'}"] += 1
            if r.duplicate_of:
                c["duplicates"] += 1
            for issue in r.issues:
                c[issue.split(":")[0]] += 1
            if r.add_tags or r.remove_tags:
                c["tag_changes"] += 1
        return c


def _duplicates(data: Dataset) -> dict[str, str]:
    """Map duplicate contact id -> the oldest contact with the same email or phone."""
    groups: dict[str, list] = defaultdict(list)
    for c in data.contacts:
        if email_ok(c.email):
            groups["e:" + email_key(c.email)].append(c)
        p = phone_e164(c.phone)
        if p:
            groups["p:" + p].append(c)
    dup: dict[str, str] = {}
    for members in groups.values():
        if len(members) < 2:
            continue
        keep = min(members, key=lambda c: c.created_at)
        for m in members:
            if m.id != keep.id:
                dup.setdefault(m.id, dup.get(keep.id, keep.id))
    return dup


def audit(data: Dataset, config: dict) -> AuditReport:
    clinics = config["clinics"]
    dup = _duplicates(data)
    rows: list[ContactAudit] = []
    for c in data.contacts:
        r = route(c, data.by_contact.get(c.id, []), clinics)
        row = ContactAudit(c.id, f"{c.first_name} {c.last_name}".strip(), r.clinic, r.reason)

        # Clinic tag: one clean tag per contact, free-typed variants removed.
        wanted = clinics[r.clinic]["tag"] if r.clinic else UNASSIGNED_TAG
        for tag in c.tags:
            if tag == wanted:
                continue
            if clinic_from_text(tag, clinics) or tag == UNASSIGNED_TAG:
                row.remove_tags.append(tag)
        if wanted not in c.tags:
            row.add_tags.append(wanted)

        # Source tag: from free-typed tags or the source field.
        clean_sources = set()
        for tag in c.tags:
            s = source_tag_for(tag)
            if s:
                clean_sources.add(s)
                if tag != s:
                    row.remove_tags.append(tag)
        s = SOURCE_FIELD.get(c.source.strip().lower())
        if s:
            clean_sources.add(s)
        row.add_tags += sorted(t for t in clean_sources if t not in c.tags)

        if r.conflict:
            row.issues.append(f"clinic_conflict: {r.clinic} from {r.reason}, {r.conflict}")
        if not r.clinic:
            row.issues.append("no_clinic: needs staff review")
        if c.phone and not phone_e164(c.phone):
            row.issues.append(f"bad_phone: {c.phone!r}")
        if c.email and not email_ok(c.email):
            row.issues.append(f"bad_email: {c.email!r}")
        if not c.phone and not c.email:
            row.issues.append("no_contact_info")
        can_sms = c.sms_consent and not c.sms_opted_out and phone_e164(c.phone)
        can_email = email_ok(c.email) and not c.email_opt_out
        if not can_sms and not can_email:
            row.issues.append("no_channel: no SMS consent and no usable email")
        if c.id in dup:
            row.duplicate_of = dup[c.id]
            row.issues.append(f"duplicate: same email or phone as {dup[c.id]}")
        rows.append(row)
    return AuditReport(rows)
