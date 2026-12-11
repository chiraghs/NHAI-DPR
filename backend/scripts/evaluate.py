"""Evaluate deterministic rule engine against the synthetic DPR gold set."""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.observations.builder import build_observations
from app.rules.boq import check_boq_items
from app.rules.chainage import check_chainage_segments
from app.rules.crossdoc import check_cross_document_consistency
from app.rules.geometry import check_geometry_params
from scripts.make_synthetic_dpr import build_synthetic_gold_set


def run_evaluation() -> dict[str, float]:
    gold = build_synthetic_gold_set()
    t0 = time.perf_counter()

    raw = []
    raw.extend(check_chainage_segments(gold["segments"]))
    raw.extend(check_boq_items(gold["boq_items"]))
    raw.extend(check_cross_document_consistency(gold["sched_structures"], gold["gad_structures"]))
    raw.extend(check_geometry_params(gold["design_params"], gold["sched_structures"]))
    findings = build_observations(raw)

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    predicted = {f.title for f in findings}
    expected = gold["expected_titles"]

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
