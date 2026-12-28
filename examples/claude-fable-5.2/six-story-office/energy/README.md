> **Prompt:** Design an energy system that generates at least 105% of annual energy use on site for a six-story, 4,800 m² office building on a 940 m² site in a marine climate. Save this to the repo https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/claude-fable-5.2/examples/claude-fable-5.2/six-story-office/energy and do not change it later.
>
> **Model:** Claude Fable 5.2 (`claude-fable-5-2`) · **Date:** 2026-12-28 · **Skill:** environmental-metabolism-modeling

# Six-story office: net-positive energy system

**Result: goal met in the model.** On-site PV generates **218.5 MWh/yr** against **147.4 MWh/yr** of site energy use, a ratio of **148 %** (target ≥ 105 %). The result rests on assumed loads, climate data and a full-parcel PV canopy; see "Not tested".

## Goal and how it is measured

| Item | Definition |
|---|---|
| Resource | Site energy, all electric (no on-site combustion) |
| Boundary | The 940 m² parcel: property lines, ground to top of PV canopy, plus the borehole volume under the slab |
| Period | One typical year, first full operating year, 8,760 h |
| Generation | AC output of the on-site PV inverters |
| Use | All electricity used on site: end uses plus battery losses |
| Target | Generation ÷ use ≥ 1.05 |

Two robustness criteria were added by design judgment and were not in the prompt: the ratio must stay ≥ 1.05 with year-25 modules, and with use +15 %, solar −5 % and year-25 modules together.

## Design

| Asset | Size | Role |
|---|---|---|
| PV canopy over roof and setbacks | 846 m² modules on a 940 m² plane, 190.4 kWp, 5° south | 200.3 MWh/yr AC |
| South facade spandrel PV, floors 3–6 | 138 m², 27.6 kWp | 18.3 MWh/yr AC |
| Inverters and main switchboard | 190 kW AC, bidirectional meter | Conversion and distribution |
| Battery | 200 kWh / 100 kW | Raises self-sufficiency from 60 % to 78 % |
| Ground-source heat pumps | 70 kW thermal, radiant floors, free cooling | Heating, cooling, hot water |
| Borehole field under the slab | 8 × 150 m | Heat source and sink |
| Heat-recovery air handlers | 2.4 m³/s, 75 % recovery | Ventilation |
| Envelope | Triple glazing 0.9, walls 0.15, roof 0.12 W/m²K, exterior blinds, operable windows | Cuts heating to 14 MWh thermal |
| Utility feeder (off site) | 250 kVA service assumed | Imports 32.1, receives 103.2 MWh/yr |

Annual electricity use by end use (MWh): workplace equipment 90.1, lighting 32.7, heat pumps 9.6 (heating 3.4, hot water 5.0, pumps 1.0, cooling 0.3), fans 6.2, elevators 6.0, battery losses 2.8. Site energy intensity is 30.7 kWh/m²·yr; the goal holds up to 43.4 kWh/m²·yr.

## Design revisions

| Step | Change | Result |
|---|---|---|
| R0 | PV on the 800 m² roof only (640 m² modules, 144 kWp) | 103.1 %: **fails** the goal |
| R1 | Canopy extended over the whole 940 m² parcel (190 kWp) | 136.0 %: meets the goal, but 102 % in the adverse year-25 case |
| R2 (selected) | R1 plus south facade PV | 148.2 %; 111.2 % in the adverse year-25 case |
| Loads | First load estimate (22 kWh/m²·yr) judged too optimistic; lighting, equipment, fans, infiltration and heat pump efficiency made more conservative | Use rose from 106 to 147 MWh/yr |
| Borefield | 12 boreholes gave 27 W/m peak extraction; cut to 8 | 39.9 W/m, within the 45 W/m limit |
| Battery | 0, 100, 200, 400 kWh compared | 200 kWh kept; 400 kWh adds only 3.5 points of self-sufficiency |

Trade-off: the facade PV is not needed for the stated goal. It buys margin against load growth and module ageing. Its yield is 662 kWh/kWp against 1,052 for the canopy, so it will cost more per kWh; cost was not evaluated.

## Validation

`check_export.py` ran 46 local checks; 45 pass.

- **Failed:** `OPT-R0_roof_only`, the rejected roof-only option at 103.1 %. It is kept in the report as the reason for the canopy.
- **Balances:** every on-site asset and the boundary close to within 1e-13 MWh. Boundary: 1,352.5 in − 1,361.2 out = −8.6 MWh change in borefield heat.
- **Goal:** 218.5 ÷ 147.4 = 148.2 %, recomputed from `graph.json` and equal to `results.json` and `ledger.json`.
- **Robustness:** year-25 modules 134.6 %; use +15 % 128.9 %; solar −5 % 140.8 %; all three together 111.2 %.
- **Performance:** canopy yield 1,052 kWh/kWp at performance ratio 0.83; design heat load 62.9 kW; peak export 183 kW; peak import 46 kW.
- **Spatial:** canopy 940 m² = site 940 m²; facade PV 138 ≤ 153.6 m² of spandrel; 8 boreholes ≤ 20 positions at 6 m spacing.

The envelope heat loss (245 MWh) is the closing term of the floors' heat balance, so that balance closes by construction; the independent check is only that it lies between the losses at the heating and cooling set-points (150 and 611 MWh).

## Not tested

- No official DTDL parser validation and no import into Azure Digital Twins. Checks here are local.
- No hourly building simulation or weather file. Thermal loads use a monthly quasi-steady method; PV uses average-day profiles per month.
- Zoning for a canopy to the property line, building height, canopy structure, glare, and shading by neighbours (3 % allowance on the canopy, 20 % on the facade).
- Utility acceptance of about 183 kW of export, four times peak load.
- Multi-year borefield temperature drift; net extraction is 8.6 MWh/yr.
- Cost, embodied carbon, operational carbon, occupant comfort, and tenant compliance with the equipment load budget (18.8 kWh/m²·yr). No numbers are claimed for these.

## Assumptions

- "Marine climate" is taken as ASHRAE zone 4C with Seattle, WA (47.6° N) as reference. No address was given.
- Monthly horizontal irradiation is the NREL 1961–1990 set for Seattle as recalled (1,232 kWh/m²·yr); the source page could not be fetched in this run. Air temperatures are the Seattle-Tacoma 1991–2020 normals, looked up in this run.
- Massing: six 800 m² plates, 32 m × 25 m, long sides south and north, 3.9 m floor to floor, leaving 140 m² of open setback.
- 240 occupants, 85 % attendance, 250 workdays, 07:00–18:00. The hourly dispatch uses 5 workdays in every 7 without holidays.
- Loads follow the inventory in `calc_design.py`. All inputs are listed at the top of that file and copied into `results.json`.
- Electricity, heat and sunlight are all recorded as energy in MWh so each asset obeys the first law; the 105 % goal counts electricity only.

Unresolved quantities and schema limits are recorded in `ledger.json` under `unresolved` and `schemaLimitations`.

## Files

| File | Content |
|---|---|
| `model.json` | Bundled DTDL v2 interfaces from the skill, unchanged |
| `graph.json` | Explorer import file: 1 boundary, 15 asset twins, 47 relationships, 21 flows, 3 stocks, 12 boundary exchanges; model definitions included |
| `ledger.json` | Methods, capacities, KPIs, options, assumptions, unresolved items, schema limits |
| `results.json` | Full calculation output |
| `checks_report.json` | Check results and per-asset balances |
| `calc_design.py`, `build_export.py`, `check_export.py` | Run in this order with Python 3, standard library only |

To import: in Azure Digital Twins Explorer choose Import Graph, open `graph.json`, review and Save. The file carries the models, so none need to be uploaded first. Query this design alone with `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'sso-en-')`.

Sources: [Climate of Seattle, 1991–2020 normals](https://en.wikipedia.org/wiki/Climate_of_Seattle)
