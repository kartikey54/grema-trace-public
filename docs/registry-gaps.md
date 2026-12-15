# Registry gaps seen in the wild

Vendors that real applications send data to but that the researched registry
(`src/grema_trace/registry/vendors.yaml`) does not cover. Collected during the November 2026 recall
evaluation ([recall-eval-2026-11.md](recall-eval-2026-11.md)) from ground truth for 10 open-source
applications. This is a work list for a later research pass, not a set of facts: nothing here says
anything about a vendor's terms.

"Repos" counts how many of the 10 applications can send data to the vendor (default or optional,
directly or through a framework or gateway). Vendors covered since registry 0.2.0 (the eleven former
detect-only entries plus Twilio, Cartesia, Braintrust, Portkey and Supabase) have been removed from this
list. `src/grema_trace/registry/detect-only.yaml` is now empty; a vendor can still be added there to show
up in a register with status verify before it is researched.

## Ranked by frequency

| Rank | Vendor | Kind | Repos | Seen in |
|---|---|---|---|---|
| 1 | Brave Search API | web search | 3 | morphic, private-gpt, onyx |
| 2 | Serper | web search | 3 | LibreChat, anything-llm, onyx |
| 3 | Voyage AI | embeddings | 2 | anything-llm, onyx |
| 4 | Jina AI (reader, rerank) | search, embeddings | 2 | morphic, LibreChat |
| 5 | Microsoft Graph (Outlook, SharePoint) | productivity data | 2 | LibreChat, anything-llm |
| 6 | DeepInfra | LLM hosting | 2 | bolna, ai-chatbot (gateway routing) |
| 7 | Moonshot AI (Kimi) | LLM | 2 | ai-chatbot (default model, via gateway), anything-llm |
| 8 | Anyscale | LLM hosting | 2 | bolna, LibreChat |
| 9 | MiniMax | LLM, speech | 2 | dograh, anything-llm |
| 10 | Speech APIs: Rime, Sarvam, Smallest AI, Gladia, Soniox | speech | 2 each | bolna, dograh |
| 11 | Telephony: Plivo, Exotel, Vobiz | telephony | 2 each | bolna, dograh |
| 12 | Vercel Web Analytics | analytics | 2 | ai-chatbot, morphic |
| 13 | Keenable | web search | 2 | LibreChat, anything-llm |

Seen once (alphabetical): Astra DB, BFL (Flux images), Cerebras, Chroma Cloud,
Cloudflare R2, HyperDX (browser RUM), Inworld, LMNT, Mailgun, Meta Pixel, Murf, Nebius, Reo.dev,
SambaNova, SendGrid, SerpApi, Speechmatics, Stack Auth, Stripe, Telnyx, Ultravox, Upstash, Vercel
Blob, Vonage, Wolfram Alpha, Zilliz Cloud, Zoom.

## Notes for the research pass

- **Hugging Face** appeared in 6 of 10 repositories, but in four only for model or tokenizer downloads,
  which send no user data. Two route inference to it (LibreChat custom endpoints, dograh's
  `router.huggingface.co`). Research the Inference Providers terms if it is added.
- **Gemini API vs Vertex AI**: the registry's `google-vertex-ai` entry is Vertex only. The Gemini
  Developer API (`generativelanguage.googleapis.com`, `@ai-sdk/google`, `google-generativeai`) has
  different terms and is the most common gap. The `google-genai` SDK talks to either and is still not
  attributed to either on its own.
- **Gateways** (OpenRouter, Vercel AI Gateway, Portkey, Cloudflare AI Gateway) are now registry entries
  marked `routes_to_other_providers`: their facts describe the gateway only, and the register notes that
  the underlying provider's terms also apply.
- **Google Tag Manager** containers were scored as Google Analytics in this evaluation. A GTM container
  can load other tags; a separate entry may be warranted.
