# Supporting calculations

Accounting period: one representative steady-state year of 365 days. Commissioning and startup inventory are excluded. All masses are wet mass unless stated otherwise. All arithmetic below is generated from values recorded in the graph or assumptions in the ledger. Constituents and reaction transformations are not additional transfers; counting them as separate flows would double-count mass.

## Feed and sizing

Food = 4,700 kg/year = 12.876712 kg/day. Each of the three cafe transfers is assumed equal at 4,700/3 = 1,566.666667 kg/year. Actual division requires weighing.

Bulking = 0.5 × 4,700 = 2,350 kg/year = 6.438356 kg/day. Total mix = 7,050 kg/year = 19.315068 kg/day.

Assumed food water = 0.75 × 4,700 = 3,525 kg/year; food dry matter = 1,175 kg/year. Assumed bulking water = 0.20 × 2,350 = 470 kg/year; bulking dry matter = 1,880 kg/year. Total water = 3,995 kg/year; total dry matter = 3,055 kg/year. Initial moisture = 3,995/7,050 = **56.666667%**. Dry matter includes material treated as an inert residue and a degradable CH2O surrogate; no empirical ash fraction was supplied. Initial C:N cannot be calculated from moisture; feed analysis is unresolved.

At assumed loose mix density 400 kg/m³, a 56-day residence and 1.5 peak factor with 30% allowance require (7,050/365)/400 × 56 × 1.5 × 1.3 = **5.273014 m³**, below 6 m³ gross vessel provision. This conservative gross-feed calculation gives no credit for shrinkage. Batch scheduling, vessel usable volume, airflow and temperature profiles require vendor verification. If density is 300 kg/m³, the same requirement is 7.030685 m³, exceeding capacity: the design is sensitive to measured bulk density. This sensitivity is a capacity calculation, not another annual flow scenario.

Receiving capacity 100 kg covers 7.77 average food days; daily pickup is still required for hygiene. Bulking capacity 400 kg covers 62.13 average days. Finished capacity 500 kg covers 59.74 average production days. These are capacities, not opening inventories. Stored material maximum = 100 + 400 + 6 × 400 + 500 = 3,400 kg, excluding equipment and all pre-existing roof loads. Facility allocation = 12 m² vessel bays + 6 m² bulking + 6 m² receiving/product handling + 18 m² circulation + 16 m² buffer/service = 58 m²; 560 - 58 = 502 m² garden. Actual dimensions and clearances are unverified.

## Idealized reaction and moisture closure

Assume 40% of initial dry matter is oxidized as CH2O, with the rest retained. CH2O + O2 → CO2 + H2O; use molar mass ratios 30:32:44:18.

Destroyed dry matter = 3,055 × 0.4 = 1,222 kg/year.

- Consumed atmospheric oxygen = 1,222 × 32/30 = 1,303.466667 kg/year.
- Biogenic carbon dioxide = 1,222 × 44/30 = 1,792.266667 kg/year.
- Reaction water = 1,222 × 18/30 = 733.2 kg/year, generated internally rather than imported.
- Retained dry matter = 3,055 - 1,222 = 1,833 kg/year.
- Compost at 40% water = 1,833/(1 - 0.4) = 3,055 kg/year; product water = 1,222 kg/year.
- Net evaporation = 3,995 + 733.2 - 1,222 = 3,506.2 kg/year.

Mass input = 4,700 + 2,350 + 1,303.466667 = **8,353.466667 kg/year**.

Mass output = 3,055 + 1,792.266667 + 3,506.2 = **8,353.466667 kg/year**. A generic 'mass loss' is not substituted for oxygen-inclusive gas and water accounting. Atmospheric nitrogen and unconsumed oxygen are balanced carrier gases outside this net-reactant representation. Actual methane, ammonia, nitrous oxide, ash chemistry and any exported leachate are not resolved; therefore this is conditional theoretical mass closure only.

Opening and closing stocks: receiving 20 kg, bulking 150 kg, compost vessel assembly 900 kg, finished bins 100 kg. Each has zero annual change. These are assumed steady-state working stocks and appear in the graph. They are not claims about the inventories of a new installation. Receiving has equal 4,700 kg inflow/outflow; bulking has equal 2,350 kg inflow/outflow; finished bins have equal 3,055 kg inflow/outflow; composter closure is above. The rooftop site twin contains these assets but has no duplicated material inventory. External cafe/supplier/grid/nursery full facility balances are outside scope; their boundary transfers are included.

## Energy and target

Electricity allowance = 240 kWh/year transferred from the building panel to the assembly. This is a rounded planning allowance informed by a hypothetical 20 W continuous fan (175.2 kWh/year), a 120 W mixer for 1 hour/day (43.8 kWh/year), and approximately 21 kWh/year instrumentation. It is not a selected equipment rating or proven air duty. Thermal output, reaction heat and latent heat are unresolved; the electricity flow is not added to a mass balance.

Conditional landfill diversion = accepted net food 4,700 kg/year, provided none later goes to landfill and final compost has beneficial use. The zero-landfill assumption is a scenario condition, not a measured missing-data replacement. No separate landfill transfer is created because no landfill receiving asset is selected in this scenario. Imported bulking, mass shrinkage and product yield are not separately credited as food diversion. A hypothetical 5% food loss to landfill would reduce diversion to 4,465 kg/year and fail the target; this sensitivity is not the modeled graph.

The first result is retained with its failures and unresolved checks: lower bulk density can fail capacity; offtake, roof feasibility, hygienisation, C:N, water and thermal balances are unresolved. No optimization or silent post-result capacity adjustment is claimed.
