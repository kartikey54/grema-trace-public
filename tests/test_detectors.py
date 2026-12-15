from grema_trace.detectors import extract


def vals(hits, kind):
    return sorted({h.value for h in hits if h.kind == kind})


def find(hits, kind, value):
    return [h for h in hits if h.kind == kind and h.value == value]


# ---- Python dependencies ---------------------------------------------------

def test_requirements_txt():
    text = "# deps\nopenai==1.52.0\nlangfuse[openai]>=2\nSentry_SDK ~= 2.1\n-r base.txt\ngit+https://x/y\n"
    hits = extract("requirements.txt", "py-req", text)
    assert vals(hits, "py_pkg") == ["langfuse", "openai", "sentry-sdk"]
    h = find(hits, "py_pkg", "openai")[0]
    assert (h.path, h.line, h.detector) == ("requirements.txt", 2, "python-deps")


def test_pyproject_pep621_and_poetry():
    text = (
        "[project]\nname = 'x'\nkeywords = [\"llm\", \"posthog\"]\n"
        "dependencies = [\n  \"uvicorn[standard]>=0.30\",\n  \"openai>=1\",\n"
        "  \"deepgram-sdk==3.*\",\n]\n"
        "[tool.poetry.dependencies]\npython = \"^3.11\"\npinecone-client = \"^3\"\n"
        "[tool.ruff]\nline-length = 100\n"
    )
    hits = extract("pyproject.toml", "pyproject", text)
    assert vals(hits, "py_pkg") == ["deepgram-sdk", "openai", "pinecone-client", "uvicorn"]


def test_python_lockfiles():
    text = '[[package]]\nname = "openai"\nversion = "1.0"\n\n[[package]]\nname = "httpx"\n'
    hits = extract("uv.lock", "py-lock", text)
    assert vals(hits, "py_pkg") == ["httpx", "openai"]
    assert find(hits, "py_pkg", "openai")[0].detector == "python-lock"


# ---- Python code -----------------------------------------------------------

def test_python_imports():
    text = "import os, sentry_sdk\nfrom openai import OpenAI\nfrom langfuse.decorators import observe\n" \
           "  import deepgram as dg\nfrom . import local\n"
    hits = extract("app/main.py", "python", text)
    assert vals(hits, "py_import") == ["deepgram", "langfuse.decorators", "langfuse.decorators.observe", "openai",
                                       "openai.OpenAI", "os", "sentry_sdk"]
    assert find(hits, "py_import", "openai")[0].line == 2


def test_python_env_refs():
    text = 'k = os.environ["OPENAI_API_KEY"]\nh = os.getenv("LANGFUSE_HOST", "x")\n' \
           'g = os.environ.get("GROQ_API_KEY")\nMAX_TOKENS = 5\n'
    hits = extract("app/cfg.py", "python", text)
    env = {h.value: h for h in hits if h.kind == "env"}
    assert {"OPENAI_API_KEY", "LANGFUSE_HOST", "GROQ_API_KEY", "MAX_TOKENS"} <= set(env)
    assert env["GROQ_API_KEY"].context is True
    assert env["MAX_TOKENS"].context is False


# ---- JS / TS ---------------------------------------------------------------

def test_package_json():
    text = '{\n  "name": "web",\n  "dependencies": {\n    "posthog-js": "^1.0",\n    "@sentry/react": "8"\n' \
           '  },\n  "devDependencies": {"vitest": "1"}\n}\n'
    hits = extract("web/package.json", "npm-manifest", text)
    assert vals(hits, "npm_pkg") == ["@sentry/react", "posthog-js", "vitest"]
    assert find(hits, "npm_pkg", "posthog-js")[0].line == 4


def test_package_json_invalid_is_ignored():
    assert extract("package.json", "npm-manifest", "{not json") == []


def test_npm_lockfiles():
    lock = '{"packages": {"": {}, "node_modules/posthog-js": {}, "node_modules/@sentry/react": {}}}'
    assert vals(extract("package-lock.json", "npm-lock", lock), "npm_pkg") == ["@sentry/react", "posthog-js"]
    yarn = '"posthog-js@^1.0":\n  version "1.0"\n"@sentry/react@^8", "@sentry/react@^8.1":\n  version "8"\n'
    assert vals(extract("yarn.lock", "npm-lock", yarn), "npm_pkg") == ["@sentry/react", "posthog-js"]
    pnpm = "packages:\n  /posthog-js@1.2.3:\n    x: 1\n  '@sentry/react@8.0.0':\n    y: 2\n"
    assert vals(extract("pnpm-lock.yaml", "npm-lock", pnpm), "npm_pkg") == ["@sentry/react", "posthog-js"]


def test_js_imports():
    text = (
        "import posthog from 'posthog-js'\n"
        'import * as Sentry from "@sentry/react";\n'
        "const x = require('openai/resources')\n"
        "const y = await import(\"@intercom/messenger-js-sdk\")\n"
        "import './local'\nimport fs from 'node:fs'\n"
        "export { a } from 'langfuse'\n"
    )
    hits = extract("web/src/a.ts", "js", text)
    assert vals(hits, "js_import") == ["@intercom/messenger-js-sdk", "@sentry/react", "langfuse",
                                       "openai", "posthog-js"]


def test_js_env_refs():
    text = "const k = process.env.OPENAI_API_KEY\nconst h = import.meta.env.VITE_POSTHOG_HOST\n" \
           "const j = process.env['SENTRY_DSN']\n"
    env = {h.value: h for h in extract("a.ts", "js", text) if h.kind == "env"}
    assert set(env) == {"OPENAI_API_KEY", "VITE_POSTHOG_HOST", "SENTRY_DSN"}
    assert all(h.context for h in env.values())


# ---- hosts -----------------------------------------------------------------

def test_hosts_and_url_hosts():
    text = 'BASE = "https://api.openai.com/v1"\nDSN = "https://abc@o1.ingest.us.sentry.io/12"\n' \
           "client.chat.completions.create()\nhost: api.deepgram.com\n"
    hits = extract("x.py", "python", text)
    hosts = vals(hits, "host")
    assert "api.openai.com" in hosts and "o1.ingest.us.sentry.io" in hosts and "api.deepgram.com" in hosts
    assert vals(hits, "url_host") == ["api.openai.com", "o1.ingest.us.sentry.io"]


def test_matched_text_is_truncated():
    text = "x = 'https://api.openai.com/" + "a" * 500 + "'\n"
    h = extract("x.py", "python", text)[0]
    assert len(h.match) <= 120


# ---- dotenv / yaml / docker / GHA -----------------------------------------

def test_dotenv():
    text = "# comment\nOPENAI_API_KEY=\nexport DEEPGRAM_API_KEY=abc\nLANGFUSE_HOST=https://us.cloud.langfuse.com\n"
    hits = extract(".env.example", "dotenv", text)
    env = {h.value: h for h in hits if h.kind == "env" and h.context}
    assert set(env) == {"OPENAI_API_KEY", "DEEPGRAM_API_KEY", "LANGFUSE_HOST"}
    assert env["DEEPGRAM_API_KEY"].detector == "env-file"
    assert "us.cloud.langfuse.com" in vals(hits, "host")


def test_yaml_k8s_env_and_images():
    text = (
        "spec:\n  containers:\n    - name: api\n"
        "      image: 1234.dkr.ecr.ca-central-1.amazonaws.com/scribe-api:1.4.2\n"
        "      env:\n        - name: OPENAI_API_KEY\n          valueFrom: {}\n"
        "        - name: AWS_REGION\n          value: ca-central-1\n"
    )
    hits = extract("k8s/api.yaml", "yaml", text)
    assert vals(hits, "image") == ["1234.dkr.ecr.ca-central-1.amazonaws.com/scribe-api:1.4.2"]
    env = {h.value for h in hits if h.kind == "env" and h.context}
    assert {"OPENAI_API_KEY", "AWS_REGION"} <= env
    regions = [h for h in hits if h.kind == "region"]
    assert sorted({h.value for h in regions}) == ["ca-central-1"]
    assert {h.line for h in regions} == {4, 9}


def test_compose_env_forms():
    text = "services:\n  api:\n    environment:\n      - SENTRY_DSN=${SENTRY_DSN}\n      PINECONE_API_KEY: x\n"
    env = {h.value for h in extract("docker-compose.yml", "yaml", text) if h.kind == "env" and h.context}
    assert {"SENTRY_DSN", "PINECONE_API_KEY"} <= env


def test_dockerfile():
    text = "FROM --platform=linux/amd64 python:3.12-slim AS base\nENV OPENAI_BASE_URL=x\n"
    hits = extract("Dockerfile", "dockerfile", text)
    assert vals(hits, "image") == ["python:3.12-slim"]
    assert "OPENAI_BASE_URL" in {h.value for h in hits if h.kind == "env" and h.context}


def test_gha_actions_and_secrets():
    text = (
        "jobs:\n  deploy:\n    steps:\n      - uses: actions/checkout@v4\n"
        "      - uses: aws-actions/configure-aws-credentials@v4\n        with:\n"
        "          aws-region: ca-central-1\n"
        "      - uses: getsentry/action-release@v1\n        env:\n"
        "          SENTRY_AUTH_TOKEN: ${{ secrets.SENTRY_AUTH_TOKEN }}\n"
    )
    hits = extract(".github/workflows/deploy.yml", "gha", text)
    assert vals(hits, "action") == ["actions/checkout", "aws-actions/configure-aws-credentials",
                                    "getsentry/action-release"]
    assert "SENTRY_AUTH_TOKEN" in vals(hits, "env")
    assert vals(hits, "region") == ["ca-central-1"]


# ---- terraform --------------------------------------------------------------

def test_terraform():
    text = (
        'terraform {\n  required_providers {\n    aws = { source = "hashicorp/aws" }\n  }\n}\n'
        'provider "aws" {\n  region = "ca-central-1"\n}\n'
        'resource "aws_s3_bucket" "audio" {}\n'
        'data "aws_iam_policy_document" "x" {}\n'
        'module "eks" {\n  source = "terraform-aws-modules/eks/aws"\n}\n'
    )
    hits = extract("infra/main.tf", "terraform", text)
    tf = vals(hits, "tf")
    assert {"aws", "aws_s3_bucket", "aws_iam_policy_document", "hashicorp/aws",
            "terraform-aws-modules/eks/aws"} <= set(tf)
    assert [h.line for h in find(hits, "tf", "aws")] == [3, 6]
    r = [h for h in hits if h.kind == "region"]
    assert [(h.value, h.line, h.geo) for h in r] == [("ca-central-1", 7, "CA")]


def test_regions_not_extracted_twice_per_line():
    hits = extract("x.yaml", "yaml", "a: us-east-1 us-east-1\n")
    assert len([h for h in hits if h.kind == "region"]) == 1


def test_crlf_and_line_numbers():
    hits = extract("requirements.txt", "py-req", "httpx\r\nopenai\r\n")
    assert find(hits, "py_pkg", "openai")[0].line == 2


# ---- secret redaction in evidence ------------------------------------------

def test_secret_values_are_redacted_in_evidence():
    text = "OPENAI_API_KEY=sk-proj-abcdefghijklmnopqrstuvwxyz0123456789\n" \
           "SENTRY_DSN=https://0123456789abcdef0123456789abcdef@o1.ingest.us.sentry.io/1\n" \
           "LANGFUSE_SECRET_KEY: 'lf_sk_1234567890'\n"
    hits = extract(".env", "dotenv", text)
    for h in hits:
        assert "sk-proj-abc" not in h.match
        assert "0123456789abcdef0123456789abcdef" not in h.match
        assert "lf_sk_1234567890" not in h.match
    dsn = [h for h in hits if h.value == "SENTRY_DSN"][0]
    assert "ingest.us.sentry.io" in dsn.raw      # kept for matching, never written out


def test_env_reference_values_are_kept():
    hits = extract("docker-compose.yml", "yaml", "      - OPENAI_API_KEY=${OPENAI_API_KEY}\n")
    assert "${OPENAI_API_KEY}" in hits[0].raw


def test_more_secret_shapes_are_redacted():
    from grema_trace.detectors import snippet
    line = ('h = {"Authorization": "Bearer gsk_abcdefghijklmnopqrstuv123"}; '
            'g = "AIzaSyA1234567890abcdefghijklmnopqrstuvw"; j = "eyJhbGciOi.eyJzdWIiOi.SflKxwRJSM"; '
            's = "xoxb-123456789-abcdef"; pass: "hunter2hunter2"')
    out = snippet(line)
    for secret in ("gsk_abc", "AIzaSy", "eyJhbGci", "xoxb-1234", "hunter2"):
        assert secret not in out, secret


def test_redaction_happens_before_truncation():
    from grema_trace.detectors import snippet
    out = snippet("x" * 100 + " OPENAI_API_KEY=" + "Q" * 60, 116)
    assert "QQQQ" not in out


def test_attribute_access_is_not_a_hostname():
    from grema_trace.detectors import extract
    hits = extract("a.py", "python", "x = self.client.chat\nurl = 'api.vendor.com'\n")
    assert [h.value for h in hits if h.kind == "host"] == ["api.vendor.com"]
