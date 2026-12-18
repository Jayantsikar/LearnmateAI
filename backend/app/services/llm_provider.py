from abc import ABC, abstractmethod
import asyncio
import json
from google import genai
from google.genai import types
from google.genai.errors import APIError

from app.core.config import settings
from app.schemas.phase1 import GeminiSimplificationOutput
from app.schemas.phase2 import GeminiQuizOutput, GeminiReteachOutput, GeminiTutorOutput


class LLMProvider(ABC):
    @abstractmethod
    async def extract_text_from_image(self, image_bytes: bytes, mime_type: str) -> str:
        """Extract clean English textbook text from a scanned page or photo."""

    @abstractmethod
    async def transcribe_audio(self, audio_bytes: bytes, mime_type: str) -> str:
        """Transcribe Hindi/Hinglish student voice question into text."""

    @abstractmethod
    async def simplify_section_to_hindi(
        self,
        section_heading: str,
        page_range: str,
        english_text: str,
        glossary_pairs: list[dict],
        reading_level: str,
    ) -> GeminiSimplificationOutput:
        """Rewrite an English NCERT section into plain Hindi with bracketed English terms."""

    @abstractmethod
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate embedding vectors for a list of strings."""

    @abstractmethod
    async def answer_grounded_question(
        self,
        question: str,
        context_block: str,
        glossary_pairs: list[dict],
        reading_level: str,
    ) -> GeminiTutorOutput:
        """Answer a student question strictly from retrieved chapter chunks."""

    @abstractmethod
    async def generate_quiz(
        self,
        chunks_with_pages: str,
        num_questions: int,
        glossary_pairs: list[dict],
    ) -> GeminiQuizOutput:
        """Generate concept-tagged MCQs from chapter chunks."""

    @abstractmethod
    async def generate_reteach(
        self,
        concept_tag: str,
        source_passage: str,
        page_number: int,
        glossary_pairs: list[dict],
    ) -> GeminiReteachOutput:
        """Re-teach a missed concept in simple Hindi with a local Indian example."""


class GeminiLLMProvider(LLMProvider):
    def __init__(self) -> None:
        if not settings.GEMINI_API_KEY:
            raise RuntimeError(
                "GEMINI_API_KEY is missing. Add it to .env (get a free key at https://aistudio.google.com/)."
            )
        self.client = genai.Client(api_key=settings.GEMINI_API_KEY)
        self.model = settings.GEMINI_MODEL
        self.fallback_models = [
            m for m in [self.model, "gemini-2.5-flash-lite"] if m
        ]

    async def _generate_with_retry(self, contents, config=None):
        last_err: Exception | None = None
        for model_name in self.fallback_models:
            for attempt in range(3):
                try:
                    return await self.client.aio.models.generate_content(
                        model=model_name,
                        contents=contents,
                        config=config,
                    )
                except APIError as err:
                    last_err = err
                    msg = str(err).upper()
                    is_transient = "503" in msg or "429" in msg or "UNAVAILABLE" in msg or "RESOURCE_EXHAUSTED" in msg
                    if is_transient and attempt < 2:
                        await asyncio.sleep(2 ** (attempt + 1))
                        continue
                    # If 503/404 persists on primary model, try next fallback model
                    if "503" in msg or "404" in msg or "UNAVAILABLE" in msg or "NOT_FOUND" in msg:
                        break
                    raise
        raise last_err or RuntimeError("Gemini generation failed after retries.")

    async def extract_text_from_image(self, image_bytes: bytes, mime_type: str) -> str:
        prompt = (
            "You are an accurate OCR engine for NCERT Science textbook pages. "
            "Transcribe ALL readable English text from this textbook page image faithfully. "
            "Preserve section headings (e.g., '6.2 Nutrition') and paragraph breaks. "
            "Do not translate, summarize, or add commentary. Output only the transcribed text."
        )
        response = await self._generate_with_retry(
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                prompt,
            ],
        )
        return (response.text or "").strip()

    async def transcribe_audio(self, audio_bytes: bytes, mime_type: str) -> str:
        prompt = (
            "Transcribe this Hindi / Hinglish / English science student's spoken question accurately. "
            "Keep English scientific terms in English (e.g., photosynthesis, stomata) and Hindi words in Devanagari. "
            "Output ONLY the transcribed question text, nothing else."
        )
        response = await self._generate_with_retry(
            contents=[
                types.Part.from_bytes(data=audio_bytes, mime_type=mime_type),
                prompt,
            ],
        )
        return (response.text or "").strip()

    async def simplify_section_to_hindi(
        self,
        section_heading: str,
        page_range: str,
        english_text: str,
        glossary_pairs: list[dict],
        reading_level: str,
    ) -> GeminiSimplificationOutput:
        level_guidance = {
            "simple": "Use very short, simple sentences and everyday Hindi words for struggling readers.",
            "standard": "Use clear, friendly Class 9-10 Hindi that explains concepts smoothly.",
            "exam": "Use formal NCERT Hindi suitable for board exam answers while staying clear.",
        }.get(reading_level, "Use clear, friendly Class 9-10 Hindi.")

        glossary_str = json.dumps(glossary_pairs, ensure_ascii=False) if glossary_pairs else "[]"

        system_instruction = (
            "You are an expert Class 9-10 NCERT Science tutor for first-generation Hindi-medium students.\n"
            "Rewrite the provided English textbook section into clear Hindi. Explain concepts rather than doing word-for-word translation.\n"
            "STRICT RULES:\n"
            "1. Do NOT invent any scientific fact outside the provided English text.\n"
            "2. Keep key English scientific terms in brackets immediately after their Hindi term, e.g., प्रकाश संश्लेषण (photosynthesis).\n"
            "3. Strictly follow the provided NCERT Glossary translations whenever those terms appear.\n"
            f"4. Reading level instruction: {level_guidance}"
        )

        user_prompt = (
            f"Section Heading: {section_heading}\n"
            f"Pages: {page_range}\n"
            f"Matched NCERT Glossary: {glossary_str}\n\n"
            f"English Textbook Text:\n{english_text}"
        )

        response = await self._generate_with_retry(
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=GeminiSimplificationOutput,
                temperature=0.3,
            ),
        )
        return GeminiSimplificationOutput.model_validate_json(response.text)

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors: list[list[float]] = []
        # Batch in groups of 20 to stay well within free-tier payload/TPM limits
        for i in range(0, len(texts), 20):
            batch = texts[i : i + 20]
            last_err: Exception | None = None
            for attempt in range(3):
                try:
                    res = await self.client.aio.models.embed_content(
                        model=settings.GEMINI_EMBEDDING_MODEL,
                        contents=batch,
                    )
                    vectors.extend([list(e.values) for e in res.embeddings])
                    last_err = None
                    break
                except APIError as err:
                    last_err = err
                    msg = str(err).upper()
                    if ("503" in msg or "429" in msg or "UNAVAILABLE" in msg) and attempt < 2:
                        await asyncio.sleep(2 ** (attempt + 1))
                        continue
                    raise
            if last_err:
                raise last_err
        return vectors

    async def answer_grounded_question(
        self,
        question: str,
        context_block: str,
        glossary_pairs: list[dict],
        reading_level: str,
    ) -> GeminiTutorOutput:
        glossary_str = json.dumps(glossary_pairs, ensure_ascii=False) if glossary_pairs else "[]"
        system_instruction = (
            "You are LearnMate AI, a strict chapter-grounded NCERT Science tutor for Hindi-medium students.\n"
            "RULES:\n"
            "1. Answer ONLY using facts explicitly present in the provided [SOURCE ...] passages.\n"
            "2. If the passages do not contain enough information to answer the question, set answered=false and "
            "politely explain in Hindi that this topic is not in the uploaded chapter.\n"
            "3. NEVER use outside knowledge, even if you know the answer.\n"
            "4. Keep key English scientific terms in brackets after Hindi terms, e.g., रंध्र (stomata).\n"
            f"5. Match reading level '{reading_level}' and strictly follow glossary: {glossary_str}.\n"
            "6. Put the exact chunk_id strings you used in cited_chunk_ids."
        )
        user_prompt = f"Chapter Passages:\n{context_block}\n\nStudent Question: {question}"
        response = await self._generate_with_retry(
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=GeminiTutorOutput,
                temperature=0.2,
            ),
        )
        return GeminiTutorOutput.model_validate_json(response.text)

    async def generate_quiz(
        self,
        chunks_with_pages: str,
        num_questions: int,
        glossary_pairs: list[dict],
    ) -> GeminiQuizOutput:
        glossary_str = json.dumps(glossary_pairs, ensure_ascii=False) if glossary_pairs else "[]"
        system_instruction = (
            "You are an NCERT Science quiz generator for Class 9-10 Hindi-medium students.\n"
            f"Generate exactly {num_questions} conceptual MCQs strictly from the provided chapter passages.\n"
            "RULES:\n"
            "1. Every question and all 4 options must be in clear Hindi with key English scientific terms in brackets.\n"
            "2. Include an accurate short English concept_tag (e.g., 'Autotrophic Nutrition', 'Double Circulation') and exact page_number.\n"
            "3. Provide exactly 4 options in options_hi and correct_option_index (0 to 3).\n"
            f"4. Follow NCERT glossary: {glossary_str}"
        )
        response = await self._generate_with_retry(
            contents=f"Chapter Passages:\n{chunks_with_pages}",
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=GeminiQuizOutput,
                temperature=0.4,
            ),
        )
        return GeminiQuizOutput.model_validate_json(response.text)

    async def generate_reteach(
        self,
        concept_tag: str,
        source_passage: str,
        page_number: int,
        glossary_pairs: list[dict],
    ) -> GeminiReteachOutput:
        glossary_str = json.dumps(glossary_pairs, ensure_ascii=False) if glossary_pairs else "[]"
        system_instruction = (
            "You are a warm, patient Hindi-medium science tutor helping a student who missed a quiz question.\n"
            "Using ONLY the provided chapter passage:\n"
            "1. Write simple_explanation_hi in very easy, short Hindi sentences keeping English key terms in brackets.\n"
            "2. Write local_example_hi using a relatable everyday Indian example (kitchen, farm, earthen pot/matka, village well, bicycle pump) that accurately illustrates the concept.\n"
            "3. Create 1 simple follow_up_question (with expected_answer_hi) to check understanding.\n"
            f"4. Follow NCERT glossary: {glossary_str}"
        )
        user_prompt = (
            f"Missed Concept: {concept_tag}\n"
            f"Source Page: {page_number}\n"
            f"Source Passage:\n{source_passage}"
        )
        response = await self._generate_with_retry(
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=GeminiReteachOutput,
                temperature=0.3,
            ),
        )
        return GeminiReteachOutput.model_validate_json(response.text)


def get_llm_provider() -> LLMProvider:
    if settings.LLM_PROVIDER == "gemini":
        return GeminiLLMProvider()
    raise ValueError(f"Unsupported LLM_PROVIDER: {settings.LLM_PROVIDER}")
