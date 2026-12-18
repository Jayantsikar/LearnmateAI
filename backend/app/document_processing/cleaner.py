import re


NOISE_PATTERNS = [
    r"(?im)^rationalised\s+20\d{2}-\d{2}.*$",
    r"(?im)^science\s*$",
    r"(?im)^life\s+processes\s*$",
    r"(?m)^\s*\d{1,3}\s*$",  # standalone page numbers
]


def clean_extracted_text(raw_text: str) -> str:
    """Remove NCERT headers/footers, fix hyphenated line breaks, and normalize whitespace."""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")

    for pattern in NOISE_PATTERNS:
        text = re.sub(pattern, "", text)

    # Fix hyphenated words split across lines (e.g., "photo-\nsynthesis" -> "photosynthesis")
    text = re.sub(r"(\w+)-\n(\w+)", r"\1\2", text)

    # Collapse excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


SECTION_HEADING_RE = re.compile(r"^(\d+(?:\.\d+)*\s+[A-Z][^\n]{2,80})$", re.MULTILINE)


def split_into_sections(pages: list[tuple[int, str]]) -> list[dict]:
    """
    Group cleaned pages into logical NCERT sections while preserving page ranges.
    Returns list of {section_heading, page_start, page_end, text}.
    """
    sections: list[dict] = []
    current_heading = "Chapter Overview"
    current_pages: list[int] = []
    current_lines: list[str] = []

    for page_num, text in pages:
        lines = text.split("\n")
        for line in lines:
            stripped = line.strip()
            if SECTION_HEADING_RE.match(stripped):
                if current_lines and "\n".join(current_lines).strip():
                    sections.append(
                        {
                            "section_heading": current_heading,
                            "page_start": min(current_pages) if current_pages else page_num,
                            "page_end": max(current_pages) if current_pages else page_num,
                            "text": "\n".join(current_lines).strip(),
                        }
                    )
                current_heading = stripped
                current_lines = []
                current_pages = [page_num]
            else:
                current_lines.append(line)
                if page_num not in current_pages:
                    current_pages.append(page_num)

    if current_lines and "\n".join(current_lines).strip():
        sections.append(
            {
                "section_heading": current_heading,
                "page_start": min(current_pages) if current_pages else 1,
                "page_end": max(current_pages) if current_pages else 1,
                "text": "\n".join(current_lines).strip(),
            }
        )

    return sections
