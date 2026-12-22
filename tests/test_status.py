from itertools import product

import pytest

from grema_trace.project import ProjectError, load_project
from grema_trace.status import evaluate, tri


def fact(value):
    return {"value": value, "source_url": "https://example.invalid/x", "checked": "2026-11-13"}


def vendor(category="llm", **facts):
    base = {k: fact("unknown") for k in ("baa_available", "zero_retention", "default_retention",
                                          "trains_on_inputs_default", "regions", "canada_region",
                                          "subprocessor_page")}
    base.update({k: fact(v) for k, v in facts.items()})
    return {"id": "v", "name": "V", "category": category, "detect": {}, "facts": base}


def det(regions=()):
    return {"id": "v", "regions": [{"geo": g, "region": g, "source": "infra", "path": "a", "line": 1}
                                   for g in regions], "evidence": []}


def rules(result):
    return {r["rule"]: r["level"] for r in result["reasons"]}


# ---- tri-state fact parsing -------------------------------------------------

@pytest.mark.parametrize("value,expected", [
    (True, "yes"), ("yes", "yes"), ("Available", "yes"), (False, "no"), ("no", "no"),
    ("unknown", "unknown"), ("", "unknown"), (None, "unknown"), ("enterprise plans only", "conditional"),
    ("not_available", "no"), ("Not-Available", "no"),
])
def test_tri(value, expected):
    assert tri({"value": value}) == expected


# ---- agreement rules --------------------------------------------------------

def test_agr_no_agreement_available_is_gap():
    r = evaluate(det(), vendor(baa_available=False), {}, {})
    assert r["status"] == "gap" and rules(r) == {"AGR-5": "gap"}


def test_agr_available_not_declared_is_verify():
    r = evaluate(det(), vendor(baa_available=True), {}, {})
    assert r["status"] == "verify" and rules(r) == {"AGR-6": "verify"}


def test_agr_conditional_is_verify():
    r = evaluate(det(), vendor(baa_available="enterprise plans only"), {}, {})
    assert rules(r) == {"AGR-7": "verify"}


def test_agr_unknown_is_verify():
    assert rules(evaluate(det(), vendor(), {}, {})) == {"AGR-8": "verify"}


def test_agr_said_signed_stays_open():
    r = evaluate(det(), vendor(baa_available=True), {"agreement_signed": True}, {})
    assert r["status"] == "verify" and rules(r) == {"AGR-3": "verify"}
    assert msg(r, "AGR-3").startswith("Said, not approved: agreement signed")
    assert r["reasons"][0]["basis"] == "declared"


def test_agr_declared_signed_but_registry_says_none_is_verify():
    r = evaluate(det(), vendor(baa_available=False), {"agreement_signed": True}, {})
    assert rules(r) == {"AGR-2": "verify"}


def test_agr_declared_not_signed_is_gap():
    r = evaluate(det(), vendor(baa_available=True), {"agreement_signed": False}, {})
    assert rules(r) == {"AGR-4": "gap"}


def test_agr_said_no_phi_stays_open():
    r = evaluate(det(), vendor(baa_available=False), {"phi": False}, {})
    assert rules(r) == {"AGR-1": "verify"} and "Said, not approved" in msg(r, "AGR-1")


# ---- residency rules --------------------------------------------------------

CA = {"data_residency": "CA"}
SIGNED = {"agreement_signed": True}


def test_res_detected_outside_commitment_is_gap():
    r = evaluate(det(["CA", "US"]), vendor(), SIGNED, CA)
    assert rules(r)["RES-1"] == "gap" and r["status"] == "gap"


def test_res_all_inside_is_ok():
    r = evaluate(det(["CA"]), vendor(baa_available=True), SIGNED, CA)
    assert rules(r) == {"AGR-3": "verify", "RES-2": "ok"} and r["status"] == "verify"


def test_res_said_region_stays_open_and_a_wrong_one_is_a_gap():
    r = evaluate(det(), vendor(canada_region="yes"), {"agreement_signed": True, "region": "CA"}, CA)
    assert rules(r)["RES-2"] == "verify" and "Said, not approved" in msg(r, "RES-2")
    r = evaluate(det(), vendor(), {"agreement_signed": True, "region": ["US"]}, CA)
    assert rules(r)["RES-1"] == "gap"


def test_res_registry_no_canada_region_is_gap():
    r = evaluate(det(), vendor(canada_region=False), SIGNED, CA)
    assert rules(r)["RES-3"] == "gap"


def test_res_unknown_is_verify():
    r = evaluate(det(), vendor(), SIGNED, CA)
    assert rules(r)["RES-4"] == "verify" and r["status"] == "verify"


def test_res_unknown_with_canada_offered_mentions_configuration():
    r = evaluate(det(), vendor(canada_region=True), SIGNED, CA)
    msg = [x for x in r["reasons"] if x["rule"] == "RES-4"][0]["message"]
    assert "offers a Canadian region" in msg


def test_res_eu_commitment():
    assert rules(evaluate(det(["DE"]), vendor(), SIGNED, {"data_residency": "EU"}))["RES-2"] == "ok"


def test_res_hint_from_unattributed_regions():
    r = evaluate(det(), vendor(), SIGNED, CA, hints=[{"region": "us-east-1", "path": "v.py", "line": 3}])
    msg = [x for x in r["reasons"] if x["rule"] == "RES-4"][0]["message"]
    assert "us-east-1 (v.py:3)" in msg


def test_no_residency_rule_without_commitment():
    assert "RES-4" not in rules(evaluate(det(), vendor(), SIGNED, {}))


# ---- retention rules --------------------------------------------------------

ZDR = {"ai_zero_retention": True}


def test_ret_declared_enabled_stays_open():
    v = vendor(zero_retention="available")
    assert rules(evaluate(det(), v, {**SIGNED, "zero_retention_enabled": True}, ZDR))["RET-1"] == "verify"


def test_ret_declared_disabled_gap():
    assert rules(evaluate(det(), vendor(), {**SIGNED, "zero_retention_enabled": False}, ZDR))["RET-2"] == "gap"


def test_ret_registry_no_zdr_gap():
    assert rules(evaluate(det(), vendor(zero_retention=False), SIGNED, ZDR))["RET-3"] == "gap"


def test_ret_unknown_verify():
    assert rules(evaluate(det(), vendor(), SIGNED, ZDR))["RET-4"] == "verify"


def test_ret_only_for_ai_processing_categories():
    assert "RET-4" not in rules(evaluate(det(), vendor("analytics"), SIGNED, ZDR))
    assert "RET-4" in rules(evaluate(det(), vendor("speech"), SIGNED, ZDR))


# ---- training rules ---------------------------------------------------------

NT = {"no_training": True}


def test_trn_declared_opt_out_stays_open():
    v = vendor(trains_on_inputs_default="opt_out")
    assert rules(evaluate(det(), v, {**SIGNED, "training_opt_out": True}, NT))["TRN-1"] == "verify"


def test_trn_declared_no_opt_out_gap():
    assert rules(evaluate(det(), vendor(), {**SIGNED, "training_opt_out": False}, NT))["TRN-1"] == "gap"


def test_trn_registry_no_training_ok():
    assert rules(evaluate(det(), vendor(trains_on_inputs_default=False), SIGNED, NT))["TRN-2"] == "ok"


def test_trn_registry_trains_gap():
    assert rules(evaluate(det(), vendor(trains_on_inputs_default=True), SIGNED, NT))["TRN-3"] == "gap"


def test_trn_unknown_verify():
    assert rules(evaluate(det(), vendor(), SIGNED, NT))["TRN-4"] == "verify"


def test_worst_level_wins_and_basis_flag():
    r = evaluate(det(["US"]), vendor(), {"agreement_signed": True}, CA)
    assert r["status"] == "gap"
    r = evaluate(det(["CA"]), vendor(baa_available=True), {"agreement_signed": True}, CA)
    assert r["status"] == "verify" and r["said_not_approved"] is True
    assert evaluate(det(["CA"]), vendor(baa_available=True), {}, CA)["said_not_approved"] is False


# ---- project file ------------------------------------------------------------

def test_project_missing_file_is_empty(tmp_path):
    p = load_project(tmp_path / "grema-trace.yaml")
    assert p == {"commitments": {}, "vendors": {}, "system": {}, "evaluation": None, "warnings": [], "path": None}


def test_project_lenient_warns_on_unknown_keys(tmp_path):
    f = tmp_path / "grema-trace.yaml"
    f.write_text("commitments:\n  data_residency: ca\n  colour: blue\nvendors:\n"
                 "  openai: {agreement_signed: true, zdr: true}\n")
    p = load_project(f, lenient=True)
    assert p["commitments"] == {"data_residency": "CA"}
    assert p["vendors"] == {"openai": {"agreement_signed": True}}
    assert len(p["warnings"]) == 2
    assert p["warnings"][0].startswith("unknown commitment 'colour'") and p["warnings"][0].endswith("ignored")
    assert p["warnings"][1].startswith("vendors.openai: unknown key 'zdr'")


def test_project_type_errors(tmp_path):
    f = tmp_path / "grema-trace.yaml"
    f.write_text("vendors:\n  openai: {agreement_signed: 'yes'}\n")
    with pytest.raises(ProjectError):
        load_project(f)
    f.write_text("- not a mapping\n")
    with pytest.raises(ProjectError):
        load_project(f)


# ---- researched-registry value vocabulary ---------------------------------------

def test_canada_storage_only_is_gap_even_with_ca_endpoint():
    r = evaluate(det(["CA"]), vendor(canada_region="storage_only"), SIGNED, CA)
    assert rules(r)["RES-5"] == "gap"


def test_canada_no_with_detected_ca_is_verify():
    r = evaluate(det(["CA"]), vendor(canada_region="no"), SIGNED, CA)
    assert rules(r)["RES-6"] == "verify"


@pytest.mark.parametrize("value", ["enterprise_only", "on_request"])
def test_baa_conditional_values(value):
    assert rules(evaluate(det(), vendor(baa_available=value), {}, {})) == {"AGR-7": "verify"}


def test_trains_opt_out_means_trains_by_default():
    assert rules(evaluate(det(), vendor(trains_on_inputs_default="opt_out"), SIGNED, NT))["TRN-3"] == "gap"


def test_zero_retention_default_without_qualifier_is_verify_with_note():
    # H1: "default" in some modes only (Google STT async keeps transcripts ~5 days) must not pass.
    reg = vendor("speech", zero_retention="default")
    reg["facts"]["zero_retention"]["note"] = "Sync/streaming only. Async transcripts kept about 5 days."
    reg["facts"]["default_retention"] = fact("async transcript stored about 5 days")
    r = evaluate(det(), reg, SIGNED, {**ZDR})
    assert rules(r)["RET-6"] == "verify" and r["status"] == "verify"
    msg = next(x["message"] for x in r["reasons"] if x["rule"] == "RET-6")
    assert "Async transcripts kept about 5 days" in msg
    assert "async transcript stored about 5 days" in msg


def test_zero_retention_default_with_all_modes_qualifier_is_ok():
    reg = vendor(zero_retention="default")
    reg["facts"]["zero_retention"]["applies_to"] = "all_modes"
    assert rules(evaluate(det(), reg, SIGNED, ZDR))["RET-5"] == "ok"


def test_zero_retention_default_qualifier_other_value_is_verify():
    reg = vendor(zero_retention="default")
    reg["facts"]["zero_retention"]["applies_to"] = "sync_only"
    assert rules(evaluate(det(), reg, SIGNED, ZDR))["RET-6"] == "verify"


def test_builtin_registry_sets_no_all_modes_qualifier_without_review():
    # No shipped vendor carries applies_to: all_modes unless its cited source says so (none do today).
    from grema_trace.registry import load_registry
    flagged = [v["id"] for v in load_registry().vendors
               if (v["facts"].get("zero_retention") or {}).get("applies_to") == "all_modes"]
    assert flagged == []


def test_google_stt_default_zdr_with_signed_baa_is_not_covered():
    # The reviewer's st/D case against the real registry entry.
    from grema_trace.registry import load_registry
    reg = load_registry().get("google-speech-to-text")
    r = evaluate(det(), reg, SIGNED, {**ZDR, **NT})
    assert r["status"] != "covered"
    assert rules(r).get("RET-6") == "verify"


def test_unknown_never_passes():
    r = evaluate(det(), vendor(), {}, {**CA, **ZDR, **NT})
    assert r["status"] == "verify"
    assert all(x["level"] == "verify" for x in r["reasons"])


def test_res_said_no_phi_does_not_skip_residency():
    r = evaluate(det(["US"]), vendor(canada_region="no"), {"phi": False}, CA)
    assert rules(r) == {"AGR-1": "verify", "RES-0": "verify"}


# ---- review findings ---------------------------------------------------------

def test_res_unknown_geo_region_is_verify_not_ok():
    d = det(["CA"])
    d["regions"].append({"geo": "unknown", "region": "xx-new-9", "source": "infra", "path": "b", "line": 2})
    r = evaluate(d, vendor(), SIGNED, CA)
    assert rules(r)["RES-7"] == "verify" and r["status"] == "verify"


def test_phi_false_contradicted_by_exposure_is_verify():
    d = det(["US"])
    d["exposure"] = [{"path": "t.py", "line": 1, "note": "PII", "match": "x"}]
    r = evaluate(d, vendor(), {"phi": False}, CA)
    assert rules(r) == {"AGR-1": "verify", "RES-0": "verify"}


def test_phi_false_with_agreement_signed_false_is_verify():
    assert rules(evaluate(det(), vendor(), {"phi": False, "agreement_signed": False}, {}))["AGR-1"] == "verify"


def test_project_rejects_unknown_residency_code(tmp_path):
    f = tmp_path / "grema-trace.yaml"
    f.write_text("commitments: {data_residency: Canada}\n")
    with pytest.raises(ProjectError):
        load_project(f)


def test_project_explicit_missing_file_is_error(tmp_path):
    with pytest.raises(ProjectError):
        load_project(tmp_path / "nope.yaml", required=True)


# ---- M2: declarations never upgrade over an unknown fact; contradictions are gaps ---------

def msg(result, rule):
    return next(x["message"] for x in result["reasons"] if x["rule"] == rule)


def test_declared_signed_with_unknown_baa_is_verify():
    r = evaluate(det(), vendor(), SIGNED, {})
    assert rules(r) == {"AGR-9": "verify"} and r["status"] == "verify"
    assert "(declared; registry fact unknown)" in msg(r, "AGR-9")
    assert r["declared_unknown"] is True


def test_declared_region_with_unknown_canada_fact_is_verify():
    # The reviewer's case: groq, pinecone, gemini-api, together-ai have canada_region unknown.
    r = evaluate(det(), vendor(baa_available=True), {**SIGNED, "region": ["CA"]}, CA)
    assert rules(r)["RES-10"] == "verify" and r["status"] == "verify"
    assert "(declared; registry fact unknown)" in msg(r, "RES-10")


def test_declared_region_eu_with_unknown_regions_fact_is_verify():
    r = evaluate(det(), vendor(baa_available=True), {**SIGNED, "region": ["DE"]}, {"data_residency": "EU"})
    assert rules(r)["RES-10"] == "verify"


def test_said_region_with_known_canada_fact_stays_open():
    r = evaluate(det(), vendor(baa_available=True, canada_region="yes"), {**SIGNED, "region": ["CA"]}, CA)
    assert rules(r)["RES-2"] == "verify" and r["status"] == "verify"


def test_declared_canada_contradicts_registry_no_is_gap():
    v = vendor(baa_available=True, canada_region="no")
    v["facts"]["canada_region"]["note"] = "US only."
    r = evaluate(det(), v, {**SIGNED, "region": ["CA"]}, CA)
    assert rules(r)["RES-9"] == "gap"
    m = msg(r, "RES-9")
    assert "Declared region CA" in m and "US only." in m


def test_declared_region_contradicts_detected_region_is_gap():
    d = det(["US"])
    d["regions"][0].update(region="us-east-1", path="infra/main.tf", line=3)
    r = evaluate(d, vendor(baa_available=True, canada_region="yes"), {**SIGNED, "region": ["CA"]}, CA)
    assert rules(r)["RES-8"] == "gap"
    m = msg(r, "RES-8")
    assert "declared CA" in m and "us-east-1" in m and "infra/main.tf:3" in m


def test_declared_zero_retention_contradicts_registry_no_is_gap():
    v = vendor(baa_available=True, zero_retention="no")
    v["facts"]["zero_retention"]["note"] = "No ZDR program."
    r = evaluate(det(), v, {**SIGNED, "zero_retention_enabled": True}, ZDR)
    assert rules(r)["RET-7"] == "gap"
    assert "No ZDR program." in msg(r, "RET-7") and "declared" in msg(r, "RET-7").lower()


def test_declared_zero_retention_with_unknown_fact_is_verify():
    r = evaluate(det(), vendor(baa_available=True), {**SIGNED, "zero_retention_enabled": True}, ZDR)
    assert rules(r)["RET-8"] == "verify"
    assert "(declared; registry fact unknown)" in msg(r, "RET-8")


def test_said_zero_retention_with_known_option_stays_open():
    r = evaluate(det(), vendor(baa_available=True, zero_retention="on_request"),
                 {**SIGNED, "zero_retention_enabled": True}, ZDR)
    assert rules(r)["RET-1"] == "verify" and "Said, not approved" in msg(r, "RET-1")


def test_storing_mode_in_code_is_gap_even_when_declared():
    d = det()
    d["retention_modes"] = [{"path": "stt.py", "line": 9, "note": "Asynchronous recognition stores transcripts.",
                             "setting": "long_running_recognize"}]
    v = vendor("speech", baa_available=True, zero_retention="default")
    for decl in ({**SIGNED}, {**SIGNED, "zero_retention_enabled": True}):
        r = evaluate(d, v, decl, ZDR)
        assert rules(r)["RET-9"] == "gap"
        assert "stt.py:9" in msg(r, "RET-9") and "long_running_recognize" in msg(r, "RET-9")


def test_declared_training_opt_out_with_unknown_fact_is_verify():
    r = evaluate(det(), vendor(baa_available=True), {**SIGNED, "training_opt_out": True}, NT)
    assert rules(r)["TRN-5"] == "verify"


def test_declared_eu_with_detected_member_state_is_not_a_contradiction():
    v = vendor(baa_available=True, regions="EU")
    r = evaluate(det(["DE"]), v, {**SIGNED, "region": ["EU"]}, {"data_residency": "EU"})
    assert "RES-8" not in rules(r) and rules(r)["RES-2"] == "ok"


def test_declared_region_not_in_registry_regions_is_verify():
    # Fresh-review finding: declared JP for a vendor whose registry regions do not list Japan was covered.
    v = vendor(baa_available=True, regions=["United States", "European Union"])
    r = evaluate(det(), v, {**SIGNED, "region": ["JP"]}, {"data_residency": "JP"})
    assert rules(r)["RES-10"] == "verify" and r["status"] == "verify"


def test_said_region_listed_in_registry_regions_stays_open():
    v = vendor(baa_available=True, regions=["United States", "Japan"])
    r = evaluate(det(), v, {**SIGNED, "region": ["JP"]}, {"data_residency": "JP"})
    assert rules(r)["RES-2"] == "verify"


def test_nothing_typed_into_the_project_file_covers_a_vendor():
    """All the ways to say that everything is fine, for every kind of vendor the registry could describe."""
    promises = {"data_residency": "CA", "ai_zero_retention": True, "no_training": True}
    everything = [dict(zip(("agreement_signed", "phi", "region", "zero_retention_enabled", "training_opt_out"), v,
                           strict=True))
                  for v in product((True, None), (False, None), (["CA"], None), (True, None), (True, None))]
    for baa, zdr, trains, canada in product(("yes", "no", "on_request", "unknown"), ("default", "yes", "unknown"),
                                            ("no", "yes", "unknown"), ("yes", "no", "unknown")):
        v = vendor(baa_available=baa, zero_retention=zdr, trains_on_inputs_default=trains, canada_region=canada)
        for said in everything:
            said = {k: x for k, x in said.items() if x is not None}
            r = evaluate(det(["CA"]), v, said, promises)
            assert r["status"] != "covered", (baa, zdr, trains, canada, said)
            assert not [x for x in r["reasons"] if x["basis"] == "declared" and x["level"] == "ok"]
