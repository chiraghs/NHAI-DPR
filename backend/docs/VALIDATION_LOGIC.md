# Validation Logic

1. **Chainage (`app/rules/chainage.py`):**
   - Non-monotonic segments (`start_m >= end_m`) -> `Critical`
   - Segment length mismatch (`|end - start - stated| > tolerance`) -> `Major`
   - Overlapping segments (`curr.start < prev.end`) -> `Critical`
   - Gaps between segments -> `Major`
   - Structures outside project stretch -> `Major`
2. **BOQ & Estimate (`app/rules/boq.py`):**
   - Arithmetic mismatch (`|qty * rate - amount| > tolerance`) -> `Major`
   - Near-duplicate descriptions with matching unit -> `Minor`
3. **Cross-Document (`app/rules/crossdoc.py`):**
   - Structure missing in GAD drawings -> `Major`
   - Schedule vs GAD chainage mismatch (`> 25 m`) -> `Major`
   - Span arrangement mismatch -> `Major`
4. **Geometry & Clearances (`app/rules/geometry.py`):**
   - Horizontal curve radius below threshold -> `Major`/`Critical` (severity modifier)
   - Ruling gradient exceeded -> `Major`
   - Underpass vertical clearance below minimum -> `Critical`
5. **Completeness (`app/rules/completeness.py`):**
   - Missing mandatory DPR categories -> `Critical`
