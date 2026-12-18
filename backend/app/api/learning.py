from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import (
    Chapter,
    ChapterChunk,
    ConceptPerformance,
    QuizAttempt,
    Student,
    get_db,
)
from app.rag.retriever import retrieve_relevant_chunks
from app.schemas.phase2 import (
    ConceptMasteryItem,
    GeminiReteachOutput,
    RecentAttemptItem,
    ReteachRequest,
    StudentProgressResponse,
)
from app.services.llm_provider import get_llm_provider
from app.translation.glossary import glossary_service

router = APIRouter(tags=["adaptive-learning"])


@router.post("/api/learning/reteach", response_model=GeminiReteachOutput)
async def reteach_concept(
    payload: ReteachRequest,
    db: AsyncSession = Depends(get_db),
):
    ch_res = await db.execute(select(Chapter).where(Chapter.id == payload.chapter_id))
    chapter = ch_res.scalar_one_or_none()
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")

    llm_provider = get_llm_provider()
    valid_chunks, _ = await retrieve_relevant_chunks(
        chapter_id=payload.chapter_id,
        query=payload.concept_tag,
        db=db,
        llm_provider=llm_provider,
        top_k=3,
        threshold=0.40,
    )

    if not valid_chunks:
        c_res = await db.execute(
            select(ChapterChunk)
            .where(ChapterChunk.chapter_id == payload.chapter_id)
            .order_by(ChapterChunk.chunk_index)
            .limit(2)
        )
        fallback_chunks = list(c_res.scalars().all())
        if not fallback_chunks:
            raise HTTPException(status_code=422, detail="No chapter content available to re-teach.")
        source_passage = "\n".join(c.content for c in fallback_chunks)
        page_num = fallback_chunks[0].page_number
    else:
        source_passage = "\n\n".join(f"[Page {c.page_number}]\n{c.content}" for c in valid_chunks)
        page_num = valid_chunks[0].page_number

    matched_glossary = glossary_service.find_terms_in_text(source_passage)
    return await llm_provider.generate_reteach(
        concept_tag=payload.concept_tag,
        source_passage=source_passage,
        page_number=page_num,
        glossary_pairs=matched_glossary,
    )


@router.get("/api/progress/{student_id}", response_model=StudentProgressResponse)
async def get_student_progress(
    student_id: str,
    db: AsyncSession = Depends(get_db),
):
    st_res = await db.execute(select(Student).where(Student.id == student_id))
    student = st_res.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    ch_res = await db.execute(select(Chapter))
    chapters_map = {c.id: c.title for c in ch_res.scalars().all()}

    att_res = await db.execute(
        select(QuizAttempt)
        .where(QuizAttempt.student_id == student_id)
        .order_by(QuizAttempt.created_at.desc())
    )
    attempts = list(att_res.scalars().all())
    avg_score = round(sum(a.score_percent for a in attempts) / len(attempts), 1) if attempts else 0.0

    cp_res = await db.execute(
        select(ConceptPerformance)
        .where(ConceptPerformance.student_id == student_id)
        .order_by(ConceptPerformance.mastery_percent.asc())
    )
    weak_list = [
        ConceptMasteryItem(
            chapter_id=cp.chapter_id,
            chapter_title=chapters_map.get(cp.chapter_id, "NCERT Chapter"),
            concept_tag=cp.concept_tag,
            attempts_count=cp.attempts_count,
            correct_count=cp.correct_count,
            mastery_percent=cp.mastery_percent,
        )
        for cp in cp_res.scalars().all()
        if cp.mastery_percent < 75.0
    ]

    recent_list = [
        RecentAttemptItem(
            attempt_id=a.id,
            chapter_id=a.chapter_id,
            chapter_title=chapters_map.get(a.chapter_id, "NCERT Chapter"),
            score_percent=a.score_percent,
            weak_concepts=a.weak_concepts_json or [],
            created_at=a.created_at,
        )
        for a in attempts[:10]
    ]

    return StudentProgressResponse(
        student_id=student.id,
        display_name=student.display_name,
        grade=student.grade,
        reading_level=student.reading_level,  # type: ignore[arg-type]
        chapters_count=len(chapters_map),
        average_quiz_score=avg_score,
        weak_concepts=weak_list,
        recent_attempts=recent_list,
    )
