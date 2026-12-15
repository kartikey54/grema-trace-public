import json
import subprocess
import sys

import pytest
import yaml

from grema_trace import __version__
from grema_trace.cli import main


@pytest.fixture
def repo(write_tree):
    return write_tree({
        "app/requirements.txt": "openai==1\nsentry-sdk\n",
        "app/main.py": "import openai\nkey = os.environ[\"OPENAI_API_KEY\"]\n",
        "grema-trace.yaml": "commitments: {data_residency: CA}\nvendors: {openai: {agreement_signed: true}}\n",
    })


def test_version(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--version"])
    assert e.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_scan_writes_outputs(repo, tmp_path, capsys):
    out = tmp_path / "out"
    assert main(["scan", str(repo), "--out", str(out)]) == 0
    assert sorted(p.name for p in out.iterdir()) == ["data-flow.mmd", "vendor-register.json", "vendor-register.md"]
    data = json.loads((out / "vendor-register.json").read_text())
    assert [v["id"] for v in data["vendors"]] == ["openai", "sentry"]
    assert "2 vendors detected" in capsys.readouterr().out


def test_scan_format_json_only(repo, tmp_path):
    out = tmp_path / "o"
    main(["scan", str(repo), "--out", str(out), "--format", "json"])
    assert sorted(p.name for p in out.iterdir()) == ["data-flow.mmd", "vendor-register.json"]


def test_scan_stamp(repo, tmp_path):
    out = tmp_path / "o"
    main(["scan", str(repo), "--out", str(out), "--stamp"])
    assert "generated_at" in json.loads((out / "vendor-register.json").read_text())


def test_scan_is_byte_identical_across_runs(repo, tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    main(["scan", str(repo), "--out", str(a)])
    main(["scan", str(repo), "--out", str(b)])
    for name in ("vendor-register.json", "vendor-register.md", "data-flow.mmd"):
        assert (a / name).read_bytes() == (b / name).read_bytes()


def test_alternate_registry_before_or_after_command(repo, tmp_path, vendor_factory):
    reg = tmp_path / "r.yaml"
    reg.write_text(yaml.safe_dump([vendor_factory("sentry", "errors", packages={"python": ["sentry-sdk"]}),
                                   vendor_factory("openai")]))
    for argv in (["--registry", str(reg), "scan", str(repo), "--out", str(tmp_path / "x")],
                 ["scan", str(repo), "--registry", str(reg), "--out", str(tmp_path / "x")]):
        assert main(argv) == 0
        data = json.loads((tmp_path / "x" / "vendor-register.json").read_text())
        assert [v["id"] for v in data["vendors"]] == ["sentry"]
        assert data["registry"]["source"] == "r.yaml"


def test_answers_stdout_and_file(repo, tmp_path, capsys):
    assert main(["answers", str(repo)]) == 0
    assert "# AI due-diligence answers (draft)" in capsys.readouterr().out
    main(["answers", str(repo), "--out", str(tmp_path / "a")])
    assert (tmp_path / "a" / "answers.md").exists()


def test_diff_exit_codes(repo, tmp_path, capsys):
    out = tmp_path / "o"
    main(["scan", str(repo), "--out", str(out)])
    base = out / "vendor-register.json"
    assert main(["diff", "--baseline", str(base), str(repo)]) == 0
    (repo / "app" / "requirements.txt").write_text("openai==1\nsentry-sdk\nposthog\n")
    # the built-in registry knows posthog
    assert main(["diff", "--baseline", str(base), str(repo)]) == 1
    assert "+ posthog" in capsys.readouterr().out
    assert main(["diff", "--baseline", str(tmp_path / "missing.json"), str(repo)]) == 2


def test_registry_validate(tmp_path, capsys, vendor_factory):
    assert main(["registry", "validate"]) == 0
    assert "OK" in capsys.readouterr().out
    bad = tmp_path / "bad.yaml"
    v = vendor_factory("x")
    v["category"] = "nope"
    bad.write_text(yaml.safe_dump([v]))
    assert main(["registry", "validate", str(bad)]) == 1
    assert "category" in capsys.readouterr().err


def test_bad_registry_on_scan_is_error(repo, tmp_path, capsys):
    bad = tmp_path / "bad.yaml"
    bad.write_text("- {}\n")
    assert main(["--registry", str(bad), "scan", str(repo), "--out", str(tmp_path / "o")]) == 2
    assert "failed validation" in capsys.readouterr().err


def test_missing_path_is_error(tmp_path, capsys):
    assert main(["scan", str(tmp_path / "nope")]) == 2


def test_project_warnings_go_to_stderr_when_lenient(write_tree, tmp_path, capsys):
    root = write_tree({"grema-trace.yaml": "commitments: {colour: blue}\n"})
    assert main(["scan", str(root), "--lenient", "--out", str(tmp_path / "o")]) == 0
    assert "colour" in capsys.readouterr().err


def test_console_entry_point_runs():
    r = subprocess.run([sys.executable, "-m", "grema_trace", "--version"], capture_output=True, text=True)
    assert r.returncode == 0 and __version__ in r.stdout
