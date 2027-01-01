import json
from datetime import timedelta

import httpx
import pytest

from app.audit import audit
from app.followup import build_plan
from app.ghl import GHLClient, GHLError
from app.report import funnel, markdown
from app.sync import actions, apply
from conftest import AS_OF, ROOT


def client_with(handler):
    return GHLClient("tok", "LOC", transport=httpx.MockTransport(handler), backoff_seconds=0)


def test_client_calls_and_headers():
    seen = []

    def handler(req: httpx.Request):
        seen.append((req.method, req.url.path, json.loads(req.content or b"{}"), req.headers["Version"]))
        return httpx.Response(200, json={})

    c = client_with(handler)
    c.add_tags("c1", ["ds-no-consult"])
    c.remove_tags("c1", ["Cincy"])
    c.add_to_workflow("c1", "WF_D_DS_FOLLOWUP")
    c.set_sms_dnd("c1")
    assert [(m, p) for m, p, _, _ in seen] == [
        ("POST", "/contacts/c1/tags"), ("DELETE", "/contacts/c1/tags"),
        ("POST", "/contacts/c1/workflow/WF_D_DS_FOLLOWUP"), ("PUT", "/contacts/c1"),
    ]
    assert seen[0][2] == {"tags": ["ds-no-consult"]}
    assert seen[3][2]["dndSettings"]["SMS"]["status"] == "active"
    assert all(v == "2021-07-28" for *_, v in seen)


def test_client_retries_then_raises():
    calls = {"n": 0}

    def handler(req):
        calls["n"] += 1
        return httpx.Response(429 if calls["n"] < 3 else 200, json={})

    client_with(handler).add_tags("c1", ["x"])
    assert calls["n"] == 3

    with pytest.raises(GHLError):
        client_with(lambda r: httpx.Response(401, text="bad token")).add_tags("c1", ["x"])


def test_dry_run_calls_nothing(config, sample):
    rep = audit(sample, config)
    plan = build_plan(sample, config, AS_OF, skip_ids={r.contact_id for r in rep.rows if r.duplicate_of})
    todo = actions(rep, plan)
    log = apply(todo, None, dry_run=True)
    assert log and all(line.startswith("DRY RUN") for line in log)
    # tag mode enrolls by tag only; api mode adds a direct workflow call per enrollment
    assert not any(k == "add_to_workflow" for k, *_ in todo)
    assert sum(k == "add_to_workflow" for k, *_ in actions(rep, plan, "api")) == len(plan.enrollments)


def test_push_sends_each_action(config, sample):
    rep = audit(sample, config)
    plan = build_plan(sample, config, AS_OF)
    todo = actions(rep, plan)[:6]
    hits = []
    apply(todo, client_with(lambda r: hits.append(r.url.path) or httpx.Response(200, json={})), dry_run=False)
    assert len(hits) == 6


def test_duplicate_gets_review_tag(config, sample):
    rep = audit(sample, config)
    todo = actions(rep, build_plan(sample, config, AS_OF))
    assert ("add_tags", "c008", ["clinic-dayton", "src-facebook", "possible-duplicate"]) in todo


def test_report_by_clinic(config, sample):
    start = AS_OF - timedelta(days=90)
    f = funnel(sample, config, start, AS_OF)
    total = sum(f[k]["leads"] for k in f)
    assert total == sum(1 for c in sample.contacts if start <= c.created_at < AS_OF)
    for k in ("dayton", "cincinnati"):
        assert f[k]["consult_booked"] <= f[k]["ds_showed"] + f[k]["ds_booked"]
        assert f[k]["ds_showed"] <= f[k]["ds_booked"]
    md = markdown(f, start, AS_OF)
    assert "| Dayton | Cincinnati |" in md and "Discovery Session to Consultation" in md


def test_demo_script_runs(capsys):
    import runpy
    import sys

    sys.argv = ["run_demo.py"]
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(str(ROOT / "scripts" / "run_demo.py"), run_name="__main__")
    assert exit_info.value.code == 0
    out = capsys.readouterr().out
    assert "dry run, nothing written" in out and "## 3. Report by clinic" in out
