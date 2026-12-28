# Campus building: materials system (construction waste)

**Prompt (exact):** Design a materials system that diverts at least 92% of construction waste from landfill for this campus building and its grounds. Save this to the repo https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/claude-fable-5.2/examples/claude-fable-5.2/campus-building/materials and do not change it later.

**Model:** Claude Fable 5.2 (claude-fable-5-2)  
**Date:** 2026-12-28  
**Skill:** environmental-metabolism-modeling (SKILL.md, references/dtdl-export.md, references/model.json)

## Result

**Goal met in the plan: 93.6% of construction waste is diverted from landfill** (68 t generated, 3.66 t reaches landfill, 0.7 t goes to hazardous-waste treatment; target 92 %).
**One check fails:** in my combined stress case the rate drops to 91.1%. The margin is 1.6 percentage points, so the result depends on the recyclers and the mixed-waste plant performing as assumed.

## What success means

| Item | Definition used |
|---|---|
| Resource | Construction waste from the new building and its grounds works, in tonnes |
| Boundary | The 0.5 ha parcel during construction. Suppliers, recyclers, landfill are outside. |
| Period | 2025-07-01/2026-12-31 (18-month construction period) |
| Diverted | Reused on site, returned to suppliers, donated, or recycled, net of the residue recyclers send to landfill |
| Not diverted | Anything reaching landfill, plus hazardous waste sent for treatment |
| Not counted as diversion | Incineration, landfill cover |
| Excluded | Excavated soil and land-clearing debris |
| Target | Diverted ÷ generated ≥ 92 % |

## Design

The system is a waste plan with physical assets: a sorting yard on site, and named kinds of receiving facility off site.

| Asset | Role |
|---|---|
| Campus building under construction (stock: 2,397 t built in) | Output |
| Grounds works (stock: 1,550 t built in) | Output |
| Waste sorting yard: nine labelled skips, reuse rack, waste steward | Process |
| Material suppliers, with pallet return and offcut take-back | Off-site input |
| Wood, aggregate, gypsum, metal, paint recyclers; recycling facility; reuse store | Off-site process |
| Mixed-waste sorting plant with a verified recovery rate of at least 75 % | Off-site process |
| Landfill; hazardous-waste treatment | Off-site output |

| Stream | Generated t | Where it goes (t) |
|---|---|---|
| Wood | 17.60 | reuse on site 2.5; return to suppliers 3.5; wood recycler 11; mixed skip 0.6 |
| Concrete & masonry | 15.00 | reuse on site 1.5; aggregate recycler 13.4; mixed skip 0.1 |
| Gypsum board | 8.00 | gypsum recycler 7.6; mixed skip 0.4 |
| Metals | 5.90 | scrap dealer 5.85; mixed skip 0.05 |
| Cardboard | 5.50 | recycling facility 5.3; mixed skip 0.2 |
| Plastics | 4.00 | recycling facility 2.6; manufacturer take-back 0.6; mixed skip 0.8 |
| Insulation & roofing | 3.50 | manufacturer take-back 2.4; mixed skip 1.1 |
| Glass | 0.80 | recycling facility 0.6; mixed skip 0.2 |
| General mixed | 3.50 | mixed skip 3.5 |
| Paint & chemicals | 1.20 | paint recycler 0.5; hazardous-waste treatment 0.7 |
| Surplus materials | 3.00 | return to suppliers 2; reuse store 1 |

Of the 6.95 t in the mixed skip, 1.74 t ends in landfill. Recyclers send a further 1.93 t of residue to landfill. Materials delivered: 4,011 t, of which 1.7% becomes waste.

## How the plan was revised

Plan A (ordinary good practice: source separation, mixed skip to a plant recovering 55 %, some treated timber) gave **88.1%** and failed the goal. Plan B changes five things:

1. No preservative-treated timber is specified, so no wood goes straight to landfill.
2. A full-time waste steward and nine labelled skips cut the unsorted stream from 5.0 t to 3.5 t and raise capture in every stream.
3. Supply contracts require take-back of pallets, insulation, roofing, carpet, ceiling tile and pipe offcuts.
4. The mixed skip goes only to a plant with a verified recovery rate of at least 75 %, not counting landfill cover.
5. Leftover latex paint goes to a paint recycler.

| Case | Diversion |
|---|---|
| Plan A | 88.1% |
| plan B as designed | 93.6% |
| recycler residues 50 % higher | 92.2% |
| mixed-waste plant recovers 65 % instead of 75 % | 92.6% |
| both together | 91.1% |

The goal was not changed. The combined stress case fails, which means the 92 % needs monthly tracking against weighbridge tickets and a corrective step if the rate falls (for example, a second sort of the mixed skip on site).

## Assumptions

- 'This campus building' is the 3,400 m2 building on a 0.5 ha site from prompt 1; it is taken as new construction on a cleared site, so there is no demolition waste.
- Period: an 18-month construction period before the operating year used in the other designs. Flows are totals over that period.
- Construction waste generated: 68 t = 20 kg per m2 of floor area, including sitework. This is an estimate from general knowledge of new non-residential construction (about 15-30 kg/m2), reduced by prefabricated mass-timber elements; it was not looked up or measured.
- Composition by stream and capture rates are waste-plan estimates. Recycler residue rates and the mixed-waste plant's recovery rate are assumptions that the contractor must confirm with weighbridge tickets and facility certificates.
- Diversion counts reuse on site, return to suppliers, donation and recycling. It does not count incineration, landfill cover, or the residues that recyclers send to landfill. Hazardous waste counts as not diverted.
- Excavated soil and land-clearing debris are outside the rate (reused as fill on site; not modelled).
- Materials built in (about 3,950 t) are a unit-rate take-off for a concrete ground slab, mass-timber frame and the grounds works of the other designs; they are indicative only.

## Validation

- **Balances:** building, grounds, sorting yard and the boundary close to within 0.001 t (`checks.txt`, section C). Off-site facilities are outside the boundary and are listed as information only.
- **Evidence:** waste intensity of 20 kg/m² sits in the assumed band; no dataset was consulted.
- **Spatial:** the sorting yard uses the future service yard during construction; no permanent land is taken.
- **Social, economic, environmental:** the plan relies on one trained steward and on contract clauses. With hazardous waste left out of the calculation, as several rating systems do, the rate is 94.5%. Costs and embodied carbon were not estimated.
- **Unresolved (in `ledger.json`):** excavated soil reused on site, recovered products leaving recyclers, embodied carbon.
- **Not tested:** Tonnages are plan estimates; the real rate depends on weighbridge tickets during construction. Named local facilities, their distances and their actual recovery rates were not identified. Embodied carbon and transport emissions were not estimated. Cost of the waste steward, extra skips and take-back clauses was not estimated. No official DTDL parser validation and no import into Azure Digital Twins was performed.

## Files

| File | Content |
|---|---|
| `model.json` | The skill's bundled DTDL definitions, unchanged |
| `graph.json` | Azure Digital Twins Explorer import file with populated stocks and flows |
| `ledger.json` | Basis, method and timing of every stock, flow and exchange; assumptions; unresolved items; KPI definitions |
| `results.json` | Results, plan A for comparison, stress cases |
| `checks.txt` | Output of `check.py` |
| `campus.py`, `materials_model.py`, `twinlib.py`, `build.py`, `check.py` | Scripts: `python3 build.py; python3 check.py` (`check.py` exits 1 because of the failed stress check) |

Import: `graph.json` carries the model definitions. In Explorer choose Import Graph, open `graph.json`, review and Save. Twins use the prefix `cb-ma-`; scoped query: `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'cb-ma-')`. The checks here are local; the file has not been imported into an Azure Digital Twins instance.
