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
