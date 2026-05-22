import time
from datetime import datetime
from bson import ObjectId
from pymongo import MongoClient

from tasks.celery_app import celery_app
from config.settings import settings
from services.embeddings import generate_embedding
from services.qdrant_service import upsert_chunk_embedding


def get_sync_db():
    client = MongoClient(settings.mongo_uri)
    return client.ai_workspace


@celery_app.task(name="process_document_embeddings")
def process_document_embeddings(document_id: str, user_id: str):
    db = get_sync_db()

    db.documents.update_one(
        {"_id": ObjectId(document_id), "user_id": user_id},
        {
            "$set": {
                "embedding_status": "processing",
                "embedding_progress": 0,
                "updated_at": datetime.utcnow()
            }
        }
    )

    chunks = list(db.document_chunks.find({
        "document_id": document_id,
        "user_id": user_id
    }).sort("chunk_index", 1))

    total = len(chunks)

    for i, chunk in enumerate(chunks, start=1):
        time.sleep(1)  # simulate embedding call

        embedding = generate_embedding(chunk["text"])

        upsert_chunk_embedding(
            chunk_id=str(chunk["_id"]),
            embedding=embedding,
            payload={
                "chunk_id": str(chunk["_id"]),
                "document_id": document_id,
                "user_id": user_id,
                "chunk_index": chunk["chunk_index"],
                "text": chunk["text"]
            }
        )

        db.document_chunks.update_one(
            {"_id": chunk["_id"]},
            {
                "$set": {
                    "embedding": embedding,
                    "embedding_status": "completed",
                    "updated_at": datetime.utcnow()
                }
            }
        )

        progress = int((i / total) * 100)

        db.documents.update_one(
            {"_id": ObjectId(document_id), "user_id": user_id},
            {
                "$set": {
                    "embedding_progress": progress,
                    "updated_at": datetime.utcnow()
                }
            }
        )

    db.documents.update_one(
        {"_id": ObjectId(document_id), "user_id": user_id},
        {
            "$set": {
                "embedding_status": "completed",
                "embedding_progress": 100,
                "updated_at": datetime.utcnow()
            }
        }
    )

    return {
        "document_id": document_id,
        "chunks_processed": total,
        "status": "completed"
    }