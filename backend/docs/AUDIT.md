# NHAI-DPR Structure & Compliance Audit

## Structure Lock Compliance

All code resides strictly within the locked `NHAI-DPR/` layout:

- **Frontend:** `frontend/index.html`, `frontend/src/styles/main.css`, `frontend/src/js/{main,config,api,evidence}.js`
- **Backend:** `backend/app/{api/v1,core,ingest,extract,normalize,entities,rules,knowledge,llm,observations,export}`
- **New files added inside allowed structure:**
  - `backend/app/extract/kmz_extractor.py` — zipfile + xml.etree alignment LineString haversine length
  - `backend/requirements-ocr.txt` — optional `pytesseract` + `pillow` (not in `requirements.txt`)
  - `backend/tests/test_ocr.py` — synthetic OCR & disabled-path tests
- **Tests, Scripts & Docs:** `backend/tests/`, `backend/scripts/`, `backend/docs/`, `backend/samples/outputs/`

## Step 0 Formula Reference Audit (Structure Only — No Cell Values Logged)

Verified against local sample workbook headers and formulas only:

- **`Abs-MCW(RE)`** (header row 5: `A=Sr. No., B=Quantity, C=Unit., D=Reference, E=Description of Items, F=Rate, G=Unit., H=Amount`):
  - `Col A`: links to `'Mes-MCW(RE)'!A8`, `'Mes-MCW(RE)'!A34`, or `=+A7+1`
  - `Col B`: quantity links to `'Mes-MCW(RE)'!I32`, `'Mes-MCW(RE)'!I56`, etc.
  - `Col C`: unit links to `'Mes-MCW(RE)'!J32`, etc.
  - `Col D`: `=INDEX(RA!$A$4:$A$170,MATCH(F6,RA!$C$4:$C$170,0),1)` (Rate Analysis lookup)
  - `Col E`: item description links to `'Mes-MCW(RE)'!B8`, etc.
  - `Col F`: named rate references (e.g. `Excavation_Road_OrdinaryRock`)
  - `Col G`: unit mirror `=+C6`
  - `Col H`: line-item amount `=F6*B6` (`Rate * Quantity`)
- **`Mes-MCW(RE)`** (header row 6: `A=S. No., B=Description of Item, E=Nos, F=Length in m, G=Width in m, H=Depth in m, I=Quantity, J=Unit`):
  - `Col C`, `Col F`, `Col G`: reference `'Lane Configuration'` (e.g. `E9`, `AI9/2`)
  - `Col H`: references `'MCW VOL'!M3` or computed cross-section area formulas
  - `Col I`: `=+PRODUCT(D10:H10)` (quantity product)
- **`RECAP (HAM)`** (header row 3: `A=Sr. No., B=Description, C=Amount (Rs.), D=Amount (Rs. Cr.), F=Old Amount, G=Diff, I=Old Amount RA, J=Diff`):
  - `Col B`, `Col C`: link to component `Abs-*` / `Mes-*` sheets (e.g. `=+'Abs-MCW(RE)'!G26`)
  - `Col D`: `=+C4/10^7` (Rs. to Rs. Cr. conversion)
  - `Col G`, `Col J`: difference formulas (`=+C4-F4`, `=+C4-I4`)

## Curve Reports Workbook Audit (`Curve Reports NH-753B.xlsx`, Headers Only)

- **`HCR `** (header row 3): `H=Radius`, `I=Transition Length`, `J=Start Station`, `K=End Station`, `M=Design Speed`, `N=Super Elevation`, `P=Type`, `Q=Length`
- **`HCR Data `**: `C=Type`, `G=Length`, `J=Radius`, `P=Start Station`, `Q=End Station`, `R=Deflection Angle (d)`
- **`VCR`** (header row 2): `B=PVI Station`, `C=PVI Elevation`, `D=Grade In`, `E=Grade Out`, `F=A`, `G=Profile Curve Type`, `H=K Value`, `I=Design Speed`, `K=Profile Curve Length (m)`

## Data Restriction & Governance

- Sample DPR documents are restricted and excluded via `.gitignore` (`data/`, `inventory.py`, `peek.py`, `peek_pp.py`, `*.findings.json`).
- All machine-generated outputs carry the notice: *"Machine-generated, for officer review."*
- Officer review actions (`Accepted`, `Rejected`, `Edited`, notes) are persisted to SQLite (`audit_log` table).
