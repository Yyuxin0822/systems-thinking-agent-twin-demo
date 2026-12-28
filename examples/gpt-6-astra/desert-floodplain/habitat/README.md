# Desert floodplain habitat — first result

**The initial design does not meet the 90% survival target.** Its assumed first-year survival is **89.54%: 116,400 of 130,000 original transplants**, a shortfall of 600 plants. These are scenario calculations, not a prediction validated against field observations. No replacement plants are counted as survivors. The accounting period is the first 365 days after planting, and the endpoint follows the first hot season. Survival beyond that year is unresolved.

The full 142 ha is allocated: 60 ha lower riparian benches, 50 ha middle saline terraces, 20 ha upper saline terraces and 12 ha for connected habitat corridors, access and infrastructure. The 130 ha planted area carries 1,000 transplants/ha. The remaining land is managed habitat, but has no planted cohort in the survival denominator. Existing vegetation and natural recruitment require separate censuses.

| Planting assembly | Area | Original cohort | Assumed survival | Survivors |
|---|---:|---:|---:|---:|
| Lower benches | 60 ha | 60,000 | 94% | 56,400 |
| Middle terraces | 50 ha | 50,000 | 88% | 44,000 |
| Upper terraces | 20 ha | 20,000 | 80% | 16,000 |

Use local-provenance, nursery-hardened native plants; salt-tolerant shrubs and grasses dominate terraces. Riparian trees are limited to benches where water access and measured soil salinity support them. A regional species palette cannot be finalized without location, soil electrical conductivity, sodium adsorption ratio and groundwater data. The assumed zone survival rates are transparent design hypotheses, not species performance evidence.

Remove salt cedar in staged treatment mosaics, retaining bank stability and wildlife cover until adjacent native cover establishes. Survey nesting wildlife before clearance; use locally approved cut-stump treatment and follow-up resprout removal with trained operators, plus upstream seed-source coordination where possible. Do not prescribe a chemical dose without jurisdiction and product constraints. Control browsing and vehicle disturbance, use drip emitters and surface mulch where flood behavior permits, and clear accumulated combustible debris from access routes. Map and revisit reinvasion after floods. No removed-biomass quantity or guaranteed eradication is asserted.

The proposed tank and drip network imports 883,333 m3 in Y1 and delivers 795,000 m3 to planting zones. A 6,000 m3/day pump exceeds the assumed 5,153 m3/day seasonal peak; the 3,000 m3 tank gives roughly half a peak day of storage. Pump head, energy, outage response and water rights are unresolved. Provide zone isolation and soil-moisture/salinity monitoring. Drainage capture and a licensed off-site receiver are necessary dependencies, not existing verified facilities. Avoid discharging saline leachate to the river.

## Calculations and constraints

Annual water, m3: **883,333 imported + 142,000 rain = 88,333 liquid network leakage + 844,500 evapotranspiration + 92,500 collected drainage**. All modeled root-water and tank stocks have equal opening/closing levels. The assumed network loss is liquid leakage; treating it as evaporation would invalidate the salt calculation. Whole-zone rainfall is 100 mm; actual climate and floodwater remain unknown.

Salt, kg: **441,667 imported = 44,167 leaked + 185,000 drained + 212,500 accumulated**. Planted-root dissolved salt increases from 312,000 to 524,500 kg under the illustrative inventory and concentration assumptions. Tank salt is unchanged. This is an adverse outcome: arithmetic closure is not salinity control. No conversion from dissolved salt to soil ECe or survival is supported. Unmodeled groundwater salts and soil mineral exchange could materially change the result.

Changing all three assumed survival rates by ±5 percentage points yields 84.54–94.54%; this is a simple sensitivity range, not a confidence interval. With other cohorts unchanged, the middle zone would need 89.2% survival instead of 88% to reach the arithmetic target. No evidence establishes that improvement, and the frozen design has not been adjusted to force a pass.

Before implementation, collect topography, flood/scour exposure, groundwater levels and chemistry, soil ECe/SAR/infiltration profiles, invasive cover, habitat and land-tenure data. Pilot the proposed plant types across salinity and elevation strata and count tagged original individuals at planting, after heat events and at the 365-day endpoint. Report cohort deaths and replacements separately. Demonstrate drainage capture, lawful disposal, reliable water supply, and a declining or tolerable root-zone salinity trajectory before scaling. Collaborate with landowners and relevant Indigenous and wildlife authorities. No budget or economic feasibility claim is made. These are unresolved feasibility steps, not completed revisions.

## Export and local checks

`model.json` contains the agreed five DTDL v2 interfaces. `graph.json` contains those models and populated asset twins, stocks, flows and boundary exchanges in the Explorer JSON envelope. `ledger.json` records timing, assumptions, capacities, evidence and missing quantities. `calculations.json` provides numerical results; `build.py` reproduces them. Run `python validate.py` from this directory to reopen exports and write `checks.json`.

Local checks cover JSON and finite values, exact model references, inherited declared property types, map records, label lengths, unique identifiers, endpoint and boundary references, containment cycles, ledger agreement, asset balances and whole-site balances. They do not constitute official DTDL-parser validation or a successful Azure import. The habitat KPI fails; site-specific ecological performance, hydraulics, costs and long-term salt control remain unvalidated.

In an authorized Azure instance, use Twin Graph → Import Graph → `graph.json`, review the preview, then Save. Models are embedded; avoid duplicating incompatible pre-existing model IDs. Query `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'b09-floodplain-')` to scope this case. Import does not delete unrelated twins. No Azure import was performed.

## Evidence

- [US Forest Service saltcedar species review](https://research.fs.usda.gov/feis/species-reviews/tamspp): supports the qualitative need for revegetation, salinity-aware plant selection and ongoing reinvasion management. It does not establish the numerical survival assumptions.
- [Microsoft Azure Digital Twins Explorer documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph): checked for JSON graph import/export and preview/save workflow.

This package preserves the independent first design result. Its unsuccessful target and incomplete field validation are part of the result.
