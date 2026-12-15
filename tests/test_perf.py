"""An untrusted repository must not be able to hang a scan (review finding M1)."""

import time

import pytest

from grema_trace.detectors import MAX_LINE_CHARS
from grema_trace.engine import scan
from grema_trace.registry import load_registry

N = 1_000_000
# The reviewer's crafted inputs (redos/gen.py) plus the URL shape that was quadratic.
SHAPES = {
    "a.py": "x" * N, "b.py": "KEY=" * (N // 4), "c.py": "://" + "a" * N, "d.py": "Bearer " + "a " * (N // 2),
    "e.yaml": "location: " * (N // 10), "f.py": "us-east-" * (N // 8), "g.js": "import " + "{a," * (N // 3),
    "h.py": "from openai import " + "(a," * (N // 4), "i.tf": 'resource "' * (N // 10), "j.env": "A_KEY" * (N // 5),
    "k.py": "https://" + "a." * (N // 2), "l.py": "openai." * (N // 7), "m.py": '"' + '\\"' * (N // 2),
    "n.json": "{" * N, "o.py": "-" * N + "@", "q.py": "x" * N + "://", "r.py": "replayIntegration(" * (N // 18),
    "s.py": "password=" * (N // 9), "t.py": "-----BEGIN " * (N // 11), "u.py": "a=" + "A" * N,
    "v.py": "AKIA" + "A" * N, "w.py": "eyJ" + "a" * N, "x.py": "sig=" * (N // 4), "y.py": "Basic " * (N // 6),
}
BUDGET_S = 4.0


@pytest.fixture(scope="module")
def registry():
    return load_registry()


@pytest.mark.parametrize("name", sorted(SHAPES))
def test_one_megabyte_single_line_scans_quickly(tmp_path, registry, name):
    (tmp_path / name).write_text(SHAPES[name][: 1024 * 1024 - 1])
    t = time.perf_counter()
    r = scan(tmp_path, registry)
    assert time.perf_counter() - t < BUDGET_S, name
    assert r["stats"]["lines_truncated"] == 1


@pytest.mark.parametrize("name", sorted(SHAPES))
def test_one_megabyte_of_max_length_lines_scans_quickly(tmp_path, registry, name):
    line = SHAPES[name][: MAX_LINE_CHARS - 1]
    (tmp_path / name).write_text("\n".join([line] * ((1024 * 1024 - 1) // MAX_LINE_CHARS)))
    t = time.perf_counter()
    scan(tmp_path, registry)
    assert time.perf_counter() - t < BUDGET_S, name


def test_long_line_is_truncated_and_noted(tmp_path, registry):
    pad = "x" * (MAX_LINE_CHARS + 10)
    (tmp_path / "app.py").write_text("import anthropic\n" + pad + ' "https://api.openai.com"\n')
    r = scan(tmp_path, registry)
    assert [v["id"] for v in r["vendors"]] == ["anthropic"]
    assert r["stats"]["lines_truncated"] == 1
    assert r["stats"]["files_with_truncated_lines"] == ["app.py"]


@pytest.mark.parametrize("text", ["a" * N + "://", "://" + "a" * N, "a" * N])
def test_url_host_regex_is_linear_without_the_line_cap(text):
    from grema_trace.detectors import _HOST_IN_URL_RE
    t = time.perf_counter()
    list(_HOST_IN_URL_RE.finditer(text))
    assert time.perf_counter() - t < 1.0


def test_vendor_token_on_every_long_line_scans_quickly(tmp_path, registry):
    # Fresh-review finding: redaction of every hit line was slow on long digit runs.
    for name, filler in (("a.py", "1"), ("b.py", "-api"), ("c.py", "-key")):
        body = "\n".join(f"x = 'api.openai.com' {i} " + filler * (4000 // len(filler)) for i in range(250))
        (tmp_path / name).write_text(body)
    t = time.perf_counter()
    scan(tmp_path, registry)
    assert time.perf_counter() - t < BUDGET_S
