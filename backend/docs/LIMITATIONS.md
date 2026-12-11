# Known Limitations

1. **Scanned PDFs & Raster Drawings:** `app/extract/ocr.py` and `app/extract/drawing_extractor.py` are interface hooks; raster GADs without embedded vector text require Tesseract/PaddleOCR or a local vision model to be configured.
2. **Licensed IRC Thresholds:** `app/knowledge/clauses.yaml` stores clause references and placeholders; exact IRC/MoRTH numeric tables must be populated from licensed copies.
3. **Exporters:** Currently implemented exporters are **JSON**, **CSV**, and **XLSX** (`openpyxl`). PDF and DOCX exporters are not yet implemented.
