"""Run the NHAI-DPR pipeline on a local folder and print ONLY aggregate metrics.

Usage:
    python scripts/sample_run_summary.py /path/to/dpr_folder

Never prints cell values, page text, or coordinates.
Writes findings JSON to backend/local_outputs/ (gitignored).
"""

import argparse
import collections
import json
import resource
import sys
import time
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.db import db
from app.ingest.pipeline import run_dpr_pipeline

SUPPORTED_EXTENSIONS = {".pdf", ".xlsx", ".xlsm", ".xls", ".kmz", ".kml", ".csv", ".dxf"}


def _peak_memory_mb() -> float:
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS reports ru_maxrss in bytes; Linux reports kilobytes.
    if sys.platform == "darwin":
        return rss / (1024 * 1024)
    return rss / 1024.0


def _classify_warning(message: str) -> str:
    low = message.lower()
    if "not parsed" in low:
        return "sheet_not_parsed"
    if "empty sheet" in low:
        return "empty_sheet"
    if "ocr not enabled" in low:
        return "ocr_disabled_or_unavailable"
    if "low confidence" in low:
        return "ocr_low_confidence"
    if "low-text page" in low:
        return "low_text_page"
    if "pdfplumber failed" in low:
        return "pdfplumber_fallback"
    if "extraction failed" in low:
        return "page_extraction_failed"
    return "other"


def _infer_rule_id(obs) -> str:
    if obs.requirement and obs.requirement.source_ref:
        return str(obs.requirement.source_ref)
    finding = obs.finding or ""
    for prefix in ("XL-001", "XL-002", "XL-003", "XL-004", "XL-005", "XL-006", "XD-001", "CV-001", "CV-002", "AL-001"):
        if finding.startswith(prefix) or f"({prefix})" in finding:
            return prefix
    if obs.extraction_method == "ocr":
        return "OCR"
    return obs.category.upper().replace(" ", "_")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run NHAI-DPR pipeline and print aggregate summary only.")
    parser.add_argument("folder", type=Path, help="Path to local DPR folder")
    parser.add_argument("--project-id", default=None, help="Optional project ID for the local run")
    parser.add_argument("--skip-dir", action="append", default=[], help="Directory name(s) to skip")
    args = parser.parse_args()

    root: Path = args.folder.expanduser().resolve()
    if not root.is_dir():
        print(f"ERROR: Not a directory: {root}", file=sys.stderr)
        sys.exit(2)

    skip_names = set(args.skip_dir)
    files: list[Path] = []
    file_counts: collections.Counter[str] = collections.Counter()

    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name.startswith("."):
            continue
        if any(part in skip_names for part in path.parts):
            continue
        ext = path.suffix.lower()
        if ext in SUPPORTED_EXTENSIONS:
            files.append(path)
            file_counts[ext] += 1

    project_id = args.project_id or f"local-summary-{uuid4().hex[:6]}"
    t0 = time.perf_counter()
    observations = run_dpr_pipeline(project_id, files)
    elapsed_s = time.perf_counter() - t0
    peak_mb = _peak_memory_mb()

    runs = db.list_pipeline_runs(project_id=project_id, limit=1)
    details = runs[0]["details"] if runs else {}
    warnings = details.get("warnings", [])
    warning_types = collections.Counter(_classify_warning(w) for w in warnings)
    docs = db.list_documents(project_id=project_id)
    pages_processed = sum(int(d.get("page_count", 0)) for d in docs)

    sheets_parsed = int(details.get("sheets_parsed", 0))
    sheets_skipped = warning_types.get("sheet_not_parsed", 0) + warning_types.get("empty_sheet", 0)
    tables_parsed = int(details.get("tables_parsed", 0))

    findings_by_rule = collections.Counter(_infer_rule_id(o) for o in observations)
    findings_by_severity = collections.Counter(o.severity for o in observations)

    output_dir = Path(__file__).resolve().parents[1] / "local_outputs"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{project_id}.findings.json"
    output_file.write_text(
        json.dumps(
            {
                "notice": "Machine-generated, for officer review.",
                "project_id": project_id,
                "observations": [o.model_dump() for o in observations],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print("FILE COUNTS BY TYPE:", dict(sorted(file_counts.items())))
    print(f"SHEETS PARSED: {sheets_parsed} | SKIPPED: {sheets_skipped}")
    print(f"TABLES PARSED: {tables_parsed}")
    print(f"PAGES PROCESSED: {pages_processed}")
    print(f"TOTAL FINDINGS: {len(observations)}")
    print("FINDINGS BY RULE_ID:", dict(sorted(findings_by_rule.items())))
    print("FINDINGS BY SEVERITY:", dict(sorted(findings_by_severity.items())))
    print("WARNINGS BY TYPE:", dict(sorted(warning_types.items())))
    print(f"ELAPSED TIME: {elapsed_s:.2f}s")
    print(f"PEAK MEMORY: {peak_mb:.1f} MB")
    print(f"FINDINGS SAVED: {output_file}")


if __name__ == "__main__":
    main()
