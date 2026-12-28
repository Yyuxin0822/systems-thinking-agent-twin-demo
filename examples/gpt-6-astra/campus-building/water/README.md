# Campus building water system — first result

**Conditional annual volume pass: 1,500 m³/year of building and grounds demand is supplied by collected rainwater, with no municipal domestic supply. Guaranteed autonomy and safe potable supply are not demonstrated.** This is a concept design using explicit assumptions, not a location-calibrated forecast. The first result retains its failed stress cases and unresolved checks.

The design carries forward only the same campus energy case: 3,400 m² floor area on a 5,000 m² humid-subtropical parcel, assumed two-storey teaching/office use, a 1,700 m² roof and a 1,400 m² PV canopy. No wet laboratories, pool, commercial kitchen or cooling tower is included. These exclusions follow the prior case rather than measurements of the building.

## Proposed system

Collect rain from the building roof and a watertight collection layer beneath the PV canopy. Use screens, cleanable gutters and first-flush diversion. Route collected water into a buried, two-cell cistern with 520 m³ gross liquid capacity, including 500 m³ usable storage and 20 m³ dead volume. Its conceptual 200 m² footprint lies below the existing canopy. Excavation, groundwater uplift, foundations, structural loading and maintenance access require design verification.

A treatment skid rated for 10 m³/day of product feeds a 10 m³ treated-water tank, modeled at 5 m³ operating inventory. The proposed treatment train combines sediment filtration, a membrane barrier, source-specific activated carbon, UV and residual disinfection. This describes candidate equipment, not certified pathogen or chemical removal. Locate the skid in a 20 m² room within the existing building allocation. Provide duty/standby pumping, instrumented treatment shutdown, tank-level alarms, sampling points and protected plumbing. Storage and treatment outages require an operating contingency; no external emergency supply is counted toward success.

Supply efficient plumbing fixtures and cleaning equipment; deliver supplemental irrigation by drip to 1,000 m² of established planting within existing landscape. All delivered water is proposed to receive potable-grade treatment, avoiding a second reuse loop and its cross-connection complexity. This increases treatment duty but is reasonable for the modest assumed service demand. Wastewater and filter wash discharge to the campus sewer, subject to acceptance. The design is independent of municipal **water supply** in its modeled domestic operation, but remains dependent on wastewater service and electricity.

Keep the municipal fire service physically separate and protected against cross-connection; it must not provide domestic makeup. Fire suppression is excluded as requested. Fire-system testing demand is unknown and is not silently excluded from the user's target.

## Annual results

| Quantity | Concept result |
|---|---:|
| Assumed annual rainfall | 1,400 mm |
| Effective catchment | 3,100 m² |
| Net collection fraction | 80% |
| Captured rain | 3,472 m³/year |
| Service demand and delivered rainwater | 1,500 m³/year |
| Raw treatment feed at 95% recovery | 1,578.95 m³/year |
| Treatment reject and filter wash | 78.95 m³/year |
| Cistern overflow | 1,893.05 m³/year |
| Municipal domestic water | 0 m³/year by design |
| Annual demand met in base scenario | 100% |

Demand assumes 200 occupants, 250 occupied days and 25 L/person-day, plus 100 m³/year cleaning and 150 m³/year supplemental irrigation. These are design budgets, not a survey or measured campus benchmark. Rainfall, collection efficiency, treatment recovery and use timing are also assumptions. Humid-subtropical climate alone does not establish rainfall volume or drought reliability.

Synthetic monthly storage arithmetic delivers 125 m³/month with a cyclic cistern inventory of 512.42 m³ at both year boundaries. That opening inventory must be filled from rainfall before occupancy; it is not imported water or annual supply credit. Monthly volumes do not prove continuous daily availability. A full tank can supply about 115.6 days at annual-average demand with no rain. A 90-day dry-spell test passes from full storage; a 120-day test fails. A 500 mm annual-rainfall case can supply only 1,178 m³ before timing losses and fails the annual target. Minimum annual rain for the base demand is approximately 637 mm under the assumed collection and recovery factors; it is not a reliability threshold.

## Validation and limits

The collection assemblies, cistern, treatment train, treated tank and building plumbing close their annual **water-volume** balances under the assumptions. The synthetic monthly tank calculation closes, stays within capacity and reproduces annual spill. Conceptual area arithmetic preserves the prior site allocation: 1,700 m² building footprint, 1,400 m² canopy, 50 m² energy compound and 1,850 m² access/landscape. Underground and indoor water assets overlap these allocations rather than adding new land. Gutters, waterproof canopy backing and tank works must retain PV yield, access and drainage performance.

**The full parcel water balance is incomplete.** Known rain, bypass, overflow and irrigation deliver 5,571.05 m³/year to the grounds. Evapotranspiration, infiltration, storm discharge and soil-water stock change are unresolved. This residual is not a resource credit and does not validate the receiving landscape's capacity. Pipe and equipment inventories are unresolved; their annual change is assumed negligible. Fire volume, potable quality and water-system electricity are also unresolved. No combined energy-system target is newly claimed. Reconcile measured or designed water-plant electricity with the earlier energy design without double-counting grounds pumps.

The export was reopened and checked locally for JSON syntax, model inclusion and exact references, inherited property types, map structures, finite values, globally unique quantity and relationship IDs, label lengths, relationship endpoints, boundary membership, containment cycles, units, timing and ledger agreement. Numerical checks are reproducible in `check_and_calculate.py`; `validation.json` records results. These are local checks, not an official DTDL-parser result or a successful Azure import.

Potable legality and safety remain decisive feasibility conditions. Source-water testing, approved collection materials, treatment validation, monitoring, operator competence and public-health approval are necessary. The [CDC rainwater guidance](https://www.cdc.gov/drinking-water/about/collecting-rainwater-and-your-health-an-overview.html) supports this caution; it does not certify this design. No city, rainfall record, occupancy schedule, fixture inventory, roof survey or water-quality data was supplied. Daily multi-year modeling, peak-day and peak-hour design, source-water testing, sewer approval and site drainage design must precede a firm 100% autonomy claim.

Large storage reduces dry-period vulnerability but adds excavation, embodied material and cost. Reusing roof/canopy area preserves landscape, while wet collection surfaces and deep storage require material compatibility, mosquito exclusion and accessible maintenance. Efficient fixtures and native/adapted planting constrain demand. Capital cost, lifecycle impacts, stakeholder acceptability, commissioning resources and service continuity were considered qualitatively only; no cost or carbon benefit is asserted. No alternate design was substituted after the stress failures.

## Files and import

- `model.json`: unchanged agreed model from the requested package.
- `graph.json`: populated Explorer envelope including all five model definitions.
- `ledger.json`: provenance, capacities, assumptions, monthly time slices, quantity records and unresolved issues.
- `calculations.md`: equations and balance interpretation.
- `check_and_calculate.py`: read-only, standard-library verification; run `python check_and_calculate.py`.
- `validation.json`: captured verification output.

Use an Azure Digital Twins instance with compatible model IDs. Follow the [Explorer import documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph): import `graph.json`, review the preview and Save. Models are embedded; if already loaded, the agreed definitions must match. Query `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'campus-water-')`. No unrelated twins should be deleted. The boundary has no instance `displayName` because its agreed interface does not declare that property.
