# Floating city run 2: integrated (Claude Fable 5.2)

Brief: *Integrate these systems for this city* (the floating city of run 2: 6.3 hectares, 12,000 people; energy, water, waste, food and materials).

Generated on 2026-12-25 with the `environmental-metabolism-modeling` skill (`AgentTwin/skills_v2`, model `dtmi:com:example:Twin;2` with a spatiotemporal boundary). The five single-system folders next to this one were read and not changed. This is a concept model on stated assumptions, not a construction design.

## Result

Connected into one city, **all five systems stay net-positive in an ordinary year, but not in a hard year and not within the 6.3 ha**.

| System | Alone | Connected | Hard year, connected | Rests on |
|---|---|---|---|---|
| Energy (electricity, export minus import) | +3,856 MWh (+18.0 %) | **+2,613 MWh (+11.0 %)** | 898 MWh spare before the reef | floating solar and a wind turbine outside the platforms |
| Water (reclaimed water sent ashore minus mains) | +85,416 m3 | **+85,416 m3 (+19.5 %)** | +71,654 m3 | a shore user taking 240 m3/day |
| Waste (outside waste recovered minus disposal) | +1,340 t | **+878 t (+22.6 %)** | **-352 t** | 3,250 t/yr of outside food waste |
| Food (food energy sold minus bought) | +5,109 Gcal | **+5,109 Gcal (+52 %)** | +166 Gcal | a 1,225 ha leased sea farm |
| Materials (returned and grown minus primary drawn) | +274 t | **+274 t (+10.9 %)** | **-465 t** | 1,700 MWh of spare electricity for reef frames |

What integration changed:

- **Electricity.** The water, waste, food and reef loads and the biogas engine now sit on one switchgear. Consumption rises from 21,465 to 23,781 MWh/yr and the margin falls to +11.0 %, just above the energy design's own +10 % target. The reef frames alone take 1,700 MWh; without them the margin would be 19.5 %.
- **Waste.** The repair centre and materials bank send 462 t/yr to disposal that the waste design did not count. This takes waste from +1,340 to +878 t, and from +120 to -352 t in a hard year.
- **Water.** Greenhouses and the vertical farm take 4,326 m3 of reclaimed water, and 2,899 m3 of press liquor from the compost hall is treated. 143,511 m3 of reclaimed water still goes to the outfall. The reclamation plant peaks at 1,220 of 1,500 m3/day.
- **Heat.** Greenhouses take 800 of the engine's 1,063 MWh of spare heat. 263 MWh is still rejected.

The merged graph has 50 assets (from 70 twins in the five graphs) and 149 transfers (from 157).

## How the designs were joined

- **Same asset, one twin.** Platforms, buildings, switchgear, water reclamation plant, reclaimed water tanks, rain gardens, biogas engine and mainland reprocessors appeared in two to five graphs and are now one twin each. Three placeholder twins (the energy design's "water plant", the food design's "waste rooms", the materials design's "waste plant") are replaced by the real assets.
- **Same transfer, counted once.** Nine records are dropped with a reason in `ledger.json` (`droppedDoubleCounts`): food waste, packaging, bales, sludge water, the energy design's water allowance, and exchanges one design used to hand a resource to another.
- **Values that had to change.** Nine values are recomputed and get new `fc2i-` IDs (`changedFromSingleDesigns`): electricity export, reclaimed water made, surplus and outfall, reclamation plant electricity, spare engine heat. Every other value keeps its single-design ID and number.
- The hourly energy simulation was not re-run. The yearly change in load and generation is put on the export flow; import, battery use and distribution loss are kept as they were. This assumes the reef frames run only in surplus hours.

## What the checks found

- `checks.txt`: 114 passes, 4 expected failures, no unexpected failure.
- Balances close for every on-site asset and system (56 checks). Eight cannot close and are listed as OPEN with the reason: biogas energy from waste, crops grown, salt past the drinking water works, compost into soil.
- Whole-city balances close to named gaps only: energy to the biogas energy made from waste (2,825 MWh); water, material and food together to 31.5 t of compost, 287 t of crops and 99 t of sewage solids; salt to 3 t.
- **Fails, reported as failing:** all five net-positive in a hard year (waste and materials are not; the reef needs 1,700 MWh and only 898 MWh is spare); net-positive inside the 6.3 ha (no system is).
- **Trade-offs.** Solar panels and greenhouses use 90 % of the roofs, so neither can grow. The reef frames buy the materials result with most of the electricity margin. The materials residual costs the waste result 462 t. Outside the 6.3 ha the city uses 6.7 ha of water for solar, 2.6 ha of harbour bed for reef mesh and 1,225 ha of sea for the farm.
- **A revision not applied.** Taking 3,750 instead of 3,250 t/yr of outside food waste would lift hard-year waste to about +28 t (from the waste design's own scan). It is left as a recommendation because the saved waste design is not to be changed.
- Space: sized plant takes at least 5,879 m2 of hull floor (9.3 %). The market hall, repair centre, materials bank and battery room were never sized. Draft is 5.77 m against an assumed 6.0 m.
- Bridge traffic adds up to 7.3 truck loads a day (2.6 waste, 3.1 food, 1.5 goods and materials). No limit was set for the city.
- Hard years are added as if the bad conditions for each system fall in the same year.
- Untested: the five outside dependencies, acceptance by residents and harbour users, nutrients, carbon, cost, harbour mixing of the outfall. Not done: DTDL parser validation, Azure import, hourly dispatch with the added loads. 41 unresolved quantities are recorded in `ledger.json`.

## Files

- `graph.json`: 51 twins (50 assets and the boundary) and 183 relationships for Azure Digital Twins Explorer, with the model definitions included.
- `model.json`: the agreed model, copied unchanged from the skill.
- `ledger.json`: merged assets, dropped and changed records, goals, trade-offs, every stock, flow and exchange with its basis and source design, unresolved quantities, schema limits.
- `results.json`: the combined figures (electricity, water, waste, heat, space, bridge loads).
- `build.py`: reads the five folders and writes `graph.json`, `ledger.json` and `results.json`.
- `check.py`, `checks.txt`: local structure, merge, balance and goal checks.

Rebuild with `python3 build.py && python3 check.py` (Python 3, standard library only, with the five system folders alongside). To view, import `graph.json` in Azure Digital Twins Explorer. Import was not tested here.
