from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.core.db import db
from app.export.csv_exporter import export_observations_csv
from app.export.exporter import export_observations_json
from app.export.xlsx_exporter import export_observations_xlsx
from app.observations.models import Observation

router = APIRouter()


@router.get("/{fmt}")
def export_observations(fmt: str, project_id: str | None = None) -> FileResponse:
    """Export observations in json, csv, or xlsx format."""
    rows = db.list_observations(project_id=project_id)
    observations = [Observation(**row) for row in rows]
    fmt_lower = fmt.lower()

    if fmt_lower == "json":
        tmp = NamedTemporaryFile(suffix=".json", delete=False)
        tmp.close()
        path = export_observations_json(observations, tmp.name)
        return FileResponse(path, media_type="application/json", filename="nhai_dpr_observations.json")

    if fmt_lower == "csv":
        tmp = NamedTemporaryFile(suffix=".csv", delete=False)
        tmp.close()
        path = export_observations_csv(observations, tmp.name)
        return FileResponse(path, media_type="text/csv", filename="nhai_dpr_observations.csv")

    if fmt_lower == "xlsx":
        try:
            import openpyxl  # noqa: F401
        except ImportError as exc:
            raise HTTPException(status_code=501, detail="openpyxl is not installed for XLSX export") from exc
        tmp = NamedTemporaryFile(suffix=".xlsx", delete=False)
        tmp.close()
        path = export_observations_xlsx(observations, tmp.name)
        return FileResponse(
            Path(path),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename="nhai_dpr_observations.xlsx",
        )

    raise HTTPException(status_code=400, detail=f"Unsupported export format: {fmt}. Use json, csv, or xlsx.")
