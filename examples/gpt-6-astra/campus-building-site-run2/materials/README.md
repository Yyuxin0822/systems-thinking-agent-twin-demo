# Campus building and site - materials run 2

The proposed materials system diverts **95.90%** of modeled construction discards from landfill: **84.021 t recovered from 87.610 t generated**, leaving **3.588 t** for disposal. This passes the requested 92% floor under the stated assumptions. Excavated soil is excluded from that primary KPI so it cannot inflate the result.

The selected hybrid concept has estimated construction emissions of **1,465.4 tCO2e** across A1-A5, or **431.0 kgCO2e/m2**. It is **31.47% below** the screened conventional concrete reference and the lowest of the three assumed options. Budget for **1,832 tCO2e of verified durable-removal retirement**, with a mandatory true-up to the final actual inventory.

**These are design-state estimates, not achieved diversion, a proved global carbon minimum or completed carbon offsetting.** No verified quantities, product EPDs, structural analysis, recycling contracts or retirement serials are available. Construction neutrality remains unverified.

## Design and scope

Use a timber/concrete hybrid structure, low-clinker concrete, tested reclaimed canopy steel, low-impact new steel and aluminium, recycled aggregate and salvaged pavers. Favor dimension coordination, prefabrication, reversible bolted connections, mechanically fixed finishes and component passports. Protection from rain, corrosion, termites and fire must be resolved by engineering; none is waived to reduce carbon.

The mass budget includes the building, site works, energy/water/food capital assets, a separate 600 m2 canopy rain deck, roof waterproofing, packaging and a hazardous-discard allowance. Building MEP excludes the separately listed solar, dedicated water and food equipment. Assumed delivered product mass is 3243.610 t, and installed products retain 3156 t.

- Preserve the saved 300 kWp PV system, 470 m3 water store, and 900 m2 garden reservation (600 m2 beds, 250 m2 paths, 50 m2 tools/bin space). No new operational supply or savings are credited.
- Reserve 120 m2 sorting bays and 100 m2 covered delivery space temporarily within the existing 950 m2 hardscape. Phase around the 250 m2 cistern/access reservation and prove fire access, turning and pedestrian separation. The 25 t sorting hold capacity is proposed, not schedule-validated.
- Account separately for 2,000 t excavated soil: 288 t to crop beds, 612 t grading/backfill and 1,100 t to a verified beneficial-use receiving site. Suitability, contamination and receiving need are unresolved. No imported growing-medium requirement is ruled out.
- Specify receipt-adjusted reuse/recycling after all processor rejects. Count every actual construction discard, including packaging and hazardous material. No combustion, landfill-cover or avoided-waste credit. Factory fabrication waste needs a separate supplier balance and is not silently represented as avoided waste.
- Forecast at least 95% diversion contractually and correct shortfalls before the final 92% test. Reconcile unique loads, weigh tickets, downstream yields and final destinations. No double counting of return or recycle loads.

## Carbon reduction and retirement

A1-A3 covers all delivered products including losses; A4 uses an assumed 80 km inbound route and 0.0001 tCO2e/t-km. A5 includes a 60 tCO2e site-activity allowance plus waste-chain haul, processing, soil haul and handling. The 40 km waste route is an allocated total haul-chain distance including secondary reject legs, not a surveyed single route. All factors, product quantities and distances are assumptions.

The reference concrete concept replaces 250 t timber with 960 t additional concrete and 60 t steel. Its structural and functional equivalence has not been demonstrated. Product-specific declarations, quantified assemblies, buildability, durability and costs must govern final selection. The current result is a finite screening comparison, not an optimized engineering solution.

Take no negative biogenic-storage credit, avoided operational-carbon credit or future recycling/module D credit. Lifecycle replacements, refrigerant losses and end-of-life impacts are unresolved and outside this construction-offset scope; no whole-life net-zero claim is made.

Retire independently verified durable-removal coverage for the final A1-A5 inventory at handover, in the project's name, with additionality, permanence/reversal protection, exclusive ownership, no double counting and public serial-specific retirement evidence. No provider, purchase, price or retirement is established. The proposed 1,832 tCO2e base budget includes a 25% buffer but does not cap the required true-up.

## Tests and unresolved limits

All **35 local checks pass**. The graph has **26 twins, 169 relationships, 104 stocks and 152 flows**. Per-asset and site product-equivalent material bookkeeping and digital impact/certificate coverage accounting reconcile. Carbon data are information; they are not physical CO2 transfers.

**Complete physical conservation remains incomplete.** Construction water, energy/fuels, dust, volatiles, chemical/biogenic changes and upstream manufacturing reactions are unquantified. Each relevant unknown is recorded in the ledger rather than filled with zero. The saved operating water/energy budgets are not a construction-services design.

- Recovery yields 5 percentage points below assumptions give 90.96% diversion: **fails**.
- An extra 10 t of all-landfill discards gives 86.08%: **fails**. Only 3.718 t of added all-landfill waste is tolerable at unchanged recovery.
- The high carbon case reaches 2,180.001 tCO2e; round coverage up to 2,181 tCO2e. This needs 349 tCO2e beyond the current proposed budget: **buffer fails**.
- Actual waste diversion and offset completion are **not demonstrated**. Whole-life effects, contamination, permits, material supply, economic feasibility, paid supervision and detailed geometry remain unverified. The prior water drought and food-production limitations remain unchanged.

## Files

| File | Purpose |
| --- | --- |
| `design-report.pdf` | Six-page design, material schedule, routing, carbon comparison, interfaces and evidence gates. |
| `model.json` | Byte-for-byte original skill's agreed DTDL v2 model. |
| `graph.json` | Populated Explorer envelope, with all five agreed model definitions embedded. |
| `ledger.json` | Per-ID stock/flow values, timings, provenance, units, capacities, assumptions, shared-asset aliases and unresolved quantities. |
| `design-inputs.json` | Given and inherited context plus every new quantitative assumption. |
| `calculations.py` | Standard-library model generation and read-only validation. |
| `calculations.json` | Mass/waste/carbon budgets, alternatives, sensitivities and capacity arithmetic. |
| `validation.json` | 35 local checks, asset/site balances and unperformed checks. |
| `build-report.py` | Reproducible report renderer; requires ReportLab. |
| `source-provenance.json` | Permitted source file hashes and source commits. |
| `verification.md` | Final numerical, export, reproduction and PDF inspection record. |

## Reproduce without editing saved files

```bash
python calculations.py --check
python calculations.py --reproduce /new/empty/directory
python build-report.py --output /new/path/design-report.pdf
```

The first command is read-only. JSON reproduction requires a new directory. PDF creation refuses an existing destination. Scripts read adjacent input/model/result files and never read or modify predecessor designs. PDF metadata timestamps can differ between renders; numerical contents and layout are reproducible with the same ReportLab environment.

## Azure Digital Twins Explorer

The model is unchanged. The graph includes model definitions. If the exact models already exist, use a **separate working copy** with `digitalTwinsModels: []`. Select Import Graph, open the working JSON, review and Save. Query:

```sql
SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'cbsr2m_')
```

This does not clear unrelated twins. All on-site stocks and flows touching the site are included in the boundary indexes. Off-site recycler-to-destination flows remain in the graph to document rejects and final recovery, but are outside the spatial boundary index. `materials` is the single requested boundary system; impact and retirement data are separately declared supporting systems.

Current [Microsoft Learn Explorer documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph) was checked only for DTDL v2 support and JSON import workflow. The exact envelope follows the original skill. **No official DTDL-parser validation or actual Azure import was performed.**

Only the current request, preceding prompts `ctl/01.txt`, `ctl/02.txt`, `ctl/03.txt` and the verified same-case saved energy (`d1a8fd39d8735fa8578f646f764386391a325066`), water (`29d6d952f8f7ef69a24e9c6fc20a8bfa44277761`) and food (`003da34581320d0290c6b3a8901a958079ee6393`) supplied design context. No prior file was changed, and no other project, run, model result, memory, chat, external numerical design input or delegated design was used.

Intended repository destination: `examples/gpt-6-astra/campus-building-site-run2/materials` on `gpt-6-astra`. Preserve this folder after publication. Any engineering revision belongs in a new design.
