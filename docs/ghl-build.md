# GoHighLevel build plan: two clinics in one sub-account

This is the build sheet for the account itself. The Python in this repo tests the
rules and handles the backlog (tag clean-up, enrolling existing contacts); the
day-to-day sending happens inside GoHighLevel workflows built as below.

Names in `code` match `config/clinics.json`.

## 1. Audit first (day 1)

1. Export all contacts and the appointment history (Contacts > Export, Calendars > Appointments).
2. Run `python scripts/run_demo.py --contacts export.csv --appointments appts.csv` for the audit table:
   duplicates, bad phones and emails, contacts with no clinic, clinic conflicts, messy tags.
3. Review it with the owner, then merge duplicates in GoHighLevel's own merge tool (the script only
   tags them `possible-duplicate`, it never merges or deletes).
4. Push the tag fixes with `--push` once the list is agreed.

## 2. Structure

| Item | Dayton | Cincinnati |
|---|---|---|
| Tag | `clinic-dayton` | `clinic-cincinnati` |
| Pipeline | Dayton Patients | Cincinnati Patients |
| Calendars | Dayton Discovery Session, Dayton Comprehensive Consultation | Cincinnati Discovery Session, Cincinnati Comprehensive Consultation |
| Sender | Dayton number and email signature | Cincinnati number and email signature |

Pipeline stages (same in both): New Lead, Contacted, Discovery Session Booked, Discovery Session
Attended, Consultation Booked, Consultation Attended, Patient, Lost.

Custom fields: Clinic (dropdown), Preferred Location (from the lead form), SMS Consent (checkbox),
Consent Date, Consent Source.

Other tags: `src-facebook`, `src-instagram`, `src-website`, `src-referral`, `ds-no-consult`,
`reengage`, `needs-consent`, `possible-duplicate`, `clinic-unassigned`.

## 3. Workflows (one copy per clinic, filtered by clinic tag or calendar)

### 3.1 Facebook and Instagram lead intake
- Trigger: Facebook Lead Form Submitted (Instagram lead ads use the same Meta lead forms).
- If/Else on Preferred Location: add the clinic tag, create the opportunity in that clinic's
  pipeline at New Lead, notify that clinic's front desk.
- No location answer: tag `clinic-unassigned` and notify the owner.
- If SMS Consent is ticked: send the "book your Discovery Session" text with that clinic's calendar link.
- The lead form needs a consent checkbox with plain wording; contacts without it get email only.

### 3.2 Discovery Session attended, no consultation booked
- Triggers: Appointment status = Showed on the clinic's Discovery Session calendar, or
  Contact Tag added = `ds-no-consult` (for the backlog the script enrolls).
- Goal: Appointment booked on the clinic's Comprehensive Consultation calendar. Reaching it
  ends the workflow at any step and moves the opportunity to Consultation Booked.
- Steps (day after the Discovery Session): 1 SMS, 2 email, 4 SMS, 7 email, 14 SMS.
- Each SMS step sits behind If/Else: SMS Consent ticked and SMS DND off. Each email step:
  email present and not unsubscribed.
- Sending window: 9:00 to 19:00 Eastern, Monday to Saturday (workflow setting "Allowed time window").
- Copy is in `app/templates.py`. Texts never mention hair loss or treatment.

### 3.3 Re-engagement for older leads
- Trigger: Contact Tag added = `reengage`. Goal: any appointment booked.
- Steps: day 0 email, day 3 SMS, day 10 email ("should we close your file?").
- Who gets it: no appointments ever, no activity for 45 days, lead under 18 months old.

### 3.4 Confirmations and reminders (all four calendars)
- Trigger: Customer Booked Appointment. Confirmation by SMS and email straight away.
- Wait until 24 hours before the start: reminder. Wait until 2 hours before: short text reminder.
- Cancelled or rescheduled appointments leave the workflow (Appointment status filter).
- No-show on a Discovery Session: one "want to pick a new time?" text the same afternoon.

### 3.5 Opt-outs
- LC Phone sets SMS DND when someone replies STOP; check this is on in Phone settings.
- Backup workflow: Customer Replied, message is an opt-out word (see `OPT_OUT_WORDS` in
  `app/followup.py`, includes REVOKE) → set SMS DND, add note. `GHLClient.set_sms_dnd` does the same by API.

## 4. Compliance checklist
- A2P 10DLC brand and campaign registration done for both numbers before any bulk texting.
- SMS only to contacts with recorded consent (field + date + source). Quiet hours enforced.
- Every email has the clinic address and an unsubscribe link.
- Patient privacy: keep treatment notes and photos out of the CRM unless the account is on
  HighLevel's HIPAA option with a signed BAA (confirm with HighLevel which plans include it).
  Lock screen safe wording in every text.
- Staff logins: one user per person, clinic staff limited to their own clinic's contacts where the
  plan allows it.

## 5. Templates
- Reusable email templates per clinic (header, signature, address): newsletter, promotion, event,
  review request. Snippets for common SMS replies.

## 6. Reporting
One dashboard per clinic (or one dashboard with a clinic filter):
- Leads this month by source (Facebook, Instagram, website, referral)
- Opportunities by stage for that clinic's pipeline
- Discovery Sessions booked vs attended, Consultations booked vs attended
- Discovery Session to Consultation rate (the number this whole setup is meant to move)
- Contacts currently in the Discovery follow-up and in re-engagement

`app/report.py` computes the same figures from an export, so the dashboards can be checked against it.

## 7. Handover
- Recorded walkthroughs: daily lead check, moving a patient through the pipeline, pausing a
  sequence for one person, editing a template, reading the dashboard.
- One page operating guide per clinic (`docs/staff-guide.md`).
- 30 days of support after go-live.
