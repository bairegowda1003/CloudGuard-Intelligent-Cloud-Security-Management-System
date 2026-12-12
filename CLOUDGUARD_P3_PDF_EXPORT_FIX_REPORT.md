# CloudGuard — P3 PDF Export Formatting Fix Report

## 1. Root Causes Identified

Inspection of [`ReportsPage.tsx`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/pages/ReportsPage.tsx), [`AppLayout.tsx`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/components/layout/AppLayout.tsx), [`dialog.tsx`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/components/ui/dialog.tsx), and [`index.css`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/styles/index.css) identified four layout/print CSS issues causing an unnecessary blank second page during browser Print / Save as PDF:

1. **Unreset `min-height: 100svh` & `min-h-screen` Flex Wrappers in `@media print`:**
   `html, body, #root` had `min-height: 100svh`, and `AppLayout` used `flex min-h-screen` with `main` padding (`p-4 sm:p-6 lg:p-7`). In Chromium Print-to-PDF, a flex layout with `100vh`/`100svh` minimum height plus container padding overflows past Page 1 even when visible content fits on Page 1, generating an empty Page 2.
2. **Radix Dialog Portal Overlay Triggered by `Export PDF`:**
   Previously, clicking `Export PDF` on a report card called `setSelectedReport(report)` right before `window.print()`, opening a Radix `<Dialog>` portal (`fixed inset-0` overlay + backdrop at the end of `<body>`) without `.cg-no-print`, contributing full-viewport overlay height during print.
3. **Screen Cards Printed Above `.print:block` + Unreset Dark Theme CSS Variables:**
   The 3 screen summary cards lacked `cg-no-print`, and `@media print` did not override `--cg-*` CSS variables to light paper values when Dark theme was active.
4. **Missing Print Pagination Rules (`@page`, `thead`, `break-inside`):**
   There was no `@page` margin rule, repeating table header rule (`thead { display: table-header-group }`), or row break protection (`break-inside: avoid`).

---

## 2. Files Modified

1. [`frontend/src/styles/index.css`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/styles/index.css)
   - Added `@page { size: auto; margin: 10mm 12mm; }` inside `@media print`.
   - Reset `html, body, #root` (`min-height: 0 !important; height: auto !important; margin: 0 !important; padding: 0 !important; overflow: visible !important;`) and set light paper values for `--cg-*` CSS variables.
   - Hid `[data-radix-portal]` alongside `aside`, `header`, and `.cg-no-print`.
   - Reset `.cg-app-shell`, `.cg-app-content`, `.cg-app-main`, and `.cg-app-container` to `display: block !important; min-height: 0 !important; height: auto !important; padding: 0 !important; margin: 0 !important; max-width: none !important; overflow: visible !important;`.
   - Added `.cg-print-report` print table pagination helpers (`thead { display: table-header-group; }`, `tr, .cg-print-section { break-inside: avoid; }`, `h1, h2, h3 { break-after: avoid; }`) with zero forced page breaks.

2. [`frontend/src/components/layout/AppLayout.tsx`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/components/layout/AppLayout.tsx)
   - Added semantic layout hooks (`cg-app-shell`, `cg-app-content`, `cg-app-main`, `cg-app-container`) for clean `@media print` resets while keeping screen layout unchanged.

3. [`frontend/src/components/ui/dialog.tsx`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/components/ui/dialog.tsx)
   - Added `cg-no-print` to `DialogPrimitive.Overlay` and `DialogPrimitive.Content` so open preview modals never render into PDF prints.

4. [`frontend/src/pages/ReportsPage.tsx`](file:///C:/Users/BAIRE%20GOWDA/Downloads/CLOUDGUARD/frontend/src/pages/ReportsPage.tsx)
   - Separated `printReport` state from `selectedReport` (preview dialog) so clicking **Export PDF** prints cleanly via `requestAnimationFrame` without popping open a modal behind the print sheet.
   - Marked screen summary strip and container margins with `cg-no-print` / `print:space-y-0`.
   - Built a unified `.cg-print-report` sheet displaying header metadata (`generated_at`, `generated_by`, environment, cloud connection status), fixed 3-column summary cards, and report-specific tables with compact print spacing (`text-[11px]`, `py-1 px-2`) and natural page flow (no forced page breaks).
   - Preserved all report metrics, API calls, and CSV export (`buildCsvContent` / `handleExportCsv`) unchanged.

---

## 3. Verification Performed

- **TypeScript Check:** `cd frontend; npm run typecheck` (`tsc --noEmit`) → **PASS** (exit code `0`).
- **Production Build:** `cd frontend; npm run build` (`tsc -b && vite build`) → **PASS** (`dist/` built in `10.01s`, exit code `0`).
- **Compiled CSS Inspection:** Verified `@page`, `@media print`, `.cg-app-shell`, `.cg-print-report`, `[data-radix-portal]`, and `min-height:0!important` exist in `frontend/dist/assets/index-B-4Y-UzY.css`.
- **Backend API & Auth Integrity Check:**
  - Unauthenticated `GET /api/reports/overview` → `401` (**PASS**).
  - Authenticated `GET /api/reports/overview` → `200` (`resources=14`, `findings=12`) (**PASS**).
- **No Unintended Changes:** Backend code, SQLite database records, CSV export logic, P1 CORS, and P2 JWT authentication were untouched.
- **Manual Browser Print Spot-Check Note:** Browser Print / Save-as-PDF preview (`Ctrl+P` / **Print / Save Executive PDF** / **Export PDF**) should be spot-checked manually in Chrome/Edge to confirm Page 2 is no longer emitted and CSV export continues downloading cleanly.
