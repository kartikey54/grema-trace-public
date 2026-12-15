"""Five-state results for requirement sets (for example gc-dadm): each requirement is met, partially met, not
met, not applicable or unable to determine, with a confidence computed from the evidence basis the result rests
on (detected or evaluated > registry > declared > none)."""

from __future__ import annotations

from grema_trace.project import IMPACT_LEVELS

MET, PARTIAL, NOT_MET, NA, UNDETERMINED = ("met", "partially met", "not met", "not applicable",
                                           "unable to determine")
RESULTS = (MET, PARTIAL, NOT_MET, NA, UNDETERMINED)
BASIS_WEIGHT = {"detected": 0.9, "evaluated": 0.9, "registry": 0.6, "declared": 0.3, "none": 0.0}
RULES = ("vendor_status", "ci_check", "evaluation_tested", "evaluation_monitored", "declared")


def confidence(bases: list[str]) -> dict:
    """Mean weight of the evidence bases behind a result, as a score from 0 to 1 and a level."""
    score = round(sum(BASIS_WEIGHT[b] for b in bases) / len(bases), 2) if bases else 0.0
    level = "high" if score >= 0.75 else "medium" if score >= 0.5 else "low" if score > 0 else "none"
    return {"score": score, "level": level, "basis": sorted(set(bases))}


def _out(result: str, reason: str, bases: list[str]) -> dict:
    return {"result": result, "reason": reason,
            "confidence": confidence([] if result == UNDETERMINED else bases)}


def _vendor_status(reg, q, ctx):
    vs = reg["vendors"]
    if not vs:
        return _out(UNDETERMINED, "The scan found no third-party AI or data services to assess.", [])
    bases = [r["basis"] for v in vs for r in v["reasons"]]
    if not bases:
        return _out(UNDETERMINED, "The register gives no reasons for the services' statuses.", [])
    counts = {s: sum(1 for v in vs if v["status"] == s) for s in ("covered", "verify", "gap")}
    tally = (f"{counts['covered']} covered, {counts['verify']} to verify, {counts['gap']} gap(s) among "
             f"{len(vs)} services")
    if counts["gap"]:
        return _out(NOT_MET, f"The vendor register shows {tally}: data goes to services that contradict a "
                             "declared commitment or lack a required safeguard.", bases)
    if counts["verify"]:
        return _out(PARTIAL, f"The vendor register shows {tally}.", bases)
    return _out(MET, f"The vendor register shows {tally}.", bases)


def _ci_check(reg, q, ctx):
    ci = reg["stats"].get("ci_grema_trace")
    if ci:
        return _out(PARTIAL, f"CI runs a vendor-change check ({ci}), so a change in the system's third-party "
                             "services is detected; the review and approval of the assessment itself is not "
                             "evidenced.", ["detected"])
    return _out(UNDETERMINED, "No automated change check was found in CI.", [])


def _evaluation(ctx):
    return (ctx or {}).get("evaluation")


def _evaluation_tested(reg, q, ctx):
    ev = _evaluation(ctx)
    if not ev:
        return _out(UNDETERMINED, "No native evaluation is configured in grema-trace.yaml (evaluation:).", [])
    checks = [c for c in ev["checks"] if c["metric"] != "psi"]
    if not checks:
        return _out(UNDETERMINED, "The evaluation sets no accuracy or fairness thresholds.", [])
    outside = [c["rule"] for c in checks if c["result"] != "within"]
    if outside:
        return _out(PARTIAL, f"Accuracy and bias were tested on {ev['data']}; outside threshold or not computed: "
                             f"{', '.join(outside)}. Corrective action is not evidenced.", ["evaluated"])
    if not any(c["rule"] in ("EVAL-DPD", "EVAL-DI") for c in checks):
        return _out(PARTIAL, f"Performance was tested on {ev['data']} and is within threshold, but no bias "
                             "metric (demographic parity or disparate impact) has a threshold.", ["evaluated"])
    return _out(MET, f"Accuracy and bias were tested on {ev['data']} and every checked metric is within its "
                     "threshold.", ["evaluated"])


def _evaluation_monitored(reg, q, ctx):
    ev = _evaluation(ctx)
    drift = next((c for c in (ev or {}).get("checks", []) if c["metric"] == "psi"), None)
    if not drift or drift["result"] == "not computed":
        return _out(UNDETERMINED, "No drift check comparing current outcomes with a baseline is configured.", [])
    state = "within" if drift["result"] == "within" else "outside"
    return _out(PARTIAL, f"One monitoring run compared current outcomes with the baseline (PSI {state} its "
                         "threshold); a schedule for monitoring is not evidenced.", ["evaluated"])


def _declared(reg, q, ctx):
    key = q["declares"]
    value = (ctx or {}).get("system", {}).get(key)
    if value is None:
        return _out(UNDETERMINED, f"Not declared (system.{key} in grema-trace.yaml).", [])
    level = (ctx or {}).get("system", {}).get("impact_level")
    if value and q.get("levels"):
        return _out(PARTIAL, f"Declared in place (system.{key}: true), but the declaration does not show that "
                             f"it meets what Appendix C asks at level {level or '(not declared)'}; not verified "
                             "against a document.", ["declared"])
    if value:
        return _out(MET, f"Declared in grema-trace.yaml (system.{key}: true); not verified against a "
                         "document.", ["declared"])
    return _out(NOT_MET, f"Declared not in place (system.{key}: false).", ["declared"])


BUILDERS = {"vendor_status": _vendor_status, "ci_check": _ci_check, "evaluation_tested": _evaluation_tested,
            "evaluation_monitored": _evaluation_monitored, "declared": _declared}


def assess(reg: dict, q: dict, ctx: dict | None) -> dict:
    """The five-state result for one requirement."""
    levels = q.get("impact_levels")
    if levels:
        level = (ctx or {}).get("system", {}).get("impact_level")
        if level is None:
            return _out(UNDETERMINED, "Applies only at impact level(s) " + ", ".join(levels)
                        + "; no impact level is declared (system.impact_level).", [])
        if level not in levels:
            return _out(NA, f"Applies only at impact level(s) {', '.join(levels)}; the declared level is "
                            f"{level}.", ["declared"])
    rule = q.get("result")
    if not rule and q["answerability"] == "policy":
        return _out(UNDETERMINED, "Policy item: grema-trace has no evidence for it.", [])
    if not rule:
        return _out(UNDETERMINED, "The draft lists the evidence found; it cannot decide this requirement on its "
                                  "own.", [])
    return BUILDERS[rule](reg, q, ctx)


def check_question(q: dict, where: str, system_keys) -> None:
    """Validate the five-state fields of one question."""
    qid = q["id"]
    for lv in q.get("impact_levels") or []:
        if lv not in IMPACT_LEVELS:
            raise ValueError(f"{where}: question {qid!r}: impact level {lv!r} is not one of I, II, III, IV")
    for lv in (q.get("levels") or {}):
        if lv not in IMPACT_LEVELS:
            raise ValueError(f"{where}: question {qid!r}: levels key {lv!r} is not one of I, II, III, IV")
    rule = q.get("result")
    if rule is None:
        return
    if q["answerability"] == "policy":
        raise ValueError(f"{where}: question {qid!r}: a policy question takes no result rule")
    if rule not in RULES:
        raise ValueError(f"{where}: question {qid!r}: unknown result rule {rule!r}")
    if rule == "declared":
        if q["answerability"] != "declared" or q.get("declares") not in system_keys:
            raise ValueError(f"{where}: question {qid!r}: the declared rule needs answerability declared and "
                             f"declares: one of {', '.join(sorted(system_keys))}")
    elif q["answerability"] != "evidence":
        raise ValueError(f"{where}: question {qid!r}: result rule {rule!r} needs answerability evidence")


def tally(results: list[dict]) -> dict:
    return {r: sum(1 for x in results if x["result"] == r) for r in RESULTS}
