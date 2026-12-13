# Known Limitations & Future Scope

## Not Implemented / Optional

1. **OCR for Scanned PDFs (Optional, Off by Default):** `app/extract/ocr.py` is optional, controlled by `OCR_ENABLED` (`false` by default), requires `backend/requirements-ocr.txt` plus the local **Tesseract** binary, and is **not available in the hosted demo** (`GET /api/v1/capabilities` reports `{"ocr": false}`). It was tested on synthetic pages only; OCR accuracy on real drawings is not claimed unless measured.
2. **DXF / Raster GAD Drawing Parsing:** `app/extract/drawing_extractor.py` is a placeholder hook only. `ezdxf` parsing and vision-model extraction for raster GADs are not implemented.
3. **Vector Clause Retrieval:** FAISS / Chroma semantic search over a curated clause library is not implemented.
4. **PDF and DOCX Exporters:** Only **JSON**, **CSV**, and **XLSX** (`openpyxl`) exporters are implemented. PDF (`ReportLab`) and DOCX (`python-docx`) exporters are not implemented.
5. **Licensed IRC Geometry Thresholds:** `app/knowledge/clauses.yaml` contains placeholder clause entries only (no licensed numeric tables). Until populated from licensed IRC/MoRTH copies, affected findings display `"Clause reference pending verification"`.
6. **Large Drawing PDFs:** Very large drawing PDFs (e.g., 200–400 MB Plan & Profile sets) are processed page-by-page locally with PyMuPDF; the hosted demo cannot accept files of this size.

## Additional Notes

- **LLM Integration:** `app/llm/client.py` (Ollama) and `app/llm/grounding.py` exist, but the LLM is not automatically invoked inside `app/ingest/pipeline.py`.
- **Evaluation:** `backend/scripts/evaluate.py` measures accuracy on a small synthetic gold set, not on real restricted NHAI DPRs.
