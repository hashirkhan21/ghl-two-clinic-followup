from datetime import datetime, timedelta

from app.followup import (
    build_plan,
    is_opt_out_reply,
    last_discovery_without_consult,
    next_send_time,
    should_stop,
)
from app.templates import SMS_MAX, TEMPLATES, render
from conftest import AS_OF, TZ, dataset, make_appt, make_contact

DS, CON = "discovery_session", "comprehensive_consultation"


def ds(cid, days_ago, status="showed", clinic="dayton"):
    return make_appt(cid, DS, AS_OF - timedelta(days=days_ago), status, clinic)


def test_discovery_without_consult():
    assert last_discovery_without_consult([ds("x", 3)]) is not None
    assert last_discovery_without_consult([ds("x", 3, "no_show")]) is None
    booked = make_appt("x", CON, AS_OF + timedelta(days=2), "booked")
    assert last_discovery_without_consult([ds("x", 3), booked]) is None
    cancelled = make_appt("x", CON, AS_OF + timedelta(days=2), "cancelled")
    assert last_discovery_without_consult([ds("x", 3), cancelled]) is not None


def test_enrolls_in_own_clinic_workflow(config):
    c = make_contact("d1", zip="45202")
    plan = build_plan(dataset([c], [ds("d1", 1, clinic="cincinnati")]), config, AS_OF)
    (e,) = plan.enrollments
    assert e.clinic == "cincinnati" and e.workflow_id == "WF_C_DS_FOLLOWUP" and e.tag == "ds-no-consult"
    assert [s.status for s in e.steps][:2] == ["scheduled", "scheduled"]


def test_no_sms_without_consent(config):
    c = make_contact("d2", sms_consent=False)
    (e,) = build_plan(dataset([c], [ds("d2", 1)]), config, AS_OF).enrollments
    assert all(s.status.startswith("skipped") for s in e.steps if s.channel == "sms")
    assert any(s.status == "scheduled" for s in e.steps if s.channel == "email")


def test_stop_reply_blocks_sms(config):
    c = make_contact("d3", sms_opted_out=True)
    (e,) = build_plan(dataset([c], [ds("d3", 1)]), config, AS_OF).enrollments
    assert not any(s.status == "scheduled" for s in e.steps if s.channel == "sms")


def test_no_channel_goes_to_consent_list(config):
    c = make_contact("d4", sms_consent=False, email_opt_out=True)
    plan = build_plan(dataset([c], [ds("d4", 1)]), config, AS_OF)
    assert plan.enrollments == [] and plan.needs_consent[0][0] == "d4"


def test_old_discovery_and_duplicates_left_out(config):
    c1, c2 = make_contact("d5"), make_contact("d6")
    plan = build_plan(dataset([c1, c2], [ds("d5", 90), ds("d6", 2)]), config, AS_OF, skip_ids={"d6"})
    assert plan.enrollments == []
    assert {cid for cid, _ in plan.skipped} == {"d5", "d6"}


def test_catch_up_when_all_steps_past(config):
    c = make_contact("d7")
    (e,) = build_plan(dataset([c], [ds("d7", 30)]), config, AS_OF).enrollments
    live = [s for s in e.steps if s.status == "scheduled"]
    assert len(live) == 1 and live[0].template == "ds_catchup"


def test_reengage_rules(config):
    stale = make_contact("r1", zip="45402", created_at=AS_OF - timedelta(days=120), last_activity_at=AS_OF - timedelta(days=60))
    fresh = make_contact("r2", created_at=AS_OF - timedelta(days=10))
    ancient = make_contact("r3", zip="45402", created_at=AS_OF - timedelta(days=800))
    plan = build_plan(dataset([stale, fresh, ancient]), config, AS_OF)
    assert [e.contact_id for e in plan.enrollments] == ["r1"]
    assert plan.enrollments[0].workflow_id == "WF_D_REENGAGE"
    assert ("r3", "lead older than 18 months") in plan.skipped


def test_send_window():
    cfg = {"timezone": "America/New_York", "send_window": {"start_hour": 9, "end_hour": 19,
           "days": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]}}
    late = datetime(2027, 1, 5, 21, 30, tzinfo=TZ)  # Tue evening -> Wed 9:00
    assert next_send_time(late, cfg) == datetime(2027, 1, 6, 9, 0, tzinfo=TZ)
    sunday = datetime(2027, 1, 10, 11, 0, tzinfo=TZ)  # Sunday -> Mon 9:00
    assert next_send_time(sunday, cfg) == datetime(2027, 1, 11, 9, 0, tzinfo=TZ)
    ok = datetime(2027, 1, 5, 14, 0, tzinfo=TZ)
    assert next_send_time(ok, cfg) == ok
    from zoneinfo import ZoneInfo
    utc = datetime(2027, 1, 5, 12, 0, tzinfo=ZoneInfo("UTC"))  # 7:00 in Ohio -> 9:00 same day
    assert next_send_time(utc, cfg) == datetime(2027, 1, 5, 9, 0, tzinfo=TZ)


def test_opt_out_words():
    for word in ["STOP", "stop.", "Unsubscribe", "  quit ", "Stop please", "REVOKE"]:
        assert is_opt_out_reply(word), word
    for text in ["Can I stop by Friday?", "yes", ""]:
        assert not is_opt_out_reply(text), text


def test_should_stop_when_consult_booked(config):
    c = make_contact("s1")
    appts = [ds("s1", 2)]
    (e,) = build_plan(dataset([c], appts), config, AS_OF).enrollments
    assert should_stop(c, appts, e) is None
    appts.append(make_appt("s1", CON, AS_OF + timedelta(days=3), "booked"))
    assert should_stop(c, appts, e) == "consultation booked"


def test_templates_fit_and_stay_private(config):
    for tid, t in TEMPLATES.items():
        channel = "email" if "subject" in t else "sms"
        for key, clinic in config["clinics"].items():
            msg = render(tid, channel, first="Alexandria", clinic=clinic, clinic_key=key)
            if channel == "sms":
                assert len(msg["body"]) <= SMS_MAX
                assert msg["body"].endswith("Reply STOP to opt out.")
                assert "hair" not in msg["body"].lower()  # lock screens are public
            else:
                assert clinic["address"] in msg["body"] and "Unsubscribe" in msg["body"]
