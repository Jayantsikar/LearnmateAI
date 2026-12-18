import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    String,
    Integer,
    SmallInteger,
    Float,
    Text,
    DateTime,
    ForeignKey,
    JSON,
    UniqueConstraint,
)
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.core.config import settings


engine = create_async_engine(settings.DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


class Base(DeclarativeBase):
    pass


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class Student(Base):
    __tablename__ = "students"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    display_name: Mapped[str] = mapped_column(String(50), nullable=False)
    grade: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=10)
    reading_level: Mapped[str] = mapped_column(String(16), nullable=False, default="standard")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Chapter(Base):
    __tablename__ = "chapters"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    uploaded_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("students.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    subject: Mapped[str] = mapped_column(String(50), nullable=False, default="Science")
    grade: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=10)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="PROCESSING")
    stage: Mapped[str] = mapped_column(String(30), nullable=False, default="UPLOADED")
    progress_percent: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    pages: Mapped[list["ChapterPage"]] = relationship(back_populates="chapter", cascade="all, delete-orphan")
    chunks: Mapped[list["ChapterChunk"]] = relationship(back_populates="chapter", cascade="all, delete-orphan")
    simplified_contents: Mapped[list["SimplifiedContent"]] = relationship(
        back_populates="chapter", cascade="all, delete-orphan"
    )


class ChapterPage(Base):
    __tablename__ = "chapter_pages"
    __table_args__ = (UniqueConstraint("chapter_id", "page_number", name="uq_chapter_page"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    chapter_id: Mapped[str] = mapped_column(String(36), ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False)
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    extraction_method: Mapped[str] = mapped_column(String(20), nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    clean_text: Mapped[str] = mapped_column(Text, nullable=False)
    ocr_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)

    chapter: Mapped["Chapter"] = relationship(back_populates="pages")


class ChapterChunk(Base):
    __tablename__ = "chapter_chunks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    chapter_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    section_heading: Mapped[str] = mapped_column(String(200), nullable=False, default="General")
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, nullable=False)
    embedding_json: Mapped[list | None] = mapped_column(JSON, nullable=True)

    chapter: Mapped["Chapter"] = relationship(back_populates="chunks")


class SimplifiedContent(Base):
    __tablename__ = "simplified_contents"
    __table_args__ = (UniqueConstraint("chapter_id", "reading_level", name="uq_chapter_level"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    chapter_id: Mapped[str] = mapped_column(String(36), ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False)
    reading_level: Mapped[str] = mapped_column(String(16), nullable=False, default="standard")
    sections_json: Mapped[list] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    chapter: Mapped["Chapter"] = relationship(back_populates="simplified_contents")


class TutorMessage(Base):
    __tablename__ = "tutor_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    student_id: Mapped[str] = mapped_column(String(36), ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    chapter_id: Mapped[str] = mapped_column(String(36), ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(10), nullable=False)  # "student" | "tutor"
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    citations_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    answered: Mapped[bool] = mapped_column(nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Quiz(Base):
    __tablename__ = "quizzes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    chapter_id: Mapped[str] = mapped_column(String(36), ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    questions: Mapped[list["QuizQuestion"]] = relationship(back_populates="quiz", cascade="all, delete-orphan")


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    quiz_id: Mapped[str] = mapped_column(String(36), ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False)
    question_type: Mapped[str] = mapped_column(String(20), nullable=False, default="mcq")
    concept_tag: Mapped[str] = mapped_column(String(120), nullable=False)
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    question_hi: Mapped[str] = mapped_column(Text, nullable=False)
    options_hi: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    correct_option_index: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)

    quiz: Mapped["Quiz"] = relationship(back_populates="questions")


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    quiz_id: Mapped[str] = mapped_column(String(36), ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False)
    student_id: Mapped[str] = mapped_column(String(36), ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    chapter_id: Mapped[str] = mapped_column(String(36), ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False)
    score_percent: Mapped[float] = mapped_column(Float, nullable=False)
    answers_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    weak_concepts_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class ConceptPerformance(Base):
    __tablename__ = "concept_performance"
    __table_args__ = (UniqueConstraint("student_id", "chapter_id", "concept_tag", name="uq_student_concept"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    student_id: Mapped[str] = mapped_column(String(36), ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    chapter_id: Mapped[str] = mapped_column(String(36), ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False)
    concept_tag: Mapped[str] = mapped_column(String(120), nullable=False)
    attempts_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    correct_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    mastery_percent: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    last_practiced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Safe lightweight migration for existing Phase 1 SQLite DBs
        res = await conn.exec_driver_sql("PRAGMA table_info(chapter_chunks)")
        cols = {row[1] for row in res.fetchall()}
        if "embedding_json" not in cols:
            await conn.exec_driver_sql("ALTER TABLE chapter_chunks ADD COLUMN embedding_json JSON")


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
