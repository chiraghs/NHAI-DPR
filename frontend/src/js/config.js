export const API_BASE = "http://localhost:8000/api/v1";

// DEMO DATA ONLY — not derived from any restricted NHAI DPR document.
export const DEFAULT_OBSERVATIONS = [
  {
    id: "DEMO-0001",
    category: "Technical schedule",
    severity: "Major",
    severity_basis: "DEMO DATA: Set to Major because chainage mismatch exceeds configured 25 m tolerance.",
    title: "[DEMO DATA] Bridge chainage mismatch",
    finding: "Schedule lists Minor Bridge at 45+200; GAD shows 45+320.",
    evidence: [
      { doc: "DEMO_TechSchedule.pdf", page: 4, chapter: "Structures Schedule", ref: "Table 2, row 7", value: "45+200", bbox: [112.4, 340.0, 298.6, 358.2] },
      { doc: "DEMO_GAD_12.pdf", page: 1, chapter: "Title Block", ref: "Title block", value: "45+320", bbox: [410.0, 680.5, 535.2, 702.0] },
    ],
    requirement: {
      type: "pending_verification",
      text: "Clause reference pending verification",
      source_ref: null,
      verified: false,
    },
    suggested_action: "Reconcile with survey; correct the schedule or drawing.",
    confidence: 0.93,
    status: "Pending officer review",
    generated_by: "rule",
  },
  {
    id: "DEMO-0002",
    category: "BOQ & Estimate",
    severity: "Critical",
    severity_basis: "DEMO DATA: Set to Critical because line-item discrepancy exceeds Rs. 50 lakh threshold.",
    title: "[DEMO DATA] BOQ line-item arithmetic mismatch",
    finding: "Item 4.02 (DBM): 12,400 cum × ₹8,450 = ₹10,47,80,000, but stated amount is ₹11,47,80,000.",
    evidence: [
      { doc: "DEMO_BOQ_Civil.pdf", page: 11, chapter: "Bituminous Works", ref: "Item 4.02, row 14", value: "qty=12400, rate=8450, amount=114780000", bbox: [72.0, 412.0, 520.0, 430.0] },
    ],
    requirement: {
      type: "internal_consistency",
      text: "BOQ line-item arithmetic (qty × rate = amount)",
      source_ref: "XL-001",
      verified: false,
    },
    suggested_action: "Recalculate line-item amount and revise BOQ abstract.",
    confidence: 0.99,
    status: "Pending officer review",
    generated_by: "rule",
  },
];
