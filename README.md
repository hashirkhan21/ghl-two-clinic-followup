# GoHighLevel follow-up for two clinic locations

A working demo of the core of a two-location GoHighLevel setup for appointment-based clinics:

1. **Audit** a contact export: duplicates, bad phones and emails, messy free-typed tags
   ("Cincy", "DAYTON OH", "FB Lead"), contacts with no clinic, and clinic conflicts.
2. **Route** every contact to one clinic, with the reason (clinic field, latest appointment,
   lead form answer, tag, ZIP), and send anything unclear to a staff review list.
3. **Follow up** on people who attended a Discovery Session but never booked a Comprehensive
   Consultation: SMS and email on a set schedule, only on channels they consented to, inside
   9:00 to 19:00 Eastern, stopping when they book or opt out. Older leads get a shorter
   re-engagement sequence.
4. **Report** leads, Discovery Sessions, consultations and conversion rates by clinic and by source.
5. **Push** the tag fixes and enrollments to GoHighLevel API v2, dry run by default.

[`docs/ghl-build.md`](docs/ghl-build.md) is the build sheet for the GoHighLevel side: pipelines,
calendars, the five workflows, consent and A2P checklist, dashboards and handover.
[`docs/staff-guide.md`](docs/staff-guide.md) is the one-page front desk guide.

## What is real and what is sample

- **All contacts and appointments are invented** (`scripts/make_sample_data.py`, example.com emails,
  555-01xx numbers). Clinic addresses, booking links and every GoHighLevel id in
  `config/clinics.json` are placeholders.
- The rules, audit, report and dry run are run and tested: 29 tests, output in
  [`samples/sample-run.md`](samples/sample-run.md).
- **Not run against a live GoHighLevel account.** The API client is tested against mocked
  responses for the endpoints it calls (tags, add to workflow, SMS DND). The workflows in
  `docs/ghl-build.md` are a build spec, not an exported snapshot.

## Run it

```bash
pip install -r requirements-dev.txt
python scripts/run_demo.py            # audit + plan + report on the sample data, writes nothing
pytest -q
```

With a real export:

```bash
python scripts/run_demo.py --contacts contacts.csv --appointments appointments.csv --as-of 2027-01-04T10:00-05:00
GHL_TOKEN=... GHL_LOCATION_ID=... python scripts/run_demo.py --contacts contacts.csv --appointments appointments.csv --push
```

`--push` needs a Private Integration token for the sub-account. It only adds and removes tags;
the tag triggers the clinic's workflow (`--enroll api` calls Add-to-Workflow directly instead).

## Sample result (from `samples/sample-run.md`)

75 invented contacts across both clinics:

- 1 duplicate, 1 clinic conflict (tagged Dayton, booked in Cincinnati), 1 contact with no clinic,
  2 with no usable channel, tag clean-up proposed for every contact
- 13 Discovery Session patients without a consultation enrolled (7 Dayton, 6 Cincinnati),
  16 older leads in re-engagement, 7 left out with a reason each
- Report: Discovery Session to Consultation 38% in Dayton vs 61% in Cincinnati on this sample,
  the kind of gap the dashboard is meant to show

## Layout

```
app/audit.py       contact audit and proposed tag changes
app/routing.py     which clinic, and why
app/followup.py    who gets which sequence, channel and send time; stop rules; opt-out words
app/templates.py   message copy (texts never name the condition)
app/report.py      per-clinic funnel
app/ghl.py         GoHighLevel API v2 client (tags, workflow, DND)
app/sync.py        turns the plan into API calls, dry run by default
config/clinics.json  both clinics: tags, ZIPs, links, pipeline/calendar/workflow ids, schedules
```
