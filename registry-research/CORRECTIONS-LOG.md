# Registry corrections log

Every change to a researched registry fact after its first publication, with the value before and after,
the source URL and the date. A quote in a note must be text found in the raw fetched page (for example with
`curl -sL URL | grep -F 'quote'`), not a summary from a browsing tool.

## 2026-11-13: independent review follow-up (grema-trace 0.3.0)

The release review spot-checked 14 facts and found that two notes quoted text that is not on the cited page
and that two `yes` values rested on pages that only render with JavaScript. Each page was fetched again
with `curl` and the quotes were checked with `grep` against the raw content.

| Vendor | Fact | Before | After | Source URL | Reason |
|---|---|---|---|---|---|
| Mistral | baa_available | `yes` (note quoted the Trust Center card body) | `unknown` | https://trust.mistral.ai/resources | The card body and the BAA scope document need JavaScript and could not be read; only a resource title "HIPAA Compliance with Mistral AI" is listed. No Mistral page that renders without JavaScript (legal.mistral.ai commercial terms and data processing addendum, help center) mentions HIPAA or a BAA. The quoted sentence could not be verified. |
| Azure OpenAI | baa_available | `yes` (source: Service Trust Portal PDF) | `unknown` | https://learn.microsoft.com/en-us/azure/compliance/offerings/offering-hipaa-us | The rendered Learn page confirms a BAA in the Product Terms "for use of such in-scope Azure services", and the models page confirms Azure OpenAI models are "Models sold by Azure". The list that puts Foundry Models in HIPAA scope is only in the Service Trust Portal PDF, which needs JavaScript and could not be re-read. |
| AssemblyAI | baa_available (note) | "... Some LLM Gateway providers excluded." | Gateway sentence removed; note quotes the page verbatim | https://www.assemblyai.com/docs/faq/can-you-sign-a-baa | "LLM Gateway" appears on the page only in navigation, not as a BAA caveat. Value `yes` unchanged. |
| Groq | baa_available (note, source) | Source trust.groq.com/faq (JavaScript only); note said "compound AI systems excluded" | Source is the Customer Business Associate Addendum; note quotes its exclusion clause | https://console.groq.com/docs/legal/customer-business-associate-addendum | The FAQ cannot be read without JavaScript. The addendum excludes beta, preview, trial and free services and does not mention compound systems. Value `yes` unchanged. |
| Cohere | canada_region (note) | Quoted "We do not use servers outside of the US" | Adds "Our hosting centers are on Google Cloud Platform servers located in US-Central." | https://trustcenter.cohere.com/ | The Trust Center renders without JavaScript with `curl`; both Cohere quotes (BAA scope and server location) were confirmed verbatim. Values unchanged (`no`, `no`). |
| Cohere | baa_available | unchanged | `checked` updated only | https://trustcenter.cohere.com/ | Quote confirmed verbatim. |

Effect: a declared `agreement_signed: true` for Mistral or Azure OpenAI now gives verify (AGR-9,
"declared; registry fact unknown") instead of covered until the scope is confirmed and the fact restored
with a verbatim source.
