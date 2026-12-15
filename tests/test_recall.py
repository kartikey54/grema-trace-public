"""Regression tests for detector gaps and false positives found by running the scanner on real
open-source applications (docs/recall-eval-2026-11.md). Snippets are minimal and synthetic."""

import pytest
from test_engine import ids

from grema_trace.engine import scan
from grema_trace.registry import Registry, load_registry

BUILTIN = load_registry()


@pytest.fixture
def reg(vendor_factory):
    return Registry([
        vendor_factory("openai", packages={"python": ["openai"]}, imports=["openai"], hosts=["api.openai.com"],
                       env=["OPENAI_API_KEY"]),
        vendor_factory("sentry", "errors", hosts=["sentry.io"], env=["SENTRY_DSN"]),
    ])


def test_test_and_example_paths_alone_do_not_detect(write_tree, reg):
    root = write_tree({
        "tests/test_llm.py": 'os.environ["OPENAI_API_KEY"]\n',
        "src/__tests__/x.test.ts": "fetch('https://sentry.io/api')\n",
        "web/client.spec.ts": "fetch('https://sentry.io/api')\n",
        "examples/demo/app.py": "import openai\n",
    })
    r = scan(root, reg)
    assert ids(r) == []
    assert {u["value"] for u in r["unrecognized"]} >= {"OPENAI_API_KEY"}


def test_test_path_evidence_still_attaches_to_detected_vendor(write_tree, reg):
    root = write_tree({"app.py": "import openai\n", "tests/test_app.py": "import openai\n"})
    r = scan(root, reg)
    assert ids(r) == ["openai"]
    assert {e["path"] for e in r["vendors"][0]["evidence"]} == {"app.py", "tests/test_app.py"}


def test_kubernetes_label_key_is_not_a_host(write_tree, reg):
    pod = 'metadata:\n  annotations:\n    admission.sentry.io/enabled: "false"\n'
    root = write_tree({"chart/templates/pod.yaml": pod})
    assert ids(scan(root, reg)) == []


def test_dockerfile_download_host_alone_does_not_detect(write_tree, reg):
    root = write_tree({"Dockerfile": "RUN curl -o x https://api.openai.com/file\n"})
    assert ids(scan(root, reg)) == []


def test_base_url_env_pointing_at_other_vendor_credits_that_vendor(write_tree, vendor_factory):
    r = Registry([
        vendor_factory("openai", hosts=["api.openai.com"], env=["OPENAI_API_KEY", "OPENAI_BASE_URL"]),
        vendor_factory("groq", hosts=["api.groq.com"], env=["GROQ_API_KEY"]),
    ])
    root = write_tree({".env.example": "OPENAI_BASE_URL=https://api.groq.com/openai/v1\n"})
    assert ids(scan(root, r)) == ["groq"]


def test_framework_provider_packages_detect_the_provider(write_tree):
    root = write_tree({
        "requirements.txt": "langchain-anthropic\nllama-index-llms-groq\n",
        "web/package.json": '{"dependencies": {"@ai-sdk/mistral": "1", "@langchain/cohere": "1"}}',
    })
    assert ids(scan(root, BUILTIN)) == ["anthropic", "cohere", "groq", "mistral"]


def test_langchain_openai_class_picks_openai_or_azure(write_tree):
    root = write_tree({"a.py": "from langchain_openai import AzureChatOpenAI\n"})
    assert ids(scan(root, BUILTIN)) == ["azure-openai"]
    root = write_tree({"b/a.py": "from langchain_openai import ChatOpenAI\n"})
    assert ids(scan(root / "b", BUILTIN)) == ["openai"]


def test_pipecat_services_detect_the_provider_even_when_vendored(write_tree):
    root = write_tree({
        "pipecat/__init__.py": "\n",
        "api/factory.py": "from pipecat.services.aws.llm import X\nfrom pipecat.services.google.stt import Y\n"
                          "from pipecat.services.azure.tts import Z\nfrom pipecat.services.assemblyai.stt import W\n",
    })
    assert ids(scan(root, BUILTIN)) == ["assemblyai", "aws-bedrock", "azure-speech", "google-speech-to-text"]


def test_tag_manager_components_detect_google_analytics(write_tree):
    root = write_tree({"web/layout.tsx": "{id ? <GoogleTagManager gtmId={id} /> : null}\n",
                       "web/gtm.ts": "import TagManager from 'react-gtm-module';\n"})
    r = scan(root, BUILTIN)
    assert ids(r) == ["google-analytics"]
    assert {e["path"] for e in r["vendors"][0]["evidence"]} == {"web/layout.tsx", "web/gtm.ts"}


def test_create_extension_vector_detects_pgvector(write_tree):
    root = write_tree({"server/db.js": 'const sql = "CREATE EXTENSION IF NOT EXISTS vector;";\n',
                       "migrations/001.sql": "create extension vector;\n"})
    r = scan(root, BUILTIN)
    assert ids(r) == ["pgvector"]
    assert len(r["vendors"][0]["evidence"]) == 2


def test_detect_extras_has_no_duplicate_vendor_keys():
    from collections import Counter

    from grema_trace.registry import EXTRAS_PATH
    keys = [ln.split(":", 1)[0] for ln in EXTRAS_PATH.read_text().splitlines()
            if ln and ln[0] not in " #" and ":" in ln]
    assert [k for k, c in Counter(keys).items() if c > 1] == []


def test_provider_enum_members_detect_providers(write_tree):
    root = write_tree({
        "app/enums.py": 'class LLMProvider(str, Enum):\n    COHERE = "cohere"\n    TOGETHER = "together"\n'
                        '    OLLAMA = "ollama"\n\n\nclass Other(Enum):\n    GROQ = "groq"\n',
        "web/providers.ts": "export enum ModelProvider {\n  Anthropic = 'anthropic',\n}\nconst x = { g: 'groq' }\n",
    })
    assert ids(scan(root, BUILTIN)) == ["anthropic", "cohere", "together-ai"]


def test_provider_key_value_detects_provider(write_tree):
    root = write_tree({"web/models.ts": "const m = { provider: 'anthropic', model: 'x' }\n",
                       "cfg/llm.yaml": "llm:\n  model_provider: mistral\n",
                       "auth.ts": "signIn({ provider: 'azure' })\n"})
    assert ids(scan(root, BUILTIN)) == ["anthropic", "mistral"]


def test_model_prefix_strings_count_only_with_a_routing_framework(write_tree):
    files = {"app/llm.py": 'MODEL = "bedrock/anthropic.claude-v2"\nOTHER = "groq/llama-3.1-8b"\n'
                           'OSS = "openai/gpt-oss-120b"\n'}
    assert ids(scan(write_tree(files), BUILTIN)) == []
    root = write_tree({**files, "requirements.txt": "litellm\n"}) / ""
    r = scan(root, BUILTIN)
    assert ids(r) == ["aws-bedrock", "groq"]   # gpt-oss is open-weight, hosted by others


def test_frameworks_and_gateways_are_reported_with_runtime_note(write_tree):
    root = write_tree({"requirements.txt": "litellm\n",
                       "web/package.json": '{"dependencies": {"ai": "5", "@ai-sdk/gateway": "1"}}',
                       "web/chat.ts": "const model = gateway.languageModel(id)\n"})
    r = scan(root, BUILTIN)
    fw = {f["id"]: f for f in r["frameworks"]}
    assert set(fw) == {"litellm", "vercel-ai-sdk", "vercel-ai-gateway"}
    assert "runtime" in fw["litellm"]["note"]
    assert fw["litellm"]["evidence"][0]["path"] == "requirements.txt"


def test_register_lists_frameworks_in_markdown(write_tree):
    from grema_trace.register import build_register
    from grema_trace.render import render_markdown
    root = write_tree({"requirements.txt": "litellm\nanthropic\n"})
    reg = build_register(root, BUILTIN)
    assert [f["id"] for f in reg["frameworks"]] == ["litellm"]
    md = render_markdown(reg)
    assert "## Frameworks and gateways" in md and "LiteLLM" in md


def test_openai_base_url_set_to_openai_is_not_a_compatible_endpoint(write_tree):
    root = write_tree({".env.example": "OPENAI_BASE_URL=https://api.openai.com/v1\n"})
    assert scan(root, BUILTIN)["frameworks"] == []
    root = write_tree({"x/app.py": 'base = os.getenv("OPENAI_BASE_URL")\n'}) / "x"
    assert [f["id"] for f in scan(root, BUILTIN)["frameworks"]] == ["openai-compatible"]


def test_model_catalog_json_is_not_configuration(write_tree):
    root = write_tree({"requirements.txt": "litellm\n",
                       "lib/model-metadata.json": '{"cohere/command-a": {"context": 1}}\n'})
    assert ids(scan(root, BUILTIN)) == []


def test_parallel_scan_matches_serial_scan(write_tree, monkeypatch):
    import grema_trace.engine as engine
    files = {f"pkg{i}/mod.py": f"import openai\nURL = 'https://api.anthropic.com/v{i}'\n" for i in range(30)}
    files["requirements.txt"] = "sentry-sdk\n"
    root = write_tree(files)
    serial = scan(root, BUILTIN)
    monkeypatch.setattr(engine, "PARALLEL_MIN_FILES", 1)
    assert scan(root, BUILTIN) == serial


def test_pydantic_settings_fields_are_env_reads(write_tree, reg):
    root = write_tree({"app/config.py": (
        "class Settings(BaseSettings):\n"
        "    model_config = SettingsConfigDict(env_file='.env')\n"
        "    openai_api_key: SecretStr\n"
        "    debug: bool = False\n\n\n"
        "class Plain(BaseModel):\n"
        "    sentry_dsn: str\n")})
    r = scan(root, reg)
    assert ids(r) == ["openai"]
    assert r["vendors"][0]["evidence"][0]["line"] == 3


def test_pydantic_settings_env_prefix(write_tree, reg):
    root = write_tree({"app/config.py": (
        "class Obs(BaseSettings):\n"
        '    model_config = SettingsConfigDict(env_prefix="SENTRY_")\n'
        "    dsn: str | None = None\n")})
    assert ids(scan(root, reg)) == ["sentry"]


def test_dynamic_python_imports(write_tree, reg):
    root = write_tree({"app/plugins.py": 'mod = importlib.import_module("openai")\n'})
    assert ids(scan(root, reg)) == ["openai"]
    root = write_tree({"b/plugins.py": 'sdk = __import__("openai.types")\n'}) / "b"
    assert ids(scan(root, reg)) == ["openai"]


DETECT_ONLY_SAMPLE = """\
- id: samplegw
  name: Sample Gateway
  category: llm
  detect_only: true
  detect:
    env: [SAMPLEGW_API_KEY]
  facts:
""" + "".join(f"    {k}: {{value: unknown, source_url: '', checked: ''}}\n" for k in (
    "baa_available", "zero_retention", "default_retention", "trains_on_inputs_default", "regions",
    "canada_region", "subprocessor_page"))


@pytest.fixture
def detect_only_registry(tmp_path, monkeypatch):
    import grema_trace.registry as registry
    p = tmp_path / "detect-only.yaml"
    p.write_text(DETECT_ONLY_SAMPLE)
    monkeypatch.setattr(registry, "DETECT_ONLY_PATH", p)
    return registry.load_registry()


def test_no_builtin_vendor_is_detect_only_any_more():
    assert [v["id"] for v in BUILTIN.vendors if v.get("detect_only")] == []


def test_detect_only_vendors_are_marked_and_have_no_facts(detect_only_registry):
    extra = [v for v in detect_only_registry.vendors if v.get("detect_only")]
    assert [v["id"] for v in extra] == ["samplegw"]
    for v in extra:
        assert {f["value"] for f in v["facts"].values()} == {"unknown"}
        assert {f["source_url"] for f in v["facts"].values()} == {""}


def test_detect_only_vendor_is_reported_as_verify(write_tree, detect_only_registry):
    from grema_trace.register import build_register
    from grema_trace.render import render_markdown
    root = write_tree({"app.py": 'key = os.environ["SAMPLEGW_API_KEY"]\n',
                       "grema-trace.yaml": "vendors:\n  samplegw: {agreement_signed: true}\n"})
    reg = build_register(root, detect_only_registry)
    v = {x["id"]: x for x in reg["vendors"]}["samplegw"]
    assert v["detect_only"] is True and v["status"] == "verify"
    assert v["reasons"][0]["rule"] == "REG-1"
    assert reg["registry"]["vendor_count"] == len(
        [x for x in detect_only_registry.vendors if not x.get("detect_only")])
    assert "Sample Gateway (detect-only)" in render_markdown(reg)


def test_routing_products_render_the_underlying_provider_note(write_tree):
    from grema_trace.register import build_register
    from grema_trace.render import render_markdown
    root = write_tree({"app.py": 'key = os.environ["OPENROUTER_API_KEY"]\nx = os.environ["OPENAI_API_KEY"]\n'})
    reg = build_register(root, BUILTIN)
    by = {v["id"]: v for v in reg["vendors"]}
    assert by["openrouter"]["routes_to_other_providers"] is True
    assert "routes_to_other_providers" not in by["openai"]
    md = render_markdown(reg)
    assert md.count("Routing product:") == 1
    for vid in ("openrouter", "vercel-ai-gateway", "portkey", "cloudflare-ai-gateway"):
        assert BUILTIN.get(vid)["routes_to_other_providers"] is True


def test_litellm_is_a_framework_not_a_vendor(write_tree):
    from grema_trace.register import build_register
    from grema_trace.render import render_markdown
    assert BUILTIN.get("litellm") is None
    root = write_tree({"requirements.txt": "litellm\n", "deploy/compose.yaml":
                       "services:\n  proxy:\n    image: ghcr.io/berriai/litellm:main\n"})
    reg = build_register(root, BUILTIN)
    assert reg["vendors"] == []
    note = reg["frameworks"][0]["note"]
    assert "whichever providers are configured" in note
    assert reg["frameworks"][0]["evidence_count"] == 2
    assert "LiteLLM" in render_markdown(reg)


def test_aws_api_hosts_without_scheme(write_tree):
    root = write_tree({"app.py": 'ENDPOINT = "transcribestreaming.us-east-1.api.aws"\n'})
    assert ids(scan(root, BUILTIN)) == ["aws-transcribe"]


def test_label_key_host_still_supports_a_detected_vendor(write_tree, reg):
    root = write_tree({"app.py": "import openai\n",
                       "k8s/sa.yaml": "metadata:\n  annotations:\n    api.openai.com/role: x\n"})
    r = scan(root, reg)
    assert {e["path"] for e in r["vendors"][0]["evidence"]} == {"app.py", "k8s/sa.yaml"}


def test_yaml_and_sql_comments_do_not_detect(write_tree):
    root = write_tree({"chart/values.yaml": "  # provider: anthropic\n",
                       "db/001.sql": "-- CREATE EXTENSION IF NOT EXISTS vector;\n"})
    assert ids(scan(root, BUILTIN)) == []


def test_sign_in_provider_enum_is_not_azure_openai(write_tree):
    root = write_tree({"auth.py": 'class OAuthProvider(str, Enum):\n    AZURE = "azure"\n',
                       "auth.ts": "enum AuthProvider { Azure = 'azure' }\n"})
    assert ids(scan(root, BUILTIN)) == []


def test_settings_docstring_is_not_a_field(write_tree, reg):
    root = write_tree({"cfg.py": 'class S(BaseSettings):\n    """Notes.\n\n    openai_api_key: unused\n    """\n'
                                 "    debug: bool = False\n"})
    assert ids(scan(root, reg)) == []


def test_app_package_named_example_deeper_in_tree_still_detects(write_tree, reg):
    root = write_tree({"src/example/client.py": "import openai\n"})
    assert ids(scan(root, reg)) == ["openai"]


def test_llm_provider_enum_azure_is_azure_openai(write_tree):
    root = write_tree({"llm/constants.py": 'class LlmProviderNames(str, Enum):\n    AZURE = "azure"\n'})
    assert ids(scan(root, BUILTIN)) == ["azure-openai"]
