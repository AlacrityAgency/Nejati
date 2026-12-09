from pathlib import Path

from workers.pdf_ocr import extract_pdf_dual_layer


def test_dual_layer_ocr_reports_unreadable_pages(tmp_path: Path):
    dummy_pdf = tmp_path / "mixed.pdf"
    dummy_pdf.write_bytes(b"%PDF-1.4 dummy")

    # Page 1: native Persian text (>= 50 alnum chars) -> skips OCR
    # Page 2: scanned page (< 50 native chars) -> OCR confidence 0.91 (readable)
    # Page 3: blurry/corrupted scanned page -> OCR confidence 0.38 (< 0.65 -> unreadable)
    native_pages = [
        "ماده ۱ قرارداد: پیمانکار متعهد به تامین و اجرای اسکلت فلزی طبقه اول تا سوم پروژه مطابق نقشه مصوب است.",
        "",
        "   ",
    ]

    def mock_ocr(_img: bytes, page_num: int) -> tuple[str, float]:
        if page_num == 2:
            return "متن استخراج شده خوانا از صفحه اسکن شده دوم", 0.91
        return "??? ???", 0.38

    res = extract_pdf_dual_layer(
        dummy_pdf,
        confidence_threshold=0.65,
        ocr_runner=mock_ocr,
        native_pages_override=native_pages,
    )
    assert res.page_count == 3
    assert res.pages[0].engine == "NATIVE_PYMUPDF"
    assert res.pages[1].engine == "PADDLEOCR_ONNX_CPU"
    assert res.pages[2].engine == "PADDLEOCR_ONNX_CPU"
    assert res.unreadable_pages == [3]
    assert res.ocr_avg_confidence == 0.65 or res.ocr_avg_confidence == 0.64
