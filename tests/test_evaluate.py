"""Native evaluation metrics, checked against values computed by hand (see the comments)."""

import csv
import json
import math

import pytest
from conftest import FIXTURE

from grema_trace.cli import main
from grema_trace.evaluate import EvaluationError, evaluate_rows, psi, read_rows, run_evaluation
from grema_trace.project import ProjectError, load_project

# Ten decisions in two groups. Group a: outcome/decision (1,1) (1,1) (0,1) (0,0) (1,0); group b: (1,1) (0,0)
# (0,0) (1,0) (0,0).
ROWS = [("a", 1, 1), ("a", 1, 1), ("a", 0, 1), ("a", 0, 0), ("a", 1, 0),
        ("b", 1, 1), ("b", 0, 0), ("b", 0, 0), ("b", 1, 0), ("b", 0, 0)]
CFG = {"label": "y", "prediction": "p", "group": "g"}


def _rows(rows=ROWS, extra=None):
    out = []
    for i, (g, y, p) in enumerate(rows):
        r = {"g": g, "y": str(y), "p": str(p)}
        r.update((extra or {}).get(i, {}))
        r["__columns__"] = list(r)
        out.append(r)
    return out


def test_performance_matches_hand_values():
    r = evaluate_rows(_rows(), CFG)
    # TP = 2 (a) + 1 (b) = 3, FP = 1 (a), FN = 1 (a) + 1 (b) = 2, TN = 1 (a) + 3 (b) = 4
    assert r["confusion"] == {"tp": 3, "fp": 1, "fn": 2, "tn": 4}
    assert r["metrics"]["accuracy"] == pytest.approx(7 / 10)
    assert r["metrics"]["precision"] == pytest.approx(3 / 4)
    assert r["metrics"]["recall"] == pytest.approx(3 / 5)


def test_parity_matches_hand_values():
    r = evaluate_rows(_rows(), CFG)
    # selection rates: a = 3/5 = 0.6, b = 1/5 = 0.2
    assert r["groups"]["a"]["selection_rate"] == pytest.approx(0.6)
    assert r["groups"]["b"]["selection_rate"] == pytest.approx(0.2)
    assert r["groups"]["a"]["accuracy"] == pytest.approx(3 / 5)
    assert r["groups"]["b"]["accuracy"] == pytest.approx(4 / 5)
    assert r["metrics"]["demographic_parity_difference"] == pytest.approx(0.4)
    assert r["metrics"]["disparate_impact_ratio"] == pytest.approx(1 / 3)


def test_psi_matches_hand_value():
    # baseline 0,1,2,3 with 2 bins: edge 1.5, shares 0.5 / 0.5; current 0,0,0,3: shares 0.75 / 0.25
    # PSI = 0.25 * ln(0.75/0.5) + (-0.25) * ln(0.25/0.5) = 0.25 * ln 3
    d = psi([0, 1, 2, 3], [0, 0, 0, 3], bins=2)
    assert d["edges"] == [1.5]
    assert d["baseline_shares"] == [0.5, 0.5]
    assert d["current_shares"] == [0.75, 0.25]
    assert d["psi"] == pytest.approx(0.25 * math.log(3))


def test_psi_empty_bin_uses_epsilon_and_identical_is_zero():
    d = psi([0, 1], [0, 0], bins=2)
    assert d["psi"] == pytest.approx(0.5 * math.log(2) + (1e-4 - 0.5) * math.log(1e-4 / 0.5))
    assert psi([0, 1, 2, 3], [3, 2, 1, 0], bins=4)["psi"] == pytest.approx(0.0)


def test_period_splits_baseline_and_current_for_drift():
    extra = {i: {"w": "base" if i < 5 else "now", "s": str(i)} for i in range(10)}
    cfg = {**CFG, "period": "w", "baseline": "base", "score": "s", "bins": 2}
    r = evaluate_rows(_rows(extra=extra), cfg)
    assert (r["baseline_rows"], r["current_rows"]) == (5, 5)
    # current rows are group b only: TP 1, TN 3, FN 1
    assert r["confusion"] == {"tp": 1, "fp": 0, "fn": 1, "tn": 3}
    # one group only, so parity is not computed
    assert r["metrics"]["demographic_parity_difference"] is None
    # baseline 0..4, edge 2.0: shares 0.4 / 0.6; current 5..9 all above: 0 -> epsilon / 1.0
    assert r["metrics"]["psi"] == pytest.approx((1e-4 - 0.4) * math.log(1e-4 / 0.4) + 0.4 * math.log(1 / 0.6))


def test_thresholds_turn_into_findings():
    cfg = {**CFG, "thresholds": {"accuracy_min": 0.7, "precision_min": 0.8, "disparate_impact_min": 0.8,
                                 "demographic_parity_diff_max": 0.5, "psi_max": 0.2}}
    r = evaluate_rows(_rows(), cfg)
    results = {c["rule"]: c["result"] for c in r["checks"]}
    # accuracy 0.7 >= 0.7 is within; precision 0.75 < 0.8 and DI 1/3 < 0.8 are outside; no score column for PSI
    assert results == {"EVAL-ACC": "within", "EVAL-PREC": "outside", "EVAL-DPD": "within", "EVAL-DI": "outside",
                       "EVAL-PSI": "not computed"}
    levels = {f["rule"]: f["level"] for f in r["findings"]}
    assert levels == {"EVAL-PREC": "gap", "EVAL-DI": "gap", "EVAL-PSI": "verify"}


def test_precision_without_positive_decisions_is_not_computed():
    rows = _rows([("a", 1, 0), ("a", 0, 0)])
    r = evaluate_rows(rows, {**CFG, "thresholds": {"precision_min": 0.5}})
    assert r["metrics"]["precision"] is None
    assert r["findings"][0]["level"] == "verify"


def test_missing_column_and_bad_split_are_errors():
    with pytest.raises(EvaluationError, match="column 'nope'"):
        evaluate_rows(_rows(), {**CFG, "group": "nope"})
    extra = {i: {"w": "base"} for i in range(10)}
    with pytest.raises(EvaluationError, match="one side is empty"):
        evaluate_rows(_rows(extra=extra), {**CFG, "period": "w", "baseline": "base"})
    extra = {i: {"w": "base" if i < 5 else "now", "s": "x"} for i in range(10)}
    with pytest.raises(EvaluationError, match="not a number"):
        evaluate_rows(_rows(extra=extra), {**CFG, "period": "w", "baseline": "base", "score": "s"})


def test_quillmoor_matches_independent_count():
    """The example's numbers, recounted here without the module."""
    with (FIXTURE / "data" / "followup-decisions.csv").open() as fh:
        cur = [r for r in csv.DictReader(fh) if r["window"] == "current"]
    rate = {}
    for lang in ("en", "fr"):
        rs = [r for r in cur if r["language"] == lang]
        rate[lang] = sum(r["flagged"] == "1" for r in rs) / len(rs)
    tp = sum(r["flagged"] == "1" and r["needed_followup"] == "1" for r in cur)
    fp = sum(r["flagged"] == "1" and r["needed_followup"] == "0" for r in cur)
    fn = sum(r["flagged"] == "0" and r["needed_followup"] == "1" for r in cur)
    project = load_project(FIXTURE / "grema-trace.yaml")
    r = run_evaluation(project["evaluation"], FIXTURE)
    m = r["metrics"]
    assert m["precision"] == pytest.approx(tp / (tp + fp))
    assert m["recall"] == pytest.approx(tp / (tp + fn))
    assert m["demographic_parity_difference"] == pytest.approx(abs(rate["en"] - rate["fr"]))
    assert m["disparate_impact_ratio"] == pytest.approx(min(rate.values()) / max(rate.values()))
    assert {f["rule"] for f in r["findings"]} == {"EVAL-DPD", "EVAL-DI"}


def test_cli_evaluate_reports_findings_and_exits_1(capsys, tmp_path):
    assert main(["evaluate", str(FIXTURE), "--format", "json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["metrics"]["accuracy"] == pytest.approx(0.925)
    assert [f["rule"] for f in data["findings"]] == ["EVAL-DPD", "EVAL-DI"]
    assert "no third-party evaluation" in data["note"]
    assert main(["evaluate", str(FIXTURE), "--out", str(tmp_path)]) == 1
    assert "outside" in (tmp_path / "evaluation.md").read_text()


def test_cli_evaluate_without_section_exits_2(tmp_path, capsys):
    (tmp_path / "grema-trace.yaml").write_text("commitments:\n  no_training: true\n")
    assert main(["evaluate", str(tmp_path)]) == 2
    assert "no evaluation" in capsys.readouterr().err


def test_cli_evaluate_within_thresholds_exits_0(tmp_path):
    (tmp_path / "d.csv").write_text("y,p\n1,1\n0,0\n")
    (tmp_path / "grema-trace.yaml").write_text(
        "evaluation:\n  data: d.csv\n  label: y\n  prediction: p\n  thresholds:\n    accuracy_min: 0.9\n")
    assert main(["evaluate", str(tmp_path)]) == 0


def test_project_evaluation_section_is_checked(tmp_path):
    f = tmp_path / "grema-trace.yaml"
    f.write_text("evaluation:\n  data: d.csv\n  label: y\n")
    with pytest.raises(ProjectError, match="evaluation.prediction is required"):
        load_project(f)
    f.write_text("evaluation:\n  data: d.csv\n  label: y\n  prediction: p\n  thresholds:\n    f1_min: 0.5\n")
    with pytest.raises(ProjectError, match="unknown key 'f1_min'"):
        load_project(f)
    assert load_project(f, lenient=True)["evaluation"]["thresholds"] == {}
    f.write_text("evaluation:\n  data: d.csv\n  label: y\n  prediction: p\n  period: w\n")
    with pytest.raises(ProjectError, match="period"):
        load_project(f)
    f.write_text("evaluation:\n  data: d.csv\n  label: y\n  prediction: p\n  thresholds:\n    psi_max: high\n")
    with pytest.raises(ProjectError, match="expected a number"):
        load_project(f)


def test_read_rows_rejects_empty_file(tmp_path):
    (tmp_path / "e.csv").write_text("y,p\n")
    with pytest.raises(EvaluationError, match="no data rows"):
        read_rows(tmp_path / "e.csv")


def test_csv_with_bom_short_rows_and_non_binary_values(tmp_path):
    f = tmp_path / "d.csv"
    f.write_bytes("\ufeffy,p\n1,1\n0,0\n".encode())
    assert evaluate_rows(read_rows(f), {"label": "y", "prediction": "p"})["metrics"]["accuracy"] == 1.0
    f.write_text("y,p\n1,1\n0\n")
    with pytest.raises(EvaluationError, match="line 3: has fewer fields"):
        read_rows(f)
    f.write_text("y,p\nyes,yes\nno,no\n")
    with pytest.raises(EvaluationError, match="positive value '1'"):
        evaluate_rows(read_rows(f), {"label": "y", "prediction": "p"})


def test_psi_with_constant_baseline_is_not_computed():
    extra = {i: {"w": "base" if i < 5 else "now", "s": "5" if i < 5 else "9"} for i in range(10)}
    cfg = {**CFG, "period": "w", "baseline": "base", "score": "s", "thresholds": {"psi_max": 0.2}}
    r = evaluate_rows(_rows(extra=extra), cfg)
    assert r["metrics"]["psi"] is None and r["drift"] is None
    assert r["findings"][0]["rule"] == "EVAL-PSI" and r["findings"][0]["level"] == "verify"
