# Campus construction materials - first result

**Conditional diversion of 92.525%: 185.05 t reused or recycled from 200 t of non-soil construction waste.** This meets the requested 92% in an explicit design scenario, with only 1.05 t of additional rejection headroom. Actual diversion is unverified. No quantity survey, location, waste audit or recovery contracts were supplied; the design does not guarantee the target.

The system covers construction of the same 3,400 m2 campus building and its 5,000 m2 parcel, including the preceding PV, battery, canopy, buried cistern, water treatment and food-garden works. The accounting period is the complete construction campaign through final recovery reconciliation, not an operating year. New construction without demolition is the base scenario; unexpected demolition or hazardous waste must be added to the accounting rather than silently excluded.

Provide a temporary 120 m2 covered sorting pad on the future 1,400 m2 PV-canopy hardstand, with modular segregated containers totaling 40 m3. Phase the pad after cistern backfill and before canopy completion; arrange early excavation for direct loading and final works for small just-in-time collections. The pad is temporary overlap, not new permanent land. Keep the 600 m2 food-garden reservation, 400 m2 remaining planting, 850 m2 other access/landscape, 1,700 m2 building footprint and 50 m2 energy compound. Fire routes, accessible routes and truck turning need a dimensioned logistics plan; the 40 m2 handling allowance does not prove vehicle access.

Separate clean minerals, untreated timber, metals, dry gypsum, cardboard, accepted plastics and mixed residuals at the workface. Shelter gypsum and packaging from humid-subtropical rain; inspect bins daily and collect at 75% of container volume or the haulier's lower mass limit. Use labeled contamination examples, subcontractor induction and a named site materials coordinator. Keep batteries, chemicals and unexpected hazardous materials in a separate secure compatible container pending specialist assessment; their quantities are unresolved.

Specify coordinated dimensions, prefabricated components, reusable delivery stillages and supplier takeback to reduce waste. Prevention and recycled-content purchases receive no diversion credit. Reuse 10 t of sound untreated timber offcuts in approved nonstructural blocking, joinery and grounds assemblies. Require a detailed reuse schedule; waste timber is not automatically structurally suitable or safe for food-growing contact. Send the remaining 190 t to contracted recovery operations and count only net sale-ready material after rejects. The proposed recovery plant and landfill are physical receiving assemblies with unresolved operator and location, not confirmed service providers.

| Non-soil stream | Generated, t | On-site reuse, t | Net recycling, t | Landfill rejects, t |
|---|---:|---:|---:|---:|
| Concrete/mineral | 80 | 0 | 78 | 2 |
| Timber | 40 | 10 | 28 | 2 |
| Metal | 20 | 0 | 19.8 | 0.2 |
| Gypsum | 25 | 0 | 23 | 2 |
| Cardboard | 15 | 0 | 14.25 | 0.75 |
| Plastic | 10 | 0 | 8 | 2 |
| Mixed | 10 | 0 | 4 | 6 |
| **Total** | **200** | **10** | **175.05** | **14.95** |

All amounts and recovery yields are design assumptions, not measured results or EPA benchmarks. The 200 t budget corresponds to 58.82 kg/m2 of floor area but includes grounds and equipment-installation waste; it is not a calibrated waste-intensity estimate. Net recycling requires demonstrated markets, especially gypsum and plastics. Incineration, energy recovery, transfer-station receipts and unverified shipments do not earn credit.

Track excavated soil independently: assume 400 m3 at 1.5 t/m3, giving 600 t; retain 570 t as approved clean grading/backfill and send 30 t to landfill. Soil-inclusive diversion is 94.38125%, but the primary 92.525% result excludes soil to avoid inflating performance. Soil volume, contamination, groundwater, swell, suitable backfill and final grading capacity remain unverified. Do not use soil diversion to cover a failure in the non-soil stream or introduce contaminated soil into food beds.

At each collection, retain net weighbridge tickets, material code, vehicle/transfer ID, originating workface, carrier, receiving facility and final fate. Reconcile plant output and rejects using project-specific evidence; a generic plant recovery percentage is insufficient proof. Log reused quantities against installation records. Reconcile every load and remaining inventory at campaign close, with no diversion credit for stockpiles awaiting a destination. The graph's zero opening/closing sorting inventory is a planned closeout condition, not a zero capacity. The contracted plant's product stock records these campaign-attributed recovered batches at the reconciliation gate; later use lies outside the modeled chain and is not an extra credit.

Local checks reopen and validate JSON, the agreed model, graph properties, IDs, map entries, labels, timing, units, ledger correspondence, boundary selections and containment. Sorting, excavated soil, retained reuse and downstream recovery balances close. **The workface and whole-parcel complete material balance remain incomplete:** incoming purchased material and newly installed infrastructure mass are unknown. The modeled residual of -200 t is the known waste-generation interface, not an asserted physical loss. The design validates the managed-waste stream, not an embodied-material inventory of the building.

A further 2 t of rejected recovery material lowers diversion to **91.525%, failing**. A 5% relative reduction in net recycled output lowers it to **88.14875%, failing**. The honest first design is retained with these failures. Treat 92% as a contract acceptance requirement with continuous tracking, not as an achieved construction outcome.

Covered sorting competes with construction logistics and costs labor and space; segregated collections increase haulage complexity. Local recovery markets, tipping and transport prices, reuse labor, soil suitability and stakeholder acceptance require verification. Dust suppression and wash water must not contaminate rainwater collection or food soil. Construction water and energy are additional unresolved dependencies, not free capacity in the preceding operational models. Previous water drought failures and food-irrigation limitations remain. No combined operational energy, water-autonomy, cost or carbon benefit is newly claimed.

Run `python check_and_calculate.py` to reproduce the results; `validation.json` captures the local check output. `calculations.md` gives the arithmetic. `model.json` is the unchanged agreed five-interface model; `graph.json` includes those definitions and populated instances; `ledger.json` records assumptions, capacities, quantity timing and unresolved issues. No official DTDL parser or actual Azure import was run.

For Explorer, use compatible model IDs, select Import Graph, open `graph.json`, review and Save. If the models are already present, their definitions must match; the graph embeds them. Query `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'campus-materials-')`. Do not delete unrelated twins. The boundary has no instance display label because the agreed interface does not declare one. The format was checked against [Microsoft Explorer documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph).

[EPA sustainable C&D management guidance](https://www.epa.gov/smm/sustainable-management-construction-and-demolition-materials) supports prevention, reuse, recycling and material separation; it does not substantiate this project's numerical assumptions. Only the frozen preceding outputs for this same campus were used as design context; no other case or reference project was used.
