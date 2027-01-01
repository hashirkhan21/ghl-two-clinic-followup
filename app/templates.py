"""Message copy for the follow-up sequences.

Rules the copy follows:
- SMS never names a condition or treatment. A lock screen preview is visible to anyone
  nearby, so texts say "our Dayton office" and "your visit", nothing more.
- Every SMS ends with opt-out wording. Every email carries the clinic address and an
  unsubscribe line (GoHighLevel inserts the real unsubscribe link at send time).
- The booking link is the clinic's own Comprehensive Consultation calendar.
"""
from __future__ import annotations

SMS_FOOTER = " Reply STOP to opt out."
SMS_MAX = 320  # two segments; longer texts cost more and get split on some phones

TEMPLATES: dict[str, dict[str, str]] = {
    "ds_sms_1": {
        "body": "Hi {first}, thanks for visiting our {city} office. When you're ready for the next step, "
        "you can book your consultation here: {link}",
    },
    "ds_email_1": {
        "subject": "Your next step after your Discovery Session",
        "body": "Hi {first},\n\nThank you for coming in to {clinic} for your Discovery Session. "
        "The Comprehensive Consultation is where we build your personal plan, and you can pick a time "
        "that suits you here:\n{link}\n\nIf you have questions first, just reply to this email.",
    },
    "ds_sms_2": {
        "body": "Hi {first}, a quick reminder from our {city} office: consultation times this week are open at {link}",
    },
    "ds_email_2": {
        "subject": "Questions before your consultation?",
        "body": "Hi {first},\n\nMany people want to know what the Comprehensive Consultation covers before they book. "
        "It takes about an hour, and you leave with a clear plan and costs in writing.\n\nBook here: {link}\n"
        "Or reply and our {city} team will call you.",
    },
    "ds_sms_3": {
        "body": "Hi {first}, this is our last reminder from our {city} office. Whenever you're ready, book here: {link}",
    },
    "ds_catchup": {
        "body": "Hi {first}, our {city} office still has consultation times open if you'd like to continue: {link}",
    },
    "re_email_1": {
        "subject": "Still thinking it over?",
        "body": "Hi {first},\n\nYou reached out to {clinic} a while ago. If you'd still like to talk, "
        "a free Discovery Session is the easiest first step:\n{link}",
    },
    "re_sms_1": {
        "body": "Hi {first}, it's our {city} office. Discovery Session times are open this month if you'd like one: {link}",
    },
    "re_email_2": {
        "subject": "Should we close your file?",
        "body": "Hi {first},\n\nWe don't want to fill your inbox. If now isn't the right time, no reply is needed "
        "and we'll stop here. If you'd like to book, the link is:\n{link}",
    },
}


def render(template_id: str, channel: str, *, first: str, clinic: dict, clinic_key: str) -> dict[str, str]:
    t = TEMPLATES[template_id]
    values = {
        "first": first or "there",
        "city": clinic_key.title(),
        "clinic": clinic["name"],
        "link": clinic["booking_link"],
    }
    body = t["body"].format(**values)
    if channel == "sms":
        body += SMS_FOOTER
        if len(body) > SMS_MAX:
            raise ValueError(f"{template_id} is {len(body)} characters, over {SMS_MAX}")
        return {"body": body}
    body += (
        f"\n\n{clinic['name']}\n{clinic['address']}\n"
        "You're receiving this because you contacted us. Unsubscribe: [unsubscribe link added by GoHighLevel]"
    )
    return {"subject": t["subject"], "body": body}
