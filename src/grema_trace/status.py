"""Status rules. Each rule yields a reason with a level (ok, verify, gap); the
vendor status is the worst level: any gap -> gap, else any verify -> verify,
else covered. A statement in the project file never passes a rule, because anybody
who can edit the file can type it. The rules are documented in docs/status-rules.md."""

from __future__ import annotations

import re

from grema_trace.regions import geo_label, geo_satisfies

AI_PROCESSING = {"llm", "speech"}
LEVEL_RANK = {"ok": 0, "verify": 1, "gap": 2}
STATUS_FOR = {"ok": "covered", "verify": "verify", "gap": "gap"}

_YES = {"yes", "true", "available", "y"}
_NO = {"no", "false", "not available", "unavailable", "none", "n"}


def tri(fact: dict | None) -> str:
    """Read a registry fact as yes / no / unknown / conditional."""
    v = (fact or {}).get("value")
    if v is True:
        return "yes"
    if v is False:
        return "no"
    if v is None or (isinstance(v, str) and v.strip().lower() in ("", "unknown")):
        return "unknown"
    if isinstance(v, str):
        s = " ".join(v.strip().lower().replace("_", " ").replace("-", " ").split())
        if s in _YES:
            return "yes"
        if s in _NO:
            return "no"
    return "conditional"


def token(fact: dict | None) -> str:
    """The raw value as a lowercase token, for vocabulary like storage_only or opt_out."""
    v = (fact or {}).get("value")
    return v.strip().lower() if isinstance(v, str) else ""


DECLARED_UNKNOWN = "(declared; registry fact unknown)"
SAID = "Said, not approved"
_HOW = " in grema-trace.yaml. Anybody who can edit the file can type this; check who approved it."


def _r(rule, level, basis, message):
    return {"rule": rule, "level": level, "basis": basis, "message": message}


def _note(fact: dict | None) -> str:
    return f" Registry note: {fact['note']}" if (fact or {}).get("note") else ""


def _phi_doubt(detection, decl) -> str:
    """Why a `phi: false` declaration looks doubtful, or "" if nothing contradicts it."""
    if detection.get("exposure"):
        return "but the code sends extra data to this vendor (" + detection["exposure"][0]["note"].rstrip(".") + ")"
    if decl.get("agreement_signed") is False:
        return "and declared that no agreement is in place"
    return ""


def _agreement(detection, reg, decl):
    baa = tri(reg["facts"].get("baa_available"))
    if decl.get("phi") is False:
        doubt = _phi_doubt(detection, decl)
        if doubt:
            return _r("AGR-1", "verify", "declared", f"Declared as not receiving patient data, {doubt}.")
        return _r("AGR-1", "verify", "declared", f"{SAID}: receives no patient data, so needs no agreement,{_HOW}")
    signed = decl.get("agreement_signed")
    if signed is True and baa == "no":
        return _r("AGR-2", "verify", "declared",
                  "Declared signed, but the registry says no agreement is offered. Check which agreement was signed.")
    if signed is True and baa == "unknown":
        return _r("AGR-9", "verify", "declared",
                  f"Agreement declared signed, but the registry does not know whether one is offered "
                  f"{DECLARED_UNKNOWN}. Confirm the signed agreement covers this service.")
    if signed is True:
        return _r("AGR-3", "verify", "declared", f"{SAID}: agreement signed,{_HOW}")
    if signed is False:
        return _r("AGR-4", "gap", "declared", "Declared that no agreement is in place.")
    if baa == "no":
        return _r("AGR-5", "gap", "registry", "Registry says no agreement (BAA) is offered.")
    if baa == "yes":
        return _r("AGR-6", "verify", "registry", "An agreement is offered but not declared signed.")
    if baa == "conditional":
        value = reg["facts"]["baa_available"]["value"]
        return _r("AGR-7", "verify", "registry",
                  f"An agreement is offered with conditions ({value}); not declared signed.")
    return _r("AGR-8", "verify", "none", "Agreement availability unknown in the registry and not declared.")


def _geos(detection, decl):
    detected = sorted({g["geo"] for g in detection.get("regions", []) if g["geo"] != "unknown"})
    raw = decl.get("region") or []
    declared = sorted({str(x).upper() for x in ([raw] if isinstance(raw, str) else raw)})
    return detected, declared


def _residency(detection, reg, decl, commit, hints):
    if decl.get("phi") is False:
        doubt = _phi_doubt(detection, decl)
        if doubt:
            return _r("RES-0", "verify", "declared", f"Declared as not receiving patient data, {doubt}.")
        return _r("RES-0", "verify", "declared",
                  f"{SAID}: receives no patient data, so the residency commitment does not apply,{_HOW}")
    detected, declared = _geos(detection, decl)
    geos = sorted(set(detected) | set(declared))
    target = geo_label(commit)
    ca_fact = reg["facts"].get("canada_region") or {}
    canada = "storage_only" if token(ca_fact) == "storage_only" else tri(ca_fact)
    note = _note(ca_fact)
    if geos:
        outside = [g for g in geos if not geo_satisfies(g, commit)]
        basis = "detected" if detected else "declared"
        conflict = [g for g in detection.get("regions", []) if g["geo"] != "unknown"
                    and not any(geo_satisfies(g["geo"], d) for d in declared)]
        if declared and conflict:
            shown = ", ".join(f"{g['region']} ({g['geo']}, {g['path']}:{g['line']})" for g in conflict[:3])
            return _r("RES-8", "gap", "detected",
                      f"Contradiction: declared {', '.join(declared)} in grema-trace.yaml, but the code shows "
                      f"{shown}.")
        if declared and commit == "CA" and "CA" in declared and canada == "no":
            return _r("RES-9", "gap", "declared",
                      "Contradiction: Declared region CA in grema-trace.yaml, but the registry says the vendor "
                      "offers no Canadian region." + note)
        if outside:
            return _r("RES-1", "gap", basis,
                      f"Data region outside the {target} commitment: {', '.join(geo_label(g) for g in outside)}.")
        if commit == "CA" and canada == "storage_only":
            return _r("RES-5", "gap", "registry",
                      "A Canadian endpoint or region is in use, but the registry says Canada is storage only: "
                      "processing happens elsewhere." + note)
        if commit == "CA" and canada == "no":
            return _r("RES-6", "verify", basis,
                      "Canada found in code or declarations, but the registry says the vendor offers no Canadian "
                      "region. Check which is right." + note)
        unknown = sorted({g["region"] for g in detection.get("regions", []) if g["geo"] == "unknown"})
        if unknown:
            return _r("RES-7", "verify", basis,
                      f"Known regions are in {target}, but these could not be placed: {', '.join(unknown)}.")
        relied = ca_fact if commit == "CA" else (reg["facts"].get("regions") or {})
        if not detected and tri(relied) == "unknown":
            which = "canada_region" if commit == "CA" else "regions"
            return _r("RES-10", "verify", "declared",
                      f"Region declared as {', '.join(declared)}, but the registry fact it relies on ({which}) is "
                      f"unknown {DECLARED_UNKNOWN}. Confirm the vendor offers and you use that region.")
        if not detected and commit != "CA" and not _regions_list(relied, commit):
            return _r("RES-10", "verify", "declared",
                      f"Region declared as {', '.join(declared)}, but the registry's regions for this vendor do not "
                      f"list {geo_label(commit)}. Confirm the vendor offers and you use that region."
                      + _note(relied))
        if not detected:
            return _r("RES-2", "verify", "declared", f"{SAID}: region {', '.join(geos)},{_HOW}")
        return _r("RES-2", "ok", "detected", f"All known regions are in {target}: {', '.join(geos)} (detected).")
    if commit == "CA" and canada == "no":
        return _r("RES-3", "gap", "registry", "Registry says the vendor offers no Canadian region." + note)
    if commit == "CA" and canada == "storage_only":
        return _r("RES-3", "gap", "registry",
                  "Registry says Canada is storage only: processing happens elsewhere." + note)
    msg = "Processing region not found in code or declarations."
    if commit == "CA" and canada in ("yes", "conditional"):
        msg += " The registry says the vendor offers a Canadian region; confirm it is configured."
    if hints:
        shown = ", ".join(f"{h['region']} ({h['path']}:{h['line']})" for h in hints[:3])
        msg += f" Unattributed region strings in the same files: {shown}."
    return _r("RES-4", "verify", "none", msg)


_GEO_WORDS = {"EU": ("european union", "europe", "eu"), "US": ("united states", "us", "usa"),
              "GB": ("united kingdom", "uk", "gb")}


def _regions_list(fact: dict, commit: str) -> bool:
    """Whether the registry `regions` fact names the committed geography (as a word, not a substring)."""
    value = fact.get("value")
    text = " ".join(value) if isinstance(value, list) else str(value or "")
    words = " " + " ".join(re.split(r"[^a-z0-9]+", text.lower())) + " "
    names = {geo_label(commit).lower(), commit.lower(), *_GEO_WORDS.get(commit, ())}
    return any(f" {n} " in words for n in names)


def _retention(detection, reg, decl):
    enabled = decl.get("zero_retention_enabled")
    zfact = reg["facts"].get("zero_retention") or {}
    modes = detection.get("retention_modes") or []
    if modes:
        shown = "; ".join(f"{m['setting']} at {m['path']}:{m['line']} ({m['note'].rstrip('.')})" for m in modes[:3])
        lead = "Zero retention declared enabled, but the" if enabled is True else "The"
        return _r("RET-9", "gap", "detected",
                  f"{lead} code uses a mode that stores data: {shown}." + _retention_notes(reg))
    if enabled is True and tri(zfact) == "no":
        return _r("RET-7", "gap", "declared",
                  "Contradiction: zero retention declared enabled in grema-trace.yaml, but the registry says no "
                  "such option exists." + _note(zfact))
    if enabled is True and tri(zfact) == "unknown":
        return _r("RET-8", "verify", "declared",
                  f"Zero retention declared enabled, but the registry does not know whether the vendor offers it "
                  f"{DECLARED_UNKNOWN}.")
    if enabled is True:
        return _r("RET-1", "verify", "declared", f"{SAID}: zero retention enabled,{_HOW}")
    if enabled is False:
        return _r("RET-2", "gap", "declared", "Zero-retention commitment, but zero retention is declared not enabled.")
    zdr = tri(zfact)
    if token(zfact) == "default":
        if zfact.get("applies_to") == "all_modes":
            return _r("RET-5", "ok", "registry", "Registry says zero retention is the default in every mode.")
        return _r("RET-6", "verify", "registry",
                  "Registry says zero retention is the default, but not that it covers every mode (batch, "
                  "asynchronous or stateful features may store data). Check which modes the code uses."
                  + _retention_notes(reg))
    if zdr == "no":
        return _r("RET-3", "gap", "registry", "Zero-retention commitment, but the registry says no such option exists.")
    if zdr in ("yes", "conditional"):
        return _r("RET-4", "verify", "registry", "Zero retention is offered; not declared enabled.")
    return _r("RET-4", "verify", "none", "Zero-retention option unknown in the registry and not declared.")


def _retention_notes(reg) -> str:
    f = reg["facts"]
    out = ""
    z = f.get("zero_retention") or {}
    if z.get("note"):
        out += f" Registry note: {z['note']}"
    d = f.get("default_retention") or {}
    if tri(d) != "unknown":
        out += f" Default retention: {d['value']}."
    return out


def _training(reg, decl):
    opt = decl.get("training_opt_out")
    if opt is True and tri(reg["facts"].get("trains_on_inputs_default")) == "unknown":
        return _r("TRN-5", "verify", "declared",
                  f"Declared that inputs are not used for training, but the registry does not know the vendor's "
                  f"training default {DECLARED_UNKNOWN}.")
    if opt is True:
        return _r("TRN-1", "verify", "declared", f"{SAID}: inputs are not used for training,{_HOW}")
    if opt is False:
        return _r("TRN-1", "gap", "declared", "No-training commitment, but no training opt-out is declared.")
    trains = tri(reg["facts"].get("trains_on_inputs_default"))
    if token(reg["facts"].get("trains_on_inputs_default")) == "opt_out":
        trains = "yes"
    if trains == "no":
        return _r("TRN-2", "ok", "registry", "Registry says inputs are not used for training by default.")
    if trains == "yes":
        return _r("TRN-3", "gap", "registry",
                  "Registry says inputs are used for training by default; no opt-out declared.")
    return _r("TRN-4", "verify", "none", "Training use of inputs unknown in the registry and not declared.")


def evaluate(detection: dict, reg: dict, decl: dict, commitments: dict, hints: list | None = None,
             project_warnings: bool = False) -> dict:
    reasons = [_agreement(detection, reg, decl)]
    if project_warnings:
        reasons.insert(0, _r("PRJ-1", "verify", "none",
                             "The project file had problems that were downgraded to warnings (--lenient); a check "
                             "may be weakened, so this vendor cannot be reported as covered. See the warnings."))
    if reg.get("detect_only"):
        reasons.insert(0, _r("REG-1", "verify", "none",
                             "Detect-only registry entry: this vendor has no researched facts yet."))
    commit = commitments.get("data_residency")
    if commit:
        reasons.append(_residency(detection, reg, decl, commit, hints or []))
    if reg["category"] in AI_PROCESSING:
        if commitments.get("ai_zero_retention"):
            reasons.append(_retention(detection, reg, decl))
        if commitments.get("no_training"):
            reasons.append(_training(reg, decl))
    worst = max(reasons, key=lambda r: LEVEL_RANK[r["level"]])["level"]
    return {
        "status": STATUS_FOR[worst],
        "reasons": reasons,
        "said_not_approved": any(r["message"].startswith(SAID) for r in reasons),
        "declared_unknown": any(DECLARED_UNKNOWN in r["message"] for r in reasons),
    }
