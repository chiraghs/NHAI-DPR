from pathlib import Path

from app.observations.models import Observation


def export_observations_xlsx(observations: list[Observation], output_path: str) -> Path:
    """Export observations to a formatted Excel (.xlsx) workbook using openpyxl."""
    import openpyxl  # type: ignore
    from openpyxl.styles import Font, PatternFill  # type: ignore

    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "NHAI-DPR Observations"

    ws.append(["NHAI-DPR Automated Review — Machine-generated, for officer review."])
    ws["A1"].font = Font(bold=True, size=12)
    ws.append([])

    headers = [
        "ID",
        "Severity",
        "Category",
        "Title",
        "Finding",
        "Evidence",
        "Requirement",
        "Suggested Action",
        "Confidence",
        "Status",
    ]
    ws.append(headers)
    header_fill = PatternFill(start_color="1D4ED8", end_color="1D4ED8", fill_type="solid")
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=3, column=col_idx)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill

    for obs in observations:
        ev_str = "; ".join(f"{e.doc} [{e.chapter}] p.{e.page} ({e.ref or '-'}): {e.value}" for e in obs.evidence)
        ws.append(
            [
                obs.id,
                obs.severity,
                obs.category,
                obs.title,
                obs.finding,
                ev_str,
                f"[{obs.requirement.type}] {obs.requirement.text}",
                obs.suggested_action,
                obs.confidence,
                obs.status,
            ]
        )

    wb.save(target)
    return target
