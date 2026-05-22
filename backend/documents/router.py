from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from auth.dependencies import get_current_user
from db.mongo import get_db
from documents.extractor import extract_text
from documents.chunker import chunk_text
from datetime import datetime
from bson import ObjectId
from tasks.celery_app import celery_app

from pydantic import BaseModel
from services.embeddings import generate_embedding
from services.vector_math import cosine_similarity

class SearchRequest(BaseModel):
    query: str
    top_k: int = 5

router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_TYPES = {"application/pdf", "text/plain",
                 "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}

MAX_SIZE = 10 * 1024 * 1024  # 10 MB

@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    if file.size and file.size > MAX_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File too large"
        )

    text = await extract_text(file)
    if not text.strip():
        raise HTTPException(
            status_code=400,
            detail="Document contains no extractable text"
        )

    chunks = chunk_text(text)
    if not chunks:
        raise HTTPException(
            status_code=400,
            detail="No chunks generated"
        )

    doc = {
        "filename": file.filename,
        "content_type": file.content_type,
        "file_size": file.size,
        "user_id": str(current_user["_id"]),

        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),

        "chunk_count": len(chunks),

        "embedding_status": "pending",
        "embedding_progress": 0,

        "processing_state": "uploaded"
    }
    result = await db.documents.insert_one(doc)
    doc_id = str(result.inserted_id)

    chunk_docs = [
        {
            "document_id": doc_id,

            "user_id": str(current_user["_id"]),
            "owner_email": current_user["email"],

            "chunk_index": i,

            "text": chunk,
            "char_count": len(chunk),

            "embedding": None,

            "embedding_status": "pending",

            "created_at": datetime.utcnow()
        }
        for i, chunk in enumerate(chunks)
    ]

    await db.document_chunks.insert_many(chunk_docs)
    task = celery_app.send_task(
        "process_document_embeddings",
        args=[doc_id, current_user["_id"]]
    )

    await db.documents.update_one(
        {"_id": result.inserted_id},
        {
            "$set": {
                "embedding_task_id": task.id,
                "processing_state": "queued"
            }
        }
    )

    return {
        "document_id": doc_id,
        "filename": file.filename,
        "chunk_count": len(chunks),
        "embedding_status": "pending",
        "task_id": task.id
    }

def validate_object_id(document_id: str) -> ObjectId:
    if not ObjectId.is_valid(document_id):
        raise HTTPException(status_code=400, detail="Invalid document id")
    return ObjectId(document_id)


@router.get("")
async def list_documents(
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    documents = await db.documents.find(
        {"user_id": current_user["_id"]}
    ).sort("created_at", -1).to_list(length=100)

    for doc in documents:
        doc["_id"] = str(doc["_id"])

    return {"documents": documents}

@router.post("/search")
async def search_documents(
    request: SearchRequest,
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    query_embedding = generate_embedding(request.query)

    chunks = await db.document_chunks.find({
        "user_id": current_user["_id"],
        "embedding_status": "completed",
        "embedding": {"$ne": None}
    }).to_list(length=5000)

    results = []

    for chunk in chunks:
        score = cosine_similarity(query_embedding, chunk["embedding"])

        results.append({
            "document_id": chunk["document_id"],
            "chunk_id": str(chunk["_id"]),
            "chunk_index": chunk["chunk_index"],
            "text": chunk["text"],
            "score": score
        })

    results.sort(key=lambda x: x["score"], reverse=True)

    return {
        "query": request.query,
        "top_k": request.top_k,
        "results": results[:request.top_k]
    }

@router.get("/{document_id}/status")
async def get_document_status(
    document_id: str,
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    document = await db.documents.find_one({
        "_id": validate_object_id(document_id),
        "user_id": current_user["_id"]
    })

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    return {
        "document_id": document_id,
        "filename": document["filename"],
        "embedding_status": document.get("embedding_status", "unknown"),
        "embedding_progress": document.get("embedding_progress", 0),
        "processing_state": document.get("processing_state"),
        "task_id": document.get("embedding_task_id"),
        "chunk_count": document.get("chunk_count", 0),
        "updated_at": document.get("updated_at")
    }

@router.get("/{document_id}")
async def get_document(
    document_id: str,
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    document = await db.documents.find_one({
        "_id": validate_object_id(document_id),
        "user_id": current_user["_id"]
    })

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    chunks = await db.document_chunks.find({
        "document_id": document_id,
        "user_id": current_user["_id"]
    }).sort("chunk_index", 1).to_list(length=1000)

    document["_id"] = str(document["_id"])

    for chunk in chunks:
        chunk["_id"] = str(chunk["_id"])

    return {
        "document": document,
        "chunks": chunks
    }


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    document = await db.documents.find_one({
        "_id": validate_object_id(document_id),
        "user_id": current_user["_id"]
    })

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    await db.document_chunks.delete_many({
        "document_id": document_id,
        "user_id": current_user["_id"]
    })

    await db.documents.delete_one({
        "_id": validate_object_id(document_id),
        "user_id": current_user["_id"]
    })

    return {
        "message": "Document deleted successfully",
        "document_id": document_id
    }

@router.post("/test-task")
async def create_test_task(
    current_user=Depends(get_current_user)
):
    task = celery_app.send_task(
        "test_background_task",
        args=[current_user["email"]]
    )

    return {
        "task_id": task.id,
        "status": "queued"
    }