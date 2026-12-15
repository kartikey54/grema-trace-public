"""Prior-visit retrieval from a managed vector store."""

import voyageai
from pinecone import Pinecone, ServerlessSpec

from app.settings import PINECONE_API_KEY, VOYAGE_API_KEY

INDEX = "prior-visit-summaries"
pc = Pinecone(api_key=PINECONE_API_KEY)
embedder = voyageai.Client(api_key=VOYAGE_API_KEY)

if INDEX not in pc.list_indexes().names():
    pc.create_index(name=INDEX, dimension=1024, spec=ServerlessSpec(cloud="aws", region="us-east-1"))


def prior_context(visit_id: str, transcript: str) -> list[str]:
    vec = embedder.embed([transcript], model="voyage-3").embeddings[0]
    res = pc.Index(INDEX).query(vector=vec, top_k=20, include_metadata=True, filter={"visit": {"$ne": visit_id}})
    return [m["metadata"]["text"] for m in res["matches"]]
