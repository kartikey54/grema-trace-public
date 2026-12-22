import json
import re

import pytest
from conftest import FIXTURE

from grema_trace.answers import (
    ANSWERABILITY,
    INPUTS,
    NEEDS,
    POLICY_LINE,
    answers_json,
    list_sets,
    load_set,
    render_answers,
)
from grema_trace.cli import main
from grema_trace.export import redact_register, render_bundle_json, render_bundle_markdown
from grema_trace.register import build_register
from grema_trace.registry import load_registry


@pytest.fixture(scope="module")
def quillmoor():
    return build_register(FIXTURE, load_registry(), show_snippets=True)


def _write_set(tmp_path, questions, meta=None):
    import yaml
    meta = meta or {"id": "t", "name": "Test set", "publisher": "me", "version": "1", "date": "2026-11",
                    "url": "https://example.invalid/set", "reuse": "test only"}
    p = tmp_path / "set.yaml"
    p.write_text(yaml.safe_dump({"set": meta, "questions": questions}))
    return p


# --- loader --------------------------------------------------------------

def test_list_sets_includes_shipped():
    ids = [s["id"] for s in list_sets()]
    assert {"generic", "hscc-ai"} <= set(ids)
    assert len(ids) >= 3


@pytest.mark.parametrize("sid", [s["id"] for s in list_sets()])
def test_every_shipped_set_is_valid(sid):
    qs = load_set(sid)
    for key in ("id", "name", "publisher", "date", "url", "reuse"):
        assert qs["set"][key], key
    ids = [q["id"] for q in qs["questions"]]
    assert len(ids) == len(set(ids))
    for q in qs["questions"]:
        assert q["answerability"] in ANSWERABILITY
        if q["answerability"] != "policy":
            assert set(q["inputs"]) <= INPUTS


def test_generic_set_keeps_the_ten_questions():
    qs = load_set("generic")["questions"]
    assert len(qs) == 10
    assert qs[0]["id"] == "ai-vendors"


def test_hscc_set_covers_all_three_answerability_kinds():
    kinds = {q["answerability"] for q in load_set("hscc-ai")["questions"]}
    assert kinds == {"evidence", "declared", "policy"}


def test_load_set_from_file(tmp_path):
    p = _write_set(tmp_path, [{"id": "Q1", "topic": "x", "answerability": "policy"}])
    assert load_set(str(p))["questions"][0]["id"] == "Q1"


def test_unknown_set_name():
    with pytest.raises(ValueError, match="unknown question set"):
        load_set("nope")


@pytest.mark.parametrize("q, msg", [
    ({"id": "Q", "topic": "x", "answerability": "maybe"}, "answerability"),
    ({"id": "Q", "topic": "x", "answerability": "evidence", "inputs": ["facts.baa_available"]}, "template"),
    ({"id": "Q", "topic": "x", "answerability": "evidence", "template": "nope",
      "inputs": ["facts.baa_available"]}, "template"),
    ({"id": "Q", "topic": "x", "answerability": "evidence", "template": "agreements"}, "inputs"),
    ({"id": "Q", "topic": "x", "answerability": "evidence", "template": "agreements",
      "inputs": ["facts.nope"]}, "unknown input"),
    ({"id": "Q", "topic": "x", "answerability": "policy", "template": "agreements"}, "policy"),
    ({"topic": "x", "answerability": "policy"}, "id"),
])
def test_loader_rejects_bad_questions(tmp_path, q, msg):
    with pytest.raises(ValueError, match=msg):
        load_set(str(_write_set(tmp_path, [q])))


def test_loader_rejects_duplicate_ids(tmp_path):
    q = {"id": "Q", "topic": "x", "answerability": "policy"}
    with pytest.raises(ValueError, match="duplicate"):
        load_set(str(_write_set(tmp_path, [q, q])))


def test_loader_requires_metadata(tmp_path):
    with pytest.raises(ValueError, match="publisher"):
        load_set(str(_write_set(tmp_path, [], meta={"id": "t", "name": "n"})))


# --- answerability paths ------------------------------------------------------

def _one(tmp_path, reg, q):
    return render_answers(reg, load_set(str(_write_set(tmp_path, [q]))))


def test_policy_question_never_guesses(tmp_path, quillmoor):
    md = _one(tmp_path, quillmoor, {"id": "P1", "topic": "Incident response plan", "answerability": "policy"})
    body = md.split("## P1")[1]
    assert POLICY_LINE in body
    assert "Draft" not in body and "`" not in body.split("---")[0]


def test_evidence_question_cites_files_and_sources(tmp_path, quillmoor):
    md = _one(tmp_path, quillmoor, {"id": "E1", "topic": "Which AI vendors", "answerability": "evidence",
                                    "template": "vendor_list", "inputs": ["vendors.evidence"],
                                    "categories": ["llm"]})
    assert re.search(r"`[\w./-]+:\d+`", md)
    assert "OpenAI API" in md
    md = _one(tmp_path, quillmoor, {"id": "E2", "topic": "Agreements", "answerability": "evidence",
                                    "template": "agreements", "inputs": ["facts.baa_available"]})
    assert "source: https://" in md


def test_declared_question_is_marked(tmp_path, quillmoor):
    md = _one(tmp_path, quillmoor, {"id": "D1", "topic": "Residency", "answerability": "declared",
                                    "template": "residency", "inputs": ["commitments.data_residency"]})
    body = md.split("## D1")[1]
    assert NEEDS in body
    assert "grema-trace.yaml" in body


def test_declared_commitment_missing(tmp_path, write_tree):
    reg = build_register(write_tree({"requirements.txt": "openai==1\n"}), load_registry())
    md = _one(tmp_path, reg, {"id": "D1", "topic": "Residency", "answerability": "declared",
                                   "template": "residency", "inputs": ["commitments.data_residency"]})
    assert "No data-residency commitment is declared" in md
    assert NEEDS in md


def test_coverage_summary_first(quillmoor):
    qs = load_set("hscc-ai")
    md = render_answers(quillmoor, qs)
    n = {k: sum(1 for q in qs["questions"] if q["answerability"] == k) for k in ANSWERABILITY}
    head = md.split("\n## ")[0]
    assert f"{n['evidence']} evidence-backed" in head
    assert f"{n['declared']} declared" in head
    assert f"{n['policy']} policy-only" in head
    assert qs["set"]["url"] in head


def test_never_claims_compliance(quillmoor):
    for sid in [s["id"] for s in list_sets()]:
        md = render_answers(quillmoor, load_set(sid)).lower()
        assert "complies" not in md and "compliant" not in md and "—" not in md


def test_answers_json(quillmoor):
    qs = load_set("hscc-ai")
    data = json.loads(answers_json(quillmoor, qs))
    assert data["set"]["id"] == "hscc-ai"
    assert sum(data["coverage"].values()) == len(qs["questions"]) == len(data["questions"])
    pol = [q for q in data["questions"] if q["answerability"] == "policy"]
    assert pol and all(q["answer"] == [POLICY_LINE] for q in pol)
    assert all(q["needs_human_confirmation"] for q in data["questions"] if q["answerability"] == "declared")


# --- CLI ------------------------------------------------------------------

def test_cli_list_sets(capsys):
    assert main(["answers", "--list-sets"]) == 0
    out = capsys.readouterr().out
    assert "hscc-ai" in out and "generic" in out


def test_cli_set_and_format(capsys, tmp_path):
    assert main(["answers", str(FIXTURE), "--set", "hscc-ai"]) == 0
    assert "HSCC" in capsys.readouterr().out
    assert main(["answers", str(FIXTURE), "--set", "hscc-ai", "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["set"]["id"] == "hscc-ai"
    assert main(["answers", str(FIXTURE), "--set", "generic", "--format", "json", "--out", str(tmp_path)]) == 0
    assert json.loads((tmp_path / "answers-generic.json").read_text())["set"]["id"] == "generic"


def test_cli_set_from_file(capsys, tmp_path):
    p = _write_set(tmp_path, [{"id": "P1", "topic": "x", "answerability": "policy"}])
    assert main(["answers", str(FIXTURE), "--set", str(p)]) == 0
    assert "## P1" in capsys.readouterr().out


def test_cli_bad_set(capsys):
    assert main(["answers", str(FIXTURE), "--set", "nope"]) == 2
    assert "unknown question set" in capsys.readouterr().err


# --- export / redaction -----------------------------------------------------------

def _source_lines():
    """Every non-trivial line of scanned source in the fixture (declarations excluded: they are shared)."""
    lines = set()
    for p in FIXTURE.rglob("*"):
        if not p.is_file() or "out" in p.relative_to(FIXTURE).parts or p.name in ("grema-trace.yaml", "README.md"):
            continue
        for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if len(s) >= 12:
                lines.add(s)
    return lines


def test_redaction_keeps_only_identifiers(quillmoor):
    red = redact_register(quillmoor)
    text = json.dumps(red)
    for v in red["vendors"]:
        for e in v["evidence"]:
            assert e["match"] == e["value"]
        for x in v["exposure"]:
            assert x["match"] == x["setting"]
    for u in red["unattributed_regions"]:
        assert u["match"] == u["region"]
    assert "ServerlessSpec" not in text
    # the original register is untouched
    assert any("ServerlessSpec" in u["match"] for u in quillmoor["unattributed_regions"])


@pytest.mark.parametrize("fmt", ["md", "json"])
def test_bundle_leaks_no_source_lines(quillmoor, fmt):
    qs = load_set("hscc-ai")
    bundle = render_bundle_markdown(quillmoor, qs) if fmt == "md" else render_bundle_json(quillmoor, qs)
    leaked = [s for s in _source_lines() if s in bundle]
    assert leaked == []
    assert "backend/app/settings.py" in bundle   # file paths are kept


def test_cli_export(tmp_path, capsys):
    out = tmp_path / "bundle"
    assert main(["export", str(FIXTURE), "--set", "hscc-ai", "--out", str(out)]) == 0
    assert sorted(p.name for p in out.iterdir()) == ["grema-trace-summary.json", "grema-trace-summary.md"]
    data = json.loads((out / "grema-trace-summary.json").read_text())
    assert data["bundle"]["code_excerpts"] is False
    assert data["answers"]["set"]["id"] == "hscc-ai"
    assert data["register"]["vendors"]


def test_hscc_leaves_contract_questions_to_a_lawyer():
    qs = {str(q["id"]): q["answerability"] for q in load_set("hscc-ai")["questions"]}
    assert {qs[i] for i in ("2.2", "2.7", "3.52", "3.56")} == {"policy"}
    # Section 1 is for the buyer itself. Sections 2 and 3 are the 94 questions to a vendor.
    vendor = [a for i, a in qs.items() if not i.startswith("1.")]
    assert (len(qs), len(vendor)) == (101, 94)
    assert (vendor.count("evidence"), vendor.count("declared"), vendor.count("policy")) == (11, 1, 82)
