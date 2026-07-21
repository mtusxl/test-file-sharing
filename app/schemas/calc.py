from pydantic import BaseModel
from datetime import datetime
from typing import List, Dict, Any

class CalculationResultBase(BaseModel):
    selected_files: List[str]
    statistics: Dict[str, Any]
    total_files: int

class CalculationResultCreate(CalculationResultBase):
    pass

class CalculationResultResponse(CalculationResultBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True
