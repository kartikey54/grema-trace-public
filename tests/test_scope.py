"""Every output states what the scan covered and what it skipped (review finding M3)."""

import json

import pytest

from grema_trace.cli import main
from grema_trace.detectors import MAX_LINE_CHARS


@pytest.fixture
def repo(write_tree):
    return write_tree({
        "requirements.txt": "anthropic\n",
        "app.py": "import anthropic\n",
        "big.py": "x = 1\n" * (1024 * 1024 // 6 + 10),
        "blob.py": b"\x00\x01binary",
        "long.js": "a" * (MAX_LINE_CHARS + 5) + "\n",
        "vendored/thing.py": "import openai\n",
        "build/out.py": "import openai\n",
        "secrets.env": "X=1\n",
        ".grematraceignore": "# comment\nvendored/\n*.env\n",
    })


def test_scope_in_json(repo, tmp_path):
    out = tmp_path / "o"
    assert main(["scan", str(repo), "--out", str(out)]) == 0
    scope = json.loads((out / "vendor-register.json").read_text())["scope"]
    assert scope["files_scanned"] == 3            # requirements.txt, app.py, long.js
    assert scope["skipped"] == {"ignored": 2, "binary": 1, "too_large": 1, "unreadable": 0}
    assert scope["skipped_dirs"] == ["build"]
    assert scope["lines_truncated"] == 1 and scope["files_with_truncated_lines"] == ["long.js"]
    assert scope["ignore_file"] == {"path": ".grematraceignore", "patterns": ["vendored/", "*.env"]}
    assert scope["registry"]["source"] == "builtin"
    assert scope["registry"]["checked_newest"] >= scope["registry"]["checked_oldest"] > "2026"


def test_scope_in_markdown_answers_mermaid_and_export(repo, tmp_path):
    out = tmp_path / "o"
    main(["scan", str(repo), "--out", str(out)])
    md = (out / "vendor-register.md").read_text()
    head = md.split("| Vendor |")[0]
    for text in ("3 files scanned", "2 ignored", "1 binary", "1 over 1 MB", "1 line(s) cut at 4096 characters",
                 "`vendored/`", "`*.env`", "build"):
        assert text in head, text
    assert "Registry: builtin" in head and "facts checked" in head
    assert "Scope:" in (out / "data-flow.mmd").read_text()

    ans = tmp_path / "a"
    main(["answers", str(repo), "--out", str(ans)])
    assert "3 files scanned" in (ans / "answers.md").read_text().split("## ")[0]

    exp = tmp_path / "e"
    main(["export", str(repo), "--out", str(exp)])
    assert "3 files scanned" in (exp / "grema-trace-summary.md").read_text()
    assert json.loads((exp / "grema-trace-summary.json").read_text())["register"]["scope"]["files_scanned"] == 3


def test_no_ignore_file_is_stated(write_tree, tmp_path):
    root = write_tree({"app.py": "import anthropic\n"})
    main(["scan", str(root), "--out", str(tmp_path / "o")])
    md = (tmp_path / "o" / "vendor-register.md").read_text()
    assert "Ignore file: none" in md


def test_scope_in_diff_output(repo, tmp_path, capsys):
    out = tmp_path / "o"
    main(["scan", str(repo), "--out", str(out), "--format", "json"])
    capsys.readouterr()
    assert main(["diff", str(repo), "--baseline", str(out / "vendor-register.json")]) == 0
    assert "3 files scanned" in capsys.readouterr().out
