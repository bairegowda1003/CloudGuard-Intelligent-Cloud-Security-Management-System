# CLOUDGUARD – P7 REMEDIATION CONSISTENCY FIX REPORT

## 1. Overview
Implemented the approved fixes from the P7 read-only consistency investigation (`CG-ENG-STO-001-001` & `REM-007`) while preserving all existing P1–P7 functionality, `LOCAL_SIMULATION` boundaries, historical evidence, and existing SQLite records (`REM-007` retained as `PENDING` without deletion or silent auto-rejection).

---

## 2. Files Changed

### Backend
- `backend/app/services/remediation_guidance_service.py`:
  - Added status guard inside `propose_remediation_for_finding(...)` returning **HTTP 409 Conflict** (`"Cannot propose remediation for finding ... because its status is RESOLVED / ACCEPTED RISK. No new remediation proposal is needed."`) before inserting any `RemediationAction` or `AuditLog`.
  - Added `_is_configuration_already_compliant(...)` returning `is_already_compliant` in `build_finding_guidance(...)` by comparing `current_configuration` against `recommended_configuration`.
- `backend/app/schemas/remediation.py`:
  - Added `is_already_compliant: bool = False` to `RemediationGuidanceOut`.
- `backend/app/api/routes/remediations.py`:
  - Prevented approving (`POST /api/remediations/{id}/decision` with `decision="APPROVED"`) or running simulated apply (`POST /api/remediations/{id}/apply-simulation`) when the linked finding is `RESOLVED` or `ACCEPTED_RISK` (**HTTP 409 Conflict**).
- `backend/tests/test_remediation_guidance.py`:
  - Added `test_resolved_and_accepted_risk_findings_block_proposals_and_preserve_evidence`.

### Frontend
- `frontend/src/types/api.ts`: Added `is_already_compliant?: boolean` to `RemediationGuidance`.
- `frontend/src/components/findings/FindingDetailDialog.tsx`:
  - Disabled **Propose Remediation** when `finding.status` is `RESOLVED` or `ACCEPTED_RISK`.
  - Displayed `"This finding is already resolved. No new remediation proposal is needed."` (and equivalent `ACCEPTED_RISK` message).
  - Renamed the evidence heading for resolved findings to `"Historical Detection Evidence (At Time of Detection)"` without modifying or removing stored evidence.
  - Added `"Already Compliant"` badge when `guidance.is_already_compliant` is true.
- `frontend/src/pages/RemediationPage.tsx`:
  - Displayed linked `Finding` status badge on remediation cards and inside the Preview modal.
  - Added `"Finding Resolved – No Action Needed"` warning badge and explanatory note when `item.finding_status === "RESOLVED"`.
  - Disabled `Approve`, `Reject`, and `Apply Simulated Fix` controls for proposals linked to `RESOLVED` / `ACCEPTED_RISK` findings while preserving existing `REM-007` history intact.

---

## 3. Database Preservation
- **Zero schema migrations / zero destructive operations.**
- Existing record `REM-007` remains `PENDING` in SQLite linked to `RESOLVED` finding `CG-ENG-STO-001-001`, displays `"Finding Resolved – No Action Needed"` in the Remediation Centre, and blocks further state-mutating actions via both UI controls and backend `409 Conflict` checks.
- Original historical detection evidence (`public_access_blocked: false`, `acl: "public-read"`) on `CG-ENG-STO-001-001` remains preserved verbatim.

---

## 4. Verification & Test Results

1. **Backend Unit & API Test Suite** (`python -m unittest discover -s tests -v`):
   - **36 / 36 tests passed** (`5.108s`), verifying:
     - `RESOLVED` finding proposal returns `409`, creates zero `RemediationAction` rows and zero `AuditLog` events.
     - `ACCEPTED_RISK` finding proposal returns `409`, creates zero `RemediationAction` rows and zero `AuditLog` events.
     - Existing `OPEN` finding proposal creation, duplicate-pending `409`, approval, rejection, simulated apply, and `AuditLog` creation remain fully functional.
     - Approving a pre-existing `PENDING` remediation linked to a `RESOLVED` finding returns `409`.
     - Historical evidence on `CG-ENG-STO-001-001` stays intact while `is_already_compliant` reports `True`.
2. **Frontend TypeScript & Production Build**:
   - `npm run typecheck` (`tsc --noEmit`): exited `0`.
   - `npm run build` (`tsc -b && vite build`): exited `0` (`2479` modules built in `22.28s`).
3. **Live API & Headless Chrome Verification (`127.0.0.1:8000` & `127.0.0.1:5180`)**:
   - Confirmed live API returns `409 Conflict` when proposing on `CG-ENG-STO-001-001` (`RESOLVED`) or approving `REM-007`, while `OPEN` findings retain guidance and proposal workflow.
   - Verified in headless Chrome across Light & Dark themes:
     - `CG-ENG-STO-001-001` dialog renders `"This finding is already resolved. No new remediation proposal is needed."`, `"Historical Detection Evidence (At Time of Detection)"`, `"Already Compliant"`, and a disabled Propose button.
     - `REM-007` card renders `"Finding Resolved – No Action Needed"` with disabled `Approve` and `Reject` buttons while preserving history.
     - `OPEN` findings continue showing active remediation guidance and proposal workflow with zero console exceptions.

---

## 5. Remaining Limitations
- Pre-resolution obsolete `PENDING` records such as `REM-007` created prior to this fix remain visibly flagged as `"Finding Resolved – No Action Needed"` rather than auto-mutated, maintaining strict audit non-repudiation.
