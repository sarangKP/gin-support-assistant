import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai

from sync.chunk import chunk_markdown
from sync.embed import embed_texts, get_collection, mongo_uri_from_env, store_chunks
from sync.fetch_docs import fetch_docs

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "data" / "raw" / "website"
EN_DOCS_DIR = DOCS_DIR / "src" / "content" / "docs" / "en" / "docs"
GITHUB_BLOB_BASE = "https://github.com/gin-gonic/website/blob/main"


def sync_all() -> None:
    load_dotenv()
    fetch_docs(DOCS_DIR)

    all_chunks = []
    for path in sorted(EN_DOCS_DIR.rglob("*.md*")):
        text = path.read_text(encoding="utf-8")
        relative_path = path.relative_to(DOCS_DIR)
        source_url = f"{GITHUB_BLOB_BASE}/{relative_path}"
        all_chunks.extend(chunk_markdown(text, source_url))

    print(f"{len(all_chunks)} chunks from {EN_DOCS_DIR}")

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    embeddings = embed_texts(client, [c["text"] for c in all_chunks])

    collection = get_collection(mongo_uri_from_env())
    store_chunks(collection, all_chunks, embeddings)

    print(f"stored. total chunks in collection: {collection.count_documents({})}")


if __name__ == "__main__":
    sync_all()
