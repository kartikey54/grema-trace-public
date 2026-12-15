import posthog from "posthog-js";

export function initAnalytics(): void {
  posthog.init(import.meta.env.VITE_POSTHOG_KEY, {
    api_host: "https://us.i.posthog.com",
    session_recording: { maskAllInputs: false },
  });
}
