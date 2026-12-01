import os
import sys

from dotenv import load_dotenv
from google import genai

from sync.create_index import INDEX_NAME
from sync.embed import embed_one, get_collection, mongo_uri_from_env

NUM_CANDIDATES = 50
LIMIT = 3


def search(collection, client: genai.Client, question: str) -> list[dict]:
    query_embedding = embed_one(client, question)

    pipeline = [
        {
            "$vectorSearch": {
                "index": INDEX_NAME,
                "path": "embedding",
                "queryVector": query_embedding,
                "numCandidates": NUM_CANDIDATES,
                "limit": LIMIT,
            }
        },
        {
            "$project": {
                "_id": 0,
                "title": 1,
                "source_url": 1,
                "text": 1,
                "score": {"$meta": "vectorSearchScore"},
            }
        },
    ]
    return list(collection.aggregate(pipeline))


if __name__ == "__main__":
    load_dotenv()
    question = " ".join(sys.argv[1:])
    if not question:
        print("Usage: uv run python -m sync.search <your question>")
        sys.exit(1)

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    collection = get_collection(mongo_uri_from_env())

    results = search(collection, client, question)
    if not results:
        print("No results found.")
    for r in results:
        print(f"\n[{r['score']:.3f}] {r['title']} — {r['source_url']}")
        print(r["text"][:300])
