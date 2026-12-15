import time

import pytest

from grema_trace.engine import scan
from grema_trace.registry import Registry, load_registry


@pytest.fixture
def reg(vendor_factory):
    return Registry([
        vendor_factory("openai", "llm", packages={"python": ["openai"], "npm": ["openai"]},
                       imports=["openai", "from openai"], hosts=["api.openai.com"], env=["OPENAI_API_KEY"]),
        vendor_factory("sentry", "errors", packages={"python": ["sentry-sdk"], "npm": ["@sentry/*"]},
                       imports=["sentry_sdk"], hosts=["sentry.io"], env=["SENTRY_DSN"],
                       terraform=["sentry"], actions=["getsentry/"],
                       region_hints={"ingest.us.sentry.io": "US", "ingest.de.sentry.io": "DE"}),
        vendor_factory("pinecone", "vector", packages={"python": ["pinecone"]}, env=["PINECONE_ENVIRONMENT"]),
        vendor_factory("aws", "cloud", packages={"python": ["boto3"]}, imports=["boto3"],
                       hosts=["amazonaws.com"], terraform=["aws", "hashicorp/aws"],
                       k8s_images=[".dkr.ecr."], cloud_regions="aws"),
    ], label="test")


def ids(result):
    return [d["id"] for d in result["vendors"]]


def test_detects_python_package_and_import(write_tree, reg):
    root = write_tree({"requirements.txt": "openai==1\n", "app.py": "from openai import OpenAI\n"})
    r = scan(root, reg)
    assert ids(r) == ["openai"]
    ev = r["vendors"][0]["evidence"]
    assert [(e["path"], e["line"], e["detector"]) for e in ev] == [
        ("app.py", 1, "python-import"), ("requirements.txt", 1, "python-deps")]


def test_npm_scope_wildcard(write_tree, reg):
    root = write_tree({"web/package.json": '{"dependencies": {"@sentry/react": "8"}}'})
    assert ids(scan(root, reg)) == ["sentry"]


def test_import_prefix_match_is_module_boundary(write_tree, reg):
    root = write_tree({"a.py": "import openai_helpers\nimport openai.types\n"})
    r = scan(root, reg)
    assert [e["line"] for e in r["vendors"][0]["evidence"]] == [2]


def test_host_suffix_match_and_region_hint(write_tree, reg):
    root = write_tree({".env.example": "SENTRY_DSN=https://k@o1.ingest.us.sentry.io/1\n"})
    r = scan(root, reg)
    v = r["vendors"][0]
    assert v["id"] == "sentry"
    assert [(g["geo"], g["source"]) for g in v["regions"]] == [("US", "hostname")]


def test_host_does_not_match_lookalike(write_tree, reg):
    root = write_tree({"a.py": 'u = "https://notsentry.io/x"\nv = "https://sentry.io.evil.com/"\n'})
    assert ids(scan(root, reg)) == []


def test_terraform_and_infra_region_attach_to_cloud(write_tree, reg):
    root = write_tree({"infra/main.tf": 'provider "aws" {\n  region = "ca-central-1"\n}\n'
                                        'resource "aws_s3_bucket" "b" {}\n'})
    r = scan(root, reg)
    aws = r["vendors"][0]
    assert aws["id"] == "aws"
    assert [(g["region"], g["geo"], g["source"]) for g in aws["regions"]] == [("ca-central-1", "CA", "infra")]


def test_region_on_vendor_line_goes_to_that_vendor(write_tree, reg):
    root = write_tree({"requirements.txt": "boto3\n",
                       "docker-compose.yml": "services:\n  api:\n    environment:\n"
                                             "      PINECONE_ENVIRONMENT: us-east-1-aws\n"
                                             "      AWS_REGION: ca-central-1\n"})
    r = scan(root, reg)
    by = {v["id"]: v for v in r["vendors"]}
    assert [g["geo"] for g in by["pinecone"]["regions"]] == ["US"]
    assert [g["region"] for g in by["aws"]["regions"]] == ["ca-central-1"]


def test_region_in_app_code_without_vendor_is_unattributed(write_tree, reg):
    root = write_tree({"vec.py": "import pinecone\nspec = dict(cloud='aws', region='us-east-1')\n"})
    r = scan(root, reg)
    assert ids(r) == ["pinecone"]  # module name derived from the package name
    assert [(u["region"], u["path"], u["line"]) for u in r["unattributed_regions"]] == [
        ("us-east-1", "vec.py", 2)]


def test_region_alone_never_creates_a_vendor(write_tree, reg):
    root = write_tree({"k8s/cm.yaml": "data:\n  REGION: ca-central-1\n", ".env": "LIVEKIT_REGION=us-east-1\n"})
    r = scan(root, reg)
    assert ids(r) == []
    assert [u["region"] for u in r["unattributed_regions"]] == ["us-east-1", "ca-central-1"]


def test_infra_region_attaches_to_cloud_detected_elsewhere(write_tree, reg):
    root = write_tree({"requirements.txt": "boto3\n", "k8s/cm.yaml": "data:\n  REGION: ca-central-1\n"})
    r = scan(root, reg)
    assert [(g["region"], g["source"]) for g in r["vendors"][0]["regions"]] == [("ca-central-1", "infra")]


def test_images_and_actions(write_tree, reg):
    root = write_tree({
        "k8s/d.yaml": "      image: 1.dkr.ecr.ca-central-1.amazonaws.com/api:1\n",
        ".github/workflows/ci.yml": "steps:\n  - uses: getsentry/action-release@v1\n",
    })
    r = scan(root, reg)
    by = {v["id"]: v for v in r["vendors"]}
    assert "container-image" in {e["detector"] for e in by["aws"]["evidence"]}
    assert [e["detector"] for e in by["sentry"]["evidence"]] == ["ci-action"]


def test_unrecognized_ai_items(write_tree, reg):
    root = write_tree({
        "requirements.txt": "groq==0.9\nrequests\n",
        "a.py": 'import os\nk = os.environ["ANTHROPIC_API_KEY"]\nURL = "https://api.mistral.ai/v1"\n'
                'MAX_LLM_TOKENS = 3\n',
    })
    r = scan(root, reg)
    assert ids(r) == []
    got = [(u["kind"], u["value"]) for u in r["unrecognized"]]
    assert got == [("env", "ANTHROPIC_API_KEY"), ("host", "api.mistral.ai"), ("python-package", "groq")]
    assert r["unrecognized"][0]["evidence"][0]["line"] == 2


def test_unrecognized_ignores_local_hosts(write_tree, reg):
    root = write_tree({"a.py": 'u = "http://llm-gateway.svc.cluster.local:8080"\nv = "http://localhost:11434/llm"\n'})
    assert scan(root, reg)["unrecognized"] == []


def test_output_is_deterministic(write_tree, reg):
    root = write_tree({"b.py": "import openai\n", "a.py": "import sentry_sdk\nimport openai\n"})
    assert scan(root, reg) == scan(root, reg)
    assert ids(scan(root, reg)) == ["openai", "sentry"]


def test_evidence_deduplicated(write_tree, reg):
    root = write_tree({"a.py": 'u = "https://api.openai.com/v1"  # https://api.openai.com\n'})
    ev = scan(root, reg)["vendors"][0]["evidence"]
    assert len(ev) == 1


def test_files_scanned_count(write_tree, reg):
    root = write_tree({"a.py": "", "README.md": "openai", "x.png": b"\x89PNG\x00"})
    assert scan(root, reg)["stats"]["files_scanned"] == 1


def test_builtin_registry_fixture_scan_is_fast():
    from conftest import FIXTURE
    if not FIXTURE.exists():
        pytest.skip("fixture not built yet")
    t = time.perf_counter()
    scan(FIXTURE, load_registry())
    assert time.perf_counter() - t < 2.0


# ---- shared identifiers, specificity, registry quirks -----------------------

@pytest.fixture
def shared_reg(vendor_factory):
    return Registry([
        vendor_factory("aws", "cloud", packages={"python": ["boto3"], "npm": ["@aws-sdk/client-s3"]},
                       imports=["boto3", "@aws-sdk/"], env=["AWS_REGION"], terraform=["aws", "aws_"],
                       hosts=["amazonaws.com"]),
        vendor_factory("aws-bedrock", "llm", packages={"python": ["boto3"]}, env=["AWS_REGION"],
                       imports=["bedrock-runtime", "BedrockRuntimeClient"], terraform=["aws_bedrock_"],
                       hosts=["bedrock-runtime.*.amazonaws.com"]),
        vendor_factory("openai", "llm", packages={"python": ["openai"]}, imports=["openai", "import OpenAI"],
                       env=["OPENAI_API_KEY"], hosts=["api.openai.com", "ca.api.openai.com"]),
        vendor_factory("azure-openai", "llm", packages={"python": ["openai"]},
                       imports=["from openai import AzureOpenAI"], env=["AZURE_OPENAI_ENDPOINT"]),
        vendor_factory("vertex", "llm", imports=["from google import genai"]),
        vendor_factory("segment", "analytics", imports=["import analytics"]),
        vendor_factory("assemblyai", "speech", imports=["from 'assemblyai'"]),
    ], label="t")


def test_shared_identifier_goes_to_cloud_vendor(write_tree, shared_reg):
    root = write_tree({"requirements.txt": "boto3\n", "a.py": "import boto3\nr = os.environ['AWS_REGION']\n"})
    assert ids(scan(root, shared_reg)) == ["aws"]


def test_specific_identifier_detects_service(write_tree, shared_reg):
    root = write_tree({"a.py": "import boto3\nc = boto3.client('bedrock-runtime')\n",
                       "main.tf": 'resource "aws_bedrock_guardrail" "g" {}\nresource "aws_s3_bucket" "b" {}\n'})
    r = scan(root, shared_reg)
    by = {v["id"]: v for v in r["vendors"]}
    assert set(by) == {"aws", "aws-bedrock"}
    assert {(e["path"], e["line"]) for e in by["aws-bedrock"]["evidence"]} == {("a.py", 2), ("main.tf", 1)}
    assert ("main.tf", 2) in {(e["path"], e["line"]) for e in by["aws"]["evidence"]}
    assert ("main.tf", 1) not in {(e["path"], e["line"]) for e in by["aws"]["evidence"]}


def test_wildcard_host(write_tree, shared_reg):
    root = write_tree({"a.py": 'u = "https://bedrock-runtime.ca-central-1.amazonaws.com"\n'})
    r = scan(root, shared_reg)
    by = {v["id"]: v for v in r["vendors"]}
    assert "aws-bedrock" in by
    assert [g["geo"] for g in by["aws-bedrock"]["regions"]] == ["CA"]


def test_ambiguous_identifier_is_reported_not_guessed(write_tree, shared_reg):
    root = write_tree({"requirements.txt": "openai\n"})
    r = scan(root, shared_reg)
    assert ids(r) == []
    assert [(u["kind"], u["value"], u["candidates"]) for u in r["unrecognized"]] == [
        ("ambiguous", "openai", ["azure-openai", "openai"])]


def test_ambiguous_resolved_by_unique_evidence(write_tree, shared_reg):
    root = write_tree({"requirements.txt": "openai\n", "a.py": "from openai import AzureOpenAI\n"})
    r = scan(root, shared_reg)
    assert ids(r) == ["azure-openai"]
    assert r["unrecognized"] == []
    assert len(r["vendors"][0]["evidence"]) == 2


def test_from_import_entries(write_tree, shared_reg):
    root = write_tree({"a.py": "from google import genai\n"})
    assert ids(scan(root, shared_reg)) == ["vertex"]


def test_local_module_shadows_registry_import(write_tree, shared_reg):
    root = write_tree({"one/app/analytics.py": "", "one/app/main.py": "import analytics\n",
                       "two/svc/x.py": "import analytics\n"})
    assert ids(scan(root / "one", shared_reg)) == []
    assert ids(scan(root / "two", shared_reg)) == ["segment"]


def test_quoted_js_import_entry(write_tree, shared_reg):
    root = write_tree({"a.ts": "import { AssemblyAI } from 'assemblyai'\n"})
    assert ids(scan(root, shared_reg)) == ["assemblyai"]


def test_npm_prefix_import_entry(write_tree, shared_reg):
    root = write_tree({"a.ts": "import { S3Client } from '@aws-sdk/client-sqs'\n"})
    assert ids(scan(root, shared_reg)) == ["aws"]


def test_geo_label_in_registry_host_is_region_hint(write_tree, shared_reg):
    root = write_tree({"a.py": 'BASE = "https://ca.api.openai.com/v1"\n'})
    r = scan(root, shared_reg)
    assert [(g["geo"], g["source"]) for g in r["vendors"][0]["regions"]] == [("CA", "hostname")]


def test_ci_grema_trace_flag(write_tree, shared_reg):
    root = write_tree({".github/workflows/v.yml": "steps:\n  - run: grema-trace diff --baseline b.json .\n"})
    assert scan(root, shared_reg)["stats"]["ci_grema_trace"] == ".github/workflows/v.yml:2"


def test_unmatched_identifier_naming_detected_vendor_becomes_evidence(write_tree, reg):
    root = write_tree({"requirements.txt": "sentry-sdk\n", "a.ts": "const d = import.meta.env.VITE_SENTRY_DSN\n"})
    r = scan(root, reg)
    assert r["unrecognized"] == []
    assert ("a.ts", "code-env (name)") in {(e["path"], e["detector"]) for e in r["vendors"][0]["evidence"]}


def test_exposure_markers(write_tree, reg):
    root = write_tree({
        "requirements.txt": "sentry-sdk\n",
        "t.py": "import sentry_sdk\nsentry_sdk.init(dsn=D, send_default_pii=True, max_request_body_size=\"always\")\n",
    })
    v = scan(root, reg)["vendors"][0]
    assert [(x["path"], x["line"]) for x in v["exposure"]] == [("t.py", 2), ("t.py", 2)]
    assert any("request bodies" in x["note"] for x in v["exposure"])


def test_exposure_markers_only_for_detected_vendors(write_tree, reg):
    root = write_tree({"t.ts": "posthog.init(k, { session_recording: { maskAllInputs: false } })\n"})
    assert scan(root, reg)["vendors"] == []


def test_subdomain_wildcard_beats_cloud_listing_of_same_domain(write_tree, vendor_factory):
    reg = Registry([vendor_factory("azure", "cloud", hosts=["openai.azure.com"]),
                    vendor_factory("azure-openai", "llm", hosts=["*.openai.azure.com"])])
    root = write_tree({"a.py": 'E = "https://quill.openai.azure.com/"\n'})
    assert ids(scan(root, reg)) == ["azure-openai"]


# ---- review findings ---------------------------------------------------------

def test_same_line_region_of_other_cloud_is_not_credited(write_tree, vendor_factory):
    reg = Registry([vendor_factory("azure-openai", "llm", hosts=["*.openai.azure.com"], env=["AZURE_OPENAI_ENDPOINT"]),
                    vendor_factory("aws", "cloud", hosts=["amazonaws.com"], cloud_regions="aws")])
    root = write_tree({"a.py": 'cfg = {"e": os.environ["AZURE_OPENAI_ENDPOINT"], "backup": "ca-central-1"}\n'})
    r = scan(root, reg)
    assert r["vendors"][0]["regions"] == []
    assert [u["region"] for u in r["unattributed_regions"]] == ["ca-central-1"]


def test_comments_do_not_detect(write_tree, reg):
    root = write_tree({"a.py": "# see https://docs.sentry.io/platforms/python/\n# OPENAI_API_KEY is read elsewhere\n",
                       "b.ts": "// https://api.openai.com/v1 is the default\n"})
    assert ids(scan(root, reg)) == []


def test_bare_env_token_in_string_list_does_not_detect(write_tree, reg):
    root = write_tree({"a.py": 'SCRUB = ["OPENAI_API_KEY", "SENTRY_DSN"]\n'})
    assert ids(scan(root, reg)) == []


def test_doc_hosts_under_vendor_domain_do_not_detect(write_tree, reg):
    root = write_tree({"a.py": 'LINK = "https://docs.sentry.io/x"\n'})
    assert ids(scan(root, reg)) == []


def test_local_terraform_module_does_not_match_provider(write_tree, reg):
    root = write_tree({"main.tf": 'module "errors" {\n  source = "./modules/sentry"\n}\n'})
    assert ids(scan(root, reg)) == []


def test_lockfile_only_package_is_not_a_detection(write_tree, reg):
    root = write_tree({"uv.lock": '[[package]]\nname = "sentry-sdk"\n'})
    r = scan(root, reg)
    assert ids(r) == []
    assert r["unrecognized"][0]["kind"] == "ambiguous"


def test_saas_image_alone_is_not_a_detection(write_tree, vendor_factory):
    reg = Registry([vendor_factory("langfuse", "tracing", k8s_images=["langfuse/langfuse"])])
    r = scan(write_tree({"docker-compose.yml": "services:\n  lf:\n    image: langfuse/langfuse:3\n"}), reg)
    assert ids(r) == [] and r["unrecognized"][0]["candidates"] == ["langfuse"]


def test_local_file_named_like_declared_dependency_does_not_hide_it(write_tree, reg):
    root = write_tree({"requirements.txt": "openai\n", "providers/openai.py": "", "app.py": "import openai\n"})
    ev = scan(root, reg)["vendors"][0]["evidence"]
    assert ("app.py", "python-import") in {(e["path"], e["detector"]) for e in ev}


def test_bare_marker_must_be_quoted(write_tree, shared_reg):
    root = write_tree({"a.py": "# compare with bedrock-runtime pricing\nx = 'see bedrock-runtime docs'\n"})
    assert ids(scan(root, shared_reg)) == []


def test_line_numbers_ignore_form_feeds(write_tree, shared_reg):
    root = write_tree({"a.py": "import boto3\nx = 1\x0c\n"
                              "c = boto3.client('bedrock-runtime', region_name='ca-central-1')\n"})
    r = scan(root, shared_reg)
    by = {v["id"]: v for v in r["vendors"]}
    assert [(g["line"], g["geo"]) for g in by["aws-bedrock"]["regions"]] == [(3, "CA")]


def test_notebook_and_html(write_tree, reg):
    nb = '{"cells": [{"cell_type": "markdown", "source": ["import sentry_sdk"]},' \
         ' {"cell_type": "code", "source": ["import openai\\n", "x = 1"]}]}'
    root = write_tree({"n.ipynb": nb, "index.html": '<script src="https://browser.sentry-cdn.com/x.js"></script>'
                                                   '<a href="https://o1.ingest.sentry.io">x</a>\n'})
    r = scan(root, reg)
    assert ids(r) == ["openai", "sentry"]  # markdown cell ignored; code cell and HTML scanned


def test_env_pointing_at_local_service_is_weak(write_tree, vendor_factory):
    reg = Registry([vendor_factory("qdrant-cloud", "vector", env=["QDRANT_URL"])])
    r = scan(write_tree({".env": "QDRANT_URL=http://vec:6333\n"}), reg)
    assert ids(r) == []
    r = scan(write_tree({"x/.env": "QDRANT_URL=https://abc.cloud.qdrant.io\n"}) / "x", reg)
    assert ids(r) == ["qdrant-cloud"]


def test_storing_mode_marker_attaches_to_detected_vendor(write_tree):
    # H1/M2: asynchronous Google STT stores transcripts about 5 days, so a ZDR commitment must not pass.
    from grema_trace.register import build_register
    from grema_trace.registry import load_registry
    root = write_tree({
        "requirements.txt": "google-cloud-speech\n",
        "stt.py": "from google.cloud import speech\nop = client.long_running_recognize(config=c, audio=a)\n",
        "grema-trace.yaml": "commitments: {ai_zero_retention: true}\n"
                            "vendors:\n  google-speech-to-text:\n"
                            "    {agreement_signed: true, zero_retention_enabled: true}\n",
    })
    reg = build_register(root, load_registry())
    v = next(x for x in reg["vendors"] if x["id"] == "google-speech-to-text")
    assert v["retention_modes"][0]["path"] == "stt.py" and v["retention_modes"][0]["line"] == 2
    assert v["status"] == "gap"
    assert any(r["rule"] == "RET-9" for r in v["reasons"])
