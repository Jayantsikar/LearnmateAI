import json
from pathlib import Path
from app.core.config import settings


class GlossaryService:
    def __init__(self, glossary_path: str | None = None) -> None:
        path = Path(glossary_path or settings.GLOSSARY_PATH)
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            self.terms: list[dict] = data.get("terms", [])
        else:
            self.terms = []

    def find_terms_in_text(self, text: str) -> list[dict]:
        lowered = text.lower()
        matched: list[dict] = []
        for term in self.terms:
            if term["en"].lower() in lowered:
                matched.append(term)
        return matched


glossary_service = GlossaryService()
