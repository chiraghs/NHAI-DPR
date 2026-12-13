"""Generate a synthetic DPR test dataset and PDFs with known injected errors (no restricted source data)."""

from pathlib import Path

from app.entities.models import BOQItem, ChainageSegment, DesignParam, Structure


def build_synthetic_gold_set() -> dict:
    """Return synthetic entities and expected ground-truth observation titles."""
    segments = [
        ChainageSegment(segment_id="SEG-1", start_m=0.0, end_m=10000.0, stated_length_m=10000.0),
        ChainageSegment(segment_id="SEG-2", start_m=9850.0, end_m=20000.0, stated_length_m=10150.0),
    ]
    boq_items = [
        BOQItem(code="4.01", description="Granular Sub-base", unit="m3", qty=5000, rate=1800, amount=9000000),
        BOQItem(code="4.02", description="Dense Bituminous Macadam", unit="m3", qty=1200, rate=8500, amount=11200000),
    ]
    sched_structures = [
        Structure(structure_id="MNB-1", structure_type="Minor Bridge", chainage_m=45200.0, span_arrangement="2x15m"),
        Structure(structure_id="VUP-1", structure_type="Vehicular Underpass", chainage_m=12400.0, vertical_clearance_m=4.8),
    ]
    gad_structures = [
        Structure(structure_id="MNB-1", structure_type="Minor Bridge", chainage_m=45320.0, span_arrangement="2x15m", doc="GAD_12.pdf"),
        Structure(structure_id="VUP-1", structure_type="Vehicular Underpass", chainage_m=12400.0, vertical_clearance_m=4.8, doc="GAD_04.pdf"),
    ]
    design_params = [
        DesignParam(name="minimum_horizontal_radius", value=280.0, unit="m", doc="MainReport.pdf", page=14),
    ]
    expected_titles = {
        "Overlapping chainage segments",
        "BOQ line-item arithmetic mismatch",
        "Bridge chainage mismatch",
        "Underpass vertical clearance below minimum",
        "Horizontal curve radius below design threshold",
    }
    return {
        "segments": segments,
        "boq_items": boq_items,
        "sched_structures": sched_structures,
        "gad_structures": gad_structures,
        "design_params": design_params,
        "expected_titles": expected_titles,
    }


def _draw_table_pdf(output_path: Path, title: str, col_widths: list[float], rows: list[list[str]], footer_note: str = "") -> Path:
    """Render a clean ruled PDF table with PyMuPDF so pdfplumber extracts exact rows and bboxes."""
    import fitz  # type: ignore

    doc = fitz.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((36, 42), title, fontsize=13, fontname="helv")

    x0 = 36.0
    y = 64.0
    row_h = 24.0
    total_w = sum(col_widths)

    # Outer & horizontal lines
    for r_idx in range(len(rows) + 1):
        ry = y + r_idx * row_h
        page.draw_line((x0, ry), (x0 + total_w, ry), color=(0, 0, 0), width=0.8)

    # Vertical lines
    cx = x0
    for w in col_widths:
        page.draw_line((cx, y), (cx, y + len(rows) * row_h), color=(0, 0, 0), width=0.8)
        cx += w
    page.draw_line((x0 + total_w, y), (x0 + total_w, y + len(rows) * row_h), color=(0, 0, 0), width=0.8)

    # Cell text
    for r_idx, row in enumerate(rows):
        cx = x0
        for c_idx, cell_text in enumerate(row):
            page.insert_text((cx + 4, y + r_idx * row_h + 15), str(cell_text), fontsize=8.5, fontname="helv")
            cx += col_widths[c_idx]

    if footer_note:
        page.insert_text((36, y + len(rows) * row_h + 36), footer_note, fontsize=9.5, fontname="helv")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    doc.close()
    return output_path


def generate_synthetic_pdfs(output_dir: Path) -> list[Path]:
    """Generate small synthetic DPR PDFs with injected errors for end-to-end extraction tests."""
    output_dir.mkdir(parents=True, exist_ok=True)

    boq_pdf = _draw_table_pdf(
        output_dir / "BOQ_synthetic.pdf",
        "Bill of Quantities - Synthetic Test Package",
        [56, 175, 45, 70, 75, 95],
        [
            ["Item No", "Description", "Unit", "Quantity", "Rate", "Amount"],
            ["4.01", "Granular Sub-base", "cum", "5000", "1800", "9000000"],
            ["4.02", "Dense Bituminous Macadam", "cum", "1200", "8500", "11200000"],
        ],
    )

    schedule_pdf = _draw_table_pdf(
        output_dir / "TechSchedule_synthetic.pdf",
        "Technical Schedule - Structures",
        [68, 120, 82, 72, 70, 95],
        [
            ["Str ID", "Structure Type", "Chainage", "Span", "Width (m)", "Clearance (m)"],
            ["MNB-1", "Minor Br.", "Km 45+200", "2x15m", "12.0", ""],
            ["VUP-1", "VUP", "12/400", "1x20m", "12.0", "4.8"],
        ],
    )

    gad_pdf = _draw_table_pdf(
        output_dir / "GAD_12_synthetic.pdf",
        "General Arrangement Drawing - Title Block Summary",
        [80, 140, 100, 90, 90],
        [
            ["Bridge No", "Type", "Location", "Spans", "Deck Width"],
            ["MNB-1", "MNB", "Km 45+320", "2x15m", "12.0"],
        ],
    )

    report_pdf = _draw_table_pdf(
        output_dir / "MainReport_Ch2_synthetic.pdf",
        "Main Report Chapter 2 - Alignment Segments",
        [95, 110, 110, 115],
        [
            ["Segment ID", "From Km", "To Km", "Length (m)"],
            ["SEG-1", "0+000", "10+000", "10000"],
            ["SEG-2", "9+850", "20+000", "10150"],
        ],
    )

    text_fallback_pdf = _draw_table_pdf(
        output_dir / "DPR_Executive_Text_synthetic.pdf",
        "Executive Summary - Chainage Overview",
        [520],
        [["Narrative overview without structured chainage table."]],
        footer_note="Stretch Package-A from Km 0+000 to Km 12+500 and Package-B from Km 12+200 to Km 25+000.",
    )

    return [boq_pdf, schedule_pdf, gad_pdf, report_pdf, text_fallback_pdf]


if __name__ == "__main__":
    data = build_synthetic_gold_set()
    print(f"Synthetic gold set ready with {len(data['expected_titles'])} injected error types.")


def build_synthetic_extended_workbook(output_path: Path) -> Path:
    """Create a tiny synthetic workbook with XL-001, XL-003 (hardcoded constant), XL-004 (broken RECAP), and CV-001."""
    import openpyxl  # type: ignore

    wb = openpyxl.Workbook()
    # Abs-MCW with wrong Qty*Rate AND a hardcoded constant in formula column D
    ws_abs = wb.active
    ws_abs.title = "Abs-MCW(RE)"
    ws_abs.append(["Sr. No.", "Quantity", "Rate", "Amount"])
    ws_abs.append([1, 100, 50, "=B2*C2"])
    ws_abs.append([2, 200, 50, "=B3*C3"])
    ws_abs.append([3, 300, 50, "=B4*C4"])
    ws_abs.append([4, 150, 50, 9999])  # Hardcoded constant + wrong amount (XL-001 + XL-003)

    # RECAP with broken total
    ws_rec = wb.create_sheet("RECAP (HAM)")
    ws_rec.append(["Sr. No.", "Description", "Amount (Rs.)", "Amount (Rs. Cr.)"])
    ws_rec.append([1, "Earthwork", 10000000, 1.0])
    ws_rec.append([2, "Pavement", 20000000, 2.0])
    ws_rec.append([3, "Total", 35000000, 3.5])  # Should be 30000000 (XL-004)

    # HCR curve sheet with wrong curve length (CV-001)
    ws_hcr = wb.create_sheet("HCR Data")
    ws_hcr.append(["Type", "Radius", "Delta", "Length", "Start Station", "End Station"])
    ws_hcr.append(["Curve", 500, 30, 310.0, "10+000", "10+310"])  # pi*500*30/180 = 261.80 (CV-001)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    wb.close()
    return output_path
