"""The reviewer log is append-only and hash-chained: any edit, deletion, insertion or reordering fails verify."""

import json

import pytest

from grema_trace import review
from grema_trace.cli import main

T = "2026-12-01T10:00:00Z"


@pytest.fixture
def log(tmp_path):
    p = tmp_path / "review.jsonl"
    review.append(p, "a.reviewer", "validate", "6.3.6", reason="register checked", time=T)
    review.append(p, "b.reviewer", "reject", "6.1.3", reason="CI check is not an AIA review", time=T)
    review.append(p, "a.reviewer", "modify", "6.3.1", before="partially met", after="not met",
                  reason="no corrective action on record", time=T)
    review.append(p, "c.reviewer", "annotate", "6.3.1", reason="re-test after recalibration", time=T)
    return p


def _lines(p):
    return p.read_text().splitlines()


def _write(p, lines):
    p.write_text("\n".join(lines) + "\n")


def test_chain_links_each_entry_to_the_previous(log):
    entries = review.read_log(log)
    assert [e["seq"] for e in entries] == [1, 2, 3, 4]
    assert entries[0]["prev"] == review.GENESIS
    for prev, cur in zip(entries, entries[1:], strict=False):
        assert cur["prev"] == prev["hash"]
    assert all(review.entry_hash(e) == e["hash"] for e in entries)
    assert review.verify_log(log) == []
    assert entries[2]["before"] == "partially met" and entries[2]["after"] == "not met"


def test_edited_entry_fails(log):
    lines = _lines(log)
    e = json.loads(lines[1])
    e["reason"] = "looks fine"
    lines[1] = json.dumps(e, sort_keys=True)
    _write(log, lines)
    problems = review.verify_log(log)
    assert any("entry 2: content does not match its hash" in x for x in problems)


def test_edit_with_recomputed_hash_breaks_the_next_link(log):
    lines = _lines(log)
    e = json.loads(lines[1])
    e["action"] = "validate"
    e["hash"] = review.entry_hash(e)
    lines[1] = json.dumps(e, sort_keys=True)
    _write(log, lines)
    assert any("entry 3: does not link" in x for x in review.verify_log(log))


def test_deleted_entry_fails(log):
    lines = _lines(log)
    del lines[1]
    _write(log, lines)
    problems = review.verify_log(log)
    assert any("entry 2" in x and "does not link" in x for x in problems)


def test_reordered_entries_fail(log):
    lines = _lines(log)
    lines[1], lines[2] = lines[2], lines[1]
    _write(log, lines)
    assert review.verify_log(log)


def test_truncation_is_caught_with_the_head_hash(log):
    head = review.read_log(log)[-1]["hash"]
    _write(log, _lines(log)[:-1])
    assert review.verify_log(log) == []  # a chain alone cannot see a cut tail
    assert any("head hash" in x for x in review.verify_log(log, head=head))


def test_garbage_and_extra_fields_fail(log):
    lines = _lines(log)
    e = json.loads(lines[0])
    e["approved_by"] = "someone"
    lines[0] = json.dumps(e)
    _write(log, lines + ["not json"])
    problems = review.verify_log(log)
    assert any("not valid JSON" in x for x in problems)
    _write(log, lines)
    assert any("unexpected field" in x for x in review.verify_log(log))


def test_append_refuses_a_tampered_log(log):
    lines = _lines(log)
    del lines[0]
    _write(log, lines)
    with pytest.raises(review.ReviewError, match="does not verify"):
        review.append(log, "a", "validate", "6.3.6")


@pytest.mark.parametrize("action,kw,msg", [
    ("reject", {}, "needs a reason"),
    ("annotate", {}, "needs a reason"),
    ("modify", {"before": "x"}, "before"),
    ("modify", {"before": "x", "after": "x"}, "differ"),
    ("approve", {}, "action must be one of"),
])
def test_actions_are_checked(tmp_path, action, kw, msg):
    with pytest.raises(review.ReviewError, match=msg):
        review.append(tmp_path / "r.jsonl", "a", action, "6.3.1", **kw)


def test_cli_add_and_verify(tmp_path, capsys):
    p = tmp_path / "r.jsonl"
    assert main(["review", "add", str(p), "--actor", "a", "--action", "validate", "--finding", "6.3.6",
                 "--time", T]) == 0
    assert main(["review", "add", str(p), "--actor", "b", "--action", "reject", "--finding", "6.1.3"]) == 2
    assert main(["review", "verify", str(p)]) == 0
    out = capsys.readouterr().out
    assert "1 entries, chain intact" in out
    head = out.strip().split("Head hash: ")[-1]
    lines = _lines(p)
    _write(p, [lines[0].replace('"6.3.6"', '"6.3.7"')])
    assert main(["review", "verify", str(p)]) == 1
    assert "FAILED" in capsys.readouterr().out
    assert main(["review", "verify", str(p), "--head", head]) == 1


def test_cli_verify_missing_log_exits_2(tmp_path):
    assert main(["review", "verify", str(tmp_path / "none.jsonl")]) == 2


def test_quillmoor_sample_log_verifies():
    from conftest import FIXTURE
    log = FIXTURE / "out" / "review.jsonl"
    assert review.verify_log(log) == []
    assert [e["action"] for e in review.read_log(log)] == ["validate", "modify", "reject", "annotate"]


def test_unicode_line_separators_do_not_break_the_log(tmp_path):
    p = tmp_path / "r.jsonl"
    review.append(p, "a", "annotate", "1", reason="x\u2028y\x85z", time=T)
    review.append(p, "a", "validate", "1", time=T)
    assert review.verify_log(p) == []
    assert review.read_log(p)[0]["reason"] == "x\u2028y\x85z"


def test_duplicate_keys_fail(log):
    lines = _lines(log)
    lines[1] = lines[1].replace('"action": "reject"', '"action": "reject", "action": "validate"')
    _write(log, lines)
    assert any("duplicate key" in x for x in review.verify_log(log))
