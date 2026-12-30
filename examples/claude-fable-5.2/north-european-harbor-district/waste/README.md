# North European harbor district: waste system

Waste design for a 200 ha harbor district (11,000 apartments, 25,000 residents), built as an environmental
metabolism model. The full explanation is in **design-report.pdf**.

| Target | Limit | Design |
|---|---|---|
| Waste sent to landfill, incl. ash and residues, against city norm (5,160 t/yr) | -60 % (2,064 t/yr) | -88 % (637 t/yr) |
| Same, no bottom ash reused and 25 % less sorting | -60 % | -69 % |

## Files

- `design-report.pdf`: design, assumptions, validation findings, open issues
- `model.json`: DTDL interfaces (unchanged bundle of the skill)
- `graph.json`: Azure Digital Twins Explorer import file (18 twins, 37 relationships, models embedded)
- `ledger.json`: basis of every stock, flow and exchange; balances; checks; reference scenario; sensitivities
- `calculations.md`: calculation steps and check results
- `calc.py`, `waste_model.py`, `emm_lib.py`: regenerate everything with `python3 calc.py`
- `figures/`: charts used in the report

## Status of checks

Balances, targets and structural checks on the export were run locally by `calc.py`. The models were not run
through the official DTDL parser and the graph was not imported into an Azure Digital Twins instance.
