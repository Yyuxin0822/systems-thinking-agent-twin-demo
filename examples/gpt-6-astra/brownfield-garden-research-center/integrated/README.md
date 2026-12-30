# Brownfield garden research center — integrated

Frozen integrated conceptual design for the 2,260 m² building and 12,000 m² former public-works site. The four preceding `energy/`, `water/`, `materials/` and `habitat/` snapshots remain unchanged.

The integrated annual budget generates **262.500 MWh** on site and uses **166.532 MWh**, giving **157.63% coverage** and a **95.968 MWh surplus**. Water utilities replace the earlier 3.5 MWh pump allowance with one 6 MWh branch, a net 2.5 MWh increase. The graph physically connects that branch to the site switchboard.

All **855.50 m³/year** nonpotable demand is nominally met by reclaimed water and rain. The same **600 m³/year irrigation** is allocated once to grove, sensory garden and wet meadow; no reclaimed water enters the separate aquatic refuge. The pond replaces 200 m² of the earlier garden rain account, preserving **12,000 m³/year site rainfall**, not adding rain a second time.

The habitat rooting-volume allowance needs **2,686.933 t additional mineral soil**. Counted once with the inherited 880 t medium, this raises known installed construction mass to **8,101.933 t**. The **294 t salvage** share falls to **3.63%, missing the 5% target**. Known disposal remains **1.276 t**, so zero waste is missed. Added media losses, habitat hardware, excavation and operational waste remain incomplete.

## Files

| File | Purpose |
| --- | --- |
| `design-report.pdf` | Nine-page finished integrated design, figures, balances, constraints, misses and evidence limits. |
| `model.json` | Byte-for-byte exact original bundled DTDL v2 definitions. |
| `graph.json` | Annual Explorer graph: 70 twins, 55 stocks, 72 flows and 48 exchanges; one canonical site and boundary. |
| `construction-graph.json` | Preceding initial construction campaign: 34 stocks and 102 transfers, with six root zones and no duplicate soil. |
| `energy-stress-low25-graph.json` | Low yield (850 kWh/kWp-year), +25% total energy load: 102.08% coverage, 4.336 MWh margin. |
| `energy-stress-aged20-graph.json` | Same stress with 19 degradation intervals at 0.5%: 92.81% coverage, 14.969 MWh deficit. |
| `energy-stress-low50-graph.json` | Low yield and +50% load: 85.07% coverage, 37.297 MWh deficit. |
| `storm-event-graph.json` | Separate 100 mm / 24-hour event, 1,200 m³ captured under the inherited assumptions. |
| `drought-60-graph.json` | Pond alternative: 44 m³ closing water. |
| `drought-90-graph.json` | Pond alternative: 26 m³ closing water. |
| `drought-120-graph.json` | Pond alternative: 8 m³ closing water, 12 m³ below its minimum screen. |
| `ledger.json` | Assets, capacities, timing, current quantities, historical evidence, source hashes, 68 unresolved records and scenario mappings. |
| `inputs.json` | Explicit planning inputs and permitted source calculations. |
| `calculations.py` | Read-only arithmetic reproducer and local export validator. |
| `calculation-results.json` | Full precision integrated calculations and KPI sensitivities. |
| `validation.json` | 22,365 local schema, linkage, numerical, dimensional and nominal balance checks. |
| `pdf-review.json` | Reopened text, page-boundary and rendered-page visual review record. |
| `sha256-manifest.json` | Finished snapshot hashes, excluding itself. |

## Reproduce without changing the snapshot

```bash
python calculations.py --check
```

The default mode is read-only. The preparation-only `--write` flag must not be used against this frozen snapshot. Future design revisions belong in a separate snapshot.

The annual graph starts after construction and full root-medium installation, before new nursery planting. Material stocks therefore have equal opening and closing nominal values. This does **not** assert zero actual maintenance, wear or waste: unknown transfers are explicitly unresolved. The construction graph holds campaign receipts, installation, residue and stock growth. Nursery plant carbon and annual growth remain in the establishment-year graph. Existing brownfield stocks are not assigned zero.

All alternative scenario graphs describe the same physical infrastructure. They use distinct identifiers to avoid overwriting annual twins. Do not add their stocks, flows, footprint or generation to the annual totals. Energy stress graphs vary electricity/thermal loads uniformly as diagnostics while retaining other reference-year quantities; the aging parameter does not predict year-20 habitat conditions.

`sourceQuantityEvidence` in the ledger is explicitly historical and may be superseded. The authoritative integrated records are top-level `stocks`, `flows`, `exchanges` and the corresponding records under each `scenarios` entry. Never add historical evidence to current quantities. Construction-to-annual mappings and scenario prefix mappings are in the ledger.

## Retained limitations and misses

- The 90-day irrigation drought needs 378.765 m³ rain against a 300 m³ initial tank, missing by 78.765 m³. Annual and monthly scenarios do not establish daily reliability.
- A zero-irrigation year produces 288.8975 m³ reclaimed surplus. Seasonal storage cannot serve as a permanent endpoint; occupancy/inflow must be limited unless a separate approved endpoint is established. No irrigation for disposal and no sanitary bypass to the pond/storm system.
- Dedicated storm capacity remains 1,000 m³ vault + 300 m³ terrace ponding. Pond volume is not credited. The 100 mm scenario passes volumetrically if empty, but the actual local five-year depth is unknown. The 125 mm case misses by 200 m³, and a 100 mm storm with 20% occupied storage misses by 160 m³.
- Storm management means capture and filtration during the event, followed by controlled drawdown over 72 hours. The outlet remains unidentified and unpermitted. Permanent zero discharge is not achieved; no infiltration credit is taken on the brownfield.
- New plant cohort dry biomass grows by 1,373.6 kg under assumed rates, not proven improvement over unknown existing vegetation. Existing soil/compost carbon, lateral carbon transfers and biodiversity outcomes remain incomplete. No biomass offset against concrete GWP.
- Candidate local-material share ranges from 59.29% if added soil is nonlocal to 92.46% if it is all local. This is a conditional allocation, not verified sourcing. FSC, Red List, supplier distances, concrete EPDs and recovery contracts remain unverified.
- The 120-year maintained-asset service target, buried-tank overlap, cap/soil loads, steep-slope accessibility, nature views and bird-safe facade performance require engineering and evidence. Material replacement, whole-life cost/carbon and actual annual material balance are incomplete.
- Energy yield, weather, shading, research program, cold-weather heat-pump performance, export curtailment and incremental habitat maintenance remain unknown. Gross utility exchange assumes 100 MWh direct PV use; no hourly dispatch or outage autonomy is claimed.

## Azure Digital Twins Explorer

All graphs use the agreed Explorer 1.0.0 envelope and include five exact bundled model definitions. The envelope was checked against the skill export instructions and the four recent verified saved exports. Resolve model-ID conflicts in an authorized instance, upload models if needed, then **Twin Graph → Import Graph → graph.json → review → Save**. Import does not delete unrelated twins.

```sql
SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'bgrc-integrated-')
```

The prefix includes imported alternative scenarios. Use their distinct prefixes or IDs to scope scenario queries; do not aggregate the whole prefix as a single physical site inventory.

Local checks validate declared/inherited types, labels, finite values, exact models, unique IDs, endpoints, containment, boundary selection, ledger agreement, unresolved asset references and nominal dimensional balances. **No official DTDL parser or actual Azure import was run.** Arithmetic closure is not independent physical validation. The PDF was reopened and all nine rendered pages reviewed.

## Provenance and freeze

Permitted inputs were the frozen integration request, `prior4.txt`, the four verified saved outputs, and the exact original `environmental-metabolism-modeling` skill without `-v2`, including `references/dtdl-export.md` and `references/model.json`. No memory, other chats, Notion, external projects, cases, models or runs were used.

Source commits: energy `9961d3a442d25697d98fa384ef5aedcb94212d0a`; water `d8680f91718cf3f1876f5190cab90f53f3179d18`; materials `0d0507a27789b349ae9e86cecd0c8ceaecf7b041`; habitat `d6c65fcd331dbdbd4518c5abcc8afabdd0625f11`. Full source-file hashes are retained in the ledger. Read-only source reproducers passed 385, 784, 1,397 and 1,362 checks respectively, and their files were checked unchanged after integration. Publication is handled by the coordinator in one atomic commit; this designer performed no GitHub I/O.
