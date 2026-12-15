# Question sets

`grema-trace answers --set <id>` drafts answers to a published list of AI vendor due-diligence questions,
using only what the scan and the vendor registry can show. `grema-trace answers --list-sets` lists the
shipped sets; `--set path/to/file.yaml` loads your own.

## What the tool can and cannot answer

grema-trace covers only the AI vendor and data-handling slice of a security review: which AI and data
vendors the code uses, where data is processed and stored, what agreements and retention terms those
vendors offer, whether they train on inputs, sub-processors, and whether CI detects a new vendor. Most
questions in a hospital AI questionnaire are about the company's policies, clinical validation, model
governance, bias, contracts and its security program. The tool cannot answer those and does not try:
they are marked `policy` and the draft says "Not answerable from code; answer from your policies."

Nothing in the output states that a company complies with any law, framework or guide. Every draft needs
review before it is sent.

Each question has one answerability level:

- `evidence`: drafted from scan evidence (file and line) and registry facts (source URL and check date).
- `declared`: depends on the company's own statements in `grema-trace.yaml` (signed agreements,
  residency commitment, opt-outs). The draft opens with **[needs human confirmation]**.
- `policy`: out of scope for the tool. No draft is produced.

## Shipped sets

| Set id | Source | Date | Reuse terms | Questions | Evidence | Declared | Policy |
|---|---|---|---|---|---|---|---|
| `hscc-ai` | Health Sector Coordinating Council (HSCC) Cybersecurity Working Group, *Third-Party AI Risk and Supply Chain Transparency Guide*, Appendix G "AI Vendor Assessment Questions for Procurement and GRC" (PDF pp. 74-88). [PDF](https://healthsectorcouncil.org/wp-content/uploads/2026/04/AI-Third-Party-Risk-Guide.pdf), [landing page](https://healthsectorcouncil.org/ai-cyber-thirdparty/) | April 2026 | No open licence. The landing page says "All rights reserved"; the PDF has no licence statement. Referenced by question number with our own paraphrase. | 101 | 11 | 5 | 85 |
| `chcanys-ai` | Community Health Care Association of New York State (CHCANYS), *AI Vendor Vetting* (questions to ask vendors). [PDF](https://www.chcanys.org/sites/default/files/AI%20Vendor%20Vetting.pdf), [resource page](https://www.chcanys.org/chc-resources/clinical-technology-resources/health-it/artificial-intelligence) | Undated (retrieved 2026-11) | No licence or copyright notice found, so reuse terms are undefined. Referenced by section and position with our own paraphrase. | 33 | 4 | 0 | 29 |
| `generic` | The ten generic questions written for grema-trace. | 2026-11 | Apache-2.0, like the repository. | 10 | 9 | 1 | 0 |
| `gc-dadm` | Treasury Board of Canada Secretariat, *Directive on Automated Decision-Making*, section 6 (6.1 to 6.5) and Appendix C (impact level requirements). [Source](https://www.tbs-sct.canada.ca/pol/doc-eng.aspx?id=32592) | Amended 2025-06-24 | Crown copyright. Referenced by clause number with our own paraphrase. | 27 | 5 | 7 | 15 |

`gc-dadm` is a five-state requirement set: besides the draft, each requirement gets a result (met,
partially met, not met, not applicable, unable to determine) and a confidence score. The seven Appendix C
rows are attached to the clauses they cite, per impact level. See
[evaluate-and-review.md](evaluate-and-review.md).

HSCC numbering: Appendix G has three sections. Section 1 (pre-procurement use case justification) is
numbered 1.1 to 1.7, section 2 (standard GRC questions) 2.1 to 2.25 and section 3 (AI-specific questions)
3.1 to 3.69; the guide's "69 questions" refers to section 3. Many questions have lettered sub-questions
(a, b, c) that are not listed separately; read them in the source. CHCANYS questions carry no numbers in
the source, so the ids are section initials plus position: DSP (Data Security and Privacy), MPT (Model
Performance and Transparency), IS (Integration and Scalability), TMS (Training, Maintenance, and
Support), EC (Ethics and Compliance), IR (Incident Response).

Evidence-backed and declared questions in `hscc-ai`: 2.1 (AI services and model type), 2.2 (BAAs incl.
subcontractors, declared), 2.3 (training on PHI), 2.6 (who can access data: sub-processors), 2.7
(residency, declared), 2.10 (retention), 2.11 (BAAs with external LLM providers, declared), 2.19 (data in
prompt logs: tracing and telemetry exposure), 3.2 (AI component inventory), 3.4 (keeping the inventory
current: CI check), 3.24 (multitenant generative AI services), 3.51 (third-party models and APIs), 3.52
(third parties under BAAs, declared), 3.55 (how AI providers are monitored: CI check), 3.56 (data
sharing agreements with AI vendors, declared), 3.64 (disclosure of LLM use). Even for these, the draft
covers only the vendor and data-flow part of the question.

### Copyright

None of the shipped third-party sets grants a clear right to redistribute its text, so the repository does
not copy question wording. Each question is stored as its source identifier, the page, and a short topic
in our own words, with the source URL in the set metadata. Read the original wording before answering.

### Sources looked at but not shipped

- Health AI Partnership (HAIP): [Key decision points](https://healthaipartnership.org/key-decisions-in-adopting-an-ai-solution)
  (eight procurement-to-decommissioning decision points; activities, not vendor questions) and the
  [AI Vendor Disclosure Framework](https://healthaipartnership.org/haip-ai-vendor-disclosure-framework)
  (five domains: capabilities and intended use, performance and compliance, data stewardship,
  integration, lifecycle management; published in NEJM AI, doi 10.1056/AIp2500985). The site says
  "Copyright 2026 Health AI Partnership ... All rights reserved". The item-level list sits in linked
  Google Drive files that were not retrieved, so no set is shipped yet.
- Cloud Security Alliance [AI Controls Matrix](https://cloudsecurityalliance.org/artifacts/ai-controls-matrix/)
  (v1 July 2025, v1.1 announced 2026) and its AI-CAIQ questionnaire: free to download, licence text not
  confirmed and the question file not retrieved. Not shipped.
- CHAI Applied Model Card: a vendor disclosure template, not a buyer questionnaire. Not shipped.

## File format

Sets live in `src/grema_trace/question_sets/<id>.yaml`:

```yaml
set:
  id: hscc-ai                 # used by --set
  name: ...
  publisher: ...
  version: April 2026         # optional
  date: 2026-04
  url: https://...            # the source document
  landing_page: https://...   # optional
  wording: paraphrased        # optional; adds a "read the original" note
  reuse: ...                  # licence or reuse note
questions:
  - id: "2.10"                # identifier as printed in the source
    topic: Retention periods for customer data, prompt logs and training data   # own-words paraphrase
    section: Appendix G section 2, p. 76    # optional
    answerability: evidence   # evidence | declared | policy
    template: retention       # answer builder (not allowed for policy)
    inputs: [facts.default_retention, facts.zero_retention, declared.zero_retention_enabled]
    categories: [llm, speech, vector, tracing]   # optional vendor filter
```

Templates: `vendor_list`, `locations`, `residency`, `agreements`, `training`, `retention`,
`subprocessors`, `telemetry`, `change_control`, `evaluation`, `system_declaration` (see
`src/grema_trace/answers.py`).

Five-state sets add `assessment: five-state` to the set metadata. Their questions may also carry
`result` (an evidence rule: `vendor_status`, `ci_check`, `evaluation_tested`, `evaluation_monitored`;
or `declared` with `declares: <system key>`), `impact_levels` (the AIA levels at which the requirement
applies; others give "not applicable") and `levels` (what the requirement asks at each level I to IV).
These fields are rejected in other sets.

Inputs name the register fields that feed the answer. Allowed values: `vendors.evidence`,
`vendors.category`, `vendors.status`, `vendors.regions`, `vendors.exposure`, `vendors.reasons`,
`facts.baa_available`, `facts.zero_retention`, `facts.default_retention`,
`facts.trains_on_inputs_default`, `facts.regions`, `facts.canada_region`, `facts.subprocessor_page`,
`declared.agreement_signed`, `declared.zero_retention_enabled`, `declared.training_opt_out`,
`declared.region`, `declared.phi`, `commitments.data_residency`, `commitments.ai_zero_retention`,
`commitments.no_training`, `unrecognized`, `stats.ci_grema_trace`, `evaluation.metrics`,
`evaluation.findings`, and `system.<key>` for each key of the `system:` block. The loader rejects unknown inputs,
unknown templates, duplicate ids, and a template on a policy question.

## Output

Markdown by default, JSON with `--format json`. The document starts with the set's source, reuse note
and a coverage line (how many questions are evidence-backed, declared and policy-only), then one section
per question with its id, topic, answerability and the draft. With `--out DIR` the file is
`answers.md` for the generic set in Markdown, otherwise `answers-<set>.<md|json>`. Example:
[Quillmoor with the HSCC set](../examples/quillmoor-scribe/out/answers-hscc-ai.md).
