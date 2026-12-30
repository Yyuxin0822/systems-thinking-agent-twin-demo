"""Integrated energy + water + food + materials design - campus building (3,400 m2 GFA), 0.5 ha site, humid subtropical.

Run:  python3 calculations.py   (writes graph.json, ledger.json, calculations.json, figures, design-report.pdf)
Order of calculation: food -> water (daily cistern simulation) -> energy (hourly simulation) -> materials and carbon,
because each later system takes loads from the earlier ones. Inputs are labelled assumptions.
The four single-system folders next to this one are read only (for the comparison table) and never written.
"""
import json, os
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from emm_tools import Design, build_report

HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
MD = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
MN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
OCC = [19, 20, 22, 21, 21, 13, 9, 13, 22, 22, 21, 17]
DAYS = sum(OCC)
GFA, SITE, PEOPLE = 3400.0, 5000.0, 350
LAND = dict(building=1150.0, pv_canopy_court=400.0, paths_plaza_fire_access=900.0, rain_gardens=300.0, polishing_wetland=60.0,
            market_garden=700.0, greenhouse=100.0, food_forest=300.0, compost_and_pack_yard=100.0, habitat_landscape=990.0)
assert sum(LAND.values()) == SITE
c, a, cl = "calculated", "assumption", "closure"

# =================================================================== FOOD
F = dict(bed_m2=500.0, gh_bed_m2=75.0, orchard_m2=300.0, yield_bed=4.5, yield_gh=14.0, yield_orchard=1.0,
         residue_bed=1.5, residue_gh=3.0, residue_orchard=0.5, cull_frac=0.10, participation=0.55, kg_per_meal=0.50, produce_share=0.40,
         scrap_frac=0.15, bulking_t=0.6, compost_mass_loss=0.60, compost_bed=1.5, compost_gh=0.3, compost_retained=0.20,
         soil_amend_open=dict(beds=25.0, gh=3.75, orchard=3.0), orchard_wood_open=1.5, orchard_wood_growth=0.1,
         hs_bed=[4, 5, 7, 9, 11, 12, 12, 11, 10, 9, 6, 4], hs_gh=[9, 9, 9, 8, 8, 7, 6, 7, 8, 9, 10, 10], hs_or=[0, 0, 0, 0, 5, 15, 20, 25, 20, 10, 5, 0],
         irr_bed_mm=350.0, irr_gh_mm=900.0, irr_orch_mm=100.0, wash_l_per_kg=3.0, bed_irrigation_reclaimed_share=0.5,
         e_gh=0.5, e_pack=3.4, e_compost=0.8, kitchen_kwh_per_meal=0.8, kitchen_l_per_meal=5.0)
t = lambda kg: kg / 1000.0
h_bed, h_gh, h_or = t(F["bed_m2"] * F["yield_bed"]), t(F["gh_bed_m2"] * F["yield_gh"]), t(F["orchard_m2"] * F["yield_orchard"])
r_bed, r_gh, r_or = t(F["bed_m2"] * F["residue_bed"]), t(F["gh_bed_m2"] * F["residue_gh"]), t(F["orchard_m2"] * F["residue_orchard"])
harvest = h_bed + h_gh + h_or
cull = harvest * F["cull_frac"]
packed = harvest - cull
meals = PEOPLE * DAYS * F["participation"]
food_total = t(meals * F["kg_per_meal"])
produce_demand = food_total * F["produce_share"]
hm = (h_bed * np.array(F["hs_bed"]) + h_gh * np.array(F["hs_gh"]) + h_or * np.array(F["hs_or"])) / 100 * (1 - F["cull_frac"])
dm = produce_demand * np.array(OCC) / DAYS
to_cafe = float(np.minimum(hm, dm).sum())
to_pantry = packed - to_cafe
imported = food_total - to_cafe
scraps = food_total * F["scrap_frac"]
eaten = food_total - scraps
comp_in = scraps + cull + r_bed + r_gh + r_or + F["bulking_t"]
compost = comp_in * (1 - F["compost_mass_loss"])
c_bed, c_gh = F["compost_bed"], F["compost_gh"]
c_or = compost - c_bed - c_gh
w_bed, w_gh, w_or = F["bed_m2"] * F["irr_bed_mm"] / 1000, F["gh_bed_m2"] * F["irr_gh_mm"] / 1000, F["orchard_m2"] * F["irr_orch_mm"] / 1000
w_wash = harvest * F["wash_l_per_kg"]
w_bed_recl = w_bed * F["bed_irrigation_reclaimed_share"]
w_bed_rain = w_bed - w_bed_recl
kitchen_e = meals * F["kitchen_kwh_per_meal"] / 1000
kitchen_w = meals * F["kitchen_l_per_meal"] / 1000

# =================================================================== WATER
W = dict(roof_m2=1150.0, canopy_m2=400.0, rain_garden_m2=300.0, potable_l_p_d=8.0, cleaning_m3=50.0, flush_l_p_d=11.0,
         rain_mm=[80, 85, 100, 95, 105, 130, 140, 130, 105, 80, 75, 75], et0_mm=[45, 55, 85, 115, 145, 165, 175, 160, 120, 85, 55, 45],
         landscape_irrigation_m3=30.0, roof_runoff=0.88, canopy_runoff=0.90, first_flush_frac=0.05,
         cistern_m3=200.0, reclaimed_tank_m3=20.0, fire_tank_m3=90.0, fire_test_m3=6.0, consumed_frac=0.10, backwash_frac=0.04,
         mbr_recovery=0.90, sludge_frac=0.02, cooling_th_mwh=180.0, latent_frac=0.30, latent_kwh_per_kg=0.6806,
         land_et_frac=0.45, land_infil_frac=0.40, land_runoff_frac=0.15, rg_infil=0.88, rg_et=0.06, rg_overflow=0.06,
         kwh_m3_potable=0.8, kwh_m3_mbr=1.8, kwh_m3_reuse=0.4, wet_day_prob=0.28, annual_cv=0.18, ensemble_years=30, seed=20261230)
pot_bldg = W["potable_l_p_d"] * PEOPLE * DAYS / 1000 + W["cleaning_m3"]
flush = W["flush_l_p_d"] * PEOPLE * DAYS / 1000
potable = pot_bldg + kitchen_w + w_wash
raw_day = potable / (1 - W["backwash_frac"]) / DAYS
irr_w = np.array(W["et0_mm"], float)
irr_w[[0, 1, 10, 11]] = 0
irr_w /= irr_w.sum()
occ_day = np.zeros(365, bool)
month_of_day = np.repeat(np.arange(12), MD)
s0 = 0
for m in range(12):
    occ_day[s0 + np.unique(np.round(np.linspace(0, MD[m] - 1, OCC[m])).astype(int))] = True
    s0 += MD[m]
assert occ_day.sum() == DAYS
irr_day = w_bed_rain * irr_w[month_of_day] / np.array(MD)[month_of_day]
rng = np.random.default_rng(W["seed"])


def rain_year(factor):
    r = np.zeros(365)
    s = 0
    for m in range(12):
        n = MD[m]
        wet = rng.random(n) < W["wet_day_prob"]
        if not wet.any():
            wet[rng.integers(n)] = True
        w = rng.exponential(1.0, n) * wet
        r[s:s + n] = w / w.sum() * W["rain_mm"][m] * factor
        s += n
    return r


def run_cistern(rain, level, size=None):
    size = size or W["cistern_m3"]
    run_roof = rain / 1000 * W["roof_m2"] * W["roof_runoff"]
    run_can = rain / 1000 * W["canopy_m2"] * W["canopy_runoff"]
    to_c = (run_roof + run_can) * (1 - W["first_flush_frac"])
    over = pot = irr = dpot = dirr = 0.0
    ddays = 0
    lv = np.zeros(365)
    for d in range(365):
        level += to_c[d]
        if level > size:
            over += level - size
            level = size
        if occ_day[d]:
            w = min(raw_day, level)
            level -= w
            pot += w
            if w < raw_day - 1e-9:
                dpot += raw_day - w
                ddays += 1
        w = min(irr_day[d], level)
        level -= w
        irr += w
        dirr += irr_day[d] - w
        lv[d] = level
    return dict(roof_to_c=run_roof.sum() * (1 - W["first_flush_frac"]), can_to_c=run_can.sum() * (1 - W["first_flush_frac"]),
                ff_roof=run_roof.sum() * W["first_flush_frac"], ff_can=run_can.sum() * W["first_flush_frac"], overflow=over, potable_raw=pot,
                irrigation=irr, deficit=dpot, deficit_days=ddays, irr_deficit=dirr, end=level, levels=lv)


typ_rain = rain_year(1.0)
warm = run_cistern(typ_rain, 0.6 * W["cistern_m3"])
typ = run_cistern(typ_rain, warm["end"])
cis_open = warm["end"]
lvl, ens = cis_open, []
for y in range(W["ensemble_years"]):
    f = float(np.clip(rng.normal(1.0, W["annual_cv"]), 0.6, 1.4))
    r = run_cistern(rain_year(f), lvl)
    lvl = r["end"]
    ens.append(dict(factor=round(f, 3), deficit_m3=round(r["deficit"], 2), deficit_days=r["deficit_days"], irrigation_shortfall_m3=round(r["irr_deficit"], 2),
                    min_level_m3=round(float(r["levels"].min()), 1)))
dry_rain = rain_year(0.7)
dry = run_cistern(dry_rain, cis_open)
dry150 = run_cistern(dry_rain, min(cis_open, 150.0), 150.0)
w_reliab = 1 - sum(e["deficit_days"] for e in ens) / (W["ensemble_years"] * DAYS)
no_rain_days = 0.8 * W["cistern_m3"] / raw_day * 7 / 5
no_rain_days_150 = 0.8 * 150.0 / raw_day * 7 / 5
assert typ["deficit"] == 0 and typ["irr_deficit"] < 1e-9
raw = typ["potable_raw"]
backwash = raw * W["backwash_frac"]
roof_rain, can_rain = 1.2 * W["roof_m2"], 1.2 * W["canopy_m2"]
cons_bldg, cons_cafe = pot_bldg * W["consumed_frac"], kitchen_w * W["consumed_frac"]
ww_bldg, ww_cafe = pot_bldg - cons_bldg + flush, kitchen_w - cons_cafe
mbr_in = ww_bldg + ww_cafe + w_wash + backwash
reclaimed = mbr_in * W["mbr_recovery"]
sludge = mbr_in * W["sludge_frac"]
wet_et = mbr_in - reclaimed - sludge
condensate = W["cooling_th_mwh"] * W["latent_frac"] * 1000 / W["latent_kwh_per_kg"] / 1000
cond_gh = w_gh
cond_rt = condensate - cond_gh
assert cond_rt >= 0
recl_use = flush + w_bed_recl + w_or + W["landscape_irrigation_m3"]
recl_surplus = reclaimed + cond_rt - recl_use
ground_m2 = SITE - W["roof_m2"] - W["canopy_m2"] - W["rain_garden_m2"]
land_rain, rg_rain = 1.2 * ground_m2, 1.2 * W["rain_garden_m2"]
land_et = W["land_et_frac"] * land_rain + W["landscape_irrigation_m3"]
land_inf, land_run = W["land_infil_frac"] * land_rain, W["land_runoff_frac"] * land_rain
rg_in = rg_rain + typ["ff_roof"] + typ["ff_can"] + typ["overflow"] + recl_surplus + W["fire_test_m3"] + land_run
rg_inf, rg_et, rg_over = W["rg_infil"] * rg_in, W["rg_et"] * rg_in, W["rg_overflow"] * rg_in
retention = 1 - rg_over / (1.2 * SITE)
water_demand = potable + flush + w_bed + w_gh + w_or + W["landscape_irrigation_m3"]
e_ptp = raw * W["kwh_m3_potable"] / 1000
e_mbr = mbr_in * W["kwh_m3_mbr"] / 1000
e_reuse = (recl_use + w_bed_rain) * W["kwh_m3_reuse"] / 1000
e_water = e_ptp + e_mbr + e_reuse

# =================================================================== ENERGY
E = dict(ghi=1500.0, module_eff=0.22, pr=0.82, degradation=0.0045, life=25,
         arrays=dict(pvroof=dict(m2=700.0, poa=0.97), pvcan=dict(m2=360.0, poa=1.05), pvfac=dict(m2=150.0, poa=0.65), pvshed=dict(m2=60.0, poa=1.05)),
         lighting=24.0, plug_it=56.0, fans_pumps=22.0, lifts_misc=8.0, cooling_th=180.0, cooling_scop=4.4, heating_th=40.0, heating_scop=3.3,
         dhw_th=24.0, dhw_cop=3.0, site_lighting=3.5, ev=18.0, dist_loss=0.015, batt_mwh=0.200, batt_usable=0.90, batt_mw=0.100, eta=0.95,
         ghi_share=[5.5, 6.3, 8.2, 9.6, 10.6, 10.6, 11.0, 10.2, 8.6, 7.6, 6.0, 5.8],
         cool_w=[0, 0, 1, 3, 8, 14, 17, 16, 10, 4, 1, 0], heat_w=[28, 22, 12, 3, 0, 0, 0, 0, 0, 3, 10, 22], grid_tco2e_mwh=0.40)
sol = {k: E["ghi"] * v["poa"] * v["m2"] / 1000 for k, v in E["arrays"].items()}
pvg = {k: sol[k] * E["module_eff"] * E["pr"] for k in sol}
kwp = {k: v["m2"] * E["module_eff"] for k, v in E["arrays"].items()}
pv = sum(pvg.values())
cool_e, heat_e, dhw_e = E["cooling_th"] / E["cooling_scop"], E["heating_th"] / E["heating_scop"], E["dhw_th"] / E["dhw_cop"]
direct_e = E["lighting"] + E["plug_it"] + E["fans_pumps"] + E["lifts_misc"]
food_e = F["e_gh"] + F["e_pack"] + F["e_compost"]
end_use = direct_e + cool_e + heat_e + dhw_e + E["ev"] + E["site_lighting"] + kitchen_e + e_water + food_e
H = 8760
month = np.repeat(np.arange(12), np.array(MD) * 24)
day = np.arange(H) // 24
hr = np.arange(H) % 24
wk = (day % 7) < 5
daylen = 12 + 2.0 * np.cos(2 * np.pi * (day + 1 - 172) / 365)
xx = (hr + 0.5 - (12 - daylen / 2)) / daylen
sun = np.where((xx > 0) & (xx < 1), np.sin(np.pi * np.clip(xx, 0, 1)), 0.0)


def shape(base, mw=None):
    s = base.astype(float).copy()
    if mw is not None:
        for m in range(12):
            tot = s[month == m].sum()
            s[month == m] *= (mw[m] / tot) if tot > 0 else 0
    return s / s.sum()


occf = np.array(OCC) / np.array([np.sum(wk[(month == m) & (hr == 0)]) for m in range(12)])
occ = np.where(wk & (hr >= 7) & (hr < 21), 1.0, 0.0) * occf[month]
flat = shape(np.ones(H))
gen = pv * shape(sun, E["ghi_share"])
load = (direct_e * (0.30 * flat + 0.70 * shape(occ))
        + cool_e * shape(np.where((hr >= 8) & (hr < 20), np.where(wk, 1.0, 0.3), 0.0), E["cool_w"])
        + heat_e * shape(np.where((hr >= 5) & (hr < 19), np.where(wk, 1.0, 0.4), 0.05), E["heat_w"])
        + dhw_e * shape(occ) + E["ev"] * shape(np.where(wk & (hr >= 8) & (hr < 17), 1.0, 0.0))
        + E["site_lighting"] * shape(np.where(sun == 0, 1.0, 0.0))
        + kitchen_e * (0.25 * flat + 0.75 * shape(np.where(wk & (hr >= 7) & (hr < 15), 1.0, 0.0) * occf[month]))
        + (e_water + food_e) * (0.5 * flat + 0.5 * shape(occ)))
dist_loss = E["dist_loss"] * end_use
load = load * (1 + E["dist_loss"])
cap = E["batt_mwh"] * E["batt_usable"]
soc0 = soc = 0.5 * cap
imp = exp = chg = dis = pv_direct = 0.0
imp_m, exp_m = np.zeros(12), np.zeros(12)
for h in range(H):
    g, l = gen[h], load[h]
    pv_direct += min(g, l)
    if g > l:
        x = min(g - l, E["batt_mw"], (cap - soc) / E["eta"])
        soc += x * E["eta"]
        chg += x
        exp += g - l - x
        exp_m[month[h]] += g - l - x
    else:
        x = min(l - g, E["batt_mw"], soc * E["eta"])
        soc -= x / E["eta"]
        dis += x
        imp += l - g - x
        imp_m[month[h]] += l - g - x
batt_loss = chg - dis - (soc - soc0)
site_use = pv + imp - exp
ratio = pv / site_use
deg = (1 - E["degradation"]) ** E["life"]
ratio25, ratio_low, ratio_low25 = ratio * deg, ratio * 0.9, ratio * 0.9 * deg
self_suff = (pv_direct + dis) / (site_use - batt_loss)
env_loss = E["heating_th"] + E["dhw_th"] + 0.30 * direct_e
gains = E["cooling_th"] + env_loss - direct_e - E["heating_th"] - E["dhw_th"]
net_export = exp - imp
avoided = net_export * E["grid_tco2e_mwh"]
gen_m = np.array([gen[month == m].sum() for m in range(12)])
load_m = np.array([load[month == m].sum() for m in range(12)])

# =================================================================== MATERIALS AND CARBON
kwp_tot = sum(kwp.values())
CATS = {
    "concrete": dict(label="Low-carbon concrete (50 % cement replacement)", sup="readymix", bldg=1650.0, sitew=100.0, waste=0.03, ef=0.075, km=30, route=dict(recycler=0.97, landfill=0.03)),
    "aggregate": dict(label="Recycled crushed aggregate", sup="recycler", bldg=0.0, sitew=850.0, waste=0.02, ef=0.005, km=30, route=dict(recycler=1.0)),
    "timber": dict(label="Mass timber (CLT, glulam, canopy, shed)", sup="timber", bldg=370.0, sitew=16.0, waste=0.02, ef=0.25, km=600, route=dict(sitew=0.50, mrf=0.45, landfill=0.05)),
    "steel": dict(label="Recycled steel", sup="steel", bldg=90.0, sitew=5.0, waste=0.02, ef=0.87, km=400, route=dict(steel=1.0)),
    "envelope": dict(label="Envelope", sup="products", bldg=190.0, sitew=0.0, waste=0.05, ef=1.15, km=500, route=dict(products=0.60, mrf=0.30, landfill=0.10)),
    "fitout": dict(label="Interior fit-out incl. cafe kitchen", sup="products", bldg=154.0, sitew=0.0, waste=0.08, ef=0.90, km=500, route=dict(products=0.50, mrf=0.38, landfill=0.12)),
    "services": dict(label="Building services", sup="products", bldg=60.0, sitew=0.0, waste=0.03, ef=3.20, km=500, route=dict(steel=0.70, mrf=0.20, landfill=0.10)),
    "pv": dict(label=f"PV arrays, mounting and battery ({kwp_tot:.0f} kWp, 200 kWh)", sup="products", bldg=19.0, sitew=9.0, waste=0.01, ef=None, km=500, route=dict(products=1.0)),
    "waterinfra": dict(label="Water infrastructure (200 m3 cistern, tanks, plant, pipework)", sup="products", bldg=0.0, sitew=92.0, waste=0.02, ef=0.18, km=500, route=dict(recycler=0.90, landfill=0.10)),
    "foodinfra": dict(label="Food infrastructure (polytunnel, composter, cold room)", sup="products", bldg=0.0, sitew=6.0, waste=0.03, ef=2.5, km=500, route=dict(products=0.60, mrf=0.30, landfill=0.10)),
    "reclaimed": dict(label="Reclaimed components", sup="salvage", bldg=40.0, sitew=70.0, waste=0.05, ef=0.02, km=50, route=dict(recycler=0.90, landfill=0.10)),
}
M = dict(packaging_t=12.0, packaging_route=dict(products=0.70, mrf=0.25, landfill=0.05), truck=0.00011, site_kwh_m2=15.0, waste_handling=0.02,
         excavated_soil_t=1500.0, baseline_kg_m2=600.0, bio_per_t=0.5 * 0.88 * 44 / 12, pv_kg_kwp=550.0, batt_kg_kwh=75.0,
         offset_split=dict(biochar=0.30, forest=0.70))
for k, v in CATS.items():
    v["inc"] = v["bldg"] + v["sitew"]
    v["delivered"] = v["inc"] / (1 - v["waste"])
    v["wasted"] = v["delivered"] - v["inc"]
    if v["ef"] is None:
        v["ef"] = (kwp_tot * M["pv_kg_kwp"] + 200 * M["batt_kg_kwh"]) / 1000 / v["delivered"]
    v["a13"] = v["delivered"] * v["ef"]
    v["a4"] = v["delivered"] * v["km"] * M["truck"]
pack_t = M["packaging_t"]
pack_a4 = pack_t * 500 * M["truck"]
inc_bldg, inc_sitew = sum(v["bldg"] for v in CATS.values()), sum(v["sitew"] for v in CATS.values())
waste_to = defaultdict(float)
for v in CATS.values():
    for d, f in v["route"].items():
        waste_to[d] += v["wasted"] * f
for d, f in M["packaging_route"].items():
    waste_to[d] += pack_t * f
waste_total = sum(waste_to.values())
landfill = waste_to["landfill"]
diversion = 1 - landfill / waste_total
site_mwh = M["site_kwh_m2"] * GFA / 1000
a13 = sum(v["a13"] for v in CATS.values())
a4 = sum(v["a4"] for v in CATS.values()) + pack_a4
a5 = site_mwh * E["grid_tco2e_mwh"] + waste_total * M["waste_handling"]
carbon = a13 + a4 + a5
share_b = inc_bldg / (inc_bldg + inc_sitew)
c_bldg = sum((v["a13"] + v["a4"]) * v["bldg"] / v["inc"] for v in CATS.values()) + (pack_a4 + a5) * share_b
c_sitew = carbon - c_bldg
tb = CATS["timber"]
bio_del = tb["delivered"] * M["bio_per_t"]
bio_w = {d: tb["wasted"] * f * M["bio_per_t"] for d, f in tb["route"].items()}
bio_bldg = tb["bldg"] * M["bio_per_t"]
bio_sitew = tb["sitew"] * M["bio_per_t"] + bio_w["sitew"]

# =================================================================== GRAPH
UE, UW, UF, UM = "MWh/year", "m3/year", "t/year", "t/construction phase"
UC, UB, UX = "tCO2e/construction phase", "tCO2/construction phase", "MWh/construction phase"
D = Design("cbs2i", "Campus building site (run 2) - integrated energy, water, food and materials design",
           "0.5 ha (5,000 m2) campus site with one 3-storey, 3,400 m2 GFA building; humid subtropical (Cfa) climate; analysis boundary = site property line",
           "30 months: 18-month construction phase followed by the first full operating year. Materials and carbon flows are construction-phase totals; "
           "energy, water and food flows are operating-year totals.",
           {"energy": {"flowUnit": UE, "stockUnit": "MWh", "flowToStockFactor": 1.0}, "water": {"flowUnit": UW, "stockUnit": "m3", "flowToStockFactor": 1.0},
            "food": {"flowUnit": UF, "stockUnit": "t", "flowToStockFactor": 1.0}, "materials": {"flowUnit": UM, "stockUnit": "t", "flowToStockFactor": 1.0}},
           {"embodied-carbon": {"flowUnit": UC, "stockUnit": "tCO2e", "flowToStockFactor": 1.0}, "biogenic-carbon": {"flowUnit": UB, "stockUnit": "tCO2", "flowToStockFactor": 1.0},
            "construction-energy": {"flowUnit": UX, "stockUnit": "MWh", "flowToStockFactor": 1.0}})
T = D.twin
D.site("site", "Campus building site, 0.5 ha", "Campus site", "materials")
T("bldg", "output", "Campus building, 3 storeys, 3,400 m2 GFA: mass-timber frame; conditioned zones, lighting, plug loads, taps and WCs for 350 occupants", "Campus building", "energy")
T("pvroof", "input", f"Roof PV array, 700 m2 modules, {kwp['pvroof']:.0f} kWp, east-west 10 deg", "Roof PV array", "energy", parent="bldg")
T("pvfac", "input", f"South facade PV shading louvres, 150 m2 modules, {kwp['pvfac']:.0f} kWp", "Facade PV louvres", "energy", parent="bldg")
T("pvcan", "input", f"Parking and bike-court PV canopy, 400 m2 plan, 360 m2 modules, {kwp['pvcan']:.0f} kWp; also a rain catchment", "PV canopy", "energy")
T("pvshed", "input", f"PV roof on compost and wash-pack shed, 60 m2 modules, {kwp['pvshed']:.0f} kWp", "Shed PV roof", "energy")
T("msb", "process", "Main low-voltage switchboard with energy management system and revenue meter", "Main switchboard", "energy", parent="bldg")
T("batt", "process", "Lithium iron phosphate battery, 200 kWh / 100 kW", "Battery", "energy")
T("hp", "process", "Rooftop air-source heat pump plant with dedicated outdoor-air units; cooling coils with condensate collection", "Air-source heat pump plant", "energy", parent="bldg")
T("dhw", "process", "Heat pump water heater with 600 L storage tank", "Heat pump water heater", "energy", parent="bldg")
T("evc", "output", "EV and e-bike charging bays (8 ports) under the PV canopy", "EV charging bays", "energy")
T("slight", "output", "Exterior LED site lighting", "Site lighting", "energy")
T("grid", "process", "Utility distribution grid (net-metered interconnection; also supplied the construction site)", "Utility grid", "energy", onsite=False)
T("roof", "input", "Building roof rainwater catchment, 1,150 m2, gutters and first-flush diverters", "Roof rain catchment", "water", parent="bldg")
T("cistern", "process", "Buried rainwater cistern, 200 m3, under the entrance plaza", "Rainwater cistern", "water")
T("ptp", "process", "Potable treatment plant: filtration, ultrafiltration, UV, chlorine residual", "Potable treatment plant", "water", parent="bldg")
T("wwt", "process", "Wastewater reclamation plant: grease trap, membrane bioreactor, UV, 60 m2 polishing wetland", "Wastewater reclamation plant", "water")
T("rtank", "process", "Reclaimed-water tank, 20 m3, booster set and purple-pipe network", "Reclaimed-water tank", "water")
T("land", "output", f"Ground surfaces receiving rain: habitat landscape, food-growing plots and permeable paving, {ground_m2:,.0f} m2", "Landscape and paving", "water")
T("rg", "output", "Rain gardens and infiltration basin, 300 m2", "Rain gardens", "water")
T("ftank", "process", "Fire-water tank, 90 m3", "Fire-water tank", "water")
T("main", "input", "Municipal water main (fire service connection only)", "Municipal water main", "water", onsite=False)
T("storm", "output", "Municipal storm sewer", "Municipal storm sewer", "water", onsite=False)
T("biosolids", "output", "Regional biosolids composting facility", "Biosolids facility", "water", onsite=False)
T("beds", "input", "Market garden, 700 m2 plot with 500 m2 raised beds built with reused timber offcuts and excavated soil", "Market garden beds", "food")
T("gh", "input", "Passive polytunnel greenhouse, 100 m2 with 75 m2 beds", "Greenhouse", "food")
T("orchard", "input", "Food forest, 300 m2", "Food forest", "food")
T("pack", "process", "Wash-pack station with cold room and electric cart", "Wash-pack and cold room", "food")
T("cafe", "output", "Campus cafe: all-electric kitchen and servery, about 190 lunches a day", "Campus cafe", "food", parent="bldg")
T("compost", "process", "In-vessel composter with curing bays", "Composter and curing bays", "food")
T("farms", "input", "Regional farms and food hub", "Regional farms and food hub", "food", onsite=False)
T("grounds", "input", "Campus grounds maintenance yard (leaves, wood chips)", "Campus grounds yard", "food", onsite=False)
T("pantry", "output", "Campus food pantry", "Campus food pantry", "food", onsite=False)
T("yard", "process", "Construction logistics yard with waste-sorting station (on the future parking court; removed at completion)", "Logistics and sorting yard", "materials")
T("sitew", "output", "Site hardscape, earthworks and external structures (paving, berms, canopy and shed frames, cistern shell, bed frames)", "Site works and earthworks", "materials")
T("readymix", "input", "Regional ready-mix plant (low-carbon concrete)", "Low-carbon concrete plant", "materials", onsite=False)
T("recycler", "process", "Regional construction-and-demolition recycling yard", "C&D recycling yard", "materials", onsite=False)
T("timber", "input", "Mass-timber fabrication plant (certified forests)", "Mass-timber plant", "materials", onsite=False)
T("steel", "process", "Electric-arc-furnace steel mill and fabricator", "Recycled-steel mill", "materials", onsite=False)
T("products", "process", "Building-product manufacturers and distributors with take-back schemes", "Product manufacturers", "materials", onsite=False)
T("salvage", "input", "Regional salvage and reuse depot", "Salvage depot", "materials", onsite=False)
T("mrf", "output", "Regional materials recovery facility", "Materials recovery facility", "materials", onsite=False)
T("landfill", "output", "Regional landfill", "Landfill", "materials", onsite=False)
T("biochar", "output", "Biochar carbon-removal plant (durable removal credits)", "Biochar removal plant", "embodied-carbon", onsite=False)
T("forest", "output", "Regional reforestation project (verified removal credits)", "Reforestation project", "embodied-carbon", onsite=False)

OPY = "opening = start of operating year, closing = end of operating year"
CON = "opening = site mobilisation, closing = practical completion (unchanged through the operating year)"
St = D.stock
St("batt", "batt-energy", "Electrical energy stored in battery", "Battery charge", soc0, soc, "MWh", "energy", "Hourly simulation.", "0.200 MWh nameplate, 0.180 usable, 0.100 MW", OPY)
tank = 0.6 * 4.186 * 40 / 3600
St("dhw", "dhw-heat", "Heat stored in hot-water tank above mains temperature", "Hot-water tank heat", tank, tank, "MWh", "energy", "600 L, 40 K; steady state assumed.", "600 L", OPY)
St("cistern", "cistern-water", "Rainwater held in cistern", "Cistern water", cis_open, typ["end"], "m3", "water", "Daily simulation after one spin-up year.", "200 m3", OPY)
St("rtank", "rtank-water", "Reclaimed water held in tank", "Reclaimed water in tank", 10.0, 10.0, "m3", "water", "Half full at start and end (assumption).", "20 m3", OPY)
St("ftank", "ftank-water", "Fire-water reserve", "Fire-water reserve", 90.0, 90.0, "m3", "water", "Kept full; first fill before the operating year.", "90 m3", OPY)
so = F["soil_amend_open"]
St("beds", "beds-amend", "Compost-derived organic amendment retained in bed soil (wet-mass equivalent)", "Bed soil amendment", so["beds"], so["beds"] + F["compost_retained"] * c_bed, "t", "food", "20 % of compost retained.", None, OPY)
St("gh", "gh-amend", "Compost-derived organic amendment retained in greenhouse soil", "Greenhouse soil amendment", so["gh"], so["gh"] + F["compost_retained"] * c_gh, "t", "food", "20 % retained.", None, OPY)
St("orchard", "orch-amend", "Compost and mulch retained in food-forest soil", "Food-forest soil amendment", so["orchard"], so["orchard"] + F["compost_retained"] * c_or, "t", "food", "20 % retained.", None, OPY)
St("orchard", "orch-wood", "Standing woody biomass of trees and shrubs (fresh mass)", "Tree and shrub biomass", F["orchard_wood_open"], F["orchard_wood_open"] + F["orchard_wood_growth"], "t", "food", "Assumption.", None, OPY)
St("pack", "cold-room", "Produce held in cold room", "Produce in cold room", 0.05, 0.05, "t", "food", "Steady state.", "about 0.5 t", OPY)
St("compost", "curing", "Material in composter and curing bays", "Compost in process", 0.9, 0.9, "t", "food", "Steady state.", None, OPY)
St("bldg", "bldg-materials", "Materials incorporated in the building", "Building material stock", 0.0, inc_bldg, "t", "materials", "Sum of incorporated mass.", None, CON)
St("sitew", "sitew-materials", "Materials incorporated in site works, incl. reused timber offcuts", "Site-works material stock", 0.0, inc_sitew + waste_to["sitew"], "t", "materials", "Incorporated + reused offcuts.", None, CON)
St("sitew", "sitew-soil", "Excavated soil reused in berms and garden beds", "Reused excavated soil", 0.0, M["excavated_soil_t"], "t", "materials", "All excavated soil stays on site.", None, CON)
St("bldg", "bldg-soil", "In-situ soil within foundation and cistern excavation", "Soil in excavation zone", M["excavated_soil_t"], 0.0, "t", "materials", "About 830 m3 at 1.8 t/m3, incl. the larger cistern.", None, CON)
St("yard", "yard-materials", "Materials and waste held in the logistics yard", "Yard inventory", 0.0, 0.0, "t", "materials", "Empty at start and end.", None, CON)
St("bldg", "bldg-carbon", "Un-offset embodied carbon liability of the building (A1-A5)", "Un-offset carbon, building", 0.0, 0.0, "tCO2e", "embodied-carbon", "Accounting stock.", None, CON)
St("sitew", "sitew-carbon", "Un-offset embodied carbon liability of site works (A1-A5)", "Un-offset carbon, site works", 0.0, 0.0, "tCO2e", "embodied-carbon", "Accounting stock.", None, CON)
St("bldg", "bldg-biogenic", "Biogenic carbon dioxide stored in building timber", "Carbon stored in timber", 0.0, bio_bldg, "tCO2", "biogenic-carbon", "Not counted as offset.", None, CON)
St("sitew", "sitew-biogenic", "Biogenic carbon dioxide stored in site timber", "Carbon stored, site timber", 0.0, bio_sitew, "tCO2", "biogenic-carbon", "Not counted as offset.", None, CON)

Fl, X = D.flow, D.exch
sim = "hourly simulation (synthetic profiles)"
# ---- energy
for k, nm in (("pvroof", "roof array"), ("pvfac", "facade louvres"), ("pvcan", "canopy"), ("pvshed", "shed roof")):
    X(k, f"sun-{k}", "inflow", "energy", f"Solar irradiation incident on {nm} modules", "Sunlight on modules", sol[k], UE, f"1,500 kWh/m2 x {E['arrays'][k]['poa']} x {E['arrays'][k]['m2']:.0f} m2", c)
    Fl(k, "msb", f"{k}-ac", f"AC electricity from PV {nm}", "PV electricity", pvg[k], UE, "energy", "incident x 0.22 x 0.82", c)
    X(k, f"{k}-loss", "outflow", "energy", f"Reflected light and heat rejected by PV {nm}", "PV heat and reflection", sol[k] - pvg[k], UE, "incident - AC output", c)
Fl("msb", "batt", "batt-charge", "Electricity to battery charging", "Battery charging", chg, UE, "energy", "surplus PV", sim)
Fl("batt", "msb", "batt-discharge", "Electricity from battery discharge", "Battery discharge", dis, UE, "energy", "deficit hours", sim)
X("batt", "batt-loss", "outflow", "energy", "Battery conversion heat loss", "Battery heat loss", batt_loss, UE, "charge - discharge - stock change", sim)
Fl("grid", "msb", "grid-import", "Electricity imported from utility grid", "Grid import", imp, UE, "energy", "PV + battery < load", sim)
Fl("msb", "grid", "grid-export", "Electricity exported to utility grid", "Grid export", exp, UE, "energy", "PV > load + charging", sim)
X("msb", "dist-loss", "outflow", "energy", "Distribution heat loss", "Distribution heat loss", dist_loss, UE, "1.5 % of end use", a)
Fl("msb", "bldg", "elec-direct", "Electricity for lighting, plug and IT loads, fans, pumps and lifts", "Building direct electricity", direct_e, UE, "energy", "24 + 56 + 22 + 8", a)
Fl("msb", "hp", "elec-hp", "Electricity to heat pump plant", "Heat pump electricity", cool_e + heat_e, UE, "energy", "180/4.4 + 40/3.3", c)
Fl("msb", "dhw", "elec-dhw", "Electricity to heat pump water heater", "Water heater electricity", dhw_e, UE, "energy", "24/3.0", c)
Fl("msb", "evc", "elec-ev", "Electricity to EV and e-bike chargers", "EV charging electricity", E["ev"], UE, "energy", "8 ports", a)
Fl("msb", "slight", "elec-slight", "Electricity to exterior lighting", "Site lighting electricity", E["site_lighting"], UE, "energy", "0.8 kW x 4,380 h", a)
Fl("msb", "cafe", "elec-cafe", "Electricity to cafe kitchen (induction cooking, refrigeration, dishwashing)", "Cafe kitchen electricity", kitchen_e, UE, "energy", "0.8 kWh per meal", a)
Fl("msb", "ptp", "elec-ptp", "Electricity to potable treatment and pumping", "Potable plant electricity", e_ptp, UE, "energy", "0.8 kWh/m3", a)
Fl("msb", "wwt", "elec-wwt", "Electricity to membrane bioreactor and UV", "Reclamation plant electricity", e_mbr, UE, "energy", "1.8 kWh/m3", a)
Fl("msb", "rtank", "elec-reuse", "Electricity to reclaimed-water and irrigation booster pumps", "Reuse pumping electricity", e_reuse, UE, "energy", "0.4 kWh/m3", a)
Fl("msb", "gh", "elec-gh", "Electricity to greenhouse fans", "Greenhouse electricity", F["e_gh"], UE, "energy", "0.3 kW fans", a)
Fl("msb", "pack", "elec-pack", "Electricity to cold room and electric cart", "Cold room electricity", F["e_pack"], UE, "energy", "3.0 + 0.4", a)
Fl("msb", "compost", "elec-compost", "Electricity to composter drum", "Composter electricity", F["e_compost"], UE, "energy", "0.4 kW x 2,000 h", a)
for k, v, nm in (("cafe", kitchen_e, "Cafe kitchen heat"), ("ptp", e_ptp, "Potable plant heat"), ("wwt", e_mbr, "Reclamation plant heat"), ("rtank", e_reuse, "Booster pump heat"),
                 ("gh", F["e_gh"], "Greenhouse fan heat"), ("pack", F["e_pack"], "Cold room heat"), ("compost", F["e_compost"], "Composter drive heat"),
                 ("evc", E["ev"], "Energy leaving in vehicles"), ("slight", E["site_lighting"], "Site lighting light and heat")):
    X(k, f"heat-{k}", "outflow", "energy", f"{nm} released to surroundings (equal to electricity supplied)", nm, v, UE, "= electricity", c)
Fl("bldg", "hp", "heat-extracted", "Heat extracted from building zones by cooling", "Heat removed by cooling", E["cooling_th"], UE, "energy", "53 kWh/m2/yr", a)
Fl("hp", "bldg", "heat-delivered", "Space heating delivered to building zones", "Space heating delivered", E["heating_th"], UE, "energy", "11.8 kWh/m2/yr", a)
X("hp", "hp-ambient-in", "inflow", "energy", "Ambient heat absorbed in heating mode", "Ambient heat to heat pump", E["heating_th"] - heat_e, UE, "heating - electricity", c)
X("hp", "hp-reject", "outflow", "energy", "Heat rejected to outdoor air in cooling mode", "Heat rejected by cooling", E["cooling_th"] + cool_e, UE, "cooling + electricity", c)
X("dhw", "dhw-ambient-in", "inflow", "energy", "Ambient heat absorbed by heat pump water heater", "Ambient heat to water heater", E["dhw_th"] - dhw_e, UE, "DHW heat - electricity", c)
Fl("dhw", "bldg", "dhw-heat", "Domestic hot water heat delivered", "Hot water heat delivered", E["dhw_th"], UE, "energy", "7.1 kWh/m2/yr", a)
X("bldg", "gains", "inflow", "energy", "Net solar, occupant and outdoor-air heat gains to building zones", "Solar and occupant heat gains", gains, UE, "Closure of zone heat balance; not simulated", cl)
X("bldg", "env-loss", "outflow", "energy", "Envelope and ventilation heat loss plus hot-water drain heat", "Envelope and drain heat loss", env_loss, UE, "heating + DHW + 30 % of internal gains (assumed)", a)
# ---- water
ws = "daily simulation (synthetic rainfall)"
X("roof", "rain-roof", "inflow", "water", "Rain falling on building roof", "Rain on roof", roof_rain, UW, "1,200 mm x 1,150 m2", c)
X("roof", "roof-evap", "outflow", "water", "Roof wetting and evaporation loss", "Roof evaporation loss", roof_rain * (1 - W["roof_runoff"]), UW, "12 %", a)
Fl("roof", "cistern", "roof-cistern", "Roof runoff delivered to cistern", "Roof runoff to cistern", typ["roof_to_c"], UW, "water", "runoff less first flush", ws)
Fl("roof", "rg", "roof-firstflush", "First-flush roof runoff to rain gardens", "Roof first flush", typ["ff_roof"], UW, "water", "5 %", a)
X("pvcan", "rain-canopy", "inflow", "water", "Rain falling on PV canopy", "Rain on canopy", can_rain, UW, "1,200 mm x 400 m2", c)
X("pvcan", "canopy-evap", "outflow", "water", "Canopy wetting and evaporation loss", "Canopy evaporation loss", can_rain * (1 - W["canopy_runoff"]), UW, "10 %", a)
Fl("pvcan", "cistern", "canopy-cistern", "Canopy runoff delivered to cistern", "Canopy runoff to cistern", typ["can_to_c"], UW, "water", "runoff less first flush", ws)
Fl("pvcan", "rg", "canopy-firstflush", "First-flush canopy runoff to rain gardens", "Canopy first flush", typ["ff_can"], UW, "water", "5 %", a)
Fl("cistern", "rg", "cistern-overflow", "Cistern overflow to rain gardens", "Cistern overflow", typ["overflow"], UW, "water", "inflow when full", ws)
Fl("cistern", "ptp", "cistern-ptp", "Raw rainwater to potable treatment", "Raw rainwater to treatment", raw, UW, "water", "potable / (1 - 4 %)", ws)
Fl("cistern", "beds", "cistern-beds", "Filtered rainwater for drip irrigation of leaf and root crops", "Rainwater bed irrigation", typ["irrigation"], UW, "water", "50 % of bed irrigation", ws)
Fl("ptp", "bldg", "potable-bldg", "Potable water to building fixtures and cleaning", "Potable water, building", pot_bldg, UW, "water", "8 L/person/day + 50 m3", a)
Fl("ptp", "cafe", "potable-cafe", "Potable water to cafe kitchen", "Potable water, cafe", kitchen_w, UW, "water", "5 L per meal", a)
Fl("ptp", "pack", "potable-pack", "Potable water for produce washing", "Produce wash water", w_wash, UW, "water", "3 L per kg harvested", a)
Fl("ptp", "wwt", "backwash", "Filter backwash", "Filter backwash", backwash, UW, "water", "4 % of raw water", a)
Fl("rtank", "bldg", "flush", "Reclaimed water for WC and urinal flushing", "Flushing water", flush, UW, "water", "11 L/person/day", a)
X("bldg", "consumed-bldg", "outflow", "water", "Water drunk, evaporated or carried out of building", "Water consumed, building", cons_bldg, UW, "10 % of potable", a)
Fl("bldg", "wwt", "ww-bldg", "Greywater and blackwater from building", "Building wastewater", ww_bldg, UW, "water", "potable - consumed + flushing", c)
X("cafe", "consumed-cafe", "outflow", "water", "Water leaving in food and as steam from kitchen", "Water consumed, cafe", cons_cafe, UW, "10 %", a)
Fl("cafe", "wwt", "ww-cafe", "Kitchen wastewater via grease trap", "Kitchen wastewater", ww_cafe, UW, "water", "90 % of kitchen water", c)
Fl("pack", "wwt", "ww-pack", "Produce wash water to reclamation", "Wash wastewater", w_wash, UW, "water", "= wash water", c)
Fl("wwt", "rtank", "reclaimed", "Reclaimed water (unrestricted non-potable reuse quality)", "Reclaimed water", reclaimed, UW, "water", "90 % recovery", a)
Fl("wwt", "biosolids", "sludge", "Waste sludge hauled off site", "Hauled sludge", sludge, UW, "water", "2 %", a)
X("wwt", "wetland-et", "outflow", "water", "Evapotranspiration from polishing wetland", "Wetland evapotranspiration", wet_et, UW, "8 %", a)
X("hp", "vapour", "inflow", "water", "Water vapour condensed from outdoor air on cooling coils", "Condensed air moisture", condensate, UW, "180 MWh x 30 % latent / 0.6806 kWh/kg", c)
Fl("hp", "gh", "condensate-gh", "Cooling-coil condensate for greenhouse irrigation", "Condensate to greenhouse", cond_gh, UW, "water", "= greenhouse irrigation demand", c)
Fl("hp", "rtank", "condensate-rtank", "Remaining condensate to reclaimed-water tank", "Condensate to reuse tank", cond_rt, UW, "water", "remainder", c)
Fl("rtank", "beds", "recl-beds", "Reclaimed water, subsurface drip, fruiting and trellised crops", "Reclaimed bed irrigation", w_bed_recl, UW, "water", "50 % of bed irrigation", a)
Fl("rtank", "orchard", "recl-orchard", "Reclaimed water, subsurface drip, food forest", "Food-forest irrigation", w_or, UW, "water", "100 mm on 300 m2", a)
Fl("rtank", "land", "recl-land", "Reclaimed water for establishment and dry-spell irrigation of habitat planting", "Landscape irrigation", W["landscape_irrigation_m3"], UW, "water", "allowance", a)
Fl("rtank", "rg", "recl-surplus", "Surplus reclaimed water to rain gardens for infiltration", "Surplus reclaimed water", recl_surplus, UW, "water", "tank balance", c)
X("beds", "et-beds", "outflow", "water", "Irrigation water transpired, evaporated or held in crops (market garden)", "Bed evapotranspiration", w_bed, UW, "= irrigation", a)
X("gh", "et-gh", "outflow", "water", "Irrigation water transpired, evaporated or held in crops (greenhouse)", "Greenhouse evapotranspiration", w_gh, UW, "= irrigation", a)
X("orchard", "et-orchard", "outflow", "water", "Irrigation water transpired by food forest", "Food-forest transpiration", w_or, UW, "= irrigation", a)
X("land", "rain-land", "inflow", "water", "Rain falling on landscape, food plots and paving", "Rain on ground surfaces", land_rain, UW, f"1,200 mm x {ground_m2:,.0f} m2", c)
X("land", "land-et", "outflow", "water", "Evapotranspiration of rain and landscape irrigation", "Ground evapotranspiration", land_et, UW, "45 % of rain + irrigation", a)
X("land", "land-infil", "outflow", "water", "Infiltration below root zone", "Ground infiltration", land_inf, UW, "40 % of rain", a)
Fl("land", "rg", "land-runoff", "Surface runoff to rain gardens", "Ground runoff", land_run, UW, "water", "15 % of rain", a)
X("rg", "rain-rg", "inflow", "water", "Rain falling on rain gardens", "Rain on rain gardens", rg_rain, UW, "1,200 mm x 300 m2", c)
X("rg", "rg-infil", "outflow", "water", "Infiltration from rain gardens to groundwater", "Rain-garden infiltration", rg_inf, UW, "88 %", a)
X("rg", "rg-et", "outflow", "water", "Evapotranspiration from rain gardens", "Rain-garden evapotranspiration", rg_et, UW, "6 %", a)
Fl("rg", "storm", "storm-overflow", "Rain-garden overflow to municipal storm sewer", "Storm overflow", rg_over, UW, "water", "6 %", a)
Fl("main", "ftank", "fire-makeup", "Municipal water for fire-system testing and top-up", "Fire-system top-up", W["fire_test_m3"], UW, "water", "quarterly tests", a)
Fl("ftank", "rg", "fire-test", "Fire-system test discharge", "Fire test discharge", W["fire_test_m3"], UW, "water", "= top-up", a)
# ---- food
for key, hv, rs, cp, nm, grow in (("beds", h_bed, r_bed, c_bed, "market garden", 0.0), ("gh", h_gh, r_gh, c_gh, "greenhouse", 0.0), ("orchard", h_or, r_or, c_or, "food forest", F["orchard_wood_growth"])):
    X(key, f"{key}-growth", "inflow", "food", f"Biomass built from air, water and sunlight in {nm} (fresh mass)", "Plant growth", hv + rs + grow, UF, "Closure: harvest + residues + growth", cl)
    Fl(key, "pack", f"{key}-harvest", f"Fresh produce harvested from {nm}", "Harvested produce", hv, UF, "food", "bed area x yield", a)
    Fl(key, "compost", f"{key}-residue", f"Crop residues and prunings from {nm}", "Crop residues", rs, UF, "food", "area x residue rate", a)
    Fl("compost", key, f"compost-{key}", f"Finished compost applied to {nm}", "Compost applied", cp, UF, "food", "allocation", c)
    X(key, f"{key}-mineral", "outflow", "food", f"Compost decomposed in {nm} soil", "Compost decomposition", cp * (1 - F["compost_retained"]), UF, "80 % of compost applied", a)
Fl("pack", "cafe", "produce-cafe", "Site produce delivered to cafe", "Site produce to cafe", to_cafe, UF, "food", "monthly min of harvest and demand", c)
Fl("pack", "pantry", "produce-pantry", "Summer surplus produce to campus food pantry", "Surplus produce", to_pantry, UF, "food", "July surplus", c)
Fl("pack", "compost", "cull", "Culled and trimmed produce", "Culls and trimmings", cull, UF, "food", "10 % of harvest", a)
Fl("farms", "cafe", "food-imported", "Food purchased from regional farms and food hub", "Purchased regional food", imported, UF, "food", "demand - site produce", c)
Fl("cafe", "compost", "scraps", "Kitchen scraps and plate waste", "Food scraps", scraps, UF, "food", "15 % of food handled", a)
X("cafe", "eaten", "outflow", "food", "Food eaten by building occupants", "Food eaten", eaten, UF, "food handled - scraps", c)
Fl("grounds", "compost", "bulking", "Leaves and wood chips as bulking agent", "Leaves and wood chips", F["bulking_t"], UF, "food", "about 11 % of input", a)
X("compost", "compost-loss", "outflow", "food", "Water vapour and carbon dioxide released during composting", "Composting mass loss", comp_in - compost, UF, "60 % of input", a)
# ---- materials, carbon
sup_a13, sup_a4 = defaultdict(float), defaultdict(float)
for k, v in CATS.items():
    Fl(v["sup"], "yard", f"deliv-{k}", f"Delivered: {v['label']}", f"Delivered {k}", v["delivered"], UM, "materials", f"incorporated / (1 - {v['waste']:.0%})", a)
    if v["bldg"]:
        Fl("yard", "bldg", f"inc-bldg-{k}", f"Incorporated in building: {v['label']}", f"Installed {k}", v["bldg"], UM, "materials", "early-design take-off", a)
    if v["sitew"]:
        Fl("yard", "sitew", f"inc-sitew-{k}", f"Incorporated in site works: {v['label']}", f"Installed {k} (site)", v["sitew"], UM, "materials", "early-design take-off", a)
    sup_a13[v["sup"]] += v["a13"]
    sup_a4[v["sup"]] += v["a4"]
Fl("products", "yard", "deliv-packaging", "Delivered packaging", "Delivered packaging", pack_t, UM, "materials", "3.5 kg/m2 GFA", a)
sup_a4["products"] += pack_a4
for d, val in waste_to.items():
    if d == "sitew":
        Fl("yard", "sitew", "waste-reuse-sitew", "Timber offcuts reused for raised beds and benches", "Offcuts reused on site", val, UM, "materials", "50 % of timber offcuts", a)
    else:
        Fl("yard", d, f"waste-{d}", f"Sorted construction waste to {D.twins[d]['display']}", f"Waste to {d}", val, UM, "materials", "category waste x routing", c)
Fl("bldg", "sitew", "soil", "Excavated soil moved to berms and garden beds", "Excavated soil reused", M["excavated_soil_t"], UM, "materials", "balanced cut and fill", a)
for s_ in sup_a13:
    Fl(s_, "yard", f"c-a13-{s_}", "Product-stage emissions attributed to delivered materials (A1-A3)", "Product-stage carbon", sup_a13[s_], UC, "embodied-carbon", "mass x factor", c)
    Fl(s_, "yard", f"c-a4-{s_}", "Transport-to-site emissions attributed (A4)", "Transport carbon", sup_a4[s_], UC, "embodied-carbon", "mass x km x 0.11 kg/tkm", c)
X("yard", "c-a5", "inflow", "embodied-carbon", "Construction-process emissions attributed (A5)", "Construction-process carbon", a5, UC, "51 MWh x 0.40 + waste x 0.02", c)
Fl("yard", "bldg", "c-bldg", "Embodied carbon attributed to the building (A1-A5)", "Carbon attributed, building", c_bldg, UC, "embodied-carbon", "by incorporated share", c)
Fl("yard", "sitew", "c-sitew", "Embodied carbon attributed to site works (A1-A5)", "Carbon attributed, site works", c_sitew, UC, "embodied-carbon", "remainder", c)
for o in ("biochar", "forest"):
    f = M["offset_split"][o]
    Fl("bldg", o, f"off-bldg-{o}", f"Building carbon liability neutralised by retired removal credits ({o})", "Offset, building", c_bldg * f, UC, "embodied-carbon", f"{f:.0%}", c)
    Fl("sitew", o, f"off-sitew-{o}", f"Site-works carbon liability neutralised by retired removal credits ({o})", "Offset, site works", c_sitew * f, UC, "embodied-carbon", f"{f:.0%}", c)
Fl("timber", "yard", "bio-deliv", "Biogenic carbon dioxide stored in delivered timber", "Stored carbon delivered", bio_del, UB, "biogenic-carbon", "mass x 1.61", c)
Fl("yard", "bldg", "bio-bldg", "Biogenic carbon dioxide stored in building timber", "Stored carbon to building", bio_bldg, UB, "biogenic-carbon", "mass x 1.61", c)
Fl("yard", "sitew", "bio-sitew", "Biogenic carbon dioxide stored in site timber and reused offcuts", "Stored carbon to site works", bio_sitew, UB, "biogenic-carbon", "mass x 1.61", c)
Fl("yard", "mrf", "bio-mrf", "Biogenic carbon dioxide in offcuts to board mill", "Stored carbon to recovery", bio_w["mrf"], UB, "biogenic-carbon", "mass x 1.61", c)
Fl("yard", "landfill", "bio-landfill", "Biogenic carbon dioxide in offcuts to landfill", "Stored carbon to landfill", bio_w["landfill"], UB, "biogenic-carbon", "mass x 1.61", c)
Fl("grid", "yard", "site-elec", "Electricity for the all-electric construction site", "Site electricity", site_mwh, UX, "construction-energy", "15 kWh/m2 GFA", a)
X("yard", "site-heat", "outflow", "construction-energy", "Heat dissipated by site plant and cabins", "Site plant heat", site_mwh, UX, "= electricity", c)

Un = D.unresolve
Un("bldg-thermal-mass", "bldg", "stock", "energy", "Heat stored in building thermal mass", "MWh", "No dynamic thermal simulation.", "Zone heat balance closes through a closure term")
Un("kitchen-heat-gain", "bldg", "inflow", "energy", "Extra cooling load from cafe kitchen heat and moisture", "MWh/year", "Not estimated; kitchen exhaust assumed to remove it.", "Cooling load may be understated")
Un("soil-moisture", "land", "stock", "water", "Soil moisture in root zone", "m3", "No soil-water model.", "Ground balance uses assumed fractions")
Un("fire-event", "ftank", "inflow", "water", "Municipal water used in an actual fire", "m3/year", "Event-dependent; zero in a typical year.", "none in typical year")
Un("nutrients", "beds", "inflow", "food", "Nitrogen, phosphorus, potassium budget of growing areas", "kg/year", "No nutrient budget modelled.", "Soil-fertility check is qualitative")
Un("b-c-modules", "bldg", "inflow", "embodied-carbon", "Life-cycle emissions after completion (modules B and C), incl. PV, battery and membrane replacement", "tCO2e", "Outside the modelled period.", "Whole-life carbon not assessed")
Un("operational-waste", "bldg", "outflow", "materials", "Operational solid waste other than food scraps (paper, packaging, e-waste)", "t/year", "Not estimated.", "Materials system covers construction only")
D.limitation("One boundary period must cover a construction phase and an operating year; which sub-period each stock and flow belongs to is carried in the unit string and in ledger.json timing fields.")
D.limitation("A twin has one 'system' property, but shared assets (PV canopy, heat pump plant, cafe, building) carry flows of several systems; the property holds the primary system only.")
D.limitation("Embodied carbon is an attribute of material flows, exported as flows and zero-balance accounting stocks of the supporting system 'embodied-carbon'.")
D.limitation("Capacity, timing and evidence class are not fields of the stock or flow records; they are kept in ledger.json.")

# =================================================================== KPIs, cross-system table, comparison
land_food = LAND["market_garden"] + LAND["greenhouse"] + LAND["food_forest"] + LAND["compost_and_pack_yard"]
kp = dict(
    energy=dict(pv_MWh=pv, kWp=kwp_tot, site_use_MWh=site_use, ratio_year1=ratio, ratio_year25=ratio25, ratio_low_sun=ratio_low, ratio_low_sun_year25=ratio_low25,
                target=1.05, self_sufficiency=self_suff, grid_import_MWh=imp, grid_export_MWh=exp, building_EUI_kWh_m2=(direct_e + cool_e + heat_e + dhw_e) * 1000 / GFA,
                site_EUI_incl_all_loads_kWh_m2=site_use * 1000 / GFA),
    water=dict(demand_m3=water_demand, potable_m3=potable, municipal_non_fire_m3=0.0, municipal_fire_m3=W["fire_test_m3"], cistern_m3=W["cistern_m3"],
               reliability_30yr=w_reliab, years_with_potable_shortfall=sum(1 for e in ens if e["deficit_days"]), dry_year_potable_deficit_m3=dry["deficit"],
               dry_year_irrigation_shortfall_m3=dry["irr_deficit"], dry_year_deficit_with_150m3_cistern=dry150["deficit"] + dry150["irr_deficit"],
               no_rain_days_from_80pct=no_rain_days, no_rain_days_from_80pct_with_150m3=no_rain_days_150, rain_retained=retention, reclaimed_surplus_m3=recl_surplus, typical_min_level_m3=float(typ["levels"].min()),
               dry_min_level_m3=float(dry["levels"].min())),
    food=dict(food_land_m2=land_food, food_land_share=land_food / SITE, harvest_t=harvest, to_cafe_t=to_cafe, share_of_cafe_produce=to_cafe / produce_demand,
              share_of_cafe_food=to_cafe / food_total, compost_t=compost, organics_to_landfill_t=0.0, meals=meals),
    materials=dict(waste_t=waste_total, landfill_t=landfill, diversion=diversion, target=0.92, carbon_tCO2e=carbon, intensity_kg_m2=carbon * 1000 / GFA,
                   reduction_vs_baseline=1 - carbon / (M["baseline_kg_m2"] * GFA / 1000), offsets_tCO2e=carbon, biogenic_tCO2_not_counted=bio_bldg + bio_sitew,
                   incorporated_t=inc_bldg + inc_sitew),
    integration=dict(net_export_MWh=net_export, avoided_grid_emissions_tCO2e_per_year_not_counted_as_offset=avoided,
                     years_for_net_export_to_match_embodied_carbon_at_constant_grid_factor=carbon / avoided,
                     electricity_for_water_MWh=e_water, electricity_for_food_and_cafe_MWh=food_e + kitchen_e, water_for_food_and_cafe_m3=w_bed + w_gh + w_or + w_wash + kitchen_w,
                     condensate_to_food_m3=cond_gh, land_budget_m2=LAND))
cross = [["Energy → water", "Electricity to treatment and pumping", f"{e_water:.1f} MWh/yr"],
         ["Energy → food", "Electricity to café kitchen, cold room, greenhouse, composter", f"{food_e + kitchen_e:.1f} MWh/yr"],
         ["Energy → water → food", "Cooling-coil condensate to greenhouse irrigation", f"{cond_gh:.0f} m³/yr"],
         ["Water → food", "Rainwater to beds, potable water to kitchen and wash station", f"{typ['irrigation'] + kitchen_w + w_wash:.0f} m³/yr"],
         ["Water → food", "Reclaimed water to beds (subsurface) and food forest", f"{w_bed_recl + w_or:.0f} m³/yr"],
         ["Food → water", "Kitchen and wash wastewater to reclamation", f"{ww_cafe + w_wash:.0f} m³/yr"],
         ["Materials → food", "Timber offcuts and excavated soil into raised beds and berms", f"{waste_to['sitew']:.1f} t + {M['excavated_soil_t']:.0f} t"],
         ["Energy ↔ water (shared asset)", "PV canopy doubles as rain catchment for the cistern", f"{typ['can_to_c']:.0f} m³/yr, {pvg['pvcan']:.0f} MWh/yr"],
         ["Energy → materials", f"Extra PV for integrated loads raises embodied carbon", f"{kwp_tot:.0f} kWp, {CATS['pv']['a13']:.0f} tCO₂e"],
         ["Energy → carbon (not counted)", "Net export avoids grid emissions; kept out of the offset account", f"{net_export:.0f} MWh/yr ≈ {avoided:.0f} tCO₂e/yr"]]


def single(folder):
    try:
        return json.load(open(os.path.join(HERE, "..", folder, "calculations.json")))
    except Exception:
        return None


se, sw, sf, sm = single("energy"), single("water"), single("food"), single("materials")
cmp_rows = [["Quantity", "Single-system design", "Integrated design", "Why it changed"]]
if se and sw and sf and sm:
    cmp_rows += [
        ["Site energy use, MWh/yr", f"{se['annual']['site_energy_use_MWh']:.1f}", f"{site_use:.1f}", "Café kitchen, water plant and food loads added"],
        ["PV, m² modules / kWp / MWh", f"1,000 / {se['annual']['kWp_roof'] + se['annual']['kWp_canopy']:.0f} / {se['annual']['pv_total_MWh']:.0f}", f"1,270 / {kwp_tot:.0f} / {pv:.0f}", "Canopy filled to 360 m²; façade louvres and shed roof added"],
        ["Generation ÷ use, year 1", f"{100 * se['kpis']['generation_to_use_ratio_year1']:.0f} %", f"{100 * ratio:.0f} %", "More load, more PV"],
        ["Water demand, m³/yr", f"{sw['kpis']['demand_m3']:.0f}", f"{water_demand:.0f}", "Kitchen, produce washing and food irrigation added"],
        ["Raw rainwater drawn from cistern, m³/yr", f"{sw['typical_year']['to_potable_plant']:.0f}", f"{raw + typ['irrigation']:.0f}", "Kitchen potable water and bed irrigation"],
        ["Cistern size / catchment", "150 m³ / roof", "200 m³ / roof + canopy", "Keeps 45 no-rain days of potable supply at the larger draw"],
        ["Condensate use", "to reclaimed tank", "greenhouse first, rest to tank", "Clean water for crops under cover"],
        ["Bed irrigation source", "all rainwater", "half rainwater, half reclaimed (subsurface)", "Relieves the cistern in dry years"],
        ["Embodied carbon A1–A5, tCO₂e", f"{sm['kpis']['embodied_carbon_tCO2e']:.0f}", f"{carbon:.0f}", "More PV, larger cistern, food infrastructure"],
        ["Offsets retired, tCO₂e", f"{sm['kpis']['offsets_retired_tCO2e']:.0f}", f"{carbon:.0f}", "Follows embodied carbon"],
        ["Waste diversion", f"{100 * sm['kpis']['diversion_rate']:.1f} %", f"{100 * diversion:.1f} %", "Small added product waste"],
        ["Site produce to café, t/yr", f"{sf['kpis']['to_cafe_t']:.2f}", f"{to_cafe:.2f}", "Unchanged"]]
calc = dict(kpis=kp, assumptions=dict(food=F, water=W, energy=E, materials=M),
            materials_categories={k: dict(v) for k, v in CATS.items()}, waste_by_destination=dict(waste_to),
            water_ensemble=ens, monthly=dict(months=MN, generation_MWh=gen_m.round(3).tolist(), load_MWh=load_m.round(3).tolist()),
            cross_system_exchanges=cross, single_vs_integrated=cmp_rows)
g, led, checks = D.export(HERE, os.path.join(HERE, "model.json"), {"kpis": kp, "crossSystemExchanges": cross})
json.dump(calc, open(os.path.join(HERE, "calculations.json"), "w"), indent=2)

# =================================================================== FIGURES
D.diagram(os.path.join(HERE, "figures", "energy-flows.png"), "energy", "Energy flows",
          layers=dict(pvroof=0, pvfac=0, pvcan=0, pvshed=0, grid=0, msb=1, batt=2, dhw=2, hp=3, bldg=4, cafe=2, ptp=2, wwt=3, rtank=3, gh=4, pack=4, compost=3, evc=2, slight=4))
D.diagram(os.path.join(HERE, "figures", "water-flows.png"), "water", "Water flows",
          layers=dict(roof=0, pvcan=0, hp=0, main=0, cistern=1, ftank=1, ptp=2, bldg=3, cafe=3, pack=3, wwt=4, rtank=5, biosolids=5, beds=6, gh=6, orchard=6, land=6, rg=7, storm=8))
D.diagram(os.path.join(HERE, "figures", "food-flows.png"), "food", "Food and organic-matter flows (wet mass)",
          layers=dict(farms=0, grounds=0, beds=1, gh=1, orchard=1, pack=2, cafe=3, pantry=3, compost=4), figsize=(12, 5.5))
D.diagram(os.path.join(HERE, "figures", "material-flows.png"), "materials", "Material flows",
          layers=dict(readymix=0, timber=0, salvage=0, recycler=0, steel=0, products=0, yard=1, bldg=2, sitew=3, mrf=3, landfill=3), figsize=(12, 5.5))
fig, ax = plt.subplots(1, 3, figsize=(12, 3.5))
x = np.arange(12)
ax[0].bar(x - 0.2, gen_m, 0.4, color="#e69f00", label="PV generation")
ax[0].bar(x + 0.2, load_m, 0.4, color="#0072b2", label="site energy use")
ax[0].set_xticks(x); ax[0].set_xticklabels(MN, fontsize=6); ax[0].set_ylabel("MWh per month"); ax[0].legend(fontsize=6.5); ax[0].set_title("Energy, month by month", fontsize=9)
ax[1].plot(typ["levels"], color="#0072b2", label="typical year"); ax[1].plot(dry["levels"], color="#d55e00", label="dry year (70 % rain)")
ax[1].axhline(W["cistern_m3"], color="grey", ls=":", lw=0.8); ax[1].set_xlabel("day of year"); ax[1].set_ylabel("cistern level, m³"); ax[1].legend(fontsize=6.5)
ax[1].set_title("200 m³ cistern, daily simulation", fontsize=9)
names = ["Building", "PV canopy court", "Paths, plaza", "Rain gardens", "Wetland", "Market garden", "Greenhouse", "Food forest", "Compost/pack yard", "Habitat landscape"]
cols = ["#999999", "#bbbbbb", "#dddddd", "#56b4e9", "#0072b2", "#009e73", "#66c2a5", "#117733", "#b2df8a", "#e5d8a0"]
ax[2].pie(list(LAND.values()), labels=[f"{n}\n{v:,.0f}" for n, v in zip(names, LAND.values())], colors=cols, textprops=dict(fontsize=5.5), startangle=90)
ax[2].set_title("Land budget, m² (total 5,000)", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figures", "integrated-checks.png"), dpi=170); plt.close(fig)

# =================================================================== REPORT
pc = lambda v: f"{100 * v:.1f} %"
f0 = lambda v: f"{v:,.0f}"
ok = lambda b: "pass (modelled)" if b else "FAIL"
allok = all(ch["passed"] for ch in checks)
nshort = kp["water"]["years_with_potable_shortfall"]
items = [
    ("h1", "1. Goals and KPIs"),
    ("p", "This design integrates the four single-system designs for the 3,400 m² campus building and its 0.5 ha site into one model. The four briefs' targets are kept: "
          "on-site generation ≥ 105 % of site energy use; 100 % of water demand without municipal water except for fire suppression; land set aside for growing food; "
          "≥ 92 % of construction waste kept out of landfill, embodied carbon as low as possible and the rest offset. Integration adds one more requirement: each target must hold "
          "with the other systems' loads included, and no resource or benefit may be counted twice."),
    ("p", "<b>Boundary and period.</b> The site property line. One 30-month period: the 18-month construction phase (materials and carbon) and the first full operating year "
          "(energy, water, food). Flow units state which sub-period applies."),
    ("table", [["KPI", "Target", "Integrated result", "Status"],
               ["Energy: generation ÷ site use, year 1", "≥ 105 %", f"{pc(ratio)} ({f0(pv)} / {f0(site_use)} MWh)", ok(ratio >= 1.05)],
               ["Energy: same at year 25 / low-sun year / both", "≥ 105 %", f"{pc(ratio25)} / {pc(ratio_low)} / {pc(ratio_low25)}", ok(ratio_low25 >= 1.05) if ratio_low25 >= 1.05 else "year-25 low-sun case FAILS" if ratio25 >= 1.05 and ratio_low >= 1.05 else "FAIL"],
               ["Water: municipal water to non-fire uses", "0 m³", f"0 m³ of {f0(water_demand)} m³ demand", "pass (modelled)"],
               ["Water: occupied days with full potable supply, 30 synthetic years", "≥ 99 %", f"{pc(w_reliab)} ({nshort} years with shortfall)", ok(w_reliab >= 0.99)],
               ["Water: dry-year (70 % rain) potable / irrigation shortfall", "0 m³", f"{dry['deficit']:.1f} / {dry['irr_deficit']:.1f} m³", ok(dry["deficit"] + dry["irr_deficit"] < 1e-6)],
               ["Water: potable supply through a no-rain period, from 80 % full", "≥ 45 days", f"{no_rain_days:.0f} calendar days", ok(no_rain_days >= 45)],
               ["Water: municipal water, fire system only", "report", f"{W['fire_test_m3']:.0f} m³/yr", "allowed exception"],
               ["Food: site area set aside", "≥ 20 % (set by design)", f"{f0(land_food)} m² = {pc(land_food / SITE)}", "pass"],
               ["Food: café vegetables and fruit from site", "≥ 30 % (set by design)", pc(to_cafe / produce_demand), "pass at assumed yields"],
               ["Food: scraps and residues composted on site", "100 %", "100 %", "pass (modelled)"],
               ["Materials: construction waste diverted", "≥ 92 %", f"{pc(diversion)} ({landfill:.1f} of {waste_total:.1f} t landfilled)", ok(diversion >= 0.92)],
               ["Materials: embodied carbon A1–A5", "as low as possible", f"{f0(carbon)} tCO₂e = {f0(carbon * 1000 / GFA)} kgCO₂e/m²", f"{pc(1 - carbon / (M['baseline_kg_m2'] * GFA / 1000))} below assumed baseline"],
               ["Materials: residual offset", "100 %", f"{f0(carbon)} tCO₂e of removals retired", "pass by design; not procured"],
               ["Integration: land budget", "= 5,000 m²", f"{f0(sum(LAND.values()))} m²", "pass"],
               ["Integration: no double counting", "none", "see section 4", "checked"]], [4.6, 1.8, 3.4, 2.6]),
    ("h1", "2. Integrated design"),
    ("p", f"<b>One building, shared assets.</b> The roof carries {E['arrays']['pvroof']['m2']:.0f} m² of PV and is the main rain catchment. South-façade PV louvres shade the glazing and generate. "
          f"The 400 m² parking canopy carries PV, shelters EV charging and now also feeds the cistern. The heat-pump plant conditions the building and its cooling coils yield "
          f"{f0(condensate)} m³ of clean condensate a year, used first in the greenhouse. The café is the meeting point of all four systems: it takes electricity, potable water, "
          f"site produce and regional food, and returns wastewater to the reclamation plant and scraps to the composter."),
    ("p", f"<b>Energy.</b> With café kitchen ({kitchen_e:.1f} MWh), water plant ({e_water:.1f} MWh) and food loads ({food_e:.1f} MWh) the site uses {f0(site_use)} MWh/yr. "
          f"PV rises to {kwp_tot:.0f} kWp on four surfaces and generates {f0(pv)} MWh/yr. The 200 kWh battery is unchanged; {f0(exp)} MWh is exported and {f0(imp)} MWh imported."),
    ("p", f"<b>Water.</b> Demand rises to {f0(water_demand)} m³/yr. Roof and canopy rain supplies potable uses ({f0(potable)} m³) and half the bed irrigation through a 200 m³ cistern. "
          f"All wastewater is reclaimed ({f0(reclaimed)} m³) for flushing, subsurface irrigation of fruiting crops and trees, and habitat planting; {f0(recl_surplus)} m³ of surplus infiltrates "
          f"through the rain gardens. The fire tank stays on the municipal main."),
    ("p", f"<b>Food.</b> {f0(land_food)} m² of market garden, greenhouse, food forest and compost yard produce {harvest:.1f} t/yr, of which {to_cafe:.2f} t reaches the café "
          f"({pc(to_cafe / produce_demand)} of its vegetables and fruit). {comp_in:.1f} t of scraps and residues become {compost:.1f} t of compost for the beds."),
    ("p", f"<b>Materials.</b> Mass-timber frame on low-carbon concrete, recycled aggregate and steel, reclaimed components: {f0(inc_bldg + inc_sitew)} t incorporated, "
          f"{waste_total:.0f} t of waste with {pc(diversion)} diverted. Timber offcuts become raised-bed frames and {f0(M['excavated_soil_t'])} t of excavated soil becomes berms and bed fill. "
          f"Embodied carbon is {f0(carbon)} tCO₂e, fully matched by retired removal credits (30 % biochar, 70 % reforestation)."),
    ("h2", "Exchanges between systems"),
    ("table", [["Link", "What moves", "Quantity"]] + cross, [2.4, 5.4, 2.6]),
    ("h2", "What changed from the single-system designs"),
    ("table", cmp_rows, [3.2, 2.3, 2.6, 3.4]),
    ("p", "The saved single-system folders are unchanged; the revisions above exist only in this integrated model."),
    ("img", os.path.join(HERE, "figures", "integrated-checks.png")),
    ("img", os.path.join(HERE, "figures", "energy-flows.png")),
    ("img", os.path.join(HERE, "figures", "water-flows.png")),
    ("img", os.path.join(HERE, "figures", "food-flows.png")),
    ("img", os.path.join(HERE, "figures", "material-flows.png")),
    ("h1", "3. Assumptions"),
    ("p", "All single-system assumptions carry over (irradiation 1,500 kWh/m²·yr, rainfall 1,200 mm/yr, 350 occupants on 220 days, yields, carbon factors). New for integration: "
          "café kitchen 0.8 kWh and 5 L of water per meal; façade PV at 65 % of horizontal irradiation; half of bed irrigation may use reclaimed water by subsurface drip on crops whose "
          "edible part does not touch the soil; greenhouse irrigation is met by condensate with a small buffer tank (their seasons overlap but were not matched day by day); "
          "PV embodied carbon 550 kgCO₂e/kWp and battery 75 kgCO₂e/kWh; grid factor 0.40 tCO₂e/MWh held constant."),
    ("h1", "4. Validation findings"),
    ("p", f"<b>Physical and mathematical balance.</b> Each on-site asset balances separately in every system it takes part in (energy, water, food mass, materials, carbon accounts), "
          f"and the boundary balances per system (Appendix E), all recomputed from the exported records. Unlike quantities are never added: a shared asset such as the café has one "
          f"balance line per system. Local structural checks of the export: {'all passed' if allok else 'SOME FAILED'}."),
    ("p", f"<b>Performance evidence.</b> Energy: synthetic hourly simulation with all integrated loads; the ratio is {pc(ratio)} in year 1 and {pc(ratio_low25)} in the worst case tested "
          f"(low-sun year at year 25). Water: daily simulation, {pc(w_reliab)} of occupied days fully supplied over 30 synthetic years; the dry year leaves the cistern at a minimum of "
          f"{dry['levels'].min():.0f} m³. The simulated dry year shows no shortfall with a 150 m³ cistern either; the increase to 200 m³ is set by the no-rain test "
          f"(potable supply from 80 % full lasts {no_rain_days:.0f} calendar days with 200 m³ against {no_rain_days_150:.0f} with 150 m³, target 45), which the synthetic rainfall "
          f"with its frequent wet days does not stress. "
          "Food yields and carbon factors remain unverified assumptions."),
    ("p", "<b>Double-counting checks.</b> (1) Condensate enters the water balance once, at the cooling coils, and is split between greenhouse and reclaimed tank. "
          "(2) Canopy rain goes to the cistern or to first flush, not also to the rain gardens as in the water-only design. (3) Net electricity export is not used as a carbon offset; "
          f"it would avoid about {f0(avoided)} tCO₂e/yr at today's assumed grid factor and is reported separately. (4) Carbon stored in timber is reported, not netted off. "
          "(5) Timber offcuts and excavated soil are material stocks of the site works and are not also counted as food-system inputs. "
          "(6) Bed irrigation is counted once, split between cistern and reclaimed tank."),
    ("p", "<b>Spatial and competing demands.</b> The land budget closes at 5,000 m². Food takes 1,200 m² that would otherwise be habitat planting; 990 m² of habitat remains. "
          "Roof area is shared by PV and rain capture without conflict, and the larger cistern stays under the plaza. Extra PV went onto surfaces that were already built (canopy, façade, shed) "
          "so that neither food land nor habitat was shaded or displaced."),
    ("p", f"<b>Trade-offs.</b> More PV protects the energy target but adds embodied carbon ({f0(CATS['pv']['a13'])} tCO₂e for PV and battery, among the three largest items) and offset cost. "
          "Using reclaimed water on food beds relieves the cistern in dry years but narrows crop choice on those beds and needs regulator approval. The café makes the food loop work "
          f"but is the largest added load: {kitchen_e:.0f} MWh and {f0(kitchen_w)} m³ a year. A larger battery would raise self-sufficiency above {pc(self_suff)} but was not added "
          "because of its embodied carbon. No cost model was run; operating the membrane plant, potable treatment and garden needs trained staff."),
    ("h1", "5. Unresolved issues"),
    ("p", "Not tested: weather-file energy simulation, shading, real rainfall records, treatment performance, crop yields, nutrient balance, supplier carbon data, costs, and regulatory approval "
          "for drinking treated rainwater and irrigating food crops with reclaimed water. Kitchen heat gains to the cooling load, operational solid waste and whole-life carbon after completion "
          "are recorded as unresolved in ledger.json. The graph was checked locally only; it has not been run through the official DTDL parser or imported into an Azure Digital Twins instance."),
]
build_report(os.path.join(HERE, "design-report.pdf"), "Campus building site (run 2) — Integrated design",
             "Environmental metabolism model · energy, water, food and materials · 3,400 m² building · 0.5 ha site · humid subtropical climate",
             items, D, led, checks)
print(json.dumps({k: v for k, v in kp.items() if k != "integration"}, indent=1)); print(kp["integration"])
print("twins", len(D.twins), "stocks", len(D.stocks), "flows", len(D.flows), "exch", len(D.exchs))
print("checks failed:", [ch for ch in checks if not ch["passed"]])
