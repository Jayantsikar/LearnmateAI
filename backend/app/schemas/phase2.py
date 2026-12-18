from datetime import datetime
from pydantic import BaseModel, Field, field_validator
from app.schemas.phase1 import ReadingLevel


class CitationItem(BaseModel):
    chunk_id: str
    page_number: int
    section_heading: str
    passage: str


class TutorAskRequest(BaseModel):
    student_id: str
    chapter_id: str
    question: str = Field(..., min_length=2, max_length=1000)
    reading_level: ReadingLevel = "standard"


class TutorAskResponse(BaseModel):
    answered: bool
    answer_hi: str
    citations: list[CitationItem] = []
    confidence: float = 0.0
    suggested_topics: list[str] = []


class TutorHistoryItem(BaseModel):
    id: str
    role: str
    message_text: str
    citations: list[CitationItem] = []
    answered: bool = True
    created_at: datetime


class GeminiTutorOutput(BaseModel):
    answered: bool
    answer_hi: str
    cited_chunk_ids: list[str] = []


class QuizGenerateRequest(BaseModel):
    chapter_id: str
    student_id: str
    num_questions: int = Field(5, ge=3, le=10)


class QuizQuestionPublic(BaseModel):
    question_id: str
    concept_tag: str
    page_number: int
    question_hi: str
    options_hi: list[str]


class QuizGenerateResponse(BaseModel):
    quiz_id: str
    chapter_id: str
    questions: list[QuizQuestionPublic]


class GeminiQuizQuestionItem(BaseModel):
    concept_tag: str
    page_number: int
    question_hi: str
    options_hi: list[str]
    correct_option_index: int

    @field_validator("options_hi")
    @classmethod
    def check_four_options(cls, v: list[str]) -> list[str]:
        if len(v) < 4:
            raise ValueError("Quiz question must have 4 options")
        return v[:4]

    @field_validator("correct_option_index")
    @classmethod
    def check_valid_index(cls, v: int) -> int:
        return max(0, min(3, v))


class GeminiQuizOutput(BaseModel):
    questions: list[GeminiQuizQuestionItem]


class QuizAnswerSubmission(BaseModel):
    question_id: str
    selected_index: int = Field(..., ge=0, le=3)


class QuizSubmitRequest(BaseModel):
    quiz_id: str
    student_id: str
    answers: list[QuizAnswerSubmission]


class QuizResultItem(BaseModel):
    question_id: str
    is_correct: bool
    selected_index: int
    correct_option_index: int
    concept_tag: str
    page_number: int


class QuizSubmitResponse(BaseModel):
    attempt_id: str
    chapter_id: str
    score_percent: float
    correct_count: int
    total_count: int
    weak_concepts: list[str]
    recommended_reading_level: ReadingLevel
    results: list[QuizResultItem]


class ReteachRequest(BaseModel):
    student_id: str
    chapter_id: str
    concept_tag: str
    target_level: ReadingLevel = "simple"


class FollowUpQuestion(BaseModel):
    question_hi: str
    expected_answer_hi: str


class GeminiReteachOutput(BaseModel):
    concept_tag: str
    simple_explanation_hi: str
    local_example_hi: str
    follow_up_question: FollowUpQuestion
    source_page: int


class ConceptMasteryItem(BaseModel):
    chapter_id: str
    chapter_title: str
    concept_tag: str
    attempts_count: int
    correct_count: int
    mastery_percent: float


class RecentAttemptItem(BaseModel):
    attempt_id: str
    chapter_id: str
    chapter_title: str
    score_percent: float
    weak_concepts: list[str]
    created_at: datetime


class StudentProgressResponse(BaseModel):
    student_id: str
    display_name: str
    grade: int
    reading_level: ReadingLevel
    chapters_count: int
    average_quiz_score: float
    weak_concepts: list[ConceptMasteryItem]
    recent_attempts: list[RecentAttemptItem]
