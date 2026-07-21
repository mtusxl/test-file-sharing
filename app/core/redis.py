import json
from typing import Optional, Any
import redis.asyncio as redis
from app.core.config import settings


class RedisClient:
    def __init__(self):
        self.client: Optional[redis.Redis] = None
    
    async def initialize(self):
        self.client = redis.from_url(
            settings.REDIS_URL, 
            decode_responses=True,
            encoding="utf-8",
        )
    
    async def set(self, key: str, value: Any, ttl: int = 3600):
        if isinstance(value, (dict, list)):
            value = json.dumps(value)
        await self.client.set(key, value, ex=ttl)
    
    async def get(self, key: str) -> Any:
        value = await self.client.get(key)
        if value:
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
        return None
    
    async def delete(self, key: str):
        await self.client.delete(key)
    
    async def exists(self, key: str) -> bool:
        return await self.client.exists(key) > 0
    
    async def close(self):
        if self.client:
            await self.client.close()


redis_client = RedisClient()
