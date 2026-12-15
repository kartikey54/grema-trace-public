"""Note drafting. Primary model through the OpenAI API, fallback through Amazon Bedrock."""

import json

import boto3
from langfuse.openai import OpenAI  # Langfuse wrapper traces every call, including prompts

from app.settings import FALLBACK_MODEL, NOTE_MODEL, OPENAI_API_KEY, OPENAI_BASE_URL

client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL)
bedrock = boto3.client("bedrock-runtime", region_name="ca-central-1")


def draft_note(transcript: str, context: list[str]) -> str:
    prompt = f"Draft a SOAP note.\nContext: {context}\nTranscript: {transcript}"
    try:
        resp = client.chat.completions.create(model=NOTE_MODEL, messages=[{"role": "user", "content": prompt}])
        return resp.choices[0].message.content
    except Exception:
        body = json.dumps({"messages": [{"role": "user", "content": prompt}], "max_tokens": 2000})
        out = bedrock.invoke_model(modelId=FALLBACK_MODEL, body=body)
        return json.loads(out["body"].read())["content"][0]["text"]
