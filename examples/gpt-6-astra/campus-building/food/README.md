# Campus food garden — first result

**Reserve 600 m² of the 5,000 m² campus parcel for food growing and its immediate support spaces, with 400 m² of productive beds.** This is 12% gross garden reservation and 8% net growing area. The conceptual area arithmetic passes; actual reservation and suitability require a surveyed plan and campus approval. The user specified no minimum area or food-autonomy target. These dimensions are explicit design choices, not an inferred requirement to feed the entire campus.

The design uses only the frozen preceding energy and water designs for this same 3,400 m² campus building. It preserves the assumed two-storey building footprint, PV roof and canopy, electrical compound, underground cistern and indoor treatment room. It changes the use of part of the existing landscape, without counting that area twice.

## Land and physical design

| Parcel allocation | Area, m² |
|---|---:|
| Building footprint | 1,700 |
| PV canopy and existing underground cistern | 1,400 |
| Energy compound | 50 |
| Reserved food garden | 600 |
| Remaining established planting | 400 |
| Other access and landscape | 850 |
| Total parcel | 5,000 |

The garden occupies 600 m² of the earlier 1,000 m² planting allocation. Within it, provide twenty 1 × 20 m beds (400 m²), 180 m² for circulation and 20 m² for a covered harvest bench, crates and hand-tool locker. These are area allowances, not a dimensioned accessible layout. Locate the garden in the sunniest available part of the uncovered landscape after a shadow survey. Keep fire routes, utilities, cistern access, canopy foundations and drainage easements clear. Do not add planting under PV as an assumed productive area. The land reservation should be marked in the campus grounds plan and protected from later parking or building expansion; that administrative act has not been completed.

Use seasonal rotations of warm-season fruiting vegetables and legumes, followed by suitable cool-season greens and roots where local temperatures permit. Select species and dates after the location, soil and rainfall record are known. Use tested soil, mature clean amendments, mulch, metered drip lines and manual cultivation. A soil-contamination problem may require imported growing media or a different bed construction; neither has been quantified. No greenhouse, artificial lighting, commercial kitchen or dedicated cold room is added. Dispatch produce the day it is harvested to an off-parcel campus dining receiving dock. A trained operator must manage harvest hygiene, traceability and acceptance; safe operation is not certified by this concept.

University of Georgia Extension guidance supports attention to sunlight, drainage, seasonal succession and rotation. Its regional advice is not a yield prediction for this unidentified site. The assumed 3 kg fresh produce per m² per year is an illustrative operating scenario with no site calibration.

## Annual operating scenario

| Quantity | Assumed annual result |
|---|---:|
| Gross harvested produce | 1,200 kg fresh |
| Usable produce dispatched after 10% sorting loss | 1,080 kg fresh |
| Sorting rejects sent to an external organics depot | 120 kg fresh |
| Supplemental crop irrigation | 120 m³ |
| Remaining planting irrigation | 30 m³ |
| Total shared irrigation allocation | 150 m³ |
| Rain directly on crop beds | 560 m³ |
| Purchased mature compost | 400 kg dry matter |

Usable dispatch is approximately 5.4 kg per year for each of the earlier assumed 200 occupants. This is a small fresh-food contribution; no calorie, protein, diet coverage or year-round supply claim is made. Receiving capacity, distribution equity and summer staffing need agreements with campus users and operators.

The crop irrigation assumption is 300 mm/year on 400 m²; remaining established planting receives an assumed 75 mm/year on 400 m². Together these preserve the prior 150 m³/year irrigation budget. This reallocation does **not** establish horticultural adequacy: daily crop demand and dry-season supply are unknown. Direct bed rainfall is a subset of the earlier ground rainfall and must never be added again to the previous parcel water total. Do not use unvalidated storm overflow or untreated water as an extra food-growing resource credit.

A 50% increase in crop irrigation raises combined irrigation to 210 m³/year, **failing the previous allowance by 60 m³/year**. Prior water drought failures remain. A 50% yield reduction gives 540 kg/year of usable produce; increasing sorting loss to 25% gives 900 kg/year. These are scenario stress tests, not confidence intervals. The initial design is retained rather than resized after these failures.

## Checks and limitations

The harvest bench closes its fresh-mass balance: 1,200 kg received = 1,080 kg dispatched + 120 kg rejects, with empty crates at both annual endpoints. Empty endpoint inventory is an explicit same-day-dispatch operating assumption, distinct from the 100 kg handling-capacity allowance. No zero was inserted for unknown soil or living-crop stocks.

**The complete growing-system physical balance is incomplete.** Crop biomass, photosynthesis and respiration, seeds, residues, soil organic matter, nutrient transfers and water outputs are unresolved. The exported 400 kg dry compost input cannot be subtracted from fresh harvest mass, and cannot be treated as retained soil stock. Crop beds receive 680 m³/year of known rain and irrigation, but evapotranspiration, drainage, runoff, soil-water change and crop water export are not partitioned. Those gaps remain structured records in the ledger. The existing treated-water tank is a supporting allocation interface; its full replenishment and other withdrawals remain in the preceding water model. Its apparent −150 m³ known-flow residual in this partial view is not a validated drawdown.

Local checks reopened all three JSON exports and checked the model references and inherited property types, finite values, labels, quantity maps, unique IDs, relationship endpoints, containment, boundary selection, timing, units and ledger agreement. Separate dimensional residuals, area totals and harvest arithmetic were calculated. The export contains 11 twins, 14 relationships, one populated stock, six populated flows and one populated boundary exchange. **No official DTDL parser or actual Azure import was run.** A structural pass is not a closed biological balance or a demonstration of harvest performance.

The design trades some established planting for food and paths; biodiversity, runoff, heat and maintenance implications require assessment. Raised access-friendly beds, path surfaces and drainage could change costs and net growing area. Student participation can support learning, but annual operation requires assigned staff, holiday coverage and funding. Labor, installed cost, crop value, embodied impacts and food miles were not quantified. Purchased compost and seeds remain external dependencies; no closed nutrient cycle is claimed. Pump energy must be reconciled with the prior grounds allowance rather than assumed to be zero. No combined energy-target or water-autonomy result is newly asserted.

## Reproduction and import

Run `python check_and_calculate.py` to reopen and verify the exports. `validation.json` captures its results; `calculations.md` explains the arithmetic; `ledger.json` links every quantity, assumption and unresolved item to its asset or transfer. `model.json` contains the unchanged agreed five-interface model. `graph.json` includes the model definitions and the Explorer graph envelope.

Use a compatible Azure Digital Twins instance, import the graph in Explorer, review and Save. If models are already loaded, their IDs and definitions must match. Query `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'campus-food-')`. Do not delete unrelated twins. The boundary has no instance display label because the agreed boundary interface does not declare one. Import instructions were checked against current [Explorer documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph).

The only agronomic source consulted was [University of Georgia Extension: Vegetable Gardening in Georgia](https://fieldreport.caes.uga.edu/publications/C963/vegetable-gardening-in-georgia/). No other benchmark case or reference design was used.
