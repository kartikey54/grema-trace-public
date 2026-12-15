"""Quillmoor Scribe API (fictional stub)."""

from fastapi import FastAPI

from app import llm, telemetry, transcribe, vectors

telemetry.init()
app = FastAPI(title="scribe-api")


@app.post("/visits/{visit_id}/draft")
async def draft(visit_id: str, audio_url: str) -> dict:
    transcript = await transcribe.transcribe(audio_url)
    context = vectors.prior_context(visit_id, transcript)
    note = llm.draft_note(transcript, context)
    telemetry.track("note_drafted", visit_id)
    return {"visit_id": visit_id, "draft": note}
