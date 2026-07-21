import pytest
from fastapi.testclient import TestClient
from app.db.models import CalculationResult
from datetime import datetime


@pytest.fixture
def sample_calculation_result():
    return CalculationResult(
        # Не указываем ID - пусть БД сама генерирует
        created_at=datetime.now(),
        selected_files=["file1.txt", "file2.txt"],
        total_files=2,
        statistics={
            "total": {"0": 45, "1": 52},
            "per_file": [
                {"name": "file1.txt", "stats": {"0": 22, "1": 25}},
                {"name": "file2.txt", "stats": {"0": 23, "1": 27}}
            ]
        }
    )


def test_get_calculations_empty(client: TestClient):
    """Test getting calculations when none exist"""
    response = client.get("/api/calc/")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_get_calculations_with_results(client: TestClient, db_session, sample_calculation_result):
    """Test getting calculations with results"""
    db_session.add(sample_calculation_result)
    await db_session.commit()
    
    response = client.get("/api/calc/")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1  # Может быть больше, если другие тесты добавили записи
    assert data[0]["total_files"] == 2
    assert "statistics" in data[0]


def test_get_calculation_by_id_not_found(client: TestClient):
    """Test getting non-existent calculation"""
    response = client.get("/api/calc/999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_get_calculation_by_id_success(client: TestClient, db_session, sample_calculation_result):
    """Test getting calculation by ID"""
    db_session.add(sample_calculation_result)
    await db_session.commit()
    # Получаем ID созданной записи
    calc_id = sample_calculation_result.id
    
    response = client.get(f"/api/calc/{calc_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == calc_id
    assert data["total_files"] == 2
    assert "statistics" in data
