import pytest
from pathlib import Path
from app.services.analyzer import AnalyzerService
from app.db.models import File


@pytest.fixture
def analyzer_with_files(temp_media_dir):
    """Create analyzer with test files"""
    analyzer = AnalyzerService()
    analyzer.media_dir = temp_media_dir
    
    # Create test files
    files = []
    for i in range(3):
        file_name = f"test_{i}.txt"
        file_path = temp_media_dir / file_name
        # Create file with 500 digits
        content = ''.join(str((i + j) % 10) for j in range(500))
        file_path.write_text(content)
        
        file = File(
            id=i + 1,
            name=file_name,
            path=str(file_path),
            size=500
        )
        files.append(file)
    
    yield analyzer, files


@pytest.mark.asyncio
async def test_analyze_single_file(analyzer_with_files):
    """Test analyzing a single file"""
    analyzer, files = analyzer_with_files
    
    result = await analyzer.analyze_files([files[0]])
    
    assert "total" in result
    assert "per_file" in result
    assert len(result["per_file"]) == 1
    assert result["per_file"][0]["name"] == files[0].name
    assert sum(result["total"].values()) == 500


@pytest.mark.asyncio
async def test_analyze_multiple_files(analyzer_with_files):
    """Test analyzing multiple files"""
    analyzer, files = analyzer_with_files
    
    result = await analyzer.analyze_files(files[:2])
    
    assert len(result["per_file"]) == 2
    total_sum = sum(result["total"].values())
    assert total_sum == 1000  # 2 files * 500 digits


@pytest.mark.asyncio
async def test_analyze_empty_files(analyzer_with_files):
    """Test analyzing with no files"""
    analyzer, _ = analyzer_with_files
    
    with pytest.raises(ValueError) as exc_info:
        await analyzer.analyze_files([])
    assert "No files to analyze" in str(exc_info.value)


@pytest.mark.asyncio
async def test_analyze_file_not_found(analyzer_with_files):
    """Test analyzing file that doesn't exist"""
    analyzer, _ = analyzer_with_files
    
    file = File(id=999, name="nonexistent.txt", path="media/nonexistent.txt", size=0)
    result = await analyzer.analyze_files([file])
    
    # Should handle gracefully
    assert "total" in result
    assert sum(result["total"].values()) == 0
    assert len(result["per_file"]) == 0
