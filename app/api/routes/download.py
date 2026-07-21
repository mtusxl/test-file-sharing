from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from app.services.downloader import DownloadService
from app.core.redis import redis_client

router = APIRouter()


class DownloadStatus(BaseModel):
    """Current download process status"""
    is_running: bool = Field(description="Whether download is currently running")
    started_at: Optional[str] = Field(None, description="Start time in Novosibirsk timezone (UTC+7)")
    total_files: int = Field(0, description="Total number of files available for download")
    downloaded_files: int = Field(0, description="Number of files successfully downloaded")
    completed: bool = Field(False, description="Whether download process is completed")
    error: Optional[str] = Field(None, description="Error message if download failed")


@router.post(
    "/start",
    status_code=status.HTTP_200_OK,
    responses={
        200: {
            "description": "Download process started successfully",
            "content": {
                "application/json": {
                    "example": {"message": "Download started"}
                }
            }
        },
        409: {
            "description": "Download already in progress",
            "content": {
                "application/json": {
                    "example": {"detail": "Download already in progress"}
                }
            }
        }
    }
)
async def start_download(background_tasks: BackgroundTasks):
    """
    Start the file download process in the background.
    
    The process will:
    1. Fetch available file names from external API
    2. Download files in batches of up to 3
    3. Extract and save files locally
    4. Mark files as downloaded in external API
    5. Continue until all files are downloaded
    
    Progress can be monitored via the /status endpoint.
    """
    # Check if already running
    status_data = await redis_client.get("download_status")
    if status_data and status_data.get("is_running"):
        raise HTTPException(
            status_code=409,  # Используем 409 вместо status.HTTP_409_CONFLICT
            detail="Download already in progress"
        )
    
    # Start download in background
    download_service = DownloadService()
    background_tasks.add_task(download_service.download_all)
    
    return {"message": "Download started"}


@router.get(
    "/status",
    response_model=DownloadStatus,
    responses={
        200: {
            "description": "Current download status retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "is_running": True,
                        "started_at": "2026-07-21 12:00:00",
                        "total_files": 50,
                        "downloaded_files": 25,
                        "completed": False,
                        "error": None
                    }
                }
            }
        }
    }
)
async def get_download_status():
    """
    Get current download process status.
    
    Returns:
    - Running state
    - Start time in Novosibirsk timezone (UTC+7)
    - Number of total and downloaded files
    - Completion status
    - Error information if any
    """
    status_data = await redis_client.get("download_status")
    if not status_data:
        return DownloadStatus(is_running=False)
    return DownloadStatus(**status_data)
