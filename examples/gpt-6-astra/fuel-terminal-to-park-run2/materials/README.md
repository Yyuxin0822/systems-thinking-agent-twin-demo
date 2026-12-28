# Fuel terminal to park - materials, run 2

Fixed planning-level design generated on 2026-12-28 from the user prompt and the invoked Environmental Metabolism Modeling skill only. This directory is the requested immutable run record; revisions belong in a new run directory.

Read **[design-report.pdf](design-report.pdf)** for the design explanation, diagrams, assumptions, balance findings and unresolved decisions.

## Modeled design

Retain the tank terraces and minimize earthworks. Allocate 4,000 m2 to dry-laid reclaimed paving, 14,000 m2 to raised planted terraces, and 8,000 m2 to a restricted rock/shore buffer pending investigation. No original contaminated soil is used as backfill. The planting and paving layer depths are material takeoff assumptions, not approved contamination caps.

The provisional 70% qualified-product yield gives **1,015 t of onsite rubble reuse**, with **435 t** routed to an offsite receiving facility pending classification. Add **6,269 t of secondary/reused imports** to install **7,284 t** of subbase, bedding, reclaimed pavers and recovered growing medium.

`1,450 t opening rubble + 6,269 t imports = 7,284 t closing installations + 435 t exports`

The tracked package closes numerically. Its modeled secondary/reused share is 100%, and onsite rubble supplies 13.93% of its mass. These are conditional scenario results. They do not establish whole-park recycled content, safe reuse, actual site-wide physical closure, or carbon savings. The proposed >=95% whole-park recycled/reused target remains unresolved because isolation, drainage, remediation, amenities and other construction quantities are unknown. At zero usable rubble, the plan requires 1,080 t of imported secondary subbase and exports all 1,450 t of rubble; the safety gate does not depend on meeting a reuse target.

## Files

| File | Purpose |
| --- | --- |
| `design-report.pdf` | Main illustrated design report |
| `model.json` | Unchanged five-interface DTDL v2 model bundled with the invoked skill |
| `graph.json` | Explorer envelope with embedded models, 13 asset twins and one boundary, populated stock and flow maps |
| `ledger.json` | Quantity timing/provenance, assets, assumptions, capacities, missing quantities and decision gates |
| `calculations.py` / `calculations.json` | Reproducible arithmetic, base takeoff and sensitivity scenarios |
| `material-takeoff.csv` | Four layered material packages; layer areas overlap, final surface areas do not |
| `verify.py` / `validation.json` | Independent local schema, graph/ledger and tracked balance checks |
| `make_report.py` | Report source; requires ReportLab |
| `design-inputs.md` | Exact prompt, permitted input scope and source provenance |
| `manifest.json` | SHA-256 file checksums for the fixed delivery, excluding the manifest itself |

The period begins after demolition rubble is produced and ends at installed-material handover. There are no invented calendar dates. Units `t` are totals over this period, with a common dry-equivalent design basis; actual moisture and weigh-ticket reconciliation remain unresolved. Supplier/receiving stocks represent this project's allocated lots, not entire facility inventories.

## Reproduce and inspect

Work in a **copy**, keeping this committed record unchanged:

```text
python calculations.py
python verify.py
python make_report.py
```

The first two scripts use Python's standard library. The report script requires ReportLab. `model.json` must remain alongside them. Sensitivity scenarios refer to the same physical assets and quantities; only the 70% base scenario is exported to `graph.json`. Do not sum scenario values together.

## Azure Digital Twins Explorer

The graph contains all five bundled model definitions. Upload them together using `model.json` if not loaded, then import `graph.json` in Twin Graph, review its preview and select Save. Existing definitions with the same IDs must exactly match; no model deletion or migration was performed. Import does not clear unrelated twins. Run `SELECT * FROM digitaltwins` to inspect all twins; this run's IDs begin with `ftp2_`.

For a scoped asset-and-boundary list, use the explicit ID query in `design-inputs.md`. Local checks are not official DTDL parser validation or a successful Azure import; neither was performed.

Export workflow checked against [Microsoft's current Explorer documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph), accessed 2026-12-28. This was an implementation reference only, not a design input.

## Required gates

Qualify rubble and secondary imports by segregated lot; crushing does not remove contamination. Approve remediation/isolation and controlled drainage before installation or public access. Check coastal exposure, structural loads, retaining works, accessibility and growing-medium suitability. Resolve the restricted zone independently. Actual usable rubble may be zero; excluded material is not automatically hazardous waste or recyclable material. Record its assessed destination without double-counting diversion.
