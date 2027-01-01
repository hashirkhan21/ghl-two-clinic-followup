"""Cleaning rules for the messy parts of a real CRM export: phones, emails, tags."""
from __future__ import annotations

import re

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)

# Free-typed source tags seen in exports, mapped to one tag each.
SOURCE_TAGS = {
    "src-facebook": {"fb", "fb lead", "fb-lead", "facebook", "facebook lead", "facebook lead ad", "fb ad"},
    "src-instagram": {"ig", "ig lead", "instagram", "instagram lead", "insta", "instagram lead ad"},
    "src-website": {"website", "web form", "site form", "webform"},
    "src-referral": {"referral", "referred", "friend referral"},
}

SOURCE_FIELD = {
    "facebook lead ad": "src-facebook",
    "facebook": "src-facebook",
    "instagram lead ad": "src-instagram",
    "instagram": "src-instagram",
    "website": "src-website",
    "referral": "src-referral",
}


def phone_e164(raw: str) -> str | None:
    """US numbers only. Returns +1XXXXXXXXXX, or None when it can't be a US number."""
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) != 10 or digits[0] in "01":
        return None
    return "+1" + digits


def email_ok(raw: str) -> bool:
    return bool(_EMAIL.match((raw or "").strip()))


def email_key(raw: str) -> str:
    return (raw or "").strip().lower()


def squash(text: str) -> str:
    return re.sub(r"[\s_\-]+", " ", (text or "").strip().lower())


def clinic_from_text(text: str, clinics: dict) -> str | None:
    """Match a free-typed location ("Cincy", "DAYTON OH", "clinic-dayton") to a clinic key."""
    t = squash(text)
    if not t:
        return None
    for key, c in clinics.items():
        names = {key, squash(c["tag"]), squash(c["name"]), *c.get("aliases", [])}
        if t in names or any(t.startswith(n) for n in names if len(n) > 3):
            return key
    return None


def source_tag_for(tag: str) -> str | None:
    t = squash(tag)
    for clean, variants in SOURCE_TAGS.items():
        if t == squash(clean) or t in variants:
            return clean
    return None
