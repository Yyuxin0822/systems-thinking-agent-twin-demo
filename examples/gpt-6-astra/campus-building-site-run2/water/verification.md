# Delivery verification

Checks were completed before repository handoff. The design worker did not publish to GitHub, change the saved energy files, use another design context, delegate design work, or access an Azure instance.

| Check | Result |
| --- | --- |
| Agreed model | Byte-identical to the original Environmental Metabolism Modeling bundled `references/model.json`. |
| Export readback | Reopened all computed JSON files; 32 local structural, dimensional, ledger, spatial, source-coupling and numerical checks pass. |
| Model instances | 21 identifiable asset twins and one boundary; 57 relationships, eight populated stocks, 30 populated flows and 11 boundary exchanges. All required display labels are 1-30 characters. |
| Water balances | Every asset inside the functional water boundary balances. Annual boundary inflow and outflow are both 3,450 m3, with zero annual stock change. Receiving soil and full-site hydrology are expressly outside this service-water balance. |
| Supporting electricity | 2.981815347351062 MWh/year of modeled equipment electricity is balanced separately from water volume. No electricity is added to a water balance. |
| Independent arithmetic | Decimal arithmetic separately confirms potable and nonpotable feed, rain and reuse delivery, 1,659.061018 m3 storm output, 1,173.438982 m3 sanitary output, 467.5 m3 consumptive/catchment loss and 150 m3 irrigation output. Residual is exactly zero. |
| Daily conservation | Independently checked all 2,555 daily reservoir records across seven scenarios for opening stock + harvest - spill - draw = closing stock; all pass. Each repeating annual scenario closes its own storage cycle. |
| Reproduction | All six input/model/computed JSON files reproduced byte-for-byte in a separate fresh directory. Read-only `python calculations.py --check` passes. |
| Base target | Modeled demand is 2,275 m3/year, supplied by 1,420 m3/year of new treated rainwater and 855 m3/year of greywater reuse. No municipal routine supply is credited. Fire volume remains explicitly unresolved. |
| Stress tests | The 450 m3 usable tank serves 100% in the base, 900 mm, 750 mm and synthetic 90-day dry-gap cases. It serves 80.85% at 600 mm/year, 97.32% at 900 mm/year with 25% higher demand, and 93.43% in the 120-day dry-gap case. These failures remain visible in JSON and PDF. |
| PDF structure | Reopened six pages; checked expected headings, key quantities, all failing scenario results, energy-coupling result and unresolved-evidence language in extracted text. |
| PDF visual review | All six pages rendered with Poppler and inspected. No clipping, overlap, missing glyphs, unexpected blank pages or illegible labels found. Final revised page 2 reinspected; remaining final page images are byte-identical to the inspected initial renders. |
| PDF reproduction | A second render with ReportLab 4.4.10 is byte-identical to the delivered PDF. |
| Source provenance | Permitted prompt/energy input hashes are recorded in `source-provenance.json`. The prior energy design is referenced at commit `d1a8fd39d8735fa8578f646f764386391a325066`. |

`model.json` SHA-256: `652aac6996f8cbdbdc77a48e93831b6f3721f512793ec7ef8d190d26f70cf3fe`

`design-report.pdf` SHA-256: `13da04f87b767a1214e4257c709fe922d906049c3b53d7fd2b04764c392fd908`

These checks establish internal consistency, not actual weather, demand, potability, treatment efficacy, legal approval, hydraulic/structural feasibility or a guaranteed service level. The 1,500 mm rainfall, demand rates, collection/recovery factors, spatial reservations and equipment electricity are assumptions. Costs, material and chemical balances, absolute pipe inventories, leakage, full-site hydrology, fire sizing and failure/outage performance remain unresolved as listed in the ledger.

No official DTDL parser or actual Azure import was run. Current Microsoft Learn documentation was reviewed solely for DTDL v2 support and JSON import workflow; the exact JSON envelope follows the agreed skill.

Only publishable deliverables are in this folder. Work scripts, review images, independent-audit outputs and duplicate reproductions remain in the separate work directory. Preserve this folder without changes after publication.
