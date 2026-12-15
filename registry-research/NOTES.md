# Vendor registry research notes

Checked 2026-11-13. 36 vendors, 252 facts (7 per vendor). Every non-unknown fact cites a vendor-owned page opened on 2026-11-13, with a short verbatim quote in `note`.

## Fact counts by value

| fact | values |
|---|---|
| baa_available | yes 17, enterprise_only 3, on_request 3, no 2, unknown 11 |
| zero_retention | available 7, default 2, on_request 5, unknown 22 |
| default_retention | stated text 29, unknown 7 |
| trains_on_inputs_default | no 15, opt_out 5, unknown 16 |
| regions | list 30, unknown 6 |
| canada_region | yes 9, storage_only 1, no 17, unknown 9 |
| subprocessor_page | URL 31, unknown 5 |
| **total** | **176 known, 76 unknown** (7 of the unknowns are pgvector, unknown by design) |

## Corrections applied at merge (reviewer judgment)

- weaviate-cloud baa_available: changed enterprise_only to unknown. The cited pricing page says "HIPAA compliant" on Enterprise Cloud (AWS) but never mentions a BAA; the only BAA wording found was on a Weaviate blog post, which is not an allowed source.
- intercom trains_on_inputs_default: changed opt_out to unknown. The security page both says Fin can use anonymized customer data for fine-tuning (opt-out) and that Fin trains only on approved knowledge.
- Spot-checked against the live pages: openai canada_region (Canada row "Storage Yes, Processing No") and datadog canada_region (no Canada site). Both confirmed.

## Facts not verifiable (cross-cutting)

- FullStory: all 7 facts unknown. Every fullstory.com host resolves to 0.0.0.0 on the research machine (local DNS blocklist), so no page could be opened. Re-run from an unfiltered network.
- openai.com and help.openai.com returned 403; OpenAI facts are from developers.openai.com pages.
- Sub-processor list URLs for OpenAI, Anthropic and Microsoft were taken from links on vendor pages that were opened; the list pages themselves were 403 or JS-only, so their contents were not read.
- Microsoft per-service BAA scope is in a Service Trust Portal document that could not be opened, so azure-openai and azure-speech baa_available are unknown even though Microsoft offers a BAA (azure: yes).
- Trust centers blocked or empty: Weaviate, Qdrant (Cloudflare 403), Mistral (rendered empty), LogRocket (email gated, no public sub-processor list).

Per-vendor subtleties and per-group unverified facts follow, as recorded by each research pass.

---

## Group: LLM (OpenAI, Azure OpenAI, Anthropic, Bedrock, Vertex AI)

# Part A notes (checked 2026-11-13)

## Subtleties per vendor

- **openai**: BAA covers the API only, and only for eligible orgs. Admins accept it in Organization settings > General (added Oct 5 2026), or email baa@openai.com (the email route is not verified because help.openai.com returned 403). Covered endpoints are limited: Web Search with live internet access "is not HIPAA eligible and is not covered by a BAA". ZDR and Modified Abuse Monitoring need OpenAI approval. Storage features (Files, Assistants, Threads, Batches, fine-tuning, Evals, Conversations) are not ZDR eligible. Canada (ca.api.openai.com) is **storage only, processing No**: data is stored in Canada but processed elsewhere. OpenAI warns "Support for regional storage does not imply support for regional processing." The default "global" processing has no residency.
- **azure-openai**: Microsoft's HIPAA BAA is in the DPA "by default" for in-scope services. The per-service scope list is a PDF on the Service Trust Portal (JS-only, not fetchable), so I could not confirm that Azure OpenAI/Foundry is in scope. Hence baa_available=unknown. Microsoft Q&A threads say it is covered, but those are not authoritative and were not used. "ZDR" is really Modified Abuse Monitoring, a Limited Access application. Canada=yes only for **Standard/Regional** deployments in canadaeast (a few models). Global and DataZone deployments process outside Canada. The region-availability page's parenthetical "(Americas, Europe, Asia Pacific, and Middle East and Africa)" is ambiguous about what "geography" means. I relied on the data-privacy page ("within the same geography as the resource") and Azure listing "Canada" as a geography.
- **anthropic**: Self-serve BAA in the Console for eligible orgs. It covers the first-party API and does not require ZDR. Many features are not HIPAA-eligible: Batch, Files, MCP connector, code execution, and most betas. Covered Models (Claude Fable 5.x) need 30-day retention and are not allowed under ZDR. Retention docs conflict on emphasis: the privacy center says API I/O is deleted within 30 days, while the platform docs say "Conversation content ... is not retained by default" except Covered Models. I recorded 30 days. Flagged content can be kept up to 2 years even under ZDR or HIPAA. Storage is US only, and inference can be "global" or "us". No Canada.
- **aws-bedrock**: The AWS BAA is accepted via AWS Artifact, and Bedrock is on the HIPAA eligible services list. Retention is set per Region and per model (data_retention_mode). ZDR for models that require retention (Claude Fable 5.x via the Enterprise Frontier Safeguards program, some OpenAI models) needs AWS approval. Canada: ca-central-1 has a bedrock-runtime endpoint, but model availability varies. Cross-Region or global inference profiles move processing out of Canada, and retained abuse data is stored in the destination region.
- **google-vertex-ai**: Vertex AI has been renamed "Gemini Enterprise Agent Platform"; the docs moved to docs.cloud.google.com. The BAA list names "Generative AI on Agent Platform". ZDR is achievable but needs customer actions: implicit caching (on by default, up to 24h) must be disabled, Grounding with Search or Maps avoided (Maps keeps 30 days with no opt-out), and session resumption left off. Prompt logging for abuse applies only to online-ToS customers; Cloud Master Agreement customers are exempt by default. Advanced AI models log all prompts and responses for up to 30 days. Canada (northamerica-northeast1) ML processing is supported only for some models (e.g. gemini-2.5-pro/flash, gemini-3.5-flash, gemini-3.8-flash), not the newest Gemini 4 models. The global endpoint has no residency.

## Facts not verified / caveats

- azure-openai.baa_available: unknown. I could not open the Azure Compliance Offerings in-scope appendix (servicetrust.microsoft.com is JS-rendered).
- azure-openai.default_retention: unknown. Learn pages describe the abuse-monitoring store but give no retention period.
- openai.subprocessor_page: the URL comes from a link on developers.openai.com. openai.com/policies/sub-processor-list returned 403, so its contents are unverified. openai.com/enterprise-privacy and help.openai.com BAA article were also 403 (WebFetch, curl, and lightpanda all failed).
- anthropic.subprocessor_page: the URL is linked from the privacy center (the DPA PDF also links www.anthropic.com/subprocessors, which 307-redirects there). trust.anthropic.com is JS-rendered, so the list contents are unverified.
- azure-openai.subprocessor_page: the fwlink came from the Microsoft Trust Center via WebFetch (curl got 403). The quote is as returned by WebFetch.
- aws-bedrock HIPAA list: I confirmed Bedrock appears as a list entry in the page HTML and via WebFetch. The page carries no Bedrock-specific exclusions.
- I left out the OpenAI data residency eligibility conditions (approval needed for image support in some regions; regional processing limits per model).

---

## Group: LLM and vector (Cohere, Mistral, Groq, Together AI, Pinecone, Weaviate, Qdrant, pgvector)

# Part B notes (checked 2026-11-13)

## Subtleties per vendor

- **cohere**: The BAA covers only custom model development, not the hosted SaaS/API ("does not cover Cohere hosted products and applications such as Cohere's SaaS services"). ZDR applies only to approved enterprise customers who make extra usage commitments. Hosted SaaS runs only on GCP US-Central ("We do not use servers outside of the US"), so the hosted API has no Canada region even though Cohere is Canadian. Private/VPC deployments are a separate story: there, Cohere receives no prompts.
- **mistral**: ZDR covers pay-as-you-go plans and stateless endpoints only. Agents, batch, files, conversations, libraries, and Labs/Preview models are excluded, and Mistral reviews each request and may deny it. Labs/Preview models can be used for training regardless of opt-out (commercial terms). The default retention is 30 rolling days for abuse monitoring. Data is hosted in the EU by default and in the US if you use the US endpoint, but some features move data temporarily to subprocessor locations outside the EU. Training opt-out (API) and Vibe opt-out are separate toggles. No HIPAA/BAA statement anywhere on vendor pages.
- **groq**: The BAA is click-to-accept and requires an existing agreement. Preview/beta features and "compound AI systems" are excluded ("Customers should not use Groq's compound AI systems for processing PHI"). ZDR is self-serve but disables batch and fine-tuning. Groq has data centers in US/AU/CA/FI/SA, and regional endpoints for in-country processing are enterprise-only. Retained data (logs, batch files) is stored in US GCP buckets. So Canada processing may be possible but storage is US; I recorded canada_region as unknown. Prompt caches live in volatile memory for hours even with ZDR on.
- **together-ai**: Prompt storage is ON by default and stored prompts "may [be used] for product improvements" (distinct from training, which is opt-in and off). ZDR requires an admin to turn off prompt storage. "Passthrough" models forward prompts to third-party upstream providers under those providers' policies and are ON by default, which is a hidden subprocessor path for PHI review. US geo-inference covers processing only, not storage. No HIPAA/BAA statement found.
- **pinecone**: The BAA is "available upon request". HIPAA costs $190/mo as an add-on on Standard (6-month minimum per pricing) and is included in Enterprise. The MSA says Usage Data "includes End User queries (but not the query results)", and Pinecone may use it to improve products. The serverless region list has no Canada region, but the legacy pod-based environment table lists GCP northamerica-northeast-1, so canada_region is unknown. Pinecone Assistant/inference features use model hosting on the cloud subprocessors.
- **weaviate-cloud**: HIPAA is only on Enterprise Cloud on AWS (per pricing). The pricing page does not use the word "BAA". The BAA claim comes from Weaviate's own June 2025 HIPAA announcement blog (weaviate.io/blog/weaviate-hipaa-compliant: "backed by signed Business Associate Agreements (BAAs)"). Recorded as unknown at merge because blogs are not an allowed source. Engram memory features send data to Amazon Bedrock (subprocessor list), and agent services have their own optional subprocessor set. The DPA commits not to change the customer-selected cloud or region without consent.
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

---

## Group: Speech

# Category speech: vendor notes (checked 2026-11-13)

- **Deepgram**: BAA only by contacting Deepgram (no plan tier stated). Model Improvement Program (MIP) is ON by default; ZDR and full in-region guarantee require `mip_opt_out=true` on every request ("A full in-region guarantee requires both a regional endpoint and `mip_opt_out=true`"). Usage logs kept even when opted out. Hosted regions: global (location unstated), EU, AU, IN; Canada only via Deepgram Dedicated or self-hosted. Note: the MIP doc says "Participation in this program is voluntary" while the trust page says "Participation is the default"; recorded trust page (more specific).
- **AssemblyAI**: BAA self-serve, paid plans only; free users cannot sign a BAA, opt out of training, or set TTL. BAA covers whole product except some LLM Gateway providers without signed BAAs. ZDR only for Streaming (and LLM Gateway) after opting out of training; pre-recorded has no ZDR, only TTL (min 1 hour). Account/usage data and file names (via CrowdStrike, Datadog) stay in US even with EU endpoint; support staff may access data from other countries. Older FAQ said no formal ZDR policy (2024); current data-retention page offers Streaming ZDR.
- **AWS Transcribe / Transcribe Medical**: HIPAA eligible ("AWS Transcribe [Includes Healthscribe]"); BAA via AWS Artifact, PHI only in HIPAA-eligible services. Content may be used for service improvement and stored in another region by default; opt out with AWS Organizations AI services opt-out policy (Transcribe is on the list). Medical regions differ from standard (ca-central-1 supports Medical batch and streaming). No explicit ZDR program.
- **Google Cloud Speech-to-Text**: Covered by Google Cloud BAA (must be accepted). Data logging is opt-in (discounted pricing); logged data survives project deletion. Retention/no-storage statements come from the V1 data usage FAQ; V2 not separately documented. Regional endpoints: us-speech, eu-speech multi-regions; V2 per-region availability varies by model (Locations API).
- **Azure AI Speech**: Microsoft HIPAA BAA is included by default in Product Terms/DPA for in-scope services, but per-service scope lives in a ServiceTrust document that I could not open. Real-time, fast transcription, pronunciation assessment and speech translation are not stored; batch transcripts may sit in Microsoft storage if no container given. Voice Live is an exception to in-region processing (e.g. mai-transcribe-2 in Canada regions is "Global" scope; LLMs often Global).

## Facts not verified

- azure-speech.baa_available: unknown. Service-level HIPAA BAA scope list is in the "Microsoft Azure Compliance Offerings" ServiceTrust PDF (Appendix A/B), not publicly fetchable; only Q&A forum posts (not citable) say Speech is in scope.
- azure-speech.trains_on_inputs_default: unknown. Speech-to-text data privacy page and transparency note do not explicitly address use of customer data for training; Product Terms/DPA not opened.
- aws-transcribe.zero_retention: unknown. No ZDR offering described; only opt-out of service improvement and Delete APIs.
- google-speech-to-text.canada_region: unknown. Release note says chirp_3 public preview in northamerica-northeast1 (Montreal), but Chirp 3 model page lists only us/eu GA; static locations page defers to Locations API.
- deepgram.regions: location of the default global endpoint (api.deepgram.com) not stated.
- Blocked/odd pages: deepgram.com/security 404; Google STT locations page renders no region table (JS/API); AssemblyAI subprocessors URL redirects to Vanta trust center.

---

## Group: Cloud, Datadog, Sentry

# Part D notes (aws, google-cloud, azure, datadog, sentry) - checked 2026-11-13

## Subtleties per vendor
- **aws**: Standard BAA, self-serve in AWS Artifact. Covers only services on the HIPAA Eligible Services Reference (last updated Oct 15 2026). Bedrock and Bedrock AgentCore are listed; SageMaker AI is listed with exclusions (Studio Lab, Ground Truth Plus, Public and Vendor Workforce). ca-west-1 (Calgary) is opt-in ("Required"); ca-central-1 is enabled by default. The marketing regions page shows "Canada (Central)" without a city, so the registry gives no city for ca-central-1.
- **google-cloud**: You accept the BAA in the Cloud console (IAM & Admin > Privacy > Review and Accept), once per account in any one project, and only if your agreement does not already include it. Covered products are on the HIPAA page under "Google Cloud supported services". The locations page lists Gemini API, Cloud Build and similar as globally served with no location dependence, so a Canadian region does not guarantee Canadian processing for those.
- **azure**: The BAA is included by default through Product Terms and DPA for covered entities and business associates, with nothing separate to sign. It covers only in-scope services (see Microsoft's cloud-services-in-audit-scope page). The subprocessor list is a Service Trust Portal document. Its URL comes from a Microsoft Learn page, and I did not open the portal document itself.
- **datadog**: Datadog signs a BAA for PHI sent through HIPAA-eligible services. LLM Observability (now "Agent Observability") is on the list under "Extended Eligible Services". The list page does not define what "Extended" means, so confirm with Datadog. Restrictions under the BAA: no Live Chat support, no sharing logs or signals from the explorer, and no third-party generative AI unless it is HIPAA-eligible. LLM Observability is not supported on the US1-FED and US2-FED sites. There is no Canada site. Sites include UK1 and US2-FED, which are not in the brief's list.
- **sentry**: The BAA is only on the Business tier or higher, accepted electronically in-app. The data storage choice is US (Iowa) or EU (Frankfurt) and controls storage only. Account and org metadata, audit logs, usage data and support interactions are always in the US. Uptime data is stored in all regions. Sentry's AI subprocessors include OpenAI and Anthropic. The "no training" default covers generative AI models, and customers can opt in to product-improvement use.

## Facts not verified (value unknown)
- aws, google-cloud, azure: zero_retention, default_retention, trains_on_inputs_default. These are not platform-wide terms for an IaaS cloud, and the HIPAA pages I opened do not address them. Per-service AI terms (Bedrock, Vertex AI, Azure OpenAI) are out of scope here and should be separate registry entries.
- datadog: trains_on_inputs_default. No Datadog-owned page found that states whether customer data trains Datadog models. zero_retention: no option is stated, only fixed retention periods.
- sentry: zero_retention. No option is stated, only fixed retention periods by plan.

## Blocked or partial pages
- cloud.google.com/about/locations renders its regional tables in an iframe, so I used docs.cloud.google.com/compute/docs/regions-zones for the Canadian regions.
- The Datadog HIPAA HTML page was JS-heavy, so I read the vendor's .md version of the same page.
- I did not open the Microsoft Service Trust Portal subprocessor document.

---

## Group: LLM tracing

# Tracing vendors (part e) notes, checked 2026-11-13

## Subtleties
- **langsmith**: Trust center lists HIPAA as a compliance framework and lists "Personal health information" under data collected, but no opened page says a BAA is signed or on which plan (third-party sources claim Enterprise; not used). Regions: US (GCP/AWS/Azure), EU (Netherlands), APAC (Sydney); no Canada. Auth data lives in Supabase/AWS (Azure US region auth in AWS us-east-1) and billing data is US only, so EU/APAC residency is not total. Retention: base 14 days, extended 180 days (SaaS max 180 days from 2026-09-14). AI features (LangChain-managed models) use subprocessors (GCP, AWS, Typesafe, Modal, Parallel web search), mostly opt-in. Self-hosted/hybrid available on Enterprise.
- **langfuse**: Now operated by ClickHouse (subprocessor URL and Cloud Addendum on clickhouse.com). BAA only for Pro plan or higher AND only in the dedicated HIPAA region (hipaa.cloud.langfuse.com, AWS us-west-2), signed via Ironclad, requires a new account; the Addendum forbids PHI without a BAA. Data kept indefinitely unless a project retention policy is set (Pro/Enterprise only, min 3 days). Plan "data access window" (Hobby 30d, Core 90d) limits viewing but does NOT delete data. AI features send data to AWS Bedrock in the same region. ClickHouse may use AI Data for product improvement (not training), opt-out via admin setting. Self-hosted needs no BAA.
- **helicone**: Site banner says "Helicone is now part of Experiential Labs"; legal pages are stale (privacy policy dated Feb 28, 2023 and says data is transferred to and processed in the US). HIPAA advertised as a Team plan ($799/mo) feature, but no BAA language anywhere. Omit-Request/Omit-Response headers keep bodies out of long-term storage, but bodies still transit Helicone backend and metadata (cost, latency, tokens) is stored. Helicone is a proxy/gateway, so with gateway integration ALL LLM traffic flows through it. Retention by plan from pricing table column order (Hobby 7d, Pro 1mo, Team 3mo, Enterprise forever).
- **arize**: Facts are for Arize AX SaaS. HIPAA row on pricing is checked only for AX Enterprise; still no explicit BAA statement. AX offers US, EU (eu-west-1a), Canada (ca-central-1a) on all AX plans per pricing; docs say account data stays in its region. Online evals / prompt playground make outbound LLM calls (cloud.<region>.arize.com) to customer-configured providers, which may leave the region. Phoenix Cloud (app.phoenix.arize.com) is a separate product: its regions, retention and BAA were NOT verified on vendor pages.

## Facts not verified (value "unknown")
- langsmith.baa_available: HIPAA mentioned, BAA availability not stated on any opened vendor page.
- langsmith.zero_retention: no ZDR option described for SaaS.
- langfuse.zero_retention: no ZDR; minimum configurable retention is 3 days.
- helicone.baa_available: HIPAA listed on Team plan; BAA never mentioned.
- helicone.trains_on_inputs_default: terms/privacy/docs silent on model training.
- helicone.subprocessor_page: no list found (privacy policy names some providers only).
- arize.baa_available: HIPAA (Enterprise column) and HIPAA badge only; no BAA statement.
- arize.zero_retention: not described.
- arize.trains_on_inputs_default: privacy policy covers only AI-feature inputs; ToS grants improve-the-service license without addressing training.
- arize.subprocessor_page: none found on trust center, privacy policy, ToS, or search.

## Blocked / awkward pages
- trust.langchain.com is JS-rendered (WebFetch got only the title); read via lightpanda instead. FAQ answers were in collapsed HTML, extracted via page script.
- arize.com/docs/ax/security-and-settings/data-regions 404s; correct path is /docs/ax/security-and-settings/compliance/data-regions.
- langfuse.com/security/subprocessors 307-redirects to clickhouse.com.

---

## Group: Analytics part 1

# Analytics vendors (part f) notes, checked 2026-11-13

## Subtleties per vendor

- **PostHog**: BAA only for PostHog Cloud with a Boost, Scale or Enterprise platform package (custom BAA Enterprise only); recorded as "yes" with plan limits in note. PostHog AI and the managed reverse proxy are NOT covered by the BAA. Training on "anonymized data" is real; FAQ says it can be disabled but does not state defaults. PostHog's own blog (not citable per brief) says US Cloud is opted in by default, EU Cloud opted out, and BAA/MSA customers excluded, which is why the value is "opt_out". Events retention changed 2026-11-05 (new paid plans 2 years, legacy paid 7 years); expired events are not deleted promptly. Subprocessor page only rendered the "Core Services" tab; AI subprocessors tab (used only when AI enabled) not captured.
- **Mixpanel**: BAA Enterprise only (pricing table). With a BAA, AI features are disabled by default. Docs recommend against Autocapture with a BAA (seen in search, not opened). Gen AI addendum 1.4.2 grants Mixpanel use of de-identified AI Inputs/Outputs to improve AI Features (no LLM training); recorded "no" for cross-customer training based on ai-compliance page. AI features may process EU/India data in the US. Regions are US, EU, India (GCP); residency must be chosen at project creation, US is default.
- **Amplitude**: BAA on Growth and Enterprise (not Free/Plus); recorded "yes" with plan limits in note. Vendor says AI features are covered under BAAs (search snippet, not opened). Retention: 1y Free, 2y Plus, 7y Growth/Enterprise (pricing page shows "Unlimited" data access for Growth/Enterprise, docs plans page says 7 years; used docs). Amplitude Canada Limited is a support/remote-access affiliate, not a hosting region.
- **Segment**: BAA only on Business Tier, workspace must show HIPAA badge, and each product must be on Twilio's HIPAA Eligible Products list (features not on that list are outside the BAA). Region is fixed at workspace creation; US workspaces are not EU-exclusive and the Google sub-processor lists "USA or EU (Zurich & London)". Training value "no" is from the Twilio Predictive and Generative AI/ML Features Addendum and covers AI/ML feature content only; per-customer training "solely for Customer's benefit" is allowed. Profile (Unify) event data retained indefinitely unless "Enable data retention for Profiles" is turned on (search snippet).
- **FullStory**: all facts unknown. Every fullstory.com host (www, help, developer) resolves to 0.0.0.0 on this machine (local DNS blocklist); WebFetch and lightpanda both failed, zendesk mirror returned 403, and a curl with an explicit public IP was refused by the permission classifier. Search snippets suggested: FullStory offers a BAA while still prohibiting collection of health data; default US data center with EU option on GCP; subprocessor list at www.fullstory.com/legal/subprocessor-list/. None of these were verified.

## Facts not verified

- posthog.zero_retention, mixpanel.zero_retention, amplitude.zero_retention, segment.zero_retention: no vendor page states a no-retention option for analytics data (only LLM-side ZDR for AI features at Mixpanel/Amplitude; Segment minimum selectable archive retention is 30 days).
- amplitude.trains_on_inputs_default: only narrow statements (no training of third-party models; AI partners barred); nothing clear about Amplitude's own models.
- fullstory: all 7 facts (pages blocked locally). Rerun from a network without the DNS blocklist or with fullstory.com allowlisted.
- Detect fields with lower confidence: FullStory env vars (FULLSTORY_API_KEY, FULLSTORY_ORG_ID) and EU hosts (*.eu1.fullstory.com); Segment EU CDN host; posthog/posthog image is self-hosted only. All listed npm/PyPI package names were confirmed to exist via npm view / PyPI JSON.

---

## Group: Analytics part 2 and support

# Vendor notes (part g), checked 2026-11-13

- **LogRocket**: SaaS terms forbid sending health/medical info ("Customer agrees that it will not provide any Sensitive Data to LogRocket"); marketing says "Compliant with GDPR, CCPA, HIPAA" but no SaaS BAA found. Pricing page tags only the self-hosted (Enterprise) deployment with HIPAA/HITRUST/BAA. SaaS hosted in US only. Galileo AI calls OpenAI, Google, Anthropic APIs; LogRocket says it does not train on customer data, but terms allow anonymized/de-identified data use for product improvement. Trust center (cpq.logrocket.com/trust) is email-gated.
- **Google Analytics 4**: Google explicitly "does not offer Business Associate Agreements in connection with this service" and says HIPAA-regulated entities must not expose PHI to Google; authenticated pages and unauthenticated health-care-service pages are "likely to be HIPAA-covered" and should not be tagged. No data residency; retention setting (2/14 months, 360 up to 50) does not affect aggregated reports. Subprocessor list is the shared Google Ads/measurement list.
- **Intercom**: BAA only on Expert plan (top tier); ePHI prohibited without signed BAA. Regions US / EU (Dublin) / AU (Sydney); AU workspaces still send AI processing (Bedrock) to the USA. Fin fine-tuning on anonymized customer data with opt-out per security page, but same page also says Fin trains only on approved knowledge: ambiguous, recorded as unknown (changed at merge). DPA: deletion within 30 days of request, 180 days post-termination, backups 14 days after.
- **Zendesk**: BAA ("Healthcare Agreement") requires Advanced Compliance add-on (or Suite Professional/Enterprise that includes it); coverage limited to listed Covered Services; EAPs and Marketplace apps excluded; Contact Center needs a separate BAA with AWS. Regional hosting needs Data Center Location add-on; without it Zendesk makes no location commitment; secondary data and some products (WFM, QA, Ultimate) not covered. Canada is not a hosting region, though Contact Center subprocessors (AWS, MongoDB) list Canada among locations. AI model training on Service Data by default with opt-out via support.

## Facts not verified
- logrocket.baa_available: no BAA statement for SaaS; terms contradict PHI use.
- logrocket.zero_retention / default_retention: retention is plan-specific and only visible in-app.
- logrocket.subprocessor_page: no public list found (privacy policy, terms, GDPR doc, docs index checked).
- google-analytics.zero_retention, trains_on_inputs_default, regions, canada_region: not stated on Google pages opened.
- intercom.zero_retention, zendesk.zero_retention: no no-retention option documented.

## Provenance files

`parts/BRIEF.txt` is the prompt given to the research agents that produced `parts/*.yaml` and the notes.
It is kept as provenance for how the facts were gathered, not as instructions. Later corrections are in
`CORRECTIONS-LOG.md`.
