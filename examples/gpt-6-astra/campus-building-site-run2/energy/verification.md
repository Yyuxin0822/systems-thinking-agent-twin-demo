# Delivery verification

Verification was completed before repository handoff. No Azure instance was accessed, and no repository publishing was performed by the design worker.

| Check | Result |
| --- | --- |
| Agreed model | `model.json` is byte-for-byte identical to the original skill's bundled reference. |
| Reopened JSON | Parsed all exports after writing; 21 structural, ledger, spatial and numerical checks passed. |
| Reproduction | Recomputed JSON into a separate fresh directory and compared delivered results. `python calculations.py --check` passed. |
| Independent arithmetic | Decimal arithmetic independently confirmed 362.877 MWh generation, 268.773 MWh conservative use and the passing combined 1,050-yield/+10%-load case. |
| Asset balances | All 13 on-site assets with transfers have zero annual energy residual; the site container has no assigned local flows. The off-site utility network is outside the internal balance scope. |
| Boundary balance | 2,439.040 MWh input = 2,439.040 MWh output; zero annual change in two explicitly populated thermal stocks. |
| Label and ID checks | 15 asset labels, two stock labels, 20 flow labels and 14 boundary-exchange labels meet the 1-30 character requirement; no duplicate quantity IDs. |
| PDF text and page structure | Six pages reopened; expected headings, key results, thermal residual caveat and failing scenarios confirmed in extracted text. |
| PDF appearance | All six pages rendered with Poppler and visually inspected. No clipping, overlaps, illegible labels or unexpected blank pages found. Final revised page 4 was reinspected; other final page images were byte-identical to the inspected renders. |
| PDF reproduction | A second render with ReportLab 4.4.10 was byte-identical to the final PDF. |

`model.json` SHA-256: `652aac6996f8cbdbdc77a48e93831b6f3721f512793ec7ef8d190d26f70cf3fe`

`design-report.pdf` SHA-256: `d116c4f739b8309ae131c8983fdaeae2376f20033fbe54429650b4a7356699b6`

These checks establish internal consistency and export conformance to the bundled instructions. They do not validate actual solar resource, demand, climate response, peak capacities, structural feasibility, grid interconnection, economics or lifecycle impacts. The thermal envelope values are explicitly derived compatibility residuals, not independent predictions. The 950-yield/+10%-load case reaches 97.56% and fails; the base-yield/+30%-load case reaches 104.87% and also fails the 105% requirement.

The official DTDL parser and an actual Azure import were not run. Current Microsoft Learn documentation was reviewed for import workflow and DTDL v2 support only; the exact JSON envelope follows the agreed bundled export instructions.

Only publishable deliverables are present in this folder. Scratch files, rendered review images and duplicate reproduction outputs are outside it. Preserve this folder without changes after publication.
