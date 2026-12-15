"""Native evaluation of an automated decision system's outputs: accuracy, precision, recall, demographic-parity
difference, disparate-impact ratio and population stability index (PSI) drift, computed from a decision CSV and
checked against thresholds declared in grema-trace.yaml. Pure Python; no third-party evaluation libraries."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

from grema_trace.render import FOOTER, code

PSI_EPSILON = 1e-4  # stands in for an empty bin so the logarithm stays finite
DEFAULT_BINS = 10
METRICS = (
    # key, label, threshold key, direction, rule
    ("accuracy", "Accuracy", "accuracy_min", "min", "EVAL-ACC"),
    ("precision", "Precision", "precision_min", "min", "EVAL-PREC"),
    ("recall", "Recall", "recall_min", "min", "EVAL-REC"),
    ("demographic_parity_difference", "Demographic-parity difference", "demographic_parity_diff_max", "max",
     "EVAL-DPD"),
    ("disparate_impact_ratio", "Disparate-impact ratio", "disparate_impact_min", "min", "EVAL-DI"),
    ("psi", "Population stability index (drift)", "psi_max", "max", "EVAL-PSI"),
)
NATIVE_NOTE = ("Computed natively by grema-trace in pure Python (no third-party evaluation or fairness "
               "libraries). The results describe this dataset only, not the system in general.")


class EvaluationError(Exception):
    pass


def _ratio(num: float, den: float) -> float | None:
    return num / den if den else None


def read_rows(path: str | Path) -> list[dict]:
    p = Path(path)
    try:
        with p.open(newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            rows = list(reader)
            columns = reader.fieldnames or []
    except OSError as e:
        raise EvaluationError(f"cannot read evaluation data {p}: {e}") from e
    if not rows:
        raise EvaluationError(f"{p}: no data rows")
    for n, r in enumerate(rows, start=2):
        if None in r or any(v is None for v in r.values()):
            raise EvaluationError(f"{p}: line {n}: has {'more' if None in r else 'fewer'} fields than the header")
    return [dict(r, __columns__=columns) for r in rows]


def _check_binary(rows: list[dict], cfg: dict, positive: str, path: str) -> None:
    """Outcome and decision columns together hold the positive value and one other value, so a typo or a
    yes/no column is not silently read as all negative."""
    cols = (cfg["label"], cfg["prediction"])
    values = sorted({r[c].strip() for r in rows for c in cols})
    if positive not in values or len(values) > 2:
        raise EvaluationError(f"{path}: columns {cols[0]!r} and {cols[1]!r} must hold the positive value "
                              f"{positive!r} and one other value; found {', '.join(map(repr, values[:6]))}")


def _require_columns(rows: list[dict], cfg: dict, path: str) -> None:
    columns = set(rows[0]["__columns__"])
    for key in ("label", "prediction", "group", "score", "period"):
        col = cfg.get(key)
        if col and col not in columns:
            raise EvaluationError(f"{path}: evaluation.{key} names column {col!r}, which is not in the file "
                                  f"(columns: {', '.join(sorted(columns))})")


def confusion(rows: list[dict], label: str, prediction: str, positive: str) -> dict:
    c = {"tp": 0, "fp": 0, "tn": 0, "fn": 0}
    for r in rows:
        actual = r[label].strip() == positive
        decided = r[prediction].strip() == positive
        c[("t" if actual == decided else "f") + ("p" if decided else "n")] += 1
    return c


def performance(c: dict) -> dict:
    n = c["tp"] + c["fp"] + c["tn"] + c["fn"]
    return {"accuracy": _ratio(c["tp"] + c["tn"], n), "precision": _ratio(c["tp"], c["tp"] + c["fp"]),
            "recall": _ratio(c["tp"], c["tp"] + c["fn"])}


def group_rates(rows: list[dict], group: str, label: str, prediction: str, positive: str) -> dict:
    """Per group: rows, selection rate (share of positive decisions) and accuracy."""
    by: dict[str, list[dict]] = {}
    for r in rows:
        by.setdefault(r[group].strip(), []).append(r)
    out = {}
    for g in sorted(by):
        rs = by[g]
        selected = sum(1 for r in rs if r[prediction].strip() == positive)
        out[g] = {"rows": len(rs), "selection_rate": selected / len(rs),
                  "accuracy": performance(confusion(rs, label, prediction, positive))["accuracy"]}
    return out


def parity(groups: dict) -> dict:
    """Demographic-parity difference (highest minus lowest selection rate) and disparate-impact ratio (lowest
    over highest selection rate, the four-fifths rule form). None when fewer than two groups."""
    rates = [g["selection_rate"] for g in groups.values()]
    if len(rates) < 2:
        return {"demographic_parity_difference": None, "disparate_impact_ratio": None}
    hi, lo = max(rates), min(rates)
    return {"demographic_parity_difference": hi - lo, "disparate_impact_ratio": _ratio(lo, hi)}


def _floats(rows: list[dict], col: str, path: str) -> list[float]:
    out = []
    for i, r in enumerate(rows, start=2):
        try:
            v = float(r[col])
        except ValueError:
            raise EvaluationError(f"{path}: line {i}: column {col!r} is not a number: {r[col]!r}") from None
        if not math.isfinite(v):
            raise EvaluationError(f"{path}: line {i}: column {col!r} is not a finite number")
        out.append(v)
    return out


def bin_edges(baseline: list[float], bins: int) -> list[float]:
    """Equal-width inner edges over the baseline range; values below or above fall in the outer bins."""
    lo, hi = min(baseline), max(baseline)
    if lo == hi:
        return []
    step = (hi - lo) / bins
    return [lo + step * i for i in range(1, bins)]


def _shares(values: list[float], edges: list[float]) -> list[float]:
    counts = [0] * (len(edges) + 1)
    for v in values:
        counts[sum(1 for e in edges if v >= e)] += 1
    return [c / len(values) for c in counts]


def psi(baseline: list[float], current: list[float], bins: int = DEFAULT_BINS) -> dict:
    """Population stability index: sum over bins of (current - baseline) * ln(current / baseline), with empty
    bins replaced by PSI_EPSILON."""
    edges = bin_edges(baseline, bins)
    if not edges:  # every baseline score is the same value: no range to bin, so drift is not computed
        return {"psi": None, "edges": [], "baseline_shares": [], "current_shares": []}
    b, c = _shares(baseline, edges), _shares(current, edges)
    total = 0.0
    for x, y in zip(b, c, strict=True):
        x, y = max(x, PSI_EPSILON), max(y, PSI_EPSILON)
        total += (y - x) * math.log(y / x)
    return {"psi": total, "edges": edges, "baseline_shares": b, "current_shares": c}


def _check(value, threshold, direction) -> str:
    if value is None:
        return "not computed"
    ok = value >= threshold if direction == "min" else value <= threshold
    return "within" if ok else "outside"


def evaluate_rows(rows: list[dict], cfg: dict, data_label: str = "data") -> dict:
    """Compute every configured metric and compare it with its threshold."""
    _require_columns(rows, cfg, data_label)
    positive = str(cfg.get("positive", "1"))
    _check_binary(rows, cfg, positive, data_label)
    label, prediction = cfg["label"], cfg["prediction"]
    period, base = cfg.get("period"), cfg.get("baseline")
    if period:
        baseline_rows = [r for r in rows if r[period].strip() == base]
        current = [r for r in rows if r[period].strip() != base]
        if not baseline_rows or not current:
            raise EvaluationError(f"{data_label}: evaluation.period {period!r} must split the rows into baseline "
                                  f"rows ({period} = {base!r}) and current rows; one side is empty")
    else:
        baseline_rows, current = [], rows
    c = confusion(current, label, prediction, positive)
    metrics: dict = dict(performance(c))
    groups = group_rates(current, cfg["group"], label, prediction, positive) if cfg.get("group") else {}
    metrics.update(parity(groups) if groups else {"demographic_parity_difference": None,
                                                  "disparate_impact_ratio": None})
    drift = None
    if cfg.get("score") and baseline_rows:
        drift = psi(_floats(baseline_rows, cfg["score"], data_label), _floats(current, cfg["score"], data_label),
                    cfg.get("bins", DEFAULT_BINS))
    metrics["psi"] = drift["psi"] if drift else None
    if drift and drift["psi"] is None:
        drift = None

    thresholds = cfg.get("thresholds") or {}
    checks, findings = [], []
    for key, name, tkey, direction, rule in METRICS:
        if tkey not in thresholds:
            continue
        value, limit = metrics[key], thresholds[tkey]
        result = _check(value, limit, direction)
        check = {"rule": rule, "metric": key, "label": name, "value": value, "threshold": limit,
                 "direction": direction, "result": result}
        checks.append(check)
        if result == "outside":
            bound = "at least" if direction == "min" else "at most"
            findings.append({**check, "level": "gap",
                             "message": f"{name} is {_fmt(value)}; the threshold is {bound} {_fmt(limit)}."})
        elif result == "not computed":
            findings.append({**check, "level": "verify",
                             "message": f"{name} could not be computed from this data (no rows for the "
                                        f"denominator, or the column is not configured)."})
    return {"rows": len(rows), "current_rows": len(current), "baseline_rows": len(baseline_rows),
            "positive": positive, "confusion": c, "metrics": metrics, "groups": groups, "drift": drift,
            "checks": checks, "findings": findings}


def run_evaluation(cfg: dict, base_dir: str | Path) -> dict:
    """Read the CSV named in the evaluation config (relative to base_dir) and evaluate it."""
    path = Path(base_dir) / cfg["data"]
    result = evaluate_rows(read_rows(path), cfg, cfg["data"])
    result["data"] = cfg["data"]
    result["config"] = {k: v for k, v in cfg.items() if k != "thresholds"}
    result["thresholds"] = dict(cfg.get("thresholds") or {})
    return result


def _fmt(v) -> str:
    return "n/a" if v is None else f"{v:.4f}"


def _round(obj):
    if isinstance(obj, float):
        return round(obj, 6)
    if isinstance(obj, dict):
        return {k: _round(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_round(v) for v in obj]
    return obj


def evaluation_json(result: dict, version: str) -> str:
    data = {"schema_version": "1.0", "generator": {"name": "grema-trace", "version": version},
            "note": NATIVE_NOTE, **_round(result)}
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def render_evaluation(result: dict, version: str) -> str:
    cfg = result["config"]
    split = (f" Current rows: {result['current_rows']}; baseline rows ({cfg['period']} = {cfg['baseline']}): "
             f"{result['baseline_rows']}." if cfg.get("period") else "")
    gaps = sum(1 for f in result["findings"] if f["level"] == "gap")
    out = [f"# Native evaluation: {code(result['data'])}", "", NATIVE_NOTE, "",
           f"Rows: {result['rows']}.{split} Outcome column {code(cfg['label'])}, decision column "
           f"{code(cfg['prediction'])}, positive value {code(result['positive'])}."
           + (f" Group column {code(cfg['group'])}." if cfg.get("group") else ""), "",
           f"Findings: {gaps} outside threshold, {len(result['findings']) - gaps} not computed.", "",
           "## Metrics", "", "| Metric | Value | Threshold | Result |", "|---|---|---|---|"]
    checked = {c["metric"]: c for c in result["checks"]}
    for key, name, _tkey, _direction, rule in METRICS:
        c = checked.get(key)
        limit = (f"{'>=' if c['direction'] == 'min' else '<='} {_fmt(c['threshold'])}" if c else "none set")
        out.append(f"| {name} ({rule}) | {_fmt(result['metrics'][key])} | {limit} | "
                   f"{c['result'] if c else 'not checked'} |")
    cm = result["confusion"]
    out += ["", f"Confusion counts on the current rows: TP {cm['tp']}, FP {cm['fp']}, TN {cm['tn']}, FN {cm['fn']}.",
            ""]
    if result["groups"]:
        out += ["## Groups", "", "| Group | Rows | Selection rate | Accuracy |", "|---|---|---|---|"]
        for g, v in result["groups"].items():
            out.append(f"| {g} | {v['rows']} | {_fmt(v['selection_rate'])} | {_fmt(v['accuracy'])} |")
        out.append("")
    if result["drift"]:
        d = result["drift"]
        out += ["## Drift", "", f"PSI over {len(d['baseline_shares'])} equal-width bins of {code(cfg['score'])} "
                f"set on the baseline range; empty bins count as {PSI_EPSILON}.", "",
                "| Bin | Baseline share | Current share |", "|---|---|---|"]
        for i, (b, c) in enumerate(zip(d["baseline_shares"], d["current_shares"], strict=True), start=1):
            out.append(f"| {i} | {_fmt(b)} | {_fmt(c)} |")
        out.append("")
    out += ["## Findings", ""]
    if not result["findings"]:
        out.append("No metric is outside its threshold.")
    for f in result["findings"]:
        out.append(f"- **{f['level']}** {f['rule']}: {f['message']}")
    out += ["", FOOTER.format(version=version)]
    return "\n".join(out)
