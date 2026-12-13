import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from app.core.config import settings


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    """SQLite3 persistence for projects, documents, observations, pipeline runs, and audit log."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path or settings.DATABASE_PATH)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    project_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    corridor_code TEXT NOT NULL,
                    state TEXT NOT NULL,
                    total_length_km REAL NOT NULL,
                    design_speed_kmph REAL DEFAULT 100.0,
                    terrain TEXT DEFAULT 'Plain',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS documents (
                    doc_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    category TEXT NOT NULL,
                    stored_path TEXT NOT NULL,
                    page_count INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS observations (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    category TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    title TEXT NOT NULL,
                    finding TEXT NOT NULL,
                    evidence_json TEXT NOT NULL,
                    requirement TEXT NOT NULL,
                    suggested_action TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    status TEXT NOT NULL,
                    notice TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS pipeline_runs (
                    run_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    status TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id TEXT NOT NULL,
                    observation_id TEXT,
                    actor TEXT NOT NULL,
                    action TEXT NOT NULL,
                    old_status TEXT,
                    new_status TEXT,
                    comment TEXT DEFAULT '',
                    created_at TEXT NOT NULL
                );
                """
            )
            # Lightweight migration for existing databases created before old_status/new_status
            cols = {row["name"] for row in conn.execute("PRAGMA table_info(audit_log)").fetchall()}
            if "old_status" not in cols:
                conn.execute("ALTER TABLE audit_log ADD COLUMN old_status TEXT")
            if "new_status" not in cols:
                conn.execute("ALTER TABLE audit_log ADD COLUMN new_status TEXT")

    def upsert_project(self, project: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO projects (project_id, name, corridor_code, state, total_length_km, design_speed_kmph, terrain, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(project_id) DO UPDATE SET
                    name=excluded.name,
                    corridor_code=excluded.corridor_code,
                    state=excluded.state,
                    total_length_km=excluded.total_length_km,
                    design_speed_kmph=excluded.design_speed_kmph,
                    terrain=excluded.terrain
                """,
                (
                    project["project_id"],
                    project["name"],
                    project["corridor_code"],
                    project["state"],
                    float(project["total_length_km"]),
                    float(project.get("design_speed_kmph", 100.0)),
                    project.get("terrain", "Plain"),
                    _utc_now(),
                ),
            )

    def list_projects(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
            return [dict(r) for r in rows]

    def add_document(self, doc: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO documents (doc_id, project_id, filename, category, stored_path, page_count, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc["doc_id"],
                    doc["project_id"],
                    doc["filename"],
                    doc["category"],
                    doc["stored_path"],
                    int(doc.get("page_count", 0)),
                    _utc_now(),
                ),
            )

    def list_documents(self, project_id: str | None = None) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if project_id:
                rows = conn.execute("SELECT * FROM documents WHERE project_id = ? ORDER BY created_at DESC", (project_id,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM documents ORDER BY created_at DESC").fetchall()
            return [dict(r) for r in rows]

    def save_observations(self, project_id: str, observations: list[dict[str, Any]]) -> None:
        now = _utc_now()
        with self.connect() as conn:
            for obs in observations:
                conn.execute(
                    """
                    INSERT INTO observations (id, project_id, category, severity, title, finding, evidence_json, requirement, suggested_action, confidence, status, notice, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        project_id=excluded.project_id,
                        category=excluded.category,
                        severity=excluded.severity,
                        title=excluded.title,
                        finding=excluded.finding,
                        evidence_json=excluded.evidence_json,
                        requirement=excluded.requirement,
                        suggested_action=excluded.suggested_action,
                        confidence=excluded.confidence,
                        status=excluded.status,
                        updated_at=excluded.updated_at
                    """,
                    (
                        obs["id"],
                        project_id,
                        obs["category"],
                        obs["severity"],
                        obs["title"],
                        obs["finding"],
                        json.dumps(obs.get("evidence", [])),
                        json.dumps(obs["requirement"]) if isinstance(obs.get("requirement"), dict) else str(obs["requirement"]),
                        obs["suggested_action"],
                        float(obs.get("confidence", 1.0)),
                        obs.get("status", "Pending officer review"),
                        obs.get("notice", "Machine-generated, for officer review."),
                        now,
                    ),
                )

    def list_observations(self, project_id: str | None = None) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if project_id:
                rows = conn.execute("SELECT * FROM observations WHERE project_id = ? ORDER BY id", (project_id,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM observations ORDER BY id").fetchall()
            result: list[dict[str, Any]] = []
            for r in rows:
                item = dict(r)
                item["evidence"] = json.loads(item.pop("evidence_json"))
                raw_req = item.get("requirement", "")
                if isinstance(raw_req, str) and raw_req.startswith("{"):
                    try:
                        item["requirement"] = json.loads(raw_req)
                    except json.JSONDecodeError:
                        pass
                result.append(item)
            return result

    def update_observation_status(self, obs_id: str, status: str, comment: str = "", actor: str = "officer") -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM observations WHERE id = ?", (obs_id,)).fetchone()
            if not row:
                return None
            old_status = row["status"]
            now = _utc_now()
            conn.execute(
                "UPDATE observations SET status = ?, updated_at = ? WHERE id = ?",
                (status, now, obs_id),
            )
            conn.execute(
                "INSERT INTO audit_log (project_id, observation_id, actor, action, old_status, new_status, comment, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (row["project_id"], obs_id, actor, f"status:{status}", old_status, status, comment, now),
            )
            updated = conn.execute("SELECT * FROM observations WHERE id = ?", (obs_id,)).fetchone()
            item = dict(updated)
            item["evidence"] = json.loads(item.pop("evidence_json"))
            raw_req = item.get("requirement", "")
            if isinstance(raw_req, str) and raw_req.startswith("{"):
                try:
                    item["requirement"] = json.loads(raw_req)
                except json.JSONDecodeError:
                    pass
            return item

    def log_audit(self, project_id: str, action: str, observation_id: str | None = None, comment: str = "", actor: str = "system") -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO audit_log (project_id, observation_id, actor, action, comment, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (project_id, observation_id, actor, action, comment, _utc_now()),
            )

    def list_audit_log(self, project_id: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT * FROM audit_log WHERE project_id = ? ORDER BY id DESC LIMIT ?",
                    (project_id, limit),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
            return [dict(r) for r in rows]

    def save_pipeline_status(self, run_id: str, project_id: str, stage: str, status: str, details: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO pipeline_runs (run_id, project_id, stage, status, details_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (run_id, project_id, stage, status, json.dumps(details), _utc_now()),
            )

    def list_pipeline_runs(self, project_id: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT * FROM pipeline_runs WHERE project_id = ? ORDER BY updated_at DESC LIMIT ?",
                    (project_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM pipeline_runs ORDER BY updated_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            result: list[dict[str, Any]] = []
            for r in rows:
                item = dict(r)
                item["details"] = json.loads(item.pop("details_json"))
                result.append(item)
            return result

    def get_document(self, doc_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM documents WHERE doc_id = ?", (doc_id,)).fetchone()
            return dict(row) if row else None


db = Database()
