import json

from grema_trace.diff import diff_registers


def reg(vendors, unrec=()):
    return {"schema_version": "1.0",
            "vendors": [{"id": v, "name": v.title(), "status": s} for v, s in vendors],
            "unrecognized": [{"kind": k, "value": val} for k, val in unrec]}


def test_no_change():
    code, text = diff_registers(reg([("openai", "gap")]), reg([("openai", "gap")]))
    assert code == 0 and "No new vendors" in text


def test_new_vendor_fails():
    code, text = diff_registers(reg([("openai", "gap")]), reg([("openai", "gap"), ("posthog", "verify")]))
    assert code == 1 and "+ posthog" in text and "not in the approved baseline" in text


def test_removed_and_status_change_do_not_fail():
    code, text = diff_registers(reg([("openai", "gap"), ("sentry", "verify")]), reg([("openai", "covered")]))
    assert code == 0
    assert "- sentry" in text and "openai: gap -> covered" in text


def test_new_unrecognized_fails():
    code, text = diff_registers(reg([]), reg([], [("python-package", "groq")]))
    assert code == 1 and "python-package groq" in text


def test_bad_baseline():
    code, text = diff_registers({"vendors": []}, reg([]))
    assert code == 2 and "schema_version" in text


def test_roundtrip_json():
    base = json.loads(json.dumps(reg([("a", "gap")])))
    assert diff_registers(base, reg([("a", "gap")]))[0] == 0


def test_malformed_baseline_items_exit_2():
    bad = {"schema_version": "1.0", "vendors": [{"name": "x"}], "unrecognized": []}
    assert diff_registers(bad, reg([]))[0] == 2
    bad = {"schema_version": "1.0", "vendors": [], "unrecognized": [{"kind": "env"}]}
    assert diff_registers(bad, reg([]))[0] == 2


def test_strict_fails_on_worse_status_and_new_country():
    assert diff_registers(reg([("a", "covered")]), reg([("a", "gap")]), strict=True)[0] == 1
    assert diff_registers(reg([("a", "gap")]), reg([("a", "covered")]), strict=True)[0] == 0
    base = reg([("a", "covered")])
    cur = reg([("a", "covered")])
    cur["vendors"][0]["regions"] = [{"geo": "US"}]
    code, text = diff_registers(base, cur, strict=True)
    assert code == 1 and "new country US" in text
