# Campus building energy design - site run 2

The 300 kWp roof-and-canopy PV concept generates **362.877 MWh/year AC** against **268.773 MWh/year** of conservatively defined site use, including all end-use electricity, distribution loss and inverter conversion loss. The modeled ratio is **135.01%**, above the **105%** requirement.

This is an assumption-based concept, not verified performance. The prompt supplies no location, weather file, use schedule or site survey. Site-specific generation, humidity, peak sizing, structural feasibility, grid export permission, economics and lifecycle impacts remain unverified. The 950 kWh/kWp/year yield with +10% demand scenario and the base-yield +30% demand scenario fail the target. See the PDF and structured unresolved records.

## Files

- `design-report.pdf`: six-page design, balances, spatial reservations, sensitivities and limitations.
- `model.json`: unchanged agreed bundled DTDL v2 model.
- `graph.json`: populated Explorer import envelope, including the model definitions.
- `ledger.json`: per-ID units, time basis, carriers, capacity assumptions, evidence and unresolved records.
- `design-inputs.json`: user-provided facts and explicit numerical assumptions.
- `calculations.py`: standard-library calculation, export and local-validation program.
- `calculations.json`: reproducible numerical results and sensitivity tests.
- `validation.json`: 21 local checks, all on-site asset balances and the site boundary balance.
- `build-report.py`: PDF renderer; requires ReportLab.

## Verify and reproduce

```bash
python calculations.py --check
python calculations.py --reproduce /new/empty/directory
python build-report.py --output /new/path/design-report.pdf
```

The first command is read-only. The writers reject a nonempty JSON destination or an existing PDF. The reproduction command writes the model, inputs and four computed JSON files elsewhere; it never updates the delivered files. The PDF renderer reads the delivered JSON files. PDF byte reproducibility requires the same ReportLab version. No external packages are required for JSON calculations or validation.

All quantities are annual totals over one representative 8,760-hour operating year. Stocks are MWh at the opening and closing states. Capacity is separate from stored energy. Electricity, solar radiation and heat have explicit ledger carrier labels; they are combined only for first-law balances, never to inflate generation. Derived aggregates, allocations and sensitivity results are not additional simultaneous graph transfers.

The graph contains 15 identifiable physical assets/assemblies, one boundary, 48 relationships, two stock entries, 20 flow entries and 14 boundary exchanges. Every on-site asset balances; whole-boundary input and output are each 2,439.040 MWh with zero annual stock change. This consistency does not validate the assumed loads or resource. In particular, building envelope thermal exchanges are derived compatibility residuals rather than an independent building simulation.

## Azure Digital Twins Explorer

The five models are embedded in the graph. Import into a compatible instance without conflicting definitions of these IDs, or upload `model.json` in bulk first, then use Import Graph, preview and Save. Unrelated existing twins are not removed. Scope inspection with:

```sql
SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'cbsr2e_')
```

Current [Microsoft Learn import/export guidance](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph) was reviewed for export validation only. It confirms DTDL v2 support and JSON import with models, but does not expose the exact JSON envelope schema. Envelope keys follow the bundled export instructions. Local declared-type and graph checks are **not** official DTDL-parser validation or a successful Azure import; neither was performed.

## Design provenance and preservation

Design inputs were restricted to the frozen human request and the original `environmental-metabolism-modeling` skill, including `references/dtdl-export.md` and `references/model.json`; no -v2, other runs, reference designs, memory, external performance sources or delegated design work were used. Calculation and PDF tools supplied no design inputs. All non-given values are explicit design assumptions.

Intended repository destination: `examples/gpt-6-astra/campus-building-site-run2/energy` on `gpt-6-astra`. Preserve the files after publication. Any later engineering revision should be a separate design and must not change this saved run.
