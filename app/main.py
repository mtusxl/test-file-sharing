from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from app.core.config import settings
from app.db.session import engine
from app.db.models import Base
from app.api.routes import download, files, calc
from app.core.redis import redis_client


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle manager"""
    # Startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    await redis_client.initialize()
    
    yield
    
    # Shutdown
    await redis_client.close()
    await engine.dispose()


def custom_openapi():
    """Generate custom OpenAPI schema with detailed descriptions"""
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=settings.APP_NAME,
        version="1.0.0",
        description="""
## File Download and Analysis Service

This service provides functionality for:
- Downloading files from an external API
- Managing downloaded files
- Analyzing file contents for digit frequency statistics

### Key Features

- **Asynchronous file download** with rate limiting and retry logic
- **File management** with pagination and filtering
- **Statistical analysis** of digit frequencies in text files
- **Background task processing** for long-running operations

### Architecture

The service follows clean architecture principles:
- **API Layer**: HTTP endpoints with validation
- **Service Layer**: Business logic implementation
- **Repository Layer**: Database operations
- **External API Client**: Integration with external services

### Rate Limiting

The external API implements rate limiting:
- 429 Too Many Requests: Wait for Retry-After period
- 403 Forbidden: Temporary ban for excessive requests

### Data Storage

- **PostgreSQL**: File metadata and calculation results
- **Redis**: Download progress status and caching
- **Local Filesystem**: Downloaded file storage
        """,
        routes=app.routes,
        tags=[
            {
                "name": "Download",
                "description": "Operations for downloading files from external API"
            },
            {
                "name": "Files",
                "description": "Operations for managing downloaded files"
            },
            {
                "name": "Calculations",
                "description": "Operations for analyzing file contents and retrieving results"
            }
        ]
    )
    
    # Add custom schemas to components
    openapi_schema["components"]["schemas"]["FileResponse"] = {
        "type": "object",
        "properties": {
            "id": {"type": "integer", "description": "File unique identifier"},
            "name": {"type": "string", "description": "File name"},
            "path": {"type": "string", "description": "Local file path"},
            "downloaded_at": {"type": "string", "format": "date-time", "description": "Download timestamp"},
            "size": {"type": "integer", "description": "File size in bytes"}
        },
        "example": {
            "id": 1,
            "name": "file_001.txt",
            "path": "media/file_001.txt",
            "downloaded_at": "2026-07-21T12:00:00",
            "size": 500
        }
    }
    
    openapi_schema["components"]["schemas"]["CalculationResultResponse"] = {
        "type": "object",
        "properties": {
            "id": {"type": "integer", "description": "Calculation unique identifier"},
            "created_at": {"type": "string", "format": "date-time", "description": "Analysis timestamp"},
            "selected_files": {"type": "array", "items": {"type": "string"}, "description": "List of analyzed files"},
            "total_files": {"type": "integer", "description": "Number of analyzed files"},
            "statistics": {
                "type": "object",
                "properties": {
                    "total": {
                        "type": "object",
                        "description": "Total statistics across all files",
                        "additionalProperties": {"type": "integer"}
                    },
                    "per_file": {
                        "type": "array",
                        "description": "Statistics per individual file",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "stats": {
                                    "type": "object",
                                    "additionalProperties": {"type": "integer"}
                                }
                            }
                        }
                    }
                }
            }
        },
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
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="File download and analysis service with statistical processing",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# Set custom OpenAPI schema
app.openapi = custom_openapi

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Templates
templates = Jinja2Templates(directory="app/templates")

# Routes
app.include_router(download.router, prefix="/api/download", tags=["Download"])
app.include_router(files.router, prefix="/api/files", tags=["Files"])
app.include_router(calc.router, prefix="/api/calc", tags=["Calculations"])


@app.get("/", tags=["UI"])
async def home(request: Request):
    """Main page with file download interface"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/files", tags=["UI"])
async def files_page(request: Request):
    """Files management page with list and analysis interface"""
    return templates.TemplateResponse("files.html", {"request": request})
