# Industrial riverfront water system — first planning result

**The first modeled design fails the phosphorus target.** It accepts 2,400 m³/day and returns 2,340 m³/day after liquid residuals and evapotranspiration. Its assumed outlet TP is **0.1137 mg/L**, above the river Grade II value of 0.1 mg/L. COD, ammonia-N and dissolved oxygen meet their screened targets only if the unverified treatment assumptions hold. Full Grade II compliance is not established. This result is retained without tuning assumptions to force a pass.

Prompt: “Design a water system that treats up to 2,400 m³/day of polluted river water from Grade V to Grade II (China's surface water quality standard) for a 14-hectare former industrial riverfront in a humid subtropical climate.”

## Proposed physical design

Pump a controlled side stream through covered screening and equalization, coagulation/lamella clarification, an aerated biological filter, granular activated carbon and UV. Route the resulting 2,376 m³/day through a lined subsurface polishing wetland with replaceable phosphorus media, outlet aeration, and a covered verification basin before controlled return to the river. Daily sludge and net backwash liquid go to a covered buffer and an off-site licensed handler. Internal backwash recycling is inside the treatment assembly; only its net residual export is counted.

| Asset | Planning allowance | Purpose and limitation |
|---|---:|---|
| Built treatment assembly | 600 m³ working water; 3,000 m² including service yard | Nominal total HRT 6 h; includes 300 m³ equalization, giving 3 h at maximum intake. Individual process sizing remains unverified. |
| Lined polishing wetland | 8,000 m²; 0.6 m medium; 0.4 porosity | 1,920 m³ water inventory; HRT 19.39 h; loading 0.297 m/day. P capture is assumed at 20% of incoming load. |
| Verification and monitoring zone | 120 m³ basin; within 2,000 m² buffer allowance | 1.23 h holding at design return flow; insufficient for extended laboratory release control. |
| Covered residual tank | 48 m³ capacity | Receives and exports 24 m³/day; one additional day of nominal storage, subject to operating levels. |
| Remaining riverfront | 127,000 m² | Reserved for public landscape, remediation and other site uses; no treatment credit assigned. |

The allocation totals 140,000 m². Treatment and buffer occupy 1.3 ha (9.3% of the site). This is a spatial allowance, not a surveyed layout. Lining and covered process tanks separate treatment water from industrial soils. Detailed design must establish flood-safe equipment elevations, liner integrity, ground stability, access and remediation obligations. Isolate maintenance areas from public paths; avoid exposed contaminated water and aerosols. The wetland supports landscape value, but biodiversity and public acceptance were not measured.

## Accounting and performance

The boundary is the 14 ha site over one representative dry 24-hour day at maximum intake. Water and dissolved inventories repeat at the opening and closing times. The established wetland has freshly replaced P media, so incremental captured P starts at zero and increases by 0.066528 kg. This is not a claim that the whole wetland initially contains no phosphorus. Residual-tank stocks are zero immediately after each daily emptying. Other material and vegetation inventories are unresolved.

Grade V does not specify an actual influent composition. Scenario inlet concentrations are COD 40, ammonia-N 2, TP 0.4, DO 2 and total N 3 mg/L. The first four use Grade V boundary values; total N is an independent assumption. River total N does not use the lake/reservoir criterion. The design addresses a treated side stream, not the quality of the entire river or a potable supply.

| Screened indicator | Modeled outlet, mg/L | Grade II river target, mg/L | Finding |
|---|---:|---:|---|
| COD | 12 | ≤15 | Conditional pass |
| Ammonia-N | 0.35 | ≤0.5 | Conditional pass |
| Total phosphorus | 0.113723 | ≤0.1 | Fail |
| Dissolved oxygen | 6.5 | ≥6 | Conditional pass |

Targets come from [GB 3838–2002, Table 1](https://www.mee.gov.cn/ywgz/fgbz/bz/bzwb/shjbh/shjzlbz/200206/W020061027509896672057.pdf). Other applicable parameters remain untested, including BOD₅, permanganate index, pH, temperature, pathogens, metals and organic contaminants. UV and carbon are proposed assets, not evidence of compliance. Industrial soil and river sampling could require a different treatment train. The baseline contains no measured performance dataset, calibrated simulation or machine-learning prediction.

The main equations and numerical results are in `calculations.json`; `build.py` reproduces them. For water, 2,400 = 2,340 returned + 24 residuals + 36 evapotranspiration, in m³/day. ET assumes 4.5 mm/day over the wetland and zero rain on this dry day. No annual throughput or wet-season closure is claimed.

For TP, 0.96 = 0.266112 returned + 0.62736 exported in residuals + 0.066528 accumulated in media, in kg per day. Meeting 0.1 mg/L at this return flow would require an additional 0.032112 kg/day removal, equivalent to at least 29.65% wetland capture rather than the assumed 20%. This is an algebraic requirement, not a revised or validated performance claim. Continued capture would exhaust finite media capacity; capacity and replacement frequency remain unknown.

Total N input is 7.2 kg/day, with 6.6528 returned and 0.5472 exported in residuals. No denitrification benefit is claimed. Ammonia is tracked as a subset of N and converted to oxidized forms; do not sum ammonia and total N. The model assumes biomass effects are negligible for this screening calculation.

COD is oxygen-demand equivalent, not elemental carbon. Its 96 kg/day inlet divides into 28.08 in return water, 12 in residuals and 55.92 destroyed analytically by oxidation. Internal reaction records in the ledger supply this term because the bundled graph schema has no reaction property. They are not fictitious physical COD emissions. Complete carbon, dry-solids and biomass balances remain incomplete.

Simplified oxygen bookkeeping requires 84.35181 kg/day absorbed oxygen across plant and wetland, using 1 kg O₂ per kg destroyed COD and 4.57 kg O₂ per kg nitrified ammonia-N plus the aqueous DO change. This is not blower capacity; warm-water saturation, transfer efficiency, oxygen demand variability and nitrification inhibition need testing. Electricity is an allowance of 1,200 kWh/day (0.5 kWh/m³ intake), split 1,080/120 between plant and wetland. It is coupled to eventual heat dissipation without claiming energy recovery. Neither an equipment energy model nor costs were available.

## Operations, trade-offs and unresolved work

Use inlet and outlet flow meters, continuous DO, pH and turbidity checks, and laboratory samples covering the full applicable standard and industrial legacy contaminants. Stop abstraction on toxic shocks, flood ingress, equipment failure or failed quality verification. The baseline modeled discharge is a performance test case, **not authorization to discharge its failing TP result**. The small verification basin does not prove safe operation during long failures. A detailed holding/reprocessing strategy and regulator-agreed monitoring plan are prerequisites.

The built treatment reduces reliance on seasonal wetland processes but imports electricity, reagents and replacement media. Lining reduces soil exchange while limiting infiltration benefits. Captured contaminants become an off-site waste-treatment dependency. Chemical doses, alkalinity sufficiency, waste acceptance, carbon replacement, pump head, redundancy, capex, opex and staffing are unresolved. No cost-effectiveness or net-positive claim is made. Humid-subtropical storms, high temperatures, seasonal biology and flood levels require time-series checks. Record IDs in `ledger.json` identify each missing quantity and affected accounting scope.

Before design approval, obtain seasonal river/soil data, jar and media tests, biofilter pilot results and full effluent analyses; test flood and failure scenarios; then revise sizing and treatment assumptions. The quantitative model presently supplies a transparent first feasibility screen, not construction specifications.

## Files, checks and import

- `model.json`: the bundled five DTDL v2 interfaces, unchanged.
- `graph.json`: Explorer envelope, embedded models, 10 twins and 48 relationships.
- `ledger.json`: 68 populated stock/flow/exchange records, timing, assumptions, reactions, capacities and unresolved items.
- `calculations.json`: reproducible loads, residence times, target comparison and diagnostic shortfall.
- `build.py` and `validate.py`: standard-library generation and independent reopening/checking scripts.
- `validation.json`: executed local results, including per-asset and boundary balances.

Run `python build.py` then `python validate.py` from this directory. The executed validator passed 500 local assertions: JSON and finite values, inherited property structures, exact model references, labels of 1–30 characters, identifiers, endpoint types, units and timing, boundary selections, containment acyclicity, ledger agreement, spatial sum, per-asset and boundary water/N/P balances, COD/ammonia/oxygen balances with declared reactions, and the coupled electricity-to-heat balance. It verifies that the TP failure remains present. Arithmetic closure does not validate treatment performance; unknown chemicals, solids, carbon and wet-weather pathways are explicitly excluded from complete physical closure.

The [Explorer documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph) was checked for its JSON graph import/export workflow and DTDL v2 support. This is local structural checking, **not official DTDL-parser validation or a successful Azure import**. In an authorized Azure instance, import `graph.json`, review the embedded models and graph, then save. Existing definitions with these exact model IDs must match `model.json`; resolve any model conflict before import. Query `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'irw-')` to scope this design. Import does not delete existing twins.
