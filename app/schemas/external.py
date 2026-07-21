from pydantic import BaseModel
from typing import List, Optional


class FileNamesResponse(BaseModel):
    """Response from GET /api/files/names"""
    names: List[str] = []


class DownloadRequest(BaseModel):
    """Request for POST /api/files/download"""
    names: List[str]


class DownloadedRequest(BaseModel):
    """Request for POST /api/files/downloaded"""
    names: List[str]


class ErrorResponse(BaseModel):
    """Error response from external API"""
    detail: Optional[str] = None
    retry_after: Optional[int] = None
