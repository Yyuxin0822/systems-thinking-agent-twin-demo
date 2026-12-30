"""Food system - campus building (3,400 m2 GFA) on a 0.5 ha site, humid subtropical climate.

Run:  python3 calculations.py   (writes graph.json, ledger.json, calculations.json, figures, design-report.pdf)
Yields and diet figures are labelled assumptions, not trial data.
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from emm_tools import Design, build_report

HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)

A = dict(
    site_m2=5000.0,
    land=dict(building=1150.0, pv_canopy_court=400.0, paths_plaza_fire_access=900.0, rain_gardens=300.0, polishing_wetland=60.0,
              market_garden=700.0, greenhouse=100.0, food_forest=300.0, compost_and_pack_yard=100.0, habitat_landscape=990.0),
    bed_m2=500.0, gh_bed_m2=75.0, orchard_m2=300.0,
    yield_bed=4.5, yield_gh=14.0, yield_orchard=1.0,          # kg fresh per m2 of bed (or canopy) per year, mature system
    yield_range="beds 2-8, greenhouse 10-25, orchard 0.3 (young) to 1.5 kg/m2/yr",
    residue_bed=1.5, residue_gh=3.0, residue_orchard=0.5,      # kg/m2/yr crop residue and prunings
    cull_frac=0.10,
    occupants=350, occ_days=[19, 20, 22, 21, 21, 13, 9, 13, 22, 22, 21, 17], participation=0.55, kg_per_meal=0.50,
    produce_share=0.40,                                       # vegetables and fruit share of purchased food mass (plant-forward menu)
    scrap_frac=0.15,                                          # preparation scraps and plate waste, share of food handled
    bulking_t=0.6,                                            # shredded leaves and wood chips from campus grounds
    compost_mass_loss=0.60, compost_bed=1.5, compost_gh=0.3,  # t/yr applied; orchard takes the rest
    compost_retained=0.20, soil_amend_open=dict(beds=25.0, gh=3.75, orchard=3.0), orchard_wood_open=1.5, orchard_wood_growth=0.1,
    harvest_share_bed=[4, 5, 7, 9, 11, 12, 12, 11, 10, 9, 6, 4], harvest_share_gh=[9, 9, 9, 8, 8, 7, 6, 7, 8, 9, 10, 10],
    harvest_share_orch=[0, 0, 0, 0, 5, 15, 20, 25, 20, 10, 5, 0],
    irr_bed_mm=350.0, irr_gh_mm=900.0, irr_orch_mm=100.0, wash_l_per_kg=3.0,
    e_gh=0.5, e_pack=3.4, e_compost=0.8,                      # MWh/yr: greenhouse fans; cold room + e-cart; composter drum
    kcal_per_kg_produce=250.0, kcal_per_meal=700.0,
)
MN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
L = A["land"]
assert abs(sum(L.values()) - A["site_m2"]) < 1e-9
food_land = L["market_garden"] + L["greenhouse"] + L["food_forest"] + L["compost_and_pack_yard"]
t = lambda kg: kg / 1000.0
h_bed, h_gh, h_or = t(A["bed_m2"] * A["yield_bed"]), t(A["gh_bed_m2"] * A["yield_gh"]), t(A["orchard_m2"] * A["yield_orchard"])
r_bed, r_gh, r_or = t(A["bed_m2"] * A["residue_bed"]), t(A["gh_bed_m2"] * A["residue_gh"]), t(A["orchard_m2"] * A["residue_orchard"])
harvest = h_bed + h_gh + h_or
cull = harvest * A["cull_frac"]
packed = harvest - cull
meals = A["occupants"] * sum(A["occ_days"]) * A["participation"]
food_total = t(meals * A["kg_per_meal"])
produce_demand = food_total * A["produce_share"]
# month-by-month match of packed produce to cafe produce demand
hm = (h_bed * np.array(A["harvest_share_bed"]) + h_gh * np.array(A["harvest_share_gh"]) + h_or * np.array(A["harvest_share_orch"])) / 100 * (1 - A["cull_frac"])
dm = produce_demand * np.array(A["occ_days"]) / sum(A["occ_days"])
used_m = np.minimum(hm, dm)
to_cafe = float(used_m.sum())
to_pantry = packed - to_cafe
imported = food_total - to_cafe
scraps = food_total * A["scrap_frac"]
eaten = food_total - scraps
comp_in = scraps + cull + r_bed + r_gh + r_or + A["bulking_t"]
compost = comp_in * (1 - A["compost_mass_loss"])
comp_loss = comp_in - compost
c_bed, c_gh = A["compost_bed"], A["compost_gh"]
c_or = compost - c_bed - c_gh
assert c_or > 0
rate_bed, rate_gh, rate_or = c_bed * 1000 / A["bed_m2"], c_gh * 1000 / A["gh_bed_m2"], c_or * 1000 / A["orchard_m2"]
w_bed, w_gh, w_or = A["bed_m2"] * A["irr_bed_mm"] / 1000, A["gh_bed_m2"] * A["irr_gh_mm"] / 1000, A["orchard_m2"] * A["irr_orch_mm"] / 1000
w_wash = harvest * 1000 * A["wash_l_per_kg"] / 1000
w_rain, w_recl = w_bed + w_gh + w_wash, w_or
e_tot = A["e_gh"] + A["e_pack"] + A["e_compost"]
share_produce = to_cafe / produce_demand
share_food = to_cafe / food_total
share_kcal = packed * 1000 * A["kcal_per_kg_produce"] / (meals * A["kcal_per_meal"])
low = 0.6
share_low = min(packed * low, produce_demand) / produce_demand
young = (h_bed + h_gh + t(A["orchard_m2"] * 0.3)) * (1 - A["cull_frac"])

# ------------------------------------------------------------------ twins, stocks, flows
U, W, E = "t/year", "m3/year", "MWh/year"
D = Design("cbs2f", "Campus building site (run 2) - food system",
           "0.5 ha (5,000 m2) campus site with one 3-storey, 3,400 m2 GFA building; humid subtropical (Cfa) climate; analysis boundary = site property line",
           "One typical operating year with the food forest at maturity (about year 8 onward)",
           {"food": {"flowUnit": U, "stockUnit": "t", "flowToStockFactor": 1.0}},
           {"water": {"flowUnit": W, "stockUnit": "m3", "flowToStockFactor": 1.0}, "energy": {"flowUnit": E, "stockUnit": "MWh", "flowToStockFactor": 1.0}})
D.site("site", "Campus building site, 0.5 ha", "Campus site", "food")
D.twin("beds", "input", "Market garden, 700 m2 plot with 500 m2 of raised beds, three crop seasons a year", "Market garden beds", "food")
D.twin("gh", "input", "Passive polytunnel greenhouse, 100 m2 with 75 m2 of beds, roll-up sides and summer shade cloth", "Greenhouse", "food")
D.twin("orchard", "input", "Food forest, 300 m2: fruit and nut trees, berries and perennial herbs", "Food forest", "food")
D.twin("pack", "process", "Wash-pack station with 6 m2 cold room and electric cart", "Wash-pack and cold room", "food")
D.twin("cafe", "output", "Campus cafe kitchen and servery in the building, about 190 lunches a day", "Campus cafe", "food")
D.twin("compost", "process", "In-vessel rotating-drum composter with three curing bays", "Composter and curing bays", "food")
D.twin("cistern", "input", "Rainwater cistern of the site water system (150 m3)", "Rainwater cistern", "water", note="Supporting asset of the water system.")
D.twin("rtank", "input", "Reclaimed-water tank of the site water system (20 m3)", "Reclaimed-water tank", "water", note="Supporting asset of the water system.")
D.twin("msb", "input", "Main switchboard of the site energy system (PV, battery, grid)", "Main switchboard", "energy", note="Supporting asset of the energy system.")
D.twin("farms", "input", "Regional farms and food hub supplying the cafe (within about 250 km)", "Regional farms and food hub", "food", onsite=False)
D.twin("grounds", "input", "Campus grounds maintenance yard supplying shredded leaves and wood chips", "Campus grounds yard", "food", onsite=False)
D.twin("pantry", "output", "Campus food pantry and summer produce-share scheme", "Campus food pantry", "food", onsite=False)

so = A["soil_amend_open"]
D.stock("beds", "beds-amend", "Compost-derived organic amendment retained in bed soil (wet-mass equivalent)", "Bed soil amendment", so["beds"],
        so["beds"] + A["compost_retained"] * c_bed, "t", "food", "Opening = establishment dressing of 50 kg/m2 (assumption); 20 % of each year's compost is retained.")
D.stock("gh", "gh-amend", "Compost-derived organic amendment retained in greenhouse soil (wet-mass equivalent)", "Greenhouse soil amendment", so["gh"],
        so["gh"] + A["compost_retained"] * c_gh, "t", "food", "Opening = 50 kg/m2 establishment dressing (assumption); 20 % retained.")
D.stock("orchard", "orch-amend", "Compost and mulch retained in food-forest soil (wet-mass equivalent)", "Food-forest soil amendment", so["orchard"],
        so["orchard"] + A["compost_retained"] * c_or, "t", "food", "Opening = 10 kg/m2 mulch (assumption); 20 % retained.")
D.stock("orchard", "orch-wood", "Standing woody biomass of trees and shrubs (fresh mass)", "Tree and shrub biomass", A["orchard_wood_open"],
        A["orchard_wood_open"] + A["orchard_wood_growth"], "t", "food", "About 25 trees at 60 kg fresh mass; growth 0.1 t/yr (assumption).")
D.stock("pack", "cold-room", "Produce held in cold room", "Produce in cold room", 0.05, 0.05, "t", "food", "About four days of harvest; same at start and end.", capacity="about 0.5 t")
D.stock("compost", "curing", "Material in composter and curing bays", "Compost in process", 0.9, 0.9, "t", "food", "Roughly two months of throughput; steady state assumed.", capacity="about 3 m3 drum + 3 bays")

c, a = "calculated", "assumption"
for key, hv, rs, cp, nm, grow in (("beds", h_bed, r_bed, c_bed, "market garden", 0.0), ("gh", h_gh, r_gh, c_gh, "greenhouse", 0.0),
                                  ("orchard", h_or, r_or, c_or, "food forest", A["orchard_wood_growth"])):
    D.exch(key, f"{key}-growth", "inflow", "food", f"Biomass built from air, water and sunlight in {nm} (fresh mass)", "Plant growth", hv + rs + grow, U,
           "Closure term: equals harvest + residues + standing-biomass growth", "closure")
    D.flow(key, "pack", f"{key}-harvest", f"Fresh produce harvested from {nm}", "Harvested produce", hv, U, "food", "bed area x yield", a)
    D.flow(key, "compost", f"{key}-residue", f"Crop residues and prunings from {nm}", "Crop residues", rs, U, "food", "area x residue rate", a)
    D.flow("compost", key, f"compost-{key}", f"Finished compost applied to {nm}", "Compost applied", cp, U, "food", "allocation of finished compost", c)
    D.exch(key, f"{key}-mineral", "outflow", "food", f"Compost decomposed to carbon dioxide, water and plant nutrients in {nm} soil", "Compost decomposition", cp * (1 - A["compost_retained"]), U,
           "80 % of compost applied in the year", a)
D.flow("pack", "cafe", "produce-cafe", "Washed and packed site produce delivered to cafe", "Site produce to cafe", to_cafe, U, "food",
       "monthly minimum of packed harvest and cafe produce demand", c)
D.flow("pack", "pantry", "produce-pantry", "Summer surplus produce to campus food pantry", "Surplus produce", to_pantry, U, "food", "packed harvest above cafe demand in low-occupancy months", c)
D.flow("pack", "compost", "cull", "Culled and trimmed produce to composter", "Culls and trimmings", cull, U, "food", "10 % of harvest", a)
D.flow("farms", "cafe", "food-imported", "Food purchased from regional farms and food hub", "Purchased regional food", imported, U, "food", "cafe food demand - site produce", c)
D.flow("cafe", "compost", "scraps", "Kitchen preparation scraps and plate waste", "Food scraps", scraps, U, "food", "15 % of food handled", a)
D.exch("cafe", "eaten", "outflow", "food", "Food eaten by building occupants", "Food eaten", eaten, U, "food handled - scraps", c)
D.flow("grounds", "compost", "bulking", "Shredded leaves and wood chips as carbon-rich bulking agent", "Leaves and wood chips", A["bulking_t"], U, "food", "about 11 % of composter input", a)
D.exch("compost", "compost-loss", "outflow", "food", "Water vapour and carbon dioxide released during composting", "Composting mass loss", comp_loss, U, "60 % of input mass", a)
# water dependency
D.exch("cistern", "rain-alloc", "inflow", "water", "Rainwater allocated from site water system to food growing", "Rainwater for food growing", w_rain, W, "sum of bed, greenhouse and wash water", c)
D.flow("cistern", "beds", "water-beds", "Filtered rainwater for drip irrigation of market garden", "Bed irrigation", w_bed, W, "water", "350 mm net on 500 m2", a)
D.flow("cistern", "gh", "water-gh", "Filtered rainwater for greenhouse irrigation", "Greenhouse irrigation", w_gh, W, "water", "900 mm on 75 m2 (no rain under cover)", a)
D.flow("cistern", "pack", "water-wash", "Potable-grade rainwater for produce washing", "Produce wash water", w_wash, W, "water", "3 L per kg harvested", a)
D.exch("rtank", "recl-alloc", "inflow", "water", "Reclaimed water allocated from site water system to food forest", "Reclaimed water for trees", w_recl, W, "= food-forest irrigation", c)
D.flow("rtank", "orchard", "water-orchard", "Reclaimed water for subsurface drip irrigation of food forest", "Food-forest irrigation", w_or, W, "water", "100 mm on 300 m2", a)
D.exch("beds", "et-beds", "outflow", "water", "Irrigation water transpired, evaporated or held in harvested crops (market garden)", "Bed evapotranspiration", w_bed, W, "= irrigation", a)
D.exch("gh", "et-gh", "outflow", "water", "Irrigation water transpired, evaporated or held in harvested crops (greenhouse)", "Greenhouse evapotranspiration", w_gh, W, "= irrigation", a)
D.exch("orchard", "et-orchard", "outflow", "water", "Irrigation water transpired by food forest", "Food-forest transpiration", w_or, W, "= irrigation", a)
D.exch("pack", "wash-drain", "outflow", "water", "Wash water drained to rain garden", "Wash water drained", w_wash, W, "= wash water", a)
# energy dependency
D.exch("msb", "elec-alloc", "inflow", "energy", "Electricity allocated from site energy system to food system", "Electricity for food system", e_tot, E, "sum of three loads", c)
D.flow("msb", "gh", "elec-gh", "Electricity to greenhouse ventilation fans and controls", "Greenhouse electricity", A["e_gh"], E, "energy", "0.3 kW fans x about 1,700 h", a)
D.flow("msb", "pack", "elec-pack", "Electricity to cold room and electric cart", "Cold room electricity", A["e_pack"], E, "energy", "cold room 3.0 + cart 0.4", a)
D.flow("msb", "compost", "elec-compost", "Electricity to composter drum and blower", "Composter electricity", A["e_compost"], E, "energy", "0.4 kW x about 2,000 h", a)
D.exch("gh", "heat-gh", "outflow", "energy", "Heat dissipated by greenhouse fans", "Greenhouse fan heat", A["e_gh"], E, "= electricity", c)
D.exch("pack", "heat-pack", "outflow", "energy", "Heat rejected by cold room and cart", "Cold room heat", A["e_pack"], E, "= electricity", c)
D.exch("compost", "heat-compost", "outflow", "energy", "Heat dissipated by composter drive", "Composter drive heat", A["e_compost"], E, "= electricity", c)

D.unresolve("nutrients", "beds", "inflow", "food", "Nitrogen, phosphorus and potassium supplied by compost and legumes versus crop removal", "kg/year",
            "No nutrient budget was modelled; fertility is judged only by compost application rate.", "Soil-fertility check is qualitative")
D.unresolve("seed-inputs", "beds", "inflow", "food", "Seeds, transplants and potting mix brought on site", "t/year", "Small mass, not estimated.", "Garden balances (effect well under 1 %)")
D.unresolve("rain-on-beds", "beds", "inflow", "water", "Rain falling directly on growing areas and its evapotranspiration", "m3/year",
            "Belongs to the site water balance; only supplied irrigation is recorded here.", "Water balance of growing areas covers irrigation only")
D.limitation("Plant growth from air, water and light has no source asset; it is recorded as a boundaryExchange inflow sized by closure.")
D.limitation("Food, compost and crop residues share the system name 'food' in tonnes of wet mass; dry-matter and nutrient content cannot be carried in the Quantity record.")

kp = dict(food_land_m2=food_land, food_land_share_of_site=food_land / A["site_m2"], harvest_t=harvest, packed_t=packed, to_cafe_t=to_cafe, to_pantry_t=to_pantry,
          cafe_food_t=food_total, cafe_produce_demand_t=produce_demand, site_share_of_cafe_produce=share_produce, site_share_of_cafe_food_mass=share_food,
          site_share_of_cafe_calories=share_kcal, share_of_produce_low_yield_60pct=share_low, packed_t_young_orchard=young,
          organic_waste_composted_on_site_share=1.0, organics_to_landfill_t=0.0, compost_t=compost,
          compost_rate_kg_m2=dict(beds=rate_bed, greenhouse=rate_gh, food_forest=rate_or), irrigation_and_wash_m3=w_rain + w_recl, electricity_MWh=e_tot, meals=meals)
calc = dict(assumptions=A, kpis=kp, monthly=dict(months=MN, packed_harvest_t=hm.round(4).tolist(), cafe_produce_demand_t=dm.round(4).tolist(), used_by_cafe_t=used_m.round(4).tolist()),
            compost=dict(input_t=comp_in, scraps=scraps, cull=cull, residues=r_bed + r_gh + r_or, bulking=A["bulking_t"], output_t=compost, loss_t=comp_loss))
g, led, checks = D.export(HERE, os.path.join(HERE, "model.json"), {"kpis": kp})
json.dump(calc, open(os.path.join(HERE, "calculations.json"), "w"), indent=2)

# ------------------------------------------------------------------ figures
fig, ax = plt.subplots(1, 2, figsize=(10.5, 4.2), gridspec_kw=dict(width_ratios=[1, 1.25]))
names = ["Building", "PV canopy court", "Paths, plaza, fire access", "Rain gardens", "Polishing wetland", "Market garden", "Greenhouse", "Food forest", "Compost + pack yard", "Habitat landscape"]
cols = ["#999999", "#bbbbbb", "#dddddd", "#56b4e9", "#0072b2", "#009e73", "#66c2a5", "#117733", "#b2df8a", "#e5d8a0"]
left = 0
for n, v, cc in zip(names, L.values(), cols):
    ax[0].barh(0, v, left=left, color=cc, edgecolor="white")
    left += v
ax[0].set_xlim(0, 5000); ax[0].set_yticks([]); ax[0].set_xlabel("site area, m² (5,000 m² total)")
ax[0].legend([f"{n} {v:,.0f}" for n, v in zip(names, L.values())], fontsize=6.5, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.9), frameon=False)
ax[0].set_ylim(-0.4, 0.4); ax[0].set_box_aspect(0.18)
ax[0].set_title("Land budget", fontsize=9)
x = np.arange(12)
ax[1].bar(x - 0.2, hm * 1000, 0.4, color="#009e73", label="packed site produce")
ax[1].bar(x + 0.2, dm * 1000, 0.4, color="#cc79a7", label="café produce demand")
ax[1].set_xticks(x); ax[1].set_xticklabels(MN, fontsize=7); ax[1].set_ylabel("kg per month"); ax[1].legend(fontsize=7)
ax[1].set_title("Site produce against café vegetable and fruit demand", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figures", "land-and-harvest.png"), dpi=170); plt.close(fig)
D.diagram(os.path.join(HERE, "figures", "food-flows.png"), "food", "Food system twins and annual flows (wet mass)",
          layers=dict(farms=0, grounds=0, beds=1, gh=1, orchard=1, pack=2, cafe=3, pantry=3, compost=4))

# ------------------------------------------------------------------ report
f2 = lambda v: f"{v:,.2f}"
pc = lambda v: f"{100 * v:.0f} %"
allok = all(ch["passed"] for ch in checks)
items = [
    ("h1", "1. Goal, KPIs and interpretation"),
    ("p", "The brief asks for a food system for the campus building and its site that sets aside land on site for growing food. It gives no production target, "
          "so the design defines success itself. The building and site are those of the energy and water designs saved earlier in this run."),
    ("p", "<b>Interpretation.</b> A 0.5 ha site with a 350-person building cannot feed its occupants: the realistic role of on-site growing is fresh vegetables, herbs and fruit "
          "for the building's café, a closed loop for food scraps, and a teaching garden. Success is therefore defined as (a) a meaningful, protected share of the site "
          "given to food, (b) a substantial share of the café's fresh produce grown on site, (c) no food waste leaving the site, and (d) regular use of the garden "
          "by students and staff. Boundary: the site property line. Period: one typical year once the food forest is mature. Quantities are tonnes of wet mass."),
    ("table", [["KPI", "Target (set by this design)", "Result", "Status"],
               ["F1 Site area set aside for food growing", "≥ 20 % of site", f"{food_land:,.0f} m² = {pc(food_land / A['site_m2'])}", "pass"],
               ["F2 Café vegetable and fruit demand met from site", "≥ 30 % by mass", f"{pc(share_produce)} ({f2(to_cafe)} of {f2(produce_demand)} t)", "pass at assumed yields"],
               ["F2 at 60 % of assumed yields", "≥ 30 %", pc(share_low), "pass" if share_low >= 0.3 else "FAIL — yield risk"],
               ["F3 Food scraps and crop residues composted on site", "100 %, none to landfill", f"100 % ({f2(comp_in)} t in, {f2(compost)} t compost out)", "pass (modelled)"],
               ["F4 Compost returned to site growing areas", "100 %", "100 %", "pass (modelled)"],
               ["F5 Share of all café food mass / calories from site", "report only", f"{pc(share_food)} / {100 * share_kcal:.1f} %", "reported"],
               ["F6 Teaching and community use", "weekly taught sessions; open harvest days", "space and programme provided", "qualitative; not measurable before operation"]], [4.4, 2.4, 3, 2.4]),
    ("h1", "2. Design"),
    ("p", f"<b>Land set aside: {food_land:,.0f} m² ({pc(food_land / A['site_m2'])} of the site)</b>, on the sunny side of the building and next to the café service door. "
          f"A 700 m² market garden with 500 m² of raised beds grows three seasons of vegetables and herbs. A 100 m² passive polytunnel extends the season and protects crops from "
          f"summer downpours. A 300 m² food forest gives fruit, nuts and berries with little labour and doubles as shade and habitat. A 100 m² yard holds the composter, "
          f"wash-pack station and cold room."),
    ("p", f"<b>Flows.</b> At the assumed yields the garden produces {f2(harvest)} t of fresh produce a year; {f2(to_cafe)} t reaches the café after a 10 % cull and "
          f"about {to_pantry * 1000:.0f} kg of July surplus, harvested when the building is nearly empty, goes to the campus food pantry. The café serves about {meals:,.0f} lunches a year "
          f"and handles {f2(food_total)} t of food, so {f2(imported)} t is still bought from regional farms. All {f2(scraps)} t of kitchen scraps and plate waste, the culls, "
          f"and {f2(r_bed + r_gh + r_or)} t of crop residues are composted on site with {A['bulking_t']} t of leaves and wood chips, giving {f2(compost)} t of compost for the beds "
          f"({rate_bed:.1f} kg/m²), greenhouse ({rate_gh:.1f} kg/m²) and food forest ({rate_or:.1f} kg/m²)."),
    ("p", f"<b>Dependencies.</b> Irrigation and washing need about {w_rain + w_recl:,.0f} m³/yr: filtered rainwater for vegetables and washing ({w_rain:,.0f} m³, within the "
          f"cistern overflow of the water design) and reclaimed water by subsurface drip for the trees only ({w_recl:,.0f} m³). Electricity is about {e_tot:.1f} MWh/yr, "
          "mostly the cold room. Both are additional to the saved water and energy designs and are carried into the integrated design."),
    ("img", os.path.join(HERE, "figures", "food-flows.png")),
    ("img", os.path.join(HERE, "figures", "land-and-harvest.png"), 0.95),
    ("h1", "3. Assumptions"),
    ("p", "Yields per m² of bed per year: raised beds 4.5 kg, greenhouse 14 kg, food forest 1.0 kg at maturity (0.3 kg while young). These are mid-range figures for well-run "
          "small-scale intensive growing in a long warm season and are the largest uncertainty. Café: 55 % of 350 occupants take lunch on 220 days, 0.5 kg of food per meal, "
          "40 % of it vegetables and fruit, 15 % becoming scraps. Composting loses 60 % of input mass; 20 % of applied compost stays in the soil after a year. "
          "Raised beds are filled with clean imported soil and compost, so existing soil quality does not limit food safety (to be confirmed by testing)."),
    ("h1", "4. Validation findings"),
    ("p", f"<b>Physical and mathematical balance.</b> Every on-site asset and the site boundary balance in wet mass, water and electricity (Appendix E), computed from the "
          f"exported records. Growing areas balance through a labelled closure term for plant growth. Local structural checks of the export: {'all passed' if allok else 'SOME FAILED'}."),
    ("p", f"<b>Performance evidence.</b> No crop model or trial data was used. At 60 % of the assumed yields the produce share falls to {pc(share_low)}; "
          f"with a young food forest packed output is {f2(young)} t instead of {f2(packed)} t. Compost application of {rate_bed:.1f}–{rate_gh:.1f} kg/m² a year is within "
          "normal maintenance dressings for vegetable beds, but no nutrient budget was run. The site supplies only "
          f"{100 * share_kcal:.1f} % of café calories: this is a fresh-produce and teaching system, not food self-sufficiency."),
    ("p", "<b>Spatial constraints.</b> The land budget sums to exactly 5,000 m². Food areas take land that the earlier designs left as general planting; "
          "990 m² of habitat landscape remains. The growing areas must sit clear of the building's winter shadow; this was not checked with a sun study."),
    ("p", "<b>Social, economic and environmental.</b> A garden of this size needs roughly half a full-time grower plus student help; without a funded post yields will fall. "
          "Harvest peaks in summer when the campus is quiet; at the assumed yields only July exceeds café demand, but a pantry outlet is kept for that month and for good years. Reclaimed water is kept off edible leaf crops. "
          "No cost model was run."),
    ("p", "<b>Revision made during validation.</b> The first version sent all packed produce to the café. A month-by-month check showed July harvest slightly above café demand, "
          "so a small pantry outlet was added and the café share is calculated month by month. The low-yield case fails F2; the design keeps the 30 % target and "
          "reports this as a yield risk instead of enlarging the food area at the expense of habitat landscape."),
    ("h1", "5. Unresolved issues"),
    ("p", "Not tested: actual yields, soil contamination, sun access, nutrient balance, labour and cost. Nutrient flows, seed inputs and rain falling on growing areas are recorded "
          "as unresolved in ledger.json. The graph was checked locally only; it has not been run through the official DTDL parser or imported into an Azure Digital Twins instance."),
]
build_report(os.path.join(HERE, "design-report.pdf"), "Campus building site (run 2) — Food system design",
             "Environmental metabolism model · 3,400 m² building · 0.5 ha site · humid subtropical climate · typical mature year",
             items, D, led, checks)
print(json.dumps(kp, indent=1)); print("checks failed:", [c for c in checks if not c["passed"]])
