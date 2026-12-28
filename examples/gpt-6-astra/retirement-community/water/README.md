# Retirement community stormwater concept — first result

This is an independent conceptual water-system design for an 8-hectare retirement community in a humid continental climate that also receives neighboring runoff. It is not a demonstrated site-compliance design: the three supplied peak rates cannot determine event volume, duration, developed-site runoff or upstream contribution.

The objective is interpreted as **at least** 53%, 64% and 69% reduction relative to the supplied predevelopment reference peaks. The permitted combined site outfall peaks are therefore 0.7379, 1.3572 and 2.1886 m³/s. The assumed scope of those references is on-site runoff; confirming whether they already include neighboring land is essential.

## Proposed assets and operating rule

Route site collection drains and the upstream interception swale through an accessible sediment forebay into a vegetated detention basin. A regulated gravity outlet in the basin assembly follows the conceptual law Q = S / 14,400 seconds; S is live event storage. Use a protected intake, maintainable trash screen, accessible outlet chamber and armored emergency spillway directed away from buildings and walking routes. The regulator's physical stage-discharge design and tailwater performance are unresolved; this is a required operating characteristic, not a validated orifice design.

The basin has a 120 × 120 m bottom, 4H:1V side slopes, 2.2 m active depth, and 0.5 m additional freeboard. Its active volume is **36,553.56 m³**. The freeboard edge is 141.6 × 141.6 m; reserve **2.4 ha (30% of the site)** for the basin, berm, inlet, forebay and maintenance access. This is a substantial land demand. No surveyed parcel plan establishes whether it fits alongside existing buildings and amenities. Freeboard is not credited as storage. Forebay and swale volume are not credited.

Use native vegetation suited to intermittent inundation and winter exposure, protect the embankment against erosion, and provide stable walking routes outside the floodable area. Consider resident mobility, falls and drowning exposure, sightlines, local barrier requirements, and emergency access before final layout. Inspect inlet and outlet blockage, ice, sediment and vegetation after storms and seasonally; maintain a recorded sediment-removal trigger after bathymetric survey. Vegetation provides potential habitat and water-quality benefits, but no pollutant removal percentage or infiltration benefit is claimed.

## Explicit hydrologic assumptions

Each design scenario starts with empty live storage and a symmetric two-hour inflow triangle peaking after one hour. On-site developed inflow peak is assumed to be 1.25 times the given reference; neighboring peak is separately assumed to be 0.25 times the reference, coincident in time. Total inflow peak is therefore 1.50 times the reference. These multipliers are scenario choices, not measured or literature-derived coefficients. If the given reference already includes upstream water, this partition must be rebuilt.

The resulting on-site effective runoff depths are approximately 88, 212 and 397 mm. These very large depths expose how strongly assumed duration affects the supplied peak rates; they are not established local rainfall depths or return-period volumes. The annual return-period labels apply only to the supplied reference peaks. No location-specific rainfall distribution is available to assign those frequencies to the synthetic hydrographs.

No infiltration or evaporation credit is taken, avoiding dependence on unfrozen permeable soil for peak performance. Real losses and gross rainfall partition remain unresolved. This is a managed-runoff accounting model, not a whole-site precipitation balance. No claim is made about water supply, wastewater, irrigation yield, or annual water neutrality.

## First-design results

| Scenario | Reference peak (m³/s) | Required cap (m³/s) | Routed peak (m³/s) | Reduction | Peak storage (m³) | Finding |
|---|---:|---:|---:|---:|---:|---|
| 2-year label, assumed 2 h | 1.57 | 0.7379 | 0.47257 | 69.90% | 6,805.01 | Conditional pass |
| 10-year label, assumed 2 h | 3.77 | 1.3572 | 1.13477 | 69.90% | 16,340.69 | Conditional pass |
| 100-year label, assumed 2 h | 7.06 | 2.1886 | 2.12506 | 69.90% | 30,600.86 | Conditional pass |
| Same 100-year peak, assumed 6 h | 7.06 | 2.1886 | 10.58951 | −49.99% | 36,553.56 | Fails; spills |

The first geometry and outlet rule have not been revised to hide the stress failure. The six-hour case spills **42,073.51 m³**. Overflow is modeled as instantaneous excess above active capacity, conserving mass; the real emergency spillway rating and flood elevations are not designed. Its estimated peak is therefore a diagnostic of failure, not a construction discharge rating. The two-hour 100-year case has only about 2.9% discharge headroom beneath its cap. Greater upstream flow, wetter initial storage, longer duration, outlet ice/blockage or downstream backwater could remove that margin.

No infiltration is needed for the conditional peak result, but no site-safe flood routing has been established. Costs, excavation reuse/disposal, utilities, groundwater, embankment safety, permitting and downstream channel capacity remain untested. The large footprint and storage cost trade against reliable peak attenuation; a smaller distributed layout would require a new independently justified design iteration, not a retroactive change to this result.

## Calculation method and balances

For a triangular inflow with peak P and half-duration T, event volume is P × T. At each one-second interval, solve dS/dt = I(t) − S/K exactly for linear I(t), with K = 14,400 s. Discharge volume is incoming volume plus opening storage minus unconstrained closing storage. Clip storage above active capacity and count the excess once as spill discharge. Route for 48 hours; retain the small positive closing stock instead of forcing it to zero.

Basin geometry: V(h) = 14,400h + 960h² + (64/3)h³, obtained by integrating horizontal area (120 + 8h)². An independent prismoidal check reproduces the volume. For an unspilled symmetric triangle, the analytical peak is P[1 − (K/T) ln(2 − exp(−T/K))]; all three design-case routed peaks agree within 0.000001 m³/s.

Every inside asset and the overall runoff boundary is balanced separately for each independent scenario. Effective runoff enters the site catchment through a boundary exchange; neighboring runoff enters from its external catchment twin. Both pass through the inlet assembly and basin to the external receiving channel. Empty transfer-node stocks represent zero retention in this idealized model, not observed water absence. External catchment and receiving-channel internal balances lie outside the boundary and are not claimed verified. The maximum local conservation residual is less than 0.000001 m³. Peak rates are never added to event volumes.

## Files and verification

- `model.json`: unchanged agreed DTDL v2 interfaces.
- `graph.json`: Explorer envelope with models, six physical asset/assembly twins, one boundary, populated stock maps, flows and effective-runoff exchanges.
- `ledger.json`: scenario timing, stock/flow correspondence, capacities, assumptions, peak rates and unresolved quantities.
- `calculations.json`: numeric inputs and complete scenario results.
- `hydrographs.csv`: one-minute samples of the one-second routing; not the numerical integration timestep.
- `calculate.py`: reproducible standard-library Python calculations and export generation.
- `validate.py` and `validation.json`: reopens the saved files and checks schema properties/types, references, units, unique IDs, labels, map structure, containment, ledger agreement, asset/boundary balances and analytical peaks.

Run `python calculate.py` then `python validate.py` from this directory. The local validation reports **203 passing checks**. This does not mean 203 independent scientific validations: many are per-object structural assertions. No official DTDL parser or live Azure import was run. Published files should remain the frozen first result; running the generator is for reproduction in a copy.

The agreed quantity schema lacks fields for scenario, timestamp, capacity and peak rate; those values are linked in the ledger. Scenario-specific stock/flow map entries describe alternatives, **not simultaneous additive flows**. An application must filter by the ledger scenario before balancing or displaying totals. Unknown exchanges are omitted from the graph and listed as unresolved rather than replaced by invented zeros.

Microsoft's current [Explorer documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph) was checked for JSON graph import, embedded models and preview/Save workflow. It describes the exported-JSON route but does not enumerate all envelope keys in the page; envelope structure follows the agreed export specification, and server acceptance remains untested. Import models if absent (definitions are also embedded), then use Import Graph, inspect and Save. Query `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'rcw_')`. Importing does not remove unrelated twins.

## Information required to advance

Obtain surveyed site/outfall levels and available land; delineate both catchments; confirm the scope of the given references; establish postdevelopment imperviousness, local design rainfall, critical-duration hydrographs and antecedent wetness; test soil/groundwater and seasonal frost; determine receiving-channel tailwater; and engineer the regulator and emergency overflow. Re-run an accepted hydrologic/hydraulic model across duration, blockage and climate assumptions. Until those steps are complete, the appropriate conclusion is **conditional short-event feasibility with a documented longer-event failure**, not verified achievement of the three site targets.
