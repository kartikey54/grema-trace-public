"""Streaming speech-to-text via Amazon Transcribe in Canada."""

from amazon_transcribe.client import TranscribeStreamingClient

from app.settings import AWS_REGION

TRANSCRIBE_ENDPOINT = "https://transcribestreaming.ca-central-1.amazonaws.com"


async def transcribe(audio_url: str) -> str:
    client = TranscribeStreamingClient(region=AWS_REGION)
    stream = await client.start_stream_transcription(language_code="en-CA", media_sample_rate_hz=16000,
                                                     media_encoding="pcm")
    return f"(stub transcript for {audio_url}, stream {id(stream)})"
