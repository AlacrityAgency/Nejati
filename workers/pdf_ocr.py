"""
Dual-Layer PDF Extractor: PyMuPDF Native Text + PaddleOCR ONNX CPU (T4.1)
- Extracts native text per page with PyMuPDF (fitz).
- If valid alphanumeric (Persian/English) char count < 50, renders at 200 DPI
  and runs offline PaddleOCR ONNX CPU.
- Records ocr_avg_confidence and flags pages < OCR_CONFIDENCE_THRESHOLD (0.65)
  in unreadable_pages.
"""
from __future__ import annotations

import os
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ALNUM_FA_EN_RE = re.compile(r"[A-Za-z0-9\u0600-\u06FF]")


@dataclass
class PageExtractResult:
    page_number: int
    text: str
    engine: str  # NATIVE_PYMUPDF | PADDLEOCR_ONNX_CPU
    confidence: float


@dataclass
class PdfOcrResult:
    page_count: int
    pages: list[PageExtractResult] = field(default_factory=list)
    ocr_engine: str = "NATIVE_PYMUPDF"
    ocr_avg_confidence: float = 1.0
    unreadable_pages: list[int] = field(default_factory=list)


def count_valid_alnum(text: str) -> int:
    return len(ALNUM_FA_EN_RE.findall(text or ""))


_rapid_ocr_cache: dict[str, Any] = {}


def default_onnx_ocr_runner(image_bytes: bytes, page_number: int) -> tuple[str, float]:
    """
    Offline PaddleOCR ONNX CPU runner (A3.1).
    Loads local ONNX models from PADDLEOCR_ONNX_DIR (no internet download).
    """
    model_dir = Path(os.getenv("PADDLEOCR_ONNX_DIR", "/opt/models/paddleocr-onnx"))
    if not model_dir.exists() or not image_bytes:
        return "", 0.0

    try:
        from rapidocr_onnxruntime import RapidOCR  # type: ignore

        key = str(model_dir)
        engine = _rapid_ocr_cache.get(key)
        if engine is None:
            kwargs: dict[str, Any] = {}
            det = model_dir / "det.onnx"
            rec = model_dir / "rec.onnx"
            cls = model_dir / "cls.onnx"
            keys = model_dir / "ppocr_keys_v1.txt"
            if det.exists():
                kwargs["det_model_path"] = str(det)
            if rec.exists():
                kwargs["rec_model_path"] = str(rec)
            if cls.exists():
                kwargs["cls_model_path"] = str(cls)
            if keys.exists():
                kwargs["rec_keys_path"] = str(keys)
            engine = RapidOCR(**kwargs)
            _rapid_ocr_cache[key] = engine

        result, _ = engine(image_bytes)
        if not result:
            return "", 0.0
        texts: list[str] = []
        confs: list[float] = []
        for item in result:
            if len(item) >= 3:
                texts.append(str(item[1]))
                confs.append(float(item[2]))
        if not confs:
            return "", 0.0
        return "\n".join(texts), round(sum(confs) / len(confs), 4)
    except Exception:
        return "", 0.0


def extract_pdf_dual_layer(
    pdf_path: Path,
    confidence_threshold: float | None = None,
    ocr_runner: Callable[[bytes, int], tuple[str, float]] | None = None,
    native_pages_override: list[str] | None = None,
) -> PdfOcrResult:
    threshold = (
        confidence_threshold
        if confidence_threshold is not None
        else float(os.getenv("OCR_CONFIDENCE_THRESHOLD", "0.65"))
    )
    runner = ocr_runner or default_onnx_ocr_runner

    pages_out: list[PageExtractResult] = []
    unreadable: list[int] = []
    ocr_confidences: list[float] = []
    used_ocr = False

    if native_pages_override is not None:
        raw_pages = [(i + 1, txt, b"") for i, txt in enumerate(native_pages_override)]
    else:
        import fitz  # type: ignore

        doc = fitz.open(str(pdf_path))
        raw_pages = []
        for idx, page in enumerate(doc, start=1):
            txt = page.get_text("text") or ""
            pix_bytes = b""
            if count_valid_alnum(txt) < 50:
                pix = page.get_pixmap(dpi=200)
                pix_bytes = pix.tobytes("png")
            raw_pages.append((idx, txt, pix_bytes))
        doc.close()

    for page_num, native_txt, img_bytes in raw_pages:
        if count_valid_alnum(native_txt) >= 50:
            pages_out.append(
                PageExtractResult(
                    page_number=page_num,
                    text=native_txt,
                    engine="NATIVE_PYMUPDF",
                    confidence=1.0,
                )
            )
        else:
            used_ocr = True
            ocr_txt, conf = runner(img_bytes, page_num)
            ocr_confidences.append(conf)
            if conf < threshold:
                unreadable.append(page_num)
            pages_out.append(
                PageExtractResult(
                    page_number=page_num,
                    text=ocr_txt,
                    engine="PADDLEOCR_ONNX_CPU",
                    confidence=round(conf, 4),
                )
            )

    avg_conf = (
        round(sum(ocr_confidences) / len(ocr_confidences), 2)
        if ocr_confidences
        else 1.0
    )
    return PdfOcrResult(
        page_count=len(pages_out),
        pages=pages_out,
        ocr_engine="PADDLEOCR_ONNX_CPU" if used_ocr else "NATIVE_PYMUPDF",
        ocr_avg_confidence=avg_conf,
        unreadable_pages=unreadable,
    )
