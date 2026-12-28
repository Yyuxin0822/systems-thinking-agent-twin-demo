# Construction-campaign calculations

All mass quantities are metric tonnes (t). Flows are total t/campaign and stocks are t at the campaign endpoints, so flow-to-stock factor = 1. Duration and calendar dates are unspecified; no annualization is performed. Input quantities and recovery rates are assumptions recorded by quantity ID in the ledger and populated in the graph.

Non-soil generation: 80 + 40 + 20 + 25 + 15 + 10 + 10 = 200 t. Normalized waste budget = 200,000 / 3,400 = 58.8235 kg per m2 floor area. This includes grounds works and cannot be interpreted as a measured building-only benchmark.

Onsite reuse = 10 t timber. Processor input = 200 - 10 = 190 t. Net product = 78 + 28 + 19.8 + 23 + 14.25 + 8 + 4 = 175.05 t. Processor rejects = 190 - 175.05 = 14.95 t. All modeled rejects go to landfill; no unquantified combustion or moisture loss is silently assigned a diversion benefit. Moisture-consistent weighing remains a verification condition.

Primary diversion = (10 + 175.05) / 200 = 0.92525 = 92.525%. Minimum diverted mass = 0.92 x 200 = 184 t; headroom = 185.05 - 184 = 1.05 t. Landfill fraction = 14.95 / 200 = 7.475%. The generated-waste denominator includes material later rejected by the plant exactly once.

Soil excavated = 400 m3 x 1.5 t/m3 = 600 t. Soil reuse = 570 t; disposal = 30 t. Inclusive diversion = (185.05 + 570) / (200 + 600) = 94.38125%. Total landfill receipt = 14.95 + 30 = 44.95 t. Soil is not part of the primary denominator or numerator.

Balances use input - output - (closing stock - opening stock):

| Asset or assembly | Input, t | Output, t | Stock change, t | Residual, t |
|---|---:|---:|---:|---:|
| Sorting bays | 800 | 800 | 0 | 0 |
| Excavated soil parcel | 0 | 600 | -600 | 0 |
| Reused timber assemblies | 10 | 0 | 10 | 0 |
| Retained clean fill | 570 | 0 | 570 | 0 |
| Recovery plant | 190 | 190 | 0 | 0 |
| Recovered product batches | 175.05 | 0 | 175.05 | 0 |
| Landfill cell campaign deposit | 44.95 | 0 | 44.95 | 0 |
| Construction workfaces, partial interface | Unresolved | 200 known | Unresolved | -200 known-flow residual |

The site container holds no stocks. Parcel recorded export = 190 t to recovery + 30 t soil disposal = 220 t. Recorded parcel stock change = -600 + 570 + 10 = -20 t. Recorded net input - output - stock change = 0 - 220 - (-20) = -200 t. Unknown delivery inputs and newly installed materials prevent a full parcel balance; the residual must not be labeled loss or a validated depletion. Plant-to-product and plant-to-landfill flows are outside the parcel boundary; they remain in the graph to establish final fate and are excluded from its flowIds map. Offsite campaign stocks are likewise excluded from boundary stockIds.

Area arithmetic: 1,700 + 1,400 + 50 + 600 + 400 + 850 = 5,000 m2. A temporary 120 m2 sorting pad overlaps the future 1,400 m2 canopy hardstand and is removed before completion. Assumed container envelope 80 m2 + handling allowance 40 m2 = 120 m2. Neither arithmetic establishes turning geometry, ground loading, peak waste storage or safe coexistence with cistern works. 40 m3 bin volume is capacity, never a mass stock; density and pickup cadence vary by stream.

Stress tests hold waste generation fixed. Another 2 t of recycled product becoming reject gives (185.05 - 2) / 200 = 91.525%, a failure. A 5% relative reduction in the 175.05 t net recycled output gives (10 + 0.95 x 175.05) / 200 = 88.14875%, a failure. These are scenarios, not statistical confidence bounds. No resized alternative was substituted after failure.

The checker recomputes balances directly from exported quantities and verifies each material row against its flow IDs, rather than relying only on prose totals. Supporting construction electricity, water, emissions, hazardous findings, procurement inventory and embodied mass remain linked unresolved records. No zero values have been substituted for those unknowns.
