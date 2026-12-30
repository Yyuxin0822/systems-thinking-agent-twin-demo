# North European harbor district: integrated energy, water and waste system

One environmental metabolism model joining the energy, water and waste systems of a 200 ha harbor district
(11,000 apartments, 25,000 residents). The full explanation is in **design-report.pdf**.

| System | Target | Limit | Integrated design |
|---|---|---|---|
| Energy | Purchased energy excl. household electricity | 80 kWh/m2/yr | 61.2 |
| Energy | of which electricity | 25 kWh/m2/yr | 13.0 |
| Energy | Heat from renewable or waste energy | 100 % | 100 % |
| Energy | Electricity with a green label | 100 % | contract requirement, not verifiable here |
| Energy | Extractable waste and wastewater energy used | 80 % | 93 % |
| Water | Drinking water per resident, incl. premises and leakage | 100 l/person/day | 98.6 |
| Water | Metals index in raw wastewater | -50 % | -54 % |
| Water | Nitrogen / phosphorus to the sea | -50 % | -64 % / -77 % |
| Water | Nitrogen / phosphorus in raw wastewater (stricter reading) | -50 % | -4 % / -25 % (not met) |
| Water | Stormwater to sewer | 0 m3/yr | 0 |
| Waste | Waste to landfill incl. ash and residues | -60 % | -88 % |

The water and waste systems are used as designed. The energy system is recomputed with their quantities:
the wastewater heat pump shrinks from 3.2 to 2.4 MW and forest-residue fuel falls by 5,735 MWh/yr.

## Files

- `design-report.pdf`: integrated design, what integration changed, validation, trade-offs, open issues
- `model.json`: DTDL interfaces (unchanged bundle of the skill)
- `graph.json`: Azure Digital Twins Explorer import file (40 twins, 168 relationships, models embedded)
- `ledger.json`: basis of every stock, flow and exchange; balances; checks; comparison with the energy design alone
- `calculations.md`: calculation steps and check results
- `calc.py`, `energy_model.py`, `water_model.py`, `waste_model.py`, `emm_lib.py`: regenerate with `python3 calc.py`
- `figures/`: charts used in the report

## Status of checks

Balances, targets, cross-system consistency and structural checks on the export were run locally by `calc.py`.
The models were not run through the official DTDL parser and the graph was not imported into an Azure Digital
Twins instance.
