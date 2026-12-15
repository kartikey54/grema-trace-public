"""Draft answers to AI due-diligence question sets, generated from the register."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from grema_trace import assess
from grema_trace.project import SYSTEM_KEYS
from grema_trace.regions import geo_label
from grema_trace.render import (
    CATEGORY_LABELS,
    FOOTER,
    UNKNOWN,
    code,
    commitments_line,
    fmt_fact,
    ranked_evidence,
    scope_text,
    vendor_geos,
    warning_lines,
)
from grema_trace.status import token, tri

SETS_DIR = Path(__file__).resolve().parent / "question_sets"
NEEDS = "**[needs human confirmation]**"
POLICY_LINE = "Not answerable from code; answer from your policies."
DECLARED_LINE = (f"{NEEDS} This answer relies on statements in grema-trace.yaml (what the company says it has "
                 "signed, configured or promised), not on scan evidence.")
ANSWERABILITY = ("evidence", "declared", "policy")
TEMPLATES = {"vendor_list", "locations", "residency", "agreements", "training", "retention", "subprocessors",
             "telemetry", "change_control", "evaluation", "system_declaration"}
FACT_INPUTS = {f"facts.{k}" for k in ("baa_available", "zero_retention", "default_retention",
                                      "trains_on_inputs_default", "regions", "canada_region", "subprocessor_page")}
INPUTS = FACT_INPUTS | {
    "vendors.evidence", "vendors.category", "vendors.status", "vendors.regions", "vendors.exposure",
    "vendors.reasons", "declared.agreement_signed", "declared.zero_retention_enabled", "declared.training_opt_out",
    "declared.region", "declared.phi", "commitments.data_residency", "commitments.ai_zero_retention",
    "commitments.no_training", "unrecognized", "stats.ci_grema_trace", "evaluation.metrics",
    "evaluation.findings"} | {f"system.{k}" for k in SYSTEM_KEYS}
SET_KEYS = ("id", "name", "publisher", "date", "url", "reuse")
FIVE_STATE = "five-state"
FIVE_STATE_KEYS = ("result", "declares", "impact_levels", "levels")


def list_sets() -> list[dict]:
    """Metadata of the shipped question sets, sorted by id."""
    out = [load_set(p)["set"] for p in sorted(SETS_DIR.glob("*.yaml"))]
    return sorted(out, key=lambda m: m["id"])


def _check_question(q, seen: set, where: str, five_state: bool = False) -> None:
    if not isinstance(q, dict) or not q.get("id") or not q.get("topic"):
        raise ValueError(f"{where}: every question needs an id and a topic: {q!r}")
    qid = str(q["id"])
    if qid in seen:
        raise ValueError(f"{where}: duplicate question id {qid!r}")
    seen.add(qid)
    kind = q.get("answerability")
    if kind not in ANSWERABILITY:
        raise ValueError(f"{where}: question {qid!r}: answerability must be one of {', '.join(ANSWERABILITY)}")
    used = [k for k in FIVE_STATE_KEYS if k in q]
    if used and not five_state:
        raise ValueError(f"{where}: question {qid!r}: {', '.join(used)} need set assessment: {FIVE_STATE}")
    if five_state:
        assess.check_question(q, where, SYSTEM_KEYS)
    if kind == "policy":
        if "template" in q or "inputs" in q:
            raise ValueError(f"{where}: question {qid!r}: a policy question takes no template or inputs")
        return
    if q.get("template") not in TEMPLATES:
        raise ValueError(f"{where}: question {qid!r}: unknown or missing template {q.get('template')!r}")
    inputs = q.get("inputs")
    if not inputs or not isinstance(inputs, list):
        raise ValueError(f"{where}: question {qid!r}: list the register inputs that feed the answer")
    bad = sorted(set(map(str, inputs)) - INPUTS)
    if bad:
        raise ValueError(f"{where}: question {qid!r}: unknown input(s) {', '.join(bad)}")


def load_set(name: str | Path = "generic") -> dict:
    """Load a question set by shipped id (for example "hscc-ai") or by file path."""
    path = Path(name)
    if not path.is_file():
        path = SETS_DIR / f"{name}.yaml"
        if not path.is_file():
            known = ", ".join(sorted(p.stem for p in SETS_DIR.glob("*.yaml")))
            raise ValueError(f"unknown question set {str(name)!r} (shipped: {known}; or pass a YAML file)")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise ValueError(f"{path}: not valid YAML: {e}") from e
    if not isinstance(data, dict) or not isinstance(data.get("set"), dict):
        raise ValueError(f"{path}: needs a 'set' mapping with metadata and a 'questions' list")
    meta = data["set"]
    for key in SET_KEYS:
        if not meta.get(key):
            raise ValueError(f"{path}: set metadata needs {key!r}")
    if meta.get("assessment") not in (None, FIVE_STATE):
        raise ValueError(f"{path}: set assessment must be {FIVE_STATE!r} when given")
    questions = data.get("questions") or []
    seen: set = set()
    for q in questions:
        _check_question(q, seen, str(path), five_state=meta.get("assessment") == FIVE_STATE)
    return {"set": {k: str(v) for k, v in meta.items()}, "questions": questions}


def _refs(v: dict, n: int = 2) -> str:
    seen, picked = set(), []
    for e in ranked_evidence(v):
        if e["path"] not in seen:
            seen.add(e["path"])
            picked.append(code(f"{e['path']}:{e['line']}"))
        if len(picked) == n:
            break
    return "evidence " + ", ".join(picked)


def _src(fact: dict) -> str:
    if fact.get("source_url"):
        return f"source: {fact['source_url']} (checked {fact.get('checked') or 'date not recorded'})"
    return "source: none recorded"


def _fact_line(label: str, fact: dict) -> str:
    text = f"{label}: {fmt_fact(fact)}; {_src(fact)}"
    if tri(fact) == "unknown" or not fact.get("source_url"):
        text += f" {NEEDS}"
    return text


def _vendors(reg, q):
    cats = q.get("categories")
    return [v for v in reg["vendors"] if not cats or v["category"] in cats]


def _name(v):
    return f"**{v['name']}** ({CATEGORY_LABELS.get(v['category'], v['category'])})"


def _vendor_list(reg, q):
    vs = _vendors(reg, q)
    lines = [f"Draft: the code and configuration scan found {len(vs)} service(s) in this group."]
    for v in vs:
        lines.append(f"- {_name(v)}: {_refs(v)}; register status {v['status']}.")
    unrec = sorted({u["value"] for u in reg["unrecognized"]})
    if unrec and "llm" in (q.get("categories") or []):
        lines.append("- Also found unrecognized AI-looking identifiers that need review: "
                     + ", ".join(code(u) for u in unrec[:8]) + f" (see the register). {NEEDS}")
    lines.append(f"Detection is heuristic: confirm no service is missing from this list. {NEEDS}")
    return lines


def _locations(reg, q):
    lines = ["Draft: locations below come from region strings in infrastructure and code, regional "
             "hostnames, and declarations in grema-trace.yaml."]
    for v in _vendors(reg, q):
        geos = vendor_geos(v)
        if geos:
            src = [g for g in v["regions"] if g["geo"] != "unknown"][:2]
            where = ", ".join(geo_label(g) for g in geos)
            ev = ", ".join(f"{g['region']} at {code(str(g['path']) + ':' + str(g['line']))}" for g in src)
            decl = v.get("declared", {}).get("region")
            text = f"- {_name(v)}: {where}" + (f" ({ev})" if ev else "")
            if decl and not src:
                text += f"; declared in grema-trace.yaml {NEEDS}"
            if "CA" in geos and token(v["facts"]["canada_region"]) == "storage_only":
                text += ". The registry says the vendor's Canadian option is storage only: processing happens elsewhere"
            lines.append(text + ". The scan does not distinguish storage from processing location.")
        else:
            lines.append(f"- {_name(v)}: not determined from code. "
                         + _fact_line("Regions the vendor offers", v["facts"]["regions"]) + f" {NEEDS}")
    return lines


def _residency(reg, q):
    commit = reg["project_file"]["commitments"].get("data_residency")
    if not commit:
        return [f"No data-residency commitment is declared in grema-trace.yaml, so this was not checked. {NEEDS}"]
    lines = [f"Draft: the declared commitment is that data stays in {geo_label(commit)}."]
    for v in reg["vendors"]:
        r = next((x for x in v["reasons"] if x["rule"].startswith("RES")), None)
        if r is None:
            continue
        mark = f" {NEEDS}" if r["basis"] in ("declared", "none") else ""
        lines.append(f"- {_name(v)}: {r['level']} ({r['rule']}). {r['message']}{mark}")
        ca = v["facts"]["canada_region"]
        if commit == "CA" and r["level"] != "ok":
            lines.append(f"  - {_fact_line('Canada region', ca)}")
    return lines


def _agreements(reg, q):
    lines = ["Draft: agreement status per vendor. \"Declared\" means stated in grema-trace.yaml, not verified "
             "against a signed document."]
    for v in _vendors(reg, q):
        d = v.get("declared", {})
        if d.get("phi") is False:
            state = f"declared as receiving no patient data {NEEDS}"
        elif d.get("agreement_signed") is True:
            state = f"agreement declared signed {NEEDS}"
        elif d.get("agreement_signed") is False:
            state = "declared: no agreement in place"
        else:
            state = f"no agreement declared {NEEDS}"
        lines.append(f"- {_name(v)}: {state}. " + _fact_line("Agreement (BAA) offered", v["facts"]["baa_available"]))
    return lines


def _training(reg, q):
    lines = ["Draft: training use of inputs per vendor, from registry defaults and declared opt-outs."]
    for v in _vendors(reg, q):
        d = v.get("declared", {}).get("training_opt_out")
        text = f"- {_name(v)}: " + _fact_line("Trains on inputs by default", v["facts"]["trains_on_inputs_default"])
        if d is not None:
            text += f". Declared training opt-out: {'yes' if d else 'no'} {NEEDS}"
        lines.append(text)
    return lines


def _retention(reg, q):
    lines = ["Draft: retention per vendor."]
    for v in _vendors(reg, q):
        f = v["facts"]
        text = (f"- {_name(v)}: " + _fact_line("Default retention", f["default_retention"]) + "; "
                + _fact_line("Zero-retention option", f["zero_retention"]))
        d = v.get("declared", {}).get("zero_retention_enabled")
        if d is not None:
            text += f". Declared zero retention {'enabled' if d else 'not enabled'} {NEEDS}"
        lines.append(text)
    return lines


def _subprocessors(reg, q):
    lines = [f"Draft: our sub-processors for the scanned product include the {len(reg['vendors'])} vendors "
             f"below. Compare with the customer-facing sub-processor list. {NEEDS}"]
    for v in reg["vendors"]:
        lines.append(f"- {_name(v)}: " + _fact_line("Vendor sub-processor page", v["facts"]["subprocessor_page"]))
    return lines


def _telemetry(reg, q):
    vs = _vendors(reg, q)
    if not vs:
        return ["Draft: the scan found no tracing, error-tracking, analytics or support tools. "
                f"Confirm none are added outside the repository (for example a tag manager). {NEEDS}"]
    lines = ["Draft: these tools receive application data. Whether payloads include patient data depends on "
             f"configuration (prompt capture, request bodies, session replay, masking) that a static scan "
             f"cannot confirm. {NEEDS}"]
    for v in vs:
        lines.append(f"- {_name(v)}: {_refs(v)}; register status {v['status']}.")
        for x in v.get("exposure", []):
            lines.append(f"  - {code(str(x['path']) + ':' + str(x['line']))}: {x['note']}")
    return lines


def _change_control(reg, q):
    ci = reg["stats"].get("ci_grema_trace")
    if ci:
        return [f"Draft: CI runs `grema-trace diff` against an approved vendor baseline ({code(ci)}), so a pull "
                f"request that adds an unregistered vendor fails the check. Describe who approves baseline "
                f"changes. {NEEDS}"]
    return ["Draft: no automated vendor check was found in CI. `grema-trace diff --baseline "
            f"vendor-register.json` can fail a build when a new vendor appears. Describe the approval process. "
            f"{NEEDS}"]


def _fmt(v) -> str:
    return "n/a" if v is None else f"{v:.4f}"


def _evaluation(reg, q):
    ev = reg.get("context", {}).get("evaluation")
    if not ev:
        return ["Draft: no native evaluation is configured (`evaluation:` in grema-trace.yaml), so there are no "
                f"test results to cite. {NEEDS}"]
    m = ev["metrics"]
    lines = [f"Draft: grema-trace evaluated {code(ev['data'])} natively ({ev['current_rows']} current rows"
             + (f", {ev['baseline_rows']} baseline rows" if ev["baseline_rows"] else "") + "): accuracy "
             f"{_fmt(m['accuracy'])}, precision {_fmt(m['precision'])}, recall {_fmt(m['recall'])}, "
             f"demographic-parity difference {_fmt(m['demographic_parity_difference'])}, disparate-impact ratio "
             f"{_fmt(m['disparate_impact_ratio'])}, PSI drift {_fmt(m['psi'])}."]
    for f in ev["findings"]:
        lines.append(f"- {f['level']} {f['rule']}: {f['message']}")
    if not ev["findings"]:
        lines.append("- No metric is outside its threshold.")
    lines.append(f"The results describe this dataset only. Confirm it is representative of the system's use. {NEEDS}")
    return lines


def _system_declaration(reg, q):
    system = reg.get("context", {}).get("system", {})
    key = q.get("declares")
    name = system.get("name") or "the system"
    if key not in system:
        return [f"Draft: grema-trace.yaml does not declare `system.{key}` for {name}. {NEEDS}"]
    return [f"Draft: grema-trace.yaml declares `system.{key}: {str(system[key]).lower()}` for {name}. Attach the "
            f"supporting record. {NEEDS}"]


BUILDERS = {"vendor_list": _vendor_list, "locations": _locations, "residency": _residency,
            "agreements": _agreements, "training": _training, "retention": _retention,
            "subprocessors": _subprocessors, "telemetry": _telemetry, "change_control": _change_control,
            "evaluation": _evaluation,
            "system_declaration": _system_declaration}


def coverage(qset: dict) -> dict:
    return {k: sum(1 for q in qset["questions"] if q["answerability"] == k) for k in ANSWERABILITY}


def answer_lines(reg: dict, q: dict) -> list[str]:
    level = reg.get("context", {}).get("system", {}).get("impact_level")
    pre = [f"Requirement at the declared impact level {level}: {q['levels'][level]}"] \
        if q.get("levels") and level in q["levels"] else []
    if q["answerability"] == "policy":
        return pre + [POLICY_LINE]
    lines = BUILDERS[q["template"]](reg, q)
    return pre + ([DECLARED_LINE] if q["answerability"] == "declared" else []) + lines


def _five_state(qset: dict) -> bool:
    return qset["set"].get("assessment") == FIVE_STATE


def _with_context(reg: dict, context: dict | None) -> dict:
    return {**reg, "context": context or {}}


def results(reg: dict, qset: dict, context: dict | None = None) -> list[dict]:
    """Five-state results, one per question, in set order."""
    return [assess.assess(reg, q, context) for q in qset["questions"]]


def _result_line(r: dict) -> str:
    c = r["confidence"]
    basis = ", ".join(c["basis"]) or "none"
    return (f"**Result: {r['result']}** (confidence {c['level']}, {c['score']:.2f}; basis: {basis}). "
            f"{r['reason']}")


def _results_header(reg: dict, qset: dict, res: list[dict]) -> list[str]:
    t = assess.tally(res)
    system = reg["context"].get("system", {})
    level = system.get("impact_level")
    out = ["## Results", "",
           f"System: {system.get('name') or 'not named'}; impact level: "
           + (f"{level} (declared)" if level else "not declared, so level-specific requirements are unable to "
                                                  "determine") + ".", "",
           "| Result | Requirements |", "|---|---|"]
    out += [f"| {k} | {v} |" for k, v in t.items()]
    out += ["", "Confidence comes from the evidence basis of each result: detected or evaluated (0.9), registry "
            "(0.6), declared (0.3), none (0). The score is the mean over the facts the result rests on.", "",
            "| Requirement | Result | Confidence |", "|---|---|---|"]
    for q, r in zip(qset["questions"], res, strict=True):
        out.append(f"| {q['id']} | {r['result']} | {r['confidence']['level']} ({r['confidence']['score']:.2f}) |")
    return out + [""]


def _header(reg: dict, qset: dict) -> list[str]:
    m, c = qset["set"], coverage(qset)
    total = len(qset["questions"])
    return [
        f"# AI due-diligence answers (draft): {m['name']}", "", *warning_lines(reg), scope_text(reg), "",
        commitments_line(reg), "",
        f"Question set: {m['name']}, {m['publisher']}, {m['date']}"
        + (f", version {m['version']}" if m.get("version") else "") + f". Source: {m['url']}",
        f"Reuse: {m['reuse']}", "",
        f"Coverage: {total} questions. {c['evidence']} evidence-backed (drafted from scan evidence and registry "
        f"facts), {c['declared']} declared (rely on grema-trace.yaml, {NEEDS}), {c['policy']} policy-only (not "
        f"answerable from code).", "",
        f"Drafted from the vendor register for {code(reg['scanned'])}. grema-trace covers only the AI vendor and "
        f"data-handling slice of a security review; it says nothing about your security program. Every answer "
        f"needs review before it is sent. Items marked {NEEDS} rely on an unknown fact, a fact without a source, "
        f"or a declaration. Unknown registry facts read \"{UNKNOWN}\"."
        + (" Question topics are paraphrased; read the original wording at the source."
           if m.get("wording") == "paraphrased" else ""), ""]


def render_answers(reg: dict, qset: dict | None = None, context: dict | None = None) -> str:
    qset = qset if qset is not None else load_set("generic")
    reg = _with_context(reg, context)
    out = _header(reg, qset)
    res = results(reg, qset, context) if _five_state(qset) else None
    if res is not None:
        out += _results_header(reg, qset, res)
    for i, q in enumerate(qset["questions"]):
        where = f" (source {q['section']})" if q.get("section") else ""
        out += [f"## {q['id']}: {q['topic']}", "", f"_Answerability: {q['answerability']}{where}._", ""]
        if res is not None:
            out += [_result_line(res[i]), ""]
        out += answer_lines(reg, q)
        out.append("")
    out.append(FOOTER.format(version=reg["generator"]["version"]))
    return "\n".join(out)


def answers_data(reg: dict, qset: dict, context: dict | None = None) -> dict:
    reg = _with_context(reg, context)
    res = results(reg, qset, context) if _five_state(qset) else None
    items = []
    for i, q in enumerate(qset["questions"]):
        lines = answer_lines(reg, q)
        item = {
            "id": str(q["id"]), "topic": q["topic"], "section": q.get("section", ""),
            "answerability": q["answerability"], "template": q.get("template"), "inputs": q.get("inputs", []),
            "needs_human_confirmation": q["answerability"] == "declared" or any(NEEDS in x for x in lines),
            "answer": lines}
        if res is not None:
            item.update(res[i])
            item["impact_levels"] = q.get("impact_levels", [])
        items.append(item)
    data = {"schema_version": "1.0", "generator": reg["generator"], "scanned": reg["scanned"],
            "warnings": reg.get("warnings", []), "commitments_note": commitments_line(reg),
            "set": qset["set"], "coverage": coverage(qset), "questions": items, "notice": reg["notice"]}
    if res is not None:
        data["results"] = assess.tally(res)
        data["system"] = reg["context"].get("system", {})
    return data


def answers_json(reg: dict, qset: dict, context: dict | None = None) -> str:
    return json.dumps(answers_data(reg, qset, context), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
