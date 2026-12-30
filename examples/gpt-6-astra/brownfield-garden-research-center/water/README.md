# Brownfield garden research center — water

Frozen conceptual water design for the new 2,260 m² building and 1.2 ha site, using the verified preceding `energy/` snapshot without changing it.

**Nominal result:** all **855.50 m³/year** irrigation, toilet flushing and janitorial demand is met by on-site reclaimed water and harvested rain. All **573.05 m³/year** grey/sanitary water (1.57 m³/day, every day) enters on-site treatment. The annual water balance closes. These are conditional modeled results, not verified site or treatment performance.

The design uses two independently full-capacity 2 m³/day treatment trains, a 15 m³ raw tank, 5 m³ reclaimed service tank, 220 m³ seasonal reclaimed tank, 300 m³ rain cistern and 4 m³ treated-residual tank. A separate 1,000 m³ storm vault and 300 m³ of lined terrace ponding provide 1,300 m³ usable storm capacity. Storage capacities are distinct from populated opening/closing stocks.

## Conditions and retained misses

- Reclaimed water supplies all flushing and cleaning. Surplus reclaimed water supplies 288.8975 m³/year of the 600 m³/year irrigation demand; rain supplies 311.1025 m³/year. Municipal potable water remains an essential upstream source of the recycled wastewater. There is no direct municipal nonpotable makeup.
- A 60-day rainless test requires 252.51 m³ from an initially full 300 m³ rain tank while treatment continues. A 90-day test misses by 78.765 m³. Actual daily rainfall and demand are unknown.
- A year with no irrigation produces 288.8975 m³ of surplus reclaimed water. Seasonal storage cannot contain it indefinitely. No sanitary overflow is connected to stormwater; occupancy/inflow must be limited unless a separately approved treated-effluent endpoint is established.
- The conservative 100 mm / 24-hour event produces 1,200 m³, captured on site. The actual local **5-year storm depth is unknown**. Capture is conditional on depth ≤108.33 mm, initially empty storm storage, sufficient conveyance and no upstream run-on. A 125 mm event or 20% occupied storage misses.
- “Manage on site” is interpreted as capture and filtration during the event, then controlled stormwater discharge over 72 hours. The outlet is unpermitted/unidentified. **Permanent zero discharge is not achieved.** No infiltration credit is taken on the brownfield.
- Hydraulic capacity does not establish pathogen, nutrient, chemical or reuse compliance. Ground conditions, slopes, cap protection, water quality, plant/soil tolerance, residual destination, power and cost remain unresolved.

## Deliverables

| File | Purpose |
| --- | --- |
| `design-report.pdf` | Six-page finished concept, balances, assets, assumptions, constraints and misses. |
| `model.json` | Exact bundled DTDL v2 model, unchanged. |
| `graph.json` | Populated annual Explorer export, with stocks, flows and boundary exchanges. |
| `storm-event-graph.json` | Separate 24-hour event export with 1,200 m³ stock increase. |
| `ledger.json` | Capacities, quantity timing, provenance, assumptions, unresolved records and scenario mappings. |
| `inputs.json` | Numerical planning inputs. |
| `calculations.py` | Read-only reproducer and local export validator. |
| `calculation-results.json` | Annual, monthly, storage and stress-test results. |
| `validation.json` | 784 local checks, per-asset balances and limitations. |
| `pdf-review.json` | Reopened PDF and rendered-page review record. |
| `sha256-manifest.json` | Final file hashes, excluding the manifest itself. |

Reproduce without modifying the frozen snapshot:

```bash
python calculations.py --check
```

The preparation-only `--write` flag emits results and should not be run against the committed snapshot. Future changes should use a separate design snapshot.

## Azure Digital Twins Explorer

Both graphs use the agreed Explorer JSON envelope and include the five exact bundled model definitions. Upload the models if needed, resolve existing model-ID conflicts, then select **Twin Graph → Import Graph → graph.json → review → Save**. Import the storm file only as a separate alternative scenario. Its `bgrc-water-storm-` IDs refer to the same physical design through ledger mappings; do not add its water volumes or area to the annual case. Import does not delete unrelated twins.

```sql
SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'bgrc-water-')
```

**No official Microsoft DTDL parser or live Azure import was run.** Local validation checks syntax, finite values, declared properties, model/relationship references, labels, IDs, stock and flow maps, units, ledger agreement, containment, capacities and numerical balances. The current [Microsoft Learn Explorer documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph) was checked solely for JSON import workflow. Exact envelope structure follows the bundled reference.

## Provenance and integration

Inputs were limited to the frozen human requests, the verified preceding energy folder at commit `9961d3a442d25697d98fa384ef5aedcb94212d0a`, and the exact original `environmental-metabolism-modeling` skill and bundled `references/dtdl-export.md` and `references/model.json`. No memory, other chats, reference projects, other models or runs informed the design. All added numerical values are explicit engineering assumptions.

The preceding energy footprint (1,130 m² building and 900 m² canopy) is preserved. A continuous waterproof canopy collector is a new dependency. Water utilities receive a 6 MWh/year allowance; if the preceding 3.5 MWh/year site-pump budget overlaps, the extra 2.5 MWh/year leaves nominal energy coverage at 157.63%. This is a screening comparison, not a revision or full revalidation of the frozen energy design.
