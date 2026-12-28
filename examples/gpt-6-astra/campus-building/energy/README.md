# Campus building energy design — first result

**Conditional annual target pass: 500 MWh/year of on-site PV generation against 356 MWh/year of operational energy use, or 140.45%.** The requested minimum is 105%. These are transparent design assumptions and calculations, not a location-calibrated prediction. Real-world attainment remains unverified, and the combined downside case fails.

The design serves the specified 3,400 m² campus building and 0.5-hectare grounds in a humid subtropical climate. It assumes a two-storey teaching/office building, with no wet laboratories, data centre, pool, commercial kitchen or vehicle charging in its proposed programme. Those uses were not specified; if present, their loads must be added. No off-site renewable purchase counts toward the target.

## Proposed assets and operation

| Asset | Proposed design |
|---|---|
| Roof PV and inverters | 200 kWp DC, 180 kW AC; 1,000 m² modules within 1,400 m² roof allocation |
| Covered parking/walkway PV | 200 kWp DC, 180 kW AC; 1,000 m² modules within 1,400 m² ground allocation |
| Battery assembly | 200 kWh nominal, 100 kW; 10–90% operating SOC; 100 kWh stored at each year boundary |
| Switchboard and utility service | 500 kVA concept rating, bidirectional meter, protection and export controls; engineering verification required |
| Building systems | Variable-speed electric heat pumps, dedicated outdoor-air moisture control, heat-pump hot water, LED lighting, occupancy/daylight controls and managed plug loads |
| Grounds | Efficient lighting and controlled pumps; shaded routes and retained landscape |

Use low-tilt, equator-facing PV, subject to hemisphere, shading and roof survey. Coordinate envelope shading, airtightness and insulation with latent-load control; humid outdoor-air economizing is not assumed. Ventilation and moisture removal remain active when required for indoor environmental quality. Site controls prioritize direct PV consumption, then battery charging and permitted export. The grid supplies shortfalls. The battery supports load shifting; islanding and outage endurance have not been designed.

The annual scope is operational delivered energy for a 365-day first design year. It counts all proposed building and grounds electricity, battery auxiliaries and conversion loss, and downstream distribution loss. It excludes export from consumption and never counts battery discharge as generation. PV optical/conversion losses and ambient thermal transfers are tracked separately from delivered-energy consumption. This is not a source-energy, lifecycle-carbon or hourly autonomy claim.

## Results and evidence limits

| Annual quantity | Result |
|---|---:|
| PV AC output | 500 MWh |
| Building use | 340 MWh; 100 kWh/m² |
| Grounds use | 5 MWh |
| Battery conversion loss and auxiliaries | 9 MWh |
| Distribution loss | 2 MWh |
| Total operational use | 356 MWh |
| Required generation at 105% | 373.8 MWh |
| Headroom above target | 126.2 MWh |
| Illustrative grid import / export | 136 / 280 MWh |
| Net export | 144 MWh |

PV yield is assumed at 1,250 kWh/kWp/year. No city, coordinates, weather file, roof survey or measured demand was supplied. The 100 kWh/m² building budget is a design allowance, not a cited campus benchmark or a simulation result. All end-use allowances are exposed in the graph and ledger. Sources support methods and design considerations, not the numerical site assumptions.

At fixed use, the minimum PV yield to achieve 105% is 934.5 kWh/kWp/year. A 15% yield reduction alone gives 119.38%; 15% higher use alone gives 122.13%. Together they give **103.81%, failing the target**. These are stress tests, not statistical uncertainty bounds. Annual import/export and battery throughput are illustrative allocations; their hourly feasibility, inverter clipping, peak demand and export curtailment remain untested.

Conceptual space accounting fits 5,000 m²: building footprint 1,700; PV canopy 1,400; battery/electrical compound 50; uncovered access and landscape 1,850. Roof PV overlaps the building footprint and is not added again. The remaining 300 m² of roof plus non-module space within the PV allocation accommodate services and access in concept. Surveyed setbacks, plant, fire access, structural loads, wind uplift, rain drainage, canopy foundations and shading may reduce usable area. A one-storey existing building would invalidate this particular allocation.

## Validation findings and unresolved work

Local checks reopened `model.json`, `graph.json` and `ledger.json` and verified the Explorer envelope, included model equality, exact model references, inherited properties and types, finite values, map structures, unique IDs, 30-character labels, endpoints, boundary references, acyclic containment, units, timing and ledger agreement. PV assemblies, battery and switchboard balances close numerically under their assumptions. Annual electricity accounting also closes.

**The full thermodynamic balance is incomplete.** The graph carries 345 MWh/year into terminal end-use assets whose subsequent heat, radiation, useful work and ambient exchanges are unresolved. Those inputs are counted as consumption, not silently erased or replaced by invented heat outputs. Building thermal stocks and passive exchanges are also unresolved. Containers with no direct flow have no artificial stock. Battery energy is a populated physical stock, distinct from its capacity. Every known operating transfer is recorded in the graph; missing transfers are identified in the ledger. Local structural validity must not be mistaken for complete physical-model validation.

No official DTDL parser or actual Azure import was run. No hourly dispatch, weather-based PV, building thermal simulation, stakeholder consultation, cost/payback, lifecycle-carbon assessment or regulatory/structural approval was completed. Utility export access is a critical dependency. Procurement and construction should wait for these checks. The first result is retained with these limitations rather than claiming a guaranteed 105% outcome.

Roof PV limits land take; the canopy provides shade but adds structure and cost. The battery adds losses, materials and fire-management obligations and is not necessary for the annual generation target. Its value depends on tariffs and load shape, which are unknown. Preserve accessible paths and green space, check glare and drainage, and monitor refrigerant and battery lifecycle impacts. These are qualitative co-optimization findings, not quantified benefits.

## Files and reproduction

- `model.json`: unchanged agreed non-v2 package model, including `displayName` and `boundarySystemDefinition`.
- `graph.json`: populated Explorer graph with all five model definitions included.
- `ledger.json`: capacities, provenance, assumptions, evidence, timing, unresolved quantities and scope.
- `calculations.md`: equations, budgets and annual balance interpretation.
- `check_and_calculate.py`: standard-library, read-only checks and calculations; run `python check_and_calculate.py`.
- `validation.json`: captured local check results.

For Azure Digital Twins Explorer, use an instance with no conflicting versions of the agreed model IDs. The graph includes definitions; alternatively bulk-upload `model.json` first. Select **Import Graph**, open `graph.json`, review the preview, and **Save**. Then query `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'campus-energy-')`. Existing unrelated twins are not removed. The boundary has no instance `displayName` because the agreed boundary interface does not declare one.

Technical sources and their precise scope are listed in `ledger.json`: [PVWatts loss methodology](https://pvwatts.nlr.gov/docs/help_system_sysloss.php), [DOE building modeling/design tools](https://www.energy.gov/cmei/buildings/zero-energy-building-design-tools), [DOE climate-specific HVAC guidance](https://www.energy.gov/cmei/femp/purchasing-energy-efficient-light-commercial-heating-and-cooling-equipment), and [Explorer import documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph). No prior design or reference project informed this result.
