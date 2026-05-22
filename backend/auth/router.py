from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import OAuth2PasswordRequestForm
from db.mongo import get_db
from auth.schemas import UserCreate, UserResponse, Token
from auth.utils import hash_password, verify_password, create_token
from config.settings import settings

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/register", response_model=UserResponse)
async def register(user: UserCreate, db=Depends(get_db)):
    existing = await db.users.find_one({"email": user.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    new_user = {
        "email": user.email,
        "hashed_password": hash_password(user.password)
    }
    await db.users.insert_one(new_user)
    return UserResponse(email=user.email)

@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db=Depends(get_db)
):
    db_user = await db.users.find_one({"email": form_data.username})

    if not db_user or not verify_password(
        form_data.password,
        db_user["hashed_password"]
    ):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    access_token = create_token(
        {"sub": form_data.username},
        settings.access_token_expire_minutes
    )

    refresh_token = create_token(
        {"sub": form_data.username, "refresh": True},
        settings.refresh_token_expire_minutes
    )

    return Token(
        access_token=access_token,
        refresh_token=refresh_token
    )