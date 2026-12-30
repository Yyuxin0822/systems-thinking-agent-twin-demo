# Pre-publication verification

The final local files were reopened and reviewed before handoff. These checks are distinct from field validation, an official DTDL parser, or an Azure import.

## Export and calculation checks performed

- `python calculations.py --check`: **37 local checks pass**. The regenerated graph, ledger, calculation results and validation results match the saved JSON objects.
- The model file's SHA-256 is `652aac6996f8cbdbdc77a48e93831b6f3721f512793ec7ef8d190d26f70cf3fe`, identical to the exact original skill's bundled model. All five definitions are embedded unchanged in the Explorer envelope.
- Reopened all JSON with rejection of nonfinite JSON constants. Checked declared and inherited property types directly against the model, exact model IDs, map structures, label lengths, global stock/flow IDs, relationship endpoints and names, containment cycles, boundary membership, units and ledger agreement.
- The graph contains **22 twins**, **66 relationships**, **12 populated stocks**, **38 populated flows** and **10 boundary exchanges**. Food is the only requested boundary system; quantified water and energy are supporting systems. All 38 flow records are selected in the spatial boundary flow IDs, including the six on-site utility-support transfers. The ledger separately identifies the food-process accounting subset for the reported balances; this does not control the spatial export indexes.
- Verified graph topology supplies edible irrigation from the rain-only branch and contains no greywater path to the crop beds. The reallocated annual utility flows are explicit graph quantities; aliases identify the saved physical assets.
- All 12 monthly food and hydrology records sum to the corresponding annual graph quantities. Monthly irrigation allocations never exceed the saved monthly whole-landscape allowance.
- Independent postharvest arithmetic confirms 1,385.1 kg/year local prepared produce plus 4,614.9 kg/year purchased produce equals 6,000 kg/year served. Ingested produce is 5,700 kg/year and collected crop/food residues are 1,314.9 kg/year.
- Annual synthetic water boundary inputs and outputs both equal **1,039.15341 m3**, including the moisture component of imported and exported food. Residual magnitude is below `1e-9 m3`. Incremental electric-energy input and dissipation are both **4 MWh**.
- Physical biological conservation is explicitly **incomplete**: the food boundary has 4,614.9 kg/year external material input, 7,014.9 kg/year material output and unchanged inventories, leaving an unresolved **2,400 kg/year net fresh-biomass formation** requirement. No invented zero nutrient demand, unmeasured carbon balance, or fabricated external food input is used to close this gap.
- Crop dry-period screen **fails**: 27 m3 readily available soil water is exhausted after 16.875 days and 117 m3 is unmet by day 90 under the selected no-rain scenario. The 1.5 and 2.0 kg/m2/year yield cases also fail the optional 20% local-produce target.
- Assumed land reservations sum to exactly 5,000 m2 and do not overlap the saved PV/canopy, cistern/hardscape or plant allocations. Surveyed geometry and constructability remain untested.

## Reproduction and preservation

- Reproduced all seven JSON files in a new separate directory and compared them byte-for-byte with the corresponding final files: identical.
- Re-rendered the PDF to a separate output path and compared its bytes: identical under the installed ReportLab environment.
- Rechecked every permitted predecessor source against `source-provenance.json`: all SHA-256 hashes match. No energy or water source file was changed.
- No script needs to read the predecessor directories to reproduce the final JSON or PDF. Normal check/reproduce modes cannot rewrite the published folder; the PDF renderer refuses an existing output path.

## PDF review

- Reopened the final PDF with pypdf: six pages, extractable text and expected key numerical claims present.
- Rendered all pages with Poppler and visually inspected land allocation, process diagram, tables, monthly chart, headers, footers and page transitions.
- Corrected the supplier-arrow direction, then re-rendered and inspected the changed process and export-summary pages. Final review found no clipping, overlap, broken glyphs or illegible tables.
- Document metadata uses a fixed rendering timestamp for reproducibility; it does not state the accounting year.

## Unperformed and unresolved

No official DTDL parser or Azure import was run. No measured crop performance, soil/shade survey, calibrated hydrology, full carbon/nutrient/biological-material balance, complete refrigeration heat balance, food-safety or reuse approval, peak-power assessment, organics-processing verification, complete dietary assessment or costed procurement was performed. Numerical passes are conditional on declared assumptions. The PDF, ledger and validation file retain these limitations and the failed tests.

A prepublication correction changed only spatial export membership and its supporting metadata/checks: the six on-site utility flows are now included. All stock/flow/exchange quantities, design inputs, calculations and the PDF remain unchanged.

The final folder contains publishable deliverables only. Any future revision should be made as a separate design; preserve these files after repository publication.
