# North European harbor district: energy system

Energy design for a 200 ha harbor district (11,000 apartments, 25,000 residents), built as an environmental
metabolism model. The full explanation is in **design-report.pdf**.

| Target | Limit | Design |
|---|---|---|
| Purchased energy excl. household electricity (heat-extraction path) | 80 kWh/m2/yr | 68.6 |
| of which electricity | 25 kWh/m2/yr | 13.0 |
| Heat from renewable or waste energy | 100 % | 100 % |
| Electricity with a green label | 100 % | contract requirement, not verifiable here |
| Extractable waste and wastewater energy used | 80 % | 94 % |

## Files

- `design-report.pdf`: design, assumptions, validation findings, open issues
- `model.json`: DTDL interfaces (unchanged bundle of the skill)
- `graph.json`: Azure Digital Twins Explorer import file (18 twins, 49 relationships, models embedded)
- `ledger.json`: basis of every stock, flow and exchange; balances; checks; monthly dispatch; unresolved items
- `calculations.md`: calculation steps and check results
- `calc.py`, `energy_model.py`, `emm_lib.py`: regenerate everything with `python3 calc.py`
- `figures/`: charts used in the report

## Status of checks

Balances, targets and structural checks on the export were run locally by `calc.py`. The models were not run
through the official DTDL parser and the graph was not imported into an Azure Digital Twins instance.
Waste and wastewater quantities are assumptions of this design until the waste and water systems are designed.
