import copy

import pytest
import yaml

from grema_trace.jsonschema_lite import validate
from grema_trace.registry import BUILTIN_REGISTRY, Registry, RegistryError, load_registry

FACT_KEYS = {
    "baa_available",
    "zero_retention",
    "default_retention",
    "trains_on_inputs_default",
    "regions",
    "canada_region",
    "subprocessor_page",
}


# ---- jsonschema_lite -------------------------------------------------------

def test_validate_type_and_required():
    schema = {"type": "object", "required": ["a"], "properties": {"a": {"type": "string"}}}
    assert validate({"a": "x"}, schema) == []
    assert validate({}, schema) == ["$: missing required property 'a'"]
    assert validate({"a": 1}, schema) == ["$.a: expected string, got integer"]


def test_validate_enum_pattern_items_additional():
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "c": {"enum": ["llm", "cloud"]},
            "d": {"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"},
            "l": {"type": "array", "items": {"type": "string"}},
        },
    }
    errs = validate({"c": "x", "d": "13 Nov", "l": ["a", 2], "z": 1}, schema)
    assert "$.c: 'x' is not one of ['llm', 'cloud']" in errs
    assert any(e.startswith("$.d: '13 Nov' does not match") for e in errs)
    assert "$.l[1]: expected string, got integer" in errs
    assert "$: unexpected property 'z'" in errs


def test_validate_anyof_and_ref():
    schema = {
        "$defs": {"s": {"type": "string"}},
        "anyOf": [{"$ref": "#/$defs/s"}, {"type": "boolean"}],
    }
    assert validate("x", schema) == []
    assert validate(True, schema) == []
    assert validate(1, schema) != []


def test_bool_is_not_integer():
    assert validate(True, {"type": "integer"}) != []


# ---- registry --------------------------------------------------------------

def test_builtin_registry_loads_and_covers_all_categories():
    reg = load_registry()
    assert isinstance(reg, Registry)
    assert len(reg.vendors) >= 8
    ids = [v["id"] for v in reg.vendors]
    assert len(ids) == len(set(ids))
    cats = {v["category"] for v in reg.vendors}
    assert {"llm", "speech", "vector", "tracing", "errors", "analytics", "support", "cloud"} <= cats


def test_builtin_registry_every_vendor_has_all_facts():
    reg = load_registry()
    for v in reg.vendors:
        assert FACT_KEYS <= set(v["facts"]), v["id"]


def test_registry_rejects_bad_category(tmp_path, vendor_factory):
    bad = vendor_factory("x", category="banana")
    p = tmp_path / "r.yaml"
    p.write_text(yaml.safe_dump([bad]))
    with pytest.raises(RegistryError) as e:
        load_registry(p)
    assert "category" in str(e.value)


def test_registry_rejects_bad_checked_date(tmp_path, vendor_factory):
    v = vendor_factory("x")
    v["facts"]["regions"]["checked"] = "yesterday"
    p = tmp_path / "r.yaml"
    p.write_text(yaml.safe_dump([v]))
    with pytest.raises(RegistryError):
        load_registry(p)


def test_registry_rejects_duplicate_ids(tmp_path, vendor_factory):
    p = tmp_path / "r.yaml"
    p.write_text(yaml.safe_dump([vendor_factory("x"), vendor_factory("x")]))
    with pytest.raises(RegistryError) as e:
        load_registry(p)
    assert "duplicate" in str(e.value)


def test_registry_accepts_mapping_with_vendors_key(tmp_path, vendor_factory):
    p = tmp_path / "r.yaml"
    p.write_text(yaml.safe_dump({"vendors": [vendor_factory("x")]}))
    assert [v["id"] for v in load_registry(p).vendors] == ["x"]


def test_registry_rejects_missing_fact(tmp_path, vendor_factory):
    v = vendor_factory("x")
    del v["facts"]["baa_available"]
    p = tmp_path / "r.yaml"
    p.write_text(yaml.safe_dump([v]))
    with pytest.raises(RegistryError):
        load_registry(p)


def test_fact_values_may_be_bool_string_list(tmp_path, vendor_factory):
    v = vendor_factory("x")
    v["facts"]["baa_available"]["value"] = True
    v["facts"]["regions"]["value"] = ["US", "EU"]
    v["facts"]["default_retention"]["value"] = "30 days"
    v["facts"]["default_retention"]["note"] = "API default"
    p = tmp_path / "r.yaml"
    p.write_text(yaml.safe_dump([v]))
    load_registry(p)


def test_yaml_dates_are_accepted(tmp_path, vendor_factory):
    # unquoted YAML dates parse to datetime.date; the loader must normalise them
    v = vendor_factory("x")
    text = yaml.safe_dump([v]).replace("'2026-11-13'", "2026-11-13")
    p = tmp_path / "r.yaml"
    p.write_text(text)
    reg = load_registry(p)
    assert reg.vendors[0]["facts"]["regions"]["checked"] == "2026-11-13"


def test_registry_label():
    assert load_registry().label == "builtin"
    assert BUILTIN_REGISTRY.name == "vendors.yaml"


def test_builtin_detect_blocks_are_nonempty():
    for v in load_registry().vendors:
        d = v["detect"]
        assert any(d.get(k) for k in ("packages", "imports", "hosts", "env", "terraform")), v["id"]


def test_routes_to_other_providers_is_an_optional_boolean(tmp_path, vendor_factory):
    def check(value):
        v = vendor_factory("x")
        if value is not None:
            v["routes_to_other_providers"] = value
        p = tmp_path / "r.yaml"
        p.write_text(yaml.safe_dump([v]))
        return load_registry(p)

    assert check(None).vendors[0].get("routes_to_other_providers") is None
    assert check(True).vendors[0]["routes_to_other_providers"] is True
    with pytest.raises(RegistryError):
        check("yes")


def test_registry_is_not_mutated_by_callers():
    reg = load_registry()
    before = copy.deepcopy(reg.vendors)
    reg.get(reg.vendors[0]["id"])
    assert reg.vendors == before


def test_detect_extras_remove_misattributing_identifiers():
    reg = load_registry()
    assert "googleapis.com" not in reg.get("google-cloud")["detect"]["hosts"]
    assert "from google import genai" not in reg.get("google-vertex-ai")["detect"]["imports"]
    assert reg.get("aws")["detect"]["cloud_regions"] == "aws"
    # facts are untouched
    raw = yaml.safe_load(open(BUILTIN_REGISTRY))
    assert {v["id"]: v["facts"] for v in raw} == {v["id"]: v["facts"] for v in reg.vendors if not v.get("detect_only")}


def test_schema_applies_to_only_all_modes():
    from grema_trace.registry import load_schema
    vendors = yaml.safe_load(BUILTIN_REGISTRY.read_text())
    v = copy.deepcopy(vendors[0])
    v["facts"]["zero_retention"]["applies_to"] = "all_modes"
    assert validate([v], load_schema()) == []
    v["facts"]["zero_retention"]["applies_to"] = "most_modes"
    assert validate([v], load_schema()) != []


def test_register_carries_applies_to(tmp_path):
    from grema_trace.register import _facts
    v = {"facts": {"zero_retention": {"value": "default", "source_url": "u", "checked": "2026-11-13",
                                      "applies_to": "all_modes"}}}
    assert _facts(v)["zero_retention"]["applies_to"] == "all_modes"


def test_review_registry_corrections_2026_11():
    """M4: notes quote only text found on the cited page; unverifiable BAAs are not 'yes'."""
    reg = load_registry()
    baa = {vid: reg.get(vid)["facts"]["baa_available"] for vid in ("mistral", "azure-openai", "assemblyai", "groq")}
    assert baa["mistral"]["value"] == "unknown"
    assert baa["azure-openai"]["value"] == "unknown"
    assert "LLM Gateway" not in baa["assemblyai"]["note"]
    assert "compound" not in baa["groq"]["note"].lower()
