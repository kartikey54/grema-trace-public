"""Secrets and source lines must not reach the outputs (review finding H3).

The default outputs carry identifiers only. With --show-snippets, excerpts are redacted and truncated.
Every planted secret below contains the marker LEAK (or is a known token shape); none may appear anywhere.
"""

import json

import pytest

from grema_trace.cli import main
from grema_trace.detectors import SNIPPET_MAX, redact, snippet

# (line, secret fragments that must not survive redaction)
CASES = [
    # the reviewer's leak/ repository
    ('pw = {"password": "LEAK correct horse battery", "host": "api.openai.com"}', ["LEAK", "correct horse"]),
    ('DEEPGRAM_API_KEY = "LEAK passphrase with spaces"', ["LEAK", "passphrase with"]),
    ('headers = {"Authorization": "Basic TEVBS2Jhc2ljYXV0aA=="}; r = requests.post(u)', ["TEVBS2Jhc2ljYXV0aA"]),
    ('sas = "https://acct.blob.core.windows.net/c/f?sv=2021-08-06&se=2030&sig=LEAK%2Bsas%2Fsig%3D&sp=r"', ["LEAK"]),
    ("""gcp: '{"type":"service_account","private_key":"-----BEGIN PRIVATE KEY-----\\nMIIELEAKpemBODY+abc/def\\n"""
     """-----END PRIVATE KEY-----\\n","x":"aiplatform.googleapis.com"}'""", ["MIIE", "LEAK", "pemBODY"]),
    ('    command: ["--datadog-api", "LEAKdd", "--site", "datadoghq.com"]', ["LEAKdd"]),
    ("MONGO_URI=mongodb+srv://u:LEAK@pw@cluster0.mongodb.net/db", ["LEAK", "pw@"]),
    ('s3 = "https://LEAKuser:LEAKpass@api.anthropic.com/v1"', ["LEAK"]),
    ('db = "Server=tcp:x.openai.azure.com;Password=LEAK;"', ["LEAK"]),
    ('c2 = Anthropic(auth="LEAKnotakeyword")', ["LEAK"]),
    ('  url: "https://api.openai.com?token=LEAKqs"', ["LEAK"]),
    ('provider "aws" { region = "ca-central-1" access_key = "AKIALEAKTF0000000000" secret_key = "LEAK/tf+s/abc" }',
     ["AKIALEAK", "LEAK/tf"]),
    ('variable "openai_key" { default = "LEAKtfvar" }', ["LEAK"]),
    ("      - PGPASS=LEAKpg", ["LEAK"]),
    ('  openai: "sk-LEAKk8sKey12345"', ["LEAK"]),
    # beyond the review
    ("token = eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0In0.c2lnbmF0dXJlX2hlcmU", ["eyJhbGci", "c2lnbmF0"]),
    ("creds = ['AKIAIOSFODNN7EXAMPLE', 'wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY']", ["AKIAIOSF", "wJalrXUtn"]),
    ("aws_secret_access_key = wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY", ["wJalrXUtn"]),
    ("gh = 'ghp_0123456789abcdefABCDEF0123456789abcd'", ["ghp_0123"]),
    ("gh = 'github_pat_11ABCDEFG0123456789_abcdefghijklmnopqrstuvwxyz'", ["github_pat_11"]),
    ("slack = 'xoxb-1234567890-abcdefghijkl'", ["xoxb-1234"]),
    ("stripe.api_key = 'sk_live_51Habcdefghijklmnop'", ["sk_live_51H"]),
    ("const s = 'rk_live_51Habcdefghijklmnop'", ["rk_live_51H"]),
    ("client = OpenAI('sk-proj-abcDEF123ghiJKL456mnoPQR')", ["sk-proj-abc"]),
    ("const a = new Anthropic('sk-ant-api03-abcdEFGH1234ijklMNOP')", ["sk-ant-api03"]),
    ("const g = 'AIzaSyA1234567890abcdefghijklmnopqrstu'", ["AIzaSyA1"]),
    ("HF = 'hf_abcdefghijklmnopqrstuvwxyzABCDEF12'", ["hf_abcdef"]),
    ("headers = {'Authorization': 'Bearer abc.def-ghi_jkl'}", ["abc.def-ghi"]),
    ("curl -H 'Authorization: Token 9f8e7d6c5b4a'", ["9f8e7d6c5b4a"]),
    ("DATABASE_URL=postgres://admin:LEAKPW_short9@db.example.co:5432/postgres", ["LEAK"]),
    ("conn = 'Driver={x};Uid=sa;Pwd=LEAKpwd;'", ["LEAK"]),
    ("client_secret: Zx9qL2mP4vR7tY1w", ["Zx9qL2mP"]),
    ('x = "q8Vt2LmZ9pR4sW7nK3bY6"', ["q8Vt2LmZ9pR4"]),
    ("run --api-key LEAKcli --token=LEAKtok", ["LEAK"]),
    ("u = 'https://h.example.com/x?X-Amz-Signature=LEAKamz&X-Amz-Credential=LEAKcred'", ["LEAK"]),
    ('SENTRY_DSN=https://LEAKdsn0123@o1.ingest.sentry.io/1', ["LEAK"]),
    ('"api_key": "has \\"escaped\\" LEAK quotes"', ["LEAK", "escaped"]),
    ('"password": "LEAK unterminated', ["LEAK", "unterminated"]),
]


@pytest.mark.parametrize("line,secrets", CASES)
def test_redact_removes_secret(line, secrets):
    out = redact(line)
    for s in secrets:
        assert s not in out, (line, out)


@pytest.mark.parametrize("line,secrets", CASES)
def test_snippet_is_redacted_and_truncated(line, secrets):
    out = snippet(line * 3)
    assert len(out) <= SNIPPET_MAX
    for s in secrets:
        assert s not in out


def test_redaction_keeps_harmless_context():
    assert redact("import openai") == "import openai"
    assert "api.openai.com" in redact('base_url="https://api.openai.com/v1"')


LEAK_REPO = {
    "requirements.txt": "openai\nanthropic\nlangfuse\n",
    ".env": "\n".join(line for line, _s in CASES if "=" in line and "\n" not in line) + "\n"
            "OPENAI_API_KEY=sk-proj-LEAKAAAA1111bbbb2222cccc3333\nANTHROPIC_API_KEY=\"sk-ant-api03-LEAKBBBB\"\n"
            "DATABASE_URL=postgres://admin:LEAKPW_short9@db.abc.supabase.co:5432/postgres\n"
            "SENTRY_DSN=https://LEAKdsn0123@o1.ingest.sentry.io/1\n",
    "docker-compose.yml": "services:\n  api:\n    image: ghcr.io/x/api\n    environment:\n"
                          "      - OPENAI_API_KEY=LEAKcompose1\n      - LANGFUSE_SECRET_KEY=LEAKlf\n"
                          "      - LANGFUSE_HOST=https://cloud.langfuse.com\n      - PGPASS=LEAKpg\n"
                          '    command: ["--datadog-api", "LEAKdd", "--site", "datadoghq.com"]\n',
    "app/main.py": "import openai\nfrom anthropic import Anthropic\n"
                   'client = openai.OpenAI(api_key="LEAKinlinekey", base_url="https://api.openai.com/v1")\n'
                   'headers = {"Authorization": "Basic TEVBS2Jhc2ljYXV0aA=="}; r = requests.post('
                   '"https://api.deepgram.com/v1/listen", headers=headers)\n'
                   'sas = "https://acct.blob.core.windows.net/c/f?sv=2021-08-06&se=2030&sig=LEAK%2Bsas%2Fsig%3D&sp=r"\n'
                   'pw = {"password": "LEAK correct horse battery", "host": "api.openai.com"}\n',
    "k8s/deploy.yaml": "apiVersion: v1\nkind: Secret\nstringData:\n  openai: \"sk-LEAKk8sKey12345\"\n"
                       "  gcp: '{\"private_key\":\"-----BEGIN PRIVATE KEY-----\\nMIIELEAKpemBODY+abc/def\\n"
                       "-----END PRIVATE KEY-----\\n\",\"x\":\"aiplatform.googleapis.com\"}'\n",
    "infra/main.tf": 'provider "aws" { region = "ca-central-1" access_key = "AKIALEAKTF0000000000" '
                     'secret_key = "LEAK/tf+secret/abc" }\n',
    "secrets-prod-patients/.env.production": "OPENAI_API_KEY=sk-LEAKpathfile12345\n",
}
EXTRA_SECRETS = ["TEVBS2Jhc2ljYXV0aA", "MIIE", "correct horse", "AKIA"]


def _all_outputs(tmp_path, root, snippets):
    flag = ["--show-snippets"] if snippets else []
    texts = {}
    out = tmp_path / ("s" if snippets else "d")
    assert main(["scan", str(root), "--out", str(out), *flag]) == 0
    for name in ("vendor-register.md", "vendor-register.json", "data-flow.mmd"):
        texts[name] = (out / name).read_text()
    if not snippets:
        a, e = tmp_path / "a", tmp_path / "e"
        assert main(["answers", str(root), "--out", str(a)]) == 0
        assert main(["answers", str(root), "--set", "hscc-ai", "--format", "json", "--out", str(a)]) == 0
        assert main(["export", str(root), "--out", str(e)]) == 0
        for p in list(a.iterdir()) + list(e.iterdir()):
            texts[p.name] = p.read_text()
    return texts


@pytest.mark.parametrize("snippets", [False, True])
def test_no_planted_secret_in_any_output(write_tree, tmp_path, snippets):
    root = write_tree(LEAK_REPO)
    texts = _all_outputs(tmp_path, root, snippets)
    for name, text in texts.items():
        for s in ["LEAK", *EXTRA_SECRETS]:
            assert s not in text, (name, s, text[max(0, text.find(s) - 80): text.find(s) + 40])


def test_default_outputs_contain_no_source_line(write_tree, tmp_path):
    root = write_tree(LEAK_REPO)
    texts = _all_outputs(tmp_path, root, snippets=False)
    lines = {ln.strip() for body in LEAK_REPO.values() for ln in body.splitlines() if len(ln.strip()) >= 12}
    for name, text in texts.items():
        for ln in lines:
            assert ln not in text, (name, ln)
    data = json.loads(texts["vendor-register.json"])
    assert data["snippets"] is False
    ev = [e for v in data["vendors"] for e in v["evidence"]]
    assert ev and all(e["match"] == e["value"] for e in ev)


def test_show_snippets_adds_redacted_excerpts(write_tree, tmp_path):
    root = write_tree(LEAK_REPO)
    texts = _all_outputs(tmp_path, root, snippets=True)
    data = json.loads(texts["vendor-register.json"])
    assert data["snippets"] is True
    assert "from anthropic import Anthropic" in texts["vendor-register.md"]


def test_export_hash_paths_hides_directory_and_file_names(write_tree, tmp_path):
    root = write_tree(LEAK_REPO)
    e = tmp_path / "e"
    assert main(["export", str(root), "--hash-paths", "--out", str(e)]) == 0
    for p in e.iterdir():
        text = p.read_text()
        assert "secrets-prod-patients" not in text and "app/main.py" not in text and "deploy.yaml" not in text
    data = json.loads((e / "grema-trace-summary.json").read_text())
    paths = {ev["path"] for v in data["register"]["vendors"] for ev in v["evidence"]}
    assert paths and all(p.startswith("file-") for p in paths)
    assert data["bundle"]["paths_hashed"] is True


@pytest.mark.parametrize("line,secret", [
    ("curl -u admin:s3cr3tpw https://api.example.com", "s3cr3tpw"),
    ("curl --user admin:s3cr3tpw https://api.example.com", "s3cr3tpw"),
    ('cfg = {pw: "Sup3rS3cret!"}', "Sup3rS3cret"),
])
def test_more_review_shapes(line, secret):
    assert secret not in redact(line)


def test_hash_paths_also_hides_paths_inside_reason_text(write_tree, tmp_path):
    root = write_tree({
        "requirements.txt": "google-cloud-speech\n",
        "secret-dir/stt.py": "from google.cloud import speech\nop = client.long_running_recognize(config=c)\n"
                             "r = 'ca-central-1'\n",
        "grema-trace.yaml": "commitments: {ai_zero_retention: true, data_residency: CA}\n",
    })
    e = tmp_path / "e"
    assert main(["export", str(root), "--hash-paths", "--out", str(e)]) == 0
    for p in e.iterdir():
        assert "secret-dir" not in p.read_text(), p.name
