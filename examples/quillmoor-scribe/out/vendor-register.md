# AI vendor register

Scanned: `quillmoor-scribe`. Scope: 19 files scanned; skipped: 0 ignored, 0 binary, 0 over 1 MB, 0 unreadable; no lines cut (limit 4096 characters). Ignore file: none. Registry: builtin (grema-trace 0.3.0, 62 vendors, facts checked 2026-11-13 to 2026-12-22).

Evidence lists file paths, line numbers and the matched identifier only (package, environment variable name, hostname, module, region string or vendor token); no source lines are included.

Project file: grema-trace.yaml. Commitments: data residency CA, zero retention at AI vendors, no training on customer data.

**9 vendors detected: 0 covered, 4 verify, 5 gap. 5 with something said in grema-trace.yaml that nobody was seen to approve.** 3 unrecognized item(s) to review.

Status: **covered** means every applicable rule passed; **verify** means a fact is unknown, conditional or not confirmed; **gap** means no covering agreement or a contradiction with a commitment. "(said, not approved)" means somebody typed it into grema-trace.yaml, which proves nothing by itself. Rules: docs/status-rules.md.

| Vendor | Category | Detected in | Agreement available | Retention | Regions | Canada region | Status |
|---|---|---|---|---|---|---|---|
| AWS Bedrock | LLM | `backend/app/llm.py:11` (code-marker) | yes | default: model-dependent: none for most models; up to 30 days for some (OpenAI flagged traffic, Claude Fabl... | CA (ca-central-1) | yes | verify |
| OpenAI API | LLM | `backend/pyproject.toml:12` (python-deps), `.env.example:4` (hostname), `backend/app/settings.py:7` (hostname), +6 more | yes; declared signed | default: up to 30 days (abuse monitoring logs); application state for stateful features until deleted; zero... | CA (ca.api.openai.com) | storage only (processing elsewhere) | **gap** |
| Amazon Transcribe (incl. Transcribe Medical) | speech-to-text | `backend/pyproject.toml:11` (python-deps), `backend/app/transcribe.py:3` (python-import), +1 more | yes; declared signed | default: Batch transcripts in service-managed bucket deleted at 90-day job expiry; content may also be stor... | CA (ca-central-1) | yes | verify (declared; registry fact unknown) |
| Pinecone | vector store | `backend/pyproject.toml:14` (python-deps), `backend/app/vectors.py:4` (python-import), `backend/app/settings.py:8` (code-env), +2 more | on request; declared signed | default: Customer data kept for the term of the agreement; deleted after termination per Documentation; zer... | not found in code | unknown, verify with vendor | verify (said, not approved) |
| Langfuse Cloud | LLM tracing | `backend/pyproject.toml:13` (python-deps), `backend/app/llm.py:6` (python-import), `.env.example:9` (hostname), +6 more | yes | default: Indefinite while account is active unless a project retention policy is set (Pro/Enterprise); zero... | US (us.cloud.langfuse.com) | no | **gap** |
| Sentry | error tracking | `backend/pyproject.toml:16` (python-deps), `web/package.json:9` (npm-deps), `backend/app/telemetry.py:4` (python-import), +12 more | yes; declared signed | default: Errors: 30 days (Developer), 90 days (Team, Business/Enterprise); spans/transactions 30 days; logs... | US (o0.ingest.us.sentry.io) | no | **gap** |
| PostHog Cloud | product analytics | `backend/pyproject.toml:17` (python-deps), `web/package.json:10` (npm-deps), `backend/app/telemetry.py:3` (python-import), +11 more | yes | default: Events: 1 year (Free); 2 years for paid plans started on/after 2026-11-05 (legacy paid plans 7 yea... | US (us.i.posthog.com) | no | **gap** |
| Intercom | support | `web/package.json:8` (npm-deps), `web/src/support.ts:1` (js-import), `.env.example:15` (env-file (name)), +1 more | enterprise plans only | default: Retained for the agreement term; deleted within 30 days of written request, or 180 days after term... | not found in code | no | **gap** |
| Amazon Web Services (AWS) | cloud | `backend/pyproject.toml:10` (python-deps), `backend/app/llm.py:5` (python-import), `k8s/scribe-api.yaml:16` (hostname), +18 more | yes; declared signed | default: unknown, verify with vendor; zero retention: unknown, verify with vendor | CA (ca-central-1) | yes | verify (said, not approved) |

## Vendor details

### AWS Bedrock (LLM): verify

Why:

- verify, AGR-6 (registry): An agreement is offered but not declared signed.
- ok, RES-2 (detected): All known regions are in Canada: CA (detected).
- verify, RET-4 (registry): Zero retention is offered; not declared enabled.
- ok, TRN-2 (registry): Registry says inputs are not used for training by default.

Regions found: ca-central-1 -> Canada (same-line, `backend/app/llm.py:11`)

| Fact | Value | Source | Checked |
|---|---|---|---|
| Agreement (BAA) available | yes. Note: "To review, accept, and manage the status of the BAA for your account, sign in to AWS Artifact in the AWS Management Console." Amazon Bedrock appears on https://aws.amazon.com/compliance/hipaa-eligible-services-reference/ (checked 2026-11-13). | https://aws.amazon.com/compliance/hipaa-compliance/ | 2026-12-22 |
| Zero-retention option | available. Note: "Amazon Bedrock doesn't write your inputs or outputs to durable storage or share them with the model provider, except as the AWS Service Terms describe" Mode none now has an exception for content flagged as possible child sexual abuse material, and some models that require retention are blocked in it without extra approval. | https://docs.aws.amazon.com/bedrock/latest/userguide/data-retention.html | 2026-12-22 |
| Default retention | model-dependent: none for most models; up to 30 days for some (OpenAI flagged traffic, Claude Fable 5.x all traffic). Note: "Amazon Bedrock uses a zero operator access (ZOA) data security model, subject to the model-specific abuse and CSAM detection detailed below." Listed: OpenAI models flagged traffic and Claude Fable 5.x all traffic "for up to 30 days". | https://docs.aws.amazon.com/bedrock/latest/userguide/abuse-detection.html | 2026-11-13 |
| Trains on inputs by default | no. Note: "No, AWS and the third-party model providers will not use any inputs to or outputs from Amazon Bedrock to train Amazon Nova, Amazon Titan, or any third-party models." | https://aws.amazon.com/bedrock/faqs/ | 2026-12-22 |
| Regions offered | us-east-1, us-east-2, us-west-2, ca-central-1, sa-east-1, eu-central-1, eu-central-2, eu-north-1, eu-south-1, eu-south-2, eu-west-1, eu-west-2, eu-west-3, ap-northeast-1, ap-northeast-2, ap-northeast-3, ap-south-1, ap-south-2, ap-southeast-1, ap-southeast-2, us-gov-east-1, us-gov-west-1. Note: bedrock-runtime endpoints listed in the general reference. Model availability varies by region; cross-... | https://docs.aws.amazon.com/general/latest/gr/bedrock.html | 2026-12-22 |
| Canada region | yes. Note: "Canada (Central) ca-central-1 bedrock-runtime.ca-central-1.amazonaws.com". AWS Data Privacy FAQ: "We will not move or replicate your content outside of your chosen AWS Region(s) without your agreement." Cross-Region inference profiles process outside Canada. | https://docs.aws.amazon.com/general/latest/gr/bedrock.html | 2026-12-22 |
| Sub-processor page | https://aws.amazon.com/compliance/sub-processors/. Note: "This page provides information about the sub-processors that AWS has engaged in accordance with the AWS Data Processing Addendum (AWS DPA)" | https://aws.amazon.com/compliance/sub-processors/ | 2026-11-13 |

Evidence (1):

- `backend/app/llm.py:11` code-marker: `bedrock-runtime`

### OpenAI API (LLM): gap

Why:

- verify, AGR-3 (declared): Said, not approved: agreement signed, in grema-trace.yaml. Anybody who can edit the file can type this; check who approved it.
- gap, RES-5 (registry): A Canadian endpoint or region is in use, but the registry says Canada is storage only: processing happens elsewhere. Registry note: Support by region table: "Canada ca.api.openai.com Text, Audio, Voice, Image * Storage Yes Processing No".
- gap, RET-2 (declared): Zero-retention commitment, but zero retention is declared not enabled.
- verify, TRN-1 (declared): Said, not approved: inputs are not used for training, in grema-trace.yaml. Anybody who can edit the file can type this; check who approved it.

Regions found: ca.api.openai.com -> Canada (hostname, `.env.example:4`); ca.api.openai.com -> Canada (hostname, `backend/app/settings.py:7`)

Declared in grema-trace.yaml: agreement_signed=true, training_opt_out=true, zero_retention_enabled=false

| Fact | Value | Source | Checked |
|---|---|---|---|
| Agreement (BAA) available | yes. Note: API product. Changelog Oct 5: "Admins of eligible organizations can now accept the standard Business Associate Agreement (BAA) and enable HIPAA compliance support for their organization." Eligibility gated; not all endpoints covered. | https://developers.openai.com/api/docs/changelog | 2026-12-22 |
| Zero-retention option | on request. Note: "Currently, these controls are subject to prior approval by OpenAI and acceptance of additional requirements." Storage-based features (Files, Assistants, Batches, fine-tuning etc.) are not ZDR eligible. | https://developers.openai.com/api/docs/guides/your-data | 2026-12-22 |
| Default retention | up to 30 days (abuse monitoring logs); application state for stateful features until deleted. Note: "By default, abuse monitoring logs are generated for all API feature usage and retained for up to 30 days, unless longer retention is required by law" | https://developers.openai.com/api/docs/guides/your-data | 2026-11-13 |
| Trains on inputs by default | no. Note: "As of March 1, 2023, data sent to the OpenAI API is not used to train or improve OpenAI models (unless you explicitly opt in to share data with us)." | https://developers.openai.com/api/docs/guides/your-data | 2026-12-22 |
| Regions offered | global (default, no residency), United States, Europe (EEA + Switzerland), United Kingdom, Canada, Australia, Japan, India, Singapore, South Korea, United Arab Emirates. Note: Support-by-region table lists us/eu/gb/ca/au/jp/in/sg/kr/ae.api.openai.com. "Support for regional storage does not imply support for regional processing." Data residency is per-project, eligibility and model limits apply. | https://developers.openai.com/api/docs/guides/data-residency | 2026-11-13 |
| Canada region | storage only (processing elsewhere). Note: Support by region table: "Canada ca.api.openai.com Text, Audio, Voice, Image * Storage Yes Processing No". | https://developers.openai.com/api/docs/guides/data-residency | 2026-11-13 |
| Sub-processor page | https://openai.com/policies/sub-processor-list/. Note: Data residency page links "https://openai.com/policies/sub-processor-list/" under "OpenAI uses sub-processors to provide its services." The list page itself returned HTTP 403 to automated fetch, contents not verified. | https://developers.openai.com/api/docs/guides/data-residency | 2026-11-13 |

Evidence (9):

- `.env.example:3` env-file: `OPENAI_API_KEY`
- `.env.example:4` env-file: `OPENAI_BASE_URL`
- `.env.example:4` hostname: `ca.api.openai.com`
- `backend/app/settings.py:6` code-env: `OPENAI_API_KEY`
- `backend/app/settings.py:7` code-env: `OPENAI_BASE_URL`
- `backend/app/settings.py:7` hostname: `ca.api.openai.com`
- `backend/pyproject.toml:12` python-deps: `openai`
- `docker-compose.yml:8` config-env: `OPENAI_API_KEY`
- `k8s/scribe-api.yaml:24` config-env: `OPENAI_API_KEY`

### Amazon Transcribe (incl. Transcribe Medical) (speech-to-text): verify

Why:

- verify, AGR-3 (declared): Said, not approved: agreement signed, in grema-trace.yaml. Anybody who can edit the file can type this; check who approved it.
- ok, RES-2 (detected): All known regions are in Canada: CA (detected).
- verify, RET-8 (declared): Zero retention declared enabled, but the registry does not know whether the vendor offers it (declared; registry fact unknown).
- verify, TRN-1 (declared): Said, not approved: inputs are not used for training, in grema-trace.yaml. Anybody who can edit the file can type this; check who approved it.

Regions found: ca-central-1 -> Canada (same-line, `backend/app/transcribe.py:7`)

Declared in grema-trace.yaml: agreement_signed=true, training_opt_out=true, zero_retention_enabled=true

| Fact | Value | Source | Checked |
|---|---|---|---|
| Agreement (BAA) available | yes. Note: HIPAA eligible list includes "AWS Transcribe [Includes Healthscribe]". BAA accepted via AWS Artifact. Transcribe FAQ: "Is Amazon Transcribe Medical HIPAA eligible?" "Yes." | https://aws.amazon.com/compliance/hipaa-eligible-services-reference/ | 2026-11-13 |
| Zero-retention option | unknown, verify with vendor. Note: No zero data retention offering stated. FAQ: "Amazon Transcribe may store and use voice inputs processed by the service solely to provide and maintain the service"; opt-out via AI services opt-out policy. | https://aws.amazon.com/transcribe/faqs/ | 2026-11-13 |
| Default retention | Batch transcripts in service-managed bucket deleted at 90-day job expiry; content may also be stored for service improvement unless opted out. Note: "If you opt for a default bucket, your transcript is deleted when your job expires (90 days)." Customer-bucket output stays until customer deletes it. | https://docs.aws.amazon.com/transcribe/latest/dg/input.html | 2026-11-13 |
| Trains on inputs by default | yes by default, opt-out available. Note: "AWS AI services may use and store customer content for service improvement, such as ... model training." Amazon Transcribe is on the supported opt-out list. | https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_ai-opt-out.html | 2026-12-22 |
| Regions offered | us-east-1, us-east-2, us-west-1, us-west-2, af-south-1, ap-east-1, ap-south-1, ap-northeast-1, ap-northeast-2, ap-southeast-1, ap-southeast-2, ap-southeast-5, ap-southeast-7, ca-central-1, eu-central-1, eu-central-2, eu-west-1, eu-west-2, eu-west-3, eu-north-1, me-south-1, mx-central-1, sa-east-1, us-gov-east-1, us-gov-west-1. Note: Union of batch and streaming endpoint regions; availability di... | https://docs.aws.amazon.com/general/latest/gr/transcribe.html | 2026-12-22 |
| Canada region | yes. Note: "Canada (Central) \| ca-central-1" listed for batch and streaming; Medical: "ca-central-1 (Canada, Central) \| batch, streaming". Opt out of AI service improvement to avoid cross-region storage. | https://docs.aws.amazon.com/general/latest/gr/transcribe.html | 2026-11-13 |
| Sub-processor page | https://aws.amazon.com/compliance/sub-processors/. Note: Page titled "AWS Sub-processors": "This page provides information about the sub-processors that AWS has engaged". | https://aws.amazon.com/compliance/sub-processors/ | 2026-11-13 |

Evidence (3):

- `backend/app/transcribe.py:3` python-import: `amazon_transcribe.client`
- `backend/app/transcribe.py:7` hostname: `transcribestreaming.ca-central-1.amazonaws.com`
- `backend/pyproject.toml:11` python-deps: `amazon-transcribe`

### Pinecone (vector store): verify

Why:

- verify, AGR-3 (declared): Said, not approved: agreement signed, in grema-trace.yaml. Anybody who can edit the file can type this; check who approved it.
- verify, RES-4 (none): Processing region not found in code or declarations. Unattributed region strings in the same files: us-east-1 (backend/app/vectors.py:13).

Declared in grema-trace.yaml: agreement_signed=true

| Fact | Value | Source | Checked |
|---|---|---|---|
| Agreement (BAA) available | on request. Note: "Pinecone is SOC2 Type II certified, HIPAA compliant (with BAA available upon request), and GDPR-ready". Pricing page: HIPAA is a $190/mo add-on on Standard and included on Enterprise. | https://www.pinecone.io/security/ | 2026-12-22 |
| Zero-retention option | unknown, verify with vendor. Note: Not applicable to a database service; MSA and security pages describe no zero-retention mode. Customer Data persists until deleted by customer or after termination. | https://www.pinecone.io/legal/master-subscription-agreement/ | 2026-11-13 |
| Default retention | Customer data kept for the term of the agreement; deleted after termination per Documentation. Note: DPA: "Period for which personal data will be retained During the term of the Agreement and, if applicable, (i) any post-termination retrieval period provided in the Agreement and/or (ii) any further period required by law". | https://www.pinecone.io/legal/data-processing-addendum/ | 2026-11-13 |
| Trains on inputs by default | unknown, verify with vendor. Note: MSA: "Pinecone may use Customer Data to provide, maintain, operate, improve, and support Services". Model training is not mentioned. Usage Data, which "includes End User queries (but not the query results)", may be used to improve products. | https://www.pinecone.io/legal/master-subscription-agreement/ | 2026-11-13 |
| Regions offered | aws us-east-1 (Virginia), aws us-west-2 (Oregon), aws eu-west-1 (Ireland), aws eu-central-1 (Frankfurt), aws ap-southeast-1 (Singapore), gcp us-central1 (Iowa), gcp europe-west4 (Netherlands), azure eastus2 (Virginia). Note: Serverless "Cloud regions" table lists exactly these 8 regions. Legacy pod-based environments and BYOC (customer cloud account) are separate. | https://docs.pinecone.io/guides/indexes/index-configuration | 2026-11-13 |
| Canada region | unknown, verify with vendor. Note: Serverless region table has no Canadian region, but the legacy pod-based environment table on docs.pinecone.io lists "GCP \| northamerica-northeast-1 \| northamerica-northeast1-gcp" (Montreal). BYOC regions not enumerated. | https://docs.pinecone.io/guides/indexes/index-configuration | 2026-11-13 |
| Sub-processor page | https://trust.pinecone.io/subprocessors. Note: Trust Center Subprocessors section lists AWS, Microsoft Azure, GCP ("USA and customer-selected cloud regions") and Pylon. pinecone.io/legal/subprocessors/ points here. | https://trust.pinecone.io/ | 2026-11-13 |

Evidence (5):

- `.env.example:5` env-file: `PINECONE_API_KEY`
- `backend/app/settings.py:8` code-env: `PINECONE_API_KEY`
- `backend/app/vectors.py:4` python-import: `pinecone`
- `backend/pyproject.toml:14` python-deps: `pinecone`
- `k8s/scribe-api.yaml:27` config-env: `PINECONE_API_KEY`

### Langfuse Cloud (LLM tracing): gap

Why:

- verify, AGR-6 (registry): An agreement is offered but not declared signed.
- gap, RES-1 (detected): Data region outside the Canada commitment: United States.

Settings that send more data to this vendor:

- `backend/app/llm.py:6` OpenAI calls wrapped by Langfuse: prompts and completions are captured in traces by default. `langfuse.openai wrapper`

Regions found: us.cloud.langfuse.com -> United States (hostname, `.env.example:9`); us.cloud.langfuse.com -> United States (hostname, `k8s/scribe-api.yaml:23`)

| Fact | Value | Source | Checked |
|---|---|---|---|
| Agreement (BAA) available | yes. Note: Plan and region gated: "Customers on Pro plan or higher in the HIPAA data region can complete and sign the BAA via Ironclad." Requires new account in hipaa.cloud.langfuse.com; not Hobby/Core. | https://langfuse.com/security/hipaa | 2026-12-22 |
| Zero-retention option | unknown, verify with vendor. Note: No zero-retention mode found. Configurable retention has a floor: "we accept a number of days with a minimum of 3 days." Retention policies only on Pro and Enterprise. | https://langfuse.com/docs/administration/data-retention | 2026-11-13 |
| Default retention | Indefinite while account is active unless a project retention policy is set (Pro/Enterprise). Note: "Our Data Retention Policy states that customer data is retained for as long as an account remains active." Retention docs: "Without a retention policy, Langfuse does not automatically delete event data." | https://langfuse.com/security/privacy-faq | 2026-12-22 |
| Trains on inputs by default | no. Note: "No. Langfuse does not train or fine-tunes ML/LLM models on Client Data." ClickHouse Langfuse Cloud Addendum 3.1 allows use of AI Data for product improvement "but not to train or fine-tune", with opt-out. | https://langfuse.com/security/privacy-faq | 2026-12-22 |
| Regions offered | United States (AWS us-west-2 Oregon), European Union (AWS eu-west-1 Ireland), Japan (AWS ap-northeast-1 Tokyo), HIPAA region (AWS us-west-2 Oregon). Note: Table rows: "US ... Oregon (AWS us-west-2)", "EU ... Ireland (AWS eu-west-1)", "Japan ... Tokyo (AWS ap-northeast-1)", "HIPAA ... Oregon (AWS us-west-2)". Backups go to same-jurisdiction secondary region. | https://langfuse.com/security/data-regions | 2026-11-13 |
| Canada region | no. Note: Data regions table lists only US, EU, Japan, HIPAA (Oregon): "All data, user accounts, and infrastructure are completely separated between the regions." No Canada. | https://langfuse.com/security/data-regions | 2026-12-22 |
| Sub-processor page | https://clickhouse.com/legal/agreements/langfuse-subprocessors. Note: langfuse.com/security/subprocessors redirects here. "ClickHouse and its Affiliates may engage the following entities to process Customer Personal Data." Langfuse is now operated by ClickHouse. | https://clickhouse.com/legal/agreements/langfuse-subprocessors | 2026-11-13 |

Evidence (9):

- `.env.example:7` env-file: `LANGFUSE_PUBLIC_KEY`
- `.env.example:8` env-file: `LANGFUSE_SECRET_KEY`
- `.env.example:9` env-file: `LANGFUSE_HOST`
- `.env.example:9` hostname: `us.cloud.langfuse.com`
- `backend/app/llm.py:6` python-import: `langfuse.openai`
- `backend/pyproject.toml:13` python-deps: `langfuse`
- `docker-compose.yml:9` config-env: `LANGFUSE_HOST`
- `k8s/scribe-api.yaml:22` config-env: `LANGFUSE_HOST`
- `k8s/scribe-api.yaml:23` hostname: `us.cloud.langfuse.com`

### Sentry (error tracking): gap

Why:

- verify, AGR-3 (declared): Said, not approved: agreement signed, in grema-trace.yaml. Anybody who can edit the file can type this; check who approved it.
- gap, RES-1 (detected): Data region outside the Canada commitment: United States.

Settings that send more data to this vendor:

- `backend/app/telemetry.py:10` Sends default PII (user details, cookies, headers) to the error tracker. `send_default_pii`
- `backend/app/telemetry.py:10` Sends full request bodies to the error tracker. `max_request_body_size always`
- `web/src/main.tsx:9` Session replay with text or input masking turned off. `replay masking off`

Regions found: o0.ingest.us.sentry.io -> United States (hostname, `.env.example:10`); o0.ingest.us.sentry.io -> United States (hostname, `.env.example:13`)

Declared in grema-trace.yaml: agreement_signed=true

| Fact | Value | Source | Checked |
|---|---|---|---|
| Agreement (BAA) available | yes. Note: Plan-gated: "Our Business Associate Amendment (BAA) is available to customers on a qualifying plan (Business tier or higher)." Accepted electronically in-app; BAA text at https://sentry.io/legal/baa/. Not available on Developer/Team plans. | https://sentry.io/trust/privacy/ | 2026-12-22 |
| Zero-retention option | unknown, verify with vendor. Note: Retention page lists fixed periods by plan and data type; no zero-retention option stated. | https://docs.sentry.io/security-legal-pii/security/data-retention-periods/ | 2026-11-13 |
| Default retention | Errors: 30 days (Developer), 90 days (Team, Business/Enterprise); spans/transactions 30 days; logs 30 days. Note: "Errors \| 30 days \| 90 days \| 90 days"; "Spans/Transactions \| 30 days \| 30 days* \| 30 days + 13 months sampled*"; "Session Replays \| 30 days \| 90 days \| 90 days". | https://docs.sentry.io/security-legal-pii/security/data-retention-periods/ | 2026-11-13 |
| Trains on inputs by default | no. Note: "By default, your data will not be used to train generative AI models unless you give permission." Customers "may opt-in to further use of your data for product improvement." Statement covers generative AI models. | https://docs.sentry.io/product/ai-in-sentry/ai-privacy-and-security/ | 2026-12-22 |
| Regions offered | United States (Iowa), European Union (Frankfurt, Germany). Note: "Sentry supports data storage in both the US and the EU." Account data, org settings, audit logs, usage data, and support interactions always stored in US. "Your selection determines your data storage location only." | https://docs.sentry.io/organization/data-storage-location/ | 2026-11-13 |
| Canada region | no. Note: "Sentry supports data storage in both the US and the EU." Only US (Iowa) and EU (Frankfurt) listed; no Canada option. Applies to SaaS; self-hosted Sentry is customer-located. | https://docs.sentry.io/organization/data-storage-location/ | 2026-11-13 |
| Sub-processor page | https://sentry.io/legal/subprocessors/. Note: "The following is a list of subprocessors that Sentry may engage to provide the Sentry service." Includes Anthropic and OpenAI (AI/ML, US) and Google Cloud Platform (EU, US). | https://sentry.io/legal/subprocessors/ | 2026-11-13 |

Evidence (15):

- `.env.example:10` env-file: `SENTRY_DSN`
- `.env.example:10` hostname: `o0.ingest.us.sentry.io`
- `.env.example:13` env-file (name): `VITE_SENTRY_DSN`
- `.env.example:13` hostname: `o0.ingest.us.sentry.io`
- `.github/workflows/deploy.yml:22` ci-action: `getsentry/action-release`
- `.github/workflows/deploy.yml:24` ci-env: `SENTRY_AUTH_TOKEN`
- `.github/workflows/deploy.yml:25` ci-env: `SENTRY_ORG`
- `backend/app/settings.py:10` code-env: `SENTRY_DSN`
- `backend/app/telemetry.py:4` python-import: `sentry_sdk`
- `backend/pyproject.toml:16` python-deps: `sentry-sdk`
- `docker-compose.yml:10` config-env: `SENTRY_DSN`
- `k8s/scribe-api.yaml:30` config-env: `SENTRY_DSN`
- `web/package.json:9` npm-deps: `@sentry/react`
- `web/src/main.tsx:3` js-import: `@sentry/react`
- `web/src/main.tsx:8` code-env (name): `VITE_SENTRY_DSN`

### PostHog Cloud (product analytics): gap

Why:

- verify, AGR-6 (registry): An agreement is offered but not declared signed.
- gap, RES-1 (detected): Data region outside the Canada commitment: United States.

Settings that send more data to this vendor:

- `web/src/analytics.ts:6` Session recording configured; check masking and which pages are recorded. `session_recording`
- `web/src/analytics.ts:6` Session recording with input masking turned off. `maskAllInputs false`

Regions found: us.i.posthog.com -> United States (hostname, `.env.example:12`); us.i.posthog.com -> United States (hostname, `backend/app/settings.py:12`); us.i.posthog.com -> United States (hostname, `web/src/analytics.ts:5`)

| Fact | Value | Source | Checked |
|---|---|---|---|
| Agreement (BAA) available | yes. Note: Cloud only, and only with the Boost, Scale or Enterprise platform package (custom BAA Enterprise only). Quote: "BAAs are only available to users with a platform package for our standard BAA". PostHog AI and managed reverse proxy are not covered by BAA. | https://posthog.com/docs/privacy/hipaa-compliance | 2026-12-22 |
| Zero-retention option | unknown, verify with vendor. Note: No no-retention mode described; retention window is customizable on paid plans but expired events are not deleted immediately: "we do not automatically delete events as soon as they expire". | https://posthog.com/docs/data/events-retention | 2026-11-13 |
| Default retention | Events: 1 year (Free); 2 years for paid plans started on/after 2026-11-05 (legacy paid plans 7 years); person profiles kept until deleted. Note: "All projects on the Free plan have a 1-year retention period." and "These retention periods apply to organizations that start a paid plan on or after November 5, 2026". Session replay and AI events have separate rules. | https://posthog.com/docs/data/events-retention | 2026-11-13 |
| Trains on inputs by default | yes by default, opt-out available. Note: "PostHog does train its own models on anonymized data." Disable via org setting "Enable AI training on anonymized data". FAQ does not state per-region defaults; see notes file. | https://posthog.com/docs/posthog-ai/faq | 2026-12-22 |
| Regions offered | US, EU (Germany, Frankfurt). Note: AWS cloud storage location: "USA (PostHog US Cloud) or Germany (PostHog EU Cloud)". Cloudflare edge transit is global. | https://posthog.com/subprocessors | 2026-11-13 |
| Canada region | no. Note: Only two cloud regions listed for storage: "USA (PostHog US Cloud) or Germany (PostHog EU Cloud)". GDPR docs page likewise names only US and EU. | https://posthog.com/subprocessors | 2026-11-13 |
| Sub-processor page | https://posthog.com/subprocessors. Note: "The table below identifies PostHog's Subprocessors, details the nature and purpose of their services, and location of the processing." Last updated November 6, 2026. | https://posthog.com/subprocessors | 2026-11-13 |

Evidence (14):

- `.env.example:11` env-file: `POSTHOG_API_KEY`
- `.env.example:12` env-file: `POSTHOG_HOST`
- `.env.example:12` hostname: `us.i.posthog.com`
- `.env.example:14` env-file (name): `VITE_POSTHOG_KEY`
- `backend/app/settings.py:11` code-env: `POSTHOG_API_KEY`
- `backend/app/settings.py:12` code-env: `POSTHOG_HOST`
- `backend/app/settings.py:12` hostname: `us.i.posthog.com`
- `backend/app/telemetry.py:3` python-import: `posthog`
- `backend/pyproject.toml:17` python-deps: `posthog`
- `web/package.json:10` npm-deps: `posthog-js`
- `web/src/analytics.ts:1` code-marker: `posthog-js`
- `web/src/analytics.ts:1` js-import: `posthog-js`
- `web/src/analytics.ts:4` code-env (name): `VITE_POSTHOG_KEY`
- `web/src/analytics.ts:5` hostname: `us.i.posthog.com`

### Intercom (support): gap

Why:

- verify, AGR-7 (registry): An agreement is offered with conditions (enterprise_only); not declared signed.
- gap, RES-3 (registry): Registry says the vendor offers no Canadian region. Registry note: Listed hosting is "USA (us-east-1)", "Dublin, Ireland (eu-west-1), and Sydney, Australia." Canada is not listed.

| Fact | Value | Source | Checked |
|---|---|---|---|
| Agreement (BAA) available | enterprise plans only. Note: "we can enter into a business associate agreement with your organization." "This requires subscribing to Intercom's Expert plan" (top tier). Without a BAA, ePHI is prohibited. | https://www.intercom.com/help/en/articles/8827723-contacts-faqs | 2026-12-22 |
| Zero-retention option | unknown, verify with vendor. Note: No no-retention mode for customer data. Only AI subprocessors: "with zero retention once a response is generated" (third-party AI providers). | https://www.intercom.com/security | 2026-11-13 |
| Default retention | Retained for the agreement term; deleted within 30 days of written request, or 180 days after termination. Note: "Intercom will automatically delete it from our systems 180 days after the termination or expiration of this Agreement." Backups deleted 14 days after deletion. | https://www.intercom.com/legal/data-processing-agreement | 2026-11-13 |
| Trains on inputs by default | unknown, verify with vendor. Note: Security FAQ: "Fin can use anonymized customer data for model fine-tuning" with opt-out, but same page says Fin trains only on approved knowledge. Contradictory; not recorded. | https://www.intercom.com/security | 2026-11-13 |
| Regions offered | United States, European Union (Ireland), Australia. Note: "hosted in Amazon Web Services (AWS) facilities in the USA (us-east-1)", plus "Dublin, Ireland (eu-west-1), and Sydney, Australia." AU AI processing on Bedrock occurs in USA. | https://www.intercom.com/help/en/articles/8106177-how-data-is-hosted-and-processed-in-intercom | 2026-11-13 |
| Canada region | no. Note: Listed hosting is "USA (us-east-1)", "Dublin, Ireland (eu-west-1), and Sydney, Australia." Canada is not listed. | https://www.intercom.com/help/en/articles/8106177-how-data-is-hosted-and-processed-in-intercom | 2026-11-13 |
| Sub-processor page | https://www.intercom.com/legal/subprocessors-list. Note: "Intercom is a data processor and engages certain onward subprocessors." Separate lists for US, EU and AU hosting. | https://www.intercom.com/legal/subprocessors-list | 2026-11-13 |

Evidence (4):

- `.env.example:15` env-file (name): `VITE_INTERCOM_APP_ID`
- `web/package.json:8` npm-deps: `@intercom/messenger-js-sdk`
- `web/src/support.ts:1` js-import: `@intercom/messenger-js-sdk`
- `web/src/support.ts:4` code-env (name): `VITE_INTERCOM_APP_ID`

### Amazon Web Services (AWS) (cloud): verify

Why:

- verify, AGR-3 (declared): Said, not approved: agreement signed, in grema-trace.yaml. Anybody who can edit the file can type this; check who approved it.
- ok, RES-2 (detected): All known regions are in Canada: CA (detected).

Regions found: ca-central-1 -> Canada (same-line, `.env.example:2`); ca-central-1 -> Canada (infra, `.github/workflows/deploy.yml:21`); ca-central-1 -> Canada (same-line, `backend/Dockerfile:5`); ca-central-1 -> Canada (same-line, `backend/app/settings.py:5`); ca-central-1 -> Canada (infra, `infra/main.tf:8`); ca-central-1 -> Canada (infra, `infra/variables.tf:3`); ca-central-1 -> Canada (same-line, `k8s/scribe-api.yaml:16`); ca-central-1 -> Canada (infra, `k8s/scribe-api.yaml:21`)

Declared in grema-trace.yaml: agreement_signed=true

| Fact | Value | Source | Checked |
|---|---|---|---|
| Agreement (BAA) available | yes. Note: "AWS has a standard Business Associate Addendum (BAA) we present to customers for signature." Reviewed and accepted self-serve in AWS Artifact in the console. Covers only HIPAA Eligible Services (https://aws.amazon.com/compliance/hipaa-eligible-services-reference/, last updated Oct 15 2026; lists Amazon Bedrock and Amazon SageMaker AI with some exclusions). | https://aws.amazon.com/compliance/hipaa-compliance/ | 2026-12-22 |
| Zero-retention option | unknown, verify with vendor. Note: Not applicable as a platform-wide term; customer controls storage and deletion per service. The HIPAA page opened does not address retention. Per-service AI terms (e.g. Bedrock) not assessed here. | https://aws.amazon.com/compliance/hipaa-compliance/ | 2026-11-13 |
| Default retention | unknown, verify with vendor. Note: No platform-wide default retention stated on the HIPAA page opened; retention is customer-configured per service. | https://aws.amazon.com/compliance/hipaa-compliance/ | 2026-11-13 |
| Trains on inputs by default | unknown, verify with vendor. Note: HIPAA page opened does not address use of customer data for model training. Not researched per service (Bedrock etc.). | https://aws.amazon.com/compliance/hipaa-compliance/ | 2026-11-13 |
| Regions offered | Canada (Central) ca-central-1, Canada West (Calgary) ca-west-1, United States, Europe, Asia Pacific, South America, Middle East, Africa, Mexico, Israel, many others; see source_url (34 Regions listed). Note: "There are currently 34 Regions." Table rows: "ca-central-1 \| Canada (Central) \| 3 \| Canada \| Not required" and "ca-west-1 \| Canada West (Calgary) \| 3 \| Canada \| Required" (opt-in). | https://docs.aws.amazon.com/global-infrastructure/latest/regions/aws-regions.html | 2026-12-22 |
| Canada region | yes. Note: "ca-central-1 \| Canada (Central) \| 3 \| Canada"; "ca-west-1 \| Canada West (Calgary) \| 3 \| Canada \| Required". Customer selects region; individual service availability per region varies. | https://docs.aws.amazon.com/global-infrastructure/latest/regions/aws-regions.html | 2026-12-22 |
| Sub-processor page | https://aws.amazon.com/compliance/sub-processors/. Note: "This page provides information about the sub-processors that AWS has engaged in accordance with the AWS Data Processing Addendum". Last updated Oct 30 2026. | https://aws.amazon.com/compliance/sub-processors/ | 2026-11-13 |

Evidence (21):

- `.env.example:2` env-file: `AWS_REGION`
- `.github/workflows/deploy.yml:18` ci-action: `aws-actions/configure-aws-credentials`
- `.github/workflows/deploy.yml:21` region: `ca-central-1`
- `backend/Dockerfile:5` dockerfile-env: `AWS_REGION`
- `backend/app/llm.py:5` python-import: `boto3`
- `backend/app/settings.py:5` code-env: `AWS_REGION`
- `backend/pyproject.toml:10` python-deps: `boto3`
- `docker-compose.yml:7` config-env: `AWS_REGION`
- `infra/main.tf:3` terraform-provider: `aws`
- `infra/main.tf:3` terraform-source: `hashicorp/aws`
- `infra/main.tf:8` region: `ca-central-1`
- `infra/main.tf:12` terraform-provider: `aws`
- `infra/main.tf:17` terraform-source: `terraform-aws-modules/eks/aws`
- `infra/main.tf:22` terraform-resource: `aws_kms_key`
- `infra/main.tf:27` terraform-resource: `aws_s3_bucket`
- `infra/main.tf:31` terraform-resource: `aws_s3_bucket_lifecycle_configuration`
- `infra/main.tf:40` terraform-resource: `aws_db_instance`
- `infra/variables.tf:3` region: `ca-central-1`
- `k8s/scribe-api.yaml:16` hostname: `111122223333.dkr.ecr.ca-central-1.amazonaws.com`
- `k8s/scribe-api.yaml:20` config-env: `AWS_REGION`
- `k8s/scribe-api.yaml:21` region: `ca-central-1`

## Unrecognized, review

These look like AI or data-handling services but no registry entry matched, or the identifier is shared by several registry vendors. They are not in the table above.

- env `VOYAGE_API_KEY`: `.env.example:6`, `backend/app/settings.py:9`
- python-import `voyageai`: `backend/app/vectors.py:3`
- python-package `voyageai`: `backend/pyproject.toml:15`

## Region strings not attributed to a vendor

Found in application code without a vendor identifier on the same line. Check which service they configure.

- `us-east-1` (United States) at `backend/app/vectors.py:13`: `us-east-1`

---

_Generated by grema-trace v0.3.0. An engineering aid, not legal advice or a compliance attestation. Registry facts carry their source and check date and must be verified. Detection is heuristic and can miss vendors or misattribute them._
