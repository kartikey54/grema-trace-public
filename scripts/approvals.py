#!/usr/bin/env python3
"""Who approved what somebody typed into grema-trace.yaml?

    python scripts/approvals.py OWNER/REPO --approver LOGIN [--approver LOGIN ...] [--path grema-trace.yaml]

grema-trace itself never uses the network and treats every statement in that file as "said, not approved". This
separate script asks GitHub, through a signed-in `gh`. A statement counts as approved only when every line that
makes it up came in through a merged pull request, somebody named with --approver approved its last version, that
person did not open it, and it already said the same thing. Nothing is written back, and a scan does not read this.

It shows which account approved, not who sat at it, and not what the signed document says.
Exit code: 0 when everything is approved, 1 when something is not, 2 when GitHub could not be asked.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys

import yaml

SAID = "said, not approved"
# Statements that claim something is in order. The others already count against the vendor.
VENDOR_CLAIMS = {"agreement_signed": True, "zero_retention_enabled": True, "training_opt_out": True, "phi": False,
                 "region": None}
HEAD = """query($owner: String!, $name: String!, $path: String!) { repository(owner: $owner, name: $name) {
  defaultBranchRef { name target { ... on Commit { file(path: $path) { object { ... on Blob { text } } }
    blame(path: $path) { ranges { startingLine endingLine commit { oid associatedPullRequests(first: 20) { nodes {
      url merged baseRefName headRefOid author { login }
      latestOpinionatedReviews(first: 100) { nodes { state submittedAt author { login } commit { oid } } }
    } } } } } } } } } }"""
AT = """query($owner: String!, $name: String!, $at: String!) { repository(owner: $owner, name: $name) {
  object(expression: $at) { ... on Blob { text } } } }"""


def claims(text: str) -> dict:
    """{"openai.agreement_signed": (value, {line numbers})}. The lines of the parents count too, or a new line
    above an approved one could hand it to another vendor."""
    out = {}
    root = yaml.compose(text, Loader=yaml.SafeLoader)

    def pairs(node):
        return node.value if isinstance(node, yaml.MappingNode) else []

    def lines(node):
        # A block ends at the start of the line after it.
        last = node.end_mark.line + (node.end_mark.column > 0)
        return set(range(node.start_mark.line + 1, max(last, node.start_mark.line + 1) + 1))

    def value(node):
        return yaml.safe_load(yaml.serialize(node))

    def add(name, found, where):
        # The same statement twice: the last one counts, and all of its lines must be approved.
        out[name] = (found, where | out.get(name, (None, set()))[1])

    for section, body in pairs(root):
        if section.value == "vendors":
            for vendor, facts in pairs(body):
                for key, node in pairs(facts):
                    if key.value in VENDOR_CLAIMS and VENDOR_CLAIMS[key.value] in (None, value(node)):
                        add(f"{vendor.value}.{key.value}", value(node),
                            lines(section) | lines(vendor) | lines(key) | lines(node))
        elif section.value == "system":
            for key, node in pairs(body):
                if value(node) is True:
                    add(f"system.{key.value}", True, lines(section) | lines(key) | lines(node))
    return out


def approval(pull: dict, branch: str, approvers: set) -> dict | None:
    """The review that counts for this pull request, if there is one."""
    opened = ((pull.get("author") or {}).get("login") or "").lower()
    if not pull["merged"] or pull["baseRefName"] != branch:
        return None
    for review in pull["latestOpinionatedReviews"]["nodes"]:
        login = ((review.get("author") or {}).get("login") or "").lower()
        last_version = (review.get("commit") or {}).get("oid") == pull["headRefOid"]
        if review["state"] == "APPROVED" and last_version and login in approvers and login != opened:
            return {"account": login, "on": review["submittedAt"][:10], "url": pull["url"]}
    return None


def check(head: dict, approvers, text_at) -> dict:
    """{"openai.agreement_signed": [approvals] or None}. `text_at(oid)` is the file in that version, or None."""
    names = {a.lower() for a in approvers}
    branch, commit = head["name"], head["target"]
    out = {}
    for name, (value, lines) in claims(commit["file"]["object"]["text"]).items():
        found, covered = {}, set()
        for r in commit["blame"]["ranges"]:
            mine = lines & set(range(r["startingLine"], r["endingLine"] + 1))
            for pull in r["commit"]["associatedPullRequests"]["nodes"] if mine else []:
                ok = approval(pull, branch, names)
                # What was approved must be what stands there now.
                if ok and claims(text_at(pull["headRefOid"]) or "").get(name, (None,))[0] == value:
                    found[ok["url"]] = ok
                    covered |= mine
                    break
        out[name] = list(found.values()) if covered == lines else None
    return out


def ask(query: str, **fields) -> dict:
    args = [x for k, v in fields.items() for x in ("-f", f"{k}={v}")]
    run = subprocess.run(["gh", "api", "graphql", "-f", f"query={query}", *args], capture_output=True, text=True)
    if run.returncode:
        raise RuntimeError(run.stderr.strip() or "gh failed")
    return json.loads(run.stdout)["data"]["repository"]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("repo", help="OWNER/REPO on GitHub")
    p.add_argument("--approver", action="append", required=True, help="a GitHub login that may approve")
    p.add_argument("--path", default="grema-trace.yaml")
    a = p.parse_args(argv)
    owner, _, name = a.repo.partition("/")

    def text_at(oid):
        return (ask(AT, owner=owner, name=name, at=f"{oid}:{a.path}")["object"] or {}).get("text")

    try:
        head = ask(HEAD, owner=owner, name=name, path=a.path)["defaultBranchRef"]
        if not head or not head["target"]["file"]:
            raise RuntimeError(f"{a.path} is not on the default branch of {a.repo}")
        result = check(head, a.approver, text_at)
    except (RuntimeError, OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as err:
        print(f"could not check, so nothing is approved: {err}", file=sys.stderr)
        return 2
    for claim, approvals in sorted(result.items()):
        print(f"{claim}: " + ("; ".join(f"approved from the account of {x['account']} on {x['on']}, {x['url']}"
                                        for x in approvals) if approvals else SAID))
    return 0 if all(result.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
