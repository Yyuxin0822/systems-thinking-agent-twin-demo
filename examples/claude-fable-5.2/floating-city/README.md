# Floating city: five coupled systems (Claude Fable 5.2)

Environmental metabolism model of a 6.3 ha floating city for 12,000 people, generated with the `environmental-metabolism-modeling` skill on 2026-12-14. Setting assumed: Busan North Port.

| System | Result | Condition |
|---|---|---|
| Energy | net-positive, +11,837 MWh/yr (stress year +2,625) | needs 10 MWp floating PV and one 8 MW offshore turbine outside the platforms |
| Water | net-positive, +91,974 m3/yr (dry year +106,934) | needs desalination, potable reuse and a mainland user for reclaimed water |
| Waste | +925 t/yr only if imported mainland organics count | strict reading is -1,675 t/yr |
| Food | not net-positive: 4.8 % of food energy grown | net exporter of seaweed and shellfish only |
| Materials | not net-positive: -2,009 t/yr | recovers 3,249 t against 1,998 t disposed |

## Folders

- `energy/`, `water/`, `waste/`, `food/`, `materials/`: that system's simulation, builder and check scripts, simulation results, ledger, check log, and `graph.json` (a subset of the integrated graph for viewing one system).
- `integrated/`: the full `graph.json` (44 twins, 114 relationships), `model.json`, `ledger-integrated.json` (exchanges, shared assets, double-counting audit), the integrated check log, and `run_all.sh`.

All files hold the final coupled state: each system's numbers already include the loads and exchanges of the other four. Earlier single-system results (for example energy alone at +10,319 MWh/yr) are not kept.

## Rebuild

`bash integrated/run_all.sh` copies the scripts into `integrated/work`, runs the coupled pipeline and writes every graph, ledger and check log to `integrated/work/out`. It reproduces the committed files byte for byte (Python 3, standard library only). `python3 integrated/split_graph.py` rewrites the per-system graph subsets.

## Import

In Azure Digital Twins Explorer: Twin Graph, Import Graph, open `integrated/graph.json`, review and Save. The file carries the model definitions. Twin IDs use the prefix `FCE-`: `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'FCE-')`.

## Status

Checks are local only: JSON structure, model references, ledger agreement and balances. No DTDL parser run and no Azure import was done. Check logs list expected failures alongside passes (for example net-positive within the 6.3 ha alone). Weather, load, rainfall and harvest series are synthetic; most demand figures, yields and recoveries are assumptions, labeled in each ledger with the evidence where there is any. Cost, embodied carbon, nutrient balances and hull stability are not assessed.
