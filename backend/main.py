from fastapi import FastAPI, Depends
from fastapi.security import HTTPBearer
from contextlib import asynccontextmanager

from db.mongo import connect_db, close_db
from auth.router import router as auth_router
from auth.dependencies import get_current_user
from documents.router import router as documents_router

security = HTTPBearer()

@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    yield
    await close_db()

app = FastAPI(
    title="AI Workspace API",
    lifespan=lifespan,
    dependencies=[],
)

app.include_router(auth_router)
app.include_router(documents_router)

@app.get("/me")
async def me(current_user=Depends(get_current_user)):
    return current_user

@app.get("/health")
async def health():
    return {"status": "ok"}