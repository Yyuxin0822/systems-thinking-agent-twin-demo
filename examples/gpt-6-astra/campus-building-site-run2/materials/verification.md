# Verification record - materials run 2

## Reopened outputs and arithmetic

- Parsed the saved JSON outputs, regenerated them independently from adjacent inputs/model, and compared all four result objects exactly.
- `python calculations.py --check` passes 35 local checks without writing files.
- A separate empty output directory was used for reproduction; saved design files and all permitted predecessor inputs remained unchanged.
- Original bundled model and delivered model SHA-256 match the hash in source-provenance.json. All permitted source-file hashes were rechecked before handoff.
- Delivered products 3243.609787504 t = installed 3156.000000000 t + discards 87.609787504 t.
- Final recovered 84.021295957 t + landfill 3.588491547 t = discards 87.609787504 t. Diversion = 95.904006105%.
- Separate soil balance: 2,000 t excavation = 288 t crop-bed soil + 612 t backfill/grading + 1,100 t external beneficial use.
- Site inflow 3243.609787504 t - outflow 1187.609787504 t = net stock change 2056.000000000 t. Numerical residual is within 1e-8 t.
- All 21 material asset allocations close in product-equivalent tonnes, including external supply lots and destination stocks. This is not complete chemical/atmospheric mass conservation.
- Gross construction carbon 1465.395775372 tCO2e equals the registered component sum; proposed future certificate coverage 1832 tCO2e is separately reconciled. No actual retirement is asserted.
- Adverse recovery and added-disposal cases fail 92%; the high carbon case exceeds the 25% buffer. Failed and untested conditions are visible in calculations, validation, README and PDF.

## Export checks

- Exact original five DTDL v2 interfaces embedded, with inherited properties only.
- Explorer envelope, finite numeric values, typed fields/maps, exact model IDs, unique stock/flow/relationship IDs, asset/quantity labels of 1-30 characters, relationship endpoints and containment cycles checked locally.
- One separate boundary and one site-to-boundary relationship; on-site containment matches ledger locations.
- Boundary system definition includes only requested `materials`; supporting carbon-information and retirement-coverage systems are separately declared in the ledger.
- All 104 graph stocks have numeric opening/closing levels, units and linked timing; all 152 flows have numeric totals, units, source/destination and linked period.
- Boundary stock and flow membership is exact, including digital records located on site. Off-site downstream processing remains exported without being misclassified as a site flow.
- Graph and ledger records agree exactly. Base calculations map to the populated graph. Alternative scenarios link to those base quantity IDs and are not extra simultaneous transfers.
- Unknown exchanges are omitted from the graph and listed explicitly with IDs, assets, direction, system, quantity, unit and reason in ledger.unresolved.
- No official DTDL-parser run or successful Azure import is claimed. Microsoft documentation was checked for supported v2/import workflow only.

## PDF and publication hygiene

- Generated design-report.pdf with ReportLab, reopened it with PyMuPDF, checked all six pages and extracted text.
- Rendered every page to PNG with Poppler. Visually inspected tables, material routing, option bars, sensitivity bars, headings, footers and wrapping; no clipping, overlaps, missing glyphs or blank pages were found.
- Text bounding boxes lie inside page margins; report values and the 35-check count agree with saved calculation/validation outputs.
- Reproduced the PDF in a separate work path and compared page count and extracted page text. Metadata timestamps may differ, so binary PDF identity is not claimed.
- Only twelve publishable files are present in the materials directory; work scripts, scratch exports and rendered review images are outside it in mat_work.
- No GitHub write performed by the design agent. Coordinator is responsible for one final publication and blob verification. Preserve published files thereafter.

## Claims deliberately not established

As-built waste diversion; product-specific impacts; a globally minimum-carbon design; structural/fire/moisture adequacy; actual credit procurement or retirement; whole-life net zero; complete physical mass conservation; hydraulic/energy construction services; spatial sequencing and turning; final contamination/salvage suitability; code/permit approvals; economic feasibility. These require evidence beyond the permitted design inputs.
