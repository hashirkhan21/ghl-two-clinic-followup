"""Audit a contact export, plan the follow-ups and print the per-clinic report.

    python scripts/run_demo.py                       # sample data, dry run
    python scripts/run_demo.py --contacts my.csv --appointments appts.csv --as-of 2027-01-04T10:00-05:00
    GHL_TOKEN=... GHL_LOCATION_ID=... python scripts/run_demo.py --push   # really writes tags

Nothing is written to GoHighLevel unless --push is given.
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.audit import audit  # noqa: E402
from app.followup import build_plan  # noqa: E402
from app.ghl import GHLClient  # noqa: E402
from app.models import ROOT, load_config, load_dataset  # noqa: E402
from app.report import funnel, markdown  # noqa: E402
from app.sync import actions, apply  # noqa: E402

SAMPLES = ROOT / "samples"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--contacts", default=SAMPLES / "contacts.csv")
    p.add_argument("--appointments", default=SAMPLES / "appointments.csv")
    p.add_argument("--config", default=ROOT / "config" / "clinics.json")
    p.add_argument("--as-of", default="2027-01-04T10:00:00-05:00")
    p.add_argument("--report-days", type=int, default=90)
    p.add_argument("--push", action="store_true", help="write tags to GoHighLevel (needs GHL_TOKEN, GHL_LOCATION_ID)")
    p.add_argument("--enroll", choices=["tag", "api"], default="tag")
    a = p.parse_args(argv)

    config = load_config(a.config)
    data = load_dataset(a.contacts, a.appointments)
    as_of = datetime.fromisoformat(a.as_of)
    rep = audit(data, config)
    dups = {r.contact_id for r in rep.rows if r.duplicate_of}
    plan = build_plan(data, config, as_of, skip_ids=dups)

    print(f"# Sample run, as of {as_of:%a %b %d %Y %H:%M} (clinic time)\n")
    print("All contacts are invented test data. Nothing was sent or written to GoHighLevel.\n")

    c = rep.counts()
    print("## 1. Audit\n")
    print(f"- Contacts: {c['contacts']}")
    print(f"- Dayton: {c['clinic:dayton']}, Cincinnati: {c['clinic:cincinnati']}, no clinic: {c['clinic:unassigned']}")
    print(f"- Contacts getting tag changes: {c['tag_changes']}")
    print(f"- Possible duplicates: {c['duplicates']}, bad phone: {c['bad_phone']}, bad email: {c['bad_email']}")
    print(f"- Clinic conflicts: {c['clinic_conflict']}, no usable channel: {c['no_channel']}\n")
    print("| Contact | Clinic (why) | Tags to add | Tags to remove | Issues |")
    print("|---|---|---|---|---|")
    for r in rep.rows:
        if r.add_tags or r.remove_tags or r.issues:
            if int(r.contact_id[1:]) > 15 and not r.issues:
                continue  # generated rows with only tag tidy-ups: summarised in the counts above
            print(f"| {r.contact_id} {r.name} | {r.clinic or '-'} ({r.clinic_reason}) | {', '.join(r.add_tags) or '-'} | "
                  f"{', '.join(r.remove_tags) or '-'} | {'; '.join(r.issues) or '-'} |")

    print("\n## 2. Follow-up plan\n")
    ds = [e for e in plan.enrollments if e.sequence == "ds_no_consult"]
    re_ = [e for e in plan.enrollments if e.sequence == "reengage"]
    print(f"- Discovery Session, no consultation booked: {len(ds)} to enroll "
          f"(Dayton {sum(e.clinic == 'dayton' for e in ds)}, Cincinnati {sum(e.clinic == 'cincinnati' for e in ds)})")
    print(f"- Re-engagement: {len(re_)} to enroll")
    print(f"- Left out for consent: {len(plan.needs_consent)}, left out for other reasons: {len(plan.skipped)}\n")
    for e in plan.enrollments:
        if int(e.contact_id[1:]) > 15:
            continue
        print(f"### {e.contact_id} {e.name}: {e.sequence}, {e.clinic.title()} workflow {e.workflow_id}\n")
        for s in e.steps:
            when = f"{s.send_at:%a %b %d %H:%M}" if s.send_at else "-"
            print(f"- day {s.day:>2} {s.channel:<5} {s.template:<11} {when:<16} {s.status}")
        first = next((s for s in e.steps if s.status == "scheduled"), None)
        if first:
            text = f"email, subject \"{first.message['subject']}\"" if first.channel == "email" else first.message["body"]
            print(f"\n  First message: {text}\n")
    print("Left out:\n")
    for cid, why in plan.needs_consent + plan.skipped:
        print(f"- {cid}: {why}")

    start = as_of - timedelta(days=a.report_days)
    print(f"\n## 3. Report by clinic\n\n{markdown(funnel(data, config, start, as_of, plan), start, as_of)}\n")

    todo = actions(rep, plan, a.enroll)
    client = None
    if a.push:
        client = GHLClient(os.environ["GHL_TOKEN"], os.environ["GHL_LOCATION_ID"])
    log = apply(todo, client, dry_run=not a.push)
    print(f"## 4. GoHighLevel changes ({'written' if a.push else 'dry run, nothing written'})\n")
    print(f"{len(log)} calls. First 12:\n")
    print("```")
    print("\n".join(log[:12]))
    print("```")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
