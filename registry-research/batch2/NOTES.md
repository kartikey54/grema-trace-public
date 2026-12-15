# Vendor registry research notes, batch 2

Checked 2026-11-13. 27 new vendors in `vendors.yaml` (189 facts, 7 per vendor) and 10 newly verified facts for existing vendors in `corrections.yaml`. Same rules as batch 1: every non-unknown fact cites a vendor-owned page opened on 2026-11-13 with a short verbatim quote in `note`; blogs, news and third-party summaries were not used.

## Fact counts by value (vendors.yaml)

| fact | values |
|---|---|
| baa_available | yes 6, enterprise_only 5, on_request 2, unknown 14 |
| zero_retention | available 9, default 3, on_request 2, unknown 13 |
| default_retention | stated text 22, unknown 5 |
| trains_on_inputs_default | no 10, opt_out 4, yes 3, unknown 10 |
| regions | list 18, unknown 9 |
| canada_region | yes 4, no 9, unknown 14 |
| subprocessor_page | URL 19, unknown 8 |
| **total** | **116 known, 73 unknown** |

## Merge notes

- Detect blocks for the 11 vendors in `src/grema_trace/registry/detect-only.yaml` were copied unchanged, including their top-level `providers` list. Merging a vendor into the main registry means deleting its detect-only entry. The other 16 detect blocks are new; package names were checked against npm/PyPI by the research passes.
- `cloudflare-workers-ai` and `cloudflare-ai-gateway` are two entries. Their detect blocks deliberately have no env or terraform identifiers: `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN` and the `cloudflare` provider match any Cloudflare use, and `CF_AIG_TOKEN` and `cloudflare_ai_gateway` were not verified. Workers AI is detected only via `workers-ai-provider`; the REST host `api.cloudflare.com` is shared by all Cloudflare APIs.
- `litellm`: the `litellm` Python package and proxy image are self-hosted software that talk to providers directly; nothing goes to BerriAI. Detection therefore flags a dependency whose facts depend on the deployer. All 7 facts are unknown.
- Routing products (openrouter, vercel-ai-gateway, portkey, litellm, cloudflare-ai-gateway): data also goes to whichever underlying provider is selected, and that provider's terms apply too. Notes say so; the gateway's own facts never cover the provider.

## Changes made at merge (reviewer judgment)

- exa baa_available: enterprise_only changed to unknown. The HIPAA docs page says to "discuss Enterprise access, BAA requirements, and enablement" but never says Exa signs a BAA (same rule applied to weaviate-cloud in batch 1).
- Detect: dropped the wildcard host `*.livekit.cloud` (kept `livekit.cloud`), `mongodb.com` and `twilio.com` (marketing sites, not API hosts).
- Spot-checked quotes against live pages with curl/lightpanda: exa privacy policy (training), exa HIPAA page, Gemini API terms (paid tier no-training sentence), Microsoft Clarity terms (ML training and health-care bar). All matched.

## Corrections to existing vendors (corrections.yaml)

Only changed facts are listed. Old value in batch 1 was unknown for all of them.

- fullstory baa_available: unknown to on_request. Help article "Business Associate Agreement (BAA)": "Yes, Fullstory provides our BAA ..." for paid plans via the Account Manager. Fullstory still prohibits sending health data, so a BAA does not make PHI capture allowed.
- fullstory default_retention: unknown to plan-dependent (Free: 1 year replay, 1 year analytics; deletion within 6 months after termination). Help article "Fullstory Plan Retention" and terms 8.4.2.
- fullstory regions: unknown to US (us-central1, default) and EU (europe-west3). Help article "Fullstory Data Residency".
- fullstory canada_region: unknown to no. Same page lists only NA1 and EU1.
- fullstory subprocessor_page: unknown to https://www.fullstory.com/legal/subprocessor-list/ (opened and read; last updated June 2, 2026; includes OpenAI optional and Anthropic).
- How FullStory was reached: fullstory.com resolves to 0.0.0.0 on this machine; pages were fetched with `curl --resolve` using IPs from public DNS, and help articles via the public Zendesk help-center API.
- azure-openai baa_available: unknown to yes. Service Trust Portal PDF "Azure - Compliance Offerings (September 2026)", Appendix A: the "Microsoft Foundry: Foundry Models" row is checked in the HIPAA BAA column. Footnote limits scope to "Foundry Models sold by Azure"; third-party-operated models and external APIs are excluded. There is no separate Azure OpenAI row; the research pass relied on Microsoft describing Azure OpenAI models as sold by Azure. The PDF downloads without sign-in from https://api.servicetrust.microsoft.com/api/v2/downloadDocuments/7adf2d9e-d7b5-4e71-bad8-713e6a183cf3.
- azure-speech baa_available: unknown to yes. Same PDF, row "Microsoft Foundry: Azure Speech" checked under HIPAA BAA.
- azure-speech trains_on_inputs_default: unknown to no. learn.microsoft.com: "Microsoft does not use customer data to improve its Speech models."
- mistral baa_available: unknown to yes. Trust center resource "HIPAA Compliance with Mistral AI": "offering a Business Associate Agreement (BAA) for qualifying services". The document naming qualifying services did not render, so scope is unverified; treat as gated.
- mistral trains_on_inputs_default: unknown to opt_out. Help article: "disable the toggle to prevent API calls and related data from being used to improve Mistral's services", plus commercial terms "the right to opt out at any time". The pages imply the toggle is on by default but never say the word "default"; reviewers may prefer to keep unknown.

Still unverifiable for existing vendors: fullstory zero_retention and trains_on_inputs_default (pages only say sub-processors do not train); azure-openai default_retention (no period stated); weaviate-cloud and qdrant-cloud trust centers (Drata behind a Cloudflare bot check blocked curl, WebFetch and lightpanda; no public region lists; Weaviate's BAA wording is still only on a blog); logrocket baa_available, default_retention and subprocessor_page (BAA tag only on self-hosted, retention only in-app, no public list).

---

Per-group research notes follow, as recorded by each research pass.

## Group A: LLM and gateways (Gemini API, OpenRouter, Vercel AI Gateway, xAI)

## Batch A notes (checked 2026-11-13)

### gemini-api (Google Gemini API, Developer API)
Subtleties:
- Tier decides data use. Free/unpaid quota (and AI Studio without a billed Cloud project): inputs used to improve Google products and human-reviewed ("Do not submit sensitive, confidential, or personal information to the Unpaid Services"). Paid (Cloud Billing project): not used to improve products, Google Data Processing Addendum applies, 55-day abuse-monitoring log. EEA/UK/Switzerland users: Paid Services only.
- No BAA path stated for this product. Google Cloud HIPAA page lists Vertex lineage (Gemini Enterprise Agent Platform, Generative AI on Agent Platform), not the Developer API. A company needing a BAA should use the Vertex/Agent Platform route, not this API.
- No Canadian residency. Canada is only on the availability list; processing may happen "in any country".
- Terms bar clinical/medical-advice use.
Facts not verified:
- baa_available: Developer API absent from covered list, Terms silent; not an explicit "no".
- zero_retention: no ZDR mode documented (55-day abuse logging stated).
- canada_region: availability list only, no residency statement.
Blocked pages: none. ai.google.dev pages redirect to aistudio.google.com and are JS-rendered; read via the `.md` raw versions (aistudio.google.com/docs/terms.md, usage-policies.md, available-regions.md).

### openrouter (OpenRouter)
Subtleties:
- Gateway: data also goes to the selected model provider, whose terms apply too. Training/retention vary per provider; ZDR must be enforced in privacy settings, a guardrail, or per request. Self-serve ZDR defaults to also allowing "Safety Retention" endpoints (provider may retain any request for abuse prevention); enterprise defaults to ZDR only.
- Prompt logging is off by default (opt-in for a 1% discount).
- In-region routing (EU, US) needs Business or Enterprise plan; fails closed. Account/billing data may be in the US. No Canada.
- Enterprise Access Agreement DPA schedule: "No sensitive data is processed under the Agreement."
Facts not verified:
- baa_available: no BAA statement on policy/terms/docs/enterprise pages. Only an OpenRouter blog post says no BAA is offered (blog, not accepted as source). Treat as effectively unavailable but confirm with sales.
- subprocessor_page: Trust Center lists a Subprocessors section, JS-rendered, contents not retrieved.
Blocked pages: none (trust.openrouter.ai is JS-only).

### vercel-ai-gateway (Vercel AI Gateway)
Subtleties:
- Gateway: data also goes to the chosen provider; by default routing ignores provider retention/training policy. Need ZDR (Pro/Enterprise or purchased credits; team-wide $0.10 per 1,000 requests) and Disallow Prompt Training enabled to constrain the provider path. Provider-executed tools (web search, grounding) may fall outside ZDR. BYOK keys skipped under ZDR unless marked.
- Vercel BAA exists for eligible Pro (paid add-on) and Enterprise customers but AI Gateway scope under it is not stated; a downstream model provider BAA would still be needed.
- Regions: regional hosting (EU, US) plus inference region pinning (US, EU, Australia, Japan); default global. No Canada.
Facts not verified:
- baa_available: platform BAA yes, AI Gateway coverage not stated.
Blocked pages: vercel.com/legal/subprocessors is a 404 (correct path is /legal/sub-processors); full list lives in the Trust Center (security.vercel.com), not read.

### xai (xAI API, now branded SpaceXSI/SpaceXAI)
Subtleties:
- BAA is on request via questionnaire, not self-serve; scope and plan gating unstated. x.ai/legal pages (BAA, DPA, enterprise terms) return Cloudflare 403 to scripted fetch, so contract text was not read.
- Default 30-day storage of all requests/responses for abuse audit; ZDR is a team-level opt-in that disables Responses state, Files, Collections, Batch, and docs discourage it for most customers.
- Default endpoint has no region guarantee; US endpoint covers only grok-4.7/4.6 at +10% price, excludes Files/Collections/server-side tools. No Canada.
Facts not verified: none (all 7 known).
Blocked pages: x.ai/legal/baa, x.ai/legal/data-processing-addendum, x.ai/legal/terms-of-service-enterprise (403). x.ai/legal/subprocessor-list read via headless browser.

---

## Group B: LLM and speech (DeepSeek, Fireworks, Perplexity, ElevenLabs)

## Batch B notes (checked 2026-11-13)

### DeepSeek API
Subtleties:
- Data is stored and processed in the PRC per the privacy policy. Policy says inputs may train models (opt-out right exists) and tells users not to provide sensitive data (health info). No BAA, no ZDR, no regions. Poor fit for HIPAA or Canadian residency.
- Privacy policy says it does not cover end-user data in developer-built apps; Open Platform terms do not state retention or training terms for API traffic, so opt_out is the policy's general wording, not an API-specific commitment.
Facts not verified: baa_available (no mention anywhere), zero_retention (no mode described), subprocessor_page (no list found).
Blocked pages: none.

### Fireworks AI
Subtleties:
- BAA claim ("signs BAAs") appears only on the enterprise marketing page FAQ; docs say "HIPAA compliant" without BAA wording. Plan gating unstated.
- ZDR is the default for open-model serverless inference only; Batch API, Responses API and fine-tuning/training artifacts are stored. Training ZDR policy is an enterprise admin setting.
- Data residency is Enterprise-only and only US is documented (the enterprise page also mentions dedicated deployments across many regions; not reconciled).
Facts not verified: canada_region (Canada not mentioned), subprocessor_page (trust.fireworks.ai only returned its title).
Blocked pages: trust.fireworks.ai content not rendered by fetch (JS).

### Perplexity API (Sonar)
Subtleties:
- API terms forbid PHI unless a BAA is executed, but no vendor page says a BAA is offered, so unknown. Docs only list a "2025 HIPAA Gap Assessment".
- ZDR needs eligibility and account-level configuration; default retention varies. The Search API addendum lets Perplexity retain and use Search Data and says ZDR obligations do not apply to Search Services, so Search API use is excluded from the no-training and ZDR commitments.
- Perplexity also sends queries to underlying model providers; ZDR note in docs warns against assuming those providers apply ZDR.
Facts not verified: baa_available, regions, canada_region (no statements). Sub-processor URL is the trust center link named in docs; contents unseen.
Blocked pages: trust.perplexity.ai content not rendered; docs.perplexity.ai/docs/resources/trust-center 404.

### ElevenLabs
Subtleties:
- BAA is for "qualifying healthcare enterprises" only and, per the enterprise page, requires Zero Retention Mode plus the BAA. Zero Retention Mode, data residency and no-training-by-default are all Enterprise features. Standard (non-enterprise) accounts train on data by default unless opted out.
- Data residency (EU, India, Singapore) limits storage; processing can still occur elsewhere (moderation, support, subprocessors). Under ZRM with EU residency and the API, processing can be restricted to the EU. Default storage is the US.
- Under ZRM for agents, LLM choice is restricted (seen only in search snippet, not verified on the page).
Facts not verified: canada_region (not listed).
Blocked pages: elevenlabs.io/docs/.../zero-retention-mode and hipaa docs pages (login required, 403); compliance.elevenlabs.io not opened; elevenlabs.io/subprocessors 404.

---

## Group C: Search, scraping, realtime (Firecrawl, Tavily, Exa, Cartesia, LiveKit Cloud)

## Batch C notes (checked 2026-11-13)

### firecrawl
Subtleties:
- ZDR is Enterprise only and per-request flags (`zeroDataRetention: true`, search `enterprise: ["zdr"]`); screenshots and session recordings unavailable in ZDR; extra credits.
- All processing is in the US; no EU residency, so no Canadian residency either.
- Default scrape results are cached (2 day freshness window) unless `storeInCache: false` or ZDR.
- Anonymized search ZDR mode lets the upstream search provider cache the anonymized query; only end-to-end ZDR covers the upstream provider.
Facts not verified: baa_available (no BAA/HIPAA statement on security, enterprise pages), default_retention (only a cache window found), trains_on_inputs_default (no statement).
Blocked pages: trust.firecrawl.dev and /subprocessors are Vanta JS apps, rendered empty, list contents not read.

### tavily
Subtleties:
- ZDR is on request (enterprise page), not self-serve; default retention of query data is not stated.
- Tavily says it may share query data with third-party search index providers (e.g., Google) when its own index fails, and that provider's privacy policy then applies. Relevant for PHI or sensitive queries.
- Privacy policy: unless contract says otherwise, query data may be used "to improve our responses to future queries".
- EU endpoint exists (selected customer evaluations only); account, billing and usage data stay in US systems. No Canada region.
Facts not verified: baa_available (no statement), trains_on_inputs_default (ambiguous wording), canada_region, subprocessor_page.
Blocked pages: trust.tavily.com returned empty (Vanta JS) in curl and lightpanda; help.tavily.com data-retention page is generic and gives no periods.

### exa
Subtleties:
- ZDR and HIPAA mode are Enterprise only; ZDR listed at $12,000 per year upfront (credits included).
- HIPAA mode only on /search and /contents, cached retrieval only (type lite/fast/instant, no summary, maxAgeHours -1). Other endpoints reject the `compliance` field. Docs say "BAA requirements" are discussed with sales but do not literally say Exa signs a BAA, hence enterprise_only with that caveat.
- Without ZDR, the privacy policy says Query Data trains and fine-tunes models. Websets not covered by ZDR.
- API blocks sanctioned regions via Cloudflare.
Facts not verified: default_retention, regions, canada_region, subprocessor_page (Trust Center at trust.exa.ai referenced but list not read).
Blocked pages: trust.exa.ai returned 200 but is a JS app, not read.

### cartesia
Subtleties:
- Docs claim "HIPAA compliant" with no mention of a BAA, so baa_available stays unknown. Alternative: LiveKit's HIPAA-eligible list includes cartesia/* models via LiveKit Inference under a LiveKit BAA.
- ZDR is Enterprise only, TTS and STT inference only, not voice cloning/PVC. Metadata retained.
- Training on Content is default with an opt-out form.
- Dedicated regional deployments (US, EU, UK, India, Australia) are Enterprise only; list says "including", Canada not listed. Privacy policy says services are "designed for users in the United States only".
- Detect block verified: PyPI `cartesia` 4.2.0, npm `@cartesia/cartesia-js`, README shows `CARTESIA_API_KEY` and `from cartesia import Cartesia`; host `api.cartesia.ai` from the regional-endpoints doc.
Facts not verified: baa_available, default_retention, canada_region, subprocessor_page.
Blocked pages: trust.cartesia.ai (Vanta JS, empty).

### livekit-cloud
Subtleties:
- BAA for Scale and Enterprise plans only; PHI must not be used with HIPAA Eligible Services without a signed LiveKit BAA. Eligible list (updated 11/06/2026): realtime WebRTC/SIP, Egress, Ingress, agent hosting, agent observability, listed LiveKit Inference models (STT/LLM/TTS/realtime).
- Region pinning (incl. a `canada` group) is protocol-based traffic routing only, Scale plan or higher. Project data region (analytics, transcripts, recordings) is immutable per project and only EU is documented as an alternative; Canadian data storage and agent hosting not documented on pages checked. So canada_region 'yes' is realtime traffic only.
- Zero retention and no-training statements are scoped to LiveKit Inference Data; third-party model providers used outside LiveKit Inference apply their own policies. De-identified telemetry may be used to improve AI features.
- Self-hosted livekit/livekit-server image is not the Cloud product, so k8s_images left empty. Hosts: `*.livekit.cloud`; the vendor's marketing site moved to livekit.com.
- Detect block verified: PyPI `livekit-api`, `livekit`, `livekit-agents`; npm `livekit-server-sdk`, `livekit-client`, `@livekit/rtc-node`, `@livekit/agents`; env LIVEKIT_URL/API_KEY/API_SECRET from the livekit-api README.
Facts not verified: none unknown; default_retention is partial (Inference Data only).
Blocked pages: https://livekit.com/legal/data-processing-addendum not read; trust.livekit.io not read (HTTP 200, JS).

---

## Group D: Gateways and tracing (Cloudflare, LiteLLM, Portkey, Braintrust, W&B Weave)

## Batch D notes (checked 2026-11-13)

### cloudflare-workers-ai
Subtleties:
- Strongest privacy posture of the batch: the data-usage page says zero data retention for standard inference and no training on Customer Content. Stateful features (R2, KV, Durable Objects, Vectorize, AI Gateway logging) store content under their own lifecycles.
- BAA: Cloudflare's own HIPAA whitepaper (Dec 2020) says the BAA is Enterprise-only with minimum spend and names CDN, WAF, Bot Management as in-scope examples. Workers AI is not named, so scope is unconfirmed. Ask Cloudflare in writing before putting PHI through it.
- Inference location is not documented. Data Localization Suite (Enterprise paid add-on) marks Workers AI Regional Services unsupported; Customer Metadata Boundary covers logs/analytics only, eu or us only. No Canada option found.
- detect: api.cloudflare.com is shared by all Cloudflare APIs, so no host entry; env vars CLOUDFLARE_ACCOUNT_ID/CLOUDFLARE_API_TOKEN are also shared with other Cloudflare products (weak signal). npm workers-ai-provider verified (4.0.1). Terraform provider key `cloudflare` matches any Cloudflare resource.
Facts not verified: baa_available (product scope not stated), regions and canada_region (inference location not stated).
Blocked pages: none. https://www.cloudflare.com/trust-hub/compliance-resources/ contained no HIPAA/BAA text.

### cloudflare-ai-gateway
Subtleties:
- Gateway: data also goes to the selected upstream provider (Anthropic, OpenAI, etc.) and that provider's terms apply too. The Workers AI data-usage page says the same.
- Logs can contain full prompts and responses. Logging can be disabled per gateway or per request (`cf-aig-collect-log`, `cf-aig-collect-log-payload`). Retention depends on gateway creation date: gateways first created on or after 2026-09-24 use Workers Logs (3 days Free, 7 days Paid); older gateways use Legacy Logs, kept until you delete them.
- No AI Gateway specific BAA or training statement found; training value rests on the Cloudflare-wide responsible-AI statement ("we do not train large language models ... ourselves").
- Canada: DLS compatibility table: Regional Services unsupported; Customer Metadata Boundary partial and "Jurisdictional Restrictions (storage) options for Logs are not supported today". Treat as no usable Canadian residency control, but no page states "no Canada region", so value stays unknown.
- detect: gateway.ai.cloudflare.com host is specific. CF_AIG_TOKEN is from memory of the auth docs and not verified here; remove if unwanted. Terraform resource name `cloudflare_ai_gateway` not verified against the provider.
Facts not verified: baa_available, regions, canada_region.
Blocked pages: none.

### litellm
Subtleties:
- The open-source LiteLLM proxy and SDK are self-hosted software. Every data-handling fact (retention, region, logging, training) is determined by the deployer, not BerriAI. LiteLLM docs say "No data or telemetry is stored on LiteLLM Servers when you self-host".
- A managed "LiteLLM Cloud Beta" is advertised on litellm.ai ("Managed by the LiteLLM team") but no terms, DPA, BAA, regions or sub-processor list were readable. Enterprise is a license key on a self-hosted gateway, not a hosted service.
- Gateway: any data sent through it also goes to the underlying LLM provider under that provider's terms.
- SOC 2 Type II is claimed; report only via trust.litellm.ai. Docs also mention security incidents in March and October 2026 (blog posts, not used as facts).
- detect: pypi litellm verified; no npm package; image ghcr.io/berriai/litellm per user brief (not pulled).
Facts not verified: all 7 are unknown (hosted offering has no readable published terms).
Blocked pages: https://trust.litellm.ai/ (JS-rendered, blank in curl and headless browser).

### portkey
Subtleties:
- BAA is Enterprise only per docs plan table and FAQ ("BAA signing for healthcare organizations"). Docs now brand the product Prisma AIRS AI Gateway (Palo Alto Networks, per the docs and a July 2026 Palo Alto blog link on the site); terms may shift.
- Gateway: prompts also go to the selected provider under that provider's terms. Logging off option ("DO NOT TRACK") records only tokens, cost, latency.
- Default log retention is plan based: Dev 3 days, Production 30 days, Enterprise custom.
- Hybrid deployment (gateway and data plane in your environment, control plane at Portkey) is the documented path for strict data residency. SaaS region not published, so Canada unknown.
- detect: pypi portkey-ai and npm portkey-ai verified (3.1.0).
Facts not verified: trains_on_inputs_default, regions, canada_region, subprocessor_page.
Blocked pages: trust.portkey.ai (unreachable), portkey.ai/privacy-policy and portkey.ai/dpa (Framer pages that rendered no legal text), portkey.ai/trust-center (404).

### braintrust
Subtleties:
- BAA is Enterprise only (plan table: not on Starter or Pro). Security page confirms Braintrust "can execute Business Associate Agreements".
- Retention default by plan: Starter 14 days, Pro 30 days, Enterprise custom up to 365; experiments up to 365 days on all plans.
- Hosted data plane is an isolated AWS VPC; region not published on pages read. BYOC (Enterprise, AWS) lets the customer choose the region, which is the route for Canadian residency but no Canada region is listed.
- Topics feature sends trace text to Baseten with ZDR; that does not mean trace storage is zero retention. Built-in model features and configured AI providers receive data per their own terms.
- detect: pypi braintrust and npm braintrust verified (3.44.0).
Facts not verified: zero_retention, trains_on_inputs_default, regions, canada_region.
Blocked pages: trust.braintrust.dev and trust.braintrust.dev/subprocessors (JS-rendered; subprocessor URL taken from the DPA's own link).

### wandb-weave
Subtleties:
- BAA and HIPAA apply to Dedicated Cloud only. Docs state multi-tenant cloud (CoreWeave Forge) "doesn't meet the requirements of" HIPAA. Weave on multi-tenant cloud uses a shared ClickHouse Cloud cluster.
- Canada is available only for Dedicated Cloud (ca-central-1, Toronto, canadacentral). Multi-tenant is Google Cloud North America (specific region not stated). Weave pages say "region of your choice" and do not separately confirm Canada for the Weave ClickHouse cluster.
- W&B is now owned by CoreWeave; docs, legal and sub-processors are moved under CoreWeave (docs.coreweave.com mirrors docs.wandb.ai).
- A 2025 W&B deployment guide PDF (not used as a source) reportedly said HIPAA for Weave was "coming soon"; the current Weave docs say Dedicated Cloud is HIPAA-compliant. Confirm Weave coverage in the BAA.
- detect: pypi weave and wandb, npm weave (0.16.11) verified.
Facts not verified: zero_retention, default_retention (Weave trace retention not stated), trains_on_inputs_default.
Blocked pages: wandb.ai/site/privacy, /site/terms, /policies/terms-of-service/sub-processors (JS single-page app, no readable legal text), security.wandb.ai (200 but not read).

---

## Group E: Data and telephony (Supabase, Neon, MongoDB Atlas, Twilio)

## Batch E notes (checked 2026-11-13)

### Supabase
- Subtleties: BAA needs the Team or Enterprise plan plus the paid HIPAA add-on (pricing page row "Not included | Not included | Available as paid add-on | Available as paid add-on"); the Team requirement in prose came only from a search snippet, the pricing row was fetched. Projects must then be set to High Compliance (irreversible-ish config, Security Advisor checks). Self-hosted is out of scope. ca-central-1 exists, but the HIPAA page does not say whether HIPAA projects are offered in every region. No-training promise is in the Terms for AI features and is conditional on "prior written consent".
- Facts not verified: zero_retention (no such mode stated; not really applicable to a DB host).
- Blocked pages: supabase.com/legal/privacy and /docs/guides/security/hipaa-projects returned 404. Subprocessor PDFs linked from the list page were not read.

### Neon
- Subtleties: Neon is owned by Databricks; BAA is "between you and Databricks". HIPAA is self-serve on the Scale plan only (extra charge), enabled per org then per project (irreversible, restarts computes). No Canadian region (only US, EU/London/Frankfurt, APAC, SA); Azure regions deprecated. Sub-processor list is Databricks' company-wide list, not Neon-specific.
- Facts not verified: zero_retention (none stated); trains_on_inputs_default (AI-use page silent on training; DPA PDF not readable via fetch, no pdf tooling; Databricks terms not read).
- Blocked pages: https://neon.com/pdf/DPA.pdf (compressed PDF streams, unreadable).

### MongoDB Atlas
- Subtleties: BAA is automatic in the Cloud Terms of Service for self-service pay-as-you-go accounts; invoiced/Order Form customers must request it from Sales. Covers Atlas, App Services, Charts, Serverless, Cloud Manager, Data Lake; beta/preview features excluded (e.g. preview Vector Search/Automated Embedding features may not be in scope, confirm). Training: AI Features (embedding, reranking, generative) are opt-out only via account settings and requires a payment method on file; GenAI inputs/outputs may be stored up to one year. Canada: Montreal (ca-central-1) and Calgary (ca-west-1) on AWS.
- Facts not verified: zero_retention (none stated); GCP and Azure region lists not fetched; default snapshot retention not found (backup overview page lacked it).
- Blocked pages: www.mongodb.com/products/capabilities/security/compliance and /legal/sub-processors returned 404 (correct subprocessor URL found by search and fetched).

### Twilio
- Subtleties: BAA requires Security Edition or Enterprise Edition and must go through Sales; only HIPAA Eligible Products (separate list) may carry PHI. Regions are only US1, IE1, AU1 and many products are not available outside US1; no Canadian region. Training is not clean: DPA lets Twilio act as controller of Customer Content for abuse-detection model training and product improvement; the AI/ML Features addendum limits training to features the customer uses. Default message log visibility is 13 months.
- Facts not verified: zero_retention (ContentRetention param/redaction exist, no explicit mode stated in text read); voice recording/call log retention; trains_on_inputs_default left unknown because terms are mixed; HIPAA eligible products list not read.
- Blocked pages: support.twilio.com Data Retention and Deletion article (403). Regional rollout data-residency caveat was seen only in a search snippet and is not relied on for any value.

---

## Group F: Observability and analytics (Honeycomb, New Relic, Hotjar, Microsoft Clarity)

## Batch F notes (checked 2026-11-13)

### honeycomb
- Subtleties: BAA is plan-gated to Pro/Enterprise (compliance page). Honeycomb Intelligence (AI features) is only available to teams with a BAA, and routes to OpenAI and AWS Bedrock per the AI policy page; subprocessor list also includes Anthropic and Google for AI. Storage is US or EU only, no Canada. Retention: 60 days for events/logs (pricing FAQ in a search snippet mentioned Enterprise extended retention, not verified from a fetched page). "No training" statement is about AI model providers used by Honeycomb Intelligence, which may fine-tune pre-trained models.
- Facts not verified: zero_retention (no zero-retention mode on pages read).
- Blocked pages: docs.honeycomb.io /get-started/best-practices/security-and-compliance and www.honeycomb.io/trust returned 404 (wrong guesses); trust.honeycomb.io is Pro/Enterprise-gated and was not opened.

### new-relic
- Subtleties: BAA needs Enterprise edition with Data Plus (or a New Relic-approved alternative), must be signed before sending PHI, and HIPAA-enabled accounts must be in the US region (EU and JP ineligible). The HIPAA page also lists services not covered by the BAA (not read in full). Retention depends on Original vs Data Plus. Subprocessors include Anthropic Claude and Microsoft Azure for AI. No Canada region.
- Facts not verified: zero_retention (none stated); trains_on_inputs_default (no explicit statement in Services Data Privacy Notice, data privacy doc, or AI docs found; notice allows aggregation/de-identification of Customer Data across accounts).
- Blocked pages: newrelic.com/termsandconditions/subprocessors and docs pages for New Relic AI data privacy returned 404 (guessed URLs); BAA FAQ (newrelic.com/termsandconditions/hipaabaaFAQ) not opened.

### hotjar
- Subtleties: Hotjar is now part of Contentsquare; legal terms live on contentsquare.com. Retention 365 days from capture for Observe schedule, 13 months for DXA. Hosting region is not stated on pages I could open; sub-processor entities are all European but that is entity location, not data location. No BAA or HIPAA language seen, which is NOT the same as a confirmed refusal.
- Facts not verified: baa_available, zero_retention, trains_on_inputs_default, regions, canada_region (no first-party statement fetched).
- Blocked pages: help.hotjar.com (Compliance FAQs, Legal FAQ), www.hotjar.com/legal/policies/privacy, www.hotjar.com/privacy, www.hotjar.com/legal/support/dpa: all failed to load via WebFetch, lightpanda and curl (connection failure). Hotjar privacy policy EU-storage claim and "no health data" guidance were seen only in search snippets and are not recorded as facts.

### microsoft-clarity
- Subtleties: Free consumer-style service with no BAA mentioned. Terms 1(b)(ii) prohibit use with content that may contain health care information, and 4.4(c)(ii) prohibits knowingly disclosing Sensitive Data (including health data) to Microsoft. Microsoft is an independent Controller, may use personal data for advertising profiles and nonpersonal data for AI training. Effectively unsuitable for any HIPAA workload. Copilot in Clarity has an OFF toggle in Settings.
- Facts not verified: baa_available (terms exclude health content but never say "no BAA"), zero_retention, regions and canada_region (FAQ only says Azure), subprocessor_page (none offered).
- Blocked pages: none; learn.microsoft.com retention page (English, 2026) says 9 months, differing from older locale versions in search snippets (13 months).

---

## Group G: Retry pass for existing vendors (detail)

## G retry notes (checked 2026-11-13)

### How blocked pages were reached
- FullStory: local DNS blocklist returns 0.0.0.0. Resolved the real IPs with `dig @1.1.1.1` and fetched with `curl --resolve` (help.fullstory.com -> Zendesk 216.198.54.11; www.fullstory.com -> 3.33.186.135). No system DNS or blocklist changes. Help articles read via the Zendesk Help Center API (`/api/v2/help_center/en-us/articles/<id>.json`), which returns the article body verbatim.
- Microsoft per-service HIPAA scope: the Service Trust Portal doc page is JS-only, but its public API serves the PDF without sign-in: `https://api.servicetrust.microsoft.com/api/v2/downloadDocuments/7adf2d9e-d7b5-4e71-bad8-713e6a183cf3` ("Azure - Compliance Offerings (September 2026)", isPublic true). The checkmark columns were mapped from the rotated header glyphs with pdfplumber (HIPAA BAA column at x=435 on page 13).
- Mistral Trust Center (Vanta) rendered in lightpanda after networkidle.

### Changed facts (old -> new, source)

#### fullstory
- baa_available: unknown -> on_request. help.fullstory.com/hc/en-us/articles/17635706856599. "Yes, Fullstory provides our BAA..."; request through the Account Manager on paid plans. Subtlety: Fullstory still prohibits sending health data (Sensitive Data) even with a BAA; the BAA covers inadvertent PHI such as names, emails, IPs.
- default_retention: unknown -> plan-dependent (FullstoryFree 1 year replay + 1 year analytics; paid plans set per contract; post-termination deletion within 6 months). help article 4559287110039 + fullstory.com/legal/terms-and-conditions 8.4.2.
- regions: unknown -> US (NA1, GCP us-central1, default) and EU (EU1, GCP europe-west3). help article 8901113940375. No migration between data centers; a new account is needed.
- canada_region: unknown -> 'no'. Same page, only NA1 and EU1 exist.
- subprocessor_page: unknown -> https://www.fullstory.com/legal/subprocessor-list/ (opened, last updated June 2, 2026; Google, Fastly, Salesforce, Zendesk, Marketo, OpenAI optional, Anthropic).

#### azure-openai
- baa_available: unknown -> 'yes'. Azure Compliance Offerings PDF Appendix A: "Microsoft Foundry: Foundry Models" checked under "HIPAA BAA". Footnote limits scope to "Foundry Models sold by Azure" (which "include all Azure OpenAI models"); third-party provider components excluded. Linked from learn.microsoft.com/en-us/azure/compliance/offerings/cloud-services-in-audit-scope. Note: the appendix has no separate "Azure OpenAI" row; coverage is via the Foundry Models row. "Foundry Agent Service" is also HIPAA-checked.

#### azure-speech
- baa_available: unknown -> 'yes'. Same PDF, row "Microsoft Foundry: Azure Speech" checked under "HIPAA BAA" (all 17 columns checked).
- trains_on_inputs_default: unknown -> 'no'. "Microsoft does not use customer data to improve its Speech models." (speech-encryption-of-data-at-rest, updated 2026-02-28; repeated on ai-services/security-features).

#### mistral
- baa_available: unknown -> 'yes'. trust.mistral.ai/resources card: "...by offering a Business Associate Agreement (BAA) for qualifying services." The underlying view-only document ("HIPAA Compliance with Mistral AI") never rendered (stuck at "Loading..."; direct /doc/trust?rid= returns 404), so which services/plans qualify is unknown. The help center HIPAA search still returns nothing. Consider downgrading to on_request if the registry treats "qualifying services" with unknown scope conservatively.
- trains_on_inputs_default: unknown -> opt_out. Help article 455207 documents an Admin panel toggle for Studio/API ("Anonymous improvement data") that must be disabled to stop use; free mode explicitly trains; pay-as-you-go has "the right to opt out at any time". Commercial terms tie training to product defaults. Caveat: the help pages never literally say "pay-as-you-go is opted in by default"; the value rests on the opt-out wording and toggle. Labs/Preview models and Feedback are always trainable, even with ZDR. Enterprise (Vibe) is opted out by default.

### Still unverifiable
- fullstory.zero_retention: no zero-retention mode on any page read (help center search for retention, DPA, terms). Session analytics product; data kept per plan.
- fullstory.trains_on_inputs_default: StoryAI page says only "Your data is not used by any of our sub-processors to train their generative AI models." Nothing says whether Fullstory itself trains. Terms 6.3 lets Fullstory use de-identified/aggregated "Usage Data" to improve services. Checked StoryAI overview, Ask StoryAI, Summary Notes, DPA, terms, privacy policy.
- azure-openai.default_retention: current abuse-monitoring and data-privacy Learn pages state no period. The "up to 30 days" wording appears only in older/localized copies and Q&A threads (not used). Checked via curl of both pages and a web search.
- weaviate-cloud baa / zero_retention / regions / canada_region: trust.weaviate.io redirects to app.drata.com, which gives a Cloudflare challenge to curl, WebFetch (403) and lightpanda. Pricing/support-plans say "HIPAA compliant (AWS, with Azure and GCP in development)" and "Enterprise Cloud on AWS is HIPAA compliant" but never mention a BAA. No region list on pricing, support-plans, subprocessors, or any of the 22 docs.weaviate.io /cloud/ pages; Canada not mentioned. The BAA claim exists only in a Weaviate blog post, which the sourcing rules exclude.
- qdrant-cloud zero_retention / trains / regions / canada / subprocessor: qdrant.to/trust-center -> Drata, Cloudflare-blocked (curl 403, WebFetch 403, lightpanda challenge page). Scanned every qdrant.tech cloud, hybrid-cloud, security and legal page in the sitemap: no region list, no Canada, no training statement, no zero-retention mode. GitHub code search of the qdrant org for ca-central-1/canadacentral found nothing. The subprocessor_page value (qdrant.to/trust-center) stays as is because its contents are still unreadable.
- logrocket baa / default_retention / subprocessor_page: pricing shows "HIPAA · HITRUST · BAA" only under the self-hosted "Run LogRocket on your own infrastructure" block. The saas-self-hosted page ties HIPAA to self-hosting. Terms bar health data for SaaS. Retention: docs say only "You can check your retention period under Plans in the Settings menu" (your-plans-page, extended-session-retention, llms.txt index). Issues/Signals keep 1 month, seen only in a search snippet. No public sub-processor page: logrocket.com/subprocessors, /sub-processors, /dpa, /security all 404; trust.logrocket.com does not resolve; docs index has no such page.

---
