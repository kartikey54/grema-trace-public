from grema_trace.walker import classify, iter_files, read_text


def rels(root):
    return [r for r, _p, _k in iter_files(root)]


def test_classify_known_files():
    assert classify("requirements.txt") == "py-req"
    assert classify("requirements-dev.txt") == "py-req"
    assert classify("backend/pyproject.toml") == "pyproject"
    assert classify("poetry.lock") == "py-lock"
    assert classify("uv.lock") == "py-lock"
    assert classify("web/package.json") == "npm-manifest"
    assert classify("package-lock.json") == "npm-lock"
    assert classify("pnpm-lock.yaml") == "npm-lock"
    assert classify("yarn.lock") == "npm-lock"
    assert classify("app/main.py") == "python"
    assert classify("web/src/a.tsx") == "js"
    assert classify("infra/main.tf") == "terraform"
    assert classify("infra/prod.tfvars") == "terraform"
    assert classify(".github/workflows/ci.yml") == "gha"
    assert classify("k8s/deploy.yaml") == "yaml"
    assert classify(".env.example") == "dotenv"
    assert classify("config/prod.env") == "dotenv"
    assert classify("Dockerfile") == "dockerfile"
    assert classify("api.Dockerfile") == "dockerfile"
    assert classify("settings.json") == "config"
    assert classify("nb/explore.ipynb") == "notebook"
    assert classify("web/index.html") == "config"


def test_classify_skips_docs_and_unknown():
    assert classify("README.md") is None
    assert classify("docs/guide.rst") is None
    assert classify("logo.png") is None
    assert classify("LICENSE") is None


def test_classify_skips_own_outputs():
    for name in ("vendor-register.json", "vendor-register.md", "data-flow.mmd", "answers.md",
                 "answers-hscc-ai.md", "answers-generic.json", "grema-trace-summary.md", "grema-trace-summary.json",
                 "grema-trace.yaml"):
        assert classify(f"out/{name}") is None


def test_walk_skips_vendor_dirs(write_tree):
    root = write_tree({
        "app.py": "import openai\n",
        "node_modules/openai/index.js": "x",
        ".git/config": "x",
        ".venv/lib/x.py": "x",
        "myenv/pyvenv.cfg": "home = /usr\n",
        "myenv/lib/site.py": "x",
        "dist/bundle.js": "x",
        ".terraform/providers/x.tf": "x",
        "web/src/main.ts": "x",
    })
    assert rels(root) == ["app.py", "web/src/main.ts"]


def test_walk_is_sorted_and_posix(write_tree):
    root = write_tree({"b/z.py": "", "a/y.py": "", "a.py": ""})
    assert rels(root) == ["a.py", "a/y.py", "b/z.py"]


def test_grematraceignore(write_tree):
    root = write_tree({
        ".grematraceignore": "# comment\nlegacy/\n*.gen.ts\nscripts/one.py\n",
        "legacy/old.py": "",
        "src/api.gen.ts": "",
        "src/api.ts": "",
        "scripts/one.py": "",
        "scripts/two.py": "",
    })
    assert rels(root) == ["scripts/two.py", "src/api.ts"]


def test_read_text_skips_large_and_binary(tmp_path):
    big = tmp_path / "big.py"
    big.write_text("x" * (1024 * 1024 + 1))
    binf = tmp_path / "b.py"
    binf.write_bytes(b"abc\x00def")
    ok = tmp_path / "ok.py"
    ok.write_text("hello\n")
    assert read_text(big) is None
    assert read_text(binf) is None
    assert read_text(ok) == "hello\n"


def test_read_text_tolerates_bad_utf8(tmp_path):
    p = tmp_path / "x.py"
    p.write_bytes(b"caf\xe9 = 1\n")
    assert read_text(p).startswith("caf")


def test_own_evaluation_outputs_are_not_scanned():
    assert classify("out/evaluation.json") is None
    assert classify("out/evaluation.md") is None
    assert classify("out/answers-gc-dadm.json") is None
