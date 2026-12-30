# Integrated design - brownfield garden research center

Integration of the energy, water, materials and habitat systems for the 2,260 m2 education, research and
office building and its 1.2 ha brownfield site (botanical garden extension, humid continental climate).
The full explanation is in **design-report.pdf**; this file is only an index.

## Result

| System | Integrated result |
|---|---|
| Energy | on-site generation 152% of use (10-year mean 143 / 94 MWh/yr); net export +46.9 MWh/yr |
| Water | 0 % municipal water for irrigation, flushing and cleaning; potable 167 m3/yr; peak wastewater 1.56 of 1.57 m3/day treated on site; 0 m3 off site in the 90 mm storm (assumed depth) |
| Materials | 621 tCO2e upfront (275 kgCO2e/m2); concrete 44% below benchmark; 34% salvaged; 88% within 500 km; 99.5% of waste diverted, 11 t to landfill |
| Habitat | condition score 0.08 -> 0.54; live biomass 2.9 -> 21.2 t dry matter; 84% of site in native communities |

Each system still meets its goals with the others present. Revisions made by integration:

- Water-system electricity: the 6.0 MWh/yr allowance in the energy design is replaced by the 2.0 MWh/yr the water design needs. The site panel feeds the water plant directly, so the load is counted once.
- Ten-year view: PV output is averaged over ten years of module degradation (0.978 of year 1) and the borefield heat gain is accumulated (56 MWh by 2039 if nothing conducts away).
- Sludge: over ten years the settling tank is pumped out twice, so the haul (0.32 m3/yr average) is now a recorded flow to the municipal septage station, not an open item.
- Compost: the 280 t of campus compost is one delivery. Materials counts it in fresh tonnes and habitat in organic dry matter; the two entries are cross-referenced so it is not added twice.
- Paving: the habitat path (420 m x 1.8 m), the outdoor classroom and the four EV bays of the energy design need 988 m2, more than the 900 m2 of paving the water design relies on. The path is narrowed to 1.5 m (still accessible), bringing the total to 862 m2.

All figures rest on the stated assumptions of the four system designs (representative climate, assumed
storm depth, assumed existing structures and baseline vegetation, concept-stage take-offs). One site
contamination assessment is the largest open item and affects all four systems.

## Files

| File | Content |
|---|---|
| `design-report.pdf` | goals, how the systems fit, cross-system exchanges, revisions, balances, trade-offs, validation, unresolved items |
| `model.json` | DTDL v2 interfaces |
| `graph.json` | Azure Digital Twins Explorer import file: 60 twins (incl. boundary), 225 relationships; one twin per physical asset |
| `ledger.json` | basis per stock, flow and exchange; cross-system exchanges; revisions; unresolved quantities; schema limits |
| `design.py`, `sitedata.py`, `twinlib.py` | merge, cross-checks and export code (`python3 design.py` regenerates everything) |
| `inputs/` | frozen copies of the four system models and their check results, re-run by `design.py` |
| `results.json` | integrated KPI values and cross-system quantities |
| `checks.txt` | structural checks on the export, balances per asset and system, cross-system checks |
| `figures/` | exchange diagram, land chart and per-system flow diagrams from the merged graph |

## Import

In Azure Digital Twins Explorer: Import Graph, open `graph.json` (models are embedded), review, Save.
Query: `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'bgrc-int-')`. The integrated graph has its own
ID prefix and does not need the four single-system graphs.

The checks in `checks.txt` were run locally. The graph has not been imported into an Azure Digital Twins
instance or run through the official DTDL parser.
