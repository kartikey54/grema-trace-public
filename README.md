# grema-trace

[![ci](https://github.com/kartikey54/grema-trace-public/actions/workflows/ci.yml/badge.svg)](https://github.com/kartikey54/grema-trace-public/actions/workflows/ci.yml)

`grema-trace` scans a repository's code and infrastructure config for the third-party AI and
data-handling services it sends data to (LLM APIs, speech-to-text, vector stores, tracing, error
tracking, analytics, clouds and regions). It joins each one to a registry of 62 vendors' own published
terms (BAA availability, retention, training on inputs, regions), with a source URL and check date on
every fact, and drafts answers to healthcare AI vendor questionnaires with file-and-line evidence.

Real output (trimmed) from the fictional demo repository in [`examples/quillmoor-scribe/`](examples/quillmoor-scribe/),
which promises customers that data stays in Canada:

```
$ grema-trace scan examples/quillmoor-scribe --out register
9 vendors detected: 0 covered, 4 verify, 5 gap. 5 with something said in grema-trace.yaml that nobody was seen to approve. 3 unrecognized to review.

### OpenAI API (LLM): gap
- verify, AGR-3 (declared): Said, not approved: agreement signed, in grema-trace.yaml. Anybody who can edit
  the file can type this; check who approved it.
- gap, RES-5 (registry): A Canadian endpoint or region is in use, but the registry says Canada is
  storage only: processing happens elsewhere. Registry note: Support by region table: "Canada
  ca.api.openai.com Text, Audio, Voice, Image * Storage Yes Processing No".
- gap, RET-2 (declared): Zero-retention commitment, but zero retention is declared not enabled.

### Sentry (error tracking): gap
- gap, RES-1 (detected): Data region outside the Canada commitment: United States.
- `backend/app/telemetry.py:10` Sends default PII (user details, cookies, headers) to the error tracker.
```

It is a starting point for a hospital or enterprise security review, not a finding: read the output,
confirm what it marks for confirmation, and share only the outputs described as shareable below.

- Local, deterministic and offline. No network calls, no telemetry, no LLM calls.
- Reads code and configuration only. It never reads or needs patient data.
- Python 3.10+, standard library plus PyYAML. Apache-2.0 licensed.

Status: v0.3, early, no known production users yet. Detection is regex-based and heuristic; see
[Accuracy](#accuracy) and [docs/known-limitations.md](docs/known-limitations.md). A five-minute
walk-through of every command is in [docs/demo.md](docs/demo.md), and a raw terminal session in
[docs/demo-session.txt](docs/demo-session.txt).

## 60-second quickstart

Install from this repository only. The tool is not on PyPI or npm, so a package with this name there is not ours.

Needs Python 3.10 or newer (`python3 --version`; the macOS system Python 3.9 is too old). With
[uv](https://docs.astral.sh/uv/):

```sh
git clone https://github.com/kartikey54/grema-trace-public && cd grema-trace-public
uvx --from . grema-trace scan examples/quillmoor-scribe --out /tmp/register
```

Or with pip:

```sh
git clone https://github.com/kartikey54/grema-trace-public && cd grema-trace-public
python3 -m venv .venv && .venv/bin/pip install .
.venv/bin/grema-trace scan examples/quillmoor-scribe --out /tmp/register
.venv/bin/grema-trace scan path/to/your/repo --out register
```

That writes three files:

- `vendor-register.md`: the register table, per-vendor reasons, facts with sources, and evidence.
- `vendor-register.json`: the same data, sorted and schema-versioned (`schema_version: "1.0"`).
- `data-flow.mmd`: a Mermaid flowchart from the application to each vendor, grouped by region, edges colored by status.

## What each output contains

| Output | Contains | Shareable? |
|---|---|---|
| `scan` (default): `vendor-register.md`, `vendor-register.json`, `data-flow.mmd` | Scan scope, project-file warnings, vendors, statuses and reasons, registry facts with sources, and evidence as file path, line number, detector and the matched identifier (package, env var name, hostname, module, region string, vendor token or setting name). No source lines. | Yes, after you read it |
| `scan --show-snippets` | The same plus a source excerpt per evidence item, with secret-looking values redacted and cut to 100 characters | **No.** Redaction is heuristic; keep it internal |
| `answers` | Drafted answers citing file paths, line numbers and identifiers; no source lines | Internal draft; send only after review |
| `export` (`grema-trace-summary.md` and `.json`) | The default register and drafted answers in one bundle, no source lines; `--hash-paths` also replaces file paths with hashes | Yes: this and the default register are the outputs meant to be shared |
| `diff` | Added or removed vendors and status changes, plus the scan scope, on standard output | CI log |

Every output states its scan scope: files scanned, files skipped by reason (ignored, binary, over 1 MB,
unreadable), built-in skipped directories, lines cut at 4096 characters, the `.grematraceignore` patterns
in effect and the registry used with its check dates. Identifiers, paths and hostnames can still be
sensitive (an internal hostname, a database host that contains a project id, a directory name such as
`secrets-prod-patients/`); read any output before you share it. Nothing is sent anywhere: see
[SECURITY.md](SECURITY.md).

Then:

```sh
grema-trace answers path/to/repo --out register      # drafts answers to 10 generic due-diligence questions
grema-trace answers path/to/repo --set hscc-ai       # the HSCC AI vendor questions (see Question sets)
grema-trace answers path/to/repo --set gc-dadm       # Directive on Automated Decision-Making, five-state results
grema-trace evaluate path/to/repo                    # native accuracy, fairness and drift checks (exit 1 on a finding)
grema-trace review verify review.jsonl               # check the hash-chained reviewer log
grema-trace export path/to/repo --out summary        # shareable bundle without code excerpts
grema-trace diff --baseline register/vendor-register.json path/to/repo   # exit 1 on a new vendor (for CI)
grema-trace registry validate [registry.yaml]       # check a registry file against the schema
grema-trace --registry my-vendors.yaml scan .       # use another registry
grema-trace --version
```

Output contains no timestamp unless you pass `--stamp`, so the files diff cleanly in git.

## Example output

From the fictional demo in [`examples/quillmoor-scribe/`](examples/quillmoor-scribe/), which declares a
Canada residency commitment, a zero-retention promise and a no-training promise
([full register](examples/quillmoor-scribe/out/vendor-register.md),
[answers](examples/quillmoor-scribe/out/answers.md)):

```
9 vendors detected: 0 covered, 4 verify, 5 gap. 5 with something said in grema-trace.yaml that nobody was seen to approve. 3 unrecognized to review.
```

| Vendor | Category | Regions | Canada region | Status |
|---|---|---|---|---|
| AWS Bedrock | LLM | CA (ca-central-1) | yes | verify |
| OpenAI API | LLM | CA (ca.api.openai.com) | storage only (processing elsewhere) | **gap** |
| Amazon Transcribe | speech-to-text | CA (ca-central-1) | yes | verify (declared; registry fact unknown) |
| Pinecone | vector store | not found in code | unknown, verify with vendor | verify |
| Langfuse Cloud | LLM tracing | US (us.cloud.langfuse.com) | no | **gap** |
| Sentry | error tracking | US (o0.ingest.us.sentry.io) | no | **gap** |
| PostHog Cloud | product analytics | US (us.i.posthog.com) | no | **gap** |
| Intercom | support | not found in code | no | **gap** |
| Amazon Web Services (AWS) | cloud | CA (ca-central-1) | yes | verify (said, not approved) |

(Columns trimmed here; the real table also shows evidence, agreement and retention.) Each vendor gets its
reasons, for example for OpenAI:

```
- verify, AGR-3 (declared): Said, not approved: agreement signed, in grema-trace.yaml. Anybody who can edit
  the file can type this; check who approved it.
- gap, RES-5 (registry): A Canadian endpoint or region is in use, but the registry says Canada is
  storage only: processing happens elsewhere. Registry note: ...
- gap, RET-2 (declared): Zero-retention commitment, but zero retention is declared not enabled.
```

The register also lists settings that send more data than a vendor's defaults (for example
`send_default_pii=True`, full request bodies, session replay with masking off, LLM calls wrapped by a
tracer), identifiers that look like AI services but match no registry entry, and region strings it could
not attribute to a vendor.

## Question sets

`grema-trace answers` drafts answers to a question set: `generic` (ten questions written for this tool),
`hscc-ai` (HSCC Third-Party AI Risk and Supply Chain Transparency Guide, Appendix G, April 2026, 101
questions), `chcanys-ai` (CHCANYS AI Vendor Vetting, 33 questions) or `gc-dadm` (the Government of
Canada Directive on Automated Decision-Making, 27 requirements, with five-state results and confidence;
see [docs/evaluate-and-review.md](docs/evaluate-and-review.md)). List them with
`grema-trace answers --list-sets`, or pass your own YAML file to `--set`. Add `--format json` for data.

Each question is marked `evidence` (drafted from file-and-line evidence and sourced registry facts),
`declared` (relies on `grema-trace.yaml`, marked "needs human confirmation") or `policy` (not answerable
from code; no draft). The document opens with that coverage count. Of the 101 HSCC questions, 11 are
evidence-backed, 1 declared and 89 policy-only (12 of the 94 that go to a vendor get a draft): the tool covers only the AI vendor and data-handling
slice of a security review, and never states that the company complies with anything. Third-party
question wording is not copied; each question is referenced by its source number with a paraphrase.
Details, sources and reuse terms: [docs/question-sets.md](docs/question-sets.md).
Example: [Quillmoor with the HSCC set](examples/quillmoor-scribe/out/answers-hscc-ai.md).

## Run it yourself, share only the summary

`grema-trace export path/to/repo --set hscc-ai --out summary` writes `grema-trace-summary.md` and
`grema-trace-summary.json`: the register and drafted answers with file paths, line numbers and the
identifier that matched (package, env var name, hostname, region), and no source lines. Add `--hash-paths`
to replace file paths with stable hashes. A company can run it locally and send only the bundle, without
granting repository access. Exactly what it contains and leaves out: [docs/local-run.md](docs/local-run.md).

## How status is computed

Each detected vendor gets **covered**, **verify** or **gap** from a fixed set of rules
([docs/status-rules.md](docs/status-rules.md), each rule tested):

- **Agreement**: no agreement offered and none declared signed is a gap; offered but not declared signed,
  or unknown, is verify; declared signed is "said, not approved", which is also verify.
- **Residency** (if you declare `data_residency`): a detected or declared region outside the commitment is
  a gap; no region found is verify (or a gap when the registry says no Canadian region exists). A declared
  region that contradicts the code or the registry is a gap.
- **Zero retention** and **training** (if you declare those commitments): checked for LLM and speech
  vendors against declarations, registry defaults and calls to modes that store data. A registry
  `zero_retention: default` alone is verify, because many vendors store data in batch or asynchronous
  modes.

An unknown registry fact never passes a rule, and neither does a statement in `grema-trace.yaml`: anybody who
can edit the file can type it. It is shown as "said, not approved" and stays open, the headline counts it, and
the drafted answers mark it "needs human confirmation". Every vendor needs an agreement, and no scan can see
one, so **a scan alone never shows a vendor as covered**. To see who approved a statement, run
`python scripts/approvals.py OWNER/REPO --approver LOGIN`. It is a separate script because it asks GitHub; the
scan itself stays offline. With no commitments declared, the register says that the
residency, retention and training rules were not evaluated.

Declarations live in `grema-trace.yaml` at the root of the scanned repository:

```yaml
commitments:
  data_residency: CA
  ai_zero_retention: true
  no_training: true
vendors:
  openai: {agreement_signed: true, zero_retention_enabled: false, training_opt_out: true}
  intercom: {phi: false}     # receives no patient data
```

The file is checked strictly: duplicate keys, unknown keys (a typo such as `data_residancy`) and vendor
ids missing from the registry stop the run with exit code 2. `--lenient` turns them into warnings, which
then appear at the top of every output, and no vendor is reported as covered.

## What gets scanned

Python (`requirements*.txt`, `pyproject.toml`, Poetry/uv/PDM/Pipfile lockfiles, imports), JavaScript and
TypeScript (`package.json`, npm/yarn/pnpm lockfiles, `import`/`require`), env files and env references
(`.env*`, `os.environ`, `os.getenv`, `process.env`, `import.meta.env`, pydantic `BaseSettings` fields),
dynamic imports (`importlib.import_module`, `__import__`, `import()`), hostnames and URLs in code and config,
providers reached through frameworks (LangChain, LlamaIndex, Vercel AI SDK and Pipecat provider packages and
modules, provider enums such as `class LLMProvider`, `provider: "anthropic"` settings, and LiteLLM-style
`"bedrock/model"` strings when a routing framework is present), `CREATE EXTENSION vector` in code and
`.sql` files, Terraform (providers, resource types, module sources, regions), Kubernetes manifests, Helm values
and docker-compose (images, env), Dockerfiles, GitHub Actions workflows, Jupyter notebook code cells and
HTML (script tags). It skips `node_modules`,
`.git`, virtualenvs, build output, Markdown and other docs, binary files and files over 1 MB, and examines
only the first 4096 characters of each line. Add gitignore-style patterns to `.grematraceignore` to skip
more. Every output lists what was skipped.

Matching is conservative. A vendor needs an identifier that is specific to it; identifiers shared by
several vendors (the `openai` package is used for both OpenAI and Azure OpenAI) only count once something
specific is found, and otherwise are listed for review. Unknown AI-looking packages, env vars and hosts go
to an "unrecognized, review" list instead of being guessed. Weak evidence never detects a vendor on its
own: anything in tests, fixtures or examples, packages seen only in a lockfile (often transitive),
container images of SaaS vendors (often self-hosted), hostnames in Dockerfiles (build-time downloads), env
vars pointing at a local or in-cluster URL, env var names outside an env-read position, and region strings.
An env var such as `OPENAI_BASE_URL` set to another vendor's host credits that vendor.

Frameworks and gateways that pick the provider at runtime (LiteLLM, LangChain, LlamaIndex, Vercel AI SDK,
Pipecat, Vercel AI Gateway, OpenRouter, a configurable OpenAI base URL) are listed in their own section of
the register: only providers named in code or config can be detected, so a deployment may use others.

Detect-only entries (`src/grema_trace/registry/detect-only.yaml`, currently empty: all earlier entries now
have researched facts) are marked "(detect-only)" in the register, have every fact unknown, and are always
at best "verify" (rule REG-1). They load only with the built-in registry. Routing products (OpenRouter,
Vercel AI Gateway, Portkey, Cloudflare AI Gateway) carry `routes_to_other_providers: true` and the register
notes that the underlying provider's terms also apply. LiteLLM is self-hosted software, so it is reported
under "Frameworks and gateways" rather than as a vendor. The extra detection identifiers in `src/grema_trace/registry/detect-extras.yaml`
(framework packages, provider names, patterns) are merged into any registry whose vendor ids match,
including one passed with `--registry`. Full-line comments are skipped.

## What it does not do

- It is not legal advice, a certification, an audit opinion or a compliance attestation. "covered" means
  the rules passed on the information available, nothing more.
- Detection is heuristic. It can miss vendors (called through a generic HTTP client, configured only in a
  secrets manager or vendor console, loaded by a tag manager, or written in languages beyond Python and
  JS/TS), and it can misattribute (a self-hosted Langfuse uses the same env names as Langfuse Cloud).
- It does not read trailing comments, settings classes other than pydantic `BaseSettings`, or calls that
  rely on a default region; a "Canada" result means no non-Canadian region
  was found, not that none exists.
- It cannot tell whether patient data actually reaches a vendor, or where a vendor processes as opposed
  to stores data, unless the registry says so.
- Registry facts are a snapshot with sources and check dates. Vendors change terms; re-verify before you
  rely on them.
- Statements in `grema-trace.yaml` are never taken as proof, but they do change what is shown: a gap that
  somebody says is settled reads "verify", not "gap". A repository can ship its own file, so read it.
- Redaction of `--show-snippets` excerpts is pattern-based and can miss a secret in an unusual shape,
  which is why excerpts are off by default.

More, including what was deliberately left out of this release: [docs/known-limitations.md](docs/known-limitations.md).

## Accuracy

Measured on 10 public open-source AI applications (5 Python, 5 TypeScript/JavaScript, including a medical
scribe and two voice-agent platforms) against ground truth read by hand from their code: over the 36
registry vendors, precision went from 0.88 to 0.97 and recall from 0.85 to 0.97 after the fixes the
evaluation prompted. Ten repositories and one reviewer are a small sample, and the fixes were tuned on the
same repositories, so treat these numbers as an upper bound for unseen code. Method, per-repository
results, remaining misses and scan times: [docs/recall-eval-2026-11.md](docs/recall-eval-2026-11.md).
Vendors the registry lacks, ranked by how often they appeared: [docs/registry-gaps.md](docs/registry-gaps.md).

## Adding a vendor to the registry

See [CONTRIBUTING.md](CONTRIBUTING.md) for the sourcing rules (vendor's own page, verbatim quotes,
conservative values when in doubt) and the corrections log.

The registry is `src/grema_trace/registry/vendors.yaml`, validated against
`src/grema_trace/registry/schema.json`. Each entry:

```yaml
- id: examplevendor               # lowercase, dashes
  name: Example Vendor
  category: llm                   # llm speech vector tracing errors analytics support cloud other
  detect:
    packages: {python: [examplevendor], npm: ["@examplevendor/sdk"]}   # npm entries may use "@scope/*"
    imports: [examplevendor, "from examplevendor"]
    hosts: [api.examplevendor.com, "*.region.examplevendor.com"]
    env: [EXAMPLEVENDOR_API_KEY]
    terraform: [examplevendor_]   # provider names or resource-type prefixes
    k8s_images: [examplevendor/agent]
  facts:                          # all seven are required; value may be "unknown"
    baa_available:      {value: "yes", source_url: "https://...", checked: "2026-11-13", note: "quote"}
    zero_retention:     {value: on_request, source_url: "https://...", checked: "2026-11-13"}
    default_retention:  {value: "30 days", source_url: "https://...", checked: "2026-11-13"}
    trains_on_inputs_default: {value: "no", source_url: "https://...", checked: "2026-11-13"}
    regions:            {value: [United States, Canada], source_url: "https://...", checked: "2026-11-13"}
    canada_region:      {value: "yes", source_url: "https://...", checked: "2026-11-13"}
    subprocessor_page:  {value: "https://...", source_url: "https://...", checked: "2026-11-13"}
```

Use identifiers that only this vendor uses. Then run `grema-trace registry validate`, add a test in
`tests/`, and run `UPDATE_GOLDEN=1 pytest tests/test_golden.py` if the demo output changes. The research
behind the shipped facts, with caveats per vendor, is in `registry-research/`.

## Development

```sh
uv venv && uv pip install -e '.[dev]'
.venv/bin/pytest -q && .venv/bin/ruff check .
```

## Roadmap

- Test recall against 10 public health-AI repositories with hand-built ground truth.
- More vendors and a published, versioned registry.
- More languages (Go, Java, Ruby) and secret-manager references.
- Distinguish storage from processing region where code shows it.

## License

Apache-2.0. See [LICENSE](LICENSE).
