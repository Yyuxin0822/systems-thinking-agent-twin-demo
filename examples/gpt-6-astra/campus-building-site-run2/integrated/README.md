# Campus building and site — integrated run 2

The combined concept serves the same 3,400 m2 building and 5,000 m2 site using one shared asset graph. It retains 300 kWp PV, the 470 m3 rainwater cistern, dedicated rain/greywater trains, 900 m2 of garden including 600 m2 crop beds, and the selected lower-carbon hybrid structure. All numerical performance is assumption-based, not measured achievement.

| Goal | Integrated base design |
| --- | --- |
| Energy generation at least 105% of annual site use | 362.877 / 276.856 MWh = **131.07%** |
| 100% routine water demand without municipal water | **2,275 m3/year served**; fire exception separately unresolved |
| Set aside on-site food-growing land | **900 m2 garden**, including **600 m2 beds** |
| Construction waste diversion at least 92% | **95.90%**: 84.021 t recovered / 87.610 t discards |
| Minimize construction carbon and offset the remainder | Lowest of three assumed options: **1,465.396 tCO2e** A1-A5; **2,181 tCO2e** proposed retirement budget; **not retired** |

## Integrated connections and tradeoffs

- Use one switchboard and one hot-water tank, combining their electricity, heat and water records. The materials assemblies represent the same operational equipment; they do not create extra installed assets or extra supply.
- Add 2.982 MWh/year dedicated water electricity and 4.000 MWh/year food electricity conservatively to the original load budget. Model 6.282 MWh of additional indoor electric heat, adding 1.335 MWh cooling electricity and displacing 0.314 MWh heating electricity. Include 1% electrical distribution loss and inverter loss in the primary denominator.
- Split the existing 295 m3/year filtered nonpotable rain product before greywater blending: 120 m3 to food irrigation and 175 m3 to reuse. Combined with 855 m3 recycled greywater, the reuse system serves 900 m3 WC, 100 m3 cleaning and 30 m3 other landscape demand. No greywater is credited for edible crops.
- Allocate 15 m3 food washwater inside the existing pantry-inclusive 1,125 m3 potable budget, with its sewer and evaporation outputs moved out of the other-fixture totals. Food-room wastewater does not enter greywater collection.
- Retain the original land and capital allowances. The 900 m2 garden is inside the previous 1,500 m2 landscape. Roof, buried cistern and indoor reservations are nested, not additional ground area. The 288 t garden-soil stock is part of the 900 t retained excavation soil.
- Raise the proposed retirement budget from 1,832 to 2,181 tCO2e to cover the saved 2,180.001 tCO2e high-case estimate. Actual verified retirement with serial-specific evidence and final true-up remains mandatory and unresolved.

The integrated energy load exposes a tradeoff: **1,050 kWh/kWp PV yield with 10% higher demand gives 104.33%, failing 105%**. The lower-yield and 30%-higher-demand cases also fail. No added PV or unverified load-displacement credit is used simply to hide those failures.

The water service model still passes the base and selected 90-day dry case, but 600 mm, 900 mm with 25% greater demand, and the 120-day dry gap fail. Its service test does not establish crop survival: the food screen exhausts available soil water after 16.88 dry days and has a 117 m3 deficit at day 90. Reduce cropping and substitute purchased produce rather than using municipal water or sacrificing potable protection.

## Scope, balances and unresolved evidence

The one boundary explicitly contains two separate accounting windows: construction C0-C1 and a later representative 365-day operating year O0-O1. Per-ID ledger fields distinguish phase, units and timing. No construction project total is added to an annual operating flow. Commissioning and initial fill transients, operating replacements and calendar dates remain unresolved.

Local numerical energy and construction product/soil balances reconcile. The quantified water network/crop/food-moisture balance closes at the nonfood landscape service outlet. **Whole-site hydrology remains incomplete**: the on-site landscape receives 30 m3 without quantified stock changes or fate, and other surfaces have unquantified rainfall/runoff. **Crop and whole-food physical mass conservation remain incomplete**: the 2,400 kg/year biological formation has no invented external-food inflow. Carbon/nutrient/gas exchanges and amendments require evidence. Food wet mass and its water content are separate dimensions, never summed.

Actual energy/water/yield performance, weather and shade, humidity and peaks, source quality, fire flows, approvals, structural geometry, soil suitability, safe food operations, cost and paid staffing remain unverified. Construction water, fuels, chemical loss and factory scrap are not a complete physical construction metabolism. Actual waste recovery receipts and carbon retirement are absent. The selected carbon option is a finite screening result, not a proved global minimum or whole-life net-zero claim.

## Files

| File | Purpose |
| --- | --- |
| `design-report.pdf` | Seven-page integrated design, visuals, targets, tradeoffs and limitations |
| `model.json` | Unchanged original agreed DTDL v2 model |
| `graph.json` | Populated Explorer envelope with embedded model definitions |
| `ledger.json` | Stock/flow timing, provenance, shared identities, boundary memberships and unresolved records |
| `calculations.json` | Integrated energy, water, food, material/carbon budgets and sensitivity results |
| `calculations.py` | Standard-library generator and read-only validator |
| `design-inputs.json` | Permitted same-case source snapshots plus explicit integrated assumptions |
| `validation.json` | 31 local checks, per-asset and boundary residuals; no cloud import claim |
| `build-report.py` | ReportLab PDF generator |
| `source-provenance.json` | SHA-256 hashes of source inputs and original agreed model |
| `verification.md` | Reopening, reproduction, source-preservation and PDF inspection record |

## Reproduce and inspect

```bash
python calculations.py --check
python calculations.py --reproduce /new/empty/directory
python build-report.py --output /new/path/design-report.pdf
```

The check is read-only. Reproduction requires an empty new directory; the PDF renderer refuses an existing output. The JSON generator reads adjacent snapshots, not predecessor folders. The PDF needs ReportLab; metadata timestamps may differ between renders.

The graph contains 67 asset twins plus one boundary, 323 relationships, 126 stock entries, 241 flow entries and 28 boundary exchanges. Every quantity and asset has a short label. The boundary indexes include all quantified on-site stocks and transfers touching the site; off-site recovery-chain transfers remain visible outside the spatial index.

## Azure Digital Twins Explorer

The graph embeds the original five models. Import into a compatible instance without conflicting definitions, or bulk-upload `model.json` and prepare a separate working graph with `digitalTwinsModels: []`. Use Import Graph, preview and Save. Query this design with:

```sql
SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'cbsr2i_')
```

Import does not clear existing unrelated twins. Current [Microsoft Learn guidance](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph) was reviewed for JSON import workflow and DTDL v2 support only. The exact envelope follows the original modeling instructions. **No official DTDL parser or actual Azure import was performed.**

## Provenance and preservation

Design inputs were restricted to `final02/ctl/01.txt` through `04.txt` and the verified outputs in `final02/energy/`, `water/`, `food/` and `materials/`. The original environmental-metabolism-modeling skill and its bundled DTDL instructions/model define the method and schema. No other run, case, memory, chat, reference project, external numerical dataset or delegated design was used. Original single-system files were read-only and remain unchanged.

Intended destination: `examples/gpt-6-astra/campus-building-site-run2/integrated/` on the `gpt-6-astra` branch. Repository publication is handled by the coordinator. Preserve this first saved integrated folder; later design revisions belong in new files or a separate design.
