"""OCR fallback interface for scanned DPR pages (Tesseract / PaddleOCR)."""


def ocr_page_image(image_path: str) -> str:
    """Placeholder OCR hook for scanned pages without embedded text."""
    _ = image_path
    return ""
