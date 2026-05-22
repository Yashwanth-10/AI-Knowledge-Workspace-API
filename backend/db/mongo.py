from motor.motor_asyncio import AsyncIOMotorClient
from config.settings import settings

client: AsyncIOMotorClient = None

async def connect_db():
    global client
    client = AsyncIOMotorClient(settings.mongo_uri)

async def close_db():
    global client
    if client:
        client.close()

def get_db():
    return client.ai_workspace