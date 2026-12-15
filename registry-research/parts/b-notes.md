# Part B notes (checked 2026-11-13)

## Subtleties per vendor

- **cohere**: The BAA covers only custom model development, not the hosted SaaS/API ("does not cover Cohere hosted products and applications such as Cohere's SaaS services"). ZDR applies only to approved enterprise customers who make extra usage commitments. Hosted SaaS runs only on GCP US-Central ("We do not use servers outside of the US"), so the hosted API has no Canada region even though Cohere is Canadian. Private/VPC deployments are a separate story: there, Cohere receives no prompts.
- **mistral**: ZDR covers pay-as-you-go plans and stateless endpoints only. Agents, batch, files, conversations, libraries, and Labs/Preview models are excluded, and Mistral reviews each request and may deny it. Labs/Preview models can be used for training regardless of opt-out (commercial terms). The default retention is 30 rolling days for abuse monitoring. Data is hosted in the EU by default and in the US if you use the US endpoint, but some features move data temporarily to subprocessor locations outside the EU. Training opt-out (API) and Vibe opt-out are separate toggles. No HIPAA/BAA statement anywhere on vendor pages.
- **groq**: The BAA is click-to-accept and requires an existing agreement. Preview/beta features and "compound AI systems" are excluded ("Customers should not use Groq's compound AI systems for processing PHI"). ZDR is self-serve but disables batch and fine-tuning. Groq has data centers in US/AU/CA/FI/SA, and regional endpoints for in-country processing are enterprise-only. Retained data (logs, batch files) is stored in US GCP buckets. So Canada processing may be possible but storage is US; I recorded canada_region as unknown. Prompt caches live in volatile memory for hours even with ZDR on.
- **together-ai**: Prompt storage is ON by default and stored prompts "may [be used] for product improvements" (distinct from training, which is opt-in and off). ZDR requires an admin to turn off prompt storage. "Passthrough" models forward prompts to third-party upstream providers under those providers' policies and are ON by default, which is a hidden subprocessor path for PHI review. US geo-inference covers processing only, not storage. No HIPAA/BAA statement found.
- **pinecone**: The BAA is "available upon request". HIPAA costs $190/mo as an add-on on Standard (6-month minimum per pricing) and is included in Enterprise. The MSA says Usage Data "includes End User queries (but not the query results)", and Pinecone may use it to improve products. The serverless region list has no Canada region, but the legacy pod-based environment table lists GCP northamerica-northeast-1, so canada_region is unknown. Pinecone Assistant/inference features use model hosting on the cloud subprocessors.
- **weaviate-cloud**: HIPAA is only on Enterprise Cloud on AWS (per pricing). The pricing page does not use the word "BAA". The BAA claim comes from Weaviate's own June 2025 HIPAA announcement blog (weaviate.io/blog/weaviate-hipaa-compliant: "backed by signed Business Associate Agreements (BAAs)"). Engram memory features send data to Amazon Bedrock (subprocessor list), and agent services have their own optional subprocessor set. The DPA commits not to change the customer-selected cloud or region without consent.
- **qdrant-cloud**: A BAA is available "on request" for Managed Cloud. The DPA lists processing locations as "EEA (primarily Germany and Ireland); limited transfers to the U.S.", while clusters can be deployed in AWS/GCP/Azure regions of the customer's choice. Free inference models run in the US (docs index). The subprocessor list lives on a Drata trust center that blocks automated fetch.
- **pgvector**: Detect-only entry. All facts depend on the hosting Postgres provider.

## Facts not verified (value "unknown") and why

- cohere.trains_on_inputs_default: An opt-out toggle exists, but the default for API customers is not stated.
- mistral.baa_available: There is no HIPAA/BAA mention in the help center (search returned zero results), DPA, or commercial terms. The trust center is JS-only and showed no content.
- mistral.trains_on_inputs_default: The free tier states training. For pay-as-you-go, the page only states a right to opt out, not the default.
- groq.canada_region: Canada data center exists (processing), but storage is US-only. The value enum does not fit.
- together-ai.baa_available: Trust center compliance shows only SOC 2 and ISO 27001. HIPAA is not mentioned anywhere.
- together-ai.regions / canada_region: No region list is published.
- pinecone.zero_retention, weaviate-cloud.zero_retention, qdrant-cloud.zero_retention: These do not apply to a database, and no such mode is described.
- pinecone.trains_on_inputs_default, qdrant-cloud.trains_on_inputs_default: The terms do not address ML training explicitly.
- pinecone.canada_region: The legacy pod environment in northamerica-northeast-1 conflicts with the serverless list, which has no Canada region.
- weaviate-cloud.regions / canada_region, qdrant-cloud.regions / canada_region: No public region list.
- pgvector: all facts, by design.

## Blocked pages

- trust.weaviate.io and qdrant.to/trust-center (both Drata) returned a Cloudflare challenge and a 403.
- trust.mistral.ai rendered empty.
- Several help.mistral.ai article URLs from search results returned 404, so I used live replacement articles instead.
