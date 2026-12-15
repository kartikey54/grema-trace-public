"""Repository walking: which files to read, and how to classify them."""

from __future__ import annotations

import fnmatch
import os
import re
from collections.abc import Iterator
from pathlib import Path, PurePosixPath

MAX_BYTES = 1024 * 1024

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", ".venv", "venv", "__pycache__", ".tox", ".nox",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", "dist", "build", ".next", ".nuxt",
    ".svelte-kit", ".turbo", ".terraform", "coverage", "htmlcov", ".idea", ".vscode",
    "bower_components", ".gradle", "target", ".eggs",
}

# Files this tool writes or reads as configuration. Scanning them would make the
# tool detect its own output.
OWN_FILES = {"vendor-register.json", "vendor-register.md", "data-flow.mmd", "answers.md",
             "grema-trace.yaml", ".grematraceignore", "grema-trace-summary.json", "grema-trace-summary.md",
             "evaluation.json", "evaluation.md"}
OWN_OUTPUT = re.compile(r"answers-[\w.-]+\.(md|json)")

JS_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte"}
CONFIG_EXT = {".json", ".toml", ".ini", ".cfg", ".conf", ".properties", ".sh", ".bash", ".hcl"}
OTHER_CODE_EXT = {".go", ".rb", ".java", ".kt", ".cs", ".php", ".rs", ".swift", ".scala"}


def classify(relpath: str) -> str | None:
    """Return the file kind used to pick detectors, or None to skip the file."""
    p = PurePosixPath(relpath)
    name = p.name
    lower = name.lower()
    suffix = p.suffix.lower()
    if name in OWN_FILES or OWN_OUTPUT.fullmatch(name):
        return None
    if lower.startswith("requirements") and suffix in (".txt", ".in"):
        return "py-req"
    if name in ("pyproject.toml", "Pipfile", "setup.cfg"):
        return "pyproject"
    if name in ("poetry.lock", "uv.lock", "Pipfile.lock", "pdm.lock"):
        return "py-lock"
    if name == "package.json":
        return "npm-manifest"
    if name in ("package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock"):
        return "npm-lock"
    if suffix == ".py":
        return "python"
    if suffix in JS_EXT:
        return "js"
    if suffix in (".tf", ".tfvars") or lower.endswith(".tf.json"):
        return "terraform"
    if suffix in (".yml", ".yaml"):
        parts = p.parts
        if len(parts) >= 3 and parts[-3] == ".github" and parts[-2] == "workflows":
            return "gha"
        return "yaml"
    if lower == ".env" or lower.startswith(".env.") or suffix == ".env":
        return "dotenv"
    if lower == "dockerfile" or lower.startswith("dockerfile.") or lower.endswith(".dockerfile"):
        return "dockerfile"
    if suffix == ".ipynb":
        return "notebook"
    if suffix == ".sql":
        return "sql"
    if suffix in (".html", ".htm"):
        return "config"
    if suffix in CONFIG_EXT:
        return "config"
    if suffix in OTHER_CODE_EXT:
        return "code"
    return None


def _load_ignore(root: Path) -> list[str]:
    f = root / ".grematraceignore"
    if not f.is_file():
        return []
    out = []
    for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def _ignored(relpath: str, is_dir: bool, patterns: list[str]) -> bool:
    name = relpath.rsplit("/", 1)[-1]
    for pat in patterns:
        dir_only = pat.endswith("/")
        pat = pat.rstrip("/").lstrip("/")
        if dir_only and not is_dir:
            continue
        if "/" in pat:
            if fnmatch.fnmatchcase(relpath, pat):
                return True
        elif fnmatch.fnmatchcase(name, pat):
            return True
    return False


def ignore_patterns(root: str | Path) -> list[str]:
    """The patterns of the .grematraceignore file in root, or [] when there is none."""
    return _load_ignore(Path(root).resolve())


def iter_files(root: str | Path, counts: dict | None = None) -> Iterator[tuple[str, Path, str]]:
    """Yield (relative posix path, absolute path, kind) in sorted order. When `counts` is given it is filled
    with "ignored" (files and directories matched by .grematraceignore) and "skipped_dirs" (names of
    directories skipped by the built-in list)."""
    if counts is None:
        counts = {}
    counts.setdefault("ignored", 0)
    counts.setdefault("skipped_dirs", set())
    root = Path(root).resolve()
    patterns = _load_ignore(root)
    for dirpath, dirnames, filenames in os.walk(root):
        dp = Path(dirpath)
        rel_dir = dp.relative_to(root).as_posix()
        rel_dir = "" if rel_dir == "." else rel_dir
        keep = []
        for d in sorted(dirnames):
            rel = f"{rel_dir}/{d}" if rel_dir else d
            if d in SKIP_DIRS or (dp / d / "pyvenv.cfg").exists():
                counts["skipped_dirs"].add(d)
                continue
            if _ignored(rel, True, patterns):
                counts["ignored"] += 1
                continue
            keep.append(d)
        dirnames[:] = keep
        for f in sorted(filenames):
            rel = f"{rel_dir}/{f}" if rel_dir else f
            kind = classify(rel)
            if kind is not None and _ignored(rel, False, patterns):
                counts["ignored"] += 1
                continue
            if kind is None:
                continue
            path = dp / f
            if path.is_symlink() or not path.is_file():
                continue
            yield rel, path, kind


def read_text(path: Path) -> str | None:
    """Read a text file; None if it is over 1MB, unreadable or looks binary."""
    return read_text_reason(path)[0]


def read_text_reason(path: Path) -> tuple[str | None, str]:
    """(text, "") for a readable text file, else (None, reason): too_large, unreadable or binary."""
    try:
        if path.stat().st_size > MAX_BYTES:
            return None, "too_large"
        data = path.read_bytes()
    except OSError:
        return None, "unreadable"
    if b"\x00" in data[:8192]:
        return None, "binary"
    return data.decode("utf-8", errors="replace"), ""
