import uuid
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from config.settings import settings

client = QdrantClient(url=settings.qdrant_url)

VECTOR_SIZE = 384


def ensure_collection():
    collections = client.get_collections().collections
    names = [c.name for c in collections]

    if settings.qdrant_collection not in names:
        client.create_collection(
            collection_name=settings.qdrant_collection,
            vectors_config=VectorParams(
                size=VECTOR_SIZE,
                distance=Distance.COSINE
            )
        )


def stable_uuid_from_chunk_id(chunk_id: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, chunk_id))


def upsert_chunk_embedding(
    chunk_id: str,
    embedding: list[float],
    payload: dict
):
    ensure_collection()

    point = PointStruct(
        id=stable_uuid_from_chunk_id(chunk_id),
        vector=embedding,
        payload=payload
    )

    client.upsert(
        collection_name=settings.qdrant_collection,
        points=[point]
    )