from app.services.llm_provider import LLMProvider
from app.translation.glossary import glossary_service
from app.schemas.phase1 import SimplifiedSectionItem, KeyTermItem


async def simplify_chapter_sections(
    sections: list[dict],
    reading_level: str,
    llm_provider: LLMProvider,
) -> list[dict]:
    """
    Simplify each extracted NCERT section into Hindi while enforcing glossary terms.
    Returns serializable list of SimplifiedSectionItem dicts.
    """
    simplified_sections: list[dict] = []

    for idx, sec in enumerate(sections):
        page_range = (
            f"{sec['page_start']}"
            if sec["page_start"] == sec["page_end"]
            else f"{sec['page_start']}-{sec['page_end']}"
        )
        matched_glossary = glossary_service.find_terms_in_text(sec["text"])

        # Keep section text within safe prompt bounds if a section is huge
        english_excerpt = sec["text"][:12000]

        result = await llm_provider.simplify_section_to_hindi(
            section_heading=sec["section_heading"],
            page_range=page_range,
            english_text=english_excerpt,
            glossary_pairs=matched_glossary,
            reading_level=reading_level,
        )

        # Merge matched glossary definitions with LLM-extracted key terms
        merged_terms = {t.en.lower(): t for t in result.key_terms}
        for g in matched_glossary:
            key = g["en"].lower()
            if key not in merged_terms:
                merged_terms[key] = KeyTermItem(
                    en=g["en"],
                    hi=g["hi"],
                    definition_hi=g.get("definition_hi", ""),
                )

        item = SimplifiedSectionItem(
            section_id=f"sec-{idx + 1}",
            section_heading=result.section_title_hi or sec["section_heading"],
            page_range=page_range,
            simplified_hi=result.simplified_hi,
            key_terms=list(merged_terms.values()),
        )
        simplified_sections.append(item.model_dump())

    return simplified_sections
