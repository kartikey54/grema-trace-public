"""Reviewer decisions on findings: an append-only JSONL log in which every entry is hash-chained to the one
before it, so editing, deleting, inserting or reordering an entry is detected by `verify`."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

ACTIONS = ("validate", "reject", "modify", "annotate")
GENESIS = "0" * 64
FIELDS = ("seq", "time", "actor", "action", "finding", "before", "after", "reason", "prev")


class ReviewError(Exception):
    pass


def canonical(entry: dict) -> bytes:
    """The bytes that are hashed: every field except the hash, as sorted, compact JSON."""
    body = {k: entry[k] for k in FIELDS}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def entry_hash(entry: dict) -> str:
    return hashlib.sha256(canonical(entry)).hexdigest()


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _no_duplicates(pairs):
    keys = [k for k, _ in pairs]
    dup = sorted({k for k in keys if keys.count(k) > 1})
    if dup:
        raise ValueError(f"duplicate key(s) {', '.join(dup)}")
    return dict(pairs)


def read_log(path: str | Path) -> list[dict]:
    """Parse the log. A line that is not a JSON object raises ReviewError with its line number."""
    p = Path(path)
    if not p.exists():
        return []
    entries = []
    lines = p.read_text(encoding="utf-8").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for n, line in enumerate(lines, start=1):
        if not line.strip():
            raise ReviewError(f"{p}: line {n}: empty line in the log")
        try:
            obj = json.loads(line, object_pairs_hook=_no_duplicates)
        except ValueError as e:
            raise ReviewError(f"{p}: line {n}: not valid JSON ({e})") from None
        if not isinstance(obj, dict):
            raise ReviewError(f"{p}: line {n}: not a JSON object")
        entries.append(obj)
    return entries


def verify_entries(entries: list[dict], head: str | None = None) -> list[str]:
    """Return the problems found; an empty list means the chain is intact. With head, the last entry's hash
    must equal it (detects entries cut from the end, which a chain alone cannot)."""
    problems = []
    prev = GENESIS
    for n, e in enumerate(entries, start=1):
        missing = [k for k in (*FIELDS, "hash") if k not in e]
        if missing:
            problems.append(f"entry {n}: missing field(s) {', '.join(missing)}")
            prev = e.get("hash", "")
            continue
        extra = sorted(set(e) - {*FIELDS, "hash"})
        if extra:
            problems.append(f"entry {n}: unexpected field(s) {', '.join(extra)} (not covered by the hash)")
        if e["seq"] != n:
            problems.append(f"entry {n}: sequence number is {e['seq']!r}, expected {n} (entry removed, inserted "
                            "or reordered)")
        if e["prev"] != prev:
            problems.append(f"entry {n}: does not link to the previous entry's hash (entry removed, inserted, "
                            "reordered or edited)")
        if entry_hash(e) != e["hash"]:
            problems.append(f"entry {n}: content does not match its hash (entry edited)")
        if e["action"] not in ACTIONS:
            problems.append(f"entry {n}: unknown action {e['action']!r}")
        prev = e["hash"]
    if head is not None and prev != head:
        problems.append(f"head hash is {prev}, expected {head} (entries removed from the end or added)")
    return problems


def verify_log(path: str | Path, head: str | None = None) -> list[str]:
    try:
        entries = read_log(path)
    except ReviewError as e:
        return [str(e)]
    return verify_entries(entries, head)


def _check_action(action: str, before, after, reason: str) -> None:
    if action not in ACTIONS:
        raise ReviewError(f"action must be one of {', '.join(ACTIONS)}, got {action!r}")
    if action in ("reject", "annotate") and not reason:
        raise ReviewError(f"{action} needs a reason")
    if action == "modify" and (before is None or after is None or before == after):
        raise ReviewError("modify needs the original (before) and the changed value (after), and they must differ")


def append(path: str | Path, actor: str, action: str, finding: str, reason: str = "", before=None, after=None,
           time: str | None = None) -> dict:
    """Append one reviewer decision. Refuses to write to a log whose chain does not verify."""
    if not actor or not finding:
        raise ReviewError("an entry needs an actor and a finding id")
    _check_action(action, before, after, reason)
    p = Path(path)
    entries = read_log(p)
    problems = verify_entries(entries)
    if problems:
        raise ReviewError(f"{p}: the log does not verify, so nothing was appended: " + "; ".join(problems))
    entry = {"seq": len(entries) + 1, "time": time or _now(), "actor": actor, "action": action,
             "finding": finding, "before": before, "after": after, "reason": reason,
             "prev": entries[-1]["hash"] if entries else GENESIS}
    entry["hash"] = entry_hash(entry)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, sort_keys=True, ensure_ascii=True) + "\n")
    return entry


def finding_history(entries: list[dict], finding: str) -> list[dict]:
    return [e for e in entries if e.get("finding") == finding]
