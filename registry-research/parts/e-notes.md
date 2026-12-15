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
