# Integrated delivery verification

## Inputs and preservation

- Read exactly the preceding requests `final02/ctl/01.txt` through `04.txt` and verified outputs under `final02/energy`, `water`, `food` and `materials` for design context.
- Read the original `environmental-metabolism-modeling` skill, its `references/dtdl-export.md` and `references/model.json`; did not use the -v2 skill.
- Ran each predecessor's read-only `calculations.py --check`: energy 21, water 32, food 37, materials 35 local checks passed. Their existing limitations remained explicit.
- SHA-256 recheck of all 20 frozen input files in `source-provenance.json` passed after integrated work. No predecessor file was written.
- The delivered `model.json` byte hash equals the original skill model: `652aac6996f8cbdbdc77a48e93831b6f3721f512793ec7ef8d190d26f70cf3fe`.

## Reopened export and calculations

`python calculations.py --check` passed all 31 local checks. The check rebuilds from adjacent frozen snapshots and compares the reopened graph, ledger, calculations and validation JSON objects exactly. It checks IDs, names, labels, declared property/map structures, roles, endpoints, units, containment, indexes, ledger agreement and phase-aware numerical balances.

- 67 identifiable asset twins and 1 boundary; 323 relationships.
- 126 populated stock entries, 241 populated flow entries, 28 boundary exchanges.
- One definition for each requested system: energy, water, food and materials.
- Boundary membership includes all quantified on-site stocks and all flows touching on-site assets, including shared support assets; off-site recovery-chain internal transfers remain unindexed.
- Water/fire quantities that cannot be estimated are unresolved, not false zero transfers. The zero routine municipal KPI represents the explicitly absent domestic municipal supply, not zero fire demand.
- Known-term spatial energy residual: numerical roundoff, approximately zero MWh.
- Known-term spatial material/soil residual: numerical roundoff, approximately zero tonnes.
- Water service residual at the nonfood landscape delivery endpoint: approximately zero m3.
- Spatial water residual: +30 m3, explicitly incomplete landscape hydrology; other unmodeled surface exchanges also unresolved.
- Spatial food residual: -2,400 kg, explicitly incomplete crop biological formation.
- Construction carbon-impact and proposed certificate registers reconcile as digital accounting. No physical-atmosphere balance or completed retirement is claimed.

The independent daily water reconstruction reproduces all seven saved served fractions and opening tank states after internal allocation changes. Base service is 100%; adverse weather/demand cases remain reported as failures. Integrated energy is 131.070837%; the 1,050-yield/+10%-demand case is 104.325996% and fails. Construction diversion is 95.904006%.

A full reproduction into a separate new directory produced six semantically identical JSON files (`model`, `design-inputs`, `graph`, `ledger`, `calculations`, `validation`). A draft reproduction exposed an input-dictionary mutation; this was corrected by copying the food calculation snapshot before removing superseded summaries. The final reproduction and read-only check passed.

## PDF

- Generated the seven-page A4 `design-report.pdf` using the delivered ReportLab renderer.
- Reopened with PyMuPDF; all seven pages contain extractable text. Checked the principal 131.07%, 95.90%, 2,181 tCO2e and 104.33% statements against the JSONs.
- Rendered all seven pages through Poppler and visually reviewed each page. Headings, tables, land bar, energy chart, cistern plot, text and footers are readable with no clipped or overlapping content.
- PDF has no forms, JavaScript or encryption. PDF metadata timestamps can differ on regeneration; numerical/layout reproducibility is the relevant check.

## Limits of verification

These are local custom checks, not official DTDL-parser validation or successful Azure import. Microsoft Learn Explorer documentation was consulted only for DTDL v2 support and JSON import/review/save workflow. No official parser, Azure instance, site survey, weather calibration, structural analysis, water/food approval, costed procurement, waste receipt or carbon retirement was performed.

Construction and operation are separate windows within one explicit boundary period string, with per-quantity timing in the ledger. Commissioning/initial fills and operational replacement transients remain unresolved. Full biological, nutrient, atmospheric, construction-services and site hydrological conservation is incomplete. These limitations appear in the ledger and report, not only in this verification file.

All final deliverables are confined to `resume0557/integrated/`. GitHub publication and immutable-commit verification are the coordinator's next action; this agent did not publish or write to GitHub, Notion or Library.
