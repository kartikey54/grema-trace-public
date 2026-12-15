import React from "react";
import ReactDOM from "react-dom/client";
import * as Sentry from "@sentry/react";
import { initAnalytics } from "./analytics";
import { initSupport } from "./support";

Sentry.init({
  dsn: import.meta.env.VITE_SENTRY_DSN,
  integrations: [Sentry.replayIntegration({ maskAllText: false })],
  replaysSessionSampleRate: 0.1,
});
initAnalytics();
initSupport();

ReactDOM.createRoot(document.getElementById("root")!).render(<div>Quillmoor Scribe (fictional)</div>);
