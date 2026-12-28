# Integrated calculations

All operating flows are totals per representative 365-day year; stocks are measured at its endpoints. Materials flows are totals over a separate complete construction campaign, with corresponding campaign-end stocks. Each conversion factor is 1 within its own window. All quantified stocks and transfers are in graph.json and keyed in ledger.json. Capacities, spatial allocations, derived KPIs and scenario perturbations are ledger/calculation records, not additional transfers.

## Energy and the unresolved interface

PV = 200 kWp roof x 1,250 kWh/kWp/year + 200 kWp canopy x 1,250 / 1,000 = 500 MWh/year.

Known operational use = 340 building + 5 non-water-service grounds + 4 battery conversion + 5 battery auxiliaries + 2 distribution = 356 MWh/year. Battery charge 40 and discharge 36 MWh/year are not additional generation or double-counted use. Battery stock opens and closes at 0.1 MWh. The 200 kWh nominal capacity is distinct from stock.

Integrated use = 356 + E, where E is all additional potable-water and irrigation service electricity. It is unknown and absent from graph values, with a linked unresolved record. Coverage = 500/(356+E). For coverage >= 1.05, E <= 500/1.05 - 356 = **120.190476 MWh/year**. At E=0 the ratio is 140.4494%, a maximum for this specified budget, not proof of integrated attainment. The known dispatch closes: 500 PV + 136 import + 36 battery discharge = 280 export + 40 charge + 5 battery auxiliaries + 345 end uses + 2 distribution. Any nonzero E requires changed dispatch or demand; no hourly claim is made.

Source PV solar inputs total 3,200 MWh/year and unharvested radiation totals 2,700. Recorded parcel energy residual is 345 MWh/year after explicit losses and net grid export; it reflects end-use thermal/work outputs not modeled, not stored energy or free recovery heat. With unknown E, total physical closure is incomplete.

## Water and food reconciliation

Catchment = 1,700 + 1,400 = 3,100 m2. Capture = 3,100 x 1.4 x 0.8 = 3,472 m3/year. Roof capture 1,904 plus canopy capture 1,568; bypass 476 + 392 = 868.

Shared treated tank: 1,500 product - 1,350 fixtures - 120 beds - 30 remaining planting = 0 m3/year. The removed 150 m3 aggregate irrigation is replaced, never added. Tank stock 5 m3 at both endpoints; capacity 10 m3.

Raw feed = 1,500/0.95 = 1,578.947368 m3/year; reject = 78.947368; overflow = 3,472 - 1,578.947368 = 1,893.052632. Cistern stock 512.421053 m3 opens and closes, including dead volume. Capacity 520 m3 includes 500 usable and 20 dead. Inherited synthetic monthly rain and 125 m3/month product are ledger time slices. The checker verifies monthly conservation, capacity and annual sums; uniform demand has not been reconciled with actual crop timing.

Incident rainfall = 2,380 roof + 1,960 canopy + 560 beds + 560 remaining planting + 1,540 other ground = 7,000 m3/year. Corresponding projected areas sum 1,700 + 1,400 + 400 + 400 + 1,100 = 5,000 m2. The food rain was formerly a subset of the 2,660 ground-rain figure; that original aggregate is not retained.

Known beds input = 560 rain + 120 irrigation = 680 m3/year. Remaining planting = 560 + 30 = 590. Other grounds/drainage = 1,540 rain + 868 bypass + 1,893.052632 overflow = 4,301.052632. Sum = **5,571.052632** m3/year, equal to parcel rain 7,000 - sewer export (1,215 + 78.947368) - building consumptive export 135. These residuals require evapotranspiration, infiltration, runoff, lateral routing and soil-water stock changes; none is treated as resource supply or known accumulation.

Food garden = 400 beds + 180 paths + 20 pad = 600 m2. Reservation = 600/5,000 = 12%; net growing = 8%. Harvest = 400 x 3 kg fresh/m2/year = 1,200 kg fresh/year. Bench: 1,200 - 1,080 dispatch - 120 rejects = 0, matching empty opening/closing crates. Standing crop and biological production are unknown, giving a partial food parcel residual of -1,200 kg fresh/year. The 400 kg dry/year compost input is a separate amendment residual; it cannot be balanced against fresh harvest or claimed as soil-stock gain. No biomass or nutrient closure is inferred.

## Materials and construction interface

Generated non-soil waste = 80 concrete + 40 timber + 20 metal + 25 gypsum + 15 cardboard + 10 plastics + 10 mixed = 200 t/campaign. Onsite reuse = 10 t. Plant input = 190; net products = 78 + 28 + 19.8 + 23 + 14.25 + 8 + 4 = 175.05; rejects = 14.95. Diversion = (10 + 175.05)/200 = **92.525%**. At 92%, required diversion is 184 t; margin 1.05 t.

Inherited excavation = 400 m3 x 1.5 t/m3 = 600 t, partitioned as 570 t retained and 30 t disposal. However the buried cistern liquid volume alone is 520 m3, so excavation volume must exceed the inherited 400 m3 absent a different burial/design assumption. This is a **FAIL of the shared construction-volume assumption**, not a reason to silently replace quantities. Unknown extra excavation and ultimate soil disposition are explicit unresolved records. The retained soil-inclusive arithmetic (185.05 + 570)/(200 + 600) = 94.38125% is not a validated integrated outcome and is never used to satisfy the non-soil target.

Sorting bays balance 800 input - 800 output - 0 stock change = 0 t. Soil stock falls 600 t; retained fill increases 570 t; reused timber increases 10 t. Recovery plant throughput closes; recovered product batch stock increases 175.05 t and landfill campaign deposits increase 44.95 t, both outside the parcel. Parcel recorded exports 220 t and stock change -20 give known residual -200 t. Purchased materials and newly installed stock are missing, so the complete construction mass balance remains incomplete. Construction energy/water and added excavation are not free capacity in the annual operating design.

## Checks and scenarios

Permanent land = 1,700 + 1,400 + 50 + 600 + 400 + 850 = 5,000 m2. Cistern below canopy, plant inside building and temporally separate sorting overlap are not added. Geometric fit, soil suitability, structural loads, truck routes and setbacks are untested.

| Stress | Arithmetic | Finding |
|---|---|---|
| PV -15%, known demand +15% | 425 / 409.4 = 103.8105% before E | FAIL 105% |
| Annual rain 500 mm | 0.5 x 3,100 x 0.8 x 0.95 = 1,178 m3 | FAIL 1,500 demand |
| 120 rainless days | (1,500/0.95)/365 x 120 = 519.106 m3 | FAIL 500 usable storage |
| Crop irrigation +50% | 120 x 1.5 + 30 = 210 m3 | FAIL 150 allocation by 60 |
| Recovery rejects +2 t | (185.05-2)/200 = 91.525% | FAIL 92% |
| Net recycling -5% | (10 + 175.05 x 0.95)/200 = 88.14875% | FAIL 92% |

The checker reopens all exports, calculates dimensional asset/boundary residuals separately, reconciles the shared tank and rainfall, evaluates these expressions and checks model/ledger consistency. A zero residual validates only the represented transfers. Every source checker was rerun, but neither the original nor integrated checks constitute simulation, empirical validation, certified potable treatment, official DTDL parsing or successful Azure import.
