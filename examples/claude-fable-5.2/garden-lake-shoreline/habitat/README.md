# Garden lake shoreline: habitat system

Design of a habitat system for the lake shorelines of a public garden (24 ha of lakes, 9.2 km of shoreline, humid continental climate, eroded near-vertical turf banks over 1.5 m high). Goals: restore native habitat, reduce erosion, improve lake water quality.

**Read `design-report.pdf` first.** This README only lists the files.

Design inputs were the task prompt and the environmental-metabolism-modeling skill only. Every site quantity other than lake area, shoreline length and the bank description is a labelled assumption (see `ledger.json` → `inputs`).

## Result in brief

| | Before | 2036 |
|---|---|---|
| Native habitat | 0 ha | 18.1 ha on 90% of the shoreline |
| Planted shallows, share of lake area | 0% | 29% |
| Bank soil eroded into the lakes | 1,236 t/year | 58 t/year (−95%) |
| Phosphorus entering the lakes | 529 kg/year | 90 kg/year (−83%) |
| Lake total phosphorus supported by those loads | about 160 µg/L | about 30 µg/L |

The erosion result follows from an assumed performance of established planted banks. The lake phosphorus figures leave out release from old sediment and waterfowl, so they are indicative.

## Files

| File | Content |
|---|---|
| `design-report.pdf` | Design, assumptions, validation, unresolved issues |
| `model.json` | DTDL interfaces (unchanged from the skill) |
| `graph.json` | Twins and relationships for Azure Digital Twins Explorer, models embedded |
| `ledger.json` | Every stock, flow and exchange with yearly values; assumptions; baseline; bill of quantities; unresolved items; schema limits |
| `results.json` | Model output: geometry, KPIs, option sweep, sensitivity, balances |
| `validation.json`, `checks.txt` | Checks of the exported files, balances, performance checks, what was not tested |
| `calculations.py` | The model (standard library only) |
| `export.py` | Writes `results.json`, `graph.json`, `ledger.json` |
| `check.py` | Independent check; reads only the exported JSON |
| `report.py` | Figures and the PDF (needs matplotlib, reportlab, Pillow) |
| `figures/` | Figures used in the report |

Reproduce: `python3 calculations.py && python3 check.py && python3 report.py`

## Import

In Azure Digital Twins Explorer: Import Graph → open `graph.json` → review → Save. Twin IDs start with `gls-hab-`:

```
SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'gls-hab-')
```

Graph flow values are mean annual rates over 2027–2036 (`flowToStockFactor` = 10).

## Status of checks

Checked locally: JSON structure, IDs, model references, boundary references, ledger agreement, and stock-flow balances for every asset and the boundary in nine systems (28 of 28 pass); 16 of 16 performance and physical checks with a target pass.

Not done: import into an Azure Digital Twins instance, validation with the official DTDL parser, any field measurement, cost.
