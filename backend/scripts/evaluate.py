"""Evaluate deterministic rule engine against the synthetic DPR gold set (including XL/XD/CV/AL)."""

import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.extract.excel_extractor import extract_workbook_structured
from app.observations.builder import build_observations
from app.rules.boq import check_boq_items, check_excel_sheet_rules
from app.rules.chainage import check_chainage_segments
from app.rules.crossdoc import check_cross_document_consistency, check_tcs_crossdoc
from app.rules.geometry import check_curve_sheet_rules, check_geometry_params
from scripts.make_synthetic_dpr import build_synthetic_extended_workbook, build_synthetic_gold_set


def run_evaluation() -> dict[str, float]:
    gold = build_synthetic_gold_set()
    t0 = time.perf_counter()

    raw = []
    raw.extend(check_chainage_segments(gold["segments"]))
    raw.extend(check_boq_items(gold["boq_items"]))
    raw.extend(check_cross_document_consistency(gold["sched_structures"], gold["gad_structures"]))
    raw.extend(check_geometry_params(gold["design_params"], gold["sched_structures"]))

    # Synthetic Excel + Curve + TCS checks
    expected = set(gold["expected_titles"])
    with tempfile.TemporaryDirectory() as tmpdir:
        xl_path = build_synthetic_extended_workbook(Path(tmpdir) / "synthetic_cost.xlsx")
        routed, _ = extract_workbook_structured(str(xl_path))
        for sd in routed.values():
            if sd["kind"] in {"abstract", "measurement", "recap"}:
                raw.extend(check_excel_sheet_rules(sd))
            elif sd["kind"] == "curve_horizontal":
                raw.extend(check_curve_sheet_rules(sd))

    expected.update(
        {
            "Formula pattern inconsistency",
            "RECAP subtotal mismatch",
            "Curve length arithmetic mismatch",
            "TCS schedule mismatch (Excel vs PDF)",
        }
    )
    raw.extend(
        check_tcs_crossdoc(
            [{"doc": "Cost.xlsx", "ref": "TCS!A5", "start_m": 1000.0, "length_m": 500.0, "tcs_no": "TCS-1"}],
            [{"doc": "TCS.pdf", "page": 1, "ref": "Table 1, row 2", "start_m": 1000.0, "length_m": 650.0, "tcs_no": "TCS-2"}],
        )
    )

    findings = build_observations(raw)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    predicted = {f.title for f in findings}

    tp = len(predicted & expected)
    fp = len(predicted - expected)
    fn = len(expected - predicted)
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0

    print(f"Predicted: {sorted(predicted)}")
    print(f"TP={tp} FP={fp} FN={fn} | Precision={precision:.2f} Recall={recall:.2f} | Time={elapsed_ms:.2f}ms")
    return {"precision": precision, "recall": recall, "fp": float(fp), "elapsed_ms": elapsed_ms}


if __name__ == "__main__":
    run_evaluation()
