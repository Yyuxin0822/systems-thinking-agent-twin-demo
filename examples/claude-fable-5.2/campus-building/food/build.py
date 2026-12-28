"""Builds the food design: runs food_model.py (and water_model.py for irrigation), writes graph.json, ledger.json, results.json, README.md."""
import math, os
import campus as C, food_model as F, water_model as W
from twinlib import Design

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT = ("Design a food system that reserves land on site for growing food for this campus building and its grounds. "
          "Save this to the repo https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/claude-fable-5.2/examples/claude-fable-5.2/campus-building/food "
          "and do not change it later.")

r = F.compute()
w = W.compute()
hoop_irr = sum(C.ET0_MM) * W.FOOD["hoop_factor"] * W.FOOD["hoop"] / 1000.0 / W.FOOD["drip_eff"]
out_irr = w["irrigation"] - hoop_irr
irrigation = dict(market_garden=out_irr * 380 / 560, orchard=out_irr * 180 / 560, hoophouse=hoop_irr)
D = Design("cb-fd", C.SPACE, C.PERIOD_OP, F.UNITS, F.SUPPORT)
ids = F.populate(D, r, irrigation=irrigation)
P = D.P
D.notes = dict(openBalances=[[f"{P}-switchboard", "energy"], [f"{P}-reclaim-plant", "water"], [f"{P}-market-garden", "water"], [f"{P}-orchard", "water"],
                             [f"{P}-hoophouse", "water"], [f"{P}-compost", "nitrogen"], [f"{P}-market-garden", "nitrogen"], [f"{P}-hoophouse", "nitrogen"],
                             [f"{P}-wash-pack", "nitrogen"]])
D.assumptions = [
    "'This campus building' is the 3,400 m2 building on a 0.5 ha site in a humid subtropical climate from prompt 1. Site, climate, land budget and occupancy are the same as in ../energy and ../water (campus.py).",
    "The brief sets no number. 'Reserves land' is read as: at least 10 % of the site is set aside for food growing in the site plan and kept for that use by a recorded covenant or campus land-use designation.",
    "Reserved land: " + ", ".join(f"{k.replace('_', ' ')} {v:.0f} m2" for k, v in F.AREA.items()) + f" = {r['land_m2']:.0f} m2.",
    "All food quantities are kilograms of fresh mass. The accounting year is a mature year (year 5 onward); a first-year case is in the sensitivity table.",
    "Yields: 4.0 kg/m2 of outdoor bed, 8.0 kg/m2 of hoophouse bed, 1.2 kg/m2 of orchard. These are mid-range values from general horticultural knowledge, not measured or looked up.",
    "Cafe: 30 % of person-days buy a 0.55 kg meal; 35 % of food mass is fruit and vegetables; 18 % of food served becomes scraps.",
    "Composting loses 60 % of feedstock fresh mass; 70 % of each year's compost dressing decays in the soil within the year.",
    "Plant growth appears as a boundary inflow ('net assimilation') found by closure, because carbon, water and nutrients taken up by plants are not tracked separately.",
    "Irrigation comes from the reclaimed-water tank of ../water; electricity from the switchboard of ../energy. Both are recorded here as supporting flows only.",
]
D.limitations = [
    "StockRecord has no 'system' field: each stock's system is recorded in ledger.json.",
    "Land area is neither a stock nor a flow in this schema: reserved areas are in the twin names, ledger.json assumptions and results.json.",
    "Supporting systems (water, energy, nitrogen) are recorded as flows for traceability, but their balances are declared incomplete here.",
]
sens = {}
for name, kw in (("mature year", {}), ("yields 40 % lower", dict(yield_scale=0.6)), ("yields 40 % higher", dict(yield_scale=1.4)),
                 ("first year: beds at 60 %, orchard at 10 %", dict(yield_scale=0.6, orchard_scale=1 / 6))):
    x = F.compute(**kw)
    sens[name] = dict(harvest_kg=round(x["harvest_total"], 1), produce_share=round(x["produce_share"], 4), compost_ratio=round(x["finished"] / sum(x["application"].values()), 3))
shadow = 9.0 / math.tan(math.radians(90 - C.LAT_DEG - 23.45))
offsite_organics = [f for f, v in D.led_flow.items() if v["system"] == "food" and v["source"] in (ids["compost"], ids["cafe"], ids["wash_pack"]) and v["boundaryStatus"] != "internal"]
checks = [
    dict(id="F1", ok=r["land_share"] >= 0.10, text=f"land reserved for food growing is {r['land_m2']:.0f} m2 = {r['land_share']:.1%} of the site (own target: at least 10 %)", kind="goal, own target"),
    dict(id="F6", ok=abs(sum(C.LAND.values()) - C.SITE_M2) < 1e-6 and C.LAND["food-growing land (beds, orchard, hoophouse, compost, wash-pack)"] == r["land_m2"], text="the reserved land is in the shared land budget, which sums to 5,000 m2", kind="spatial"),
    dict(id="F7", ok=not offsite_organics, text="no organic residue flow leaves the site", kind="own target"),
    dict(id="F8", ok=r["compost_close"] >= 0 and all(v >= 0 for v in r["assimilation"].values()), text="compost stock and closure terms are non-negative", kind="balance"),
    dict(id="F9", ok=sens["first year: beds at 60 %, orchard at 10 %"]["produce_share"] >= 0.25, text=f"first-year case: share of cafe produce grown on site is {sens['first year: beds at 60 %, orchard at 10 %']['produce_share']:.1%} against the 25 % own target", kind="sensitivity"),
]
results = dict(
    requestedSystems=list(F.UNITS), design="campus-building/food",
    summary={k: r[k] for k in ("land_m2", "land_share", "growing_m2", "harvest_total", "market", "food_in", "produce_demand", "produce_share", "food_share", "bought",
                               "scraps", "compost_in", "finished", "compost_open", "compost_close", "n_supply", "n_available", "n_harvest", "labour_h", "energy_MWh")},
    harvest_kg=r["harvest"], irrigation_m3=irrigation, sensitivity=sens, winter_noon_shadow_m=shadow,
    modelChecks=[dict(id=c["id"], text=c["text"], kind=c["kind"], **{"pass": bool(c["ok"])}) for c in checks],
    qualitative=[
        "Reservation: food land shown on the site plan and protected by a recorded covenant or campus land-use designation (to be put in place by the owner; not verifiable here).",
        "Access and teaching: raised beds at wheelchair height along the main path; the plot doubles as a teaching garden.",
        "Stewardship: about %d labour hours a year (0.4 full-time equivalent) from a part-time garden coordinator plus student volunteers." % r["labour_h"],
    ],
    untested=[
        "Sunlight: no shading study. Beds should sit outside the building's winter-noon shadow (about %.0f m north of a 9 m high building)." % shadow,
        "Soil: no soil test; contamination screening is needed before growing food in ground.",
        "Yields are assumptions; no crop model or local trial data was used.",
        "Food-safety practice for campus-grown produce and on-site composting of cooked food (rodent control, pathogen kill temperatures).",
        "Costs were not estimated.",
        "No official DTDL parser validation and no import into Azure Digital Twins was performed.",
    ])
header = dict(design="campus-building/food", prompt=PROMPT, model=C.MODEL_NAME, date=C.RUN_DATE,
              scopedQuery="SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'cb-fd-')")
D.export(HERE, header, results)

h = r["harvest"]
srow = "\n".join(f"| {k} | {v['harvest_kg']:,.0f} | {v['produce_share']:.0%} | {v['compost_ratio']:.2f} |" for k, v in sens.items())
fy = sens["first year: beds at 60 %, orchard at 10 %"]
open(os.path.join(HERE, "README.md"), "w").write(f"""# Campus building: food system

**Prompt (exact):** {PROMPT}

**Model:** {C.MODEL_NAME}  
**Date:** {C.RUN_DATE}  
**Skill:** environmental-metabolism-modeling (SKILL.md, references/dtdl-export.md, references/model.json)

## Result

**{r['land_m2']:.0f} m² ({r['land_share']:.1%} of the site) is reserved for growing food**, of which {r['growing_m2']:.0f} m² is planted. In a mature year it yields about {r['harvest_total']:,.0f} kg, which covers {r['produce_share']:.0%} of the café's fruit and vegetables.
The brief sets no numeric goal, so the targets below are my own. **One check fails:** in the first year the produce share is {fy['produce_share']:.0%}, below my 25 % target. The mature-year targets are met. The supporting balances (water, energy, nitrogen) are declared incomplete.

## What success means

The prompt asks only that land be reserved. I defined success as follows.

| # | Criterion | Target | Result |
|---|---|---|---|
| F1 | Land reserved for food growing, share of site | ≥ 10 % (own target) | {r['land_share']:.1%} |
| F2 | Café fruit and vegetables grown on site, mature year | ≥ 25 % (own target) | {r['produce_share']:.0%} |
| F3, F7 | Garden, café and landscape organics composted on site | 100 %, none leaves the site | 100 % |
| F4 | Finished compost made ÷ compost spread | ≥ 1 | {r['finished'] / sum(r['application'].values()):.2f} |
| F5 | Compost nitrogen ÷ nitrogen removed in vegetables | ≥ 2.5 (40 % available) | {r['n_supply'] / r['n_harvest']:.2f} |
| F9 | Same as F2 in the first year | ≥ 25 % | {fy['produce_share']:.0%} (fails) |
| — | Reservation is durable (covenant or land-use designation) | qualitative | owner action, not verifiable here |
| — | Teaching and access | qualitative | wheelchair-height beds on the main path |

Boundary: the 0.5 ha parcel; food suppliers are outside. Period: {C.PERIOD_OP}, taken as a mature year.

## Design

| Asset | Size | Role |
|---|---|---|
| Market garden beds | 380 m² plot, 266 m² of beds | Input, stock (soil amendment) |
| Orchard and food forest | 180 m², about 12 trees over berries and herbs | Input, stocks (soil, wood) |
| Hoophouse | 40 m², 28 m² of beds | Input, stock |
| Wash-pack station and cool store | 18 m² | Process |
| Compost yard | 12 m², in-vessel composter and three bays | Process, stock |
| Café and teaching kitchen | in the building | Output |
| Native landscape and trees | 1,020 m², supplies leaves and wood chips | Input |
| Regional food suppliers, seed supplier | off site | Input |
| Reclaimed-water tank, main switchboard | from the water and energy designs | Supporting inputs |

Annual flows (kg fresh mass): harvest {h['market_garden']:,.0f} beds + {h['hoophouse']:.0f} hoophouse + {h['orchard']:.0f} orchard = {r['harvest_total']:,.0f}; to café {r['market']:,.0f}; food bought in {r['bought']:,.0f}; food served {r['food_in']:,.0f}; scraps to compost {r['scraps']:,.0f}; total compost feedstock {r['compost_in']:,.0f}; finished compost {r['finished']:,.0f}; spread {sum(r['application'].values()):,.0f}; compost stock {r['compost_open']:.0f} → {r['compost_close']:.0f} kg.
Supporting flows: irrigation {sum(irrigation.values()):.0f} m³/yr from reclaimed water; electricity {r['energy_MWh']:.1f} MWh/yr.

The site grows about {r['food_share']:.0%} of all food served by mass. The land reserved is for fresh produce, teaching and closing the organics loop. It does not make the building self-sufficient in food and is not meant to.

## Sensitivity

| Case | Harvest kg | Share of café produce | Compost made ÷ spread |
|---|---|---|---|
{srow}

The first-year shortfall is expected: trees take about five years to bear. I did not lower the target or enlarge the plot to hide it. Enlarging the plot by about 40 % would pass the first-year case but would take land from the wetland, rain garden or planting.

## Assumptions

{chr(10).join('- ' + a for a in D.assumptions)}

## Validation

- **Balances:** every on-site asset and the boundary close for food mass to within 0.001 kg (`checks.txt`, section C). Plant growth and landscape litter close through closure terms, which are labelled as such in `ledger.json`.
- **Incomplete balances:** water (rain and evapotranspiration are in ../water), energy (generation is in ../energy) and nitrogen (losses, fixation and soil stock not modelled). They are recorded and flagged, not hidden.
- **Evidence:** yields and compost rates are mid-range general values, not looked up.
- **Spatial:** the {r['land_m2']:.0f} m² is in the shared land budget of 5,000 m².
- **Social, economic, environmental:** about {r['labour_h']:.0f} labour hours a year; no organics leave the site; no bought fertiliser in a mature year. Costs were not estimated.
- **Not tested:** {' '.join(results['untested'])}

## Files

| File | Content |
|---|---|
| `model.json` | The skill's bundled DTDL definitions, unchanged |
| `graph.json` | Azure Digital Twins Explorer import file with populated stocks and flows |
| `ledger.json` | Basis, method and timing of every stock, flow and exchange; assumptions; unresolved items; KPI definitions |
| `results.json` | Calculated results, sensitivity, qualitative criteria |
| `checks.txt` | Output of `check.py` |
| `campus.py`, `food_model.py`, `water_model.py`, `twinlib.py`, `build.py`, `check.py` | Scripts: `python3 build.py; python3 check.py` (`check.py` exits 1 because of the failed first-year check) |

Import: `graph.json` carries the model definitions. In Explorer choose Import Graph, open `graph.json`, review and Save. Twins use the prefix `cb-fd-`; scoped query: `{header['scopedQuery']}`. The checks here are local; the file has not been imported into an Azure Digital Twins instance.
""")
print("built", r["land_share"], r["produce_share"])
