# Front desk guide (one page)

**Every morning**
1. Open your clinic's pipeline. Call anything in New Lead older than one day.
2. Check the `clinic-unassigned` smart list and set the Clinic field for anyone there.

**After a Discovery Session**
- Mark the appointment Showed. The follow-up starts on its own the next day.
- If the patient books a Comprehensive Consultation, the follow-up stops on its own.

**Stopping messages for one person**
- They replied STOP: nothing to do, texts stop automatically.
- They asked by phone or in person: open the contact, turn on DND for SMS (and email if asked),
  and add a note with the date.

**What the tags mean**

| Tag | Meaning |
|---|---|
| `clinic-dayton` / `clinic-cincinnati` | which clinic the person belongs to |
| `src-facebook`, `src-instagram`, ... | where the lead came from |
| `ds-no-consult` | had a Discovery Session, no consultation booked, in follow-up |
| `reengage` | older lead in the re-engagement sequence |
| `needs-consent` | no SMS consent and no usable email, call them instead |
| `possible-duplicate` | another record has the same phone or email, merge before contacting |

**Never** put treatment details, photos or medical history in notes or texts unless the owner
confirms the account is set up for it.
