from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import Optional, List
from app.db.models import CalculationResult

class CalculationResultRepository:
    async def create(self, db: AsyncSession, **kwargs) -> CalculationResult:
        result = CalculationResult(**kwargs)
        db.add(result)
        await db.commit()
        await db.refresh(result)
        return result
    
    async def get_by_id(self, db: AsyncSession, calc_id: int) -> Optional[CalculationResult]:
        result = await db.execute(select(CalculationResult).where(CalculationResult.id == calc_id))
        return result.scalar_one_or_none()
    
    async def get_all(self, db: AsyncSession, limit: int = 10) -> List[CalculationResult]:
        result = await db.execute(
            select(CalculationResult)
            .order_by(desc(CalculationResult.created_at))
            .limit(limit)
        )
        return result.scalars().all()
