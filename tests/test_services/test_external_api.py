import pytest
import httpx
from unittest.mock import AsyncMock, patch, MagicMock
from app.services.external_api import ExternalAPIClient


@pytest.mark.asyncio
async def test_get_file_names_success():
    """Test successful file names retrieval"""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = MagicMock(return_value={"names": ["file1.txt", "file2.txt"]})
    
    async def mock_request(*args, **kwargs):
        return mock_response
    
    with patch.object(httpx.AsyncClient, 'request', side_effect=mock_request):
        client = ExternalAPIClient()
        names = await client.get_file_names()
        assert names == ["file1.txt", "file2.txt"]
        await client.close()


@pytest.mark.asyncio
async def test_get_file_names_empty():
    """Test empty file names response"""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = MagicMock(return_value={"names": []})
    
    async def mock_request(*args, **kwargs):
        return mock_response
    
    with patch.object(httpx.AsyncClient, 'request', side_effect=mock_request):
        client = ExternalAPIClient()
        names = await client.get_file_names()
        assert names == []
        await client.close()


@pytest.mark.asyncio
async def test_download_files_success():
    """Test successful file download"""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.content = b"test_zip_content"
    
    async def mock_request(*args, **kwargs):
        return mock_response
    
    with patch.object(httpx.AsyncClient, 'request', side_effect=mock_request):
        client = ExternalAPIClient()
        content = await client.download_files(["file1.txt", "file2.txt"])
        assert content == b"test_zip_content"
        await client.close()


@pytest.mark.asyncio
async def test_download_files_max_limit():
    """Test download files with exceeding max limit"""
    client = ExternalAPIClient()
    with pytest.raises(ValueError) as exc_info:
        await client.download_files(["f1", "f2", "f3", "f4"])
    assert "Cannot download more than 3 files" in str(exc_info.value)
    await client.close()


@pytest.mark.asyncio
async def test_mark_downloaded_success():
    """Test successfully marking files as downloaded"""
    mock_response = MagicMock()
    mock_response.status_code = 200
    
    async def mock_request(*args, **kwargs):
        return mock_response
    
    with patch.object(httpx.AsyncClient, 'request', side_effect=mock_request):
        client = ExternalAPIClient()
        await client.mark_as_downloaded(["file1.txt", "file2.txt"])
        await client.close()


@pytest.mark.asyncio
async def test_retry_on_429():
    """Test retry logic on rate limiting"""
    mock_response_429 = MagicMock()
    mock_response_429.status_code = 429
    mock_response_429.headers = {"Retry-After": "1"}
    mock_response_429.raise_for_status = MagicMock(side_effect=httpx.HTTPStatusError(
        "Too Many Requests", request=MagicMock(), response=MagicMock()
    ))
    
    mock_response_200 = MagicMock()
    mock_response_200.status_code = 200
    mock_response_200.raise_for_status = MagicMock()
    
    call_count = 0
    
    async def mock_request(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise httpx.HTTPStatusError(
                "Too Many Requests", 
                request=MagicMock(), 
                response=MagicMock(status_code=429, headers={"Retry-After": "1"})
            )
        return mock_response_200
    
    with patch.object(httpx.AsyncClient, 'request', side_effect=mock_request):
        client = ExternalAPIClient()
        client.max_retries = 3
        # Это должно вызвать ретрай
        await client._make_request("GET", "/test")
        assert call_count == 2
        await client.close()
