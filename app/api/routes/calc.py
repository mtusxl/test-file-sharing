from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.db.repositories.calc_repository import CalculationResultRepository
from app.schemas.calc import CalculationResultResponse

router = APIRouter()


@router.get("/")
async def get_calculations(
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
):
    """Get recent calculation results"""
    repo = CalculationResultRepository()
    results = await repo.get_all(db, limit=limit)
    return [CalculationResultResponse.model_validate(r) for r in results]


@router.get("/{calc_id}")
async def get_calculation(
    calc_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get calculation result by ID"""
    repo = CalculationResultRepository()
    result = await repo.get_by_id(db, calc_id)
    if not result:
        raise HTTPException(status_code=404, detail="Calculation not found")
    return CalculationResultResponse.model_validate(result)
