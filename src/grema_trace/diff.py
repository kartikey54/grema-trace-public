"""Compare a fresh register with an approved baseline (for CI)."""

from __future__ import annotations

RANK = {"covered": 0, "verify": 1, "gap": 2}


def _valid(baseline) -> bool:
    if not isinstance(baseline, dict) or "schema_version" not in baseline:
        return False
    vendors, unrec = baseline.get("vendors"), baseline.get("unrecognized", [])
    if not isinstance(vendors, list) or not isinstance(unrec, list):
        return False
    return all(isinstance(v, dict) and isinstance(v.get("id"), str) for v in vendors) and all(
        isinstance(u, dict) and isinstance(u.get("kind"), str) and isinstance(u.get("value"), str) for u in unrec)


def _geos(v: dict) -> set:
    return {g.get("geo") for g in v.get("regions", []) if isinstance(g, dict) and g.get("geo") not in (None, "unknown")}


def diff_registers(baseline: dict, current: dict, strict: bool = False) -> tuple[int, str]:
    """Return (exit code, report).

    1 when a vendor or unrecognized item is new (with strict: also when a status gets worse or a vendor
    shows a new country). 2 when the baseline is not a valid register.
    """
    if not _valid(baseline):
        return 2, "Baseline is not a valid grema-trace vendor-register.json (schema_version, vendors[].id, " \
                  "unrecognized[].kind/value).\n"
    old = {v["id"]: v for v in baseline["vendors"]}
    new = {v["id"]: v for v in current["vendors"]}
    old_u = {(u["kind"], u["value"]) for u in baseline.get("unrecognized", [])}
    new_u = {(u["kind"], u["value"]) for u in current.get("unrecognized", [])}

    lines, failing = [], 0
    added = sorted(set(new) - set(old))
    removed = sorted(set(old) - set(new))
    added_u = sorted(new_u - old_u)
    for vid in added:
        lines.append(f"+ {vid} ({new[vid].get('name', vid)}): new vendor, status {new[vid].get('status')}")
    for k, val in added_u:
        lines.append(f"+ unrecognized {k} {val}: needs review")
    failing += len(added) + len(added_u)
    for vid in removed:
        lines.append(f"- {vid}: no longer detected")
    for vid in sorted(set(old) & set(new)):
        a, b = old[vid].get("status"), new[vid].get("status")
        if a != b:
            lines.append(f"~ {vid}: {a} -> {b}")
            if strict and RANK.get(b, 0) > RANK.get(a, 0):
                failing += 1
        for geo in sorted(_geos(new[vid]) - _geos(old[vid])):
            lines.append(f"~ {vid}: new country {geo}")
            failing += 1 if strict else 0
    if failing:
        lines.insert(0, f"Changes not in the approved baseline ({failing}):")
        return 1, "\n".join(lines) + "\n"
    return 0, "\n".join(["No new vendors or unrecognized items."] + lines) + "\n"
