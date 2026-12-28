# Campus food calculations

Accounting period: one representative established operating year, 365 days. Opening and closing inventories refer to the annual endpoints. Startup construction and initial soil rehabilitation are unresolved, not included as operational yield. All numerical assumptions below are linked in `ledger.json`; annual transfers and the modeled stock are populated in `graph.json`.

## Space

Parcel = 1,700 building + 1,400 canopy + 50 energy compound + 1,850 access/landscape = **5,000 m²**.

Existing access/landscape = 600 garden + 400 remaining planting + 850 other access/landscape = **1,850 m²**. Existing planting = 600 garden conversion + 400 retained = **1,000 m²**. Garden = 400 net beds + 180 paths + 20 harvest/tool pad = **600 m²**.

Gross garden fraction = 600/5,000 = **12%**. Net crop fraction = 400/5,000 = **8%**. Productive fraction of reserved garden = 400/600 = **66.67%**. Twenty assumed beds × 1 m × 20 m = 400 m². No canopy or roof area is counted again. No surveyed geometry, exact path clearances, sunlight or setback test has been performed.

## Produce and stock

`campus-food-f-harvest` = 400 m² × 3 kg fresh/m²/year = **1,200 kg fresh/year**. Yield is assumed across all successive crops over the year, not per crop, and excludes nonharvest residues.

`campus-food-f-produce` = 1,200 × (1 − 0.10) = **1,080 kg fresh/year**. `campus-food-f-rejects` = 1,200 × 0.10 = **120 kg fresh/year**.

Harvest bench balance: 1,200 − 1,080 − 120 = **0 kg fresh/year**, matching `campus-food-s-bench` closing minus opening inventory = 0 − 0 = **0 kg fresh** over one year. Capacity is a separate 100 kg handling allowance, not an inventory. Average or peak residence time has not been simulated. The empty annual endpoints require all year-end produce to have been dispatched.

Usable produce per earlier assumed occupant = 1,080/200 = **5.4 kg fresh/person/year**. This is allocation arithmetic, not actual intake or nutrition. Recipient and organics depot downstream transformations are outside the boundary.

The beds' known fresh-biomass residual is **−1,200 kg/year**, because only harvested biomass export is quantified. Unmeasured biomass production, residues and stock change prevent physical closure. This deficit is not interpreted as a measured reduction of standing crop. No imported compost-to-food conversion is inferred.

## Water and amendments

`campus-food-f-irrigation` = 400 m² × 0.300 m/year = **120 m³/year**. `campus-food-f-native` = 400 m² × 0.075 m/year = **30 m³/year**. Sum = **150 m³/year**, the unchanged prior grounds irrigation allowance. The rates are reallocation assumptions, not crop-coefficient results. The annual demand equality does not preserve the prior synthetic monthly schedule automatically; seasonal coupling is unresolved.

`campus-food-x-rain` = 400 m² × 1.4 m/year = **560 m³/year**. Crop-bed known input = 560 + 120 = **680 m³/year**. This rain already belongs to the former water design's gross ground rainfall. Do not add it to the 7,000 m³/year prior whole-site incident rainfall.

`campus-food-f-amendment` = 400 m² × 1 kg dry/m²/year = **400 kg dry/year**. Product water content, nutrient composition and mineralization are unknown. The ledger's dry amendment system is separate from the fresh-food system; unlike mass definitions must not be balanced together.

Partial supporting tank residual = **−150 m³/year**, native planting residual = **+30 m³/year**, crop-bed water residual = **+680 m³/year**; sum = **+560 m³/year**, the only water exchange through the subsystem's external boundary represented in this export. These are incomplete known-flow residuals, not an asserted whole-parcel water balance. The source tank's other connections and inventories remain in the frozen upstream design. Its 10 m³ capacity is carried as an interface fact, not a new water source.

Separate known boundary residuals are **−1,200 kg fresh/year** food, **+560 m³/year** water and **+400 kg dry/year** amendment. Each is reported separately. The incomplete soil, biological and shared-interface records explain why none establishes overall physical closure. No-flow containers and the manual tool locker have zero *recorded* operating flow, which is not proof of a complete lifecycle balance.

## Stress tests of the retained first design

At 50% lower yield: 400 × 3 × 0.5 × 0.9 = **540 kg fresh/year** usable produce. With 25% sorting loss: 1,200 × 0.75 = **900 kg fresh/year** usable produce. Neither scenario changes the reserved land KPI; no minimum harvest KPI was supplied.

At 50% greater crop irrigation: 120 × 1.5 = **180 m³/year** for beds; plus 30 for remaining planting = **210 m³/year**, exceeding the previous 150 m³/year allowance by **60 m³/year**. This coupling check **fails**. Although the prior annual water scenario had overflow, seasonal storage and treatment delivery for additional irrigation are unverified. No added water is claimed.

Source and validation scope are recorded in `ledger.json` and `validation.json`. All calculations use deterministic design assumptions; no weather, crop or soil simulation or empirical calibration was performed.
