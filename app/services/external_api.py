import asyncio
import logging
from typing import List
from urllib.parse import urljoin

import httpx
from httpx import HTTPStatusError, RequestError

from app.core.config import settings

logger = logging.getLogger(__name__)


class ExternalAPIClient:
    """Client for interacting with external file API"""
    
    def __init__(self):
        self.base_url = settings.EXTERNAL_API_BASE_URL
        self.candidate_id = settings.CANDIDATE_ID
        self.max_retries = settings.MAX_RETRIES
        self.retry_after_default = settings.RETRY_AFTER_DEFAULT
        self.max_files_per_request = settings.MAX_FILES_PER_REQUEST
        
        self._client = None
    
    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(30.0, connect=10.0),
                headers={
                    "X-Candidate-Id": self.candidate_id,
                    "Accept": "application/json",
                }
            )
        return self._client
    
    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None
    
    async def _make_request(
        self, 
        method: str, 
        endpoint: str, 
        **kwargs
    ) -> httpx.Response:
        """Make HTTP request with retry logic for rate limiting"""
        url = urljoin(self.base_url, endpoint)
        retry_count = 0
        
        while retry_count < self.max_retries:
            try:
                response = await self.client.request(method, url, **kwargs)
                
                # Handle rate limiting
                if response.status_code == 429:
                    retry_after = response.headers.get(
                        "Retry-After", 
                        str(self.retry_after_default)
                    )
                    wait_time = int(retry_after)
                    logger.warning(
                        f"Rate limited (429). Waiting {wait_time} seconds. "
                        f"Retry {retry_count + 1}/{self.max_retries}"
                    )
                    await asyncio.sleep(wait_time)
                    retry_count += 1
                    continue
                
                # Handle forbidden (blocked)
                if response.status_code == 403:
                    retry_after = response.headers.get(
                        "Retry-After", 
                        "1800"  # 30 minutes default
                    )
                    wait_time = int(retry_after)
                    logger.error(
                        f"Access forbidden (403). Blocked for {wait_time} seconds"
                    )
                    await asyncio.sleep(wait_time)
                    retry_count += 1
                    continue
                
                # Raise for other errors
                response.raise_for_status()
                return response
                
            except HTTPStatusError as e:
                if e.response.status_code in (429, 403):
                    # Already handled above, but just in case
                    continue
                logger.error(f"HTTP error: {e}")
                raise
            except RequestError as e:
                logger.error(f"Request error: {e}")
                await asyncio.sleep(2 ** retry_count)  # Exponential backoff
                retry_count += 1
        
        raise Exception(f"Max retries ({self.max_retries}) exceeded")
    
    async def get_file_names(self) -> List[str]:
        """Get list of available file names"""
        logger.info("Fetching available file names...")
        response = await self._make_request("GET", "/api/files/names")
        data = response.json()
        names = data.get("names", [])
        logger.info(f"Received {len(names)} file names")
        return names
    
    async def download_files(self, names: List[str]) -> bytes:
        """Download files by names (max 3 per request)"""
        if len(names) > self.max_files_per_request:
            raise ValueError(
                f"Cannot download more than {self.max_files_per_request} files at once"
            )
        
        logger.info(f"Downloading {len(names)} files...")
        response = await self._make_request(
            "POST",
            "/api/files/download",
            json={"names": names}
        )
        logger.info(f"Downloaded {len(names)} files successfully")
        return response.content
    
    async def mark_as_downloaded(self, names: List[str]) -> None:
        """Mark files as downloaded"""
        logger.info(f"Marking {len(names)} files as downloaded...")
        await self._make_request(
            "POST",
            "/api/files/downloaded",
            json={"names": names}
        )
        logger.info(f"Marked {len(names)} files as downloaded")
    
    async def download_all_available(self) -> List[bytes]:
        """Download all available files in batches"""
        all_files = []
        batch_size = self.max_files_per_request
        total_downloaded = 0
        
        while True:
            # Get available file names
            names = await self.get_file_names()
            
            if not names:
                logger.info("No more files available. Download complete!")
                break
            
            # Download in batches
            for i in range(0, len(names), batch_size):
                batch = names[i:i + batch_size]
                file_data = await self.download_files(batch)
                all_files.append(file_data)
                total_downloaded += len(batch)
                logger.info(f"Progress: {total_downloaded} files downloaded so far")
                
                # Mark as downloaded
                await self.mark_as_downloaded(batch)
        
        return all_files
