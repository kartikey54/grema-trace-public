from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "examples" / "quillmoor-scribe"


def _fact():
    return {"value": "unknown", "source_url": "", "checked": "2026-11-13"}


def make_vendor(vid, category="llm", **detect):
    return {
        "id": vid,
        "name": vid.title(),
        "category": category,
        "detect": detect,
        "facts": {
            k: _fact()
            for k in (
                "baa_available",
                "zero_retention",
                "default_retention",
                "trains_on_inputs_default",
                "regions",
                "canada_region",
                "subprocessor_page",
            )
        },
    }


@pytest.fixture
def vendor_factory():
    return make_vendor


@pytest.fixture
def write_tree(tmp_path):
    """Write a dict of {relpath: text} under tmp_path and return the root."""

    def _write(files):
        for rel, text in files.items():
            p = tmp_path / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(text, bytes):
                p.write_bytes(text)
            else:
                p.write_text(text)
        return tmp_path

    return _write
