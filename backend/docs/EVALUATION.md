# Evaluation

## Synthetic Gold-Set Harness

- `backend/scripts/make_synthetic_dpr.py` constructs synthetic DPR entities with 5 injected error classes (chainage overlap, BOQ arithmetic mismatch, schedule-vs-GAD chainage mismatch, VUP vertical clearance violation, horizontal radius violation).
- `backend/scripts/evaluate.py` runs the deterministic rule engine on the gold set and reports Precision, Recall, False Positives, and execution time.

## Running Evaluation

```bash
cd backend
python3 scripts/evaluate.py
```
