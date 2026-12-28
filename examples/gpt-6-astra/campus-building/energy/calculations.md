# Reproducible annual calculations

All energy flows refer to one 365-day design year and use MWh/year. Multiply by the one-year accounting factor to compare with MWh stock changes. Capacity, floor area and power ratings are not energy stocks. Numerical inputs below are explicit design assumptions unless specified as the user brief.

## Demand budget

| Physical assembly | MWh/year |
|---|---:|
| Heat pumps and air handlers, including heating, cooling, moisture control and fans | 130 |
| Interior luminaires | 35 |
| Plug and IT equipment | 140 |
| Hot-water heat pumps | 20 |
| Lifts | 5 |
| Building controls | 10 |
| **Building subtotal** | **340** |
| Grounds lights and pumps | 5 |
| Battery auxiliary electrical input | 5 |
| Battery conversion losses | 4 |
| Switchboard/cable loss | 2 |
| **All operational use** | **356** |

Building EUI = 340 × 1,000 / 3,400 = **100 kWh/m²/year**. These budgets are not occupancy-derived or simulation-derived. The unspecified campus programme is the largest demand uncertainty. Heating/cooling thermal outputs and COP are not inferred from the electrical budget.

## PV conversion

Each array: 1,000 m² modules × 0.20 STC efficiency × 1 kW/m² reference irradiance = 200 kWp. Two arrays give 400 kWp. Each has a 180 kW AC inverter capacity; DC/AC ratio = 1.111. Annual clipping is embedded in the assumed aggregate performance ratio, not independently simulated.

Per array: incident plane-of-array energy = 1,000 m² × 1,600 kWh/m²/year / 1,000 = 1,600 MWh/year.

AC generation = incident energy × 0.20 × 0.78125 = **250 MWh/year per array**, or **500 total**. The equivalent specific yield is 1,600 × 0.78125 = 1,250 kWh/kWp/year. The remaining 1,350 MWh per array is represented once as an outward exchange of unharvested solar energy, combining reflection and thermal/conversion losses. It is not all useful heat.

PVWatts documentation distinguishes system, inverter and temperature effects. This simplified PR already includes those effects; adding the documentation's default losses again would double-count them. Neither the assumed irradiation nor PR is validated for a real site.

## Battery and distribution

Battery cycle charging = 40 MWh; discharge = 40 × 0.90 = 36 MWh. Auxiliary use = 5 MWh. Heat rejection = (40 − 36) + 5 = 9 MWh. Stored energy opens and closes at 0.100 MWh. Thus **40 + 5 − 36 − 4 − 5 = 0 MWh stock change**. Nominal capacity is 0.200 MWh, with a proposed usable window 0.020–0.180 MWh. Annual cycle input divided by nominal capacity is 200 equivalent nominal charge-throughput cycles; this is not proof of feasible hourly dispatch. The separate 100 kW power limit has not been checked against time series.

Illustrative PV allocation: 180 MWh direct load, 40 MWh cycle charging and 280 MWh export = 500 MWh. Annual end-use load is 345 MWh; battery auxiliaries and cable loss add 7 MWh. These 352 MWh receive 180 MWh direct PV + 36 MWh battery discharge + 136 MWh grid imports. The split is an accounting scenario, not a simulated dispatch forecast.

Switchboard input = PV 500 + grid 136 + battery 36 = **672 MWh**. Output = terminal loads 345 + battery charge 40 + battery auxiliaries 5 + grid export 280 + cable heat 2 = **672 MWh**. Battery discharge is internal transfer and is not counted twice in site generation or consumption.

Electrical site identity: **PV 500 + import 136 = export 280 + use 356**, with no annual battery stock change. Net grid export = 280 − 136 = **144 MWh**.

## Target and sensitivity

Generation/use = 500 / 356 = **1.404494 = 140.45%**. Required output = 1.05 × 356 = **373.8 MWh**; headroom = **126.2 MWh**. Minimum annual specific yield = 373.8 × 1,000 / 400 = **934.5 kWh/kWp**.

| Scenario | PV MWh | Use MWh | Generation/use | 105% result |
|---|---:|---:|---:|---|
| Base assumptions | 500 | 356 | 140.45% | Conditional pass |
| PV −15% | 425 | 356 | 119.38% | Conditional pass |
| Use +15% | 500 | 409.4 | 122.13% | Conditional pass |
| Both changes | 425 | 409.4 | 103.81% | Fail |

These alternative arithmetic scenarios do not change the base graph, and do not predict uncertainty probabilities or hourly imports/exports. No redesign was made to conceal the failed combined case.

## Physical closure and space

The modeled full-energy boundary receives solar 3,200 and imported electricity 136 MWh, and releases unharvested solar 2,700, battery heat 9, cable heat 2 and exported electricity 280 MWh. Known-flow residual = **3,200 + 136 − 2,700 − 9 − 2 − 280 = 345 MWh**. This equals the electrical input to terminal loads. Their thermal/service outputs, ambient transfers and building thermal stock changes are unknown and explicitly unresolved. The residual is not set to zero by inventing an exchange. Solar radiation and electricity may be added in a first-law energy check, but only PV AC generation enters the delivered-energy KPI.

Space: 1,700 m² building footprint + 1,400 m² canopy + 50 m² battery/electrical compound + 1,850 m² access/landscape = **5,000 m²**. Assumed two-storey floor area = 2 × 1,700 = **3,400 m²**. Roof allocation 1,400 + remaining 300 = **1,700 m²**. Each array's 1,000 m² module area fits within its 1,400 m² allocation; detailed row spacing and setbacks remain unverified. No roof area is added to ground footprint.
