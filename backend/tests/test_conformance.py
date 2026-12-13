import json
import tempfile
from pathlib import Path

from app.core.db import db
from app.export.csv_exporter import export_observations_csv
from app.export.exporter import export_observations_json
from app.ingest.pipeline import run_dpr_pipeline
from app.llm.grounding import extract_numeric_tokens
from app.observations.builder import maybe_reword_with_llm
from app.observations.models import EvidenceItem, Observation, Requirement
from app.rules.crossdoc import check_alignment_length
from scripts.make_synthetic_dpr import build_synthetic_extended_workbook, generate_synthetic_pdfs

ALLOWED_SEVERITIES = {"Critical", "Major", "Minor", "Advisory"}
ALLOWED_REQ_TYPES = {"internal_consistency", "cross_document", "code_clause", "pending_verification"}


def test_conformance_on_synthetic_pipeline_output() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        files = generate_synthetic_pdfs(tmp / "pdfs")
        files.append(build_synthetic_extended_workbook(tmp / "synthetic_cost.xlsx"))

        project_id = "TEST-CONFORMANCE"
        observations = run_dpr_pipeline(project_id, files)
        assert observations, "Expected synthetic pipeline to produce observations"

        # Include Advisory check (AL-001 within 1x..2x tolerance)
        advisory_obs = check_alignment_length(
            kmz_length_m=10300.0,
            kmz_doc="synth.kmz",
            placemark_name="Main Alignment",
            stated_length_m=10000.0,
            stated_doc="ScheduleA.pdf",
            stated_page=1,
            stated_bbox=[10.0, 20.0, 100.0, 40.0],
        )
        assert any(o.severity == "Advisory" for o in advisory_obs)

        for obs in observations:
            assert len(obs.evidence) >= 1, f"{obs.id} missing evidence"
            for ev in obs.evidence:
                assert ev.doc and ev.page >= 1 and ev.value and ev.chapter

            assert obs.requirement.type in ALLOWED_REQ_TYPES
            if obs.requirement.type == "code_clause":
                assert obs.requirement.verified is True
            assert obs.severity in ALLOWED_SEVERITIES
            assert obs.severity_basis.strip(), f"{obs.id} missing severity_basis"
            assert obs.suggested_action.strip(), f"{obs.id} missing suggested_action"
            assert obs.status == "Pending officer review"
            assert obs.generated_by in {"rule", "llm"}
            assert obs.notice == "Machine-generated, for officer review."

        # Verify audit_log records reviewer, timestamp, old_status, new_status, comment
        target = observations[0]
        updated = db.update_observation_status(target.id, "Accepted", comment="Verified manually", actor="officer_1")
        assert updated is not None
        audit_rows = db.list_audit_log(project_id=project_id, limit=5)
        review_row = next(r for r in audit_rows if r["observation_id"] == target.id)
        assert review_row["actor"] == "officer_1"
        assert review_row["old_status"] == "Pending officer review"
        assert review_row["new_status"] == "Accepted"
        assert review_row["comment"] == "Verified manually"
        assert review_row["created_at"]

        # Verify exports carry the machine-generated notice
        json_path = export_observations_json(observations, str(tmp / "out.json"))
        json_data = json.loads(json_path.read_text(encoding="utf-8"))
        assert json_data["notice"] == "Machine-generated, for officer review."

        csv_path = export_observations_csv(observations, str(tmp / "out.csv"))
        csv_text = csv_path.read_text(encoding="utf-8")
        assert "Machine-generated, for officer review." in csv_text


def test_llm_reword_grounding_fallback() -> None:
    obs = Observation(
        id="OBS-G-001",
        category="Technical schedule",
        severity="Major",
        severity_basis="Test basis",
        title="Bridge chainage mismatch",
        finding="Schedule lists Minor Bridge at 45+200; drawing shows 45+320.",
        evidence=[
            EvidenceItem(doc="Sched.pdf", page=4, chapter="Structures", ref="T2", value="45+200"),
            EvidenceItem(doc="GAD.pdf", page=1, chapter="Title", ref="TB", value="45+320"),
        ],
        requirement=Requirement(type="pending_verification", text="Clause reference pending verification"),
        suggested_action="Reconcile with survey.",
    )
    # Ungrounded hallucinated number must fall back to rule wording
    reworded_bad = maybe_reword_with_llm(obs.model_copy(deep=True), lambda _t: "Mismatch at 45+200 vs 99+999.")
    assert reworded_bad.generated_by == "rule"
    assert "99+999" not in reworded_bad.finding

    # Grounded wording succeeds and flips generated_by to "llm"
    reworded_ok = maybe_reword_with_llm(obs.model_copy(deep=True), lambda _t: "Minor Bridge at 45+200 differs from 45+320.")
    assert reworded_ok.generated_by == "llm"
    assert extract_numeric_tokens(reworded_ok.finding) <= {"45+200", "45+320"}
