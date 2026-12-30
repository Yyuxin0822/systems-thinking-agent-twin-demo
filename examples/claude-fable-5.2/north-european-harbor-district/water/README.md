# North European harbor district: water system

Water design for a 200 ha harbor district (11,000 apartments, 25,000 residents), built as an environmental
metabolism model. The full explanation is in **design-report.pdf**.

| Target | Limit | Design |
|---|---|---|
| Drinking water per resident, incl. premises and leakage | 100 l/person/day | 98.6 |
| Metals index in raw wastewater | -50 % | -54 % |
| Nitrogen / phosphorus discharged to the sea | -50 % | -64 % / -77 % |
| Nitrogen / phosphorus in raw wastewater (stricter reading) | -50 % | -4 % / -25 % (not met) |
| Stormwater to sewer | 0 m3/yr | 0 |

## Files

- `design-report.pdf`: design, assumptions, validation findings, open issues
- `model.json`: DTDL interfaces (unchanged bundle of the skill)
- `graph.json`: Azure Digital Twins Explorer import file (18 twins, 72 relationships, models embedded)
- `ledger.json`: basis of every stock, flow and exchange; balances; checks; reference scenario; unresolved items
- `calculations.md`: calculation steps and check results
- `calc.py`, `water_model.py`, `emm_lib.py`: regenerate everything with `python3 calc.py`
- `figures/`: charts used in the report

## Status of checks

Balances, targets and structural checks on the export were run locally by `calc.py`. The models were not run
through the official DTDL parser and the graph was not imported into an Azure Digital Twins instance.
