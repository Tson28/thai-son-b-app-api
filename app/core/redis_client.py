import json
import os
from typing import Any

from redis import asyncio as aioredis
from redis.exceptions import RedisError


class RedisCache:
    _client: aioredis.Redis | None = None

    @classmethod
    async def get_client(cls) -> aioredis.Redis | None:
        if cls._client is None:
            try:
                redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
                cls._client = aioredis.from_url(redis_url, decode_responses=True)
            except RedisError:
                cls._client = None
        return cls._client

    @classmethod
    async def get(cls, key: str) -> Any | None:
        client = await cls.get_client()
        if client is None:
            return None
        try:
            value = await client.get(key)
            if value is None:
                return None
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value
        except RedisError:
            return None

    @classmethod
    async def set(cls, key: str, value: Any, ttl_seconds: int = 300) -> None:
        client = await cls.get_client()
        if client is None:
            return
        try:
            payload = json.dumps(value) if not isinstance(value, str) else value
            await client.set(key, payload, ex=ttl_seconds)
        except RedisError:
            return

    @classmethod
    async def delete(cls, key: str) -> None:
        client = await cls.get_client()
        if client is None:
            return
        try:
            await client.delete(key)
        except RedisError:
            return

    @classmethod
    async def delete_pattern(cls, pattern: str) -> None:
        client = await cls.get_client()
        if client is None:
            return
        try:
            async for key in client.scan_iter(match=pattern):
                await client.delete(key)
        except RedisError:
            return
