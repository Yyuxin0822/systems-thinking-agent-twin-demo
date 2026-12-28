# Garden lake shoreline - habitat

Fixed conceptual design prepared from the supplied prompt and the invoked Environmental Metabolism Modeling skill. Read **[design-report.pdf](design-report.pdf)** for the illustrated design and its limitations.

The proposed package restores **7.36 km (80%)** of the 9.2 km shoreline with a landward shallow bench, gentler native-planted bank and upper meadow buffer. The remaining **1.84 km is deferred** for reach-specific design and receives no restoration or erosion-reduction credit. A **460 m pilot is included** within the proposed package.

At the assumed 2 m bank height, the section needs a **14.5 m landward corridor (10.672 ha)** and exports **84,272 m3 of original in-situ-equivalent soil**. This footprint and receiving capacity are unverified. The site may not accommodate the scheme; survey and pilot gates must precede expansion.

The commissioning inventory includes 239,145 accepted native planting units, 3,680 nominal 2 m toe modules, and 66,762 m2 of gross erosion-blanket product. Those quantities are conditional takeoffs. Erosion reduction, native cover and lake-water improvement remain **unresolved**, with explicit targets and monitoring in the ledger and report. No nutrient-removal rate or whole-lake treatment capacity is claimed.

## Deliverables

| File | Purpose |
| --- | --- |
| `design-report.pdf` | Illustrated design, quantities, trade-offs, targets and decision gates |
| `model.json` | Unchanged bundled DTDL v2 definitions |
| `graph.json` | Explorer export with populated assets, stocks, flows and scope |
| `ledger.json` | Assumptions, timing, units, asset roles, targets and explicit unknowns |
| `calculations.py`, `calculations.json` | Reproducible geometry, takeoff and reference-inventory balances |
| `quantity-schedule.csv` | Machine-readable base takeoff |
| `validate.py`, `validation-results.json` | Independent local checks and findings |
| `make_report.py` | Reproducible PDF source; requires Matplotlib |
| `design-inputs.md` | Exact prompt, input restriction, accounting and Azure notes |
| `manifest.json` | SHA-256 delivery-file checksums, excluding itself |

## Review and reproduction

The committed run must remain unchanged. Reproduce in a **copy**:

```text
python calculations.py
python validate.py
python make_report.py
```

The calculations and validator use the Python standard library; report generation uses Matplotlib. The four numeric inventories reconcile independently by system. No unlike units are added. This verifies bookkeeping, not physical ecosystem closure, bank stability, plant survival or water-quality performance. See the validation report for exact checks and limits.

The boundary period runs from preconstruction to commissioning; dates and duration are unspecified. Ecological targets refer to later growing seasons and are not modeled stock changes. Zero opening inventory applies only to new installations and project-allocated receiving lots. Existing lake water, nutrient, sediment and biomass stocks are not zeroed.

## Explorer import

The export embeds all five bundled model definitions. Upload `model.json` together if the models are absent, then import `graph.json` in Azure Digital Twins Explorer, inspect the preview and select Save. Existing same-ID models must match. No migration or deletion is authorized or performed. Import does not clear unrelated twins. Use the `glh_` ID query in `design-inputs.md` to inspect this run.

Local schema and inventory checks were performed. Official DTDL-parser validation and Azure import were not performed. The [current Explorer workflow](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph) was checked as an implementation reference only.

## Conditions before implementation

Confirm land and bathymetric fit, native species provenance and hydroperiod, bank/toe stability under waves and ice, water-quality sources, soil acceptance and haul access, permissions, seasonal habitat protections and public access. Provisional coir-type toe modules are not retaining walls. If the survey or pilot changes the design, record a new run instead of editing this one.
