"""scripts/approvals.py: whose approval counts. No network: GitHub's answers are made up here."""

import copy
import importlib.util
import socket
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "approvals.py"
spec = importlib.util.spec_from_file_location("approvals", SCRIPT)
approvals = importlib.util.module_from_spec(spec)
spec.loader.exec_module(approvals)

TEXT = """vendors:
  openai:
    agreement_signed: true
    training_opt_out: false
  aws:
    region: [CA]
"""


def pull(n=1, author="dev", reviewer="legal", state="APPROVED", **more):
    return {"url": f"https://github.com/o/r/pull/{n}", "merged": True, "baseRefName": "main", "headRefOid": f"h{n}",
            "author": {"login": author},
            "latestOpinionatedReviews": {"nodes": [{"state": state, "submittedAt": "2026-12-01T10:00:00Z",
                                                    "author": {"login": reviewer}, "commit": {"oid": f"h{n}"}}]},
            **more}


def head(*ranges, text=TEXT):
    blame = [{"startingLine": a, "endingLine": b, "commit": {"oid": "c", "associatedPullRequests": {"nodes": pulls}}}
             for a, b, pulls in ranges]
    return {"name": "main", "target": {"file": {"object": {"text": text}}, "blame": {"ranges": blame}}}


def check(h, approvers=("Legal",), at=None):
    return approvals.check(h, approvers, lambda oid: (at or {}).get(oid, TEXT))


def test_names_the_account_that_approved():
    assert check(head((1, 6, [pull()]))) == {
        k: [{"account": "legal", "on": "2026-12-01", "url": "https://github.com/o/r/pull/1"}]
        for k in ("openai.agreement_signed", "aws.region")}


@pytest.mark.parametrize("bad", [
    pull(reviewer="somebody"), pull(author="legal"), pull(author="LEGAL"), pull(state="CHANGES_REQUESTED"),
    pull(merged=False), pull(baseRefName="old"), pull(headRefOid="pushed-after-the-approval"), pull(author=None) | {
        "latestOpinionatedReviews": {"nodes": []}},
], ids=["not named", "own pull request", "own, other case", "asked for changes", "not merged", "other branch",
        "changed after approval", "no review"])
def test_does_not_count(bad):
    assert set(check(head((1, 6, [bad]))).values()) == {None}


def test_a_direct_push_is_not_approved():
    assert set(check(head((1, 6, []))).values()) == {None}


def test_a_new_line_above_does_not_hand_the_approval_to_another_vendor():
    # Somebody pushed line 2, which turns the approved lines into statements about another vendor.
    moved = TEXT.replace("openai", "anthropic")
    got = check(head((1, 1, [pull()]), (2, 2, []), (3, 6, [pull()]), text=moved))
    assert got["anthropic.agreement_signed"] is None and got["aws.region"]


def test_what_was_approved_must_be_what_stands_there():
    assert check(head((1, 6, [pull()])), at={"h1": TEXT.replace("true", "false")})["openai.agreement_signed"] is None
    assert set(check(head((1, 6, [pull()])), at={"h1": None}).values()) == {None}


def test_every_part_needs_its_own_approval():
    two = head((1, 2, [pull(1)]), (3, 3, [pull(2)]), (4, 6, [pull(1)]))
    assert [x["url"][-1] for x in check(two)["openai.agreement_signed"]] == ["1", "2"]
    half = copy.deepcopy(two)
    half["target"]["blame"]["ranges"][1]["commit"]["associatedPullRequests"]["nodes"] = []
    assert check(half)["openai.agreement_signed"] is None


def test_a_list_over_several_lines_needs_all_of_them():
    text = "vendors:\n  aws:\n    region:\n      - CA\n      - US\nsystem:\n  aia_published: true\n"
    assert approvals.claims(text) == {"aws.region": (["CA", "US"], {1, 2, 3, 4, 5}),
                                      "system.aia_published": (True, {6, 7})}


def test_without_an_answer_nothing_is_approved(monkeypatch, capsys):
    def fail(*a, **k):
        raise RuntimeError("no answer")
    monkeypatch.setattr(approvals, "ask", fail)
    assert approvals.main(["o/r", "--approver", "legal"]) == 2
    assert "nothing is approved" in capsys.readouterr().err


def test_a_scan_opens_no_connection(monkeypatch, capsys):
    from conftest import FIXTURE

    from grema_trace.cli import main

    def refuse(*a, **k):
        raise AssertionError("a scan must stay offline")
    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr("subprocess.Popen", refuse)
    assert main(["scan", str(FIXTURE)]) in (0, 1)
