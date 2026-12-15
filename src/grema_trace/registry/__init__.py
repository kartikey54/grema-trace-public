"""Vendor registry: loading, validation and lookup."""

from __future__ import annotations

import copy
import datetime as _dt
import json
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from grema_trace.jsonschema_lite import validate

_HERE = Path(__file__).resolve().parent
BUILTIN_REGISTRY = _HERE / "vendors.yaml"
SCHEMA_PATH = _HERE / "schema.json"
EXTRAS_PATH = _HERE / "detect-extras.yaml"
DETECT_ONLY_PATH = _HERE / "detect-only.yaml"


_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


class RegistryError(Exception):
    """Raised when a registry file cannot be loaded or fails validation."""


@dataclass
class Registry:
    vendors: list[dict]
    label: str = "builtin"
    path: Path | None = None
    _by_id: dict = field(default_factory=dict, repr=False)

    def __post_init__(self):
        self._by_id = {v["id"]: v for v in self.vendors}

    def get(self, vendor_id: str) -> dict | None:
        v = self._by_id.get(vendor_id)
        return copy.deepcopy(v) if v is not None else None

    def ids(self) -> list[str]:
        return sorted(self._by_id)


def _normalise(node):
    """Turn YAML-native dates into ISO strings so the schema sees plain JSON types."""
    if isinstance(node, dict):
        return {str(k): _normalise(v) for k, v in node.items()}
    if isinstance(node, list):
        return [_normalise(v) for v in node]
    if isinstance(node, (_dt.date, _dt.datetime)):
        return node.isoformat()[:10]
    return node


def load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text())


def validate_registry_data(data) -> list[str]:
    if isinstance(data, dict) and "vendors" in data:
        data = data["vendors"]
    errors = validate(data, load_schema())
    if errors:
        return errors
    seen: set[str] = set()
    for i, v in enumerate(data):
        if v["id"] in seen:
            errors.append(f"$[{i}].id: duplicate vendor id {v['id']!r}")
        seen.add(v["id"])
    return errors


def load_registry(path: str | Path | None = None) -> Registry:
    p = Path(path) if path is not None else BUILTIN_REGISTRY
    try:
        raw = yaml.load(p.read_text(encoding="utf-8"), Loader=_LOADER)
    except OSError as e:
        raise RegistryError(f"cannot read registry {p}: {e}") from e
    except yaml.YAMLError as e:
        raise RegistryError(f"registry {p} is not valid YAML: {e}") from e
    data = _normalise(raw)
    if isinstance(data, dict) and "vendors" in data:
        data = data["vendors"]
    errors = validate_registry_data(data)
    if errors:
        shown = "\n  ".join(errors[:20])
        more = f"\n  ... and {len(errors) - 20} more" if len(errors) > 20 else ""
        raise RegistryError(f"registry {p} failed validation:\n  {shown}{more}")
    if path is None:
        _add_detect_only(data)
    _merge_extras(data)
    label = "builtin" if path is None else p.name
    return Registry(vendors=data, label=label, path=p)


def _merge_extras(vendors: list[dict]) -> None:
    extras = yaml.safe_load(EXTRAS_PATH.read_text(encoding="utf-8")) or {}
    removals = extras.pop("remove", {}) or {}
    for v in vendors:
        rm = removals.get(v["id"])
        if rm:
            d = v.setdefault("detect", {})
            for key, items in rm.items():
                if key == "packages":
                    for eco, names in items.items():
                        pk = d.get("packages") or {}
                        pk[eco] = [n for n in pk.get(eco) or [] if n not in names]
                else:
                    d[key] = [x for x in d.get(key) or [] if x not in items]
        ex = extras.get(v["id"])
        if not ex:
            continue
        d = v.setdefault("detect", {})
        if ex.get("cloud_regions") and not d.get("cloud_regions"):
            d["cloud_regions"] = ex["cloud_regions"]
        for key in ("actions", "imports", "hosts", "env", "patterns", "providers"):
            if ex.get(key):
                d[key] = sorted(set(d.get(key) or []) | set(ex[key]))
        for eco, names in (ex.get("packages") or {}).items():
            pk = d.setdefault("packages", {})
            pk[eco] = sorted(set(pk.get(eco) or []) | set(names))
        if ex.get("region_hints"):
            d["region_hints"] = {**ex["region_hints"], **(d.get("region_hints") or {})}


def _add_detect_only(vendors: list[dict]) -> None:
    """Append detect-only vendors (all facts unknown) whose ids the loaded registry does not have."""
    raw = yaml.load(DETECT_ONLY_PATH.read_text(encoding="utf-8"), Loader=_LOADER) or []
    entries = _normalise(raw)
    errors = validate_registry_data(entries)
    if errors:
        raise RegistryError(f"{DETECT_ONLY_PATH.name} failed validation: {errors[:5]}")
    have = {v["id"] for v in vendors}
    for v in entries:
        if v["id"] in have:
            continue
        v = copy.deepcopy(v)
        if v.get("providers"):
            v["detect"]["providers"] = v.pop("providers")
        vendors.append(v)
