# Recall and precision on 10 real applications (November 2026)

Until this evaluation grema-trace had only been run on its own fictional fixture. This page records how
well it found the vendors in 10 real, public, open-source AI applications, what was changed as a result,
and what it still misses.

## Method

1. **Repositories.** Ten permissively licensed applications (not SDKs) that call AI vendors, chosen for
   variety: 5 Python and 5 TypeScript/JavaScript, two healthcare or voice products (a medical scribe and
   two voice-agent platforms), sizes from 170 to 9,300 scanned files, and deployment config in
   docker-compose, Helm and Terraform. Each was shallow-cloned (`git clone --depth 1`). No code from them
   was run and no dependencies were installed.
2. **Ground truth, independent of the tool.** For each repository a reviewer read the dependency
   manifests, env examples, settings, compose/Helm/Terraform files and code (grep only, without looking at
   the tool's output) and listed every external vendor the application can send data to: default or
   optional, directly or through a framework or gateway (LiteLLM, LangChain, the Vercel AI SDK, Pipecat,
   OpenRouter, an OpenAI-compatible base URL). Excluded: tests, docs, self-hosted software (Ollama, a local
   Qdrant or Chroma container, local Whisper), and inbound data-source connectors (an app that pulls
   Zendesk tickets is not sending data to Zendesk in the sense the register cares about).
   Scoring rules applied consistently: a vendor SDK whose endpoint is configurable counts (the app can be
   pointed at the vendor's cloud, for example Qdrant); any AWS, GCP or Azure service or deployment
   template counts as that cloud; Google Tag Manager counts as Google Analytics; pgvector counts when the
   application's own code or scripts use the extension.
3. **Scoring.** Precision and recall are computed over the 36 researched registry vendors only: a
   detected registry vendor in the ground truth is a true positive, one not in it a false positive, and a
   ground-truth registry vendor not detected a false negative. Detect-only entries and frameworks are
   scored separately below.
4. **Before and after.** "Before" is `main` at `97da244`; "after" is the `recall-eval` branch. Both were
   scored against the same final ground truth.

### Ground truth revisions

Three items were added to the ground truth after the "after" run surfaced evidence the reviewer had
missed. Each was confirmed by reading the code, and each applies to both the before and after scores:
dograh can reach Anthropic (Anthropic model ids routed through OpenRouter), onyx supports Mistral (a
LiteLLM provider constant used in `multi_llm.py`), and LibreChat's own search service runs
`CREATE EXTENSION vector` (pgvector).

## Repositories

| Repository | Language | Domain | Commit | License | Files scanned | Deploy config |
|---|---|---|---|---|---|---|
| [bloodworks-io/phlox](https://github.com/bloodworks-io/phlox) | Python + React | medical scribe | `70467f0874be` | MIT | 531 | docker-compose |
| [zylon-ai/private-gpt](https://github.com/zylon-ai/private-gpt) | Python | RAG | `9d37a133f1d5` | Apache-2.0 | 997 | Dockerfile |
| [bolna-ai/bolna](https://github.com/bolna-ai/bolna) | Python | voice agents | `b0076c0a7041` | MIT | 355 | docker-compose |
| [dograh-hq/dograh](https://github.com/dograh-hq/dograh) | Python + Next.js | voice agents | `6f02a9c02d0a` | BSD-2-Clause | 1,704 | docker-compose, Helm |
| [onyx-dot-app/onyx](https://github.com/onyx-dot-app/onyx) | Python + Next.js | enterprise search, chat | `6a1f8eda1fd7` | MIT (except `ee/` directories) | 9,273 | docker-compose, Helm, Terraform |
| [danny-avila/LibreChat](https://github.com/danny-avila/LibreChat) | TypeScript | chat UI | `fad2c51da41b` | MIT | 7,733 | docker-compose, Helm |
| [Mintplex-Labs/anything-llm](https://github.com/Mintplex-Labs/anything-llm) | JavaScript | RAG, chat | `4d09fa5f7306` | MIT | 1,408 | docker-compose, Helm, Terraform |
| [vercel/ai-chatbot](https://github.com/vercel/ai-chatbot) | TypeScript | chat template | `a8989b522fa3` | Apache-2.0 | 168 | Vercel |
| [ItzCrazyKns/Perplexica](https://github.com/ItzCrazyKns/Perplexica) | TypeScript | answer engine | `348feca3e378` | MIT | 184 | docker-compose |
| [miurla/morphic](https://github.com/miurla/morphic) | TypeScript | answer engine | `244ea609ab0d` | Apache-2.0 | 638 | docker-compose |

## Results over registry vendors

| Repository | Ground truth | Before P | Before R | After P | After R |
|---|---|---|---|---|---|
| phlox | 2 | 1.00 (2/2) | 1.00 (2/2) | 1.00 (1/1) | 0.50 (1/2) |
| private-gpt | 4 | 0.57 (4/7) | 1.00 (4/4) | 1.00 (4/4) | 1.00 (4/4) |
| bolna | 14 | 1.00 (12/12) | 0.86 (12/14) | 1.00 (14/14) | 1.00 (14/14) |
| dograh | 17 | 1.00 (10/10) | 0.59 (10/17) | 1.00 (17/17) | 1.00 (17/17) |
| onyx | 15 | 0.74 (14/19) | 0.93 (14/15) | 0.94 (15/16) | 1.00 (15/15) |
| LibreChat | 16 | 0.94 (15/16) | 0.94 (15/16) | 1.00 (16/16) | 1.00 (16/16) |
| anything-llm | 17 | 0.94 (16/17) | 0.94 (16/17) | 1.00 (17/17) | 1.00 (17/17) |
| ai-chatbot | 2 | n/a (0/0) | 0.00 (0/2) | 0.00 (0/1) | 0.00 (0/2) |
| Perplexica | 3 | 1.00 (3/3) | 1.00 (3/3) | 1.00 (3/3) | 1.00 (3/3) |
| morphic | 4 | 0.80 (4/5) | 1.00 (4/4) | 0.80 (4/5) | 1.00 (4/4) |
| **Overall** | **94** | **0.879 (80/91)** | **0.851 (80/94)** | **0.968 (91/94)** | **0.968 (91/94)** |

### What moved the numbers

- **False positives from tests (4 of the 11 before).** Groq and Together AI in onyx, Helicone in
  LibreChat and Google Cloud in private-gpt came only from test files. Evidence in tests, fixtures and
  top-level examples now only supports a vendor found elsewhere.
- **Other false positives.** A Kubernetes annotation key `admission.datadoghq.com/enabled` detected
  Datadog; OpenInference instrumentation detected Arize (twice); a tiktoken download URL on
  `*.blob.core.windows.net` in a Dockerfile and an Entra ID login host for an Outlook integration detected
  Azure.
- **Framework-mediated misses (9 of the 14 before).** dograh reaches AWS Bedrock, Vertex AI, AssemblyAI,
  Azure Speech and Google Speech-to-Text through `pipecat.services.*` (vendored into the repository, so the
  import was treated as a local module), and Anthropic through OpenRouter model ids; bolna reaches Cohere
  and Together AI through LiteLLM, named only in a `class LLMProvider(str, Enum)`; onyx names Mistral in its
  LiteLLM provider constants. dograh also loads Google Tag Manager through `<GoogleTagManager>`, which was
  not recognised.
- **pgvector (2 misses)** was only recognised by its package or container image, not by the
  `CREATE EXTENSION vector` statement every pgvector deployment runs.

### Detect-only vendors (secondary)

Before this work these vendors were not reported at all (some appeared in the review list). Over the 11
detect-only entries and the same ground truth: 49 of 51 found (recall 0.96), 1 false positive (precision
0.98: DeepSeek in morphic, from a commented example base URL in `.env.local.example`). Misses: Fireworks in
ai-chatbot (only a Vercel AI Gateway routing hint) and the Gemini API in onyx (reached through LiteLLM with
the provider chosen in the admin UI).

### Frameworks and gateways

The register now has a "Frameworks and gateways" section, each entry with a note that a provider chosen
at deploy time or runtime cannot be seen. On these repositories it reported LiteLLM (bolna, onyx),
LangChain (anything-llm, dograh, LibreChat, onyx, private-gpt), LlamaIndex (private-gpt), the Vercel AI
SDK (ai-chatbot, morphic), Pipecat (dograh), the Vercel AI Gateway (ai-chatbot, LibreChat, morphic, onyx),
OpenRouter (anything-llm, dograh, LibreChat, onyx, phlox) and a configurable OpenAI base URL (LibreChat,
morphic). Perplexica and phlox take an OpenAI-compatible base URL from a settings store rather than an
env var, so that is not reported.

## Remaining known misses

| Repository | Vendor | Kind | Why |
|---|---|---|---|
| ai-chatbot | AWS Bedrock, Groq | miss | Reached only through the Vercel AI Gateway: the code names `gatewayOrder: ["groq", "bedrock"]` routing hints, which are not provider identifiers the tool reads. The register lists the AI SDK and Vercel AI Gateway with the runtime note. |
| ai-chatbot | OpenAI | false positive | `provider: "openai"` in the model list describes gpt-oss, an open-weight model that the gateway serves from Groq, Bedrock or Fireworks. |
| phlox | Azure OpenAI | miss | Supported through a configurable OpenAI-compatible base URL; the only Azure-specific code is a host-suffix literal `".openai.azure.com"`, which is not read as a host. The base URL lives in a settings store, so it is not reported as a framework either. |
| morphic | AWS | false positive (arguable) | `@aws-sdk/client-s3` is used for uploads against Cloudflare R2 by default; `S3_ENDPOINT` could point at AWS S3. |
| onyx | Zendesk | false positive (scope) | Zendesk is an inbound data-source connector (onyx pulls tickets). The reviewer scoped connectors out; the tool cannot tell direction. |

## Scan times

Wall-clock seconds for `grema-trace scan --format both`, one run each, on a 2019 laptop (Intel i7-9750H,
6 cores / 12 threads, macOS). Repositories with 1,500 or more files are now extracted in a process pool.

| Repository | Files scanned | Before (s) | After (s) |
|---|---|---|---|
| ai-chatbot | 168 | 1.2 | 0.5 |
| Perplexica | 184 | 1.3 | 0.5 |
| bolna | 355 | 5.1 | 1.5 |
| phlox | 531 | 4.5 | 1.3 |
| morphic | 638 | 4.6 | 1.4 |
| private-gpt | 997 | 17.4 | 3.3 |
| anything-llm | 1,408 | 14.9 | 4.1 |
| dograh | 1,704 | 21.0 | 3.2 |
| LibreChat | 7,733 (2.3M lines) | 123.3 | 11.3 |
| onyx | 9,273 | 97.5 | 12.7 |

Mid-size repositories (500 to 2,000 files) now scan in under 5 seconds. The before times were dominated
by matching every code marker against every line and by treating every `obj.attr` token as a hostname.

## What these numbers do and do not show

- **Small sample.** 10 repositories and 94 ground-truth vendor instances. One more miss or false
  positive moves overall precision or recall by about one point.
- **One reviewer.** Ground truth was read by one reviewer, with grep, in one pass per repository, and
  three items were added later (listed above). Judgment calls (self-hostable SDKs count, GTM counts as
  Google Analytics, inbound connectors do not) change the numbers if made differently.
- **Tuned on the test set.** The fixes were developed against these same 10 repositories, so the after
  numbers are an optimistic estimate for unseen code. Each fix is a general rule with a synthetic test
  (`tests/test_recall.py`), not a repository-specific exception, but a fresh set of repositories is needed
  to measure generalisation.
- **Registry vendors only.** The headline numbers cover the 36 researched vendors. Most vendors these
  applications use are not in the registry ([registry-gaps.md](registry-gaps.md)); the register now names
  11 of them as detect-only entries without facts.
- **Capability, not traffic.** Ground truth is what the application can send data to given its code and
  configuration options, not what a given deployment actually uses. A register lists optional providers
  alongside defaults.
