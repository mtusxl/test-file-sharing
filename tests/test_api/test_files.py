import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock
from app.db.models import File
from datetime import datetime


@pytest.fixture
def sample_file():
    return File(
        id=1,
        name="test_file.txt",
        path="media/test_file.txt",
        downloaded_at=datetime.now(),
        size=500
    )


def test_get_files_empty(client: TestClient):
    """Test getting files when none exist"""
    response = client.get("/api/files/")
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_get_files_pagination(client: TestClient, db_session, sample_file):
    """Test getting files with pagination"""
    db_session.add(sample_file)
    await db_session.commit()
    
    response = client.get("/api/files/?page=1&per_page=20")
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 1
    assert data["items"][0]["name"] == "test_file.txt"
    assert data["total"] == 1


def test_get_file_by_id_not_found(client: TestClient):
    """Test getting non-existent file"""
    response = client.get("/api/files/999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_analyze_files_empty_list(client: TestClient):
    """Test analyze with empty file list"""
    response = client.post("/api/files/analyze", json=[])
    assert response.status_code == 400
    assert "no files selected" in response.json()["detail"].lower()


def test_analyze_files_not_found(client: TestClient):
    """Test analyze with non-existent files"""
    response = client.post("/api/files/analyze", json=[999, 1000])
    assert response.status_code == 404
    assert "no files found" in response.json()["detail"].lower()
