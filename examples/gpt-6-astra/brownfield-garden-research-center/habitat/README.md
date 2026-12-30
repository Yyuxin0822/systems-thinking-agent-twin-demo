# Brownfield garden research center - habitat

Frozen conceptual habitat design for the 2,260 m2 building and 12,000 m2 former public-works brownfield. The design assigns **8,470 m2 to six plant-community guilds**, including a **200 m2 rain-fed aquatic refuge**, while preserving the prior building, PV canopy, paving and dedicated storm-storage allocations.

The nominal new plant cohort gains **1,373.6 kg dry biomass** in its first year (96.00% above delivered nursery biomass), using explicit carbon-fixation, respiration, turnover and 50% dry-biomass carbon assumptions. This is not measured performance or proof of improvement over the unknown pre-project biomass baseline. Exact location and a verified locally native species schedule are unresolved.

## Files

| File | Purpose |
| --- | --- |
| `design-report.pdf` | Finished eight-page concept, design, calculations, trade-offs, monitoring and findings. |
| `model.json` | Exact unchanged bundled DTDL v2 interfaces. |
| `graph.json` | Explorer nominal-year export: 27 twins, 19 stocks, 22 flows and 20 boundary exchanges. |
| `ledger.json` | Timing, asset capacities, source policy, mappings, design requirements and 18 unresolved records. |
| `inputs.json` | Transparent habitat assumptions, targets and community allocations. |
| `calculations.py` | Standard-library read-only reproducer and graph/ledger checker. |
| `calculation-results.json` | Full-precision area, new-cohort carbon, root-media, irrigation and pond results. |
| `validation.json` | 1,362 passing local checks and qualified goal assessments. |
| `drought-60-graph.json` | Alternative 60-day rainless pond test; closes at 44 m3. |
| `drought-90-graph.json` | Alternative 90-day rainless pond test; closes at 26 m3. |
| `drought-120-graph.json` | Alternative 120-day rainless pond test; closes at 8 m3, missing 20 m3 screen. |
| `pdf-review.json` | Reopened PDF, extracted text and visual review of all eight pages. |
| `sha256-manifest.json` | Final snapshot checksums, excluding the manifest itself. |

## Reproduce without changing the snapshot

```bash
python calculations.py --check
```

The default is read only. `--write` is a preparation-only option and must not be used to modify this frozen snapshot. Future work belongs in a new snapshot.

## Design and retained misses

- Native grove 1,800 m2; sensory garden 600 m2; mesic wet meadow 1,400 m2; dry native meadow 3,270 m2; storm terrace planting 1,200 m2; aquatic refuge 200 m2. The grove/sensory/wet/aquatic subdivisions sum to the inherited 4,000 m2 irrigated garden.
- Target rooting volume is 2,624 m3. The inherited 800 t soil and 80 t compost provide an assumed 704.76 m3. An additional 2,686.93 t clean mineral soil is needed under the stated densities. This is a major new dependency, not a change to the prior material files. Adding it to the known installed-mass denominator lowers salvage from 5.43% to **3.63%, below the 5% target**. Actual substrate density, root sufficiency, slope load and cap design remain unverified.
- The separate aquatic refuge holds 80 m3 normally, with 100 m3 available free-water volume above finished substrate. Its 30 m3 nominal root medium is additional to that water volume; total shell geometry remains unresolved. The graph's 80 m3 opening stock assumes harvested-rain precharge before the boundary year, with availability/timing unproven.
- Pond rain 200 - evapotranspiration 140 - overflow 60 = zero annual stock change, all in m3/year. This is a scenario, not an observed hydroperiod. The 120-day drought misses the minimum-volume screen by 12 m3. Quality, winter ice, oxygen, leakage and natural colonization are unknown; no fish stocking or permanent-pond guarantee is made.
- No reclaimed water enters the refuge. The same frozen 600 m3/year irrigation envelope goes to 3,800 m2 terrestrial planting (300 grove + 120 sensory + 180 wet meadow). Actual plant demand, salt/nutrient tolerance and terrestrial water balance are unresolved. Reduced demand can worsen the inherited 288.8975 m3/year no-irrigation reclaimed-surplus failure; irrigation for disposal is prohibited.
- Dedicated storm volume remains 300 m3 terraces + 1,000 m3 vault. Root media is below the finished ponding datum, and no refuge volume is credited. The actual five-year storm, routing and permitted post-event outlet remain unresolved.
- First-year carbon accounting covers new plant and litter cohorts only. Existing soil/compost carbon, wildlife, dissolved losses, herbivory and baseline vegetation are unknown. Halving gross fixation with fixed respiration/turnover produces infeasible negative new-cohort stocks; this rejected diagnostic is retained in the ledger and no negative-stock physical graph is exported.
- Biophilia uses the inherited 1,500 m2 paving: 350 m x 3 m path, six 50 m2 nodes and 150 m2 landings. Actual step-free campus connection, grades, safety, nature views and bird-conscious glazing remain unverified. No new powered aquatic feature is proposed; added maintenance energy and PV shading are unknown, not zero.
- Soil remediation, habitat hardware, residue/replacements, costs and stewardship capacity remain unresolved. Prior energy stress misses, water limitations and 1.276 t construction disposal persist. No whole-site zero-waste, ecosystem-carbon or regulatory biodiversity-unit claim is made.

## Azure Digital Twins Explorer

The nominal graph and three separate drought graphs include the five exact bundled model definitions. Load models as needed, resolve existing model-ID conflicts without deleting unrelated twins, then **Twin Graph > Import Graph > graph.json > review > Save**.

```sql
SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'bgrc-habitat-')
```

Drought graphs use separate prefixes but describe the same physical refuge; do not add their stocks, areas or exchanges to nominal totals. Main-system carbon uses kg C/year and kg C. Supporting nominal media uses t/year and t, and water uses m3/year and m3; quantities are never summed across substances. The existing irrigation and storm inlet are outside the habitat subsystem balance but physically on site, with explicit prior-asset mappings.

**No official DTDL parser or actual Azure import was run.** Local checks cover export structure, declared properties, exact model hash, finite numeric values, labels, IDs, containment, boundary maps, graph/ledger agreement, per-zone carbon/media balances, irrigation allocations, pond balances and drought alternatives. The [current Microsoft Learn Explorer documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph) was checked only for file workflow; exact envelope structure follows the bundled skill.

## Provenance and freeze

Inputs were limited to the frozen current habitat request, `prior3.txt`, verified `energy/` at `9961d3a442d25697d98fa384ef5aedcb94212d0a`, `water/` at `d8680f91718cf3f1876f5190cab90f53f3179d18`, `materials/` at `0d0507a27789b349ae9e86cecd0c8ceaecf7b041`, and the exact original `environmental-metabolism-modeling` skill without `-v2`, including its two bundled references. No memory, other chats, reference projects, models, runs or cases informed the design. All additional numerical values are stated planning assumptions or targets. Preceding outputs were treated as read-only and their manifests checked unchanged.
