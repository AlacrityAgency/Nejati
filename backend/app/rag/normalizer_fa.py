"""
Persian Text Normalizer & Clause-Aware Chunker (T4.2)
- Normalizes Arabic Yeh/Kaf (ي/ك -> ی/ک), removes diacritics (tashkeel),
  unifies Persian/Arabic digits to ASCII for search keys, standardizes ZWNJ.
- Extracts clause/section/letter references (بند / ماده / نامه شماره).
- Chunks text into 500-800 character segments preserving page_number & clause_or_section_ref.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

ARABIC_TO_PERSIAN = str.maketrans({
    "\u064a": "\u06cc",  # ي -> ی
    "\u0649": "\u06cc",  # ى -> ی
    "\u0643": "\u06a9",  # ك -> ک
    "\u06c0": "\u0647",  # ۀ -> ه
})

DIGIT_MAP = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED]")
MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")
CLAUSE_RE = re.compile(
    r"(?:ماده|بند|تبصره|بخش|نامه\s*شماره|شماره)\s*[:\-]?\s*([0-9۰-۹]+(?:[\.\-/][0-9۰-۹]+)*)"
)


@dataclass
class TextChunk:
    page_number: int
    clause_or_section_ref: str | None
    chunk_text_clean: str


def normalize_persian(text: str, unify_digits: bool = True) -> str:
    if not text:
        return ""
    out = text.translate(ARABIC_TO_PERSIAN)
    out = DIACRITICS_RE.sub("", out)
    if unify_digits:
        out = out.translate(DIGIT_MAP)
    out = out.replace("\u200f", "").replace("\u200e", "")
    out = re.sub(r"\u200c{2,}", "\u200c", out)
    out = MULTI_SPACE_RE.sub(" ", out)
    return out.strip()


def extract_clause_ref(text: str) -> str | None:
    m = CLAUSE_RE.search(text)
    if not m:
        return None
    return m.group(0).strip()


def chunk_document_pages(
    pages: list[tuple[int, str]],
    min_chars: int = 500,
    max_chars: int = 800,
) -> list[TextChunk]:
    chunks: list[TextChunk] = []
    for page_num, raw_text in pages:
        clean = normalize_persian(raw_text, unify_digits=True)
        if not clean:
            continue
        if len(clean) <= max_chars:
            chunks.append(
                TextChunk(
                    page_number=page_num,
                    clause_or_section_ref=extract_clause_ref(clean),
                    chunk_text_clean=clean,
                )
            )
            continue

        start = 0
        while start < len(clean):
            end = min(len(clean), start + max_chars)
            if end < len(clean):
                # Try breaking on sentence/space boundary above min_chars
                split_at = clean.rfind(" ", start + min_chars, end)
                if split_at > start:
                    end = split_at
            seg = clean[start:end].strip()
            if seg:
                chunks.append(
                    TextChunk(
                        page_number=page_num,
                        clause_or_section_ref=extract_clause_ref(seg),
                        chunk_text_clean=seg,
                    )
                )
            start = end
    return chunks
