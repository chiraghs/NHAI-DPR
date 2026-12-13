# Known Limitations & Future Scope

## Not Implemented (Future Scope)

The following capabilities are **NOT implemented** in the current codebase and are planned for future iterations:

1. **OCR for Scanned PDFs:** `app/extract/ocr.py` is a placeholder hook only. Tesseract / PaddleOCR is not integrated.
2. **DXF / Raster GAD Drawing Parsing:** `app/extract/drawing_extractor.py` is a placeholder hook only. `ezdxf` parsing and vision-model extraction for raster GADs are not implemented.
3. **Vector Clause Retrieval:** FAISS / Chroma semantic search over a curated clause library is not implemented.
4. **PDF and DOCX Exporters:** Only **JSON**, **CSV**, and **XLSX** (`openpyxl`) exporters are implemented. PDF (`ReportLab`) and DOCX (`python-docx`) exporters are not implemented.
5. **Licensed IRC Geometry Thresholds:** `app/knowledge/clauses.yaml` contains placeholder clause entries only (no licensed numeric tables). Until populated from licensed IRC/MoRTH copies, affected findings display `"Clause reference pending verification"`, and numeric defaults in `app/rules/geometry.py` are provisional engineering test defaults rather than verified code limits.

## Additional Notes

- **LLM Integration:** `app/llm/client.py` (Ollama) and `app/llm/grounding.py` exist, but the LLM is not automatically invoked inside `app/ingest/pipeline.py`.
- **Evaluation:** `backend/scripts/evaluate.py` measures accuracy on a small synthetic gold set, not on real restricted NHAI DPRs.
