"""The gc-dadm requirement set and five-state results with confidence."""

import json

import pytest
from conftest import FIXTURE

from grema_trace import assess
from grema_trace.answers import answers_data, load_set, render_answers
from grema_trace.cli import main
from grema_trace.evaluate import run_evaluation
from grema_trace.project import ProjectError, load_project
from grema_trace.register import build_register
from grema_trace.registry import load_registry

SECTION_6 = {"6.1": 3, "6.2": 7, "6.3": 14, "6.4": 1, "6.5": 2}
APPENDIX_C = {"6.2.1", "6.2.3", "6.3.7", "6.3.8", "6.3.9", "6.3.13", "6.3.14"}


@pytest.fixture(scope="module")
def reg():
    return build_register(FIXTURE, load_registry())


@pytest.fixture(scope="module")
def ctx():
    project = load_project(FIXTURE / "grema-trace.yaml")
    return {"system": project["system"], "evaluation": run_evaluation(project["evaluation"], FIXTURE)}


@pytest.fixture(scope="module")
def dadm():
    return load_set("gc-dadm")


def _by_id(reg, qset, ctx):
    data = answers_data(reg, qset, ctx)
    return {q["id"]: q for q in data["questions"]}, data


def test_set_covers_every_section_6_clause(dadm):
    ids = [q["id"] for q in dadm["questions"]]
    for prefix, n in SECTION_6.items():
        assert sum(1 for i in ids if i.rsplit(".", 1)[0] == prefix) == n, prefix
    assert dadm["set"]["assessment"] == "five-state"
    classes = {k: sum(1 for q in dadm["questions"] if q["answerability"] == k) for k in ("evidence", "declared",
                                                                                         "policy")}
    assert classes == {"evidence": 5, "declared": 7, "policy": 15}


def test_every_appendix_c_row_is_attached_by_level(dadm):
    with_levels = {q["id"] for q in dadm["questions"] if q.get("levels")}
    assert with_levels == APPENDIX_C
    for q in dadm["questions"]:
        if q["id"] in APPENDIX_C:
            assert set(q["levels"]) <= {"I", "II", "III", "IV"}
            assert set(q["levels"]) | set(q.get("impact_levels", [])) >= {"II", "III", "IV"}


def test_quillmoor_results(reg, dadm, ctx):
    items, data = _by_id(reg, dadm, ctx)
    assert data["results"] == {"met": 0, "partially met": 3, "not met": 2, "not applicable": 0,
                               "unable to determine": 22}
    assert items["6.3.1"]["result"] == "partially met"  # tested; DPD and DI outside threshold
    assert items["6.3.1"]["confidence"] == {"score": 0.9, "level": "high", "basis": ["evaluated"]}
    assert items["6.3.2"]["result"] == "partially met"  # one drift run, no schedule
    assert items["6.3.6"]["result"] == "not met"  # vendor gaps against the Canada commitment
    assert items["6.3.6"]["confidence"]["level"] == "medium"
    assert items["6.1.3"]["result"] == "partially met"  # CI vendor-change check
    assert items["6.1.1"]["result"] == "unable to determine"  # said, not approved
    assert items["6.1.1"]["confidence"] == {"score": 0.0, "level": "none", "basis": []}
    assert items["6.4.1"]["result"] == "not met"  # declared false
    assert items["6.3.7"]["result"] == "unable to determine"  # applies at II, not declared
    for q in items.values():
        assert q["result"] in assess.RESULTS
        if q["answerability"] == "policy":
            assert q["result"] == "unable to determine" and q["confidence"]["score"] == 0


def test_level_one_makes_peer_review_and_gba_not_applicable(reg, dadm, ctx):
    items, data = _by_id(reg, dadm, {**ctx, "system": {**ctx["system"], "impact_level": "I"}})
    assert items["6.3.7"]["result"] == items["6.3.8"]["result"] == "not applicable"
    assert items["6.3.7"]["confidence"]["basis"] == ["declared"]
    assert data["results"]["not applicable"] == 2
    text = render_answers(reg, dadm, {**ctx, "system": {**ctx["system"], "impact_level": "IV"}})
    assert "Requirement at the declared impact level IV: Treasury Board." in text


def test_no_context_is_unable_to_determine_not_met(reg, dadm):
    items, data = _by_id(reg, dadm, None)
    assert items["6.3.1"]["result"] == "unable to determine"
    assert items["6.3.7"]["result"] == "unable to determine"
    assert "no impact level is declared" in items["6.3.7"]["reason"]
    assert data["results"]["met"] == 0


def test_evaluation_within_thresholds_is_met_only_with_a_bias_metric(reg, dadm, ctx):
    checks = [{**c, "result": "within"} for c in ctx["evaluation"]["checks"]]
    items, _ = _by_id(reg, dadm, {**ctx, "evaluation": {**ctx["evaluation"], "checks": checks}})
    assert items["6.3.1"]["result"] == "met"
    no_bias = [c for c in checks if c["rule"] not in ("EVAL-DPD", "EVAL-DI")]
    items, _ = _by_id(reg, dadm, {**ctx, "evaluation": {**ctx["evaluation"], "checks": no_bias}})
    assert items["6.3.1"]["result"] == "partially met"
    assert "no bias metric" in items["6.3.1"]["reason"]


def test_what_somebody_typed_stays_open(reg, dadm, ctx):
    items, _ = _by_id(reg, dadm, ctx)
    for qid in ("6.3.13", "6.1.1"):  # with and without level-specific text in Appendix C
        assert items[qid]["result"] == "unable to determine"
        assert items[qid]["reason"].startswith("Said, not approved")


def test_vendor_status_states(reg):
    q = {"id": "x", "answerability": "evidence", "result": "vendor_status"}
    covered = {**reg, "vendors": [{**v, "status": "covered"} for v in reg["vendors"][:2]]}
    verify = {**reg, "vendors": [v for v in reg["vendors"] if v["status"] != "gap"]}
    assert assess.assess(covered, q, None)["result"] == "met"
    assert assess.assess(verify, q, None)["result"] == "partially met"
    assert assess.assess({**reg, "vendors": []}, q, None)["result"] == "unable to determine"


def test_confidence_levels():
    assert assess.confidence([]) == {"score": 0.0, "level": "none", "basis": []}
    assert assess.confidence(["detected", "registry"])["score"] == 0.75
    assert assess.confidence(["detected", "registry"])["level"] == "high"
    assert assess.confidence(["registry", "declared"])["level"] == "low"
    assert assess.confidence(["registry"])["level"] == "medium"


def _write_set(tmp_path, q, five_state=True):
    import yaml
    meta = {"id": "t", "name": "T", "publisher": "me", "date": "2026", "url": "https://example.invalid",
            "reuse": "test"}
    if five_state:
        meta["assessment"] = "five-state"
    p = tmp_path / "s.yaml"
    p.write_text(yaml.safe_dump({"set": meta, "questions": [q]}))
    return p


@pytest.mark.parametrize("q,five,msg", [
    ({"id": "1", "topic": "t", "answerability": "policy", "impact_levels": ["II"]}, False, "need set assessment"),
    ({"id": "1", "topic": "t", "answerability": "policy", "impact_levels": ["V"]}, True, "not one of"),
    ({"id": "1", "topic": "t", "answerability": "policy", "result": "ci_check"}, True, "policy question"),
    ({"id": "1", "topic": "t", "answerability": "evidence", "template": "change_control",
      "inputs": ["stats.ci_grema_trace"], "result": "guess"}, True, "unknown result rule"),
    ({"id": "1", "topic": "t", "answerability": "declared", "template": "system_declaration",
      "inputs": ["system.aia_published"], "result": "declared", "declares": "nope"}, True, "declares"),
    ({"id": "1", "topic": "t", "answerability": "declared", "template": "change_control",
      "inputs": ["stats.ci_grema_trace"], "result": "ci_check"}, True, "needs answerability evidence"),
])
def test_loader_rejects_bad_five_state_fields(tmp_path, q, five, msg):
    with pytest.raises(ValueError, match=msg):
        load_set(_write_set(tmp_path, q, five))


def test_project_system_section(tmp_path):
    f = tmp_path / "grema-trace.yaml"
    f.write_text("system:\n  impact_level: 3\n  human_involvement: true\n")
    assert load_project(f)["system"] == {"impact_level": "III", "human_involvement": True}
    f.write_text("system:\n  impact_level: V\n")
    with pytest.raises(ProjectError, match="impact_level"):
        load_project(f)
    f.write_text("system:\n  owner: x\n")
    with pytest.raises(ProjectError, match="unknown key 'owner'"):
        load_project(f)


def test_cli_answers_gc_dadm_runs_on_quillmoor(capsys, tmp_path):
    assert main(["answers", str(FIXTURE), "--set", "gc-dadm"]) == 0
    out = capsys.readouterr().out
    assert "| Result | Requirements |" in out
    assert "| 6.3.1 | partially met | high (0.90) |" in out
    assert "**Result: not met**" in out
    assert main(["answers", str(FIXTURE), "--set", "gc-dadm", "--format", "json", "--out", str(tmp_path)]) == 0
    data = json.loads((tmp_path / "answers-gc-dadm.json").read_text())
    assert data["results"]["unable to determine"] == 22
    assert data["system"]["impact_level"] == "II"


def test_export_carries_five_state_results(tmp_path):
    assert main(["export", str(FIXTURE), "--set", "gc-dadm", "--format", "json", "--out", str(tmp_path)]) == 0
    data = json.loads((tmp_path / "grema-trace-summary.json").read_text())
    assert data["answers"]["results"]["met"] == 0
