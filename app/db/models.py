from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, JSON, BigInteger
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class File(Base):
    __tablename__ = "files"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, unique=True, index=True)
    path = Column(String(500), nullable=False)
    downloaded_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    size = Column(BigInteger, nullable=True)
    
    def __repr__(self):
        return f"<File(id={self.id}, name='{self.name}')>"


class CalculationResult(Base):
    __tablename__ = "calculation_results"
    
    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    selected_files = Column(JSON, nullable=False)
    statistics = Column(JSON, nullable=False)
    total_files = Column(Integer, nullable=False)
    
    def __repr__(self):
        return f"<CalculationResult(id={self.id}, total_files={self.total_files})>"
