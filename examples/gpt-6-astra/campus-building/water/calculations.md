# Campus water calculations

All numbers below describe the first conceptual scenario. Units are cubic metres for stocks and cubic metres per representative year for annual transfers. Rain is measured over horizontal projected area. Each annual operating quantity is populated in `graph.json` and keyed in `ledger.json`; capacities, provenance and time slices are linked there. Scenario perturbations below are tests of those same quantities, not extra concurrent graph flows.

## Demand and source

Building water = 200 people × 250 days/year × 25 L/person-day ÷ 1,000 + 100 m³/year cleaning = **1,350 m³/year** (`campus-water-f-building`).

Irrigation = 1,000 m² × 0.150 m/year supplemental application = **150 m³/year** (`campus-water-f-irrigation`). Total service demand = **1,500 m³/year**, equal to treatment product (`campus-water-f-product`). The 1,000 m² is a planting subset of existing grounds, not added parcel area.

Roof gross rain = 1,700 × 1.4 = 2,380 m³/year. Canopy gross rain = 1,400 × 1.4 = 1,960 m³/year. Net capture = (2,380 + 1,960) × 0.80 = **3,472 m³/year**, comprising 1,904 roof and 1,568 canopy. Assumed collection bypass = 476 + 392 = **868 m³/year**, routed to grounds. The simplified bypass model neglects roof evaporation; calibration is required. Rain over the remaining 1,900 m² = **2,660 m³/year**, recorded separately on the grounds asset. Total incident site rainfall = **7,000 m³/year** without double counting.

Treatment raw feed = 1,500 ÷ 0.95 = **1,578.9473684210527 m³/year** (`campus-water-f-raw-feed`). Reject = raw feed − product = **78.94736842105272 m³/year** (`campus-water-f-reject`). At unchanged annual storage, overflow = 3,472 − raw feed = **1,893.0526315789473 m³/year** (`campus-water-f-overflow`). Potential treated yield before spill = 3,472 × 0.95 = 3,298.4 m³/year; this is a derived ceiling, not delivered supply or an additional graph transfer.

## Volume balances

For each collection assembly: incident rain − capture − bypass = 0. Cistern: capture − raw feed − overflow = 0 = closing stock − opening stock. Treatment: raw feed − product − reject = 0. Treated tank: product − building supply − irrigation = 0 = stock change.

Assumed building wastewater = 0.90 × 1,350 = **1,215 m³/year**. Consumptive/exported water = 0.10 × 1,350 = **135 m³/year**. Building plumbing: supply − wastewater − consumptive export = 0. This assumed split is not end-use measurement. Sewer export = 1,215 + 78.94736842105272 = **1,293.9473684210527 m³/year**. The external sewer is a receiving asset whose downstream treatment is outside this boundary.

Known grounds input = 2,660 rain + 868 bypass + 1,893.0526315789473 overflow + 150 irrigation = **5,571.0526315789475 m³/year**. Its evaporation, infiltration, runoff and soil-water change are unknown. Whole-parcel known-flow residual = 7,000 rain − 1,293.9473684210527 sewer export − 135 consumptive export = **5,571.0526315789475 m³/year**. Therefore full parcel conservation is **incomplete**, not claimed to close. The fire asset and site container having no quantified transfers does not establish their physical closure.

## Storage and time

Monthly assumed rain in mm: 80, 90, 110, 130, 160, 190, 180, 160, 110, 80, 60, 50; sum 1,400. Monthly collected volume is rain × 3.1 × 0.8. Demand is assumed uniformly 125 m³/month; raw withdrawal is 125/0.95 = 131.57894736842104 m³/month. This smoothing is explicitly unverified against academic occupancy and irrigation seasonality.

For month t, with all quantities in m³:

`spill[t] = max(0, opening[t] + capture[t] - rawWithdrawal[t] - 520)`

`closing[t] = opening[t] + capture[t] - rawWithdrawal[t] - spill[t]`

`opening[t+1] = closing[t]`

January opening = December closing = 520 + (50 × 3.1 × 0.8) − 131.57894736842104 = **512.421052631579 m³**, including 20 m³ dead volume. Month-end values stay between 512.421052631579 and 520 m³; annual spill equals the graph annual overflow. The cistern stock is `campus-water-s-raw`; clear-water stock is `campus-water-s-clear` at 5 m³ opening and closing. Tank size is a capacity, not a replenishing water source. Monthly capture, withdrawal, product and spill are time slices of the corresponding annual graph flows, not independent transfers. They are populated in `ledger.json` under `monthlyStorage`.

The nominal water depth is 520/200 = 2.6 m over 200 m². Gross structural tank volume, freeboard and access space will exceed liquid volume; actual excavation dimensions are unresolved. The assumed product treatment capacity is 10 m³/day. Annual-average product load is 1,500/365 = 4.109589 m³/day. A simple occupied-day average is 200×25/1,000 = 5 m³/day before cleaning and irrigation; this is not peak sizing. Daily storm timing, overflow and outages were not simulated.

## Sensitivities retained with the first result

Minimum annual rainfall ignoring timing loss = 1,500/(3,100 × 0.8 × 0.95) = 0.636672326 m, approximately **637 mm**. Rainfall reduced 30% gives 2,308.88 m³ potential product; demand increased 25% is 1,875 m³. Combined annual potential ratio is **123.14%**, but seasonal reliability has not been retested.

At 500 mm annual rain, potential product = 0.5 × 3,100 × 0.8 × 0.95 = **1,178 m³**, only 78.53% of baseline demand: **FAIL** before timing losses.

Average daily raw need = (1,500/0.95)/365 = **4.3258832 m³/day**. Full usable storage gives 500/4.3258832 = **115.5833 dry days**. A 90-day zero-rain period needs **389.3295 m³**, passing from a full tank. A 120-day period needs **519.1060 m³**, exceeding usable capacity: **FAIL**. These tests exclude the treated tank as emergency reserve and use average demand; starting level and peak use can shorten autonomy. There is no inferred drought return period or guaranteed service reliability.

Pumping and treatment energy cannot be defensibly calculated without equipment, pressure, lift and operating schedules. It is explicitly unresolved in the ledger. The prior energy design is not silently reused as proof of energy adequacy. This water design proposes no new PV generation.
