# Brownfield garden research center - materials

Frozen concept for the 2,260 m2 building and 1.2 ha brownfield garden extension. The design uses a protected timber superstructure, durable low-carbon concrete foundations/tanks/retaining work, screened salvage, verified-product procurement gates, replaceable building layers, and a 120-year maintained-asset target. The existing `energy/` and `water/` snapshots are read-only dependencies.

The initial construction scenario installs **5,415 t**, including **294 t salvaged products (5.43%)** and a **4,804 t candidate local allocation (88.72%)**. All **180 t installed new wood** must have verified FSC evidence. These are design/procurement assumptions; supplier availability, actual distance, FSC documentation and product Red List compliance remain unverified.

Concrete totals **1,275 m3 installed**, including **600 m3 for water structures**. With the assumed 2% loss, delivered volume is **1,301.020 m3**. Assumed A1-A3 factors of **320 vs 180 kgCO2e/m3** give **416.327 vs 234.184 tCO2e**, a **43.75% reduction**. This is a hypothetical comparison, not an EPD-based or whole-building LCA. A 240 factor gives only 25% reduction and misses the 40% target.

The modeled clean construction residue is **140.733 t**: **15.189 t returned**, **124.268 t recycled**, **1.276 t disposed**. Nominal diversion is **99.09%**, but **zero waste is missed**. Brownfield excavation, existing stock, hazardous materials, operational residuals and 120-year replacements are unresolved. Do not interpret partial nominal product-mass closure as a whole-site physical or waste balance.

## Files

| File | Purpose |
| --- | --- |
| `design-report.pdf` | Finished seven-page design, evidence limits, materials, sourcing, concrete, durability, waste and validation. |
| `model.json` | Exact unchanged bundled DTDL v2 definitions. |
| `graph.json` | Explorer envelope; 19 twins, 30 populated stocks, 85 flows, 96 relationships. |
| `ledger.json` | Capacities, quantity timing/basis, dependencies, approval protocol, service-life plan, schema extensions and 16 unknowns. |
| `inputs.json` | Explicit material quantities, loss/recovery assumptions and performance targets. |
| `calculations.py` | Standard-library read-only reproducer and export checker. |
| `calculation-results.json` | Full precision mass, sourcing, tank-shell, carbon and sensitivity calculations. |
| `material-schedule.csv` | Material receipts, installed quantities and residue fates. |
| `validation.json` | 1,397 local checks, balances and qualified goal assessments. |
| `pdf-review.json` | PDF extraction and rendered-page review record. |
| `sha256-manifest.json` | Final snapshot file hashes, excluding itself. |

## Reproduce without changing the snapshot

```bash
python calculations.py --check
```

The default is read only. `--write` was used only during preparation; do not run it on this frozen snapshot. Later design work must use a new snapshot.

All flows are totals for one initial construction campaign, not annual rates. Opening zero refers only to proposed new product stocks; existing brownfield stock is unknown. Mass is nominal finished-product-equivalent tonnes; curing water and moisture changes are unresolved. Concrete GWP is a derived ledger assessment metric linked to the concrete delivery flow, not a fabricated physical CO2 transfer. No biogenic or carbonation credit is taken.

## Azure Digital Twins Explorer

The graph includes all five exact bundled models. Resolve model-ID conflicts in an authorized instance, then use Twin Graph -> Import Graph -> graph.json -> review -> Save. No existing twins should be deleted. Query this design only:

```sql
SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'bgrc-materials-')
```

Local checks cover syntax, finite values, declared properties, model IDs, stock/flow maps, boundary selection, label lengths, unique IDs, references, containment, ledger agreement, material allocations and per-asset/aggregate nominal mass arithmetic. **No official DTDL parser or actual Azure import was run.** The [current Microsoft Learn Explorer workflow](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph) was checked solely for file workflow; the exact envelope follows the bundled skill.

## Scope, provenance and retained misses

Design inputs were restricted to the frozen current materials prompt, `prior2.txt`, the verified `energy/` and `water/` outputs and the exact original `environmental-metabolism-modeling` skill, including `references/dtdl-export.md` and `references/model.json`. No memory, other chats, reference projects, other models, runs or cases informed this proposal. All additional numerical quantities/factors are explicit engineering assumptions or targets.

Retained misses and unknowns include: nonzero disposal; unquantified excavation/contamination and operating waste; all actual product compliance and FSC/local sourcing; no verified durability or structural analysis; unknown full replacement inventory/whole-life carbon; unverified recovery contracts; salvage shortage (without salvaged pavers, reuse drops to 0.55% of the current installed-mass denominator); concrete-factor and volume sensitivities; and inherited water storm/effluent and energy performance limitations. The 120-year life is a maintained-asset design target, not a certification or a claim that every component lasts 120 years.
