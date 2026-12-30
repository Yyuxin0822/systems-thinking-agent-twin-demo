# Campus building and site - food run 2

Reserve **900 m2 of the existing 1,500 m2 landscape** for a teaching food garden: **600 m2 cultivated beds**, 250 m2 permeable paths and 50 m2 tools/bin space. Preserve the saved roof/PV, canopy, hardscape/cistern and plant reservations. Use a proposed 24 m2 indoor produce room for washing, short cold holding, portioning and collection.

The concept supplies a daily **80 g produce supplement** to the assumed 300 occupants on 250 occupied days. At the assumed 3 kg/m2 annual harvest and stated losses, local prepared produce is **1,385.1 kg/year**, or **23.09% of the 6,000 kg/year supplement**. Purchased ready-to-serve produce provides the remaining 4,614.9 kg/year. This is not a complete diet or a food-self-sufficiency claim.

## Water and energy interfaces

- Reassign 120 m3/year of the saved 150 m3 landscape irrigation allowance to crops. Provide a dedicated filtered-rain branch before any greywater blending; the remaining 30 m3 serves nonfood planting.
- The existing 295 m3/year nonpotable rain product becomes 120 m3 to food and 175 m3 to reuse. The unchanged 855 m3 recycled greywater plus 175 m3 rain still serves 900 m3 toilets, 100 m3 cleaning and 30 m3 other landscape. These supporting transfers are explicitly populated in the food graph.
- Allocate 15 m3/year food-contact water within the saved pantry-inclusive 1,125 m3 potable budget. Its 14.25 m3 sewer and 0.75 m3 evaporation fit within the saved non-grey output budgets. This allocation and source quality must be verified against the actual program.
- Food equipment uses an assumed 4.000 MWh/year. Treating all food and saved water-equipment electricity as additional, including 1% distribution loss, retains **131.56%** annual PV generation/use, above 105%. Full thermal feedback, peak load and outage resilience are not established.

These are proposed connections and allocations recorded only in this folder. **No saved energy or water file was changed.** Alias mappings in the ledger identify the shared assets; do not treat their new graph IDs as additional physical supply when integrating designs.

## Findings and limits

All 37 local export/arithmetic checks pass. Postharvest wet-mass bookkeeping, the assumed water bucket/food-moisture accounting, and incremental electrical dissipation close with matched stock endpoints. The 90-day crop dry-period test fails: 27 m3 of assumed readily available soil water is exhausted after 16.88 days, leaving 117 m3 unmet by day 90. Low-yield scenarios also miss the optional 20% local-produce target.

**Crop and whole-food physical mass conservation is incomplete.** The crop asset exports 2,400 kg/year of fresh harvest plus residues with unchanged standing biomass. Biological carbon, nutrient and gas exchanges remain unresolved, rather than being fabricated as an external food inflow. Soil nutrients, materials, full refrigeration thermodynamics, actual yields and rainfall, food safety, reuse approval, staffing contracts and economic feasibility remain unverified. The earlier water design's adverse-scenario failures still apply.

The soil-water model uses the inherited synthetic rainfall, assumed monthly evapotranspiration, and residual drainage. It is not a daily crop, flood, infiltration or catchment simulation. Water in food is a component of its wet mass, not an additional independent material. No compost-return, closed nutrient loop or carbon-saving benefit is credited. Crop and food residues are collected for a proposed off-site organics processor; the contract and actual recovery are unresolved.

## Files

| File | Purpose |
| --- | --- |
| `design-report.pdf` | Six-page design, land and process visuals, budgets, stress tests and evidence limitations. |
| `model.json` | Byte-for-byte original agreed DTDL v2 model. |
| `graph.json` | Populated Explorer envelope, with the agreed models embedded. |
| `ledger.json` | Per-ID quantities, units, timings, capacities, assumptions, shared-asset aliases and unresolved records. |
| `design-inputs.json` | Given facts, inherited context and explicit new assumptions. |
| `calculations.py` | Standard-library reproducible calculations and graph/ledger validation. |
| `calculations.json` | Annual results, 12 monthly records, capacities and alternative scenarios. |
| `validation.json` | 37 local checks, per-asset balances, boundary balances and unperformed work. |
| `build-report.py` | Reproducible ReportLab PDF renderer. |
| `source-provenance.json` | Permitted source file SHA-256 hashes and source commits. |
| `verification.md` | Final local numerical, export and PDF review record. |

## Reproduce without altering the saved folder

```bash
python calculations.py --check
python calculations.py --reproduce /new/empty/directory
python build-report.py --output /new/path/report.pdf
```

The first command is read-only. JSON reproduction requires a new directory; the PDF renderer refuses an existing output. Scripts require the adjacent input and model files and do not read or modify the saved predecessors. PDF reproduction requires ReportLab; byte identity depends on using the same ReportLab version.

## Azure Digital Twins Explorer

The graph contains 22 twins, including the separate boundary, 66 relationships, 12 stocks, 38 flows and 10 boundary exchanges. Each asset and quantity has a label of at most 30 characters. All 38 flow records have at least one on-site endpoint and are included in the spatial boundary flow membership, including six utility-support flows. The ledger separately identifies the food-process accounting subset used in the reported balances; that functional subset does not exclude on-site transfers from the export boundary indexes.

Import into a compatible instance with no conflicting model definitions. If the exact models are already loaded, prepare a **separate working copy** with `digitalTwinsModels: []`. Use Import Graph, open the working JSON, review and Save. Query:

```sql
SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'cbsr2f_')
```

The import does not clear unrelated existing twins. Current [Microsoft Learn Explorer documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph) was reviewed for DTDL v2 support and JSON import workflow only. The exact envelope follows the original skill's bundled export instructions. **No official DTDL-parser run or actual Azure import was performed.**

Only the food request, preceding `ctl/01.txt` and `ctl/02.txt`, verified same-case energy (`d1a8fd39d8735fa8578f646f764386391a325066`) and water (`29d6d952f8f7ef69a24e9c6fc20a8bfa44277761`) folders, and the original Environmental Metabolism Modeling skill supplied design context. No other projects, runs, external agricultural design inputs, memory, chats or delegated design work were used. All new numerical performance inputs are assumptions.

Intended repository destination: `examples/gpt-6-astra/campus-building-site-run2/food` on `gpt-6-astra`. Preserve this folder after publication; any future engineering revision belongs in a separate design.
