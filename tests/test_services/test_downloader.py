import pytest
from unittest.mock import patch, AsyncMock
from app.services.downloader import DownloadService


@pytest.mark.asyncio
async def test_download_all_success():
    """Test successful download process"""
    with patch('app.services.downloader.ExternalAPIClient') as mock_client_class:
        mock_client = AsyncMock()
        mock_client.get_file_names.side_effect = [
            ["file1.txt", "file2.txt", "file3.txt"],
            []
        ]
        mock_client.download_files.return_value = b"test_zip_content"
        mock_client.mark_as_downloaded.return_value = None
        
        mock_client_class.return_value = mock_client
        
        with patch('app.services.downloader.DownloadService._extract_and_save_files') as mock_extract:
            mock_extract.return_value = []
            
            with patch('app.core.redis.redis_client.get', new_callable=AsyncMock) as mock_get:
                mock_get.return_value = None
                
                with patch('app.core.redis.redis_client.set', new_callable=AsyncMock):
                    service = DownloadService()
                    await service.download_all()
                    
                    # Should call get_file_names at least once
                    assert mock_client.get_file_names.call_count >= 1


@pytest.mark.asyncio
async def test_update_status():
    """Test status update in Redis"""
    with patch('app.core.redis.redis_client.get', new_callable=AsyncMock) as mock_get:
        mock_get.return_value = {}
        
        with patch('app.core.redis.redis_client.set', new_callable=AsyncMock) as mock_set:
            service = DownloadService()
            await service._update_status(is_running=True, total_files=10)
            
            # Check that set was called
            mock_set.assert_called_once()
