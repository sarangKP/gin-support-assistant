import hashlib
import time

from google import genai
from pymongo import MongoClient

EMBEDDING_MODEL = "gemini-embedding-2"
EMBEDDING_SIZE = 768
BATCH_SIZE = 20


def embed_texts(client: genai.Client, texts: list[str]) -> list[list[float]]:
    embeddings = []
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        result = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=batch,
            config={"output_dimensionality": EMBEDDING_SIZE},
        )
        if result.embeddings is None:
            raise RuntimeError("Gemini returned no embeddings for this batch")
        embeddings.extend(e.values for e in result.embeddings)
        time.sleep(1)
    return embeddings


def store_chunks(collection, chunks: list[dict], embeddings: list[list[float]]) -> None:
    for chunk, embedding in zip(chunks, embeddings):
        content_hash = hashlib.sha256(chunk["text"].encode("utf-8")).hexdigest()
        collection.update_one(
            {"content_hash": content_hash},
            {
                "$set": {
                    **chunk,
                    "embedding": embedding,
                    "content_hash": content_hash,
                    "updated_at": time.time(),
                }
            },
            upsert=True,
        )


def get_collection(mongo_uri: str):
    client = MongoClient(mongo_uri)
    return client["gin_assistant"]["chunks"]
