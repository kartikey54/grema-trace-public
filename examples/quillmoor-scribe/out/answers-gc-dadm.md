# AI due-diligence answers (draft): Directive on Automated Decision-Making, section 6 and Appendix C (requirements)

Scanned: `quillmoor-scribe`. Scope: 19 files scanned; skipped: 0 ignored, 0 binary, 0 over 1 MB, 0 unreadable; no lines cut (limit 4096 characters). Ignore file: none. Registry: builtin (grema-trace 0.3.0, 62 vendors, facts checked 2026-11-13 to 2026-12-22).

Commitments: data residency CA, zero retention at AI vendors, no training on customer data.

Question set: Directive on Automated Decision-Making, section 6 and Appendix C (requirements), Treasury Board of Canada Secretariat, Government of Canada, 2025-06, version amended 2025-06-24. Source: https://www.tbs-sct.canada.ca/pol/doc-eng.aspx?id=32592
Reuse: Crown copyright (His Majesty the King in Right of Canada, represented by the President of the Treasury Board). Requirements are referenced by clause number with a short paraphrase in our own words. Read the original wording, including sub-clauses, in the source.

Coverage: 27 questions. 5 evidence-backed (drafted from scan evidence and registry facts), 7 declared (rely on grema-trace.yaml, **[needs human confirmation]**), 15 policy-only (not answerable from code).

Drafted from the vendor register for `quillmoor-scribe`. grema-trace covers only the AI vendor and data-handling slice of a security review; it says nothing about your security program. Every answer needs review before it is sent. Items marked **[needs human confirmation]** rely on an unknown fact, a fact without a source, or a declaration. Unknown registry facts read "unknown, verify with vendor". Question topics are paraphrased; read the original wording at the source.

## Results

System: Quillmoor follow-up flag; impact level: II (declared).

| Result | Requirements |
|---|---|
| met | 0 |
| partially met | 3 |
| not met | 2 |
| not applicable | 0 |
| unable to determine | 22 |

Confidence comes from the evidence basis of each result: detected or evaluated (0.9), registry (0.6), declared (0.3), none (0). The score is the mean over the facts the result rests on.

| Requirement | Result | Confidence |
|---|---|---|
| 6.1.1 | unable to determine | none (0.00) |
| 6.1.2 | unable to determine | none (0.00) |
| 6.1.3 | partially met | high (0.90) |
| 6.2.1 | unable to determine | none (0.00) |
| 6.2.2 | unable to determine | none (0.00) |
| 6.2.3 | unable to determine | none (0.00) |
| 6.2.4 | unable to determine | none (0.00) |
| 6.2.5 | unable to determine | none (0.00) |
| 6.2.6 | unable to determine | none (0.00) |
| 6.2.7 | unable to determine | none (0.00) |
| 6.3.1 | partially met | high (0.90) |
| 6.3.2 | partially met | high (0.90) |
| 6.3.3 | unable to determine | none (0.00) |
| 6.3.4 | unable to determine | none (0.00) |
| 6.3.5 | unable to determine | none (0.00) |
| 6.3.6 | not met | medium (0.54) |
| 6.3.7 | unable to determine | none (0.00) |
| 6.3.8 | unable to determine | none (0.00) |
| 6.3.9 | unable to determine | none (0.00) |
| 6.3.10 | unable to determine | none (0.00) |
| 6.3.11 | unable to determine | none (0.00) |
| 6.3.12 | unable to determine | none (0.00) |
| 6.3.13 | unable to determine | none (0.00) |
| 6.3.14 | unable to determine | none (0.00) |
| 6.4.1 | not met | low (0.30) |
| 6.5.1 | unable to determine | none (0.00) |
| 6.5.2 | unable to determine | none (0.00) |

## 6.1.1: Algorithmic Impact Assessment completed, approved and its final results published on the Open Government Portal before production

_Answerability: declared (source 6.1 Algorithmic impact assessment)._

**Result: unable to determine** (confidence none, 0.00; basis: none). Said, not approved (system.aia_published: true in grema-trace.yaml). Check who approved it, against the document itself.

**[needs human confirmation]** This answer relies on statements in grema-trace.yaml (what the company says it has signed, configured or promised), not on scan evidence.
Draft: grema-trace.yaml declares `system.aia_published: true` for Quillmoor follow-up flag. Attach the supporting record. **[needs human confirmation]**

## 6.1.2: Apply the Appendix C requirements for the impact level the assessment determines

_Answerability: policy (source 6.1 Algorithmic impact assessment)._

**Result: unable to determine** (confidence none, 0.00; basis: none). Policy item: grema-trace has no evidence for it.

Not answerable from code; answer from your policies.

## 6.1.3: Review, approve and update the published assessment on a schedule, including when the system's functionality or scope changes

_Answerability: evidence (source 6.1 Algorithmic impact assessment)._

**Result: partially met** (confidence high, 0.90; basis: detected). CI runs a vendor-change check (.github/workflows/deploy.yml:11), so a change in the system's third-party services is detected; the review and approval of the assessment itself is not evidenced.

Draft: CI runs `grema-trace diff` against an approved vendor baseline (`.github/workflows/deploy.yml:11`), so a pull request that adds an unregistered vendor fails the check. Describe who approves baseline changes. **[needs human confirmation]**

## 6.2.1: Notice in every service channel in use that the decision is made or assisted by an automated system (Appendix C, Notice)

_Answerability: policy (source 6.2 Transparency)._

**Result: unable to determine** (confidence none, 0.00; basis: none). Policy item: grema-trace has no evidence for it.

Requirement at the declared impact level II: Same as level I.
Not answerable from code; answer from your policies.

## 6.2.2: Notices are prominent, in plain language and follow the Canada.ca Content Style Guide (6.2.2.1)

_Answerability: policy (source 6.2 Transparency)._

**Result: unable to determine** (confidence none, 0.00; basis: none). Policy item: grema-trace has no evidence for it.

Not answerable from code; answer from your policies.

## 6.2.3: A meaningful explanation to clients of how and why the decision was made (Appendix C, Explanation)

_Answerability: policy (source 6.2 Transparency)._

**Result: unable to determine** (confidence none, 0.00; basis: none). Policy item: grema-trace has no evidence for it.

Requirement at the declared impact level II: The level I explanation is published, and a more detailed plain-language explanation (principal factors, how officers used the output) goes to the client with any decision that denies a benefit or service or involves regulatory action, with a link to the level I explanation.
Not answerable from code; answer from your policies.

## 6.2.4: Decide the appropriate licence for software components, considering open source

_Answerability: policy (source 6.2 Transparency (access to components))._

**Result: unable to determine** (confidence none, 0.00; basis: none). Policy item: grema-trace has no evidence for it.

Not answerable from code; answer from your policies.

## 6.2.5: Obtain and safeguard every released version of the software components the system uses

_Answerability: policy (source 6.2 Transparency (access to components))._

**Result: unable to determine** (confidence none, 0.00; basis: none). Policy item: grema-trace has no evidence for it.

Not answerable from code; answer from your policies.

## 6.2.6: For proprietary components, keep the right to access, test and monitor every released version and to authorize external review and audit (6.2.6.1, 6.2.6.2)

_Answerability: evidence (source 6.2 Transparency (access to components))._

**Result: unable to determine** (confidence none, 0.00; basis: none). The draft lists the evidence found; it cannot decide this requirement on its own.

Draft: the code and configuration scan found 4 service(s) in this group.
- **AWS Bedrock** (LLM): evidence `backend/app/llm.py:11`; register status verify.
- **OpenAI API** (LLM): evidence `backend/pyproject.toml:12`, `.env.example:4`; register status gap.
- **Amazon Transcribe (incl. Transcribe Medical)** (speech-to-text): evidence `backend/pyproject.toml:11`, `backend/app/transcribe.py:3`; register status verify.
- **Pinecone** (vector store): evidence `backend/pyproject.toml:14`, `backend/app/vectors.py:4`; register status verify.
- Also found unrecognized AI-looking identifiers that need review: `VOYAGE_API_KEY`, `voyageai` (see the register). **[needs human confirmation]**
Detection is heuristic: confirm no service is missing from this list. **[needs human confirmation]**

## 6.2.7: Document the decisions and assessments the system makes or assists, supporting testing, monitoring, data governance and reporting

_Answerability: policy (source 6.2 Transparency)._

**Result: unable to determine** (confidence none, 0.00; basis: none). Policy item: grema-trace has no evidence for it.

Not answerable from code; answer from your policies.

## 6.3.1: Before production, test the data, information and model for accuracy, unintended bias and other factors that may unfairly affect outcomes or rights

_Answerability: evidence (source 6.3 Quality assurance)._

**Result: partially met** (confidence high, 0.90; basis: evaluated). Accuracy and bias were tested on data/followup-decisions.csv; outside threshold or not computed: EVAL-DPD, EVAL-DI. Corrective action is not evidenced.

Draft: grema-trace evaluated `data/followup-decisions.csv` natively (200 current rows, 200 baseline rows): accuracy 0.9250, precision 0.9294, recall 0.8977, demographic-parity difference 0.1190, disparate-impact ratio 0.7403, PSI drift 0.0802.
- gap EVAL-DPD: Demographic-parity difference is 0.1190; the threshold is at most 0.1000.
- gap EVAL-DI: Disparate-impact ratio is 0.7403; the threshold is at least 0.8000.
The results describe this dataset only. Confirm it is representative of the system's use. **[needs human confirmation]**

## 6.3.2: Monitor the system's outcomes on a schedule to guard against unintended or unfair outcomes and check compliance

_Answerability: evidence (source 6.3 Quality assurance)._

**Result: partially met** (confidence high, 0.90; basis: evaluated). One monitoring run compared current outcomes with the baseline (PSI within its threshold); a schedule for monitoring is not evidenced.

Draft: grema-trace evaluated `data/followup-decisions.csv` natively (200 current rows, 200 baseline rows): accuracy 0.9250, precision 0.9294, recall 0.8977, demographic-parity difference 0.1190, disparate-impact ratio 0.7403, PSI drift 0.0802.
- gap EVAL-DPD: Demographic-parity difference is 0.1190; the threshold is at most 0.1000.
- gap EVAL-DI: Disparate-impact ratio is 0.7403; the threshold is at least 0.8000.
The results describe this dataset only. Confirm it is representative of the system's use. **[needs human confirmation]**

## 6.3.3: Testing and monitoring assess human rights consistently with the Charter, the Canadian Human Rights Act and the UN Declaration on the Rights of Indigenous Peoples Act

_Answerability: policy (source 6.3 Quality assurance)._

**Result: unable to determine** (confidence none, 0.00; basis: none). Policy item: grema-trace has no evidence for it.

Not answerable from code; answer from your policies.

## 6.3.4: Record client feedback, unexpected impacts, human overrides and failures, and use them to correct issues (6.3.4.1)

_Answerability: policy (source 6.3 Quality assurance)._

**Result: unable to determine** (confidence none, 0.00; basis: none). Policy item: grema-trace has no evidence for it.

Not answerable from code; answer from your policies.

## 6.3.5: Validate that training and input data are relevant, accurate, current and handled under the Policy on Service and Digital and the Privacy Act

_Answerability: policy (source 6.3 Quality assurance (data quality))._

**Result: unable to determine** (confidence none, 0.00; basis: none). Policy item: grema-trace has no evidence for it.

Not answerable from code; answer from your policies.

## 6.3.6: Data the system uses and produces is traceable, protected, appropriately accessed, and lawfully collected, used, retained, disclosed and disposed of

_Answerability: evidence (source 6.3 Quality assurance (data governance))._

**Result: not met** (confidence medium, 0.54; basis: declared, detected, none, registry). The vendor register shows 0 covered, 4 to verify, 5 gap(s) among 9 services: data goes to services that contradict a declared commitment or lack a required safeguard.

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

## 6.3.7: Qualified experts review the system, the assessment and supporting documents; the review or a plain-language summary is published before production (Appendix C, Peer review)

_Answerability: declared (source 6.3 Quality assurance (peer review))._

**Result: unable to determine** (confidence none, 0.00; basis: none). Not declared (system.peer_review_published in grema-trace.yaml).

Requirement at the declared impact level II: Consult at least one qualified expert of the listed kinds (government institution, post-secondary faculty, relevant NGO researcher, specialized contracted vendor, or a TBS-specified advisory board) and publish the review or a plain-language summary on a Government of Canada website.
**[needs human confirmation]** This answer relies on statements in grema-trace.yaml (what the company says it has signed, configured or promised), not on scan evidence.
Draft: grema-trace.yaml does not declare `system.peer_review_published` for Quillmoor follow-up flag. **[needs human confirmation]**

## 6.3.8: Complete a Gender-based Analysis Plus while developing or changing the system (Appendix C, GBA Plus)

_Answerability: declared (source 6.3 Quality assurance (GBA Plus))._

**Result: unable to determine** (confidence none, 0.00; basis: none). Not declared (system.gba_plus_completed in grema-trace.yaml).

Requirement at the declared impact level II: GBA Plus done with the department's diversity and inclusion experts, assessing impacts on population groups (disaggregated data where possible, data gaps named) and measures for the risks found.
**[needs human confirmation]** This answer relies on statements in grema-trace.yaml (what the company says it has signed, configured or promised), not on scan evidence.
Draft: grema-trace.yaml does not declare `system.gba_plus_completed` for Quillmoor follow-up flag. **[needs human confirmation]**

## 6.3.9: Train every employee involved in developing, using or managing the system (Appendix C, Training)

_Answerability: declared (source 6.3 Quality assurance (training))._

**Result: unable to determine** (confidence none, 0.00; basis: none). Not declared (system.training_provided in grema-trace.yaml).

Requirement at the declared impact level II: Same as level I.
**[needs human confirmation]** This answer relies on statements in grema-trace.yaml (what the company says it has signed, configured or promised), not on scan evidence.
Draft: grema-trace.yaml does not declare `system.training_provided` for Quillmoor follow-up flag. **[needs human confirmation]**

## 6.3.10: Risk assessments during development and maintenance, with information management and IT security protections (Policy on Government Security, Policy on Service and Digital)

_Answerability: policy (source 6.3 Quality assurance (security))._

**Result: unable to determine** (confidence none, 0.00; basis: none). Policy item: grema-trace has no evidence for it.

Not answerable from code; answer from your policies.

## 6.3.11: Measures that secure data and model integrity against tampering and unauthorized change

_Answerability: policy (source 6.3 Quality assurance (security))._

**Result: unable to determine** (confidence none, 0.00; basis: none). Policy item: grema-trace has no evidence for it.

Not answerable from code; answer from your policies.

## 6.3.12: Consult the department's legal services from the concept stage

_Answerability: policy (source 6.3 Quality assurance (legal))._

**Result: unable to determine** (confidence none, 0.00; basis: none). Policy item: grema-trace has no evidence for it.

Not answerable from code; answer from your policies.

## 6.3.13: The system allows for human involvement (Appendix C, Ensuring human involvement)

_Answerability: declared (source 6.3 Quality assurance (human involvement))._

**Result: unable to determine** (confidence none, 0.00; basis: none). Said, not approved (system.human_involvement: true in grema-trace.yaml). Check who approved it, against the document itself.

Requirement at the declared impact level II: Same as level I.
**[needs human confirmation]** This answer relies on statements in grema-trace.yaml (what the company says it has signed, configured or promised), not on scan evidence.
Draft: grema-trace.yaml declares `system.human_involvement: true` for Quillmoor follow-up flag. Attach the supporting record. **[needs human confirmation]**

## 6.3.14: Obtain the required approval before production (Appendix C, Approval for the system to operate)

_Answerability: declared (source 6.3 Quality assurance (approval))._

**Result: unable to determine** (confidence none, 0.00; basis: none). Not declared (system.approval_obtained in grema-trace.yaml).

Requirement at the declared impact level II: Same as level I.
**[needs human confirmation]** This answer relies on statements in grema-trace.yaml (what the company says it has signed, configured or promised), not on scan evidence.
Draft: grema-trace.yaml does not declare `system.approval_obtained` for Quillmoor follow-up flag. **[needs human confirmation]**

## 6.4.1: Tell clients the recourse options to challenge the decision; the options are timely, effective and easy to access (6.4.1.1)

_Answerability: declared (source 6.4 Recourse)._

**Result: not met** (confidence low, 0.30; basis: declared). Declared not in place (system.recourse_options: false).

**[needs human confirmation]** This answer relies on statements in grema-trace.yaml (what the company says it has signed, configured or promised), not on scan evidence.
Draft: grema-trace.yaml declares `system.recourse_options: false` for Quillmoor follow-up flag. Attach the supporting record. **[needs human confirmation]**

## 6.5.1: Publish on the Open Government Portal how effective and efficient the system is in meeting program objectives

_Answerability: policy (source 6.5 Reporting)._

**Result: unable to determine** (confidence none, 0.00; basis: none). Policy item: grema-trace has no evidence for it.

Not answerable from code; answer from your policies.

## 6.5.2: Publish on the Open Government Portal how the system's use is fair and transparent and respects human rights and freedoms

_Answerability: policy (source 6.5 Reporting)._

**Result: unable to determine** (confidence none, 0.00; basis: none). Policy item: grema-trace has no evidence for it.

Not answerable from code; answer from your policies.

---

_Generated by grema-trace v0.3.0. An engineering aid, not legal advice or a compliance attestation. Registry facts carry their source and check date and must be verified. Detection is heuristic and can miss vendors or misattribute them._
