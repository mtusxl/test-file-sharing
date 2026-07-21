import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock
from app.core.redis import redis_client


def test_start_download_success(client: TestClient):
    """Test starting download process"""
    with patch('app.core.redis.redis_client.get', new_callable=AsyncMock) as mock_get:
        mock_get.return_value = None  # Не запущено
        
        with patch('app.services.downloader.DownloadService.download_all', new_callable=AsyncMock):
            response = client.post("/api/download/start")
            assert response.status_code == 200
            assert response.json() == {"message": "Download started"}


def test_start_download_already_running(client: TestClient):
    """Test starting download when already running"""
    with patch('app.core.redis.redis_client.get', new_callable=AsyncMock) as mock_get:
        mock_get.return_value = {"is_running": True}
        
        response = client.post("/api/download/start")
        assert response.status_code == 409
        assert "already in progress" in response.json()["detail"].lower()


def test_get_download_status_not_running(client: TestClient):
    """Test getting status when not running"""
    with patch('app.core.redis.redis_client.get', new_callable=AsyncMock) as mock_get:
        mock_get.return_value = None
        
        response = client.get("/api/download/status")
        assert response.status_code == 200
        data = response.json()
        assert data["is_running"] is False
        assert data["completed"] is False


def test_get_download_status_running(client: TestClient):
    """Test getting status when running"""
    status_data = {
        "is_running": True,
        "started_at": "2026-07-21 12:00:00",
        "total_files": 50,
        "downloaded_files": 25,
        "completed": False,
        "error": None
    }
    
    with patch('app.core.redis.redis_client.get', new_callable=AsyncMock) as mock_get:
        mock_get.return_value = status_data
        
        response = client.get("/api/download/status")
        assert response.status_code == 200
        data = response.json()
        assert data["is_running"] is True
        assert data["total_files"] == 50
        assert data["downloaded_files"] == 25
