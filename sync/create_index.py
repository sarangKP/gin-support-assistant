from dotenv import load_dotenv
from pymongo.operations import SearchIndexModel

from sync.embed import EMBEDDING_SIZE, get_collection, mongo_uri_from_env

INDEX_NAME = "chunks_vector_index"


def create_vector_index(collection) -> None:
    existing = list(collection.list_search_indexes(INDEX_NAME))
    if existing:
        print(f"Index '{INDEX_NAME}' already exists, skipping.")
        return

    model = SearchIndexModel(
        name=INDEX_NAME,
        type="vectorSearch",
        definition={
            "fields": [
                {
                    "type": "vector",
                    "path": "embedding",
                    "numDimensions": EMBEDDING_SIZE,
                    "similarity": "cosine",
                }
            ]
        },
    )
    collection.create_search_index(model)
    print(f"Created index '{INDEX_NAME}'.")


if __name__ == "__main__":
    load_dotenv()
    collection = get_collection(mongo_uri_from_env())
    create_vector_index(collection)
