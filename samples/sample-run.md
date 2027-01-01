# Sample run, as of Mon Jan 04 2027 10:00 (clinic time)

All contacts are invented test data. Nothing was sent or written to GoHighLevel.

## 1. Audit

- Contacts: 75
- Dayton: 34, Cincinnati: 40, no clinic: 1
- Contacts getting tag changes: 75
- Possible duplicates: 1, bad phone: 1, bad email: 1
- Clinic conflicts: 1, no usable channel: 2

| Contact | Clinic (why) | Tags to add | Tags to remove | Issues |
|---|---|---|---|---|
| c001 Ava Sample | dayton (latest appointment) | clinic-dayton, src-facebook | Dayton, FB Lead | - |
| c002 Liam Tester | cincinnati (latest appointment) | clinic-cincinnati, src-instagram | Cincy | - |
| c003 Maya Demo | dayton (latest appointment) | src-website | - | - |
| c004 Noah Example | cincinnati (latest appointment) | clinic-cincinnati, src-facebook | - | - |
| c005 Ella Placeholder | cincinnati (clinic field) | clinic-cincinnati, src-referral | - | - |
| c006 Owen Fictional | dayton (latest appointment) | clinic-dayton, src-facebook | DAYTON OH | - |
| c007 Zoe Mock | cincinnati (latest appointment) | clinic-cincinnati, src-instagram | cincinnati, instagram | no_channel: no SMS consent and no usable email |
| c008 Maya Demo | dayton (ZIP 45440) | clinic-dayton, src-facebook | fb | duplicate: same email or phone as c003 |
| c009 Evan Specimen | dayton (ZIP 45420) | clinic-dayton, src-facebook | facebook | - |
| c010 Ruby Sample | cincinnati (ZIP 45230) | clinic-cincinnati, src-website | - | - |
| c011 Cole Tester | dayton (latest appointment) | clinic-dayton, src-instagram | IG | - |
| c012 Nora Demo | - (no clinic evidence) | clinic-unassigned, src-website | - | no_clinic: needs staff review |
| c013 Jude Example | cincinnati (latest appointment) | clinic-cincinnati, src-facebook | Dayton | clinic_conflict: cincinnati from latest appointment, also points to dayton |
| c014 Iris Placeholder | dayton (clinic field) | clinic-dayton, src-referral | - | bad_phone: '555-0114'; bad_email: 'iris.placeholder@example'; no_channel: no SMS consent and no usable email |
| c015 Miles Fictional | dayton (tag 'kettering') | clinic-dayton, src-facebook | kettering, fb-lead | - |

## 2. Follow-up plan

- Discovery Session, no consultation booked: 13 to enroll (Dayton 7, Cincinnati 6)
- Re-engagement: 16 to enroll
- Left out for consent: 2, left out for other reasons: 5

### c001 Ava Sample: ds_no_consult, Dayton workflow WF_D_DS_FOLLOWUP

- day  1 sms   ds_sms_1    -                skipped: already past
- day  2 email ds_email_1  -                skipped: already past
- day  4 sms   ds_sms_2    Tue Jan 05 14:00 scheduled
- day  7 email ds_email_2  Fri Jan 08 14:00 scheduled
- day 14 sms   ds_sms_3    Fri Jan 15 14:00 scheduled

  First message: Hi Ava, a quick reminder from our Dayton office: consultation times this week are open at https://example.com/book/dayton-consultation Reply STOP to opt out.

### c002 Liam Tester: ds_no_consult, Cincinnati workflow WF_C_DS_FOLLOWUP

- day  1 sms   ds_sms_1    Mon Jan 04 14:00 scheduled
- day  2 email ds_email_1  -                skipped: no usable email
- day  4 sms   ds_sms_2    Thu Jan 07 14:00 scheduled
- day  7 email ds_email_2  -                skipped: no usable email
- day 14 sms   ds_sms_3    Mon Jan 18 09:00 scheduled

  First message: Hi Liam, thanks for visiting our Cincinnati office. When you're ready for the next step, you can book your consultation here: https://example.com/book/cincinnati-consultation Reply STOP to opt out.

### c004 Noah Example: ds_no_consult, Cincinnati workflow WF_C_DS_FOLLOWUP

- day  1 sms   ds_sms_1    -                skipped: already past
- day  2 email ds_email_1  -                skipped: already past
- day  4 sms   ds_sms_2    -                skipped: already past
- day  7 email ds_email_2  -                skipped: already past
- day 14 sms   ds_sms_3    -                skipped: already past
- day  0 sms   ds_catchup  Mon Jan 04 10:00 scheduled

  First message: Hi Noah, our Cincinnati office still has consultation times open if you'd like to continue: https://example.com/book/cincinnati-consultation Reply STOP to opt out.

### c009 Evan Specimen: reengage, Dayton workflow WF_D_REENGAGE

- day  0 email re_email_1  Mon Jan 04 10:00 scheduled
- day  3 sms   re_sms_1    Thu Jan 07 10:00 scheduled
- day 10 email re_email_2  Thu Jan 14 10:00 scheduled

  First message: email, subject "Still thinking it over?"

### c011 Cole Tester: ds_no_consult, Dayton workflow WF_D_DS_FOLLOWUP

- day  1 sms   ds_sms_1    -                skipped: already past
- day  2 email ds_email_1  -                skipped: already past
- day  4 sms   ds_sms_2    -                skipped: already past
- day  7 email ds_email_2  Tue Jan 05 14:00 scheduled
- day 14 sms   ds_sms_3    Tue Jan 12 14:00 scheduled

  First message: email, subject "Questions before your consultation?"

### c013 Jude Example: ds_no_consult, Cincinnati workflow WF_C_DS_FOLLOWUP

- day  1 sms   ds_sms_1    -                skipped: already past
- day  2 email ds_email_1  -                skipped: already past
- day  4 sms   ds_sms_2    -                skipped: already past
- day  7 email ds_email_2  -                skipped: already past
- day 14 sms   ds_sms_3    Mon Jan 11 09:00 scheduled

  First message: Hi Jude, this is our last reminder from our Cincinnati office. Whenever you're ready, book here: https://example.com/book/cincinnati-consultation Reply STOP to opt out.

### c015 Miles Fictional: reengage, Dayton workflow WF_D_REENGAGE

- day  0 email re_email_1  Mon Jan 04 10:00 scheduled
- day  3 sms   re_sms_1    -                skipped: no SMS consent
- day 10 email re_email_2  Thu Jan 14 10:00 scheduled

  First message: email, subject "Still thinking it over?"

Left out:

- c007: no SMS consent and no usable email
- c014: no SMS consent and no usable email
- c005: Discovery Session over 60 days ago, goes to re-engagement review
- c008: duplicate, follow up on the main record
- c010: lead older than 18 months
- c012: no clinic assigned, staff review first
- c064: Discovery Session over 60 days ago, goes to re-engagement review

## 3. Report by clinic

Leads created Oct 06, 2026 to Jan 04, 2027

| | Dayton | Cincinnati | Unassigned |
|---|---|---|---|
| Leads | 32 | 38 | 1 |
| from Facebook | 15 | 19 | 0 |
| from Instagram | 3 | 11 | 0 |
| from website / referral / other | 14 | 8 | 1 |
| Discovery Sessions booked | 15 | 23 | 0 |
| Discovery Sessions attended | 13 | 18 | 0 |
| Consultations booked | 5 | 11 | 0 |
| Consultations attended | 2 | 8 | 0 |
| Lead to Discovery Session | 47% | 61% | 0% |
| Discovery Session to Consultation | 38% | 61% | n/a |
| In Discovery follow-up now | 7 | 6 | 0 |
| In re-engagement now | 8 | 6 | 0 |
| Can't be contacted (no consent) | 1 | 1 | 0 |

## 4. GoHighLevel changes (dry run, nothing written)

151 calls. First 12:

```
DRY RUN remove_tags c001 ['Dayton', 'FB Lead']
DRY RUN add_tags c001 ['clinic-dayton', 'src-facebook']
DRY RUN remove_tags c002 ['Cincy']
DRY RUN add_tags c002 ['clinic-cincinnati', 'src-instagram']
DRY RUN add_tags c003 ['src-website']
DRY RUN add_tags c004 ['clinic-cincinnati', 'src-facebook']
DRY RUN add_tags c005 ['clinic-cincinnati', 'src-referral']
DRY RUN remove_tags c006 ['DAYTON OH']
DRY RUN add_tags c006 ['clinic-dayton', 'src-facebook']
DRY RUN remove_tags c007 ['cincinnati', 'instagram']
DRY RUN add_tags c007 ['clinic-cincinnati', 'src-instagram']
DRY RUN remove_tags c008 ['fb']
```
