# Changelog

## Unreleased

Precursors for assessing automated decision systems against Government of Canada requirements.

- **A statement in `grema-trace.yaml` never passes a rule any more.** AGR-1, AGR-3, RES-0, RET-1, TRN-1 and a
  declared region in RES-2 give verify, "said, not approved"; a `system:` key that says `true` gives unable to
  determine. No scan alone shows a vendor as covered, so expect `diff` to report a worse status once. In the
  JSON, `said_not_approved` replaces `relies_on_declarations` and `covered_relying_on_declarations`.
- `scripts/approvals.py`: asks GitHub which account approved each statement. The scan stays offline.
- `hscc-ai`: 2.2, 2.7, 3.52 and 3.56 ask about contracts and get no draft. 12 of the 94 vendor questions do.
- Registry: vendor facts read again on 22 December 2026, 20 changed, 2 corrected.
- `gc-dadm` question set: the Directive on Automated Decision-Making (amended 2025-06-24), every section 6
  requirement (27 clauses, 5 evidence, 7 declared, 15 policy) with the seven Appendix C rows by impact
  level. Sets with `assessment: five-state` give each requirement a result (met, partially met, not met,
  not applicable, unable to determine) and a confidence score from its evidence basis.
- `grema-trace evaluate`: native accuracy, precision, recall, demographic-parity difference,
  disparate-impact ratio and PSI drift on a decision CSV, in pure Python, against thresholds in
  `grema-trace.yaml`; out-of-threshold results are findings (exit 1).
- `grema-trace review add|verify`: an append-only JSONL log of reviewer decisions (validate, reject,
  modify, annotate), each entry hash-chained to the previous one; verify detects edits, deletions,
  insertions, reordering and (with `--head`) truncation.
- Project file: new `system:` (impact level and declared directive facts) and `evaluation:` sections.
- Quillmoor example: follow-up flag declared as an impact level II system, a synthetic decision dataset,
  gc-dadm answers, evaluation output and a sample review log.
- Walker: `evaluation.md` and `evaluation.json` are treated as grema-trace output and not scanned.

## 0.3.0

Fixes from an independent release review. Statuses can change on upgrade: the changes below only make a
status more cautious, never less.

- Retention (H1): a registry `zero_retention: default` now gives verify (RET-6), with the registry note and
  default retention shown, unless the fact carries the new qualifier `applies_to: all_modes`. No shipped
  vendor carries it. Calls to modes that store data (Google Speech-to-Text `long_running_recognize` and
  batch recognition, Azure Speech batch transcription) are a gap against a zero-retention commitment
  (RET-9).
- Project file (H2): duplicate YAML keys, unknown keys and declared vendor ids missing from the registry
  are errors (exit 2). `--lenient` turns them into warnings shown at the top of the register, JSON,
  answers and export bundle, and gives every vendor PRJ-1 (verify). Missing commitments are stated
  ("No commitments declared: residency, retention and training rules were not evaluated").
- Secrets (H3): default outputs contain no source lines; evidence is file, line, detector and the matched
  identifier. `--show-snippets` adds excerpts with much stronger redaction (quoted values with spaces,
  everything after a secret-looking key, Basic and Bearer credentials, URL userinfo, SAS `sig=` and other
  secret query parameters, PEM blocks, secret CLI flags, JWTs, AWS, GitHub, Slack, Stripe, OpenAI,
  Anthropic, Google and Hugging Face tokens, random-looking runs) cut to 100 characters. Repository text in
  Markdown inline code is escaped.
- Performance (M1): the quadratic URL regex is bounded and anchored, and lines are examined up to 4096
  characters; a crafted 1 MB file scans in well under a second.
- Declarations (M2): a declaration never makes a vendor covered when the registry fact it relies on is
  unknown (AGR-9, RES-10, RET-8, TRN-5, marked "(declared; registry fact unknown)"). Contradictions are
  gaps showing both sides: declared region versus detected region (RES-8) or registry `canada_region: no`
  (RES-9), declared zero retention versus registry `no` (RET-7).
- Scope (M3): every output states files scanned, skipped by reason, skipped directories, cut lines, the
  ignore file and its patterns, and the registry with its check dates.
- Registry (M4), each change in registry-research/CORRECTIONS-LOG.md:
  - Mistral `baa_available`: yes -> unknown (scope document not readable; quote unverifiable).
  - Azure OpenAI `baa_available`: yes -> unknown (in-scope list only in a JavaScript-only PDF); source now
    learn.microsoft.com offering-hipaa-us.
  - AssemblyAI `baa_available` note: removed "Some LLM Gateway providers excluded" (not on the page).
  - Groq `baa_available` note and source: removed "compound AI systems excluded"; now quotes the BAA's
    exclusion clause from console.groq.com.
  - Cohere: quotes confirmed verbatim; Canada note adds the US-Central hosting sentence.
- Export (M5): `--hash-paths` replaces file paths with stable hashes; docs/local-run.md lists identifiers
  to check before sharing.
- Headline (M6): counts covered vendors that rely on declarations.
- Registry values `not_available` (any separator) read as no.
- SECURITY.md, CONTRIBUTING.md, CODE_OF_CONDUCT.md, docs/known-limitations.md; package URLs, authors and
  Python classifiers; CI also runs on Python 3.11.

## 0.2.0

- Registry: 26 researched vendors added (Gemini API, OpenRouter, Vercel AI Gateway, xAI, DeepSeek, Fireworks, Perplexity, ElevenLabs, Firecrawl, Tavily, Exa, Cloudflare Workers AI, Cloudflare AI Gateway, Portkey, Supabase, Neon, MongoDB Atlas, Twilio, LiveKit Cloud, Cartesia, Braintrust, W&B Weave, Honeycomb, New Relic, Hotjar, Microsoft Clarity), 62 in total. The eleven former detect-only entries are now full entries and `detect-only.yaml` is empty.
- Registry: new optional `routes_to_other_providers` field. The register notes that the underlying provider's terms also apply for OpenRouter, Vercel AI Gateway, Portkey and Cloudflare AI Gateway.
- Registry: ten facts corrected for Fullstory, Azure OpenAI, Azure Speech and Mistral (Mistral training default stays unknown, wording ambiguous).
- LiteLLM is reported under "Frameworks and gateways" (also detected by proxy image and master key) with a note that data goes to the configured providers; it has no vendor entry.
- Version bumped to 0.2.0.
