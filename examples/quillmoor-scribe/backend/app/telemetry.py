"""Error tracking and product analytics."""

import posthog
import sentry_sdk

from app.settings import POSTHOG_API_KEY, POSTHOG_HOST, SENTRY_DSN


def init() -> None:
    sentry_sdk.init(dsn=SENTRY_DSN, send_default_pii=True, max_request_body_size="always")
    posthog.api_key = POSTHOG_API_KEY
    posthog.host = POSTHOG_HOST


def track(event: str, visit_id: str) -> None:
    posthog.capture(distinct_id="server", event=event, properties={"visit_id": visit_id})
