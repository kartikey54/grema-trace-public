"""Scan a tree, match raw hits to registry vendors, collect unrecognized items.

Matching is conservative:
- Each hit goes to the vendor(s) whose registry pattern matches it most specifically
  (an exact host beats a wildcard host beats a host suffix, a longer prefix beats a
  shorter one).
- If several vendors tie and exactly one of them is a cloud platform, the cloud
  platform gets it (boto3 means AWS, not necessarily Bedrock).
- Otherwise the hit is "shared". A vendor is only detected when it has at least one
  unshared hit. Shared hits whose vendors are all undetected are reported as
  ambiguous for review, never guessed.
"""

from __future__ import annotations

import fnmatch
import os
import re
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path, PurePosixPath

from grema_trace.detectors import (
    MAX_LINE_CHARS,
    Hit,
    cap_lines,
    extract,
    is_any_comment,
    is_comment,
    lines_of,
    norm_py,
    snippet,
)
from grema_trace.registry import Registry
from grema_trace.walker import classify, ignore_patterns, iter_files, read_text_reason

INFRA_KINDS = {"terraform", "yaml", "gha", "dotenv", "dockerfile", "config"}
CODE_KINDS = {"python", "js"}
PATTERN_KINDS = {"python", "js", "code", "sql", "config", "yaml"}

# Words that make an unmatched package, env var or host worth a human look.
AI_KEYWORDS = [
    "openai", "anthropic", "claude", "gemini", "generativeai", "genai", "vertexai", "bedrock", "cohere",
    "mistral", "groq", "together", "replicate", "huggingface", "fireworks", "perplexity", "deepseek",
    "ollama", "langchain", "llama-index", "llamaindex", "litellm", "llm", "gpt", "assemblyai", "deepgram",
    "speechmatics", "rev-ai", "elevenlabs", "whisper", "pinecone", "weaviate", "qdrant", "chromadb",
    "milvus", "langfuse", "langsmith", "helicone", "braintrust", "arize", "wandb", "datadog", "newrelic",
    "sentry", "bugsnag", "rollbar", "honeybadger", "posthog", "mixpanel", "amplitude", "fullstory",
    "hotjar", "logrocket", "heap", "intercom", "zendesk", "freshdesk", "drift", "hubspot", "twilio",
    "sendgrid", "mailgun", "segment", "voyage", "jina", "nomic",
]
LOCAL_SUFFIXES = (".local", ".internal", ".svc", ".lan", ".localhost", ".test", ".invalid", ".example",
                  "example.com", "example.org", "example.net")
GEO_LABELS = {"us": "US", "eu": "EU", "ca": "CA", "de": "DE", "au": "AU", "jp": "JP", "in": "IN", "sg": "SG",
              "kr": "KR", "ae": "AE", "gb": "GB", "uk": "GB", "fr": "FR", "br": "BR"}

# Configuration in code that sends more data to a vendor than its defaults. Attached to the vendor
# only when that vendor is detected. (vendor id, regex, note, setting shown in place of the source line)
EXPOSURE_MARKERS = [
    ("sentry", r"send_default_pii\s*=\s*True|sendDefaultPii\s*:\s*true",
     "Sends default PII (user details, cookies, headers) to the error tracker.", "send_default_pii"),
    ("sentry", r"max_request_body_size\s*=\s*[\"']always[\"']|maxRequestBodySize\s*:\s*[\"']always[\"']",
     "Sends full request bodies to the error tracker.", "max_request_body_size always"),
    ("sentry", r"replayIntegration\([^)]{0,300}mask(AllText|AllInputs)\s*:\s*false",
     "Session replay with text or input masking turned off.", "replay masking off"),
    ("posthog", r"maskAllInputs\s*:\s*false|mask_all_inputs\s*=\s*False",
     "Session recording with input masking turned off.", "maskAllInputs false"),
    ("posthog", r"session_recording\s*[:=]",
     "Session recording configured; check masking and which pages are recorded.", "session_recording"),
    ("langfuse", r"from\s+langfuse\.openai\s+import|langfuse\.openai|observeOpenAI\(",
     "OpenAI calls wrapped by Langfuse: prompts and completions are captured in traces by default.",
     "langfuse.openai wrapper"),
    ("langsmith", r"wrap_openai\(|wrapOpenAI\(|LANGCHAIN_TRACING_V2\s*[=:]\s*[\"']?true",
     "LLM tracing on: prompts and completions are captured in traces by default.", "LangSmith tracing"),
]
_EXPOSURE_RES = [(vid, re.compile(rx), note, setting) for vid, rx, note, setting in EXPOSURE_MARKERS]

# Calls that use a vendor mode which stores customer data even where zero retention is the vendor's
# default for its main mode. Each one is a gap against a zero-retention commitment (rule RET-9).
# (vendor id, regex, setting shown in the register, note)
RETENTION_MODE_MARKERS = [
    ("google-speech-to-text",
     r"\b(?:long_running_recognize|LongRunningRecognize|longRunningRecognize|batch_recognize|BatchRecognize|"
     r"batchRecognize)\b",
     "asynchronous or batch recognition",
     "Asynchronous recognition keeps the transcript about 5 days (registry default_retention)."),
    ("azure-speech", r"speechtotext/(?:v3\.\d+/)?transcriptions",
     "batch transcription",
     "Batch transcription stores transcripts in your or Microsoft storage until deleted or expired."),
]
_RETENTION_MODE_RES = [(vid, re.compile(rx), setting, note) for vid, rx, setting, note in RETENTION_MODE_MARKERS]

UNRECOGNIZED_KIND = {
    "py_pkg": "python-package", "npm_pkg": "npm-package", "py_import": "python-import",
    "js_import": "js-import", "env": "env", "url_host": "host",
}
EXACT = 1000
# Hostnames under a vendor domain that are documentation or static assets, not data endpoints.
NON_API_LABELS = {"docs", "doc", "fonts", "status", "blog", "help", "community", "trust", "legal", "www", "support",
                  "developers", "learn", "maps"}
LOCAL_TF_SOURCE = ("./", "../", "/", "git::", "git@", "github.com/", "s3::", "gcs::", "http://", "https://")
GENERIC_ID_PARTS = {"cloud", "google", "azure", "amazon", "speech", "text", "openai-compatible"}


_ENV_URL_RE = re.compile(r"""[=:]\s*["']?[a-z][a-z0-9+.-]{0,31}://(?:[^@/\s"']{0,256}@)?([A-Za-z0-9.-]{1,253})""")


TEST_DIRS = {"test", "tests", "__tests__", "__mocks__", "e2e", "fixtures"}
# Generic names that a real application package can also use: only weak at the top of the repository.
TOP_TEST_DIRS = {"testing", "mocks", "spec", "specs", "example", "examples", "evals"}
_TEST_FILE_RE = re.compile(r"^(?:test_.*\.py|.*_test\.(?:py|go)|conftest\.py|.*\.(?:test|spec)\.[cm]?[jt]sx?)$")


def is_test_or_example(path: str) -> bool:
    """Tests, fixtures and examples mention vendors without the application sending them data."""
    parts = path.split("/")
    return (any(p in TEST_DIRS for p in parts[:-1]) or (len(parts) > 1 and parts[0] in TOP_TEST_DIRS)
            or bool(_TEST_FILE_RE.match(parts[-1])))


def _is_local_host(host: str) -> bool:
    """An env var pointing here configures a self-hosted service, not the vendor's cloud."""
    host = host.lower()
    return "." not in host or host.endswith(LOCAL_SUFFIXES) or re.fullmatch(r"[0-9.]+", host) is not None


def _ai_looking(kind: str, value: str) -> bool:
    v = value.lower().replace("_", "-")
    if kind == "url_host":
        if v.endswith(LOCAL_SUFFIXES):
            return False
        return v.endswith(".ai") or any(k in v for k in AI_KEYWORDS)
    return any(k in v for k in AI_KEYWORDS)


_IDENT_RE = re.compile(r"[A-Za-z_][\w.]*")


def _parse_import_entry(entry: str) -> tuple[str, str]:
    """Classify a registry `imports` entry as ("py", module), ("js", spec), ("both", name) or ("marker", text)."""
    e = entry.strip()
    m = re.fullmatch(r"from\s+([\w.]+)\s+import\s+(\w+)", e)
    if m:
        return "py", f"{m.group(1)}.{m.group(2)}"
    for prefix in ("from ", "import "):
        if e.startswith(prefix):
            e = e[len(prefix):].strip()
            break
    if len(e) >= 2 and e[0] == e[-1] and e[0] in "'\"":
        return "js", e[1:-1]
    if e.startswith("@") or e.endswith("/"):
        return "js", e
    if _IDENT_RE.fullmatch(e):
        # A bare name is read as a Python module. JS usage is matched through npm package names, so a
        # generic name such as "analytics" or "phoenix" does not match unrelated npm packages.
        return "py", e
    return "marker", e


class _Index:
    def __init__(self, registry: Registry):
        self.vendors = {v["id"]: v for v in registry.vendors}
        self.py_pkgs: dict[str, set] = defaultdict(set)
        self.npm: list[tuple[str, str]] = []
        self.py_mods: list[tuple[str, str]] = []
        self.js_specs: list[tuple[str, str]] = []
        self.markers: list[tuple[str, str]] = []
        self.env: dict[str, set] = defaultdict(set)
        self.hosts: list[tuple[str, str, int]] = []
        self.tf: list[tuple[str, str]] = []
        self.images: list[tuple[str, str]] = []
        self.actions: list[tuple[str, str]] = []
        self.cloud_for_family: dict[str, str] = {}
        for v in sorted(registry.vendors, key=lambda x: x["id"]):
            vid, d = v["id"], v.get("detect", {}) or {}
            pk = d.get("packages", {}) or {}
            for p in pk.get("python", []) or []:
                self.py_pkgs[norm_py(p)].add(vid)
                self.py_mods.append((norm_py(p).replace("-", "_"), vid))
            for p in pk.get("npm", []) or []:
                self.npm.append((p, vid))
            for entry in d.get("imports", []) or []:
                kind, val = _parse_import_entry(entry)
                if kind in ("py", "both"):
                    self.py_mods.append((val, vid))
                if kind in ("js", "both"):
                    self.js_specs.append((val, vid))
                if kind == "marker" and len(val) >= 4:
                    self.markers.append((val, vid))
            for e in d.get("env", []) or []:
                self.env[e].add(vid)
            for h in d.get("hosts", []) or []:
                h = h.lower().strip()
                if h.startswith("*.") and "*" not in h[2:]:
                    # "*.x.com" names subdomains on purpose: rank it above a plain "x.com" listing
                    self.hosts.append((h[2:], vid, 1))
                else:
                    self.hosts.append((h.lstrip("."), vid, 0))
            self.tf += [(t, vid) for t in d.get("terraform", []) or []]
            self.images += [(s, vid) for s in d.get("k8s_images", []) or []]
            self.actions += [(a, vid) for a in d.get("actions", []) or []]
            fam = d.get("cloud_regions")
            if fam and fam not in self.cloud_for_family:
                self.cloud_for_family[fam] = vid
        for fam, vid in (("aws", "aws"), ("gcp", "gcp"), ("gcp", "google-cloud"), ("azure", "azure")):
            if fam not in self.cloud_for_family and vid in self.vendors:
                self.cloud_for_family[fam] = vid
        self.markers.sort(key=lambda m: (-len(m[0]), m[0], m[1]))
        self.marker_names = list(dict.fromkeys(mk for mk, _vid in self.markers))
        self.providers: dict[str, set] = defaultdict(set)
        for v in registry.vendors:
            for slug in (v.get("detect", {}) or {}).get("providers", []) or []:
                self.providers[slug.lower()].add(v["id"])
        # Regular-expression markers from detect-extras (for example SQL that enables pgvector).
        self.patterns = [(p, re.compile(p), v["id"]) for v in sorted(registry.vendors, key=lambda x: x["id"])
                         for p in (v.get("detect", {}) or {}).get("patterns", []) or []]
        self._host_cache: dict[str, list] = {}

    # Each matcher returns {vendor id: (specificity, pattern)}.
    @staticmethod
    def _best(cands: list[tuple[str, int, str]]) -> dict:
        out: dict = {}
        for vid, spec, pat in cands:
            if vid not in out or spec > out[vid][0]:
                out[vid] = (spec, pat)
        return out

    def _npm(self, val):
        c = []
        for pat, vid in self.npm + self.js_specs:
            if pat == val:
                c.append((vid, EXACT + len(pat), pat))
            elif pat.endswith("/") and val.startswith(pat):
                c.append((vid, len(pat), pat))
            elif "*" in pat and fnmatch.fnmatchcase(val, pat):
                c.append((vid, len(pat.replace("*", "")), pat))
        return c

    def host_matches(self, val):
        cached = self._host_cache.get(val)
        if cached is not None:
            return cached
        c = self._host_cache[val] = []
        for pat, vid, bonus in self.hosts:
            if "*" in pat:
                if fnmatch.fnmatchcase(val, pat):
                    c.append((vid, 500 + len(pat.replace("*", "")), pat))
            elif val == pat and not bonus:
                c.append((vid, EXACT + len(pat), pat))
            elif val.endswith("." + pat):
                if val[: -len(pat) - 1].split(".")[0] in NON_API_LABELS:
                    continue
                c.append((vid, len(pat) + bonus, pat))
        return c

    def match(self, h: Hit, local_modules: set) -> dict:
        k, val = h.kind, h.value
        if k == "py_pkg":
            return self._best([(vid, EXACT, val) for vid in self.py_pkgs.get(norm_py(val), ())])
        if k in ("npm_pkg", "js_import"):
            return self._best(self._npm(val))
        if k == "py_import":
            # A repo module shadows a registry name, but a dotted registry path (pipecat.services.aws)
            # still counts: a vendored copy of a framework calls the same provider.
            local = val.split(".")[0] in local_modules
            return self._best([(vid, len(m), m) for m, vid in self.py_mods
                               if (val == m or val.startswith(m + ".")) and not (local and "." not in m)])
        if k == "env":
            return self._best([(vid, EXACT, val) for vid in self.env.get(val, ())])
        if k == "host":
            return self._best(self.host_matches(val))
        if k == "tf":
            if h.detector == "terraform-source" and val.startswith(LOCAL_TF_SOURCE):
                return {}
            c = []
            for t, vid in self.tf:
                if val == t:
                    c.append((vid, EXACT, t))
                elif t.endswith("_") and val.startswith(t):
                    c.append((vid, len(t), t))
                elif val.startswith(t + "_") or val.rsplit("/", 1)[-1] == t:
                    c.append((vid, len(t), t))
            return self._best(c)
        if k == "image":
            return self._best([(vid, len(s), s) for s, vid in self.images if s in val])
        if k == "action":
            return self._best([(vid, len(a), a) for a, vid in self.actions if val.startswith(a.lower())])
        return {}

    def resolve(self, matches: dict, h: Hit | None = None) -> tuple[list[str], bool]:
        """Pick winning vendor ids; return (ids, shared). Weak evidence counts as shared."""
        if not matches:
            return [], False
        if h is not None and self.weak(h, matches):
            return sorted(matches), True
        top = max(spec for spec, _ in matches.values())
        winners = sorted(vid for vid, (spec, _) in matches.items() if spec == top)
        if len(winners) == 1:
            return winners, False
        clouds = [w for w in winners if self.vendors[w]["category"] == "cloud"]
        if len(clouds) == 1:
            return clouds, False
        return winners, True

    def weak(self, h: Hit, matches: dict) -> bool:
        """Evidence that supports but cannot establish a vendor on its own: lockfile-only (often
        transitive) packages, anything in tests or examples, and container images of SaaS vendors
        (often self-hosted)."""
        if h.detector in ("python-lock", "npm-lock") or is_test_or_example(h.path):
            return True
        if h.kind == "env":
            m = _ENV_URL_RE.search(h.raw or h.match)
            if m and _is_local_host(m.group(1)):
                return True
        if h.kind == "host" and classify(h.path) == "dockerfile":
            return True   # build-time downloads, not runtime data flows
        if h.detector == "hostname (label key)":
            return True   # a Kubernetes label or annotation key, often for an in-cluster agent
        if h.kind == "image":
            return any(self.vendors[v]["category"] != "cloud" for v in matches)
        return False

    def points_elsewhere(self, h: Hit) -> bool:
        """An env var such as OPENAI_BASE_URL set to another vendor's host configures that vendor
        (an OpenAI-compatible endpoint), which the host itself detects."""
        m = _ENV_URL_RE.search(h.raw or h.match)
        if not m:
            return False
        others = {vid for vid, _s, _p in self.host_matches(m.group(1).lower())}
        return bool(others) and not others & self.env.get(h.value, set())

    def family(self, vid: str) -> str | None:
        """The cloud family a vendor belongs to (aws, gcp, azure), or None for independent SaaS."""
        for fam, cloud in self.cloud_for_family.items():
            if vid == cloud:
                return fam
        d = self.vendors[vid].get("detect", {}) or {}
        text = " ".join([vid] + list(d.get("hosts") or []) + list(d.get("terraform") or [])).lower()
        if "amazonaws.com" in text or vid.startswith("aws") or "aws_" in text:
            return "aws"
        if "googleapis.com" in text or vid.startswith("google") or vid.startswith("gcp"):
            return "gcp"
        if "azure" in text or "microsoft.com" in text or vid.startswith("azure"):
            return "azure"
        return None

    def region_hint(self, vid: str, host: str, pattern: str) -> str | None:
        hints = self.vendors[vid].get("detect", {}).get("region_hints") or {}
        best = None
        for suffix, geo in hints.items():
            s = suffix.lower()
            if (host == s or host.endswith("." + s)) and (best is None or len(s) > len(best[0])):
                best = (s, geo)
        if best:
            return best[1].upper()
        if "*" not in pattern:
            for label in pattern.split(".")[:-2]:
                if label in GEO_LABELS:
                    return GEO_LABELS[label]
        return None


def _ev(h: Hit) -> dict:
    return {"path": h.path, "line": h.line, "detector": h.detector, "kind": h.kind, "value": h.value,
            "match": h.match}


def _local_modules(files: list[tuple[str, str]], declared: set) -> set:
    """Top-level Python modules that live in the repo and are not declared dependencies."""
    mods = set()
    for rel, kind in files:
        if kind == "python":
            p = PurePosixPath(rel)
            mods.add(p.stem)
            mods.update(p.parts[:-1])
    return mods - declared


def _notebook_code(text: str) -> str | None:
    import json

    try:
        nb = json.loads(text)
    except ValueError:
        return None
    if not isinstance(nb, dict):
        return None
    out = []
    for cell in nb.get("cells", []) or []:
        if isinstance(cell, dict) and cell.get("cell_type") == "code":
            src = cell.get("source", "")
            out.append("".join(src) if isinstance(src, list) else str(src))
    return "\n".join(out)


PARALLEL_MIN_FILES = 1500


def _read_and_extract(item: tuple[str, Path, str]):
    """Read one file and extract its raw hits; None when it is skipped."""
    rel, path, kind = item
    text, reason = read_text_reason(path)
    if text is None:
        return reason
    if kind == "notebook":
        text = _notebook_code(text)
        if text is None:
            return "unreadable"
        kind = "python"
    capped, cut = cap_lines(text)
    return rel, kind, capped, extract(rel, kind, capped, raw=text), cut


def scan(root: str | Path, registry: Registry) -> dict:
    """Scan root and return a plain-dict detection result (no status, no facts)."""
    idx = _Index(registry)
    root_path = Path(root)

    # pass 0: read and extract every file (in parallel for large repositories; order is kept)
    walk_counts: dict = {}
    files = list(iter_files(root, walk_counts))
    if len(files) >= PARALLEL_MIN_FILES and (os.cpu_count() or 1) > 1:
        with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 1)) as pool:
            results = list(pool.map(_read_and_extract, files, chunksize=64))
    else:
        results = [_read_and_extract(f) for f in files]
    parsed = []           # (rel, kind, text, lines, hits)
    skipped = 0
    lines_truncated = 0
    truncated_files: list[str] = []
    skipped_by = {"ignored": walk_counts["ignored"], "binary": 0, "too_large": 0, "unreadable": 0}
    for res in results:
        if isinstance(res, str):
            skipped += 1
            skipped_by[res] += 1
            continue
        rel, kind, text, hits, cut = res
        if cut:
            lines_truncated += cut
            truncated_files.append(rel)
        parsed.append((rel, kind, text, lines_of(text), hits))
    declared_mods = {h.value.replace("-", "_") for _r, _k, _t, _l, hits in parsed for h in hits if h.kind == "py_pkg"}
    local_modules = _local_modules([(r, k) for r, k, _t, _l, _h in parsed], declared_mods)

    frameworks = _frameworks([h for _r, _k, _t, _l, hits in parsed for h in hits])
    routing = bool(frameworks)

    # pass 1: match hits
    matched = []          # (hit, [vids], shared)
    region_hits = []      # (hit, file kind)
    unrecognized: dict[tuple, dict] = {}
    host_regions = []     # (vid, hit, pattern)
    exposure_hits = []    # (vid, path, line, note, match, setting)
    mode_hits = []        # (vid, path, line, setting, note)
    ci_flag = None
    for rel, kind, text, lines, hits in parsed:
        hits = list(hits)
        # Cheap whole-file prefilters first: most files contain no marker and no exposure setting.
        markers = [mk for mk in idx.marker_names if mk in text] if kind in CODE_KINDS else []
        if markers:
            for i, line in enumerate(lines, 1):
                if is_comment(line, kind):
                    continue
                for marker in markers:
                    pos = _marker_pos(line, marker)
                    if pos >= 0:
                        hits.append(Hit("marker", marker, rel, i, snippet(line, pos), "code-marker"))
        if kind in PATTERN_KINDS:
            for pat, rx, _vid in idx.patterns:
                if not rx.search(text):
                    continue
                for i, line in enumerate(lines, 1):
                    m = rx.search(line)
                    if m and not is_any_comment(line, kind):
                        hits.append(Hit("pattern", pat, rel, i, snippet(line, m.start()), "code-pattern"))
        exposures = [e for e in _EXPOSURE_RES if e[1].search(text)] if (
            kind in CODE_KINDS or kind in INFRA_KINDS) else []
        if exposures:
            for i, line in enumerate(lines, 1):
                if is_comment(line, kind):
                    continue
                for vid, rx, note, setting in exposures:
                    m = rx.search(line)
                    if m:
                        exposure_hits.append((vid, rel, i, note, snippet(line, m.start()), setting))
        modes = [e for e in _RETENTION_MODE_RES if e[1].search(text)] if (
            kind in CODE_KINDS or kind in INFRA_KINDS or kind == "code") else []
        if modes:
            for i, line in enumerate(lines, 1):
                if is_any_comment(line, kind):
                    continue
                for vid, rx, setting, note in modes:
                    if rx.search(line):
                        mode_hits.append((vid, rel, i, setting, note))
        if kind == "gha" and ci_flag is None:
            for i, line in enumerate(lines, 1):
                if "grema-trace diff" in line:
                    ci_flag = f"{rel}:{i}"
                    break
        for h in hits:
            if h.kind == "region":
                region_hits.append((h, kind))
                continue
            if h.kind == "marker":
                m = {vid: (len(h.value) + 50, h.value) for mk, vid in idx.markers if mk == h.value}
            elif h.kind == "provider":
                ok = h.value in idx.providers and not (
                    h.detector == "model-prefix" and not routing) and not (
                    h.detector == "provider-key" and h.value in AMBIGUOUS_PROVIDER_KEYS)
                m = {vid: (EXACT, h.value) for vid in sorted(idx.providers[h.value])} if ok else {}
            elif h.kind == "pattern":
                m = {vid: (EXACT, pat) for pat, _rx, vid in idx.patterns if pat == h.value}
            elif h.kind == "env" and (h.value not in idx.env or not h.context or idx.points_elsewhere(h)):
                m = {}
            else:
                m = idx.match(h, local_modules)
            vids, shared = idx.resolve(m, h)
            if vids:
                matched.append((h, vids, shared))
                if h.kind == "host":
                    for vid in vids:
                        host_regions.append((vid, h, m[vid][1]))
                continue
            if h.kind in UNRECOGNIZED_KIND and (h.kind != "env" or h.context):
                if h.kind == "url_host" and idx.host_matches(h.value):
                    continue
                if h.kind == "env" and h.value in idx.env:
                    continue
                if h.kind == "py_import" and h.value.split(".")[0] in local_modules:
                    continue
                if _ai_looking(h.kind, h.value):
                    key = (UNRECOGNIZED_KIND[h.kind], h.value)
                    item = unrecognized.setdefault(key, {"kind": key[0], "value": key[1], "evidence": {}})
                    item["evidence"].setdefault((h.path, h.line), _ev(h))

    # pass 2: decide which vendors are detected
    detected = {vid for _h, vids, shared in matched if not shared for vid in vids}
    evidence: dict[str, dict] = defaultdict(dict)
    line_vendors: dict[tuple, set] = defaultdict(set)
    ambiguous: dict[tuple, dict] = {}
    for h, vids, shared in matched:
        targets = [v for v in vids if v in detected] if shared else vids
        if not targets:
            key = ("ambiguous", h.value)
            item = ambiguous.setdefault(key, {"kind": "ambiguous", "value": h.value, "candidates": vids,
                                              "evidence": {}})
            item["evidence"].setdefault((h.path, h.line), _ev(h))
            continue
        for vid in targets:
            evidence[vid].setdefault((h.path, h.line, h.detector), _ev(h))
            line_vendors[(h.path, h.line)].add(vid)

    # Unmatched env var names that name an already-detected vendor (VITE_POSTHOG_KEY when PostHog is
    # detected) are supporting evidence for that vendor, not a new unknown service.
    tokens = {vid: {p for p in vid.split("-") if len(p) >= 4 and p not in GENERIC_ID_PARTS} for vid in detected}
    for key in sorted(k for k in unrecognized if k[0] == "env"):
        value = key[1].lower().replace("_", "-")
        owners = [vid for vid in sorted(detected) if any(t in value for t in tokens[vid])]
        if len(owners) == 1:
            for (path, line), e in unrecognized.pop(key)["evidence"].items():
                evidence[owners[0]].setdefault((path, line, e["detector"]),
                                                {**e, "detector": e["detector"] + " (name)"})

    regions: dict[str, dict] = defaultdict(dict)
    for vid, h, pattern in host_regions:
        geo = idx.region_hint(vid, h.value, pattern) if vid in evidence else None
        if geo:
            regions[vid].setdefault((geo, h.value, h.path, h.line), {
                "region": h.value, "geo": geo, "source": "hostname", "path": h.path, "line": h.line})

    # Regions: same-line vendor of a compatible cloud family first; then a cloud vendor that is already
    # detected by other evidence (infrastructure files only). A region string never creates a vendor.
    unattributed: dict[tuple, dict] = {}
    for h, kind in region_hits:
        vids = line_vendors.get((h.path, h.line), set())
        noncloud = {v for v in vids if idx.vendors[v]["category"] != "cloud"
                    and idx.family(v) in (None, h.family)}
        cloud = idx.cloud_for_family.get(h.family)
        if noncloud:
            targets, source = noncloud, "same-line"
        elif cloud and cloud in vids:
            targets, source = {cloud}, "same-line"
        elif cloud and cloud in evidence and kind in INFRA_KINDS and not vids:
            targets, source = {cloud}, "infra"
        else:
            unattributed.setdefault((h.path, h.line, h.value), {
                "region": h.value, "geo": h.geo, "family": h.family, "path": h.path, "line": h.line,
                "match": h.match})
            continue
        for vid in targets:
            regions[vid].setdefault((h.geo, h.value, h.path, h.line), {
                "region": h.value, "geo": h.geo, "source": source, "path": h.path, "line": h.line})
            if not any(k[0] == h.path and k[1] == h.line for k in evidence[vid]):
                evidence[vid].setdefault((h.path, h.line, "region"), _ev(h))

    vendors = []
    for vid in sorted(evidence):
        v = idx.vendors[vid]
        vendors.append({
            "id": vid,
            "name": v["name"],
            "category": v["category"],
            "evidence": [evidence[vid][k] for k in sorted(evidence[vid])],
            "regions": [regions[vid][k] for k in sorted(regions[vid], key=lambda k: (k[2], k[3], k[1], k[0]))],
            "exposure": [{"path": p, "line": ln, "note": note, "match": mt, "setting": st}
                         for ev, p, ln, note, mt, st in sorted(exposure_hits, key=lambda x: (x[1], x[2], x[3]))
                         if ev == vid],
            "retention_modes": [{"path": p, "line": ln, "setting": st, "note": note}
                                for mv, p, ln, st, note in sorted(mode_hits, key=lambda x: (x[1], x[2], x[3]))
                                if mv == vid and not is_test_or_example(p)],
        })
    unrec = []
    for k in sorted(list(unrecognized) + list(ambiguous)):
        item = unrecognized.get(k) or ambiguous[k]
        out = {"kind": item["kind"], "value": item["value"],
               "evidence": [item["evidence"][e] for e in sorted(item["evidence"])]}
        if "candidates" in item:
            out["candidates"] = item["candidates"]
        unrec.append(out)
    return {
        "vendors": vendors,
        "frameworks": frameworks,
        "unrecognized": unrec,
        "unattributed_regions": [unattributed[k] for k in sorted(unattributed)],
        "stats": {"files_scanned": len(parsed), "files_skipped": skipped, "ci_grema_trace": ci_flag,
                  "lines_truncated": lines_truncated, "files_with_truncated_lines": truncated_files,
                  "max_line_chars": MAX_LINE_CHARS, "skipped": skipped_by,
                  "skipped_dirs": sorted(walk_counts["skipped_dirs"]),
                  "ignore_patterns": ignore_patterns(root),
                  "ignore_file": (root_path / ".grematraceignore").is_file()},
    }


# Libraries and hosted gateways that route requests to a provider chosen by configuration. They are
# reported so a reader knows the vendor list may be incomplete: only providers named in code or
# config can be detected. (id, name, kind, test on a hit)
_OPENAI_BASE_ENV = re.compile(r"OPENAI_(?:API_)?BASE(?:_URL)?$|OPENAI_COMPATIBLE_\w+")
FRAMEWORKS = [
    ("litellm", "LiteLLM", "framework",
     lambda h: (h.kind in ("py_pkg", "py_import") and h.value.split(".")[0] in ("litellm",))
     or (h.kind == "image" and "berriai/litellm" in h.value)
     or (h.kind == "env" and h.context and h.value in ("LITELLM_MASTER_KEY", "LITELLM_API_KEY"))),
    ("langchain", "LangChain", "framework",
     lambda h: (h.kind == "py_pkg" and h.value.startswith("langchain"))
     or (h.kind == "py_import" and h.value.startswith("langchain"))
     or (h.kind in ("npm_pkg", "js_import") and (h.value == "langchain" or h.value.startswith("@langchain/")))),
    ("llamaindex", "LlamaIndex", "framework",
     lambda h: (h.kind == "py_pkg" and h.value.startswith("llama-index"))
     or (h.kind == "py_import" and h.value.startswith("llama_index"))
     or (h.kind in ("npm_pkg", "js_import") and h.value == "llamaindex")),
    ("vercel-ai-sdk", "Vercel AI SDK", "framework",
     lambda h: h.kind in ("npm_pkg", "js_import") and h.value == "ai"),
    ("pipecat", "Pipecat", "framework",
     lambda h: (h.kind == "py_pkg" and h.value == "pipecat-ai") or (h.kind == "py_import" and h.value.startswith(
         "pipecat.services"))),
    ("vercel-ai-gateway", "Vercel AI Gateway", "gateway",
     lambda h: (h.kind in ("npm_pkg", "js_import") and h.value == "@ai-sdk/gateway")
     or (h.kind in ("host", "url_host") and h.value == "ai-gateway.vercel.sh")
     or (h.kind == "env" and h.context and h.value == "AI_GATEWAY_API_KEY")),
    ("openrouter", "OpenRouter", "gateway",
     lambda h: (h.kind in ("npm_pkg", "js_import") and h.value == "@openrouter/ai-sdk-provider")
     or (h.kind in ("host", "url_host") and h.value == "openrouter.ai")
     or (h.kind == "env" and h.context and h.value == "OPENROUTER_API_KEY")),
    ("openai-compatible", "OpenAI-compatible endpoint", "endpoint",
     lambda h: h.kind == "env" and h.context and bool(_OPENAI_BASE_ENV.match(h.value))
     and "api.openai.com" not in (h.raw or h.match)),
]
FRAMEWORK_ID_NOTES = {
    "litellm": "Open-source, self-hosted software: it sends data to whichever providers are configured at "
               "runtime, not to LiteLLM itself, so it has no vendor terms of its own. Providers named in code "
               "or config are listed as vendors; one set only in a deployment's settings will not appear.",
}
FRAMEWORK_NOTES = {
    "framework": "Routes model calls to whichever provider is configured, often chosen at deploy time or at "
                 "runtime. Providers named in code or config are listed as vendors; a provider set only in "
                 "a deployment's settings will not appear.",
    "gateway": "Hosted gateway: prompts pass through it to a provider chosen at runtime, and that "
               "provider's terms also apply. Listed as a vendor only if the registry has an entry for it.",
    "endpoint": "The OpenAI client's base URL is configurable, so requests can go to any OpenAI-compatible "
                "provider chosen at deploy time. A provider host found in code or config is listed as a vendor.",
}
AMBIGUOUS_PROVIDER_KEYS = {"azure", "google", "vertex"}   # also sign-in providers


def _frameworks(hits: list[Hit]) -> list[dict]:
    out = []
    for fid, name, kind, test in FRAMEWORKS:
        ev = [h for h in hits if test(h) and h.detector not in ("python-lock", "npm-lock")
              and not is_test_or_example(h.path)]
        if ev:
            ev.sort(key=lambda h: (h.path, h.line))
            note = FRAMEWORK_ID_NOTES.get(fid, FRAMEWORK_NOTES[kind])
            out.append({"id": fid, "name": name, "kind": kind, "note": note,
                        "evidence": [_ev(h) for h in ev[:3]],
                        "evidence_count": len(ev)})
    return out


def _marker_pos(line: str, marker: str) -> int:
    """Literal markers that carry their own quote or bracket match as-is; bare ones must be quoted."""
    if any(c in marker for c in "'\"(<"):
        return line.find(marker)
    for q in ("'", '"'):
        pos = line.find(f"{q}{marker}{q}")
        if pos >= 0:
            return pos
    return -1
