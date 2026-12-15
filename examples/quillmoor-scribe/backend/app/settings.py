"""Runtime settings, read from the environment."""

import os

AWS_REGION = os.environ.get("AWS_REGION", "ca-central-1")
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://ca.api.openai.com/v1")
PINECONE_API_KEY = os.environ["PINECONE_API_KEY"]
VOYAGE_API_KEY = os.environ["VOYAGE_API_KEY"]
SENTRY_DSN = os.getenv("SENTRY_DSN", "")
POSTHOG_API_KEY = os.getenv("POSTHOG_API_KEY", "")
POSTHOG_HOST = os.getenv("POSTHOG_HOST", "https://us.i.posthog.com")
NOTE_MODEL = "gpt-5.2"
FALLBACK_MODEL = "anthropic.claude-haiku-5-5"
