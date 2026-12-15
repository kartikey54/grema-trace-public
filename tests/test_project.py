"""The project file must never silently weaken a check (review finding H2)."""

import json

import pytest

from grema_trace.cli import main
from grema_trace.project import ProjectError, check_vendor_ids, load_project
from grema_trace.registry import load_registry


def write(tmp_path, text):
    f = tmp_path / "grema-trace.yaml"
    f.write_text(text)
    return f


@pytest.mark.parametrize("text", [
    # st/G: a trailing commitments: {} wiped the residency and training commitments
    "commitments:\n  data_residency: CA\n  no_training: true\ncommitments: {}\n",
    # st/C: agreement_signed false then true silently became true
    "vendors:\n  openai:\n    agreement_signed: false\n    agreement_signed: true\n",
    "commitments:\n  data_residency: CA\n  data_residency: US\n",
    "vendors:\n  openai: {}\n  openai: {agreement_signed: true}\n",
])
def test_duplicate_keys_are_errors(tmp_path, text):
    with pytest.raises(ProjectError, match="duplicate key"):
        load_project(write(tmp_path, text))


def test_duplicate_keys_lenient_warns(tmp_path):
    p = load_project(write(tmp_path, "commitments:\n  data_residency: CA\ncommitments: {}\n"), lenient=True)
    assert any("duplicate key 'commitments'" in w for w in p["warnings"])


@pytest.mark.parametrize("text,where", [
    ("commitment:\n  data_residency: CA\n", "top-level"),
    ("commitments:\n  data_residancy: CA\n", "commitment"),          # st/B typo
    ("vendors:\n  openai: {agreement_sigend: true}\n", "vendors.openai"),
])
def test_unknown_keys_are_errors(tmp_path, text, where):
    with pytest.raises(ProjectError, match=where):
        load_project(write(tmp_path, text))


def test_unknown_vendor_id_is_error_unless_lenient():
    reg = load_registry()
    project = {"vendors": {"open-ai": {"agreement_signed": True}}, "warnings": []}
    with pytest.raises(ProjectError, match="open-ai"):
        check_vendor_ids(project, reg)
    check_vendor_ids(project, reg, lenient=True)
    assert any("open-ai" in w for w in project["warnings"])


@pytest.fixture
def typo_repo(write_tree):
    return write_tree({
        "requirements.txt": "anthropic\n",
        "app.py": "import anthropic\n",
        "grema-trace.yaml": "commitments:\n  data_residancy: CA\nvendors:\n  anthropic:\n    agreement_signed: true\n"
                            "    zero_retention_enabled: true\n    training_opt_out: true\n",
    })


def test_cli_strict_by_default_exits_nonzero(typo_repo, tmp_path, capsys):
    assert main(["scan", str(typo_repo), "--out", str(tmp_path / "o")]) == 2
    err = capsys.readouterr().err
    assert "data_residancy" in err and "--lenient" in err


def test_cli_lenient_warnings_everywhere_and_no_plain_covered(typo_repo, tmp_path):
    out = tmp_path / "o"
    assert main(["scan", str(typo_repo), "--lenient", "--out", str(out)]) == 0
    md = (out / "vendor-register.md").read_text()
    head = md.split("## Vendor details")[0]
    assert "data_residancy" in head
    assert md.index("data_residancy") < md.index("| Vendor |")      # above the table
    data = json.loads((out / "vendor-register.json").read_text())
    assert any("data_residancy" in w for w in data["warnings"])
    assert all(v["status"] != "covered" for v in data["vendors"])
    assert any(r["rule"] == "PRJ-1" for r in data["vendors"][0]["reasons"])

    ans = tmp_path / "a"
    assert main(["answers", str(typo_repo), "--lenient", "--out", str(ans)]) == 0
    assert "data_residancy" in (ans / "answers.md").read_text().split("## ")[0]

    exp = tmp_path / "e"
    assert main(["export", str(typo_repo), "--lenient", "--out", str(exp)]) == 0
    bundle = (exp / "grema-trace-summary.md").read_text()
    assert bundle.index("data_residancy") < bundle.index("| Vendor |")
    assert any("data_residancy" in w for w in json.loads((exp / "grema-trace-summary.json").read_text())
               ["register"]["warnings"])


def test_no_commitments_is_stated(write_tree, tmp_path):
    root = write_tree({"app.py": "import anthropic\n", "requirements.txt": "openai\n"})
    out = tmp_path / "o"
    assert main(["scan", str(root), "--out", str(out)]) == 0
    md = (out / "vendor-register.md").read_text()
    assert ("No commitments declared: residency, retention and training rules were not evaluated" in md)
    data = json.loads((out / "vendor-register.json").read_text())
    assert set(data["project_file"]["not_evaluated"]) == {"residency", "retention", "training"}


def test_partial_commitments_list_rules_not_evaluated(write_tree, tmp_path):
    root = write_tree({"app.py": "import anthropic\n", "requirements.txt": "anthropic\n",
                       "grema-trace.yaml": "commitments: {data_residency: CA}\n"})
    out = tmp_path / "o"
    assert main(["scan", str(root), "--out", str(out)]) == 0
    md = (out / "vendor-register.md").read_text()
    assert "Not evaluated (no commitment declared): retention, training" in md


def test_yaml_merge_keys_still_load(tmp_path):
    p = load_project(write(tmp_path, "vendors:\n  anthropic: &b {agreement_signed: true}\n  openai:\n    <<: *b\n"
                           "    training_opt_out: true\n"))
    assert p["vendors"]["openai"] == {"agreement_signed": True, "training_opt_out": True}


def test_region_items_must_be_strings(tmp_path):
    with pytest.raises(ProjectError, match="region"):
        load_project(write(tmp_path, "vendors:\n  openai: {region: [[CA]]}\n"))
