from fastapi import APIRouter, Depends, Query, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.db.session import get_db
from app.db.repositories.file_repository import FileRepository
from app.db.repositories.calc_repository import CalculationResultRepository
from app.schemas.file import FileResponse, FileListResponse
from app.services.analyzer import AnalyzerService
from app.schemas.calc import CalculationResultResponse

router = APIRouter()


@router.get(
    "/",
    response_model=FileListResponse,
    responses={
        200: {
            "description": "List of downloaded files with pagination",
            "content": {
                "application/json": {
                    "example": {
                        "items": [
                            {
                                "id": 1,
                                "name": "file_001.txt",
                                "path": "media/file_001.txt",
                                "downloaded_at": "2026-07-21T12:00:00",
                                "size": 500
                            }
                        ],
                        "total": 50,
                        "page": 1,
                        "per_page": 20,
                        "total_pages": 3
                    }
                }
            }
        }
    }
)
async def get_files(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Items per page"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get list of downloaded files with pagination.
    
    Files are sorted by download time in descending order.
    """
    repo = FileRepository()
    files, total = await repo.get_all(db, page, per_page)
    
    return FileListResponse(
        items=[FileResponse.model_validate(f) for f in files],
        total=total,
        page=page,
        per_page=per_page,
        total_pages=(total + per_page - 1) // per_page if total > 0 else 1
    )


@router.get(
    "/{file_id}",
    response_model=FileResponse,
    responses={
        200: {"description": "File details retrieved successfully"},
        404: {"description": "File not found"}
    }
)
async def get_file(
    file_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get file details by ID"""
    repo = FileRepository()
    file = await repo.get_by_id(db, file_id)
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse.model_validate(file)


@router.post(
    "/analyze",
    response_model=CalculationResultResponse,
    responses={
        200: {
            "description": "Analysis completed successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": 1,
                        "created_at": "2026-07-21T12:00:00",
                        "selected_files": ["file_001.txt", "file_002.txt"],
                        "total_files": 2,
                        "statistics": {
                            "total": {
                                "0": 45,
                                "1": 52,
                                "2": 48,
                                "3": 55,
                                "4": 50,
                                "5": 47,
                                "6": 53,
                                "7": 49,
                                "8": 51,
                                "9": 50
                            },
                            "per_file": [
                                {
                                    "name": "file_001.txt",
                                    "stats": {
                                        "0": 22,
                                        "1": 25,
                                        "2": 20,
                                        "3": 28,
                                        "4": 23,
                                        "5": 22,
                                        "6": 26,
                                        "7": 24,
                                        "8": 25,
                                        "9": 25
                                    }
                                }
                            ]
                        }
                    }
                }
            }
        },
        400: {"description": "No files selected"},
        404: {"description": "Files not found"}
    }
)
async def analyze_files(
    file_ids: List[int],
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """
    Analyze selected files and calculate digit frequency statistics.
    
    The analysis includes:
    - Total digit frequency across all selected files
    - Individual digit frequency for each file
    
    Results are stored in the database for future reference.
    
    Request body example:
    ```json
    [1, 2, 3, 4, 5]
    """
    if not file_ids:
        raise HTTPException(
    status_code=400,
    detail="No files selected for analysis"
    )

    repo = FileRepository()
    files = await repo.get_by_ids(db, file_ids)

    if not files:
        raise HTTPException(
    status_code=404,
    detail="No files found with given IDs"
    )
    #Perform analysis

    analyzer = AnalyzerService()
    result = await analyzer.analyze_files(files)
    #Save result to database

    calc_repo = CalculationResultRepository()
    calc_result = await calc_repo.create(
    db,
    selected_files=[f.name for f in files],
    statistics=result,
    total_files=len(files)
    )

    return CalculationResultResponse.model_validate(calc_result)