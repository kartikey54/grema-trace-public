"""A shareable summary bundle: the register and drafted answers with file paths and line numbers, but no
code excerpts. Every matched source line is replaced by the identifier that matched (package, env var,
hostname, region string or vendor id), so a company can run grema-trace itself and send only this bundle."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import PurePosixPath

from grema_trace.answers import answers_data, render_answers
from grema_trace.register import strip_snippets
from grema_trace.render import render_markdown

CONTENTS = {
    "code_excerpts": False,
    "includes": [
        "vendor register: vendors, categories, statuses and the reasons behind them",
        "file paths and line numbers of each detection, with the matched identifier only",
        "regions found, with file path and line",
        "registry facts with source URLs and check dates",
        "declarations and commitments from grema-trace.yaml",
        "drafted answers for the chosen question set",
    ],
    "excludes": [
        "source code, configuration lines or any other matched text beyond the identifier",
        "file contents, secrets and environment values",
        "the repository itself",
    ],
}


def redact_register(reg: dict) -> dict:
    """A deep copy of the register with every 'match' excerpt replaced by the identifier that matched."""
    return strip_snippets(copy.deepcopy(reg))


def _hash_path(path: str) -> str:
    suffix = PurePosixPath(path).suffix
    return "file-" + hashlib.sha256(path.encode("utf-8")).hexdigest()[:10] + (suffix if len(suffix) <= 8 else "")


def hash_paths(reg: dict) -> dict:
    """Replace every file path with a stable hash (same path, same hash) so directory and file names such as
    secrets-prod-patients/ do not leave the company. The extension is kept."""
    original_paths = copy.deepcopy([reg[k] for k in ("vendors", "unrecognized", "unattributed_regions",
                                                     "frameworks")])

    def fix(item):
        if isinstance(item, dict):
            for k, v in item.items():
                if k == "path" and isinstance(v, str):
                    item[k] = _hash_path(v)
                else:
                    fix(v)
        elif isinstance(item, list):
            for x in item:
                fix(x)
    for key in ("vendors", "unrecognized", "unattributed_regions", "frameworks"):
        fix(reg[key])
    ci = reg["stats"].get("ci_grema_trace")
    if ci:
        path, _, line = ci.rpartition(":")
        reg["stats"]["ci_grema_trace"] = f"{_hash_path(path)}:{line}"
    reg["stats"]["files_with_truncated_lines"] = [_hash_path(p) for p in reg["stats"]["files_with_truncated_lines"]]
    reg["scope"]["files_with_truncated_lines"] = [_hash_path(p) for p in reg["scope"]["files_with_truncated_lines"]]
    # Reason messages cite paths in prose (region hints, storing-mode calls, contradictions): rewrite them too.
    paths = set()

    def collect(item):
        if isinstance(item, dict):
            if isinstance(item.get("path"), str):
                paths.add(item["path"])
            for v in item.values():
                collect(v)
        elif isinstance(item, list):
            for x in item:
                collect(x)
    collect(original_paths)
    for v in reg["vendors"]:
        for r in v["reasons"]:
            for p in sorted(paths, key=len, reverse=True):
                r["message"] = r["message"].replace(p, _hash_path(p))
    reg["paths_hashed"] = True
    return reg


def _prepare(reg: dict, hashed: bool) -> dict:
    red = redact_register(reg)
    return hash_paths(red) if hashed else red


def render_bundle_json(reg: dict, qset: dict, hashed: bool = False, context: dict | None = None) -> str:
    red = _prepare(reg, hashed)
    data = {"bundle": {**CONTENTS, "paths_hashed": hashed}, "register": red,
            "answers": answers_data(red, qset, context)}
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def render_bundle_markdown(reg: dict, qset: dict, hashed: bool = False, context: dict | None = None) -> str:
    red = _prepare(reg, hashed)
    head = ["# grema-trace summary bundle", "",
            "Produced by running grema-trace locally. It contains file paths, line numbers and the identifier "
            "that matched (package, environment variable name, hostname or region), but no code excerpts. "
            "See docs/local-run.md for exactly what is and is not included."
            + (" File paths are replaced by hashes (--hash-paths)." if hashed else ""), ""]
    return "\n".join(head) + "\n" + render_markdown(red) + "\n" + render_answers(red, qset, context)
