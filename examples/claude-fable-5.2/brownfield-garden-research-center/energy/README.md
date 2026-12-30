# Energy system - brownfield garden research center

Net-positive energy design for a 2,260 m2 education, research and office building on a 1.2 ha former
public-works brownfield, built as an extension of a botanical garden and conservatory campus in a humid
continental climate. The full explanation is in **design-report.pdf**; this file is only an index.

## Result

| KPI | Target | Result |
|---|---|---|
| On-site generation / annual energy use, year 1 | >= 100 % | 149.3% (146.2 / 97.9 MWh) |
| Same, year 25 with module degradation | >= 100 % | 132.4% |
| Same, -8 % sun and +10 % load | >= 100 % | 124.9% |
| Net grid exchange | > 0 | +46.0 MWh/yr |
| Building energy use intensity | <= 70 kWh/m2/yr | 37 kWh/m2/yr |

Design: 72.6 kWp roof PV + 50.6 kWp ground-mount PV on the steep south slope, 110 kW inverters,
120 kWh battery, ground-source heat pumps on a 7 x 135 m borefield, heat-recovery ventilation with night
flushing, all-electric building, net-metered grid connection.

Climate data, building form and equipment densities are stated assumptions (no city or weather file was
given). Loads use a monthly heat-balance method and a mean-day dispatch, not an hourly simulation.

## Files

| File | Content |
|---|---|
| `design-report.pdf` | goals and KPIs, design, balances, validation, assumptions, unresolved items |
| `model.json` | DTDL v2 interfaces (Twin, InputTwin, ProcessTwin, OutputTwin, SpatiotemporalBoundary) |
| `graph.json` | Azure Digital Twins Explorer import file: 12 twins + boundary, stocks, flows, boundary exchanges |
| `ledger.json` | basis, capacities and timing for every stock, flow and exchange; unresolved quantities; schema limits |
| `design.py`, `sitedata.py`, `twinlib.py` | calculations and export code (`python3 design.py` regenerates everything) |
| `results.json` | monthly and annual calculation results |
| `checks.txt` | structural checks on the export, energy balances per asset and boundary, design checks |
| `figures/` | flow diagram and charts used in the report |

## Import

In Azure Digital Twins Explorer: Import Graph, open `graph.json` (models are embedded), review, Save.
Query: `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'bgrc-en-')`.

The checks in `checks.txt` were run locally. The graph has not been imported into an Azure Digital Twins
instance or run through the official DTDL parser.
