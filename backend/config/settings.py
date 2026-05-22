from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    app_name: str
    mongo_uri: str
    jwt_secret: str
    redis_url: str
    access_token_expire_minutes: int = 10080  # 7 days
    refresh_token_expire_minutes: int = 10080  # 7 days
    qdrant_url: str
    qdrant_collection: str = "document_chunks"

    class Config:
        env_file = ".env"

settings = Settings()