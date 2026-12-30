# Campus building and site - water run 2

The rainwater and greywater-reuse concept serves **100% of the assumed 2,275 m3/year routine water demand**, with **no municipal service-water connection**. The base supply is **1,420 m3/year of treated rainwater plus 855 m3/year of recycled greywater**. A separate municipal fire service is allowed; its emergency volume is unresolved and excluded from the routine KPI.

This is an assumption-based concept, not verified autonomy or a drinking-water approval. A 450 m3 usable cistern passes the selected synthetic 90-day dry-spell test. The 600 mm/year, 900 mm/year with 25% higher demand, and 120-day dry-spell tests fail. Location-specific rainfall, the actual campus program, water quality, buildability, permits and outage reliability remain unresolved.

## Design

- Harvest rain from the inherited 1,700 m2 roof and a proposed 600 m2 watertight deck within the existing PV canopy reservation.
- Store 470 m3 total water, including 450 m3 usable and 20 m3 dead water, in two buried cells below existing hardscape. Reserve 250 m2 including access.
- Treat rainwater separately for potable use. Collect compatible greywater, treat and disinfect it for toilet flushing, controlled cleaning uses and subsurface irrigation. Filtered rainwater supplies the nonpotable deficit through an air gap.
- Retain independent potable, nonpotable and municipal fire networks. Quality failures isolate supply; untreated bypasses are not credited.
- Reserve 30 m2 of indoor plant space. Estimated water equipment electricity is 2.982 MWh/year; it may be allocated within the saved energy design's 20.4 MWh/year site-services budget. Even as an entirely additional load with distribution loss, the saved annual energy ratio remains 133.52%, above 105%. This does not establish peak power availability.

## Files

| File | Purpose |
| --- | --- |
| `design-report.pdf` | Six-page design, flow diagram, capacities, balances, storage chart, scenario results and evidence gaps. |
| `model.json` | Unchanged original skill's agreed DTDL v2 model. |
| `graph.json` | Populated Azure Digital Twins Explorer envelope with embedded model definitions. |
| `ledger.json` | Per-ID values, timing, boundary status, capacities, provenance, assumptions and explicit unresolved quantities. |
| `design-inputs.json` | Given facts, inherited assumptions and all new numerical assumptions. |
| `calculations.py` | Standard-library calculations, graph/ledger generation and read-only validation. |
| `calculations.json` | Annual balances, daily cyclic storage histories, monthly totals and sensitivity cases. |
| `validation.json` | 32 local checks and separate water/energy asset and boundary balances. |
| `build-report.py` | Reproducible PDF renderer; requires ReportLab. |
| `verification.md` | Pre-handoff numerical, export and PDF review record. |
| `source-provenance.json` | Hashes of permitted source files and the unchanged agreed model. |

## Reproduce without changing saved files

```bash
python calculations.py --check
python calculations.py --reproduce /new/empty/directory
python build-report.py --output /new/path/design-report.pdf
```

The first command reads only. JSON reproduction requires a separate empty directory. PDF rendering refuses an existing destination. No script requires or writes to the saved energy directory. PDF byte reproducibility requires the same ReportLab version.

The operational service-water balance is 3,450 m3/year of rainfall on selected catchments in and 3,450 m3/year out, with no annual inventory change. This is not a whole-site soil-water or flood model. Only the selected base design is instantiated as annual graph quantities; daily histories and alternative cases are linked to those IDs in the ledger and are not extra simultaneous transfers. All eight modeled stocks have numeric opening and closing values. Unquantified fire flow has an empty flow map and an explicit unresolved ledger record, not an invented zero.

## Azure import

The graph includes all five agreed models. If these exact model IDs already exist, use a separate working copy with `digitalTwinsModels` set to `[]`; preserve the delivered files. In Explorer, select **Import Graph**, open the working graph, review and **Save**. Query:

```sql
SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'cbsr2w_')
```

This does not clear unrelated existing twins. No actual Azure import or official DTDL-parser run was performed. Current Microsoft Learn documentation was checked for DTDL v2 support and JSON import workflow only; the exact envelope follows the agreed skill.

Only the present water request, preceding `ctl/01.txt`, saved same-case `energy/` design at `d1a8fd39d8735fa8578f646f764386391a325066`, and original Environmental Metabolism Modeling skill and references supplied design context. No other designs or external numerical inputs were used. Preserve this folder after publication.
