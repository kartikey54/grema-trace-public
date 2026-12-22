"""Golden-file test: the committed demo outputs must match a fresh run.

Regenerate after an intended change with:
    UPDATE_GOLDEN=1 pytest tests/test_golden.py
"""

import os

import pytest
from conftest import FIXTURE

from grema_trace import __version__
from grema_trace.answers import answers_json, load_set, render_answers
from grema_trace.evaluate import evaluation_json, render_evaluation, run_evaluation
from grema_trace.project import load_project
from grema_trace.register import build_register
from grema_trace.registry import load_registry
from grema_trace.render import render_json, render_markdown, render_mermaid

OUT = FIXTURE / "out"


@pytest.fixture(scope="module")
def outputs():
    reg = build_register(FIXTURE, load_registry())
    project = load_project(FIXTURE / "grema-trace.yaml")
    ev = run_evaluation(project["evaluation"], FIXTURE)
    ctx = {"system": project["system"], "evaluation": ev}
    return {
        "vendor-register.md": render_markdown(reg),
        "vendor-register.json": render_json(reg),
        "data-flow.mmd": render_mermaid(reg),
        "answers.md": render_answers(reg),
        "answers-hscc-ai.md": render_answers(reg, load_set("hscc-ai")),
        "answers-hscc-ai.json": answers_json(reg, load_set("hscc-ai")),
        "answers-gc-dadm.md": render_answers(reg, load_set("gc-dadm"), ctx),
        "answers-gc-dadm.json": answers_json(reg, load_set("gc-dadm"), ctx),
        "evaluation.md": render_evaluation(ev, __version__),
        "evaluation.json": evaluation_json(ev, __version__),
    }


@pytest.mark.parametrize("name", ["vendor-register.md", "vendor-register.json", "data-flow.mmd", "answers.md",
                                  "answers-hscc-ai.md", "answers-hscc-ai.json", "answers-gc-dadm.md",
                                  "answers-gc-dadm.json", "evaluation.md", "evaluation.json"])
def test_golden(outputs, name):
    path = OUT / name
    if os.environ.get("UPDATE_GOLDEN"):
        OUT.mkdir(exist_ok=True)
        path.write_text(outputs[name], encoding="utf-8")
    assert path.read_text(encoding="utf-8") == outputs[name], f"{name} changed; see tests/test_golden.py"


def test_fixture_covers_nothing_on_somebodys_word(outputs):
    import json
    data = json.loads(outputs["vendor-register.json"])
    assert {v["status"] for v in data["vendors"]} == {"verify", "gap"}
    cats = {v["category"] for v in data["vendors"]}
    assert {"llm", "speech", "vector", "tracing", "errors", "analytics", "support", "cloud"} <= cats


def test_no_em_dashes_in_outputs(outputs):
    for text in outputs.values():
        assert "\u2014" not in text
