from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


ReadingLevel = Literal["simple", "standard", "exam"]


class StudentSessionRequest(BaseModel):
    display_name: str = Field(..., min_length=1, max_length=50)
    grade: Literal[9, 10] = 10
    reading_level: ReadingLevel = "standard"


class StudentSessionResponse(BaseModel):
    student_id: str
    display_name: str
    grade: int
    reading_level: ReadingLevel


class StudentUpdatePreferences(BaseModel):
    reading_level: ReadingLevel


class ChapterUploadResponse(BaseModel):
    chapter_id: str
    title: str
    status: str
    already_processed: bool = False


class ChapterSummaryItem(BaseModel):
    chapter_id: str
    title: str
    subject: str
    grade: int
    page_count: int
    status: str
    created_at: datetime


class ChapterStatusResponse(BaseModel):
    chapter_id: str
    status: str
    stage: str
    progress_percent: int
    page_count: int
    error_message: str | None = None


class KeyTermItem(BaseModel):
    en: str
    hi: str
    definition_hi: str = ""


class SimplifiedSectionItem(BaseModel):
    section_id: str
    section_heading: str
    page_range: str
    simplified_hi: str
    key_terms: list[KeyTermItem] = []


class SimplifiedContentResponse(BaseModel):
    chapter_id: str
    title: str
    reading_level: ReadingLevel
    sections: list[SimplifiedSectionItem]


class GeminiSimplificationOutput(BaseModel):
    """Structured schema enforced on Gemini's JSON response."""
    section_title_hi: str
    simplified_hi: str
    key_terms: list[KeyTermItem] = []
