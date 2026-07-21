from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional, Tuple, List
from app.db.models import File

class FileRepository:
    async def create(self, db: AsyncSession, **kwargs) -> File:
        file = File(**kwargs)
        db.add(file)
        await db.commit()
        await db.refresh(file)
        return file
    
    async def get_by_id(self, db: AsyncSession, file_id: int) -> Optional[File]:
        result = await db.execute(select(File).where(File.id == file_id))
        return result.scalar_one_or_none()
    
    async def get_by_name(self, db: AsyncSession, name: str) -> Optional[File]:
        result = await db.execute(select(File).where(File.name == name))
        return result.scalar_one_or_none()
    
    async def get_all(
        self, 
        db: AsyncSession, 
        page: int = 1, 
        per_page: int = 20
    ) -> Tuple[List[File], int]:
        offset = (page - 1) * per_page
        
        # Get total count
        count_query = select(func.count()).select_from(File)
        total = await db.scalar(count_query)
        
        # Get files
        query = select(File).order_by(File.downloaded_at.desc()).offset(offset).limit(per_page)
        result = await db.execute(query)
        files = result.scalars().all()
        
        return files, total
    
    async def get_by_ids(self, db: AsyncSession, file_ids: List[int]) -> List[File]:
        query = select(File).where(File.id.in_(file_ids))
        result = await db.execute(query)
        return result.scalars().all()
