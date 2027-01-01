"""Push the audit's tag fixes and the follow-up enrollments to GoHighLevel.

Dry run is the default: it lists every call it would make and changes nothing.

Enrollment modes:
- "tag" (default): add the sequence tag only. The clinic workflow's trigger is
  "Contact Tag added", so GoHighLevel enrolls the contact itself.
- "api": add the tag and call the Add-to-Workflow endpoint directly. Use this only
  if the workflow has no tag trigger, or the contact is enrolled twice.
"""
from __future__ import annotations

from .audit import AuditReport
from .followup import Plan
from .ghl import GHLClient

DUPLICATE_TAG = "possible-duplicate"


def actions(report: AuditReport, plan: Plan, enroll: str = "tag") -> list[tuple]:
    out: list[tuple] = []
    for row in report.rows:
        if row.remove_tags:
            out.append(("remove_tags", row.contact_id, sorted(set(row.remove_tags))))
        add = list(row.add_tags)
        if row.duplicate_of:
            add.append(DUPLICATE_TAG)
        if add:
            out.append(("add_tags", row.contact_id, add))
    for e in plan.enrollments:
        out.append(("add_tags", e.contact_id, [e.tag]))
        if enroll == "api":
            out.append(("add_to_workflow", e.contact_id, e.workflow_id))
    for contact_id, _ in plan.needs_consent:
        out.append(("add_tags", contact_id, ["needs-consent"]))
    return out


def apply(todo: list[tuple], client: GHLClient | None, dry_run: bool = True) -> list[str]:
    log: list[str] = []
    for kind, contact_id, arg in todo:
        log.append(f"{'DRY RUN ' if dry_run else ''}{kind} {contact_id} {arg}")
        if dry_run:
            continue
        if client is None:
            raise ValueError("a GHLClient is needed when dry_run is False")
        if kind == "add_tags":
            client.add_tags(contact_id, arg)
        elif kind == "remove_tags":
            client.remove_tags(contact_id, arg)
        elif kind == "add_to_workflow":
            client.add_to_workflow(contact_id, arg)
    return log
