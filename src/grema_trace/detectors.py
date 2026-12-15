"""Per-file detectors. Each returns raw hits; matching to vendors happens in engine.py.

Detectors are regular-expression based on purpose: fast, deterministic and easy to
audit. They will miss unusual code shapes; see README "What it does not do".
"""

from __future__ import annotations

import bisect
import functools
import json
import re
from dataclasses import dataclass

from grema_trace.regions import find_regions

SNIPPET_MAX = 100
# Only the first MAX_LINE_CHARS characters of a line are examined; longer lines (minified bundles, embedded
# data) are truncated and counted in the scan scope, so a crafted file cannot make matching slow.
MAX_LINE_CHARS = 4096


@dataclass(frozen=True)
class Hit:
    kind: str          # py_pkg npm_pkg py_import js_import env host url_host tf image action region
    value: str
    path: str
    line: int
    match: str
    detector: str
    context: bool = True   # env: True when seen in an env-var position, not just as a bare token
    geo: str = ""          # region hits only
    family: str = ""       # region hits only
    raw: str = ""          # env hits only: the unredacted line (capped), for matching; never written out


# ---- helpers ----------------------------------------------------------------

def norm_py(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


# ---- redaction ---------------------------------------------------------------
# Excerpts appear only with --show-snippets. Redaction is deliberately aggressive: hiding a harmless value
# costs little, showing a secret is the second-worst thing this tool can do. Every pattern is linear
# (anchored by a lookbehind or bounded) because lines come from untrusted repositories.

R = "[redacted]"
_PEM_RE = re.compile(r"-----BEGIN[ A-Z0-9]{0,64}-----.*?(?:-----END[ A-Z0-9]{0,64}-----|$)")
_URL_USERINFO_RE = re.compile(r"""((?<![A-Za-z0-9+.-])[A-Za-z][A-Za-z0-9+.-]{0,31}://)[^/\s"'`?#]{0,512}@""")
_AUTH_SCHEME_RE = re.compile(r"(?i)\b(Basic|Bearer|Token|Digest|Negotiate|NTLM|Bot)\s+[A-Za-z0-9._~+/=:-]{4,}")
_SECRET_WORD = (r"(?:key|token|secret|passw|passphrase|pwd|pass\b|pass_|\bpw\b|credential|auth|sig\b|signature|"
                r"private|dsn|cookie|session)")
_QUERY_SECRET_RE = re.compile(
    r"(?i)([?&;][A-Za-z0-9_.-]{0,40}" + _SECRET_WORD + r"[A-Za-z0-9_.-]{0,40}=|[?&;](?:code|x-amz-[a-z-]{1,20})=)"
    r"[^&\s\"'#;]+")
# A command-line flag, then its value: --api-key X, --token=X, "--datadog-api", "X", curl -u user:pw. The
# lookbehind lets a match start only at a flag's first dash; the callback keeps flags whose name is harmless.
_CLI_FLAG_RE = re.compile(
    r"""(?<![\w-])(--?[A-Za-z][\w.-]{0,120})(\s*=\s*|["']?\s*,\s*["']|\s+)(?!-)([^\s"',\]]{1,512})""")
_CLI_SECRET_NAME_RE = re.compile(r"(?i)api|key|token|secret|pass|pwd|auth|cred|^--?u$|^--user$")
# The first secret-looking word on a line (a key name), then the rest of that identifier and a closing quote.
_SECRET_WORD_RE = re.compile(r"(?i)" + _SECRET_WORD)
_IDENT_REST_RE = re.compile(r"""[A-Za-z0-9_.-]{0,80}["']?""")
_WORD_RE = re.compile(r"""(?<![^\s"'`,:;=(){}<>|])[^\s"'`,:;=(){}<>|]+""")
_TOKEN_RES = [
    re.compile(r"(?<![\w-])eyJ[\w-]{4,}\.[\w-]{4,}(?:\.[\w-]*)?"),                     # JWT
    re.compile(r"(?<![A-Za-z0-9])(?:AKIA|ASIA|AGPA|AIDA|AROA|ANPA|ANVA|AIPA)[A-Z0-9]{12,}"),  # AWS key id
    re.compile(r"(?<![A-Za-z0-9])(?:gh[pousr]_|github_pat_|glpat-|xox[abposr]-|xapp-|hf_|npm_|whsec_|"
               r"(?:sk|pk|rk)_(?:live|test)_)[\w-]{8,}"),
    re.compile(r"(?<![A-Za-z0-9])AIza[\w-]{30,}"),                                       # Google API key
    re.compile(r"(?<![A-Za-z0-9])SG\.[\w-]{16,}\.[\w-]{16,}"),                            # SendGrid
    re.compile(r"(?<![A-Za-z0-9])(?:sk|pk|rk|lf|phc|phx|dg|gsk|ghp|gho|xai)[-_][A-Za-z0-9_-]{8,}"),
    re.compile(r"(?<![A-Za-z0-9_-])[A-Za-z0-9_-]{32,}"),                                  # long opaque runs
]
_RUN_RE = re.compile(r"(?<![A-Za-z0-9+/=_-])[A-Za-z0-9+/=_-]{20,}")


def _looks_random(s: str) -> bool:
    """Mixed-case-and-digit runs, padded base64, or base64 with '+': likely keys, not words or paths."""
    if s.endswith("=") and len(s.rstrip("=")) >= 16:
        return True
    if "+" in s and not s.startswith("+"):
        return True
    return any(c.isupper() for c in s) and any(c.islower() for c in s) and any(c.isdigit() for c in s)


@functools.lru_cache(maxsize=4096)
def redact(text: str) -> str:
    """Remove anything that looks like a secret from one line of text. Over-redaction is accepted."""
    if "-----BEGIN" in text:
        text = _PEM_RE.sub("[redacted PEM]", text)
    text = _URL_USERINFO_RE.sub(lambda m: m.group(1) + R + "@", text)
    text = _AUTH_SCHEME_RE.sub(lambda m: m.group(1) + " " + R, text)
    text = _QUERY_SECRET_RE.sub(lambda m: m.group(1) + R, text)
    text = _CLI_FLAG_RE.sub(
        lambda m: m.group(1) + m.group(2) + R if _CLI_SECRET_NAME_RE.search(m.group(1)) else m.group(0), text)
    km = _SECRET_WORD_RE.search(text)
    if km:
        km = _IDENT_REST_RE.match(text, km.end())
        # Everything after a secret-looking key name is treated as a value. Quote pairing cannot be trusted
        # (escaped or unbalanced quotes), so every word in the rest of the line is redacted.
        head, tail = text[: km.end()], text[km.end():]
        tail = _WORD_RE.sub(R, tail)
        text = head + tail
    for rx in _TOKEN_RES:
        text = rx.sub(R, text)
    text = _RUN_RE.sub(lambda m: R if _looks_random(m.group(0)) else m.group(0), text)
    return text


def snippet(line: str, start: int = 0) -> str:
    """A redacted, truncated excerpt of a line. Redaction runs before truncation."""
    raw = line.strip()
    lead = len(line) - len(line.lstrip())
    start = max(0, start - lead)
    s = redact(raw)
    if len(s) != len(raw):
        start = min(start, len(s))
    if len(s) > SNIPPET_MAX:
        begin = max(0, min(start - 20, len(s) - SNIPPET_MAX))
        s = s[begin:begin + SNIPPET_MAX - 3] + "..."
    return s


def lines_of(text: str) -> list[str]:
    return _lines(text)


def cap_lines(text: str) -> tuple[str, int]:
    """The text with every line cut to MAX_LINE_CHARS characters, and how many lines were cut."""
    lines = _lines(text)
    cut = sum(1 for ln in lines if len(ln) > MAX_LINE_CHARS)
    if not cut:
        return "\n".join(lines), 0
    return "\n".join(ln[:MAX_LINE_CHARS] for ln in lines), cut


def _lines(text: str) -> list[str]:
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


# ---- Python dependencies ------------------------------------------------------

_REQ_RE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*(?:[<>=!~;@ ,(]|$)")


def _req_name(spec: str) -> str | None:
    if spec.startswith(("-", "#")) or "://" in spec:
        return None
    m = _REQ_RE.match(spec)
    return norm_py(m.group(1)) if m else None


def _py_req(path, lines):
    out = []
    for i, line in enumerate(lines, 1):
        name = _req_name(line.split("#", 1)[0].strip())
        if name:
            out.append(Hit("py_pkg", name, path, i, snippet(line), "python-deps"))
    return out


_SECTION_RE = re.compile(r"^\s*\[\[?([^\]]+)\]\]?\s*$")
_KEY_RE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*=")
_QUOTED_RE = re.compile(r"""["']([^"']+)["']""")


def _pyproject(path, lines):
    """PEP 621, PEP 735 groups, uv/pdm dev deps, Poetry and Pipfile tables, setup.cfg."""
    out = []
    section = ""
    in_array = False
    in_cfg_requires = False
    for i, line in enumerate(lines, 1):
        code = line.split("#", 1)[0]
        sm = _SECTION_RE.match(code)
        if sm:
            section, in_array, in_cfg_requires = sm.group(1).strip().strip('"'), False, False
            continue
        key_m = _KEY_RE.match(code)
        array_section = (
            section == "project" and key_m and key_m.group(1) == "dependencies"
        ) or section in ("project.optional-dependencies", "dependency-groups") or (
            section in ("tool.uv", "tool.pdm") and key_m and key_m.group(1) == "dev-dependencies"
        ) or section.startswith("tool.pdm.dev-dependencies")
        table_section = (
            section.startswith("tool.poetry") and section.endswith("dependencies")
        ) or section in ("packages", "dev-packages")
        if in_cfg_requires:
            if code.strip() and code[:1] in (" ", "\t"):
                name = _req_name(code.strip())
                if name:
                    out.append(Hit("py_pkg", name, path, i, snippet(line), "python-deps"))
                continue
            in_cfg_requires = False
        if section == "options" and key_m and key_m.group(1) == "install_requires":
            in_cfg_requires = True
            continue
        if key_m and array_section and "[" in code.split("=", 1)[1]:
            in_array = True
            code = code.split("=", 1)[1]
        if in_array:
            for q in _QUOTED_RE.findall(code):
                name = _req_name(q.strip())
                if name:
                    out.append(Hit("py_pkg", name, path, i, snippet(line), "python-deps"))
            if "]" in _QUOTED_RE.sub("", code):
                in_array = False
            continue
        if table_section and key_m and key_m.group(1).lower() != "python":
            out.append(Hit("py_pkg", norm_py(key_m.group(1)), path, i, snippet(line), "python-deps"))
    return out


_LOCK_NAME_RE = re.compile(r'^name\s*=\s*"([^"]+)"')


def _py_lock(path, lines, text):
    out = []
    if path.endswith("Pipfile.lock"):
        try:
            data = json.loads(text)
        except ValueError:
            return []
        if not isinstance(data, dict):
            return []
        names = sorted({n for sec in ("default", "develop") for n in (data.get(sec) or {})
                        if isinstance(data.get(sec), dict)})
        for n in names:
            out.append(Hit("py_pkg", norm_py(n), path, _line_of(lines, f'"{n}"'), f'"{n}"', "python-lock"))
        return out
    for i, line in enumerate(lines, 1):
        m = _LOCK_NAME_RE.match(line)
        if m:
            out.append(Hit("py_pkg", norm_py(m.group(1)), path, i, snippet(line), "python-lock"))
    return out


def _line_of(lines, needle) -> int:
    for i, line in enumerate(lines, 1):
        if needle in line:
            return i
    return 1


# ---- npm ---------------------------------------------------------------------

def _npm_manifest(path, lines, text):
    try:
        data = json.loads(text)
    except ValueError:
        return []
    if not isinstance(data, dict):
        return []
    out = []
    for section in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        deps = data.get(section)
        if not isinstance(deps, dict):
            continue
        for name in deps:
            ln = _line_of(lines, f'"{name}"')
            out.append(Hit("npm_pkg", name, path, ln, snippet(lines[ln - 1]), "npm-deps"))
    return out


_PKGLOCK_RE = re.compile(r'node_modules/((?:@[^/"]+/)?[^/"]+)"\s*:')
_YARN_RE = re.compile(r'^"?((?:@[^@/\s"]+/)?[^@/\s"]+)@')
_PNPM_RE = re.compile(r"""^\s{2,4}['"]?/?((?:@[^/\s'"]+/)?[^@/\s'"]+)[@/]\d""")
_BUN_RE = re.compile(r'^\s+"((?:@[^/"\s]+/)?[^"@/\s]+)":\s*\["')


def _npm_lock(path, lines):
    name = path.rsplit("/", 1)[-1]
    rx = {"yarn.lock": _YARN_RE, "pnpm-lock.yaml": _PNPM_RE, "bun.lock": _BUN_RE}.get(name, _PKGLOCK_RE)
    out, seen = [], set()
    for i, line in enumerate(lines, 1):
        for m in rx.finditer(line) if rx is _PKGLOCK_RE else [rx.match(line)]:
            if m and m.group(1) not in seen:
                seen.add(m.group(1))
                out.append(Hit("npm_pkg", m.group(1), path, i, snippet(line), "npm-lock"))
    return out


# ---- code imports ------------------------------------------------------------

_PY_IMPORT_RE = re.compile(r"^\s*import\s+([A-Za-z_][\w.]*(?:\s+as\s+\w+)?(?:\s*,\s*[A-Za-z_][\w.]*(?:\s+as\s+\w+)?)*)")
_PY_FROM_RE = re.compile(r"^\s*from\s+([A-Za-z_][\w.]*)\s+import\s+\(?\s*([\w\s,]*)")


_PY_DYNAMIC_IMPORT_RE = re.compile(r"""(?:\bimport_module|\b__import__)\(\s*["']([A-Za-z_][\w.]*)["']""")
_SETTINGS_CLASS_RE = re.compile(r"^(\s*)class\s+\w+\s*\(([^)]*\bBaseSettings\b[^)]*)\)\s*:")
_SETTINGS_FIELD_RE = re.compile(r"^\s*([a-z_][a-z0-9_]*)\s*:\s*[^=\s]")
_ENV_PREFIX_RE = re.compile(r"""\benv_prefix\s*[=:]\s*["']([^"']*)["']""")


def _py_settings(path, lines):
    """pydantic BaseSettings fields read the env var named after the field (plus env_prefix)."""
    out = []
    i = 0
    while i < len(lines):
        m = _SETTINGS_CLASS_RE.match(lines[i])
        i += 1
        if not m:
            continue
        indent = len(m.group(1))
        body = []
        while i < len(lines) and (not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) > indent):
            body.append((i + 1, lines[i]))
            i += 1
        prefix = next((pm.group(1) for _n, ln in body for pm in [_ENV_PREFIX_RE.search(ln)] if pm), "")
        field_indent = min((len(ln) - len(ln.lstrip()) for _n, ln in body if ln.strip()), default=0)
        in_doc = False
        for n, ln in body:
            quotes = ln.count('"""') + ln.count("'''")
            if in_doc or quotes:
                in_doc = in_doc != (quotes % 2 == 1)
                continue
            fm = _SETTINGS_FIELD_RE.match(ln)
            if fm and len(ln) - len(ln.lstrip()) == field_indent and fm.group(1) != "model_config":
                out.append(Hit("env", (prefix + fm.group(1)).upper(), path, n, snippet(ln), "code-env (settings)"))
    return out


def _py_imports(path, lines):
    out = []
    for i, line in enumerate(lines, 1):
        m = _PY_FROM_RE.match(line)
        mods = []
        if m:
            mods.append(m.group(1))
            for name in m.group(2).split(","):
                parts = name.split()
                if parts and parts[0].isidentifier():
                    mods.append(f"{m.group(1)}.{parts[0]}")
        m2 = _PY_IMPORT_RE.match(line)
        if m2:
            mods += [p.strip().split()[0] for p in m2.group(1).split(",")]
        if "import" in line:
            mods += _PY_DYNAMIC_IMPORT_RE.findall(line)
        for mod in mods:
            out.append(Hit("py_import", mod, path, i, snippet(line), "python-import"))
    return out


_JS_IMPORT_RES = [
    re.compile(r"""\bfrom\s*['"]([^'"]+)['"]"""),
    re.compile(r"""^\s*import\s*['"]([^'"]+)['"]"""),
    re.compile(r"""\brequire\(\s*['"]([^'"]+)['"]\s*\)"""),
    re.compile(r"""\bimport\(\s*['"]([^'"]+)['"]\s*\)"""),
]


def js_package(spec: str) -> str | None:
    if spec.startswith((".", "/", "~", "#")) or ":" in spec:
        return None
    parts = spec.split("/")
    if spec.startswith("@"):
        return "/".join(parts[:2]) if len(parts) >= 2 else None
    return parts[0] or None


def _js_imports(path, lines):
    out = []
    for i, line in enumerate(lines, 1):
        if "import" not in line and "require" not in line and "from" not in line:
            continue
        found = []
        for rx in _JS_IMPORT_RES:
            for m in rx.finditer(line):
                pkg = js_package(m.group(1))
                if pkg and pkg not in found:
                    found.append(pkg)
        for pkg in found:
            out.append(Hit("js_import", pkg, path, i, snippet(line), "js-import"))
    return out


# ---- env vars ----------------------------------------------------------------

_ENV_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_])([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)(?![A-Za-z0-9_])")
_N = r"([A-Z][A-Z0-9_]*[A-Z0-9])"
_ENV_CONTEXT = {
    "python": [
        rf"""os\.environ\[\s*['"]{_N}['"]""",
        rf"""(?:getenv|environ\.get|environ\.setdefault)\(\s*['"]{_N}['"]""",
        rf"""\b(?:env|alias|validation_alias)\s*=\s*['"]{_N}['"]""",
    ],
    "js": [rf"process\.env\.{_N}\b", rf"""process\.env\[\s*['"]{_N}['"]""", rf"import\.meta\.env\.{_N}\b"],
    "dotenv": [rf"^\s*(?:export\s+)?{_N}\s*="],
    "yaml": [
        rf"""^\s*-?\s*name:\s*['"]?{_N}['"]?\s*$""",
        rf"""^\s*-\s*['"]?{_N}=""",
        rf"""^\s*['"]?{_N}['"]?\s*:""",
        rf"\$\{{\{{?\s*(?:secrets|vars|env)\.{_N}",
        rf"\$\{{{_N}",
    ],
    "dockerfile": [rf"^\s*(?:ENV|ARG)\s+{_N}"],
    "terraform": [rf"""name\s*=\s*"{_N}\"""", rf"^\s*{_N}\s*=", rf"""^\s*"{_N}"\s*[=:]"""],
    "config": [rf"\$\{{?{_N}"],
}
# Every env name the patterns above can capture has two or more upper-case characters in a row.
_ENV_PRE_RE = re.compile(r"[A-Z][A-Z0-9_]*[A-Z0-9]")
_ENV_CONTEXT["gha"] = _ENV_CONTEXT["yaml"]
_ENV_CONTEXT["code"] = _ENV_CONTEXT["config"]
_ENV_CONTEXT_RE = {k: [re.compile(p) for p in v] for k, v in _ENV_CONTEXT.items()}
_ENV_DETECTOR = {
    "python": "code-env", "js": "code-env", "code": "code-env", "dotenv": "env-file",
    "gha": "ci-env", "dockerfile": "dockerfile-env", "terraform": "terraform-env",
}


def _env(path, kind, lines):
    out = []
    det = _ENV_DETECTOR.get(kind, "config-env")
    rxs = _ENV_CONTEXT_RE.get(kind, [])
    candidates_at = lines_matching(_ENV_PRE_RE, lines)
    for i, line in enumerate(lines, 1):
        if i not in candidates_at or is_comment(line, kind):
            continue
        ctx = {m.group(1) for rx in rxs for m in rx.finditer(line)}
        seen = set()
        for m in _ENV_TOKEN_RE.finditer(line):
            name = m.group(1)
            if name in seen:
                continue
            seen.add(name)
            out.append(Hit("env", name, path, i, snippet(line, m.start()), det, context=name in ctx,
                           raw=line[:512]))
        for name in sorted(ctx - seen):
            out.append(Hit("env", name, path, i, snippet(line), det, context=True, raw=line[:512]))
    return out


# ---- hosts -------------------------------------------------------------------

_HOST_RE = re.compile(
    r"(?<![A-Za-z0-9_.\-/])((?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,24})(?![A-Za-z0-9_-])"
)
# The scheme is anchored by a lookbehind and bounded, so a long alphanumeric run before "://" is not
# rescanned from every position (that was quadratic).
_HOST_IN_URL_RE = re.compile(
    r"(?<![A-Za-z0-9+.-])[A-Za-z][A-Za-z0-9+.-]{0,31}://(?:[^@/\s\"'`]{0,256}@)?([A-Za-z0-9.-]{1,253})")


# Generic top-level domains seen on service hosts; any two-letter label is also accepted (country codes).
_TLDS = {"com", "net", "org", "dev", "app", "cloud", "xyz", "info", "biz", "gov", "edu", "tech", "site",
         "network", "services", "online", "systems", "digital", "global", "health", "care", "inc", "pro", "sh",
         "aws", "studio"}
_HOST_PRE_RE = re.compile(
    r"://|[A-Za-z0-9-]\.(?:[A-Za-z]{2}|" + "|".join(sorted(_TLDS)) + r")(?![A-Za-z0-9_-])", re.IGNORECASE)
_LABEL_KEY_RE = re.compile(r"""/[\w.-]+["']?\s*:(?:\s|$)""")
_COMMENT_RE = re.compile(r"^\s*(#|//|/\*|\*|<!--)")


def is_any_comment(line: str, kind: str) -> bool:
    """Full-line comments, also in YAML, config, env files (#) and SQL (--)."""
    if is_comment(line, kind):
        return True
    t = line.lstrip()
    return (kind in ("yaml", "gha", "config", "dotenv") and t.startswith("#")) or (kind == "sql" and t.startswith("--"))


def is_comment(line: str, kind: str) -> bool:
    """Full-line comments in code. Trailing comments are not detected."""
    return kind in ("python", "js", "code", "terraform") and bool(_COMMENT_RE.match(line))


def lines_matching(rx: re.Pattern, lines: list[str]) -> set[int]:
    """Line numbers where rx matches, from one pass over the whole file instead of one call per line.
    rx must not match across a newline."""
    text = "\n".join(lines)
    starts = [0]
    for line in lines[:-1]:
        starts.append(starts[-1] + len(line) + 1)
    return {bisect.bisect_right(starts, m.start()) for m in rx.finditer(text)}


def _hosts(path, lines, kind=""):
    out = []
    candidates_at = lines_matching(_HOST_PRE_RE, lines)
    for i, line in enumerate(lines, 1):
        if i not in candidates_at or is_comment(line, kind):
            continue
        seen = set()
        for m in _HOST_IN_URL_RE.finditer(line):
            h = m.group(1).lower().strip(".")
            if "." in h and ("url_host", h) not in seen:
                seen.add(("url_host", h))
                out.append(Hit("url_host", h, path, i, snippet(line, m.start()), "url"))
        # also catch hostnames that follow "@" or "//" inside URLs
        candidates = list(_HOST_RE.finditer(line)) + [
            m for m in re.finditer(r"(?<=[@/])((?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,24})(?![A-Za-z0-9_-])", line)
        ]
        for m in candidates:
            h = m.group(1).lower()
            if h.rsplit(".", 1)[-1] not in _TLDS and len(h.rsplit(".", 1)[-1]) != 2:
                continue   # obj.attr access, file.ext, not a hostname
            label_key = kind in ("yaml", "gha") and _LABEL_KEY_RE.match(line, m.end())
            if ("host", h) not in seen:
                seen.add(("host", h))
                out.append(Hit("host", h, path, i, snippet(line, m.start()),
                               "hostname (label key)" if label_key else "hostname"))
    return out


# ---- infrastructure ----------------------------------------------------------

_TF_RES = [
    (re.compile(r'^\s*provider\s+"([\w-]+)"'), "terraform-provider"),
    (re.compile(r'^\s*resource\s+"([\w-]+)"'), "terraform-resource"),
    (re.compile(r'^\s*data\s+"([\w-]+)"'), "terraform-data"),
    (re.compile(r'^\s*source\s*=\s*"([\w./:-]+)"'), "terraform-source"),
    (re.compile(r'^\s*([\w-]+)\s*=\s*\{\s*source\s*='), "terraform-provider"),
]


def _terraform(path, lines):
    out = []
    for i, line in enumerate(lines, 1):
        for rx, det in _TF_RES:
            m = rx.match(line)
            if m:
                out.append(Hit("tf", m.group(1), path, i, snippet(line), det))
        m = re.search(r'\bsource\s*=\s*"([\w./:-]+)"', line)
        if m and not line.lstrip().startswith("source"):
            out.append(Hit("tf", m.group(1), path, i, snippet(line), "terraform-source"))
    return out


_IMAGE_RES = [
    re.compile(r"""^\s*-?\s*image:\s*['"]?([^\s'"#]+)"""),
    re.compile(r"""^\s*repository:\s*['"]?([^\s'"#]+)"""),
    re.compile(r"""^\s*image\s*=\s*"([^"]+)\""""),
]
_FROM_RE = re.compile(r"^\s*FROM\s+(?:--\S+\s+)*(\S+)", re.IGNORECASE)
_USES_RE = re.compile(r"""^\s*-?\s*uses:\s*['"]?([^\s'"@#]+)""")


def _images(path, kind, lines):
    out = []
    for i, line in enumerate(lines, 1):
        rxs = [_FROM_RE] if kind == "dockerfile" else _IMAGE_RES
        for rx in rxs:
            m = rx.match(line)
            if m and (kind == "dockerfile" or "/" in m.group(1) or ":" in m.group(1)):
                out.append(Hit("image", m.group(1), path, i, snippet(line), "container-image"))
                break
    return out


def _actions(path, lines):
    out = []
    for i, line in enumerate(lines, 1):
        m = _USES_RE.match(line)
        if m and not m.group(1).startswith(("./", "docker://")):
            out.append(Hit("action", m.group(1).lower(), path, i, snippet(line), "ci-action"))
    return out


_REGION_PRE_RE = re.compile(r"(?i)-(?:north|south|east|west|central)|location")


def _regions(path, lines):
    out = []
    candidates_at = lines_matching(_REGION_PRE_RE, lines)
    for i, line in enumerate(lines, 1):
        if i not in candidates_at:
            continue
        seen = set()
        for r in find_regions(line, ""):
            if r.region not in seen:
                seen.add(r.region)
                out.append(Hit("region", r.region, path, i, snippet(line, line.find(r.region)), "region",
                               geo=r.geo, family=r.family))
    return out


# ---- provider names (framework-mediated calls) ---------------------------------
# Multi-provider frameworks (LiteLLM, LangChain, the Vercel AI SDK, gateways) name the provider in a
# string rather than an import. The engine keeps only values that a registry vendor lists under
# `providers` in detect-extras.yaml.

# Enums named for sign-in providers (OAuthProvider, AuthProvider) list "azure" or "google" as identity
# providers, not model providers.
_PY_ENUM_RE = re.compile(r"^(\s*)class\s+(?!\w*(?:[Aa]uth|[Ll]ogin|SSO|Sso|[Ii]dentity))\w*Provider\w*\b[^:]*:")
_PY_MEMBER_RE = re.compile(r"""^\s+[A-Z][A-Z0-9_]*\s*=\s*["']([A-Za-z][\w.-]*)["']""")
_TS_ENUM_RE = re.compile(r"\benum\s+(?!\w*(?:[Aa]uth|[Ll]ogin|SSO|Sso|[Ii]dentity))\w*Provider\w*\s*\{")
_TS_MEMBER_RE = re.compile(r"""\b\w+\s*=\s*["']([A-Za-z][\w.-]*)["']""")
_PROVIDER_KEY_RE = re.compile(
    r"""\b(?:provider|llm_provider|model_provider|providerId|provider_id|providerName|provider_name|"""
    r"""llmProvider|modelProvider|PROVIDER)["']?\s*(?:===?|[:=])\s*["']?([A-Za-z][\w.-]*)""")
# "openai/x" in LiteLLM means any OpenAI-compatible server, and Hugging Face repo ids look the same as
# provider prefixes ("openai/whisper-large-v3", "mistralai/Mistral-7B"): those name open weights.
MODEL_PREFIX_SKIP = {"openai", "mistralai"}
_MODEL_PREFIX_RE = re.compile(r"""["']([a-z][a-z0-9_-]*)/([A-Za-z0-9][\w.:@-]*)["']""")


def _provider_strings(path, kind, lines):
    out = []
    py_enum_indent = None
    in_ts_enum = False
    for i, line in enumerate(lines, 1):
        if is_any_comment(line, kind):
            continue
        if kind == "python":
            m = _PY_ENUM_RE.match(line)
            if m:
                py_enum_indent = len(m.group(1))
                continue
            if py_enum_indent is not None and line.strip():
                if len(line) - len(line.lstrip()) <= py_enum_indent:
                    py_enum_indent = None
                else:
                    mm = _PY_MEMBER_RE.match(line)
                    if mm:
                        out.append(Hit("provider", mm.group(1).lower(), path, i, snippet(line), "provider-enum"))
        elif kind == "js":
            if _TS_ENUM_RE.search(line):
                in_ts_enum = True
            if in_ts_enum:
                for mm in _TS_MEMBER_RE.finditer(line):
                    out.append(Hit("provider", mm.group(1).lower(), path, i, snippet(line, mm.start()),
                                   "provider-enum"))
                if "}" in line:
                    in_ts_enum = False
        if "rovider" in line or "PROVIDER" in line:
            for mm in _PROVIDER_KEY_RE.finditer(line):
                out.append(Hit("provider", mm.group(1).lower(), path, i, snippet(line, mm.start()),
                               "provider-key"))
        if "/" in line and kind != "config":   # JSON model catalogs list every provider
            for mm in _MODEL_PREFIX_RE.finditer(line):
                if mm.group(1) in MODEL_PREFIX_SKIP:
                    continue
                out.append(Hit("provider", mm.group(1), path, i, snippet(line, mm.start()), "model-prefix"))
    return out


# ---- dispatch ----------------------------------------------------------------

_HOST_KINDS = {"python", "js", "terraform", "gha", "yaml", "dotenv", "dockerfile", "config", "code"}


def extract(path: str, kind: str, text: str, raw: str | None = None) -> list[Hit]:
    """All raw hits for one file, in file order. `text` should already have its lines capped (cap_lines);
    `raw` is the uncapped text, used only to parse JSON manifests and lockfiles."""
    lines = _lines(text)
    text = raw if raw is not None else text
    hits: list[Hit] = []
    if kind == "py-req":
        hits += _py_req(path, lines)
    elif kind == "pyproject":
        hits += _pyproject(path, lines)
    elif kind == "py-lock":
        hits += _py_lock(path, lines, text)
    elif kind == "npm-manifest":
        hits += _npm_manifest(path, lines, text)
    elif kind == "npm-lock":
        hits += _npm_lock(path, lines)
    if kind == "python":
        hits += _py_imports(path, lines)
        if "BaseSettings" in text:
            hits += _py_settings(path, lines)
    if kind == "js":
        hits += _js_imports(path, lines)
    if kind == "terraform":
        hits += _terraform(path, lines)
    if kind in ("yaml", "gha", "dockerfile", "terraform"):
        hits += _images(path, kind, lines)
    if kind == "gha":
        hits += _actions(path, lines)
    if kind in ("python", "js", "yaml", "config", "code"):
        hits += _provider_strings(path, kind, lines)
    if kind in _HOST_KINDS:
        hits += _env(path, kind, lines)
        hits += _hosts(path, lines, kind)
        hits += _regions(path, lines)
    hits.sort(key=lambda h: (h.line, h.kind, h.value))
    return hits
