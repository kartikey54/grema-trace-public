# Demo: a walk through the Quillmoor fixture

This page runs every grema-trace command on [`examples/quillmoor-scribe/`](../examples/quillmoor-scribe/),
a fictional AI medical scribe, and explains what each output says and why. It takes about five minutes.
A raw terminal transcript of the same session is in [demo-session.txt](demo-session.txt).

Quillmoor does not exist. Its code is a non-functional stub with placeholder keys, written so the scanner
has something realistic to read: a React app records a visit, a FastAPI backend on AWS `ca-central-1`
transcribes it, drafts a note with an LLM, looks up prior visits in a vector store, and reports errors,
traces and analytics to third-party tools.

## 1. Install

Needs Python 3.10 or newer (`python3 --version`; macOS ships 3.9, which is too old).

```sh
git clone https://github.com/kartikey54/grema-trace-public && cd grema-trace
python3 -m venv .venv && .venv/bin/pip install .     # or: uvx --from . grema-trace ...
export PATH="$PWD/.venv/bin:$PATH"
grema-trace --version                                 # grema-trace 0.3.0
```

The only runtime dependency is PyYAML. Nothing below makes a network call.

## 2. What the company says it promised

`grema-trace.yaml` at the root of the scanned repository holds declarations: commitments the company has
made to customers, and what it says it has signed or configured per vendor.

```yaml
commitments:
  data_residency: CA          # "stored and processed in Canada"
  ai_zero_retention: true     # "AI vendors keep no copies of visit data"
  no_training: true           # "visit data is never used to train models"
vendors:
  openai:
    agreement_signed: true
    zero_retention_enabled: false   # approved, never switched on
    training_opt_out: true
  # aws, aws-transcribe, pinecone, sentry: see the file
```

The tool checks code against these promises. It never treats a declaration as proof: anything that
relies on one stays open as "said, not approved" and, in drafted answers, "[needs human confirmation]".

## 3. Scan

```sh
grema-trace scan examples/quillmoor-scribe --out register
```

```
9 vendors detected: 0 covered, 4 verify, 5 gap. 5 with something said in grema-trace.yaml that nobody was seen to approve. 3 unrecognized to review.
Wrote register/vendor-register.md, register/vendor-register.json, register/data-flow.mmd
```

`vendor-register.md` opens with the scan scope (19 files scanned, nothing skipped, registry version and
fact check dates) and a table. Statuses come from fixed rules in [status-rules.md](status-rules.md):

| Vendor | Status | Main reason |
|---|---|---|
| AWS Bedrock | verify | BAA offered but not declared signed; zero retention offered, not declared enabled |
| OpenAI API | **gap** | `ca.api.openai.com` is used, but OpenAI's own residency table says Canada is storage only, processing elsewhere (RES-5); zero retention promised but declared not enabled (RET-2) |
| Amazon Transcribe | verify (declared; registry fact unknown) | zero retention is declared enabled, but the registry could not confirm a zero-retention option |
| Pinecone | verify | no processing region attributed to it; an unattributed `us-east-1` sits in the same file |
| Langfuse Cloud | **gap** | US host `us.cloud.langfuse.com` against a Canada commitment; BAA offered, not declared signed |
| Sentry | **gap** | US ingest host |
| PostHog Cloud | **gap** | US host `us.i.posthog.com`; session recording with input masking off |
| Intercom | **gap** | registry says no Canadian region (RES-3); BAA offered on enterprise plans only, not declared signed |
| AWS | verify (said, not approved) | all regions found are `ca-central-1`, but the signed BAA is only somebody's word |

Each vendor section lists its reasons, the registry facts with source URL and check date, and the
evidence as file, line, detector and matched identifier. For OpenAI:

```
- verify, AGR-3 (declared): Said, not approved: agreement signed, in grema-trace.yaml. Anybody who can edit
  the file can type this; check who approved it.
- gap, RES-5 (registry): A Canadian endpoint or region is in use, but the registry says Canada is
  storage only: processing happens elsewhere. Registry note: Support by region table: "Canada
  ca.api.openai.com Text, Audio, Voice, Image * Storage Yes Processing No".
- gap, RET-2 (declared): Zero-retention commitment, but zero retention is declared not enabled.
- verify, TRN-1 (declared): Said, not approved: inputs are not used for training, in grema-trace.yaml. Anybody
  who can edit the file can type this; check who approved it.
```

That first gap is the kind of thing a manual review tends to miss: the code points at a Canadian
endpoint, and only the vendor's residency table shows that processing happens elsewhere.

The register also flags settings that send more data than a vendor's defaults. For Sentry:

```
- `backend/app/telemetry.py:10` Sends default PII (user details, cookies, headers) to the error tracker. `send_default_pii`
- `backend/app/telemetry.py:10` Sends full request bodies to the error tracker. `max_request_body_size always`
- `web/src/main.tsx:9` Session replay with text or input masking turned off. `replay masking off`
```

For Langfuse it notes that the OpenAI client is wrapped by `langfuse.openai`, so prompts and completions
land in traces by default.

Two lists end the register. **Unrecognized, review**: `voyageai` (package, import and `VOYAGE_API_KEY`)
looks like an AI service but has no registry entry, so it is listed, not guessed. **Region strings not
attributed to a vendor**: `us-east-1` in `backend/app/vectors.py:13`, which configures the Pinecone index
(`ServerlessSpec(cloud="aws", region="us-east-1")`) and is worth checking against the Canada commitment.

`data-flow.mmd` is a Mermaid flowchart: the application on the left, vendors grouped by region (Canada,
United States, region not determined), edges labelled covered, verify or gap. Paste it into any Mermaid
renderer, or view it on GitHub.

`vendor-register.json` has the same data, sorted and with `schema_version: "1.0"`.

## 4. Draft questionnaire answers

```sh
grema-trace answers --list-sets
grema-trace answers examples/quillmoor-scribe --set hscc-ai --out register
```

This drafts answers to Appendix G of the HSCC *Third-Party AI Risk and Supply Chain Transparency Guide*
(April 2026). The document opens with its coverage, which is deliberately honest:

```
Coverage: 101 questions. 11 evidence-backed (drafted from scan evidence and registry facts), 1 declared
(rely on grema-trace.yaml, **[needs human confirmation]**), 89 policy-only (not answerable from code).
```

Policy-only questions (governance, clinical validation, bias, contracts) get "Not answerable from code;
answer from your policies." Evidence-backed ones get a per-vendor draft with sources. For question 2.10
(retention):

```
- **OpenAI API** (LLM): Default retention: up to 30 days (abuse monitoring logs); application state for
  stateful features until deleted; source: https://developers.openai.com/api/docs/guides/your-data
  (checked 2026-11-13); Zero-retention option: on request; source: ... Declared zero retention not
  enabled **[needs human confirmation]**
```

Other sets: `chcanys-ai` (CHCANYS AI Vendor Vetting, 4 of 33 evidence-backed) and `generic` (ten questions
written for this tool). Question wording is paraphrased, not copied; see [question-sets.md](question-sets.md).

## 5. Share a summary without sharing the code

```sh
grema-trace export examples/quillmoor-scribe --set hscc-ai --hash-paths --out summary
```

`summary/grema-trace-summary.md` and `.json` bundle the register and the drafted answers with no source
lines; `--hash-paths` replaces file paths with stable hashes (`file-a3046da0d1.example:3`). A company can
run this itself and send only the bundle. Identifiers such as hostnames can still be sensitive: read it
first ([local-run.md](local-run.md)).

## 6. Catch a new vendor in CI

```sh
grema-trace diff --baseline register/vendor-register.json examples/quillmoor-scribe   # exit 0
echo 'import anthropic' >> examples/quillmoor-scribe/backend/app/llm.py               # a new LLM vendor
grema-trace diff --baseline register/vendor-register.json examples/quillmoor-scribe   # exit 1
```

```
Changes not in the approved baseline (1):
+ anthropic (Anthropic API): new vendor, status gap
```

Commit the baseline JSON and run `diff` in CI; a pull request that adds an unregistered vendor fails until
someone updates the register. Workflow example: [ci-example.md](ci-example.md). Revert the fixture
afterwards with `git checkout examples/quillmoor-scribe`.

## What this demo does not show

Detection is regex-based and heuristic (measured precision and recall about 0.97 on 10 public apps, an
upper bound; see [recall-eval-2026-11.md](recall-eval-2026-11.md)). Registry facts are a dated snapshot.
None of the output is legal advice or a compliance statement. See [known-limitations.md](known-limitations.md).
