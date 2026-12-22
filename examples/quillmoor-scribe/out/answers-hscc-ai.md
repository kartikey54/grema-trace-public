# AI due-diligence answers (draft): HSCC Third-Party AI Risk and Supply Chain Transparency Guide, Appendix G (AI vendor questions)

Scanned: `quillmoor-scribe`. Scope: 19 files scanned; skipped: 0 ignored, 0 binary, 0 over 1 MB, 0 unreadable; no lines cut (limit 4096 characters). Ignore file: none. Registry: builtin (grema-trace 0.3.0, 62 vendors, facts checked 2026-11-13 to 2026-12-22).

Commitments: data residency CA, zero retention at AI vendors, no training on customer data.

Question set: HSCC Third-Party AI Risk and Supply Chain Transparency Guide, Appendix G (AI vendor questions), Health Sector Coordinating Council (HSCC) Cybersecurity Working Group, 2026-04, version April 2026. Source: https://healthsectorcouncil.org/wp-content/uploads/2026/04/AI-Third-Party-Risk-Guide.pdf
Reuse: No open licence found; the landing page says all rights reserved. Questions are referenced by their Appendix G number with a short paraphrase in our own words. Read the original wording, including lettered sub-questions, in the source PDF.

Coverage: 101 questions. 11 evidence-backed (drafted from scan evidence and registry facts), 5 declared (rely on grema-trace.yaml, **[needs human confirmation]**), 85 policy-only (not answerable from code).

Drafted from the vendor register for `quillmoor-scribe`. grema-trace covers only the AI vendor and data-handling slice of a security review; it says nothing about your security program. Every answer needs review before it is sent. Items marked **[needs human confirmation]** rely on an unknown fact, a fact without a source, or a declaration. Unknown registry facts read "unknown, verify with vendor". Question topics are paraphrased; read the original wording at the source.

## 1.1: Problem the AI addresses and fit with strategic goals

_Answerability: policy (source Appendix G section 1, p. 74)._

Not answerable from code; answer from your policies.

## 1.2: Evidence the AI supports the intended outcomes, and the KPIs used

_Answerability: policy (source Appendix G section 1, p. 74)._

Not answerable from code; answer from your policies.

## 1.3: Non-AI alternatives considered and why AI is justified

_Answerability: policy (source Appendix G section 1, p. 74)._

Not answerable from code; answer from your policies.

## 1.4: Workflow and usage pattern the vendor recommends

_Answerability: policy (source Appendix G section 1, p. 74)._

Not answerable from code; answer from your policies.

## 1.5: Comparison with the current workflow and the change effort involved

_Answerability: policy (source Appendix G section 1, p. 75)._

Not answerable from code; answer from your policies.

## 1.6: Preliminary risk class (low to critical) across safety, PHI and regulatory exposure

_Answerability: policy (source Appendix G section 1, p. 75)._

Not answerable from code; answer from your policies.

## 1.7: Stakeholders who must be engaged in the procurement

_Answerability: policy (source Appendix G section 1, p. 75)._

Not answerable from code; answer from your policies.

## 2.1: Whether the service handles PHI, and what kind of model it uses

_Answerability: evidence (source Appendix G section 2, p. 75)._

Draft: the code and configuration scan found 5 service(s) in this group.
- **AWS Bedrock** (LLM): evidence `backend/app/llm.py:11`; register status verify.
- **OpenAI API** (LLM): evidence `backend/pyproject.toml:12`, `.env.example:4`; register status gap.
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): evidence `backend/pyproject.toml:11`, `backend/app/transcribe.py:3`; register status verify.
- **Pinecone** (vector store): evidence `backend/pyproject.toml:14`, `backend/app/vectors.py:4`; register status verify.
- **Langfuse Cloud** (LLM tracing): evidence `backend/pyproject.toml:13`, `backend/app/llm.py:6`; register status gap.
- Also found unrecognized AI-looking identifiers that need review: `VOYAGE_API_KEY`, `voyageai` (see the register). **[needs human confirmation]**
Detection is heuristic: confirm no service is missing from this list. **[needs human confirmation]**

## 2.2: Signed BAA, its coverage of AI processing, and BAAs with subcontractors

_Answerability: declared (source Appendix G section 2, p. 75)._

**[needs human confirmation]** This answer relies on statements in grema-trace.yaml (what the company says it has signed, configured or promised), not on scan evidence.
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

## 2.3: Whether PHI is used to train the model, and how it is anonymised or segregated

_Answerability: evidence (source Appendix G section 2, p. 75)._

Draft: training use of inputs per vendor, from registry defaults and declared opt-outs.
- **AWS Bedrock** (LLM): Trains on inputs by default: no; source: https://aws.amazon.com/bedrock/faqs/ (checked 2026-12-22)
- **OpenAI API** (LLM): Trains on inputs by default: no; source: https://developers.openai.com/api/docs/guides/your-data (checked 2026-12-22). Declared training opt-out: yes **[needs human confirmation]**
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): Trains on inputs by default: yes by default, opt-out available; source: https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_ai-opt-out.html (checked 2026-12-22). Declared training opt-out: yes **[needs human confirmation]**
- **Pinecone** (vector store): Trains on inputs by default: unknown, verify with vendor; source: https://www.pinecone.io/legal/master-subscription-agreement/ (checked 2026-11-13) **[needs human confirmation]**
- **Langfuse Cloud** (LLM tracing): Trains on inputs by default: no; source: https://langfuse.com/security/privacy-faq (checked 2026-12-22)

## 2.4: Use of de-identified data and how de-identification is validated

_Answerability: policy (source Appendix G section 2, p. 76)._

Not answerable from code; answer from your policies.

## 2.5: Evidence of meeting HIPAA, HITECH and state privacy law

_Answerability: policy (source Appendix G section 2, p. 76)._

Not answerable from code; answer from your policies.

## 2.6: Who can access customer data, subcontractors included

_Answerability: evidence (source Appendix G section 2, p. 76)._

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

## 2.7: Data residency requirements, how they are enforced, offshore processing

_Answerability: declared (source Appendix G section 2, p. 76)._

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

## 2.8: Handling of data subject rights such as access, deletion and portability

_Answerability: policy (source Appendix G section 2, p. 76)._

Not answerable from code; answer from your policies.

## 2.9: Anonymisation methods and how they are validated

_Answerability: policy (source Appendix G section 2, p. 76)._

Not answerable from code; answer from your policies.

## 2.10: Retention periods for customer data, prompt logs and training data

_Answerability: evidence (source Appendix G section 2, p. 76)._

Draft: retention per vendor.
- **AWS Bedrock** (LLM): Default retention: model-dependent: none for most models; up to 30 days for some (OpenAI flagged traffic, Claude Fable 5.x all traffic); source: https://docs.aws.amazon.com/bedrock/latest/userguide/abuse-detection.html (checked 2026-11-13); Zero-retention option: available; source: https://docs.aws.amazon.com/bedrock/latest/userguide/data-retention.html (checked 2026-12-22)
- **OpenAI API** (LLM): Default retention: up to 30 days (abuse monitoring logs); application state for stateful features until deleted; source: https://developers.openai.com/api/docs/guides/your-data (checked 2026-11-13); Zero-retention option: on request; source: https://developers.openai.com/api/docs/guides/your-data (checked 2026-12-22). Declared zero retention not enabled **[needs human confirmation]**
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): Default retention: Batch transcripts in service-managed bucket deleted at 90-day job expiry; content may also be stored for service improvement unless opted out; source: https://docs.aws.amazon.com/transcribe/latest/dg/input.html (checked 2026-11-13); Zero-retention option: unknown, verify with vendor; source: https://aws.amazon.com/transcribe/faqs/ (checked 2026-11-13) **[needs human confirmation]**. Declared zero retention enabled **[needs human confirmation]**
- **Pinecone** (vector store): Default retention: Customer data kept for the term of the agreement; deleted after termination per Documentation; source: https://www.pinecone.io/legal/data-processing-addendum/ (checked 2026-11-13); Zero-retention option: unknown, verify with vendor; source: https://www.pinecone.io/legal/master-subscription-agreement/ (checked 2026-11-13) **[needs human confirmation]**
- **Langfuse Cloud** (LLM tracing): Default retention: Indefinite while account is active unless a project retention policy is set (Pro/Enterprise); source: https://langfuse.com/security/privacy-faq (checked 2026-12-22); Zero-retention option: unknown, verify with vendor; source: https://langfuse.com/docs/administration/data-retention (checked 2026-11-13) **[needs human confirmation]**

## 2.11: BAAs in place with any external LLM SaaS provider used

_Answerability: declared (source Appendix G section 2, p. 76)._

**[needs human confirmation]** This answer relies on statements in grema-trace.yaml (what the company says it has signed, configured or promised), not on scan evidence.
Draft: agreement status per vendor. "Declared" means stated in grema-trace.yaml, not verified against a signed document.
- **AWS Bedrock** (LLM): no agreement declared **[needs human confirmation]**. Agreement (BAA) offered: yes; source: https://aws.amazon.com/compliance/hipaa-compliance/ (checked 2026-12-22)
- **OpenAI API** (LLM): agreement declared signed **[needs human confirmation]**. Agreement (BAA) offered: yes; source: https://developers.openai.com/api/docs/changelog (checked 2026-12-22)
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): agreement declared signed **[needs human confirmation]**. Agreement (BAA) offered: yes; source: https://aws.amazon.com/compliance/hipaa-eligible-services-reference/ (checked 2026-11-13)

## 2.12: Security frameworks and certifications held (for example SOC 2, HITRUST)

_Answerability: policy (source Appendix G section 2, p. 77)._

Not answerable from code; answer from your policies.

## 2.13: Existence of an AI-specific privacy policy

_Answerability: policy (source Appendix G section 2, p. 77)._

Not answerable from code; answer from your policies.

## 2.14: Responsible AI principles and evidence they are followed

_Answerability: policy (source Appendix G section 2, p. 77)._

Not answerable from code; answer from your policies.

## 2.15: Penetration testing and vulnerability remediation cadence

_Answerability: policy (source Appendix G section 2, p. 77)._

Not answerable from code; answer from your policies.

## 2.16: Enforcement of multi-factor authentication

_Answerability: policy (source Appendix G section 2, p. 77)._

Not answerable from code; answer from your policies.

## 2.17: Cyber incident response plan and customer notification

_Answerability: policy (source Appendix G section 2, p. 77)._

Not answerable from code; answer from your policies.

## 2.18: Audit logging of activity and whether customers can get the logs

_Answerability: policy (source Appendix G section 2, p. 77)._

Not answerable from code; answer from your policies.

## 2.19: Whether data in chat or prompt logs is masked or restricted

_Answerability: evidence (source Appendix G section 2, p. 77)._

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

## 2.20: How the product integrates with the EHR and clinical systems

_Answerability: policy (source Appendix G section 2, p. 78)._

Not answerable from code; answer from your policies.

## 2.21: Onboarding, training and support offered

_Answerability: policy (source Appendix G section 2, p. 78)._

Not answerable from code; answer from your policies.

## 2.22: Configurable, role-based user permissions

_Answerability: policy (source Appendix G section 2, p. 78)._

Not answerable from code; answer from your policies.

## 2.23: Warranties and service levels for performance and compliance

_Answerability: policy (source Appendix G section 2, p. 78)._

Not answerable from code; answer from your policies.

## 2.24: Return and destruction of data when the contract ends

_Answerability: policy (source Appendix G section 2, p. 78)._

Not answerable from code; answer from your policies.

## 2.25: Who owns the data and insights derived from it

_Answerability: policy (source Appendix G section 2, p. 78)._

Not answerable from code; answer from your policies.

## 3.1: Vendor process for keeping an inventory of its own AI tools

_Answerability: policy (source Appendix G section 3, p. 78)._

Not answerable from code; answer from your policies.

## 3.2: Customer-facing inventory of AI components and their versions

_Answerability: evidence (source Appendix G section 3, p. 79)._

Draft: the code and configuration scan found 5 service(s) in this group.
- **AWS Bedrock** (LLM): evidence `backend/app/llm.py:11`; register status verify.
- **OpenAI API** (LLM): evidence `backend/pyproject.toml:12`, `.env.example:4`; register status gap.
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): evidence `backend/pyproject.toml:11`, `backend/app/transcribe.py:3`; register status verify.
- **Pinecone** (vector store): evidence `backend/pyproject.toml:14`, `backend/app/vectors.py:4`; register status verify.
- **Langfuse Cloud** (LLM tracing): evidence `backend/pyproject.toml:13`, `backend/app/llm.py:6`; register status gap.
- Also found unrecognized AI-looking identifiers that need review: `VOYAGE_API_KEY`, `voyageai` (see the register). **[needs human confirmation]**
Detection is heuristic: confirm no service is missing from this list. **[needs human confirmation]**

## 3.3: Ownership and accountability assigned for each AI system

_Answerability: policy (source Appendix G section 3, p. 79)._

Not answerable from code; answer from your policies.

## 3.4: Keeping the AI inventory current and notifying customers of changes

_Answerability: evidence (source Appendix G section 3, p. 79)._

Draft: CI runs `grema-trace diff` against an approved vendor baseline (`.github/workflows/deploy.yml:11`), so a pull request that adds an unregistered vendor fails the check. Describe who approves baseline changes. **[needs human confirmation]**

## 3.5: How the model was trained, tested and validated

_Answerability: policy (source Appendix G section 3, p. 79)._

Not answerable from code; answer from your policies.

## 3.6: Sources, provenance and licensing of training data

_Answerability: policy (source Appendix G section 3, p. 79)._

Not answerable from code; answer from your policies.

## 3.7: Quality assurance of training data

_Answerability: policy (source Appendix G section 3, p. 79)._

Not answerable from code; answer from your policies.

## 3.8: Lineage of data from source through to model output

_Answerability: policy (source Appendix G section 3, p. 79)._

Not answerable from code; answer from your policies.

## 3.9: Controls against data poisoning and adversarial inputs

_Answerability: policy (source Appendix G section 3, p. 79)._

Not answerable from code; answer from your policies.

## 3.10: Redaction of PHI or PII before training or processing

_Answerability: policy (source Appendix G section 3, p. 80)._

Not answerable from code; answer from your policies.

## 3.11: Governance of synthetic data generation

_Answerability: policy (source Appendix G section 3, p. 80)._

Not answerable from code; answer from your policies.

## 3.12: Assessment and mitigation of bias across demographic groups

_Answerability: policy (source Appendix G section 3, p. 80)._

Not answerable from code; answer from your policies.

## 3.13: What users can see about how outputs are produced

_Answerability: policy (source Appendix G section 3, p. 80)._

Not answerable from code; answer from your policies.

## 3.14: Keeping data and outputs accurate over time

_Answerability: policy (source Appendix G section 3, p. 80)._

Not answerable from code; answer from your policies.

## 3.15: Behaviour and handling when the AI fails or is wrong

_Answerability: policy (source Appendix G section 3, p. 80)._

Not answerable from code; answer from your policies.

## 3.16: Safety impact level if the product fails

_Answerability: policy (source Appendix G section 3, p. 80)._

Not answerable from code; answer from your policies.

## 3.17: Analysis of impact on patient and user safety

_Answerability: policy (source Appendix G section 3, p. 81)._

Not answerable from code; answer from your policies.

## 3.18: Clinical or diagnostic decisions made without a human

_Answerability: policy (source Appendix G section 3, p. 81)._

Not answerable from code; answer from your policies.

## 3.19: Hardening of the AI infrastructure

_Answerability: policy (source Appendix G section 3, p. 81)._

Not answerable from code; answer from your policies.

## 3.20: Protection against model theft or reverse engineering

_Answerability: policy (source Appendix G section 3, p. 81)._

Not answerable from code; answer from your policies.

## 3.21: Mitigation of prompt injection and adversarial attacks

_Answerability: policy (source Appendix G section 3, p. 81)._

Not answerable from code; answer from your policies.

## 3.22: Monitoring for abnormal AI behaviour

_Answerability: policy (source Appendix G section 3, p. 81)._

Not answerable from code; answer from your policies.

## 3.23: AI security standards the vendor follows

_Answerability: policy (source Appendix G section 3, p. 81)._

Not answerable from code; answer from your policies.

## 3.24: Use of multitenant SaaS generative AI services

_Answerability: evidence (source Appendix G section 3, p. 82)._

Draft: the code and configuration scan found 3 service(s) in this group.
- **AWS Bedrock** (LLM): evidence `backend/app/llm.py:11`; register status verify.
- **OpenAI API** (LLM): evidence `backend/pyproject.toml:12`, `.env.example:4`; register status gap.
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): evidence `backend/pyproject.toml:11`, `backend/app/transcribe.py:3`; register status verify.
- Also found unrecognized AI-looking identifiers that need review: `VOYAGE_API_KEY`, `voyageai` (see the register). **[needs human confirmation]**
Detection is heuristic: confirm no service is missing from this list. **[needs human confirmation]**

## 3.25: Sandbox validation of safety and impact before release

_Answerability: policy (source Appendix G section 3, p. 82)._

Not answerable from code; answer from your policies.

## 3.26: Telling users when they are interacting with a chatbot

_Answerability: policy (source Appendix G section 3, p. 82)._

Not answerable from code; answer from your policies.

## 3.27: Periodic or continuous monitoring of AI risk

_Answerability: policy (source Appendix G section 3, p. 82)._

Not answerable from code; answer from your policies.

## 3.28: Internal AI governance framework

_Answerability: policy (source Appendix G section 3, p. 82)._

Not answerable from code; answer from your policies.

## 3.29: Who oversees the model and its underlying data

_Answerability: policy (source Appendix G section 3, p. 82)._

Not answerable from code; answer from your policies.

## 3.30: Model development lifecycle and approval steps

_Answerability: policy (source Appendix G section 3, p. 83)._

Not answerable from code; answer from your policies.

## 3.31: Model version control and rollback

_Answerability: policy (source Appendix G section 3, p. 83)._

Not answerable from code; answer from your policies.

## 3.32: Completed risk assessments covering failure modes and harm

_Answerability: policy (source Appendix G section 3, p. 83)._

Not answerable from code; answer from your policies.

## 3.33: Audit logs for AI processing and outputs

_Answerability: policy (source Appendix G section 3, p. 83)._

Not answerable from code; answer from your policies.

## 3.34: Monitoring for model drift and degradation

_Answerability: policy (source Appendix G section 3, p. 83)._

Not answerable from code; answer from your policies.

## 3.35: Meaningful explanations of decisions

_Answerability: policy (source Appendix G section 3, p. 83)._

Not answerable from code; answer from your policies.

## 3.36: Documentation of model architecture and training

_Answerability: policy (source Appendix G section 3, p. 83)._

Not answerable from code; answer from your policies.

## 3.37: Communicating decision boundaries and confidence

_Answerability: policy (source Appendix G section 3, p. 84)._

Not answerable from code; answer from your policies.

## 3.38: Finding and fixing model vulnerabilities

_Answerability: policy (source Appendix G section 3, p. 84)._

Not answerable from code; answer from your policies.

## 3.39: Ways to contest or appeal AI decisions

_Answerability: policy (source Appendix G section 3, p. 84)._

Not answerable from code; answer from your policies.

## 3.40: FDA medical device obligations

_Answerability: policy (source Appendix G section 3, p. 84)._

Not answerable from code; answer from your policies.

## 3.41: International rules such as the EU AI Act, MDR and IVDR

_Answerability: policy (source Appendix G section 3, p. 84)._

Not answerable from code; answer from your policies.

## 3.42: Clinical validation of diagnostic or clinical AI

_Answerability: policy (source Appendix G section 3, p. 84)._

Not answerable from code; answer from your policies.

## 3.43: HIPAA obligations within AI processing workflows

_Answerability: policy (source Appendix G section 3, p. 84)._

Not answerable from code; answer from your policies.

## 3.44: Quality management system for clinical AI

_Answerability: policy (source Appendix G section 3, p. 85)._

Not answerable from code; answer from your policies.

## 3.45: Keeping up with changing AI governance requirements

_Answerability: policy (source Appendix G section 3, p. 85)._

Not answerable from code; answer from your policies.

## 3.46: Impact assessments for high-risk uses

_Answerability: policy (source Appendix G section 3, p. 85)._

Not answerable from code; answer from your policies.

## 3.47: Channels for reporting AI incidents or failures

_Answerability: policy (source Appendix G section 3, p. 85)._

Not answerable from code; answer from your policies.

## 3.48: Maintenance: patches, upgrades and model updates

_Answerability: policy (source Appendix G section 3, p. 85)._

Not answerable from code; answer from your policies.

## 3.49: Uptime and support service levels

_Answerability: policy (source Appendix G section 3, p. 85)._

Not answerable from code; answer from your policies.

## 3.50: Training staff to use and supervise the AI

_Answerability: policy (source Appendix G section 3, p. 85)._

Not answerable from code; answer from your policies.

## 3.51: Third-party models, APIs or data services used

_Answerability: evidence (source Appendix G section 3, p. 85)._

Draft: the code and configuration scan found 9 service(s) in this group.
- **AWS Bedrock** (LLM): evidence `backend/app/llm.py:11`; register status verify.
- **OpenAI API** (LLM): evidence `backend/pyproject.toml:12`, `.env.example:4`; register status gap.
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): evidence `backend/pyproject.toml:11`, `backend/app/transcribe.py:3`; register status verify.
- **Pinecone** (vector store): evidence `backend/pyproject.toml:14`, `backend/app/vectors.py:4`; register status verify.
- **Langfuse Cloud** (LLM tracing): evidence `backend/pyproject.toml:13`, `backend/app/llm.py:6`; register status gap.
- **Sentry** (error tracking): evidence `backend/pyproject.toml:16`, `web/package.json:9`; register status gap.
- **PostHog Cloud** (product analytics): evidence `backend/pyproject.toml:17`, `web/package.json:10`; register status gap.
- **Intercom** (support): evidence `web/package.json:8`, `web/src/support.ts:1`; register status gap.
- **Amazon Web Services (AWS)** (cloud): evidence `backend/pyproject.toml:10`, `backend/app/llm.py:5`; register status covered.
Detection is heuristic: confirm no service is missing from this list. **[needs human confirmation]**

## 3.52: Whether third-party providers are under BAAs

_Answerability: declared (source Appendix G section 3, p. 86)._

**[needs human confirmation]** This answer relies on statements in grema-trace.yaml (what the company says it has signed, configured or promised), not on scan evidence.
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

## 3.53: How the vendor assesses and monitors its own vendors

_Answerability: policy (source Appendix G section 3, p. 86)._

Not answerable from code; answer from your policies.

## 3.54: Use of HIC-SCRiM or a similar supply chain risk assessment

_Answerability: policy (source Appendix G section 3, p. 86)._

Not answerable from code; answer from your policies.

## 3.55: How AI service providers are assessed and monitored

_Answerability: evidence (source Appendix G section 3, p. 86)._

Draft: CI runs `grema-trace diff` against an approved vendor baseline (`.github/workflows/deploy.yml:11`), so a pull request that adds an unregistered vendor fails the check. Describe who approves baseline changes. **[needs human confirmation]**

## 3.56: Data sharing agreements governing AI vendor relationships

_Answerability: declared (source Appendix G section 3, p. 86)._

**[needs human confirmation]** This answer relies on statements in grema-trace.yaml (what the company says it has signed, configured or promised), not on scan evidence.
Draft: agreement status per vendor. "Declared" means stated in grema-trace.yaml, not verified against a signed document.
- **AWS Bedrock** (LLM): no agreement declared **[needs human confirmation]**. Agreement (BAA) offered: yes; source: https://aws.amazon.com/compliance/hipaa-compliance/ (checked 2026-12-22)
- **OpenAI API** (LLM): agreement declared signed **[needs human confirmation]**. Agreement (BAA) offered: yes; source: https://developers.openai.com/api/docs/changelog (checked 2026-12-22)
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): agreement declared signed **[needs human confirmation]**. Agreement (BAA) offered: yes; source: https://aws.amazon.com/compliance/hipaa-eligible-services-reference/ (checked 2026-11-13)
- **Pinecone** (vector store): agreement declared signed **[needs human confirmation]**. Agreement (BAA) offered: on request; source: https://www.pinecone.io/security/ (checked 2026-12-22)
- **Langfuse Cloud** (LLM tracing): no agreement declared **[needs human confirmation]**. Agreement (BAA) offered: yes; source: https://langfuse.com/security/hipaa (checked 2026-12-22)

## 3.57: Validating the performance and security of third-party models

_Answerability: policy (source Appendix G section 3, p. 86)._

Not answerable from code; answer from your policies.

## 3.58: Contingency plans if an AI service is disrupted

_Answerability: policy (source Appendix G section 3, p. 86)._

Not answerable from code; answer from your policies.

## 3.59: Named contact for AI governance

_Answerability: policy (source Appendix G section 3, p. 87)._

Not answerable from code; answer from your policies.

## 3.60: Putting AI ethics principles into practice and monitoring them

_Answerability: policy (source Appendix G section 3, p. 87)._

Not answerable from code; answer from your policies.

## 3.61: Intended and prohibited uses in healthcare

_Answerability: policy (source Appendix G section 3, p. 87)._

Not answerable from code; answer from your policies.

## 3.62: Human oversight of AI-influenced decisions

_Answerability: policy (source Appendix G section 3, p. 87)._

Not answerable from code; answer from your policies.

## 3.63: AI ethics board or review process

_Answerability: policy (source Appendix G section 3, p. 87)._

Not answerable from code; answer from your policies.

## 3.64: Disclosure of generative AI or LLM use

_Answerability: evidence (source Appendix G section 3, p. 87)._

Draft: the code and configuration scan found 3 service(s) in this group.
- **AWS Bedrock** (LLM): evidence `backend/app/llm.py:11`; register status verify.
- **OpenAI API** (LLM): evidence `backend/pyproject.toml:12`, `.env.example:4`; register status gap.
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): evidence `backend/pyproject.toml:11`, `backend/app/transcribe.py:3`; register status verify.
- Also found unrecognized AI-looking identifiers that need review: `VOYAGE_API_KEY`, `voyageai` (see the register). **[needs human confirmation]**
Detection is heuristic: confirm no service is missing from this list. **[needs human confirmation]**

## 3.65: Indemnification for harm caused by AI outputs or errors

_Answerability: policy (source Appendix G section 3, p. 87)._

Not answerable from code; answer from your policies.

## 3.66: Warranties covering performance and compliance

_Answerability: policy (source Appendix G section 3, p. 87)._

Not answerable from code; answer from your policies.

## 3.67: Retention and destruction of data after termination

_Answerability: policy (source Appendix G section 3, p. 88)._

Not answerable from code; answer from your policies.

## 3.68: Liability for harmful clinical recommendations

_Answerability: policy (source Appendix G section 3, p. 88)._

Not answerable from code; answer from your policies.

## 3.69: Ownership of data and derived insights

_Answerability: policy (source Appendix G section 3, p. 88)._

Not answerable from code; answer from your policies.

---

_Generated by grema-trace v0.3.0. An engineering aid, not legal advice or a compliance attestation. Registry facts carry their source and check date and must be verified. Detection is heuristic and can miss vendors or misattribute them._
