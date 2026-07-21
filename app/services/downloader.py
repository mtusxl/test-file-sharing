import asyncio
import io
import zipfile
from datetime import datetime
from pathlib import Path
from typing import List
import logging
import pytz
import aiofiles

from app.core.redis import redis_client
from app.core.config import settings
from app.services.external_api import ExternalAPIClient
from app.db.session import AsyncSessionLocal
from app.db.repositories.file_repository import FileRepository
from app.db.models import File

logger = logging.getLogger(__name__)


class DownloadService:
    def __init__(self):
        self.api_client = ExternalAPIClient()
        self.file_repo = FileRepository()
        self.media_dir = Path(settings.MEDIA_DIR)
        self.media_dir.mkdir(parents=True, exist_ok=True)
    
    async def download_all(self):
        """Main download process"""
        try:
            # Set status as running
            await self._update_status(is_running=True)
            
            downloaded_files = 0
            total_files = 0
            max_attempts = 100  # Защита от бесконечного цикла
            attempt = 0
            
            while attempt < max_attempts:
                attempt += 1
                
                # Get available file names с обработкой ошибок
                try:
                    names = await self.api_client.get_file_names()
                except Exception as e:
                    logger.error(f"Failed to get file names: {e}")
                    # Если ошибка, ждем и пробуем снова
                    await asyncio.sleep(10)
                    continue
                
                if not names:
                    logger.info("No more files available. Download complete!")
                    break
                
                # If total_files is 0, set it to the number of available files
                if total_files == 0:
                    total_files = len(names) * 10  # Приблизительная оценка
                    await self._update_status(total_files=total_files)
                
                # Download files in batches
                batch_size = settings.MAX_FILES_PER_REQUEST
                for i in range(0, len(names), batch_size):
                    batch = names[i:i + batch_size]
                    
                    try:
                        # Download batch
                        zip_data = await self.api_client.download_files(batch)
                        
                        # Extract and save files
                        files_saved = await self._extract_and_save_files(
                            zip_data, 
                            batch
                        )
                        downloaded_files += len(files_saved)
                        
                        # Mark as downloaded
                        await self.api_client.mark_as_downloaded(batch)
                        
                        # Update status
                        await self._update_status(
                            downloaded_files=downloaded_files
                        )
                        
                        logger.info(f"Progress: {downloaded_files} files downloaded")
                        
                        # Small delay between batches to avoid rate limiting
                        await asyncio.sleep(0.5)
                        
                    except Exception as e:
                        logger.error(f"Failed to download batch: {e}")
                        # Wait before retry
                        await asyncio.sleep(5)
                        continue
            
            # Mark as completed
            await self._update_status(
                is_running=False,
                completed=True,
                downloaded_files=downloaded_files,
                total_files=downloaded_files
            )
            
            logger.info(f"Download completed! Total: {downloaded_files} files")
            
        except Exception as e:
            logger.error(f"Download failed: {e}")
            await self._update_status(
                is_running=False,
                error=str(e)
            )
            raise
        finally:
            await self.api_client.close()
    
    async def _extract_and_save_files(
        self, 
        zip_data: bytes, 
        expected_names: List[str]
    ) -> List[File]:
        """Extract ZIP and save files to disk and database"""
        saved_files = []
        
        try:
            with zipfile.ZipFile(io.BytesIO(zip_data)) as zf:
                for file_info in zf.filelist:
                    # Skip directories
                    if file_info.is_dir():
                        continue
                    
                    # Get file name from zip
                    file_name = Path(file_info.filename).name
                    
                    # Verify file is in expected list
                    if file_name not in expected_names:
                        logger.warning(
                            f"Unexpected file in ZIP: {file_name}"
                        )
                        continue
                    
                    # Read file content
                    content = zf.read(file_info.filename)
                    
                    # Save to disk
                    file_path = self.media_dir / file_name
                    
                    async with aiofiles.open(file_path, "wb") as f:
                        await f.write(content)
                    
                    # Save to database
                    async with AsyncSessionLocal() as db:
                        # Check if file already exists
                        existing = await self.file_repo.get_by_name(db, file_name)
                        if existing:
                            logger.info(f"File already exists: {file_name}")
                            continue
                        
                        file = await self.file_repo.create(
                            db,
                            name=file_name,
                            path=str(file_path),
                            size=len(content)
                        )
                        saved_files.append(file)
                    
                    logger.info(f"Saved file: {file_name}")
                    
        except zipfile.BadZipFile as e:
            logger.error(f"Invalid ZIP file: {e}")
            raise
        
        return saved_files
    
    async def _update_status(self, **kwargs):
        """Update download status in Redis"""
        status = await redis_client.get("download_status") or {}
        status.update(kwargs)
        
        if "started_at" not in status and kwargs.get("is_running"):
            status["started_at"] = self._get_current_time()
        
        await redis_client.set("download_status", status, ttl=3600)
    
    def _get_current_time(self):
        """Get current time in Novosibirsk timezone"""
        tz = pytz.timezone("Asia/Novosibirsk")
        return datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S")
