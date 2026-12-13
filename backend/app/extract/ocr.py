"""Optional local-only OCR for scanned PDF pages (off by default, requires Tesseract binary)."""

from pathlib import Path
from typing import Any

from app.core.config import settings


def ocr_available() -> bool:
    """Return True only if pytesseract, Pillow, and the local tesseract binary are available."""
    try:
        import pytesseract  # type: ignore
        from PIL import Image  # noqa: F401

        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def ocr_page(
    doc_path: str,
    page_no: int,
    clip: tuple[float, float, float, float] | None = None,
) -> list[dict[str, Any]]:
    """Render ONE page in memory at OCR_DPI, run Tesseract, and map pixel bboxes back to PDF points.

    Never writes images to disk, never calls external services, and never logs recognized text.
    """
    if not ocr_available():
        return []

    import pymupdf  # type: ignore
    import pytesseract  # type: ignore
    from PIL import Image  # type: ignore

    path = Path(doc_path)
    if not path.exists():
        return []

    results: list[dict[str, Any]] = []
    with pymupdf.open(str(path)) as doc:
        if page_no < 1 or page_no > len(doc):
            return []
        page = doc[page_no - 1]
        clip_rect = pymupdf.Rect(*clip) if clip else None
        origin_x = float(clip_rect.x0) if clip_rect else 0.0
        origin_y = float(clip_rect.y0) if clip_rect else 0.0
        pdf_w = float(clip_rect.width) if clip_rect else float(page.rect.width)
        pdf_h = float(clip_rect.height) if clip_rect else float(page.rect.height)

        pix = page.get_pixmap(dpi=settings.OCR_DPI, clip=clip_rect)
        try:
            scale_x = pdf_w / max(pix.width, 1)
            scale_y = pdf_h / max(pix.height, 1)
            mode = "RGBA" if pix.alpha else "RGB"
            img = Image.frombytes(mode, (pix.width, pix.height), pix.samples)
            if mode == "RGBA":
                img = img.convert("RGB")
            data = pytesseract.image_to_data(img, lang=settings.OCR_LANG, output_type=pytesseract.Output.DICT)
        finally:
            del pix

        n = len(data.get("text", []))
        for i in range(n):
            text = str(data["text"][i]).strip()
            if not text:
                continue
            raw_conf = data["conf"][i]
            try:
                conf = float(raw_conf)
            except (TypeError, ValueError):
                conf = -1.0
            if conf < 0:
                continue
            left = float(data["left"][i])
            top = float(data["top"][i])
            width = float(data["width"][i])
            height = float(data["height"][i])
            bbox = [
                round(origin_x + left * scale_x, 2),
                round(origin_y + top * scale_y, 2),
                round(origin_x + (left + width) * scale_x, 2),
                round(origin_y + (top + height) * scale_y, 2),
            ]
            results.append(
                {
                    "text": text,
                    "conf": round(conf, 1),
                    "bbox": bbox,
                    "page": page_no,
                    "doc": path.name,
                }
            )

    return results


def ocr_page_image(image_path: str) -> str:
    """Deprecated placeholder kept for backward compatibility; use ocr_page() instead."""
    _ = image_path
    return ""
