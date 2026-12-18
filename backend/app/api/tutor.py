from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import Chapter, TutorMessage, get_db
from app.rag.retriever import retrieve_relevant_chunks
from app.schemas.phase2 import (
    CitationItem,
    TutorAskRequest,
    TutorAskResponse,
    TutorHistoryItem,
)
from app.services.llm_provider import get_llm_provider
from app.translation.glossary import glossary_service

router = APIRouter(prefix="/api/tutor", tags=["tutor"])


@router.post("/ask", response_model=TutorAskResponse)
async def ask_tutor(
    payload: TutorAskRequest,
    db: AsyncSession = Depends(get_db),
):
    ch_res = await db.execute(select(Chapter).where(Chapter.id == payload.chapter_id))
    chapter = ch_res.scalar_one_or_none()
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")
    if chapter.status != "READY":
        raise HTTPException(status_code=409, detail=f"Chapter is {chapter.status}")

    # Log student question
    db.add(
        TutorMessage(
            student_id=payload.student_id,
            chapter_id=payload.chapter_id,
            role="student",
            message_text=payload.question.strip(),
            citations_json=[],
            answered=True,
        )
    )

    llm_provider = get_llm_provider()
    valid_chunks, section_headings = await retrieve_relevant_chunks(
        chapter_id=payload.chapter_id,
        query=payload.question.strip(),
        db=db,
        llm_provider=llm_provider,
    )

    # Deterministic insufficient-context gate
    if not valid_chunks:
        refusal_text = (
            "माफ़ कीजिए, यह जानकारी आपके अपलोड किए गए अध्याय में नहीं मिली। "
            "कृपया इसी अध्याय से जुड़ा कोई प्रश्न पूछें।"
        )
        db.add(
            TutorMessage(
                student_id=payload.student_id,
                chapter_id=payload.chapter_id,
                role="tutor",
                message_text=refusal_text,
                citations_json=[],
                answered=False,
            )
        )
        await db.commit()
        return TutorAskResponse(
            answered=False,
            answer_hi=refusal_text,
            citations=[],
            confidence=0.0,
            suggested_topics=section_headings,
        )

    context_block = "\n\n".join(
        f"[SOURCE chunk_id={c.chunk_id} page={c.page_number} section='{c.section_heading}']\n{c.content}"
        for c in valid_chunks
    )
    matched_glossary = glossary_service.find_terms_in_text(context_block)

    llm_result = await llm_provider.answer_grounded_question(
        question=payload.question.strip(),
        context_block=context_block,
        glossary_pairs=matched_glossary,
        reading_level=payload.reading_level,
    )

    chunk_map = {c.chunk_id: c for c in valid_chunks}
    verified_citations: list[CitationItem] = []
    for cid in llm_result.cited_chunk_ids:
        if cid in chunk_map:
            c = chunk_map[cid]
            verified_citations.append(
                CitationItem(
                    chunk_id=c.chunk_id,
                    page_number=c.page_number,
                    section_heading=c.section_heading,
                    passage=c.content[:320] + ("..." if len(c.content) > 320 else ""),
                )
            )

    # Anti-hallucination verification: if answered=True but no valid chunk cited, attach top chunk only if answered
    if llm_result.answered and not verified_citations:
        top = valid_chunks[0]
        verified_citations.append(
            CitationItem(
                chunk_id=top.chunk_id,
                page_number=top.page_number,
                section_heading=top.section_heading,
                passage=top.content[:320] + ("..." if len(top.content) > 320 else ""),
            )
        )

    confidence = round(max(c.score for c in valid_chunks), 2) if llm_result.answered else 0.0

    db.add(
        TutorMessage(
            student_id=payload.student_id,
            chapter_id=payload.chapter_id,
            role="tutor",
            message_text=llm_result.answer_hi,
            citations_json=[cit.model_dump() for cit in verified_citations],
            answered=llm_result.answered,
        )
    )
    await db.commit()

    return TutorAskResponse(
        answered=llm_result.answered,
        answer_hi=llm_result.answer_hi,
        citations=verified_citations if llm_result.answered else [],
        confidence=confidence,
        suggested_topics=section_headings if not llm_result.answered else [],
    )


@router.get("/history/{student_id}/{chapter_id}", response_model=list[TutorHistoryItem])
async def get_tutor_history(
    student_id: str,
    chapter_id: str,
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(TutorMessage)
        .where(
            TutorMessage.student_id == student_id,
            TutorMessage.chapter_id == chapter_id,
        )
        .order_by(TutorMessage.created_at)
    )
    msgs = res.scalars().all()
    return [
        TutorHistoryItem(
            id=m.id,
            role=m.role,
            message_text=m.message_text,
            citations=[CitationItem(**c) for c in (m.citations_json or [])],
            answered=m.answered,
            created_at=m.created_at,
        )
        for m in msgs
    ]
