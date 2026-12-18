import hashlib
from pathlib import Path
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.document_processing.chunker import chunk_pages
from app.document_processing.cleaner import clean_extracted_text, split_into_sections
from app.document_processing.pdf_extractor import extract_document_pages
from app.models.database import (
    AsyncSessionLocal,
    Chapter,
    ChapterChunk,
    ChapterPage,
    SimplifiedContent,
    get_db,
)
from app.schemas.phase1 import (
    ChapterStatusResponse,
    ChapterSummaryItem,
    ChapterUploadResponse,
    ReadingLevel,
    SimplifiedContentResponse,
    SimplifiedSectionItem,
)
from app.services.llm_provider import get_llm_provider
from app.rag.retriever import ensure_chapter_embeddings
from app.translation.simplifier import simplify_chapter_sections

router = APIRouter(prefix="/api/chapters", tags=["chapters"])

ALLOWED_MIME_TYPES = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
}


async def process_chapter_pipeline(chapter_id: str, file_path: Path, mime_type: str) -> None:
    """Background pipeline: Extract -> Clean -> Chunk -> Simplify in Hindi."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Chapter).where(Chapter.id == chapter_id))
        chapter = result.scalar_one_or_none()
        if not chapter:
            return

        try:
            llm_provider = get_llm_provider()

            # Stage 1: Extract pages (PyMuPDF + Gemini Vision fallback)
            chapter.stage = "EXTRACTING"
            chapter.progress_percent = 20
            await db.commit()

            extracted_pages = await extract_document_pages(file_path, mime_type, llm_provider)
            if not extracted_pages:
                raise ValueError("No readable pages found in uploaded document.")

            cleaned_page_tuples: list[tuple[int, str]] = []
            for ep in extracted_pages:
                clean_txt = clean_extracted_text(ep.raw_text)
                cleaned_page_tuples.append((ep.page_number, clean_txt))
                db.add(
                    ChapterPage(
                        chapter_id=chapter.id,
                        page_number=ep.page_number,
                        extraction_method=ep.extraction_method,
                        raw_text=ep.raw_text,
                        clean_text=clean_txt,
                        ocr_confidence=ep.ocr_confidence,
                    )
                )

            chapter.page_count = len(extracted_pages)
            chapter.stage = "CHUNKING"
            chapter.progress_percent = 50
            await db.commit()

            # Stage 2: Chunk pages with page_number metadata
            chunks = chunk_pages(cleaned_page_tuples)
            for ch in chunks:
                db.add(
                    ChapterChunk(
                        chapter_id=chapter.id,
                        page_number=ch.page_number,
                        section_heading=ch.section_heading,
                        chunk_index=ch.chunk_index,
                        content=ch.content,
                        token_count=ch.token_count,
                    )
                )
            await db.commit()

            # Stage 2b: Generate RAG embeddings for chunks
            await ensure_chapter_embeddings(chapter.id, db, llm_provider)

            chapter.stage = "SIMPLIFYING"
            chapter.progress_percent = 75
            await db.commit()

            # Stage 3: Simplify sections into Hindi ("standard" level by default)
            sections = split_into_sections(cleaned_page_tuples)
            simplified_sections = await simplify_chapter_sections(
                sections=sections,
                reading_level="standard",
                llm_provider=llm_provider,
            )

            db.add(
                SimplifiedContent(
                    chapter_id=chapter.id,
                    reading_level="standard",
                    sections_json=simplified_sections,
                )
            )

            chapter.status = "READY"
            chapter.stage = "READY"
            chapter.progress_percent = 100
            await db.commit()

        except Exception as exc:
            chapter.status = "FAILED"
            chapter.stage = "FAILED"
            chapter.error_message = str(exc)
            await db.commit()


@router.post("/upload", response_model=ChapterUploadResponse)
async def upload_chapter(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form("NCERT Science Chapter"),
    grade: int = Form(10),
    subject: str = Form("Science"),
    student_id: str | None = Form(None),
    db: AsyncSession = Depends(get_db),
):
    content_type = file.content_type or ""
    if content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type '{content_type}'. Upload a PDF, JPG, or PNG.",
        )

    file_bytes = await file.read()
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds {settings.MAX_UPLOAD_MB} MB limit.",
        )

    if not file_bytes:
        raise HTTPException(status_code=422, detail="Uploaded file is empty.")

    file_hash = hashlib.sha256(file_bytes).hexdigest()

    # Deduplication check: avoid re-processing identical chapter
    existing_res = await db.execute(select(Chapter).where(Chapter.file_hash == file_hash))
    existing = existing_res.scalar_one_or_none()
    if existing and existing.status == "READY":
        return ChapterUploadResponse(
            chapter_id=existing.id,
            title=existing.title,
            status=existing.status,
            already_processed=True,
        )
    if existing and existing.status == "PROCESSING":
        return ChapterUploadResponse(
            chapter_id=existing.id,
            title=existing.title,
            status=existing.status,
            already_processed=False,
        )

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    ext = ALLOWED_MIME_TYPES[content_type]
    dest_path = upload_dir / f"{file_hash}{ext}"
    dest_path.write_bytes(file_bytes)

    if existing and existing.status == "FAILED":
        # Re-run failed chapter
        existing.status = "PROCESSING"
        existing.stage = "UPLOADED"
        existing.progress_percent = 5
        existing.error_message = None
        await db.commit()
        chapter = existing
    else:
        chapter = Chapter(
            uploaded_by=student_id,
            title=title.strip() or "NCERT Science Chapter",
            subject=subject.strip() or "Science",
            grade=grade if grade in (9, 10) else 10,
            file_hash=file_hash,
            storage_path=str(dest_path),
            status="PROCESSING",
            stage="UPLOADED",
            progress_percent=5,
        )
        db.add(chapter)
        await db.commit()
        await db.refresh(chapter)

    background_tasks.add_task(process_chapter_pipeline, chapter.id, dest_path, content_type)

    return ChapterUploadResponse(
        chapter_id=chapter.id,
        title=chapter.title,
        status=chapter.status,
        already_processed=False,
    )


@router.get("", response_model=list[ChapterSummaryItem])
async def list_chapters(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Chapter).order_by(Chapter.created_at.desc()))
    chapters = result.scalars().all()
    return [
        ChapterSummaryItem(
            chapter_id=c.id,
            title=c.title,
            subject=c.subject,
            grade=c.grade,
            page_count=c.page_count,
            status=c.status,
            created_at=c.created_at,
        )
        for c in chapters
    ]


@router.get("/{chapter_id}/processing-status", response_model=ChapterStatusResponse)
async def get_processing_status(chapter_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Chapter).where(Chapter.id == chapter_id))
    chapter = result.scalar_one_or_none()
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")
    return ChapterStatusResponse(
        chapter_id=chapter.id,
        status=chapter.status,
        stage=chapter.stage,
        progress_percent=chapter.progress_percent,
        page_count=chapter.page_count,
        error_message=chapter.error_message,
    )


@router.get("/{chapter_id}/simplified-content", response_model=SimplifiedContentResponse)
async def get_simplified_content(
    chapter_id: str,
    level: ReadingLevel = Query("standard"),
    db: AsyncSession = Depends(get_db),
):
    ch_res = await db.execute(select(Chapter).where(Chapter.id == chapter_id))
    chapter = ch_res.scalar_one_or_none()
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")
    if chapter.status != "READY":
        raise HTTPException(status_code=409, detail=f"Chapter is currently {chapter.status}")

    sc_res = await db.execute(
        select(SimplifiedContent).where(
            SimplifiedContent.chapter_id == chapter_id,
            SimplifiedContent.reading_level == level,
        )
    )
    simplified = sc_res.scalar_one_or_none()

    # On-demand generation if student switches reading_level to "simple" or "exam"
    if not simplified:
        pages_res = await db.execute(
            select(ChapterPage)
            .where(ChapterPage.chapter_id == chapter_id)
            .order_by(ChapterPage.page_number)
        )
        pages = [(p.page_number, p.clean_text) for p in pages_res.scalars().all()]
        sections = split_into_sections(pages)
        llm_provider = get_llm_provider()
        generated = await simplify_chapter_sections(
            sections=sections,
            reading_level=level,
            llm_provider=llm_provider,
        )
        simplified = SimplifiedContent(
            chapter_id=chapter_id,
            reading_level=level,
            sections_json=generated,
        )
        db.add(simplified)
        await db.commit()
        await db.refresh(simplified)

    return SimplifiedContentResponse(
        chapter_id=chapter.id,
        title=chapter.title,
        reading_level=level,
        sections=[SimplifiedSectionItem(**s) for s in simplified.sections_json],
    )


@router.get("/{chapter_id}/offline-bundle")
async def get_offline_bundle(
    chapter_id: str,
    level: ReadingLevel = Query("standard"),
    db: AsyncSession = Depends(get_db),
):
    """Return simplified chapter content + pre-generated section audio URLs for offline PWA caching."""
    from app.speech.tts_service import synthesize_hindi_speech

    content = await get_simplified_content(chapter_id=chapter_id, level=level, db=db)
    audio_urls: dict[str, str] = {}
    for sec in content.sections:
        try:
            filename, _, _ = await synthesize_hindi_speech(sec.simplified_hi)
            audio_urls[sec.section_id] = f"/api/audio/files/{filename}"
        except Exception:
            pass

    return {
        "chapter_id": content.chapter_id,
        "title": content.title,
        "reading_level": content.reading_level,
        "sections": [s.model_dump() for s in content.sections],
        "audio_urls": audio_urls,
    }
