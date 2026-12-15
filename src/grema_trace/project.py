"""The optional project file, grema-trace.yaml: what the company has signed,
configured and promised. Everything in it is a declaration, not evidence."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

PROJECT_FILE = "grema-trace.yaml"

COMMITMENT_KEYS = {"data_residency": str, "ai_zero_retention": bool, "no_training": bool}
VENDOR_KEYS = {
    "agreement_signed": bool,
    "zero_retention_enabled": bool,
    "training_opt_out": bool,
    "region": (str, list),
    "phi": bool,
    "note": str,
}
# The automated decision system the repository implements, for requirement sets such as gc-dadm. Each value is a
# declaration by the department or vendor, never evidence.
SYSTEM_KEYS = {
    "name": str,
    "impact_level": (str, int),
    "aia_published": bool,
    "peer_review_published": bool,
    "gba_plus_completed": bool,
    "training_provided": bool,
    "human_involvement": bool,
    "approval_obtained": bool,
    "recourse_options": bool,
}
IMPACT_LEVELS = ("I", "II", "III", "IV")
# Native evaluation of a decision dataset (grema-trace evaluate).
EVALUATION_KEYS = {
    "data": str, "label": str, "prediction": str, "positive": (str, int), "group": str, "score": str,
    "period": str, "baseline": str, "bins": int, "thresholds": dict,
}
THRESHOLD_KEYS = ("accuracy_min", "precision_min", "recall_min", "demographic_parity_diff_max",
                  "disparate_impact_min", "psi_max")


LENIENT_HINT = "To continue anyway, pass --lenient (the problems are then shown as warnings in every output)."


class ProjectError(Exception):
    pass


class _UniqueKeyLoader(yaml.SafeLoader):
    """A SafeLoader that records duplicate mapping keys instead of silently keeping the last one."""

    def __init__(self, stream):
        super().__init__(stream)
        self.duplicates: list[str] = []

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _value_node in node.value:
            if key_node.tag == "tag:yaml.org,2002:merge":
                continue
            key = self.construct_object(key_node, deep=True)
            try:
                hash(key)
            except TypeError:
                continue
            if key in seen:
                self.duplicates.append(f"duplicate key {key!r} (line {key_node.start_mark.line + 1})")
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def _safe_load_unique(text: str):
    loader = _UniqueKeyLoader(text)
    try:
        return loader.get_single_data(), loader.duplicates
    finally:
        loader.dispose()


def _check(value, typ, where):
    if not isinstance(value, typ) or (typ is not bool and isinstance(value, bool)):
        names = " or ".join(t.__name__ for t in (typ if isinstance(typ, tuple) else (typ,)))
        raise ProjectError(f"{where}: expected {names}, got {type(value).__name__}")


def load_project(path: str | Path | None, required: bool = False, lenient: bool = False) -> dict:
    """Load and check the project file. Duplicate and unknown keys are errors; with lenient=True they become
    warnings, and every output then shows the warnings and no vendor is reported as covered."""
    empty = {"commitments": {}, "vendors": {}, "system": {}, "evaluation": None, "warnings": [], "path": None}
    if path is None:
        return empty
    p = Path(path)
    if not p.is_file():
        if required:
            raise ProjectError(f"project file not found: {p}")
        return empty
    try:
        data, duplicates = _safe_load_unique(p.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise ProjectError(f"{p}: not valid YAML: {e}") from e
    data = data or {}
    if not isinstance(data, dict):
        raise ProjectError(f"{p}: top level must be a mapping")
    problems: list[str] = list(duplicates)
    for key in sorted(map(str, set(data) - {"commitments", "vendors", "system", "evaluation"})):
        problems.append(f"unknown top-level key {key!r}")

    commitments = {}
    raw_c = data.get("commitments") or {}
    _check(raw_c, dict, "commitments")
    for key, value in raw_c.items():
        if key not in COMMITMENT_KEYS:
            problems.append(f"unknown commitment {key!r} (known: {', '.join(sorted(COMMITMENT_KEYS))})")
            continue
        _check(value, COMMITMENT_KEYS[key], f"commitments.{key}")
        if key == "data_residency":
            value = value.strip().upper()
            if not re.fullmatch(r"[A-Z]{2}", value):
                raise ProjectError(f"commitments.data_residency: use a two-letter country code or EU, got {value!r}")
        commitments[key] = value

    vendors = {}
    raw_v = data.get("vendors") or {}
    _check(raw_v, dict, "vendors")
    for vid, decl in raw_v.items():
        decl = decl or {}
        _check(decl, dict, f"vendors.{vid}")
        clean = {}
        for key, value in decl.items():
            if key not in VENDOR_KEYS:
                problems.append(f"vendors.{vid}: unknown key {key!r} (known: {', '.join(sorted(VENDOR_KEYS))})")
                continue
            _check(value, VENDOR_KEYS[key], f"vendors.{vid}.{key}")
            if key == "region":
                items = value if isinstance(value, list) else [value]
                if not all(isinstance(x, str) for x in items):
                    raise ProjectError(f"vendors.{vid}.region: expected a country code or a list of them")
                value = [x.strip().upper() for x in items]
            clean[key] = value
        vendors[str(vid)] = clean
    system = _system(data.get("system") or {}, problems)
    evaluation = _evaluation(data.get("evaluation"), problems)
    if problems and not lenient:
        raise ProjectError(f"{p}: " + "; ".join(problems) + ". " + LENIENT_HINT)
    warnings = [f"{w}: ignored" if w.startswith(("unknown", "vendors.", "system.", "evaluation."))
                else f"{w}: the last value was used" for w in problems]
    return {"commitments": commitments, "vendors": vendors, "system": system, "evaluation": evaluation,
            "warnings": warnings, "path": str(p)}


def impact_level(value) -> str:
    """Normalize an Algorithmic Impact Assessment level (1-4 or I-IV) to a Roman numeral."""
    text = str(value).strip().upper()
    if text in ("1", "2", "3", "4"):
        text = IMPACT_LEVELS[int(text) - 1]
    if text not in IMPACT_LEVELS:
        raise ProjectError(f"system.impact_level: use I, II, III or IV (or 1-4), got {value!r}")
    return text


def _system(raw, problems: list) -> dict:
    _check(raw, dict, "system")
    out = {}
    for key, value in raw.items():
        if key not in SYSTEM_KEYS:
            problems.append(f"system: unknown key {key!r} (known: {', '.join(sorted(SYSTEM_KEYS))})")
            continue
        _check(value, SYSTEM_KEYS[key], f"system.{key}")
        out[key] = impact_level(value) if key == "impact_level" else value
    return out


def _evaluation(raw, problems: list) -> dict | None:
    if raw is None:
        return None
    _check(raw, dict, "evaluation")
    out = {}
    for key, value in raw.items():
        if key not in EVALUATION_KEYS:
            problems.append(f"evaluation: unknown key {key!r} (known: {', '.join(sorted(EVALUATION_KEYS))})")
            continue
        _check(value, EVALUATION_KEYS[key], f"evaluation.{key}")
        out[key] = value
    for key in ("data", "label", "prediction"):
        if not out.get(key):
            raise ProjectError(f"evaluation.{key} is required (the CSV file, its outcome column and its "
                               "decision column)")
    if ("period" in out) != ("baseline" in out):
        raise ProjectError("evaluation: set both period (the column that splits the rows) and baseline (its "
                           "value for the reference rows), or neither")
    if "bins" in out and out["bins"] < 2:
        raise ProjectError("evaluation.bins: use 2 or more")
    thresholds = {}
    for key, value in (out.get("thresholds") or {}).items():
        if key not in THRESHOLD_KEYS:
            problems.append(f"evaluation.thresholds: unknown key {key!r} (known: {', '.join(THRESHOLD_KEYS)})")
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ProjectError(f"evaluation.thresholds.{key}: expected a number, got {type(value).__name__}")
        thresholds[key] = float(value)
    out["thresholds"] = thresholds
    return out


def check_vendor_ids(project: dict, registry, lenient: bool = False) -> None:
    """A declaration for a vendor id the registry does not know is most likely a typo (open-ai for openai)
    and would silently not apply."""
    known = {v["id"] for v in registry.vendors}
    bad = sorted(set(project.get("vendors", {})) - known)
    if not bad:
        return
    msg = "declared vendor id(s) not in the registry, so the declarations do not apply: " + ", ".join(bad)
    if not lenient:
        raise ProjectError(f"{msg}. {LENIENT_HINT}")
    project.setdefault("warnings", []).append(msg)

