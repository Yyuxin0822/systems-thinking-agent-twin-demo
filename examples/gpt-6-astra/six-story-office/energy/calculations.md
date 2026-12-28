# Supporting calculations

All flow values are annual totals expressed as MWh/year over one representative 8,760-hour year; stored energy is in MWh. The period integration factor is one year. Assumptions are prospective design budgets, not observations.

## Area and generation

- Footprint = 4,800 / 6 = 800 m²; free ground = 940 − 800 = 140 m².
- Roof allocation = 600 m² modules + 200 m² access/equipment = 800 m².
- Gross facade = 2 × (20 + 40) × 24 = 2,880 m²; 500 m² PV = 17.36% of gross facade.
- Module nameplate density = assumed 22% efficiency × 1 kW/m² STC irradiance = 0.22 kWp/m².
- Roof = 600 × 0.22 = 132 kWp; annual net yield = assumed 1,050 kWh/kWp; generation = 138.6 MWh.
- Facade = 500 × 0.22 = 110 kWp; annual net yield = assumed 650 kWh/kWp; generation = 71.5 MWh.
- Total = 242 kWp and 210.1 MWh/year net AC. Net yields include all array and inverter losses; no second derating is applied.
- Assumed plane-of-array irradiation: roof 1,250 kWh/m²/year and facade weighted mean 775 kWh/m²/year. These are unverified marine-climate planning assumptions, not site data.
- Incident radiation: roof 600 × 1,250 / 1,000 = 750 MWh/year; facade 500 × 775 / 1,000 = 387.5 MWh/year.
- Aggregate rejected energy: roof 750 − 138.6 = 611.4; facade 387.5 − 71.5 = 316.0 MWh/year. These include nonconverted radiation, reflection, heat, and conversion losses. Derived net solar-to-AC efficiencies are 18.48% and 18.45%; implied performance ratios relative to 22% nameplate are approximately 84%. Solar inputs and rejection are populated graph exchanges.

## Demand budget

| Identifiable end-use assembly | kWh/m²/year | MWh/year |
|---|---:|---:|
| LED lighting | 5 | 24.0 |
| Office equipment | 12 | 57.6 |
| Ventilation fans | 4 | 19.2 |
| Space heat pumps | 10 | 48.0 |
| Cooling equipment | 3 | 14.4 |
| Hot water heat pumps | 2 | 9.6 |
| Elevators | 2 | 9.6 |
| Pumps and controls | 2 | 9.6 |
| **Total** | **40** | **192.0** |

For each row, MWh/year = EUI × 4,800 / 1,000. These electricity inputs and their electrical-origin conversion outputs are graph entries. Heating service, cooling service and ambient exchanges cannot be derived from these inputs without additional performance assumptions; they remain unresolved rather than being presented as complete thermal balances.

## Battery, distribution and stocks

Opening battery energy = closing battery energy = 0.05 MWh within assumed 0.01–0.09 MWh operating limits. Capacity is 0.1 MWh nominal, not a stock measurement. Annual AC charging is assumed 20 MWh; AC round-trip efficiency 90% gives 18 MWh discharge and 2 MWh losses. Therefore 20 − 18 − 2 = Δstock = 0. This corresponds to 200 nominal-capacity charge equivalents per year, an illustrative operating assumption. No battery generation credit is taken.

Main switchboard inputs = PV 210.1 + grid import 70 + battery discharge 18 = 298.1 MWh/year. Outputs = building 192 + battery charge 20 + grid export 86.1 = 298.1 MWh/year. Switchboard losses are included in end-use budgets or PV net yield at this schematic resolution; a detailed distribution-loss allocation is unresolved.

Electrical site boundary: 210.1 PV + 70 imports − 86.1 exports − 192 end use − 2 battery loss = 0 MWh annual stock change. Gross import 70 is assumed; export 86.1 is its balance residual. These figures establish accounting consistency only.

Expanded radiation/electrical-origin boundary: 750 + 387.5 solar + 70 grid = 1,207.5 MWh input; 611.4 + 316.0 rejected solar + 192 end-use conversion + 2 battery loss + 86.1 export = 1,207.5 MWh output. This closes the modeled energy-origin accounting; it does not establish full building heat balance because heat-pump environmental transfers and thermal stocks are absent.

## Target and sensitivity

- Total annual use = 192 + 2 = 194 MWh.
- Required on-site generation = 1.05 × 194 = 203.7 MWh.
- Ratio = 210.1 / 194 × 100 = **108.29897%**.
- Margin over required generation = 210.1 − 203.7 = **6.4 MWh/year**.
- Net export = 210.1 − 194 = **16.1 MWh/year**.
- PV output −10%: 189.09 / 194 = **97.47%**, fails.
- Building demand +10%, fixed battery losses: 210.1 / (211.2 + 2) = **98.55%**, fails.
- Maximum building EUI at 105%, fixed battery losses = (210.1 / 1.05 − 2) × 1,000 / 4,800 = **41.27 kWh/m²/year**.
- Maximum PV reduction at fixed demand = 1 − 203.7 / 210.1 = **3.05%**.

Sensitivity cases are diagnostic calculations, not alternative graph designs. All baseline energy stocks and flows used above have named graph entries; derived ratios, capacities and geometry are ledger metadata rather than transfers. The sensitivity result warns against treating the nominal arithmetic pass as robust performance.
