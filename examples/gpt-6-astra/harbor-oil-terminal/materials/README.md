# Harbor oil terminal: materials system

The first design allocates **20,100 t to beneficial reuse**, exactly the target, from an **assumed 22,000 t demolition cohort**. This is a conditional design calculation, not measured diversion or demonstrated feasibility. It has no contingency margin. The site area and climate are supplied; the material inventory, recovery yields and capacities are design assumptions.

| Destination | Construction solids (t) | Status |
|---|---:|---|
| Raised planted landform | 16,000 | On-site certified aggregate |
| Path subbase | 1,500 | On-site certified aggregate |
| Receiving steel reuse project | 2,000 | Off-site direct component reuse |
| Receiving timber reuse workshop | 600 | Off-site direct component reuse |
| Licensed disposal cells | 1,900 | Rejected minerals and timber |

Selectively dismantle the terminal, segregate mineral rubble, steel and timber, and route them through a covered sorting yard. Quarantine suspect material before crushing. Segregated aggregate is tested for both engineering use and contamination before placement. Steel and timber credit requires documented final beneficial use at identified receiving projects; dispatch, speculative stockpiling and energy recovery do not qualify. These receiving projects are proposed physical dependencies, not confirmed operators. The model assumes direct component reuse without further processing losses. Verify this assumption or reduce diversion credit.

The 2.6 ha plan reserves 12,000 m2 for raised planted landform, 5,000 m2 for paths, 7,000 m2 for rain gardens/level planting and 2,000 m2 for a temporary materials yard that becomes service space. At assumed compacted density 2.0 t/m3, landform aggregate occupies 8,000 m3 (0.667 m average depth), and paths use 750 m3 at 0.15 m depth. These are aggregate-only dimensions. Cover soil, drainage, foundations, edge slopes, public access gradients, flood levels and settlement remain to be designed; the area sum alone does not prove a workable layout. Final grading must demonstrate a beneficial need for this fill volume.

For humid subtropical conditions, provide covered segregated bays, impermeable contact-water areas, perimeter clean-water diversion, contained runoff collection, phased placement and stabilized exposed surfaces. Stop intake when the four-day buffer fills during prolonged rain. Keep clean stormwater and contaminated process water separate. Do not route contact water to public rain gardens. Shade and vegetation are compatible with the planted landform, but drainage and certified soil cover must be resolved first.

Former oil-terminal use makes the contamination investigation a design gate. Characterize tank residues, hydrocarbons, metals and suspect hazardous demolition materials; obtain jurisdiction-specific acceptance criteria and verify leachability, exposure control and groundwater protection. No quantity of contaminated soil, tank sludge or new cover materials is supplied. Those quantities are unresolved and omitted from the quantified cohort rather than silently set to zero. The complete park-construction material balance therefore remains incomplete.

Assume 100 t/workday for 220 workdays in one 12-month campaign. A 400 t buffer uses an assumed 400 m2 pile area at 1 m height and 1 t/m3 loose density, within the 2,000 m2 yard. The other 1,600 m2 must accommodate circulation, testing, separation, drainage and equipment; no equipment layout or access simulation was performed. Capacity has no throughput margin. Weighbridge tickets, moisture correction, batch testing and receiving-project installation records are required to replace design assumptions with auditable quantities.

The nominal balance closes for every represented asset and for the site. Social access, operational safety, permitted reuse, cost and carbon benefits are unverified. Procurement must secure segregated demolition, laboratory capacity and actual end-use contracts. Public exposure protection and useful park grading take priority over maximizing the reuse tonnage. No numerical claim of carbon savings, cost savings, flood protection or contamination remediation is made.

`model.json` is the agreed five-interface DTDL v2 model. `graph.json` contains the model definitions and populated Explorer graph. `ledger.json` records timing, units, assumptions, capacities, boundary membership and unknown quantities. `calculations.md` gives the mass and sizing arithmetic. `check.py` reopens the exports, checks their local structure against the declared model, compares quantities with the ledger and verifies balances; `checks.json` is its actual output.

Current [Microsoft Explorer documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph) was checked for JSON import/export and the preview/Save workflow. It does not expose every envelope field in the page. This package follows the agreed Explorer envelope; official DTDL-parser validation and a live Azure import were not performed. Import models if needed, select Import Graph, preview `graph.json`, then Save. Existing unrelated twins are not cleared. Query this design with `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'harbor-materials-')`.

This is the preserved first design result; no alternative benchmark designs or reference projects informed it. Verification corrections to export code do not constitute a redesign or a claim that uncertainty has been resolved.
