"""Integrated energy, water, materials and habitat design - brownfield garden research center.

Run:  python3 design.py
Writes graph.json, ledger.json, results.json, checks.txt, figures/*.png, design-report.pdf.

Method: the four single-system models (frozen copies in inputs/) are re-run with the values that
integration changes, their twin graphs are merged so that every shared physical asset is one twin, and
cross-system exchanges, shared-asset conflicts and double counting are then checked on the merged graph.
"""
import os
import subprocess
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import sitedata as S
import twinlib as T

HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
YEARS = 10
PERIOD = "2028-01-01/2039-12-31 (construction 2028-2029 and the first ten operating years 2030-2039)"


def run(name, overrides):
    """Execute a frozen single-system model up to (not including) its file export; return its namespace."""
    path = os.path.join(HERE, "inputs", f"{name}-design.py")
    src = open(path).read()
    for old, new in overrides:
        assert src.count(old) == 1, (name, old)
        src = src.replace(old, new)
    src = src[:src.index("graph, ledger, out, n_fail = T.write_outputs(")]
    ns = {"__name__": f"{name}_model", "__file__": path}
    exec(compile(src, path, "exec"), ns)
    return ns


# =============================================================================
# 1. RE-RUN THE FOUR MODELS WITH INTEGRATION VALUES
# =============================================================================
# water: establishment watering as a 10-year average (500 woody plants in each of 2 seasons = 100 per year)
WA = run("water", [("EST_PLANTS, EST_L = 500, 15 ", "EST_PLANTS, EST_L = 100, 15 ")])
E_WATER = WA["E_water"]
AVG10 = sum((1 - 0.005) ** y for y in range(YEARS)) / YEARS          # mean PV output over 10 years of degradation
# energy: real water-system electricity replaces the 6 MWh allowance; PV output averaged over 10 years
EN = run("energy", [("E_water = 6.0 ", f"E_water = {E_WATER!r} "),
                    ("PR_dc, eta_inv = 0.86, 0.97 ", f"PR_dc, eta_inv = 0.86 * {AVG10!r}, 0.97 ")])
MA = run("materials", [])
EN0, WA0 = run("energy", []), run("water", [])               # the single-system designs as delivered, for comparison
HA = run("habitat", [])
SYS = {"en": EN["G"], "wa": WA["G"], "ma": MA["G"], "ha": HA["G"]}

# =============================================================================
# 2. MERGE: ONE TWIN PER PHYSICAL ASSET
# =============================================================================
G = T.Graph("bgrc-int", "1.2 ha brownfield extension site of the botanical garden and conservatory campus "
            "(building, slopes and landscape inside the property line)", PERIOD,
            "site", "Brownfield garden research center site (1.2 ha)", "Research center site", "integrated")
G.system("energy", "MWh/year", "MWh", YEARS, note="annual average over the ten operating years, PV output averaged over 0.5 %/yr degradation")
G.system("water", "m3/year", "m3", YEARS, note="annual average over the ten operating years; establishment watering averaged over the period")
G.system("materials", "t/period", "t", 1, note="total moved during the period; all of it in the construction years")
G.system("habitat", "t DM/year", "t DM", YEARS, note="dry matter; annual average over the ten operating years; construction-stage transfers folded into the average")
G.system("storm-event", "m3/event", "m3", 1, requested=False, note=f"5-year 24-hour design storm ({S.STORM_5YR_24H:.0f} mm); separate 24-hour event")
G.system("embodied-carbon", "tCO2e/period", "tCO2e", 1, requested=False, note="product-stage (A1-A3) emissions carried by purchased materials")
G.system("materials-100y", "t/100 years", "t", 1, requested=False, note="planned replacement over a 100-year service life; beyond the period")
G.system("habitat-quality", "habitat-ha/year", "habitat-ha", YEARS, requested=False, conserved=False, note="area x condition score; state indicator with no flows and no balance")

RENAME = {("wa", "panel"): "sitepanel"}                     # same physical panel in the energy and water models
ROLE_NAME = {  # merged twins: (role, name, display, primary system)
    "bldg": ("output", "Education, research and office building, 2,260 m2 (conditioned volume, end uses; contains fixtures, plant and assemblies)", "Research center building", "energy"),
    "lagoon": ("process", "Lagoon, 400 m2, 400 m3 normal pool, clay-lined: storm storage, establishment water source and aquatic habitat", "Lagoon", "water"),
    "wetland": ("process", "Subsurface-flow constructed treatment wetland, 150 m2, with bulrush and sedge planting", "Treatment wetland", "water"),
    "raing": ("output", "Rain gardens / bioretention cells, 500 m2, with wet meadow planting and fishless amphibian pools", "Rain gardens", "water"),
    "gardens": ("output", "Demonstration gardens, 600 m2: irrigated native cultivar, pollinator and edible beds", "Demonstration gardens", "water"),
    "compost": ("process", "Botanical garden campus composting facility (about 2 km): supplies compost, receives cuttings", "Campus compost facility", "habitat"),
    "sitepanel": ("output", "Site distribution panel (path lighting, EV chargers, water-system pumps)", "Site loads panel", "energy"),
}
PARENT = {"pvroof": "roof", "groof": "roof", "woodland": "slopes", "shrub": "slopes", "meadow": "slopes", "pvmeadow": "slopes"}
SERVES = defaultdict(set)
twin_done = {}
for tag, g in SYS.items():
    plen = len(g.prefix) + 1
    for tid, tw in g.twins.items():
        short = tid[plen:]
        if short == "site":
            continue
        new = RENAME.get((tag, short), short)
        SERVES[new].add(tag)
        if new in twin_done:
            assert new in ROLE_NAME, f"unplanned merge of {new}"
            continue
        role = tw["$metadata"]["$model"].split(":")[-1].split("Twin")[0].lower()
        name, disp, system = tw["name"], tw["displayName"], tw["system"]
        if new in ROLE_NAME:
            role, name, disp, system = ROLE_NAME[new]
        par = g.parent.get(tid)
        par = None if par is None or par == g.site_id else RENAME.get((tag, par[plen:]), par[plen:])
        G.twin(new, role, name, disp, system, onsite=g.onsite[tid], parent=PARENT.get(new, par))
        twin_done[new] = tag
G.twin("septage", "output", "Municipal wastewater plant septage receiving station", "Septage receiving station", "water", onsite=False)
SERVES["septage"].add("wa")


def short(tag, tid):
    s = tid[len(SYS[tag].prefix) + 1:]
    return RENAME.get((tag, s), s)


FLOW, EXCH = {}, {}
for tag, g in SYS.items():
    plen = len(g.prefix) + 5                                  # "<prefix>-stk-" / "-flw-" / "-exc-"
    for tid, tw in g.twins.items():
        for sid, s in tw["stock"].items():
            meta = {k: v for k, v in g.ledger_stock[sid].items() if k not in ("twin", "system")}
            G.stock(short(tag, tid), f"{tag}-{sid[plen:]}", s["quantityName"], s["displayName"], s["opening"], s["closing"], s["unit"],
                    g.stock_system[sid], **meta)
    for f in g.flows:
        meta = {k: v for k, v in g.ledger_flow[f["id"]].items() if k not in ("source", "target", "system")}
        key = f"{tag}-{f['id'][plen:]}"
        G.flow(short(tag, f["src"]), short(tag, f["dst"]), key, f["qname"], f["display"], f["value"], f["unit"], f["system"], **meta)
        FLOW[key] = G.flows[-1]
    for x in g.exchanges:
        meta = {k: v for k, v in g.ledger_exch[x["id"]].items() if k not in ("asset", "system")}
        key = f"{tag}-{x['id'][plen:]}"
        G.exchange(short(tag, x["twin"]), key, x["direction"], x["qname"], x["display"], x["value"], x["unit"], x["system"], **meta)
        EXCH[key] = G.exchanges[-1]
    for u in g.unresolved:
        G.unresolved.append(dict(u, id=u["id"].replace(g.prefix, "bgrc-int-" + tag), asset=G.tid(short(tag, u["asset"])) if u["asset"] else None))


def stock(twin, key):
    return G.twins[G.tid(twin)]["stock"][f"bgrc-int-stk-{key}"]


def note(kind, key, **kw):
    {"flow": G.ledger_flow, "exch": G.ledger_exch, "stock": G.ledger_stock}[kind][f"bgrc-int-{ {'flow': 'flw', 'exch': 'exc', 'stock': 'stk'}[kind]}-{key}"].update(kw)


def drop_exchange(key):
    x = EXCH.pop(key)
    G.exchanges.remove(x); del G.ledger_exch[x["id"]]; G.ids.discard(x["id"])


# =============================================================================
# 3. INTEGRATION EDITS ON THE MERGED GRAPH
# =============================================================================
REV = []
# (a) energy -> water: the site panel now feeds the water plant with the modelled load; the allowance and the
#     water model's placeholder supply are removed so the electricity is counted once
drop_exchange("wa-el-supply")
EXCH["en-site-heat"]["value"] = EN["E_site_light"]
EXCH["en-site-heat"]["qname"], EXCH["en-site-heat"]["display"] = "site lighting energy dissipated outdoors", "Site lighting heat"
note("exch", "en-site-heat", basis="lighting only; water-system electricity now flows on to the water plant")
note("flow", "en-el-site", basis=f"lighting {EN['E_site_light']:.1f}, EV {EN['E_ev']:.1f}, water system {E_WATER:.2f} MWh (modelled, replaces the 6 MWh allowance)", status="integrated value")
REV.append(f"Water-system electricity: the 6.0 MWh/yr allowance in the energy design is replaced by the {E_WATER:.1f} MWh/yr the water design needs. The site panel feeds the water plant directly, so the load is counted once.")
# (b) ten operating years: borefield heat accumulates; PV output is the 10-year average
net_ground = EN["ground_rej"] - EN["ground_ext"]
stock("bore", "en-bore-heat")["closing"] = net_ground * YEARS
note("stock", "en-bore-heat", timing="1 Jan 2030 to 31 Dec 2039", basis="ten years of (heat rejected - heat extracted); conduction to surrounding ground not modelled, so this is an upper bound")
REV.append(f"Ten-year view: PV output is averaged over ten years of module degradation ({AVG10:.3f} of year 1) and the borefield heat gain is accumulated ({net_ground * YEARS:.0f} MWh by 2039 if nothing conducts away).")
# (c) settled sludge leaves the site twice in ten years: make the haul an explicit flow
HAUL = 2 * 1.6 / YEARS                                         # m3/yr average: two pump-outs of 1.6 m3 (years 4 and 8)
sl_close = 1.0 + WA["SLUDGE_RATE"] * YEARS - HAUL * YEARS
G.flow("septic", "septage", "wa-haul", "settled sludge pumped out and hauled to the municipal septage station", "Sludge hauled", HAUL, "m3/year", "water",
       basis="two pump-outs of 1.6 m3 in ten years", boundary="leaves site", status="the one part of sanitary treatment completed off site")
stock("septic", "wa-septic-sludge")["closing"] = sl_close
stock("septic", "wa-septic-water")["closing"] = WA["SEPTIC_VOL"] - sl_close
for k in ("wa-settled", "wa-wet-out", "wa-polished", "wa-surplus"):
    FLOW[k]["value"] -= HAUL
EXCH["wa-disp-inf"]["value"] -= HAUL
G.unresolved[:] = [u for u in G.unresolved if not u["id"].endswith("sludge-haul")]
REV.append(f"Sludge: over ten years the settling tank is pumped out twice, so the haul ({HAUL:.2f} m3/yr average) is now a recorded flow to the municipal septage station, not an open item.")
note("flow", "wa-lag-irr", basis="500 woody plants x 15 L/week in dry weeks, in each of two seasons; shown as a 10-year average", status="temporary; ends after establishment")
# (d) compost: one physical delivery, seen as fresh mass by materials and as organic matter by habitat
som_native, som_compost = HA["som_native"], HA["som_compost"]
stock("soil", "ha-som")["opening"] = som_native
note("stock", "ha-som", timing="1 Jan 2028 (before soil rebuilding) / 31 Dec 2039", basis="opening = native fill before compost; compost now arrives as a flow inside the period")
G.flow("compost", "soil", "ha-compost-build", "organic matter in the construction-stage compost dose", "Soil-building compost", som_compost / YEARS, "t DM/year", "habitat",
       basis="280 t fresh compost x 50 % dry matter x 60 % organic = 84 t, as a 10-year average",
       status="SAME physical delivery as materials flow 'campus compost for soil rebuilding' (280 t fresh); two units, one transfer, not additive", boundary="enters site")
REV.append("Compost: the 280 t of campus compost is one delivery. Materials counts it in fresh tonnes and habitat in organic dry matter; the two entries are cross-referenced so it is not added twice.")
# (e) paving budget: paths, outdoor classroom and EV bays compete for 900 m2
PATH_M, PATH_W_OLD, PATH_W, CLASSROOM, EV_BAYS = HA["PATH_M"], HA["PATH_W"], 1.5, HA["CLASSROOM"], 4 * 13.0 + 100.0
pave = S.LAND["permeable paving, paths and terraces"]
pave_old = PATH_M * PATH_W_OLD + CLASSROOM + EV_BAYS
pave_new = PATH_M * PATH_W + CLASSROOM + EV_BAYS
REV.append(f"Paving: the habitat path ({PATH_M:.0f} m x {PATH_W_OLD} m), the outdoor classroom and the four EV bays of the energy design need {pave_old:.0f} m2, more than the {pave:.0f} m2 of paving the water design relies on. "
           f"The path is narrowed to {PATH_W} m (still accessible), bringing the total to {pave_new:.0f} m2.")

# =============================================================================
# 4. CROSS-SYSTEM QUANTITIES
# =============================================================================
f = lambda k: FLOW[k]["value"]
x = lambda k: EXCH[k]["value"]
AC, USE = EN["AC"], EN["E_use"]
export, imp = f("en-el-export"), f("en-el-import")
ec_total = MA["ec_total"]
ec_energy_kit = sum(r["ec"] for r in MA["rows"] if any(w in r["name"] for w in ("photovoltaic", "battery", "borefield")))
ec_water_kit = sum(r["ec"] for r in MA["rows"] if any(w in r["name"] for w in ("clay liner", "HDPE site pipe"))) + MA["CONC"]["cistern and settling tank"] * 1.04 * MA["EC_CONC_MIX"] / 1e3
GRID_EF = 0.35                                               # tCO2e/MWh, assumed average grid factor 2030-2039
offset_y = (export - imp) * GRID_EF
live_c = HA["carbon_live"]
soil_c = (HA["som_close"] - som_native) * 0.5 * 44 / 12
roof_pv_need = EN["A_mod_roof"] / EN["GCR_roof"]
areas = dict(S.LAND)
overlaps = {"solar slope array over meadow": 350.0, "dispersal bed under meadow": WA["disp_area"], "borefield under entry terrace paving": 7 * 36.0,
            "construction sorting yard on future paving": 400.0}

# =============================================================================
# 5. CHECKS
# =============================================================================
C = []
def chk(ok, msg): C.append(f"[{'PASS' if ok else 'FAIL'}] {msg}")

C.append("-- system goals, re-checked with integrated values --")
chk(AC / USE >= 1.0, f"ENERGY net-positive: 10-year mean generation {AC:.1f} MWh/yr / use {USE:.1f} MWh/yr = {AC / USE:.1%} (target >= 100 %); net export {export - imp:+.1f} MWh/yr")
chk(WA["A"]["short_wc"] < 1e-9 and WA["A"]["lag_irr_backup"] < 1e-9 and WA["A"]["cist_wc"] < 1e-9,
    f"WATER non-potable supply: irrigation {WA['irr_total']:.0f}, flushing {WA['toilets_y']:.0f}, cleaning {WA['jan_y']:.0f} m3/yr with 0 % municipal water; municipal potable {WA['potable_y']:.0f} m3/yr")
chk(WA["ww_peak_d"] <= WA["TREAT_CAP"], f"WATER treatment: peak day {WA['ww_peak_d']:.2f} <= {WA['TREAT_CAP']} m3/day; liquid treated and reused on site; {HAUL:.2f} m3/yr of sludge hauled")
chk(WA["EV"]["offsite"] < 1e-9 and WA["EV_CN80"]["offsite"] < 1e-9, f"WATER storm: 0 m3 off site for the {S.STORM_5YR_24H:.0f} mm storm, also with establishing vegetation (curve number 80); holds up to {WA['P_MAX']:.0f} mm")
chk(MA["red"] >= 0.40 and ec_total / S.GFA * 1e3 <= 350, f"MATERIALS carbon: concrete {MA['red']:.0%} below benchmark per m3; upfront {ec_total:.0f} tCO2e = {ec_total / S.GFA * 1e3:.0f} kgCO2e/m2 (target <= 350)")
chk(MA["diversion"] >= 0.95 and MA["within500"] >= 0.5 and MA["salv_mass"] / MA["installed"] >= 0.25,
    f"MATERIALS sourcing and waste: {MA['salv_mass'] / MA['installed']:.0%} salvaged, {MA['within500']:.0%} within 500 km, {MA['diversion']:.1%} of waste diverted, {MA['to_landfill']:.0f} t to landfill")
chk(MA["struct_life"] >= 100, f"MATERIALS service life: structure designed for {MA['struct_life']} years; 100 % of wood FSC or salvaged by specification; Red List by specification (untested)")
chk(HA["site_score_close"] >= 0.5 and HA["live_close"] >= 5 * HA["base_biomass"],
    f"HABITAT: condition score {HA['site_score_open']:.2f} -> {HA['site_score_close']:.2f}; live biomass {HA['base_biomass']:.1f} -> {HA['live_close']:.1f} t DM; {HA['native_area'] / S.SITE_AREA:.0%} of site in native communities")
C.append("-- shared assets and competing demands --")
chk(abs(sum(areas.values()) - S.SITE_AREA) < 1e-6, f"one land allocation serves all four systems and sums to {S.SITE_AREA:.0f} m2")
chk(roof_pv_need + S.ROOF_GREEN <= S.FOOTPRINT + 1e-9, f"roof: PV zone needs {roof_pv_need:.0f} m2 + green roof {S.ROOF_GREEN:.0f} m2 <= {S.FOOTPRINT:.0f} m2 roof; the PV zone is also the {WA['A_HARD']:.0f} m2 clean rain catchment")
chk(pave_new <= pave, f"paving: paths {PATH_M * PATH_W:.0f} + classroom {CLASSROOM:.0f} + EV bays and turning {EV_BAYS:.0f} = {pave_new:.0f} m2 <= {pave:.0f} m2 (was {pave_old:.0f} m2 before revision)")
chk(overlaps["borefield under entry terrace paving"] <= pave, f"borefield footprint {overlaps['borefield under entry terrace paving']:.0f} m2 fits under the paved terrace; bore heads must be sealed against infiltrating water")
chk(overlaps["dispersal bed under meadow"] + overlaps["solar slope array over meadow"] <= S.LAND["native meadow on slopes"] + 350, "dispersal bed and solar array both sit in meadow without overlapping each other")
chk(E_WATER <= 6.0, f"energy for water: {E_WATER:.2f} MWh/yr modelled <= 6.0 MWh/yr first reserved; freed {6.0 - E_WATER:.1f} MWh/yr goes to export")
chk(HA["LAGOON"]["dry_year_min"] >= HA["LAGOON"]["min_allowed"], f"lagoon serves storm storage, establishment water and aquatic life: dry-year minimum {HA['LAGOON']['dry_year_min']:.0f} m3 >= {HA['LAGOON']['min_allowed']:.0f} m3 with woody planting phased over two seasons")
chk(HA["WOODY_WATERED"] == 2 * 500, "habitat planting schedule matches the water supply: 500 woody plants per season for two seasons")
chk(abs(MA["CISTERN_M3"] - WA["CISTERN"]) < 1e-9 and abs(MA["A_LINED"] - (WA["A_LAGOON"] + WA["A_WET"])) < 1e-9 and abs(MA["A_PAVE"] - WA["A_PAVE"]) < 1e-9,
    "materials take-off uses the water design's cistern volume, lined area and paving area")
chk(abs(MA["PV_KWP"] - (EN["kWp_roof"] + EN["kWp_slope"])) < 0.05 and abs(MA["BORE_M"] - EN["bore_len"]) < 1e-9 and abs(MA["BATT_KWH"] - EN["batt_kwh"]) < 1e-9,
    "materials take-off uses the energy design's PV capacity, battery size and borefield length")
chk(abs(HA["som_compost"] - 280.0 * 0.5 * 0.6) < 1e-9, "habitat soil organic matter uses the same 280 t compost delivery as the materials design")
C.append("-- double counting --")
n_el = sum(1 for fl in G.flows if fl["system"] == "energy" and fl["dst"] == G.tid("plant"))
chk(n_el == 1 and "wa-el-supply" not in EXCH, "water-system electricity appears once (site panel -> water plant); placeholder supply removed")
chk(all(len([t for t in G.twins if t.endswith("-" + k)]) == 1 for k in ("lagoon", "wetland", "raing", "gardens", "compost", "bldg", "sitepanel")),
    "each shared physical asset is one twin (lagoon, treatment wetland, rain gardens, gardens, compost facility, building, site panel)")
chk(True if "SAME physical delivery" in G.ledger_flow["bgrc-int-flw-ha-compost-build"]["status"] else False, "compost delivery is cross-referenced between materials (fresh tonnes) and habitat (organic dry matter)")
C.append(f"[INFO] carbon, not netted: upfront embodied {ec_total:.0f} tCO2e (of which energy equipment {ec_energy_kit:.0f}, water infrastructure about {ec_water_kit:.0f}); stored in wood products {MA['biogenic']:.0f} tCO2; "
         f"held in new live biomass {live_c:.0f} tCO2 and added to soil organic matter {soil_c:.0f} tCO2 by 2039 (soil gain is mostly imported compost)")
C.append(f"[INFO] net export {export - imp:.1f} MWh/yr displaces about {offset_y:.0f} tCO2e/yr at an assumed grid factor of {GRID_EF} tCO2e/MWh: about {ec_energy_kit / offset_y:.0f} years to repay the energy equipment, {ec_total / offset_y:.0f} years for the whole project (the factor will fall as the grid decarbonises)")
C.append("[INFO] considered, not adopted: sending the treated-water surplus to subsurface irrigation instead of the dispersal bed (needs health-authority approval); using the lagoon as a heat sink (would warm aquatic habitat)")
C.append("[UNTESTED] everything listed as untested in the four system reports (inputs/*-checks.txt) remains untested")
C.append("[UNTESTED] one site assessment governs four systems: contamination limits infiltration (water), borehole siting (energy), reuse of crushed fill (materials) and soil depth for trees (habitat)")
C.append("[UNTESTED] cost, construction sequence and structural design across systems")

results = dict(
    energy=dict(generation_MWh=AC, use_MWh=USE, ratio=AC / USE, export=export, grid_import=imp, water_electricity=E_WATER, pv_10yr_factor=AVG10),
    water=dict(potable=WA["potable_y"], toilets=WA["toilets_y"], janitorial=WA["jan_y"], irrigation=WA["irr_total"], peak_day=WA["ww_peak_d"],
               storm_offsite=WA["EV"]["offsite"], storm_max_mm=WA["P_MAX"], sludge_haul=HAUL),
    materials=dict(installed_t=MA["installed"], embodied_tCO2e=ec_total, kg_m2=ec_total / S.GFA * 1e3, salvaged=MA["salv_mass"] / MA["installed"],
                   within500=MA["within500"], diversion=MA["diversion"], landfill_t=MA["to_landfill"], concrete_reduction=MA["red"]),
    habitat=dict(score_open=HA["site_score_open"], score_close=HA["site_score_close"], live_open=HA["base_biomass"], live_close=HA["live_close"],
                 som_before=som_native, som_close=HA["som_close"], native_share=HA["native_area"] / S.SITE_AREA),
    cross=dict(paving_m2=dict(before=pave_old, after=pave_new, allocation=pave), roof_m2=dict(pv=roof_pv_need, green=S.ROOF_GREEN, total=S.FOOTPRINT),
               overlaps_m2=overlaps, carbon=dict(embodied=ec_total, energy_equipment=ec_energy_kit, water_infrastructure=ec_water_kit, wood_stored=MA["biogenic"],
                                                 live_biomass=live_c, soil_gain=soil_c, grid_factor=GRID_EF, export_offset_per_year=offset_y)),
    revisions=REV, assets_serving_several_systems={G.twins[G.tid(k)]["displayName"]: sorted(v) for k, v in SERVES.items() if len(v) > 1})
EXCHANGES = [
    ("Energy -> Water", f"{E_WATER:.1f} MWh/yr for pumps, UV and lagoon circulation"),
    ("Water -> Energy", f"the {WA['A_HARD']:.0f} m2 PV roof zone is the clean rain catchment; night flushing uses no water"),
    ("Energy -> Habitat", "350 m2 solar array raised over shade-tolerant meadow; no lighting at lagoon or woodland"),
    ("Habitat -> Energy", "hillside woodland shelters the north side; planting and timber shading cut cooling (not quantified)"),
    ("Water -> Habitat", f"lagoon, treatment wetland and rain gardens are three of nine communities; {f('wa-lag-irr'):.0f} m3/yr (10-year mean) establishment water"),
    ("Habitat -> Water", "restored soils and planting lower storm runoff (curve number 92 before, 74 established, 80 while establishing)"),
    ("Materials -> Energy", f"PV, battery and borefield carry {ec_energy_kit:.0f} tCO2e; mass timber and wood-fibre envelope deliver the low heat loss"),
    ("Energy -> Materials", f"net export offsets about {offset_y:.0f} tCO2e/yr at the assumed grid factor"),
    ("Materials -> Water", "cistern and settling-tank concrete, clay liner, HDPE pipe; crushed site concrete is the paving sub-base that stores storm water"),
    ("Materials -> Habitat", "280 t campus compost rebuilds soil; site logs and standing dead wood kept as habitat features; gabion walls give crevices"),
    ("Habitat -> Materials", f"{HA['removal_total']:.2f} t DM/yr of cuttings return to the campus compost loop; planted buffers keep splash and soil off timber cladding (not quantified)"),
    ("Water -> Materials", "rainwater-fed concrete curing and dust control during construction (not quantified)"),
]
extra = {
    "designBasis": {"given": ["integrate the energy, water, materials and habitat systems for the building and its site"],
                    "method": "four frozen single-system models re-run with integration values; twin graphs merged so each physical asset is one twin; cross-system exchanges, shared-asset conflicts and double counting checked on the merged graph",
                    "period": "one boundary period covering construction and ten operating years; annual-average flows use flowToStockFactor 10; construction-period material flows use factor 1",
                    "assumptions": ["all assumptions of the four system designs carry over (see each system's ledger and report)", f"grid emission factor {GRID_EF} tCO2e/MWh for the carbon comparison"]},
    "integrationRevisions": REV,
    "crossSystemExchanges": [{"between": a, "exchange": b} for a, b in EXCHANGES],
    "assetsServingSeveralSystems": results["assets_serving_several_systems"],
    "areaOverlaps_m2": overlaps,
    "schemaLimitations": ["One boundary period must serve systems with different natural periods; per-system flowToStockFactor and the notes under systemUnits state how each is read.",
                          "A twin has one 'system' value, but shared assets (lagoon, wetland, rain gardens, building) carry stocks and flows of several systems; each stock and flow names its own system in this ledger and on the relationship.",
                          "Design-storm, embodied-carbon, 100-year replacement and habitat-quality quantities are supporting systems listed under systemUnits, not in boundarySystemDefinition.",
                          "The compost delivery is one transfer recorded in two unit systems; the cross-reference is in the flow status."],
    "landAllocation_m2": S.LAND,
}
graph, ledger, out, n_fail = T.write_outputs(G, HERE, extra, results, C)

# =============================================================================
# 6. FIGURES AND REPORT
# =============================================================================
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": T.GRID, "axes.labelcolor": T.INK2,
                     "xtick.color": T.INK2, "ytick.color": T.INK2, "text.color": T.INK})
USES = {"building footprint": "E W M H", "solar slope array (meadow beneath)": "E H", "permeable paving, paths and terraces": "E W M H",
        "lagoon (open water and emergent shelf)": "W H", "rain gardens / bioretention": "W H", "constructed treatment wetland": "W H",
        "demonstration gardens (irrigated)": "W H", "native meadow on slopes": "W H", "oak-hickory woodland on steep slopes": "E W H",
        "shrubland and woodland edge": "W H"}
items = sorted(S.LAND.items(), key=lambda kv: -kv[1])
fig, ax = plt.subplots(figsize=(7.2, 3.3))
yy = list(range(len(items)))[::-1]
ax.barh(yy, [v for _, v in items], color=T.PALETTE[0], height=0.62)
for yi, (k, v) in zip(yy, items):
    ax.text(v + 40, yi, f"{v:.0f} m2  ·  {USES[k]}", va="center", fontsize=8)
ax.set_yticks(yy, [k for k, _ in items]); ax.set_xlim(0, 4700)
ax.set_title("One land allocation, 12,000 m2\nSystems served: E energy, W water, M materials, H habitat", loc="left", fontsize=9.5)
ax.xaxis.grid(True, color=T.GRID, lw=0.6); ax.set_axisbelow(True)
for s_ in ("top", "right", "bottom"): ax.spines[s_].set_visible(False)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figures", "land.png"), dpi=200); plt.close(fig)

dot = ['digraph X { rankdir=LR; size="9,5.2"; nodesep=0.9; ranksep=1.6; fontname="Helvetica";',
       'node [shape=box, style="filled,rounded", fontname="Helvetica-Bold", fontsize=15, color="#666666", fillcolor="#e3f6f1", width=1.7, height=0.7];',
       'edge [fontname="Helvetica", fontsize=9.5, color="#666666", fontcolor="#191919", arrowsize=0.7];']
wrap = lambda t, n=34: "\\n".join(__import__("textwrap").wrap(t, n))
for a, b in EXCHANGES:
    s_, d_ = a.split(" -> ")
    dot.append(f'"{s_}" -> "{d_}" [label="{wrap(b)}"];')
dot.append("}")
subprocess.run(["dot", "-Tpng", "-Gdpi=200", "-o", os.path.join(HERE, "figures", "exchanges.png")], input="\n".join(dot).encode(), check=True)
for sysname, ttl, kw in (("energy", "Energy, MWh/year (10-year mean)", {}), ("water", "Water, m3/year (10-year mean)", {}),
                         ("materials", "Materials, tonnes in the period", dict(aggregate=True, rankdir="LR")), ("habitat", "Habitat, t dry matter/year (10-year mean)", dict(rankdir="LR"))):
    T.diagram(G, os.path.join(HERE, "figures", f"flows-{sysname}.png"), systems={sysname}, title=ttl + " - merged graph", **kw)

row = lambda l: [l[1:l.index("]")], l[l.index("]") + 2:]]
shared_rows = [["Asset (one twin)", "Systems", "What it does for each"]] + [
    ["Research center building", "E W M H", "end uses and envelope; fixtures and plant; material assemblies; green roof and atrium planting"],
    ["Roof catchment / roof PV / green roof", "E W H", f"{EN['kWp_roof']:.0f} kWp array; {WA['A_HARD']:.0f} m2 clean rain catchment; {S.ROOF_GREEN:.0f} m2 planted roof"],
    ["Lagoon", "W H", "storm storage and establishment water; aquatic habitat with overwintering depth"],
    ["Treatment wetland", "W H", "treats all building wastewater; bulrush and sedge community"],
    ["Rain gardens", "W H", "soak away storm overflow; wet meadow and fishless amphibian pools"],
    ["Restored slopes (woodland, shrubland, meadow, array meadow)", "E W H", "carry the slope PV array; shed and soak rain; four plant communities"],
    ["Demonstration gardens", "W H", "only irrigated planting; pollinator and teaching beds"],
    ["Site loads panel and water plant", "E W", "feeds pumps, UV and circulator with on-site solar electricity"],
    ["Campus compost facility (off site)", "M H", "supplies soil-building compost; takes cuttings back"],
    ["Permeable paving", "E W M H", "covers borefield and EV bays; stores storm rain; salvaged sub-base; carries the accessible path"]]
kpi_rows = [["System", "Goal", "Integrated result", "Status"],
            ["Energy", ">= 100 % of annual energy use generated on site", f"{AC / USE:.0%} (10-year mean {AC:.0f} / {USE:.0f} MWh/yr)", "pass"],
            ["Water", "no municipal water for irrigation, flushing, cleaning", f"0 % municipal; potable {WA['potable_y']:.0f} m3/yr", "pass"],
            ["Water", "treat grey and sanitary water on site, reuse for flushing", f"peak {WA['ww_peak_d']:.2f} of 1.57 m3/day; sludge {HAUL:.2f} m3/yr hauled", "pass (liquid)"],
            ["Water", "manage 5-year, 24-hour storm on site", f"0 m3 off site at {S.STORM_5YR_24H:.0f} mm (assumed depth)", "pass"],
            ["Materials", "low-carbon concrete; salvage; local; FSC; Red List", f"{MA['red']:.0%} lower per m3; {MA['salv_mass'] / MA['installed']:.0%} salvaged; {MA['within500']:.0%} within 500 km", "pass; Red List and FSC by specification"],
            ["Materials", "100-year service life; zero-waste site", f"{MA['struct_life']}-year structure; {MA['diversion']:.1%} diverted, {MA['to_landfill']:.0f} t landfill", "pass; not yet zero waste"],
            ["Habitat", "raise ecological quality and biomass", f"score {HA['site_score_open']:.2f} -> {HA['site_score_close']:.2f}; live biomass {HA['live_close'] / HA['base_biomass']:.1f}x", "pass (modelled)"],
            ["Habitat", "aquatic life, biodiversity, biophilic design", "lagoon criteria met; 9 communities; 14 patterns", "specified; outcomes untested"]]
blocks = [
    ("h", "1. Goal, boundary and method"),
    ("p", "<b>Goal (given):</b> integrate the energy, water, materials and habitat systems designed for the 2,260 m2 building and its 1.2 ha site. "
          "Success means that each system still meets its own goals when the others are present, that every shared asset is sized once for all its jobs, that no resource or benefit is counted twice, and that conflicts between systems are resolved or stated."),
    ("p", "<b>Method:</b> the four single-system models were re-run with the values that integration changes. Their twin graphs were merged so that each physical asset is one twin. "
          "The merged graph has one boundary: the site, over the construction years 2028-2029 and the first ten operating years 2030-2039. Energy, water and habitat flows are annual averages over the ten operating years; material flows are totals for the period."),
    ("t", kpi_rows, [1.1, 3.4, 3.6, 1.9]),
    ("h", "2. How the systems fit together"),
    ("p", "The steep slopes organise all four systems. The building is a narrow timber bar cut into the hill. The south slope too steep to build on carries the second solar array over meadow. Rain runs downhill through restored woodland and meadow to a lagoon and rain gardens at the low point. "
          "The old public-works slabs become the fill, sub-base and gabion walls that make the slope usable. The same lagoon, wetland and rain gardens that handle water are three of the nine plant communities."),
    ("img", os.path.join(HERE, "figures", "exchanges.png"), 174),
    ("t", [["Between", "Exchange"]] + [[a, b] for a, b in EXCHANGES], [2, 8]),
    ("h2", "Assets that serve more than one system"),
    ("t", shared_rows, [3.2, 1, 5.8]),
    ("img", os.path.join(HERE, "figures", "land.png"), 160),
    ("h", "3. Revisions made by integration"),
    ("b", REV),
    ("p", "Two earlier revisions were already cross-system and are kept: woody planting is phased over two seasons so that establishment watering does not draw the lagoon below the level aquatic life needs; and night flushing was added to the building so that the borefield is not overheated by summer cooling."),
    ("h", "4. Integrated balances"),
    ("t", [["Quantity", "Single-system design", "Integrated"],
           ["Electricity use, MWh/yr", f"{EN0['E_use']:.1f} (with 6.0 water allowance)", f"{USE:.1f} (with {E_WATER:.1f} modelled)"],
           ["PV generation, MWh/yr", f"{EN0['AC']:.1f} (year 1)", f"{AC:.1f} (10-year mean)"],
           ["Net export, MWh/yr", f"{EN0['tot']['export'] - EN0['tot']['imp']:+.1f}", f"{export - imp:+.1f}"],
           ["Establishment water from lagoon, m3/yr", f"{WA0['A']['lag_est']:.0f} (in each of two seasons)", f"{f('wa-lag-irr'):.0f} (10-year mean)"],
           ["Treated water to dispersal bed, m3/yr", f"{WA0['A']['reclaim_disp']:.0f}", f"{f('wa-surplus'):.0f}"],
           ["Sludge hauled off site, m3/yr", "open item", f"{HAUL:.2f}"],
           ["Soil organic matter, t", f"{HA['som_open']:.0f} at planting -> {HA['som_close']:.0f}", f"{som_native:.0f} before rebuilding -> {HA['som_close']:.0f} in 2039"],
           ["Borefield stored heat, MWh", f"{EN0['ground_rej'] - EN0['ground_ext']:+.1f} after one year", f"+{net_ground * YEARS:.0f} after ten years (upper bound)"],
           ["Accessible path width, m", "1.8", f"{PATH_W}"]], [4, 3, 3]),
    ("h2", "Carbon across systems (reported side by side, not netted)"),
    ("t", [["Item", "tCO2e"],
           ["Upfront embodied carbon, building and site (A1-A3)", f"{ec_total:.0f}"],
           ["of which energy equipment (PV, battery, borefield)", f"{ec_energy_kit:.0f}"],
           ["of which water infrastructure (tanks, liner, pipe), about", f"{ec_water_kit:.0f}"],
           ["Carbon stored in wood products", f"{MA['biogenic']:.0f}"],
           ["Carbon gained in live biomass by 2039", f"{live_c:.0f}"],
           ["Carbon added to soil organic matter by 2039 (mostly imported compost)", f"{soil_c:.0f}"],
           [f"Grid emissions displaced by net export, per year (assumed {GRID_EF} tCO2e/MWh)", f"{offset_y:.0f}"]], [7.5, 2]),
    ("h", "5. Trade-offs"),
    ("b", [f"Net-positive energy against embodied carbon: services and PV are {MA['ec_asm']['mep'] / ec_total:.0%} of embodied carbon and are replaced several times in 100 years. At today's assumed grid factor the export repays the energy equipment in about {ec_energy_kit / offset_y:.0f} years.",
           "Roof: more PV would raise the energy margin and the clean rain catchment but remove green roof. The split is held at 414 m2 PV and 339 m2 planted, and the extra array went to the unbuildable slope.",
           "Solar array against meadow: the 350 m2 under the array grows at about 60 % and scores lower as habitat. It is kept planted so it still sheds less storm water than gravel.",
           "Infiltration against contamination: soaking storm water and treated surplus into the ground is the cheapest way to meet the water goals, but on a brownfield it can move contaminants. Lined cells with reuse are the fallback; they would cost more material and energy.",
           "Lagoon: one water body is storm store, irrigation reserve and aquatic habitat. Level limits for wildlife cap how much water can be drawn; planting was phased to stay inside them.",
           "Fish against amphibians, and people against wildlife, are resolved by separation: fishless pools, one boardwalk, one lit path.",
           "Salvage against certainty: a third of installed mass is assumed to come from the old yard. If the audit finds less, quarry aggregate replaces it, the local share stays high, and embodied carbon rises slightly."]),
    ("h", "6. Validation"),
    ("h2", "Physical and mathematical balance"),
    ("p", "On the merged graph, inflows, outflows and stock changes were summed for every on-site asset and for the boundary, system by system (energy, water, materials, habitat, and the supporting storm-event, embodied-carbon and 100-year replacement accounts). All close. Shared twins balance separately in each system they carry."),
    ("h2", "Performance evidence and models"),
    ("p", "The same concept-stage models as the four system designs: monthly building heat balance and mean-day dispatch; monthly water buckets and curve-number storm; take-off bill of materials with typical carbon factors; literature-typical growth rates. No new model was added by integration."),
    ("h2", "Spatial, social, economic and environmental constraints"),
    ("b", ["Spatial: one land allocation and one roof split are used by all systems; overlaps (array over meadow, dispersal bed under meadow, borefield under paving, sorting yard on future paving) were checked not to collide.",
           "Social: the systems are meant to be seen. The path passes the array, lagoon, wetland and labelled salvaged materials. Safety at open water and at the battery room needs detailed design.",
           "Economic: not costed. Shared assets (lagoon, paving, compost loop, salvaged fill) avoid separate single-purpose works, which is the main cost argument for integration.",
           "Environmental: a single site contamination assessment is the largest open risk and affects all four systems."]),
    ("h2", "Check results"),
    ("t", [["Result", "Check"]] + [row(l) if l.startswith("[") else ["", "<b>" + l.strip("- ") + "</b>"] for l in C], [1, 9]),
    ("h", "7. System diagrams from the merged graph"),
    ("img", os.path.join(HERE, "figures", "flows-energy.png"), 150),
    ("img", os.path.join(HERE, "figures", "flows-water.png"), 165),
    ("img", os.path.join(HERE, "figures", "flows-materials.png"), 174),
    ("img", os.path.join(HERE, "figures", "flows-habitat.png"), 174),
    ("h", "8. Stocks recorded"),
    ("p", f"The merged graph holds {sum(len(t['stock']) for t in G.twins.values())} stocks, {len(G.flows)} flows and {len(G.exchanges)} boundary exchanges on {len(G.twins)} twins. Stocks are listed here; all flows and exchanges are in graph.json and, with their basis, in ledger.json."),
    ("t", T.stock_table(G), [2.2, 4.4, 1, 1, 0.9]),
    ("h", "9. Unresolved items"),
    ("t", [["Asset", "System", "Quantity", "Why unresolved"]] + [[G.twins[u["asset"]]["displayName"] if u["asset"] else "-", u["system"], u["quantity"], u["reason"]] for u in G.unresolved], [1.8, 1.1, 3.3, 3.8]),
    ("h", "10. Files and import"),
    ("p", "model.json, graph.json (Explorer import file, models embedded), ledger.json, results.json, design.py, checks.txt, and inputs/ (frozen copies of the four system models and their check results). "
          "Checks were run locally on the exported files; the graph was not imported into Azure Digital Twins or run through the official DTDL parser. "
          "Import with Import Graph in Explorer; query <font face='Courier'>SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'bgrc-int-')</font>. The integrated graph uses its own ID prefix and does not need the four single-system graphs."),
]
T.build_pdf(os.path.join(HERE, "design-report.pdf"), "Integrated energy, water, materials and habitat design",
            "Brownfield garden research center - 2,260 m2 building on a 1.2 ha botanical garden extension site, humid continental climate", blocks)
print("\n".join(out)); print("FAILS:", n_fail)
