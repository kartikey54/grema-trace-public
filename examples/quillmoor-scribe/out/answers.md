# AI due-diligence answers (draft): Generic AI vendor due-diligence questions

Scanned: `quillmoor-scribe`. Scope: 19 files scanned; skipped: 0 ignored, 0 binary, 0 over 1 MB, 0 unreadable; no lines cut (limit 4096 characters). Ignore file: none. Registry: builtin (grema-trace 0.3.0, 62 vendors, facts checked 2026-11-13 to 2026-12-22).

Commitments: data residency CA, zero retention at AI vendors, no training on customer data.

Question set: Generic AI vendor due-diligence questions, grema-trace, 2026-11, version 1.0. Source: https://github.com/kartikey54/grema-trace-public/blob/main/docs/question-sets.md
Reuse: Written for grema-trace; Apache-2.0 like the rest of the repository.

Coverage: 10 questions. 9 evidence-backed (drafted from scan evidence and registry facts), 1 declared (rely on grema-trace.yaml, **[needs human confirmation]**), 0 policy-only (not answerable from code).

Drafted from the vendor register for `quillmoor-scribe`. grema-trace covers only the AI vendor and data-handling slice of a security review; it says nothing about your security program. Every answer needs review before it is sent. Items marked **[needs human confirmation]** rely on an unknown fact, a fact without a source, or a declaration. Unknown registry facts read "unknown, verify with vendor".

## ai-vendors: Which third-party AI services process customer or patient data?

_Answerability: evidence._

Draft: the code and configuration scan found 5 service(s) in this group.
- **AWS Bedrock** (LLM): evidence `backend/app/llm.py:11`; register status verify.
- **OpenAI API** (LLM): evidence `backend/pyproject.toml:12`, `.env.example:4`; register status gap.
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): evidence `backend/pyproject.toml:11`, `backend/app/transcribe.py:3`; register status verify.
- **Pinecone** (vector store): evidence `backend/pyproject.toml:14`, `backend/app/vectors.py:4`; register status verify.
- **Langfuse Cloud** (LLM tracing): evidence `backend/pyproject.toml:13`, `backend/app/llm.py:6`; register status gap.
- Also found unrecognized AI-looking identifiers that need review: `VOYAGE_API_KEY`, `voyageai` (see the register). **[needs human confirmation]**
Detection is heuristic: confirm no service is missing from this list. **[needs human confirmation]**

## other-vendors: Which other third parties receive application data (cloud, error tracking, analytics, support)?

_Answerability: evidence._

Draft: the code and configuration scan found 4 service(s) in this group.
- **Sentry** (error tracking): evidence `backend/pyproject.toml:16`, `web/package.json:9`; register status gap.
- **PostHog Cloud** (product analytics): evidence `backend/pyproject.toml:17`, `web/package.json:10`; register status gap.
- **Intercom** (support): evidence `web/package.json:8`, `web/src/support.ts:1`; register status gap.
- **Amazon Web Services (AWS)** (cloud): evidence `backend/pyproject.toml:10`, `backend/app/llm.py:5`; register status covered.
Detection is heuristic: confirm no service is missing from this list. **[needs human confirmation]**

## locations: Where is data stored and processed, by vendor?

_Answerability: evidence._

Draft: locations below come from region strings in infrastructure and code, regional hostnames, and declarations in grema-trace.yaml.
- **AWS Bedrock** (LLM): Canada (ca-central-1 at `backend/app/llm.py:11`). The scan does not distinguish storage from processing location.
- **OpenAI API** (LLM): Canada (ca.api.openai.com at `.env.example:4`, ca.api.openai.com at `backend/app/settings.py:7`). The registry says the vendor's Canadian option is storage only: processing happens elsewhere. The scan does not distinguish storage from processing location.
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): Canada (ca-central-1 at `backend/app/transcribe.py:7`). The scan does not distinguish storage from processing location.
- **Pinecone** (vector store): not determined from code. Regions the vendor offers: aws us-east-1 (Virginia), aws us-west-2 (Oregon), aws eu-west-1 (Ireland), aws eu-central-1 (Frankfurt), aws ap-southeast-1 (Singapore), gcp us-central1 (Iowa), gcp europe-west4 (Netherlands), azure eastus2 (Virginia); source: https://docs.pinecone.io/guides/indexes/index-configuration (checked 2026-11-13) **[needs human confirmation]**
- **Langfuse Cloud** (LLM tracing): United States (us.cloud.langfuse.com at `.env.example:9`, us.cloud.langfuse.com at `k8s/scribe-api.yaml:23`). The scan does not distinguish storage from processing location.
- **Sentry** (error tracking): United States (o0.ingest.us.sentry.io at `.env.example:10`, o0.ingest.us.sentry.io at `.env.example:13`). The scan does not distinguish storage from processing location.
- **PostHog Cloud** (product analytics): United States (us.i.posthog.com at `.env.example:12`, us.i.posthog.com at `backend/app/settings.py:12`). The scan does not distinguish storage from processing location.
- **Intercom** (support): not determined from code. Regions the vendor offers: United States, European Union (Ireland), Australia; source: https://www.intercom.com/help/en/articles/8106177-how-data-is-hosted-and-processed-in-intercom (checked 2026-11-13) **[needs human confirmation]**
- **Amazon Web Services (AWS)** (cloud): Canada (ca-central-1 at `.env.example:2`, ca-central-1 at `.github/workflows/deploy.yml:21`). The scan does not distinguish storage from processing location.

## residency: Does any data leave the country or region you have committed to?

_Answerability: declared._

**[needs human confirmation]** This answer relies on statements in grema-trace.yaml (what the company says it has signed, configured or promised), not on scan evidence.
Draft: the declared commitment is that data stays in Canada.
- **AWS Bedrock** (LLM): ok (RES-2). All known regions are in Canada: CA (detected).
- **OpenAI API** (LLM): gap (RES-5). A Canadian endpoint or region is in use, but the registry says Canada is storage only: processing happens elsewhere. Registry note: Support by region table: "Canada ca.api.openai.com Text, Audio, Voice, Image * Storage Yes Processing No".
  - Canada region: storage only (processing elsewhere); source: https://developers.openai.com/api/docs/guides/data-residency (checked 2026-11-13)
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): ok (RES-2). All known regions are in Canada: CA (detected).
- **Pinecone** (vector store): verify (RES-4). Processing region not found in code or declarations. Unattributed region strings in the same files: us-east-1 (backend/app/vectors.py:13). **[needs human confirmation]**
  - Canada region: unknown, verify with vendor; source: https://docs.pinecone.io/guides/indexes/index-configuration (checked 2026-11-13) **[needs human confirmation]**
- **Langfuse Cloud** (LLM tracing): gap (RES-1). Data region outside the Canada commitment: United States.
  - Canada region: no; source: https://langfuse.com/security/data-regions (checked 2026-12-22)
- **Sentry** (error tracking): gap (RES-1). Data region outside the Canada commitment: United States.
  - Canada region: no; source: https://docs.sentry.io/organization/data-storage-location/ (checked 2026-11-13)
- **PostHog Cloud** (product analytics): gap (RES-1). Data region outside the Canada commitment: United States.
  - Canada region: no; source: https://posthog.com/subprocessors (checked 2026-11-13)
- **Intercom** (support): gap (RES-3). Registry says the vendor offers no Canadian region. Registry note: Listed hosting is "USA (us-east-1)", "Dublin, Ireland (eu-west-1), and Sydney, Australia." Canada is not listed.
  - Canada region: no; source: https://www.intercom.com/help/en/articles/8106177-how-data-is-hosted-and-processed-in-intercom (checked 2026-11-13)
- **Amazon Web Services (AWS)** (cloud): ok (RES-2). All known regions are in Canada: CA (detected).

## agreements: Under what agreement (for example a BAA or DPA) does each vendor process data?

_Answerability: evidence._

Draft: agreement status per vendor. "Declared" means stated in grema-trace.yaml, not verified against a signed document.
- **AWS Bedrock** (LLM): no agreement declared **[needs human confirmation]**. Agreement (BAA) offered: yes; source: https://aws.amazon.com/compliance/hipaa-compliance/ (checked 2026-12-22)
- **OpenAI API** (LLM): agreement declared signed **[needs human confirmation]**. Agreement (BAA) offered: yes; source: https://developers.openai.com/api/docs/changelog (checked 2026-12-22)
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): agreement declared signed **[needs human confirmation]**. Agreement (BAA) offered: yes; source: https://aws.amazon.com/compliance/hipaa-eligible-services-reference/ (checked 2026-11-13)
- **Pinecone** (vector store): agreement declared signed **[needs human confirmation]**. Agreement (BAA) offered: on request; source: https://www.pinecone.io/security/ (checked 2026-12-22)
- **Langfuse Cloud** (LLM tracing): no agreement declared **[needs human confirmation]**. Agreement (BAA) offered: yes; source: https://langfuse.com/security/hipaa (checked 2026-12-22)
- **Sentry** (error tracking): agreement declared signed **[needs human confirmation]**. Agreement (BAA) offered: yes; source: https://sentry.io/trust/privacy/ (checked 2026-12-22)
- **PostHog Cloud** (product analytics): no agreement declared **[needs human confirmation]**. Agreement (BAA) offered: yes; source: https://posthog.com/docs/privacy/hipaa-compliance (checked 2026-12-22)
- **Intercom** (support): no agreement declared **[needs human confirmation]**. Agreement (BAA) offered: enterprise plans only; source: https://www.intercom.com/help/en/articles/8827723-contacts-faqs (checked 2026-12-22)
- **Amazon Web Services (AWS)** (cloud): agreement declared signed **[needs human confirmation]**. Agreement (BAA) offered: yes; source: https://aws.amazon.com/compliance/hipaa-compliance/ (checked 2026-12-22)

## training: Is customer or patient data used to train AI models?

_Answerability: evidence._

Draft: training use of inputs per vendor, from registry defaults and declared opt-outs.
- **AWS Bedrock** (LLM): Trains on inputs by default: no; source: https://aws.amazon.com/bedrock/faqs/ (checked 2026-12-22)
- **OpenAI API** (LLM): Trains on inputs by default: no; source: https://developers.openai.com/api/docs/guides/your-data (checked 2026-12-22). Declared training opt-out: yes **[needs human confirmation]**
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): Trains on inputs by default: yes by default, opt-out available; source: https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_ai-opt-out.html (checked 2026-12-22). Declared training opt-out: yes **[needs human confirmation]**
- **Pinecone** (vector store): Trains on inputs by default: unknown, verify with vendor; source: https://www.pinecone.io/legal/master-subscription-agreement/ (checked 2026-11-13) **[needs human confirmation]**
- **Langfuse Cloud** (LLM tracing): Trains on inputs by default: no; source: https://langfuse.com/security/privacy-faq (checked 2026-12-22)

## retention: How long do AI vendors retain inputs and outputs, and is zero data retention enabled?

_Answerability: evidence._

Draft: retention per vendor.
- **AWS Bedrock** (LLM): Default retention: model-dependent: none for most models; up to 30 days for some (OpenAI flagged traffic, Claude Fable 5.x all traffic); source: https://docs.aws.amazon.com/bedrock/latest/userguide/abuse-detection.html (checked 2026-11-13); Zero-retention option: available; source: https://docs.aws.amazon.com/bedrock/latest/userguide/data-retention.html (checked 2026-12-22)
- **OpenAI API** (LLM): Default retention: up to 30 days (abuse monitoring logs); application state for stateful features until deleted; source: https://developers.openai.com/api/docs/guides/your-data (checked 2026-11-13); Zero-retention option: on request; source: https://developers.openai.com/api/docs/guides/your-data (checked 2026-12-22). Declared zero retention not enabled **[needs human confirmation]**
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): Default retention: Batch transcripts in service-managed bucket deleted at 90-day job expiry; content may also be stored for service improvement unless opted out; source: https://docs.aws.amazon.com/transcribe/latest/dg/input.html (checked 2026-11-13); Zero-retention option: unknown, verify with vendor; source: https://aws.amazon.com/transcribe/faqs/ (checked 2026-11-13) **[needs human confirmation]**. Declared zero retention enabled **[needs human confirmation]**
- **Pinecone** (vector store): Default retention: Customer data kept for the term of the agreement; deleted after termination per Documentation; source: https://www.pinecone.io/legal/data-processing-addendum/ (checked 2026-11-13); Zero-retention option: unknown, verify with vendor; source: https://www.pinecone.io/legal/master-subscription-agreement/ (checked 2026-11-13) **[needs human confirmation]**
- **Langfuse Cloud** (LLM tracing): Default retention: Indefinite while account is active unless a project retention policy is set (Pro/Enterprise); source: https://langfuse.com/security/privacy-faq (checked 2026-12-22); Zero-retention option: unknown, verify with vendor; source: https://langfuse.com/docs/administration/data-retention (checked 2026-11-13) **[needs human confirmation]**

## subprocessors: Which sub-processors do you use, and where are their own sub-processor lists published?

_Answerability: evidence._

Draft: our sub-processors for the scanned product include the 9 vendors below. Compare with the customer-facing sub-processor list. **[needs human confirmation]**
- **AWS Bedrock** (LLM): Vendor sub-processor page: https://aws.amazon.com/compliance/sub-processors/; source: https://aws.amazon.com/compliance/sub-processors/ (checked 2026-11-13)
- **OpenAI API** (LLM): Vendor sub-processor page: https://openai.com/policies/sub-processor-list/; source: https://developers.openai.com/api/docs/guides/data-residency (checked 2026-11-13)
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): Vendor sub-processor page: https://aws.amazon.com/compliance/sub-processors/; source: https://aws.amazon.com/compliance/sub-processors/ (checked 2026-11-13)
- **Pinecone** (vector store): Vendor sub-processor page: https://trust.pinecone.io/subprocessors; source: https://trust.pinecone.io/ (checked 2026-11-13)
- **Langfuse Cloud** (LLM tracing): Vendor sub-processor page: https://clickhouse.com/legal/agreements/langfuse-subprocessors; source: https://clickhouse.com/legal/agreements/langfuse-subprocessors (checked 2026-11-13)
- **Sentry** (error tracking): Vendor sub-processor page: https://sentry.io/legal/subprocessors/; source: https://sentry.io/legal/subprocessors/ (checked 2026-11-13)
- **PostHog Cloud** (product analytics): Vendor sub-processor page: https://posthog.com/subprocessors; source: https://posthog.com/subprocessors (checked 2026-11-13)
- **Intercom** (support): Vendor sub-processor page: https://www.intercom.com/legal/subprocessors-list; source: https://www.intercom.com/legal/subprocessors-list (checked 2026-11-13)
- **Amazon Web Services (AWS)** (cloud): Vendor sub-processor page: https://aws.amazon.com/compliance/sub-processors/; source: https://aws.amazon.com/compliance/sub-processors/ (checked 2026-11-13)

## telemetry: Could patient data reach logging, tracing, error tracking, analytics or support tools?

_Answerability: evidence._

Draft: these tools receive application data. Whether payloads include patient data depends on configuration (prompt capture, request bodies, session replay, masking) that a static scan cannot confirm. **[needs human confirmation]**
- **Langfuse Cloud** (LLM tracing): evidence `backend/pyproject.toml:13`, `backend/app/llm.py:6`; register status gap.
  - `backend/app/llm.py:6`: OpenAI calls wrapped by Langfuse: prompts and completions are captured in traces by default.
- **Sentry** (error tracking): evidence `backend/pyproject.toml:16`, `web/package.json:9`; register status gap.
  - `backend/app/telemetry.py:10`: Sends default PII (user details, cookies, headers) to the error tracker.
  - `backend/app/telemetry.py:10`: Sends full request bodies to the error tracker.
  - `web/src/main.tsx:9`: Session replay with text or input masking turned off.
- **PostHog Cloud** (product analytics): evidence `backend/pyproject.toml:17`, `web/package.json:10`; register status gap.
  - `web/src/analytics.ts:6`: Session recording configured; check masking and which pages are recorded.
  - `web/src/analytics.ts:6`: Session recording with input masking turned off.
- **Intercom** (support): evidence `web/package.json:8`, `web/src/support.ts:1`; register status gap.

## change-control: How are new AI vendors approved, and how would you notice an unapproved one?

_Answerability: evidence._

Draft: CI runs `grema-trace diff` against an approved vendor baseline (`.github/workflows/deploy.yml:11`), so a pull request that adds an unregistered vendor fails the check. Describe who approves baseline changes. **[needs human confirmation]**

---

_Generated by grema-trace v0.3.0. An engineering aid, not legal advice or a compliance attestation. Registry facts carry their source and check date and must be verified. Detection is heuristic and can miss vendors or misattribute them._
