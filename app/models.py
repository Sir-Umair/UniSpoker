from typing import List, Optional
from pydantic import BaseModel, Field


class StudentProfile(BaseModel):
    """Full student record for creation."""
    id: Optional[str] = Field(None, alias="_id")
    name: str
    email: str
    gpa: float
    major_interest: str
    sat_score: Optional[int] = None
    preferred_universities: List[str] = []


class StudentUpdate(BaseModel):
    """Partial update — only fields provided will be changed."""
    name: Optional[str] = None
    email: Optional[str] = None
    gpa: Optional[float] = None
    major_interest: Optional[str] = None
    sat_score: Optional[int] = None
    preferred_universities: Optional[List[str]] = None


class UniversityData(BaseModel):
    """University record stored in MongoDB with vector embedding."""
    id: Optional[str] = Field(None, alias="_id")
    name: str
    location: str
    admission_requirements: dict
    fees: str
    source_url: str
    vector: Optional[List[float]] = None


class UserQuery(BaseModel):
    """Incoming agent query."""
    query: str = Field(..., examples=["What are the admission requirements?"])
    student_id: Optional[str] = Field(None, examples=["60d5ec49f1b2c8b1f8e4e1a1"])
    target_university: Optional[str] = Field(None, examples=["Harvard University"])


class ScrapeRequest(BaseModel):
    """Request to scrape and store a university into the RAG."""
    university_name: str = Field(..., examples=["Stanford University"])
