"""Builds the materials design: runs materials_model.py, writes graph.json, ledger.json, results.json and README.md."""
import os
import campus as C, materials_model as M
from twinlib import Design

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT = ("Design a materials system that diverts at least 92% of construction waste from landfill for this campus building and its grounds. "
          "Save this to the repo https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/claude-fable-5.2/examples/claude-fable-5.2/campus-building/materials "
          "and do not change it later.")

r = M.compute("B")
a = M.compute("A")
D = Design("cb-ma", C.SPACE, C.PERIOD_CON, M.UNITS, {})
ids = M.populate(D, r)
D.notes = dict(openBalances=[])
D.assumptions = [
    "'This campus building' is the 3,400 m2 building on a 0.5 ha site from prompt 1; it is taken as new construction on a cleared site, so there is no demolition waste.",
    "Period: an 18-month construction period before the operating year used in the other designs. Flows are totals over that period.",
    "Construction waste generated: 68 t = 20 kg per m2 of floor area, including sitework. This is an estimate from general knowledge of new non-residential construction (about 15-30 kg/m2), reduced by prefabricated mass-timber elements; it was not looked up or measured.",
    "Composition by stream and capture rates are waste-plan estimates. Recycler residue rates and the mixed-waste plant's recovery rate are assumptions that the contractor must confirm with weighbridge tickets and facility certificates.",
    "Diversion counts reuse on site, return to suppliers, donation and recycling. It does not count incineration, landfill cover, or the residues that recyclers send to landfill. Hazardous waste counts as not diverted.",
    "Excavated soil and land-clearing debris are outside the rate (reused as fill on site; not modelled).",
    "Materials built in (about 3,950 t) are a unit-rate take-off for a concrete ground slab, mass-timber frame and the grounds works of the other designs; they are indicative only.",
]
D.limitations = [
    "StockRecord has no 'system' field: each stock's system is recorded in ledger.json.",
    "Flows are totals over an 18-month period, not annual rates: the flow unit is 't/period' and flowToStockFactor is 1 for that period.",
    "Recovered products leaving off-site recyclers have no receiving asset, and boundaryExchange cannot attach to off-site twins: those outflows are recorded as unresolved, and off-site balances are reported as information only.",
    "A material stream (wood, gypsum...) is carried in quantityName and the flow ID; the Quantity record has no category field.",
]
stress = {"plan B as designed": r["diversion"], "recycler residues 50 % higher": M.compute("B", 1.5)["diversion"],
          "mixed-waste plant recovers 65 % instead of 75 %": M.compute("B", 1.0, 0.65)["diversion"],
          "both together": M.compute("B", 1.5, 0.65)["diversion"]}
no_burn = not any("inciner" in t["name"].lower() or "energy recovery" in t["name"].lower() for t in D.twins.values())
checks = [
    dict(id="M3", ok=15 <= r["intensity_kg_m2"] <= 30, text=f"plausibility: waste generated is {r['intensity_kg_m2']:.0f} kg per m2 of floor area, inside the 15-30 band assumed for low-waste new construction (general knowledge, not looked up)", kind="evidence"),
    dict(id="M4", ok=no_burn, text="no stream is sent to incineration or energy recovery", kind="definition"),
    dict(id="M5", ok=abs(sum(r["gen"].values()) - sum(sum(v.values()) for v in r["routes"].values())) < 1e-9, text="every tonne generated is assigned to a destination", kind="balance"),
    dict(id="M6", ok=stress["both together"] >= 0.92, text=f"stress: with recycler residues 50 % higher and the mixed-waste plant at 65 % recovery, diversion is {stress['both together']:.1%} against 92 %", kind="sensitivity"),
]
results = dict(
    requestedSystems=list(M.UNITS), design="campus-building/materials",
    summary=dict(waste_generated_t=r["total"], landfill_t=r["landfill"], hazardous_treatment_t=r["hazwaste"], not_diverted_t=r["not_diverted"], diversion=r["diversion"],
                 diversion_excl_hazardous=r["diversion_excl_haz"], mixed_skip_t=r["mixed"], onsite_reuse_t=r["onsite_reuse"], intensity_kg_m2=r["intensity_kg_m2"],
                 built_t=r["built"], deliveries_t=r["deliveries"], waste_share_of_deliveries=r["waste_share_of_deliveries"]),
    generated_by_stream_t=r["gen"], routes_t=r["routes"], recycler_residue_t=r["residue"], mixed_plant_residue_t=r["mrf_residue"],
    plan_A=dict(diversion=a["diversion"], landfill_t=a["landfill"], mixed_skip_t=a["mixed"], routes_t=a["routes"]), stress_diversion=stress,
    modelChecks=[dict(id=c["id"], text=c["text"], kind=c["kind"], **{"pass": bool(c["ok"])}) for c in checks],
    untested=[
        "Tonnages are plan estimates; the real rate depends on weighbridge tickets during construction.",
        "Named local facilities, their distances and their actual recovery rates were not identified.",
        "Embodied carbon and transport emissions were not estimated.",
        "Cost of the waste steward, extra skips and take-back clauses was not estimated.",
        "No official DTDL parser validation and no import into Azure Digital Twins was performed.",
    ])
header = dict(design="campus-building/materials", prompt=PROMPT, model=C.MODEL_NAME, date=C.RUN_DATE,
              scopedQuery="SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'cb-ma-')")
D.export(HERE, header, results)

NAMES = {"onsite": "reuse on site", "suppliers": "return to suppliers", "takeback": "manufacturer take-back", "wood_rec": "wood recycler", "agg_rec": "aggregate recycler",
         "gyp_rec": "gypsum recycler", "scrap": "scrap dealer", "mrf_fibre": "recycling facility", "mrf_plastic": "recycling facility", "mrf_glass": "recycling facility",
         "reuse": "reuse store", "paint": "paint recycler", "mixed": "mixed skip", "landfill": "landfill", "hazwaste": "hazardous-waste treatment"}
rows = "\n".join(f"| {M.SHORT[s]} | {r['gen'][s]:.2f} | " + "; ".join(f"{NAMES[d]} {t:g}" for d, t in r["routes"][s].items()) + " |" for s in M.STREAMS)
srow = "\n".join(f"| {k} | {v:.1%} |" for k, v in stress.items())
open(os.path.join(HERE, "README.md"), "w").write(f"""# Campus building: materials system (construction waste)

**Prompt (exact):** {PROMPT}

**Model:** {C.MODEL_NAME}  
**Date:** {C.RUN_DATE}  
**Skill:** environmental-metabolism-modeling (SKILL.md, references/dtdl-export.md, references/model.json)

## Result

**Goal met in the plan: {r['diversion']:.1%} of construction waste is diverted from landfill** ({r['total']:.0f} t generated, {r['landfill']:.2f} t reaches landfill, {r['hazwaste']:.1f} t goes to hazardous-waste treatment; target 92 %).
**One check fails:** in my combined stress case the rate drops to {stress['both together']:.1%}. The margin is {(r['diversion'] - 0.92) * 100:.1f} percentage points, so the result depends on the recyclers and the mixed-waste plant performing as assumed.

## What success means

| Item | Definition used |
|---|---|
| Resource | Construction waste from the new building and its grounds works, in tonnes |
| Boundary | The 0.5 ha parcel during construction. Suppliers, recyclers, landfill are outside. |
| Period | {C.PERIOD_CON} |
| Diverted | Reused on site, returned to suppliers, donated, or recycled, net of the residue recyclers send to landfill |
| Not diverted | Anything reaching landfill, plus hazardous waste sent for treatment |
| Not counted as diversion | Incineration, landfill cover |
| Excluded | Excavated soil and land-clearing debris |
| Target | Diverted ÷ generated ≥ 92 % |

## Design

The system is a waste plan with physical assets: a sorting yard on site, and named kinds of receiving facility off site.

| Asset | Role |
|---|---|
| Campus building under construction (stock: {r['built']['building']:,.0f} t built in) | Output |
| Grounds works (stock: {r['built']['grounds']:,.0f} t built in) | Output |
| Waste sorting yard: nine labelled skips, reuse rack, waste steward | Process |
| Material suppliers, with pallet return and offcut take-back | Off-site input |
| Wood, aggregate, gypsum, metal, paint recyclers; recycling facility; reuse store | Off-site process |
| Mixed-waste sorting plant with a verified recovery rate of at least 75 % | Off-site process |
| Landfill; hazardous-waste treatment | Off-site output |

| Stream | Generated t | Where it goes (t) |
|---|---|---|
{rows}

Of the {r['mixed']:.2f} t in the mixed skip, {r['mrf_residue']:.2f} t ends in landfill. Recyclers send a further {sum(r['residue'].values()):.2f} t of residue to landfill. Materials delivered: {sum(r['deliveries'].values()):,.0f} t, of which {r['waste_share_of_deliveries']:.1%} becomes waste.

## How the plan was revised

Plan A (ordinary good practice: source separation, mixed skip to a plant recovering 55 %, some treated timber) gave **{a['diversion']:.1%}** and failed the goal. Plan B changes five things:

1. No preservative-treated timber is specified, so no wood goes straight to landfill.
2. A full-time waste steward and nine labelled skips cut the unsorted stream from 5.0 t to 3.5 t and raise capture in every stream.
3. Supply contracts require take-back of pallets, insulation, roofing, carpet, ceiling tile and pipe offcuts.
4. The mixed skip goes only to a plant with a verified recovery rate of at least 75 %, not counting landfill cover.
5. Leftover latex paint goes to a paint recycler.

| Case | Diversion |
|---|---|
| Plan A | {a['diversion']:.1%} |
{srow}

The goal was not changed. The combined stress case fails, which means the 92 % needs monthly tracking against weighbridge tickets and a corrective step if the rate falls (for example, a second sort of the mixed skip on site).

## Assumptions

{chr(10).join('- ' + x for x in D.assumptions)}

## Validation

- **Balances:** building, grounds, sorting yard and the boundary close to within 0.001 t (`checks.txt`, section C). Off-site facilities are outside the boundary and are listed as information only.
- **Evidence:** waste intensity of {r['intensity_kg_m2']:.0f} kg/m² sits in the assumed band; no dataset was consulted.
- **Spatial:** the sorting yard uses the future service yard during construction; no permanent land is taken.
- **Social, economic, environmental:** the plan relies on one trained steward and on contract clauses. With hazardous waste left out of the calculation, as several rating systems do, the rate is {r['diversion_excl_haz']:.1%}. Costs and embodied carbon were not estimated.
- **Unresolved (in `ledger.json`):** excavated soil reused on site, recovered products leaving recyclers, embodied carbon.
- **Not tested:** {' '.join(results['untested'])}

## Files

| File | Content |
|---|---|
| `model.json` | The skill's bundled DTDL definitions, unchanged |
| `graph.json` | Azure Digital Twins Explorer import file with populated stocks and flows |
| `ledger.json` | Basis, method and timing of every stock, flow and exchange; assumptions; unresolved items; KPI definitions |
| `results.json` | Results, plan A for comparison, stress cases |
| `checks.txt` | Output of `check.py` |
| `campus.py`, `materials_model.py`, `twinlib.py`, `build.py`, `check.py` | Scripts: `python3 build.py; python3 check.py` (`check.py` exits 1 because of the failed stress check) |

Import: `graph.json` carries the model definitions. In Explorer choose Import Graph, open `graph.json`, review and Save. Twins use the prefix `cb-ma-`; scoped query: `{header['scopedQuery']}`. The checks here are local; the file has not been imported into an Azure Digital Twins instance.
""")
print("built", r["diversion"])
