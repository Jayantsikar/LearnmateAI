from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import (
    Chapter,
    ChapterChunk,
    ConceptPerformance,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    Student,
    get_db,
)
from app.schemas.phase1 import ReadingLevel
from app.schemas.phase2 import (
    QuizGenerateRequest,
    QuizGenerateResponse,
    QuizQuestionPublic,
    QuizResultItem,
    QuizSubmitRequest,
    QuizSubmitResponse,
)
from app.services.llm_provider import get_llm_provider
from app.translation.glossary import glossary_service

router = APIRouter(prefix="/api/quiz", tags=["quiz"])


@router.post("/generate", response_model=QuizGenerateResponse)
async def generate_quiz(
    payload: QuizGenerateRequest,
    db: AsyncSession = Depends(get_db),
):
    ch_res = await db.execute(select(Chapter).where(Chapter.id == payload.chapter_id))
    chapter = ch_res.scalar_one_or_none()
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")
    if chapter.status != "READY":
        raise HTTPException(status_code=409, detail=f"Chapter is {chapter.status}")

    chunks_res = await db.execute(
        select(ChapterChunk)
        .where(ChapterChunk.chapter_id == payload.chapter_id)
        .order_by(ChapterChunk.chunk_index)
    )
    chunks = list(chunks_res.scalars().all())
    if not chunks:
        raise HTTPException(status_code=422, detail="No text chunks available for quiz generation.")

    # Sample evenly across the chapter (up to 8 chunks) to cover multiple sections
    step = max(1, len(chunks) // 8)
    sampled = chunks[::step][:8]
    chunks_text = "\n\n".join(
        f"[Page {c.page_number} | {c.section_heading}]\n{c.content}" for c in sampled
    )
    matched_glossary = glossary_service.find_terms_in_text(chunks_text)

    llm_provider = get_llm_provider()
    generated = await llm_provider.generate_quiz(
        chunks_with_pages=chunks_text,
        num_questions=payload.num_questions,
        glossary_pairs=matched_glossary,
    )

    quiz = Quiz(chapter_id=payload.chapter_id)
    db.add(quiz)
    await db.flush()

    public_questions: list[QuizQuestionPublic] = []
    for q in generated.questions[: payload.num_questions]:
        qq = QuizQuestion(
            quiz_id=quiz.id,
            question_type="mcq",
            concept_tag=q.concept_tag,
            page_number=q.page_number,
            question_hi=q.question_hi,
            options_hi=q.options_hi,
            correct_option_index=q.correct_option_index,
        )
        db.add(qq)
        await db.flush()
        public_questions.append(
            QuizQuestionPublic(
                question_id=qq.id,
                concept_tag=qq.concept_tag,
                page_number=qq.page_number,
                question_hi=qq.question_hi,
                options_hi=qq.options_hi,
            )
        )

    await db.commit()
    return QuizGenerateResponse(
        quiz_id=quiz.id,
        chapter_id=payload.chapter_id,
        questions=public_questions,
    )


@router.post("/submit", response_model=QuizSubmitResponse)
async def submit_quiz(
    payload: QuizSubmitRequest,
    db: AsyncSession = Depends(get_db),
):
    quiz_res = await db.execute(select(Quiz).where(Quiz.id == payload.quiz_id))
    quiz = quiz_res.scalar_one_or_none()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")

    q_res = await db.execute(select(QuizQuestion).where(QuizQuestion.quiz_id == quiz.id))
    questions = {q.id: q for q in q_res.scalars().all()}
    if not questions:
        raise HTTPException(status_code=404, detail="Quiz questions not found")

    results: list[QuizResultItem] = []
    weak_concepts: list[str] = []
    correct_count = 0

    for ans in payload.answers:
        q = questions.get(ans.question_id)
        if not q:
            continue
        is_correct = ans.selected_index == q.correct_option_index
        if is_correct:
            correct_count += 1
        elif q.concept_tag not in weak_concepts:
            weak_concepts.append(q.concept_tag)

        results.append(
            QuizResultItem(
                question_id=q.id,
                is_correct=is_correct,
                selected_index=ans.selected_index,
                correct_option_index=q.correct_option_index,
                concept_tag=q.concept_tag,
                page_number=q.page_number,
            )
        )

        # Update concept_performance
        cp_res = await db.execute(
            select(ConceptPerformance).where(
                ConceptPerformance.student_id == payload.student_id,
                ConceptPerformance.chapter_id == quiz.chapter_id,
                ConceptPerformance.concept_tag == q.concept_tag,
            )
        )
        cp = cp_res.scalar_one_or_none()
        if not cp:
            cp = ConceptPerformance(
                student_id=payload.student_id,
                chapter_id=quiz.chapter_id,
                concept_tag=q.concept_tag,
                attempts_count=0,
                correct_count=0,
                mastery_percent=0.0,
            )
            db.add(cp)
        cp.attempts_count += 1
        if is_correct:
            cp.correct_count += 1
        cp.mastery_percent = round((cp.correct_count / cp.attempts_count) * 100.0, 1)

    total_count = max(1, len(results))
    score_percent = round((correct_count / total_count) * 100.0, 1)

    attempt = QuizAttempt(
        quiz_id=quiz.id,
        student_id=payload.student_id,
        chapter_id=quiz.chapter_id,
        score_percent=score_percent,
        answers_json=[a.model_dump() for a in payload.answers],
        weak_concepts_json=weak_concepts,
    )
    db.add(attempt)

    # Rule-based reading level adjustment
    recommended_level: ReadingLevel = "standard"
    st_res = await db.execute(select(Student).where(Student.id == payload.student_id))
    student = st_res.scalar_one_or_none()
    if student:
        if score_percent < 50.0:
            recommended_level = "simple"
        elif score_percent >= 80.0:
            recent_res = await db.execute(
                select(QuizAttempt)
                .where(QuizAttempt.student_id == payload.student_id)
                .order_by(QuizAttempt.created_at.desc())
                .limit(1)
            )
            prev_attempt = recent_res.scalar_one_or_none()
            if prev_attempt and prev_attempt.score_percent >= 80.0:
                recommended_level = "exam"
            else:
                recommended_level = "standard"
        else:
            recommended_level = student.reading_level  # type: ignore[assignment]
        student.reading_level = recommended_level

    await db.commit()
    await db.refresh(attempt)

    return QuizSubmitResponse(
        attempt_id=attempt.id,
        chapter_id=quiz.chapter_id,
        score_percent=score_percent,
        correct_count=correct_count,
        total_count=len(results),
        weak_concepts=weak_concepts,
        recommended_reading_level=recommended_level,
        results=results,
    )
