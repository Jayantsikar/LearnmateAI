import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app.document_processing.cleaner import clean_extracted_text, split_into_sections
from app.document_processing.chunker import chunk_pages
from app.translation.glossary import GlossaryService
from main import app


def test_cleaner_and_section_splitting():
    raw = "Rationalised 2023-24\n6.2 Nutrition\nPlants perform photo-\nsynthesis using chlorophyll.\n95"
    cleaned = clean_extracted_text(raw)
    assert "Rationalised" not in cleaned
    assert "photosynthesis" in cleaned

    sections = split_into_sections([(95, cleaned)])
    assert len(sections) == 1
    assert sections[0]["section_heading"] == "6.2 Nutrition"
    assert sections[0]["page_start"] == 95


def test_chunker_preserves_page_numbers():
    pages = [
        (95, "6.2 Nutrition " + " ".join(["word"] * 120)),
        (96, "6.2.1 Autotrophic Nutrition " + " ".join(["leaf"] * 120)),
    ]
    chunks = chunk_pages(pages, target_tokens=100, overlap_tokens=20)
    assert len(chunks) >= 2
    assert chunks[0].page_number == 95
    assert any(c.page_number == 96 for c in chunks)


def test_glossary_matching():
    gs = GlossaryService()
    matched = gs.find_terms_in_text("Stomata and photosynthesis are vital in autotrophic nutrition.")
    en_terms = {t["en"] for t in matched}
    assert "stomata" in en_terms
    assert "photosynthesis" in en_terms
    assert "autotrophic nutrition" in en_terms


def test_health_and_student_session():
    with TestClient(app) as client:
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json()["status"] == "ok"

        s_res = client.post(
            "/api/students/session",
            json={"display_name": "Aarav", "grade": 10, "reading_level": "standard"},
        )
        assert s_res.status_code == 200
        data = s_res.json()
        assert data["display_name"] == "Aarav"
        assert data["grade"] == 10
        assert "student_id" in data
