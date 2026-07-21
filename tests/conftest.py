import pytest
import asyncio
from typing import AsyncGenerator, Generator
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import NullPool
import os
from pathlib import Path
import tempfile
import shutil
from unittest.mock import AsyncMock, patch

from app.main import app
from app.db.models import Base
from app.db.session import get_db
from app.core.redis import redis_client
from app.core.config import settings


# Test database URL - используем SQLite для тестов
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

# Create test engine
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    poolclass=NullPool,
)

TestAsyncSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def setup_database():
    """Setup test database"""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def db_session(setup_database) -> AsyncGenerator[AsyncSession, None]:
    """Get test database session"""
    async with TestAsyncSessionLocal() as session:
        yield session


@pytest.fixture
def override_get_db(db_session: AsyncSession):
    """Override get_db dependency for testing"""
    async def _override_get_db():
        yield db_session
    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client(override_get_db) -> Generator:
    """Test client with overridden dependencies"""
    # Мокаем Redis для всех тестов
    with patch('app.core.redis.redis_client.initialize', new_callable=AsyncMock), \
         patch('app.core.redis.redis_client.set', new_callable=AsyncMock), \
         patch('app.core.redis.redis_client.get', new_callable=AsyncMock), \
         patch('app.core.redis.redis_client.delete', new_callable=AsyncMock):
        with TestClient(app) as test_client:
            yield test_client


@pytest.fixture
def temp_media_dir():
    """Create temporary media directory for tests"""
    temp_dir = tempfile.mkdtemp()
    original_media_dir = settings.MEDIA_DIR
    settings.MEDIA_DIR = temp_dir
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)
    settings.MEDIA_DIR = original_media_dir


@pytest.fixture
async def cleanup_redis():
    """Cleanup Redis after tests"""
    yield
    # Очищаем Redis после тестов
    if redis_client.client:
        await redis_client.delete("download_status")
