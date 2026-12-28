# Urban lakefront fish habitat — first result

The concept provides **1,780 m² of designed, non-overlapping fish habitat** on a 23,000 m² brownfield parcel. This is a geometric result, not demonstrated ecological performance or a remediation approval. There is no area contingency: 10% loss of effective habitat leaves 1,602 m² and fails the target. The first result is preserved without resizing.

Create a lake-connected, landward inset basin occupying an assumed 100 m shoreline reach by 20 m inland strip. Divide its wetted plan area into a 900 m² native vegetated shelf, 500 m² gravel/cobble reef, and 380 m² anchored woody refuge. Reserve the remaining 220 m² for entrance and transitions, with no habitat credit. The cap below these areas earns no additional habitat credit. Preserve 21,000 m² for the rest of the parcel, subject to separate remediation and drainage control.

Install a chemically compatible sealed barrier assembly with protected edges and an overlying clean protective aggregate layer, then the habitat substrates. Prevent direct contact between contaminated soils and lake water. Use dry excavation behind temporary isolation, characterize excavated material and route it to an authorized disposal facility; do not flood the basin before containment is accepted. The proposed barrier, excavation quantities and 0.5 m protective layer are preliminary assumptions, not established safe dimensions. Groundwater uplift, contaminants, freeze/thaw, ice shove and wave scour may make this configuration infeasible. The existing upland contamination source must also be controlled.

The lake connection should allow fish access and exchange without perched barriers. Place locally appropriate native plants and clean anchored wood; select species after fish-community and invasive-species surveys. Retain a connection to deeper lake water for winter escape rather than assuming the shallow basin supplies winter refuge. Avoid work during locally established spawning windows. Monitoring should check surveyed inundated area, plant establishment, fish use, dissolved oxygen and temperature through summer and under ice, cap integrity, and contaminant exposure. No species-specific oxygen or temperature threshold is invented without knowing the fish community.

The accounting period is construction year Y0, from before works to initial flooded commissioning. The graph records clean aggregate, timber, excavated soil and initial filling as physical quantities. Habitat area is a capacity derived from geometry, not a fictitious conserved material flow. Supplier and disposal assets are outside the boundary but their transfers are included. Operational lake exchange, rainfall, evaporation, leakage, biological production and contaminant migration remain unresolved; this is not a closed annual water or ecosystem model.

## Results and limitations

| Check | First result |
|---|---|
| Habitat geometry | 900 + 500 + 380 = 1,780 m²; passes on assumed layout |
| Site footprint | 2,000 + 21,000 = 23,000 m²; passes numerically |
| Aggregate placement | 1,584 m³ imported and retained; conditional balance passes |
| Clean wood | 11.4 m³ imported and retained; conditional balance passes |
| Excavated soil | 4,000 m³ removed and received off-site; conditional balance passes |
| Initial filling | 3,000 m³ assumed fill = initial water stock; complete period balance unresolved |
| Functional habitat / contaminated-soil protection | Unverified; do not claim delivery of safe fish habitat |
| Survey and vertical fit | Unresolved: excavation, aggregate, barrier and water elevations require one coordinated section |
| Cost, permits and community acceptance | Untested; no budget, jurisdiction, land tenure or consultation provided |
| Official DTDL validation / Azure import | Not performed |

The design trades a controlled habitat footprint and separated clean substrate against excavation risk, disposal burden and long-term barrier maintenance. No quantitative co-optimization or alternatives simulation was performed. A feasible design needs survey and lake-level records, contaminated-soil/groundwater delineation, geotechnical and hydraulic design, ecological baseline, permit review, lifecycle costing and community input. In particular, any significant seasonal dewatering, cap exposure or contamination leakage invalidates the area credit. Public access must stay on verified clean surfaces and protect the cap from damage; fishing access and consumption advice need site-specific assessment.

## Files and reproduction

- `model.json`: the agreed five DTDL v2 interfaces, unchanged.
- `graph.json`: populated Explorer envelope with models included.
- `ledger.json`: timing, geometry, assumptions, evidence, quantities and unresolved records.
- `calculations.json`: computed area, material and sensitivity results.
- `validate.py` and `validation.json`: local export and numerical checks. Run `python validate.py` from this folder; outputs are deterministic for this export.

Use Explorer Import Graph, review the models and instances, and save into an authorized instance. Models are embedded; avoid importing incompatible versions under the same IDs. Query `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'ulh-')` to scope to this design. Import does not remove unrelated twins. Successful local checks do not establish a successful Azure import.

## Evidence

[EPA: How Superfund Cleans Up Sediment Sites](https://www.epa.gov/superfund/how-superfund-cleans-sediment-sites) supports investigation, contamination-source control, capping principles and follow-up monitoring. These principles motivate the separation and monitoring strategy; the source does not validate this site's design or numeric assumptions.

[Microsoft: Azure Digital Twins Explorer](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph) was checked for the JSON graph import/export workflow. The supplied envelope follows the agreed export specification. No official parser or live instance was used.
