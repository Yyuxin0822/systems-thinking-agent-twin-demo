# Campus roof energy system: first design

**Conditional screening result: 19,268.6 kWh/year of avoided building electricity, against a target of 16,900 kWh/year. Site achievement remains unresolved.** This is the first independently generated design and its first numerical result; it has not been tuned against other cases or revised to hide a failed result.

The brief is: “Design an energy system that saves 16,900 kWh/year of building electricity, compared with a conventional dark roof, for a 2,000 m² campus roof with a 20-degree slope in a humid continental climate.” Success is interpreted as **at least** that annual reduction in purchased electricity under equal weather, occupancy and indoor conditions. “Dark” alone does not define roof insulation or HVAC fuel. The conditional baseline below is necessary and must be checked before promising savings.

## Proposed assembly

Install a continuous 120 mm mineral-wool insulation layer across the 2,000 m² roof, preferably during roof renewal, and reinstate a durable dark weathering finish. Connect the new layer continuously at parapets, eaves, penetrations and roof-wall junctions. Use an engineered mechanically restrained cover-board and membrane/roofing assembly suitable for the 20-degree slope; wind uplift, gravity sliding, fire performance, drainage and fall protection require project-specific detailing. Existing electric HVAC remains the supporting system. No generation, export, battery or cooling-only albedo credit is counted.

Assume the existing effective roof U-value is 0.50 W/m²K. With assumed insulation conductivity 0.040 W/mK, the added resistance is 3.0 m²K/W, producing a nominal total U-value of 0.20 W/m²K. Fastener bridges, wetting and actual product conductivity may increase it. This is a performance specification and screening thickness, not construction approval. At assumed density 120 kg/m³, the added insulation mass is 28,800 kg, or 14.4 kg/m², excluding cover boards, membranes and fasteners. The area is interpreted as actual sloped surface, not plan projection.

Insulation reduces heating and cooling conduction and does not require pumped water, irrigation or added operating power. Retaining the dark finish avoids depending on summer reflectance benefits without assessing winter consequences; radiation still needs simulation. A vegetated roof was not selected because its thermal benefit, saturated weight and slope-restraint requirements cannot be established from the supplied facts. This was a qualitative choice, not a quantified optimization of alternatives.

## Calculation and limits

The first screening calculation assumes 3,500 heating degree days and 600 cooling degree days at an 18°C balance temperature, a representative 365-day year, and existing all-electric HVAC with effective seasonal COP 3.0 in heating and 3.5 in cooling. These values are **design assumptions**, not weather-file observations or campus measurements. Effective COP includes auxiliaries and defrost for this calculation; verify that assumption. The climate category alone is insufficient to establish them.

For each alternative, with A in m², U in W/m²K and degree days in K·day:

`Q_heating = A × U × 24 × HDD / 1000`

`Q_cooling = A × U × 24 × CDD / 1000`

`E = Q_heating / COP_heating + Q_cooling / COP_cooling`

| Annual roof-attributable quantity | Dark-roof baseline | Insulated dark-roof proposal |
|---|---:|---:|
| Heating thermal load, kWh | 84,000 | 33,600 |
| Cooling thermal load, kWh | 14,400 | 5,760 |
| Heating electricity, kWh | 28,000 | 11,200 |
| Cooling electricity, kWh | 4,114.3 | 1,645.7 |
| Total electricity, kWh | 32,114.3 | 12,845.7 |

The difference is **19,268.6 kWh/year**, a margin of **2,368.6 kWh/year** above target. All displayed values are rounded; JSON retains precision. This accounts for ambient-driven roof conduction only. It is neither a calibrated building model nor a measured whole-building reduction. No savings are assigned to air sealing, solar generation or maintenance.

Under these same climate and COP assumptions, the U-value reduction must be at least approximately **0.2631 W/m²K**. For U_new = 0.20, baseline U must be at least **0.4631 W/m²K**. Conversely, baseline U = 0.50 requires U_new no greater than **0.2369 W/m²K**. This exposes the limited tolerance for thermal bridges or a better-insulated baseline. If heating is supplied by gas, most of the modeled benefit is not electricity savings; the stated electricity target cannot be claimed from this result. Roof reflectance alone cannot establish the baseline.

## Stocks, flows and balances

The graph contains the actual roof site, roof assembly, affected top-floor conditioned zone, existing HVAC, off-site grid connection, and proposed insulation assembly. The boundary is separate from these assets. The material stock is installed before the operational year and remains constant; its construction delivery is outside that period. Thermal stocks are zero **excess energy relative to the same annual reference state**, under periodic steady state, not invented zero absolute internal energies or storage capacities.

Both counterfactual alternatives are stored as differently identified flow and exchange records on the same physical asset twins. The ledger assigns every quantity its scenario and timing. **Never sum baseline and proposal records together.** The agreed DTDL schema has no scenario or per-quantity time field, so the linked ledger is necessary to interpret the graph. The added insulation stock applies to the proposal only. Savings is a derived difference, not a fictitious physical flow.

Heating electricity plus outdoor heat extracted equals room heat delivered. Cooling heat removed plus electricity equals outdoor heat rejected. Roof and room throughflows close separately. Boundary electricity plus outdoor heat inflows equals outdoor heat outflows. Local checks found an absolute residual below 1e-7 kWh for each modeled on-site energy asset and each scenario boundary. The grid is an off-site dependency; generation and upstream losses are unresolved and excluded from the operational KPI. The conduction-only closures do not validate missing solar, moisture or whole-building loads.

## Feasibility and unresolved work

- **Performance:** Obtain the location/weather file, roof build-up/U-value survey, HVAC fuel and seasonal efficiency, setpoints and occupancy. Simulate hourly solar/longwave radiation, snow and moisture effects. Compare weather-normalized whole-building electricity using the same indoor service level. The current site target is unresolved despite the conditional arithmetic pass.
- **Spatial and structural:** Full roof area is used without multiplying by a cosine. Verify structural reserve for all added layers, snow and wind, slope restraint, penetration details, access and maintenance routes. Peak HVAC sizing is untested; annual loads do not specify capacity.
- **Environmental:** Insulation mass is quantified, but existing roof materials, embodied energy, product impacts, moisture behavior and end-of-life routing are unresolved. Operational savings are not a life-cycle net-positive claim.
- **Economic:** Installed cost, energy tariff, roof-renewal timing and service life are absent; payback and life-cycle cost are untested. Joint work with scheduled renewal may reduce disruption but has no assigned cost credit.
- **Social and operational:** Plan campus access, noise scheduling and safe work around occupied areas. User acceptance, procurement constraints and thermal-comfort outcomes have not been surveyed. Maintain indoor service rather than using reduced comfort to claim savings.

Do not treat this package as evidence that a generic humid-continental dark roof will save the target. Resolve the assumptions above before construction or a performance guarantee. No target-driven redesign has been applied after the first result.

## Files and reproduction

- `model.json`: supplied DTDL v2 definitions, unchanged.
- `graph.json`: Explorer envelope with the definitions included and populated instance data.
- `ledger.json`: assumptions, all quantity records, scenarios, timing, capacities, sources, unresolved quantities and schema limitations.
- `calculate.py` and `calculations.json`: reproducible arithmetic and results.
- `validate.py` and `validation.json`: local reopened-file structural, ledger and numerical checks.

Run `python calculate.py` and `python validate.py` from this directory. Python 3 standard library is sufficient. Validation checks the declared model structures, inherited properties, finite values, units, IDs, label limits, boundary selection, containment cycles, ledger agreement, scenario energy closure and KPI arithmetic. These are local checks, not an official DTDL-parser run or a successful Azure import. No hourly simulation was run.

The [current Microsoft Explorer documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph) was checked for JSON import/export workflow and DTDL v2 support. It describes an export-compatible JSON file but does not enumerate every envelope field; the supplied export specification determines those fields here. Import `model.json` in bulk if needed, then use **Twin Graph → Import Graph → graph.json → review → Save**. The graph also embeds the same model definitions; if already loaded, an importer may require an import copy with `digitalTwinsModels` empty. Do not change the frozen benchmark files. Query `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'campus-roof-energy-')`. Import does not remove other twins.

General mechanism evidence: [ENERGY STAR, Adding Attic Insulation](https://www.energystar.gov/saveathome/seal_insulate/do-it-yourself-guide/adding-attic-insulation) explains insulation resistance and the importance of continuity. This supports the physical concept only; its residential guidance does not validate a campus assembly or this numerical saving. Both web sources were accessed 2026-12-27.
