# AI Knowledge Workspace API

Production-grade backend for uploading documents, generating embeddings, performing semantic search, and powering an AI chat workspace using Retrieval-Augmented Generation (RAG).

This project is being built incrementally with a deep-learning approach:
Theory → Proof of Concept → Production Integration.

Current status: In active development.

---

# Architecture

```text
Client
│
├── Authentication (JWT)
│
▼
FastAPI Backend
│
├── Document Upload
├── Text Extraction
├── Chunking Pipeline
├── Semantic Search
│
▼
MongoDB
(Document metadata + chunks)
│
▼
Celery + Redis
(Background embedding jobs)
│
▼
Sentence Transformers
(Local embedding generation)
│
▼
Qdrant
(Vector storage + retrieval)
```

---

# Features

## Authentication

- User registration
- User login
- JWT access tokens
- Refresh tokens
- Protected routes
- Dependency-based authentication

Endpoints:

```text
POST /auth/register
POST /auth/login
GET /me
```

---

## Document Pipeline

Supported formats:

```text
.txt
.pdf
.docx
```

Pipeline:

```text
Upload
→ Extract text
→ Chunk
→ Store metadata
→ Queue embedding task
→ Generate embeddings
→ Store vectors
```

Endpoints:

```text
POST /documents/upload
GET /documents
GET /documents/{id}
DELETE /documents/{id}
GET /documents/{id}/status
```

---

## Chunking

Current strategy:

```text
RecursiveCharacterTextSplitter
```

Parameters:

```text
chunk_size = 500
overlap = 100
```

Separator priority:

```text
Paragraph
↓
Line
↓
Sentence
↓
Word
↓
Character
```

---

## Embeddings

Current model:

```text
sentence-transformers/all-MiniLM-L6-v2
```

Execution:

```text
Local
GPU Accelerated (CUDA if available)
```

Embedding dimensions:

```text
384
```

---

## Background Processing

Queue:

```text
Celery
```

Broker:

```text
Redis
```

Flow:

```text
Upload
↓
Queue Job
↓
Worker Picks Task
↓
Generate Embeddings
↓
Update Progress
```

---

## Vector Search

Database:

```text
Qdrant
```

Distance:

```text
Cosine Similarity
```

Current capabilities:

- Store chunk embeddings
- Semantic retrieval
- Metadata filtering

Endpoints:

```text
POST /documents/search
```

Example:

```json
{
  "query": "how to make chocolate fudge",
  "top_k": 3
}
```

---

# Tech Stack

Backend:

- FastAPI
- Uvicorn

Database:

- MongoDB
- Motor (async)

Queue:

- Redis
- Celery

ML:

- Sentence Transformers
- HuggingFace

Vector DB:

- Qdrant

Deployment:

- Docker

---

# Project Structure

```text
backend/
│
├── config/
│   └── settings.py
│
├── db/
│   └── mongo.py
│
├── auth/
│   ├── router.py
│   ├── schemas.py
│   ├── dependencies.py
│   └── utils.py
│
├── documents/
│   ├── router.py
│   ├── extractor.py
│   └── chunker.py
│
├── services/
│   ├── embeddings.py
│   ├── vector_math.py
│   └── qdrant_service.py
│
├── tasks/
│   ├── celery_app.py
│   └── document_tasks.py
│
└── main.py
```

---

# Local Setup

Clone:

```bash
git clone <repo>
cd ai-workspace
```

Create environment:

```bash
python -m venv venv
source venv/bin/activate
```

Install:

```bash
pip install -r requirements.txt
```

Start services:

```bash
docker start mongo-dev
docker start redis-dev
docker start qdrant-dev
```

Run API:

```bash
uvicorn main:app --reload
```

Run worker:

```bash
celery -A tasks.celery_app.celery_app worker --loglevel=info
```

Open:

```text
http://localhost:8000/docs
```

---

# Environment Variables

Create `.env`

```env
MONGO_URI=
REDIS_URL=
QDRANT_URL=
QDRANT_COLLECTION=

JWT_SECRET=

ACCESS_TOKEN_EXPIRE_MINUTES=
REFRESH_TOKEN_EXPIRE_MINUTES=
```

---

# Current Development Progress

## Phase 1 — Foundations ✅

- Authentication
- Async MongoDB
- JWT
- Dependency Injection

## Phase 2 — Document Pipeline ✅

- Upload
- Extraction
- Chunking
- Background Embeddings
- Qdrant Integration
- Semantic Search

---

# Roadmap (Upcoming)

## Phase 3 — Retrieval-Augmented Generation (RAG)

Planned:

```text
POST /chat
```

Flow:

```text
Question
↓
Generate Query Embedding
↓
Search Qdrant
↓
Build Context
↓
Generate Response
```

Models:

- TinyLlama GGUF
- Mistral 7B
- llama.cpp

---

## Phase 4 — Realtime AI Workspace

Planned:

- WebSockets
- Live indexing progress
- Streaming responses

---

## Phase 5 — Productionization

Planned:

- Docker Compose
- CI/CD
- Unit tests
- Monitoring
- Rate limiting
- Caching
- Multi-user scaling

---

# Learning Goals

This project is intentionally built from first principles to deeply understand:

- Async Python
- API architecture
- Background workers
- Vector databases
- Embeddings
- Retrieval systems
- AI infrastructure
- Production backend design

---

# Author

P S Yashwanth

B.Tech — Computer Science and Business Systems

Building toward ML Systems + AI Infrastructure.