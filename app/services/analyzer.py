import logging
from pathlib import Path
from typing import List, Dict, Any
from collections import Counter
import aiofiles

from app.core.config import settings
from app.db.models import File

logger = logging.getLogger(__name__)


class AnalyzerService:
    """Service for analyzing file contents"""
    
    def __init__(self):
        self.media_dir = Path(settings.MEDIA_DIR)
    
    async def analyze_files(self, files: List[File]) -> Dict[str, Any]:
        """
        Analyze multiple files and return statistics
        
        Returns:
            {
                "total": {"0": 540, "1": 520, ...},
                "per_file": [
                    {"name": "file1.txt", "stats": {"0": 50, "1": 60, ...}},
                    ...
                ]
            }
        """
        if not files:
            raise ValueError("No files to analyze")
        
        total_counter = Counter()
        per_file_stats = []
        
        for file in files:
            file_path = self.media_dir / Path(file.name)
            
            if not file_path.exists():
                logger.warning(f"File not found: {file.name}")
                continue
            
            # Analyze single file
            stats = await self._analyze_single_file(file_path)
            
            if stats:
                per_file_stats.append({
                    "name": file.name,
                    "stats": stats
                })
                
                # Add to total
                for digit, count in stats.items():
                    total_counter[digit] += count
        
        return {
            "total": dict(sorted(total_counter.items())),
            "per_file": per_file_stats
        }
    
    async def _analyze_single_file(self, file_path: Path) -> Dict[str, int]:
        """Analyze a single file and count digit occurrences"""
        try:
            async with aiofiles.open(file_path, "r") as f:
                content = await f.read()
            
            # Remove whitespace and newlines
            content = content.strip()
            
            # Count digits (0-9)
            counter = Counter(content)
            
            # Only keep digits
            result = {}
            for digit in "0123456789":
                result[digit] = counter.get(digit, 0)
            
            return result
            
        except Exception as e:
            logger.error(f"Error analyzing file {file_path}: {e}")
            return {}
    
    async def analyze_files_by_ids(
        self, 
        file_ids: List[int]
    ) -> Dict[str, Any]:
        """Analyze files by their IDs"""
        from app.db.session import AsyncSessionLocal
        from app.db.repositories.file_repository import FileRepository
        
        repo = FileRepository()
        
        async with AsyncSessionLocal() as db:
            files = await repo.get_by_ids(db, file_ids)
            
            if not files:
                raise ValueError("No files found with given IDs")
            
            return await self.analyze_files(files)
