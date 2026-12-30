# Materials system - brownfield garden research center

Materials design for the 2,260 m2 education, research and office building and its 1.2 ha brownfield site
(botanical garden extension, humid continental climate). The full explanation is in **design-report.pdf**;
this file is only an index.

## Result

| Goal | Result |
|---|---|
| Avoid Red List materials | specification with named substitutions; 12 product families need ingredient disclosure at procurement (not verifiable yet) |
| Reuse salvaged materials | 8 salvaged material types, 34% of installed mass (rests on assumed quantities in the old yard structures) |
| FSC-certified, responsibly sourced wood | 100 % of new wood FSC by specification; the rest salvaged |
| Local materials | 88% of installed mass from within 500 km, 98% within 1,000 km |
| Reduce embodied carbon of concrete | 44% lower per m3 than the benchmark mix, and a mass-timber frame instead of a concrete one |
| Service life over 100 years | structure designed for 150 years; 90% of mass in 100-year elements |
| Aim for a zero-waste site | 99.5% of deconstruction and construction waste reused or recycled; 11 t still to landfill |

Upfront embodied carbon (A1-A3, building and site): 621 tCO2e, 275 kgCO2e/m2.

The bill of materials is a concept-stage take-off; carbon factors are typical values, not supplier EPDs;
the existing structures and soil contamination are assumed pending an audit and a site assessment.

## Files

| File | Content |
|---|---|
| `design-report.pdf` | goals and KPIs, design, bill of materials, balances, validation, substitutions, unresolved items |
| `model.json` | DTDL v2 interfaces |
| `graph.json` | Azure Digital Twins Explorer import file: twins, stocks, flows (`materials`, supporting `embodied-carbon` and `materials-100y`) |
| `ledger.json` | basis per stock and flow (source class, distance, service life, Red List screening); unresolved quantities; schema limits |
| `design.py`, `sitedata.py`, `twinlib.py` | calculations and export code (`python3 design.py` regenerates everything) |
| `results.json` | bill of materials and KPI results |
| `checks.txt` | structural checks on the export, mass and carbon balances, design checks |
| `figures/` | flow diagram and charts used in the report |

## Import

In Azure Digital Twins Explorer: Import Graph, open `graph.json` (models are embedded), review, Save.
Query: `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'bgrc-ma-')`.

The checks in `checks.txt` were run locally. The graph has not been imported into an Azure Digital Twins
instance or run through the official DTDL parser.
