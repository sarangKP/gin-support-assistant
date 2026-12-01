import hashlib
import os
import time

from google import genai
from google.genai import errors
from pymongo import MongoClient

EMBEDDING_MODEL = "gemini-embedding-2"
EMBEDDING_SIZE = 768
REQUEST_DELAY_SECONDS = 1.0
MAX_RETRIES = 5


def embed_texts(client: genai.Client, texts: list[str]) -> list[list[float]]:
    return [embed_one(client, text) for text in texts]


def embed_one(client: genai.Client, text: str) -> list[float]:
    delay = REQUEST_DELAY_SECONDS
    for attempt in range(MAX_RETRIES):
        try:
            result = client.models.embed_content(
                model=EMBEDDING_MODEL,
                contents=text,
                config={"output_dimensionality": EMBEDDING_SIZE},
            )
            time.sleep(REQUEST_DELAY_SECONDS)
            if result.embeddings is None:
                raise RuntimeError("Gemini returned no embeddings for this text")
            return result.embeddings[0].values
        except errors.ClientError as e:
            if e.code != 429 or attempt == MAX_RETRIES - 1:
                raise
            time.sleep(delay)
            delay *= 2
    raise RuntimeError("unreachable")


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


def mongo_uri_from_env() -> str:
    user = os.environ["MONGODB_INITDB_ROOT_USERNAME"]
    password = os.environ["MONGODB_INITDB_ROOT_PASSWORD"]
    return f"mongodb://{user}:{password}@localhost:27017/?directConnection=true"
