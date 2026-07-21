from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List

class FileBase(BaseModel):
    name: str
    path: str
    downloaded_at: datetime
    size: Optional[int] = None

class FileResponse(FileBase):
    id: int
    
    class Config:
        from_attributes = True

class FileListResponse(BaseModel):
    items: List[FileResponse]
    total: int
    page: int
    per_page: int
    total_pages: int
