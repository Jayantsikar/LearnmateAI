from dataclasses import dataclass
import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.database import ChapterChunk
from app.services.llm_provider import LLMProvider


@dataclass
class RetrievedChunk:
    chunk_id: str
    page_number: int
    section_heading: str
    content: str
    score: float


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return float(np.dot(a, b) / denom)


async def ensure_chapter_embeddings(
    chapter_id: str,
    db: AsyncSession,
    llm_provider: LLMProvider,
) -> list[ChapterChunk]:
    """Ensure all chunks for a chapter have embeddings (lazy-indexes Phase 1 chapters too)."""
    res = await db.execute(
        select(ChapterChunk)
        .where(ChapterChunk.chapter_id == chapter_id)
        .order_by(ChapterChunk.chunk_index)
    )
    chunks = list(res.scalars().all())
    missing = [c for c in chunks if not c.embedding_json]
    if missing:
        vectors = await llm_provider.embed_texts([c.content for c in missing])
        for chunk, vec in zip(missing, vectors):
            chunk.embedding_json = vec
        await db.commit()
    return chunks


async def retrieve_relevant_chunks(
    chapter_id: str,
    query: str,
    db: AsyncSession,
    llm_provider: LLMProvider,
    top_k: int | None = None,
    threshold: float | None = None,
) -> tuple[list[RetrievedChunk], list[str]]:
    """
    Retrieve top-k chunks for `chapter_id` above `threshold`.
    Returns (valid_chunks, available_section_headings).
    """
    k = top_k or settings.RAG_TOP_K
    min_score = threshold if threshold is not None else settings.RAG_SIMILARITY_THRESHOLD

    chunks = await ensure_chapter_embeddings(chapter_id, db, llm_provider)
    if not chunks:
        return [], []

    section_headings = list(dict.fromkeys(c.section_heading for c in chunks if c.section_heading))[:5]
    query_vec = np.array((await llm_provider.embed_texts([query]))[0], dtype=np.float32)

    scored: list[RetrievedChunk] = []
    for c in chunks:
        if not c.embedding_json:
            continue
        c_vec = np.array(c.embedding_json, dtype=np.float32)
        score = cosine_similarity(query_vec, c_vec)
        scored.append(
            RetrievedChunk(
                chunk_id=c.id,
                page_number=c.page_number,
                section_heading=c.section_heading,
                content=c.content,
                score=score,
            )
        )

    scored.sort(key=lambda x: x.score, reverse=True)
    top_candidates = scored[:k]
    valid = [c for c in top_candidates if c.score >= min_score]
    return valid, section_headings
