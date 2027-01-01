from datetime import datetime

from app.audit import audit
from app.normalize import clinic_from_text, email_ok, phone_e164, source_tag_for
from app.routing import route
from conftest import TZ, dataset, make_appt, make_contact


def test_phone_formats():
    assert phone_e164("(937) 555-0101") == "+19375550101"
    assert phone_e164("1-513-555-0102") == "+15135550102"
    assert phone_e164("555-0114") is None
    assert phone_e164("137-555-0101") is None


def test_email_check():
    assert email_ok("a.b@example.com")
    assert not email_ok("iris@example")
    assert not email_ok("")


def test_free_typed_locations(config):
    c = config["clinics"]
    for text in ["Dayton", "DAYTON OH", "clinic-dayton", "kettering", "dtn"]:
        assert clinic_from_text(text, c) == "dayton", text
    for text in ["Cincy", "cincinnati", "Cinci", "clinic_cincinnati", "West Chester"]:
        assert clinic_from_text(text, c) == "cincinnati", text
    assert clinic_from_text("Columbus", c) is None
    assert clinic_from_text("", c) is None


def test_source_tags():
    assert source_tag_for("FB Lead") == "src-facebook"
    assert source_tag_for("IG") == "src-instagram"
    assert source_tag_for("src-facebook") == "src-facebook"
    assert source_tag_for("vip") is None


def test_route_order_and_conflict(config):
    c = make_contact(tags=["Dayton"], zip="45227")
    appts = [make_appt("x1", "discovery_session", datetime(2026, 12, 20, 14, tzinfo=TZ), "showed", clinic="cincinnati")]
    r = route(c, appts, config["clinics"])
    assert r.clinic == "cincinnati" and r.reason == "latest appointment"
    assert "dayton" in r.conflict


def test_route_by_zip_and_unassigned(config):
    assert route(make_contact(zip="45402"), [], config["clinics"]).clinic == "dayton"
    assert route(make_contact(zip="45069"), [], config["clinics"]).clinic == "cincinnati"
    r = route(make_contact(zip="43215"), [], config["clinics"])
    assert r.clinic is None


def test_audit_replaces_messy_tags(config):
    data = dataset([make_contact(tags=["Cincy", "FB Lead", "vip"])])
    row = audit(data, config).rows[0]
    assert row.clinic == "cincinnati"
    assert set(row.add_tags) == {"clinic-cincinnati", "src-facebook"}
    assert set(row.remove_tags) == {"Cincy", "FB Lead"}  # unknown tags like "vip" are left alone


def test_audit_duplicates_keep_oldest(config):
    old = make_contact("a1", email="Same@Example.com", created_at=datetime(2026, 10, 1, tzinfo=TZ))
    new = make_contact("a2", email="same@example.com", phone="513-555-0199", created_at=datetime(2026, 12, 1, tzinfo=TZ))
    rows = {r.contact_id: r for r in audit(dataset([new, old]), config).rows}
    assert rows["a2"].duplicate_of == "a1"
    assert rows["a1"].duplicate_of == ""


def test_audit_flags_unreachable(config):
    c = make_contact(email="bad@example", sms_consent=False, zip="45402")
    row = audit(dataset([c]), config).rows[0]
    kinds = {i.split(":")[0] for i in row.issues}
    assert {"bad_email", "no_channel"} <= kinds


def test_sample_audit_counts(config, sample):
    c = audit(sample, config).counts()
    assert c["contacts"] == 75
    assert c["duplicates"] == 1 and c["clinic_conflict"] == 1 and c["clinic:unassigned"] == 1
