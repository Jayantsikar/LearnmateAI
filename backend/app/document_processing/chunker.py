from dataclasses import dataclass
from app.document_processing.cleaner import SECTION_HEADING_RE


@dataclass
class TextChunk:
    page_number: int
    section_heading: str
    chunk_index: int
    content: str
    token_count: int


def approx_token_count(text: str) -> int:
    return max(1, int(len(text.split()) * 1.3))


def chunk_pages(
    pages: list[tuple[int, str]],
    target_tokens: int = 400,
    overlap_tokens: int = 60,
) -> list[TextChunk]:
    """
    Split cleaned pages into ~400-token chunks with 60-token overlap while preserving
    each chunk's primary page_number and most recent section_heading.
    """
    chunks: list[TextChunk] = []
    current_heading = "Chapter Overview"
    chunk_idx = 0

    for page_num, text in pages:
        words = text.split()
        if not words:
            continue

        # Update heading if a numbered section heading appears on this page
        matches = SECTION_HEADING_RE.findall(text)
        if matches:
            current_heading = matches[0].strip()

        max_words = max(50, int(target_tokens / 1.3))
        overlap_words = max(10, int(overlap_tokens / 1.3))

        start = 0
        while start < len(words):
            end = min(len(words), start + max_words)
            chunk_text = " ".join(words[start:end]).strip()
            if chunk_text:
                chunks.append(
                    TextChunk(
                        page_number=page_num,
                        section_heading=current_heading,
                        chunk_index=chunk_idx,
                        content=chunk_text,
                        token_count=approx_token_count(chunk_text),
                    )
                )
                chunk_idx += 1
            if end >= len(words):
                break
            start = max(0, end - overlap_words)

    return chunks
