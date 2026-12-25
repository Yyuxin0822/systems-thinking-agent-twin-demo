# Floating city run 2: water (Claude Fable 5.2)

Brief: *Design a net-positive water system for this city* (the floating city of run 2: 6.3 hectares, 12,000 people).

Generated on 2026-12-25 with the `environmental-metabolism-modeling` skill (`AgentTwin/skills_v2`, model `dtmi:com:example:Twin;2` with a spatiotemporal boundary). Setting, areas, people and the 100 L/person/day demand are taken from the energy design in `../energy`, which was read and not changed. This is a concept model on stated assumptions, not a construction design.

## Result

The city sends **85,416 m3/yr more water to the mainland than it takes from it (+19.5 % of the water its buildings use)** in a typical year, and +71,654 m3 (+14.9 %) in a hard year. That result **depends on a user on shore taking 240 m3/day of reclaimed water**, which is assumed, not confirmed. Without that user the city is self-supplied but slightly net-negative (-2,184 m3/yr of back-up mains water).

| Asset | Size | Year (m3) |
|---|---|---|
| Roof and canopy rain collection | 38,500 m2 | 51,662 collected |
| Rainwater cistern | 1,000 m3 | 39,710 used, 12,452 overflow |
| Seawater reverse osmosis | 3 x 520 m3/day, two on duty | 249,081 desalinated, 304,432 brine |
| Drinking water reservoirs | 3,600 m3 | 288,990 into the mains |
| Membrane bioreactor reclamation plant | 1,500 m3/day | 395,789 reclaimed |
| Reclaimed water tanks and second pipe network | 1,500 m3 | 163,251 to toilets, laundry, cleaning, irrigation |
| Reclaimed water main to North Port (off-platform) | 240 m3/day | 87,600 exported |
| Outfall with blending chamber | | 449,370 (brine diluted by 144,938 surplus reclaimed water) |
| Rain gardens | 6,300 m2 of deck | 30,149 filtered to the harbour, 4,033 evapotranspired |
| Busan city main (off-platform, back-up) | 1,500 m3/day | 2,184 imported |

Buildings receive 438,000 m3/yr: 64 L/person/day of drinking water (86 % desalinated, 13 % rain, 1 % back-up mains) and 36 L of reclaimed water. All wastewater is treated; 63 % of it is used again in the city or on shore. The water plant uses 1,318 MWh/yr, inside the 1,395 MWh the energy design gave it.

## How "net-positive" is defined

Reclaimed water delivered to the mainland for use there, minus city mains water drawn from the mainland, over one year (365 simulated days). Seawater and rain falling on the platforms are not counted as mainland freshwater. The two sides differ in quality: the export is non-drinking reclaimed water and the import is drinking water, so K1 compares volumes. The analysis boundary is the 6.3 ha of platforms; the harbour, the city main and the North Port reclaimed water main are outside it.

## What the checks found

- All balances close: water on every on-site asset and across the boundary, salt around desalination and the outfall, electricity on each plant. See `checks.txt` (88 passes, no unexpected failure).
- Sizing: 54 options were scanned (cistern 0 to 6,000 m3, laundry on drinking or reclaimed water, 0 to 50 % of drinking water made from wastewater). Making drinking water from wastewater was excluded as a design rule. The cheapest remaining option (250 m3 cistern) left under 1 % electricity headroom and used 30 % of roof rain, so the rule was tightened and a 1,000 m3 cistern chosen: 67 MWh/yr less electricity for 3 % more ranking cost.
- Cut-off: the reservoirs carry full drinking water demand for 72 hours with the intake and the bridge main both shut, with 303 m3 to spare (45 m3 in the hard year).
- Hard year (rain -35 %, demand +10 %, intake shut 20 days): still net-positive, but self-supply falls to 96.8 % and electricity rises to 1,440 MWh, 46 MWh over the energy design's figure.
- Fragile points: at the 166 L/person/day that Korean homes meter, the margin falls to +1.6 % and the city draws 76,093 m3 of mains water, because the plant is sized for 100 L. Without the cistern or with laundry on drinking water, electricity exceeds the energy design's figure by 35 and 138 MWh. Desalination at 4.5 kWh/m3 exceeds it by 172 MWh.
- Untested: harbour mixing of the outfall (it leaves at 41.9 kg/m3 of salt against 34 in the harbour, and 61.6 for brine alone), nutrient and pathogen loads, sub-daily storms on the rain gardens, residents' acceptance of reclaimed water for laundry, Korean reuse law.
- Not done: DTDL parser validation, Azure import, hydraulic and treatment-process models, cost estimate, hull structure and buoyancy (the tanks hold up to 6,100 t of water). Daily rain is synthetic, fitted to the 1991-2020 monthly normals. Demand, end uses, leakage, intake closures and most electricity factors are assumptions (see `ledger.json`).

## Files

- `graph.json`: 17 twins and 57 relationships for Azure Digital Twins Explorer, with the model definitions included.
- `model.json`: the agreed model, copied unchanged from the skill.
- `ledger.json`: KPIs, capacities, every stock, flow and boundary exchange with its basis, assumptions and sources, unresolved quantities, schema limitations, and the link to the energy design.
- `results.json`: simulation output, including the option scan, monthly balance, hard year and sensitivities.
- `simulate.py`, `build.py`, `check.py`: the calculation, the graph and ledger builder, and the checks. `checks.txt` is the check log.

Rebuild: `python3 simulate.py && python3 build.py && python3 check.py` (Python 3 with numpy; fixed random seed).

Import: in Azure Digital Twins Explorer choose Twin Graph, Import Graph, open `graph.json`, review and Save. Twin IDs start with `FC2W-`: `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'FC2W-')`. `FC2W-switchgear` repeats the energy design's switchgear so this graph imports on its own.
