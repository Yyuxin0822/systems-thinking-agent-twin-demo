#!/usr/bin/env python3
"""Industrial riverfront water system - design calculation and export.

Treats up to 2,400 m3/day of river water from GB 3838-2002 Grade V to Grade II.
Monthly steady-state model (P-k-C* tanks-in-series for wetland cells, fixed
removal fractions for the settling forebay and the filter house), summed to one
accounting year, then exported as graph.json / ledger.json.

Run:  python3 scripts/design.py      (writes ../graph.json, ../ledger.json,
                                       ../results/calc_results.json)
All parameter values are assumptions unless stated; see README.md.
"""
import copy
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)

# ----------------------------------------------------------------- inputs ---
Q_DESIGN = 2400.0            # m3/day, brief ("up to"); modelled at full rate all year
SITE_AREA = 140000.0         # m2, brief (14 ha)
DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
# Assumed generic humid-subtropical (Cfa, monsoon-influenced) monthly climate
T_AIR = [4.5, 6.0, 10.0, 15.5, 21.0, 24.5, 28.5, 28.0, 24.0, 19.0, 13.0, 7.0]   # deg C
RAIN = [60, 60, 90, 90, 100, 180, 150, 160, 120, 65, 55, 40]                    # mm/month (1170)
ET0 = [30, 38, 62, 88, 115, 115, 150, 140, 100, 75, 45, 32]                     # mm/month (990)
T_WATER_MIN = 5.0            # water temperature floor, deg C
SEEPAGE_MM_D = 0.1           # liner leakage allowance, mm/day over lined wetted area
DEP_TN = 25.0                # kg N/ha/yr atmospheric deposition (wet+dry), assumption
DEP_NH3_SHARE = 0.5          # share of deposited N arriving as ammonium
DEP_TP = 0.5                 # kg P/ha/yr

# Constituents.  conc unit mg/L (= g/m3) except fecal coliform (CFU/L).
CONS = ["codcr", "bod5", "nh3n", "tn", "tp", "tss", "fc"]
# GB 3838-2002 Table 1 limits (river values for TP)
GRADE_V = {"codcr": 40.0, "bod5": 10.0, "nh3n": 2.0, "tn": 2.0, "tp": 0.4, "fc": 40000.0,
           "codmn": 15.0, "do": 2.0}
GRADE_II = {"codcr": 15.0, "bod5": 3.0, "nh3n": 0.5, "tn": 0.5, "tp": 0.1, "fc": 2000.0,
            "codmn": 4.0, "do": 6.0}
# Design influent = Grade V upper limit for every modelled parameter; TSS is not a
# GB 3838 item and is assumed.
C_RIVER = {"codcr": 40.0, "bod5": 10.0, "nh3n": 2.0, "tn": 2.0, "tp": 0.4, "tss": 60.0,
           "fc": 40000.0}
CODMN_RATIO = 15.0 / 40.0    # CODMn/CODCr ratio at the Grade V limits, held constant (assumption)
GOAL_PARAMS = ["codcr", "bod5", "nh3n", "tp", "fc"]   # modelled goal parameters (plus DO, CODMn)

# Treatment units.  kc = planted/open-water ET coefficient on ET0.
UNITS = {
    "forebay": dict(area=2400.0, depth=2.0, porosity=1.0, kc=1.05, kind="frac",
                    frac={"codcr": 0.15, "bod5": 0.15, "nh3n": 0.0, "tn": 0.05, "tp": 0.25,
                          "tss": 0.60, "fc": 0.30}),
    # saturated vertical-flow gravel beds with forced bed aeration, 10 cells x 2,000 m2
    "aerated": dict(area=20000.0, depth=1.0, porosity=0.40, kc=1.0, kind="pkc",
                    pkc={"codcr": (40.0, 1.0, 8.0, 3), "bod5": (60.0, 1.0, 1.5, 3),
                         "nh3n": (150.0, 1.03, 0.0, 3), "tn": (8.0, 1.05, 1.0, 3),
                         "tp": (6.0, 1.0, 0.02, 3), "tss": (60.0, 1.0, 3.0, 3),
                         "fc": (100.0, 1.0, 100.0, 3)}),
    # horizontal subsurface-flow beds, crushed-brick reactive media, 8 cells 60 m wide x 25 m long
    "brick": dict(area=12000.0, depth=0.6, porosity=0.45, kc=1.0, kind="pkc",
                  pkc={"codcr": (25.0, 1.0, 8.0, 3), "bod5": (40.0, 1.0, 1.0, 3),
                       "nh3n": (11.4, 1.014, 0.0, 3), "tn": (8.4, 1.005, 1.0, 3),
                       "tss": (60.0, 1.0, 3.0, 3), "fc": (103.0, 1.0, 100.0, 3)},
                  frac={"tp": 0.50}),
    # free-water-surface wetland with emergent margins and submerged macrophyte pools
    "fws": dict(area=26000.0, depth=0.5, porosity=1.0, kc=1.1, kind="pkc",
                pkc={"codcr": (20.0, 1.0, 12.0, 1), "bod5": (33.0, 1.0, 2.0, 1),
                     "nh3n": (14.7, 1.049, 0.0, 3), "tn": (12.6, 1.056, 1.5, 3),
                     "tp": (10.0, 1.0, 0.02, 3.4), "tss": (30.0, 1.0, 5.0, 3),
                     "fc": (83.0, 1.0, 400.0, 3)}),
    # filter house: ozone contact, ferric contact filtration on GAC/sand biofilters (ozone-BAC)
    "filter": dict(area=300.0, kind="filter",
                   frac={"codcr": 0.40, "bod5": 0.30, "nh3n": 0.20, "tn": 0.05, "tp": 0.60,
                         "tss": 0.70, "fc": 0.995}),
}
TRAIN = ["forebay", "aerated", "brick", "fws"]
BACKWASH_FRACTION = 0.02          # of filter inflow, returned to forebay
BACKWASH_CAPTURED = ["tss", "tp", "tn"]   # removed mass leaving with backwash; others are sinks
FE_DOSE = 2.0                     # mg Fe/L ferric coagulant ahead of the filters
IRRIGATION = [0, 0, 0, 0, 0, 0, 1200, 1200, 800, 800, 0, 0]   # m3/month reuse on park planting

# Plant harvest (annual winter cut of emergent shoots)
HARVEST = {"aerated": dict(yield_=1.0, cover=1.0), "brick": dict(yield_=1.0, cover=1.0),
           "fws": dict(yield_=0.8, cover=0.6)}     # kg DM/m2/yr, planted fraction of area
N_CONTENT, P_CONTENT = 0.015, 0.0015               # kg/kg DM
HARVEST_CAP = 0.60                                 # harvest export <= 60 % of modelled net removal

# Hydraulics / energy
PUMP_ETA = 0.65
H_INTAKE = 5.5        # m: 4.0 static (river low level to forebay) + 1.5 friction/screen
H_FILTER = 4.5        # m: 2.0 filter head loss + 1.8 outfall cascade + 0.7 friction
O3_DOSE = 2.0         # mg O3/L
O3_KWH_KG = 15.0      # kWh per kg ozone, air-fed generator
UV_KWH_M3 = O3_DOSE * O3_KWH_KG / 1000.0   # ozone energy per m3 (name kept from the UV iteration)
BACKWASH_KWH_M3 = 0.002
BLOWER_DP = 25000.0   # Pa
BLOWER_ETA = 0.60
SOTE = 0.04           # oxygen transfer efficiency of coarse-bubble lines under 1 m of gravel
O2_SAFETY = 3.0
GRID_EF = 0.57        # kg CO2/kWh, assumed grid factor
# Outfall cascade (Gameson weir formula)
CASCADE_STEPS, CASCADE_H = 6, 0.30
CASCADE_A, CASCADE_B = 1.0, 1.3     # a: moderately polluted (conservative), b: stepped weir
DO_BEFORE_CASCADE = 3.0             # mg/L leaving the biofilters (conservative assumption)
# Brick bed
BRICK_SHARE, MEDIA_BULK, BRICK_P_CAP = 0.40, 1500.0, 0.5e-3   # -, kg/m3, kg P/kg brick
BRICK_K_DESIGN, BRICK_GRADIENT, BRICK_CELLS = 500.0, 0.02, 8  # m/d, m/m, cells
BRICK_CELL_W, BRICK_CELL_L = 60.0, 25.0
LAND_FACTOR = 1.25    # berms, access, pipe corridors on top of net asset areas
OTHER_AREAS = {"pump_station": 100.0, "cascade": 150.0}
STOCK_YEAR = 3        # accounting year counted from commissioning (for accumulating stocks)


def cs_do(t):
    """Oxygen saturation in fresh water at sea level, mg/L."""
    return 14.652 - 0.41022 * t + 0.007991 * t ** 2 - 0.000077774 * t ** 3


def pkc(cin, k20, theta, cstar, p, q, t):
    k = k20 * theta ** (t - 20.0)
    return cstar + (cin - cstar) * (1.0 + k / (p * q)) ** (-p)


def to_mass(x, conc, vol):
    """kg for mg/L constituents, 1e9 CFU for fecal coliform (CFU/L)."""
    return conc * vol / 1000.0 if x != "fc" else conc * vol * 1000.0 / 1e9


def to_conc(x, mass, vol):
    return mass / vol * 1000.0 if x != "fc" else mass * 1e9 / (vol * 1000.0)


def simulate(units=UNITS, q_day=Q_DESIGN, k_scale=1.0, cstar_scale=1.0, frac_scale=1.0):
    """Monthly steady-state simulation. Returns per-month records."""
    months = []
    for m in range(12):
        d = DAYS[m]
        t = max(T_WATER_MIN, T_AIR[m])
        q_river = q_day * d
        river = {"water": q_river}
        for x in CONS:
            river[x] = to_mass(x, C_RIVER[x], q_river)
        bw = {k: 0.0 for k in ["water"] + CONS}
        for _ in range(200):
            rec = {}
            stream = {k: river[k] + bw[k] for k in river}
            for u in TRAIN:
                U = units[u]
                a = U["area"]
                rain = RAIN[m] / 1000.0 * a
                et = ET0[m] * U["kc"] / 1000.0 * a
                seep = SEEPAGE_MM_D / 1000.0 * d * a
                dep = {x: 0.0 for x in CONS}
                dep["tn"] = DEP_TN * a / 1e4 * d / 365.0
                dep["nh3n"] = dep["tn"] * DEP_NH3_SHARE
                dep["tp"] = DEP_TP * a / 1e4 * d / 365.0
                qin = stream["water"]
                qout = qin + rain - et - seep
                q_areal = qin / a / d * 365.0          # m/yr
                out = {"water": qout}
                for x in CONS:
                    min_ = stream[x] + dep[x]
                    if x in U.get("frac", {}):
                        out[x] = min_ * (1.0 - U["frac"][x] * frac_scale)
                    else:
                        k20, th, cst, p = U["pkc"][x]
                        cout = pkc(to_conc(x, min_, qin), k20 * k_scale, th, cst * cstar_scale,
                                   p, q_areal, t)
                        out[x] = to_mass(x, cout, qout)
                rec[u] = dict(inflow=dict(stream), dep=dep, rain=rain, et=et, seep=seep,
                              out=dict(out), q_areal=q_areal)
                stream = out
            F = units["filter"]
            qin = stream["water"]
            qbw = BACKWASH_FRACTION * qin
            prod = {"water": qin - qbw}
            new_bw = {"water": qbw}
            sink = {}
            for x in CONS:
                f = min(F["frac"][x] * frac_scale, 0.9999)
                removed = stream[x] * f
                passed = stream[x] - removed
                prod[x] = passed * (qin - qbw) / qin
                new_bw[x] = passed * qbw / qin + (removed if x in BACKWASH_CAPTURED else 0.0)
                sink[x] = 0.0 if x in BACKWASH_CAPTURED else removed
            rec["filter"] = dict(inflow=dict(stream), prod=prod, bw=new_bw, sink=sink)
            delta = max(abs(new_bw[k] - bw[k]) for k in bw)
            bw = new_bw
            if delta < 1e-10:
                break
        irr_share = IRRIGATION[m] / prod["water"]
        rec["irr_share"] = irr_share
        rec["river"] = river
        rec["t_water"] = t
        rec["conc_out"] = {x: to_conc(x, prod[x], prod["water"]) for x in CONS}
        rec["conc_stage"] = {u: {x: to_conc(x, rec[u]["out"][x], rec[u]["out"]["water"])
                                 for x in CONS} for u in TRAIN}
        r = 1.0 + 0.38 * CASCADE_A * CASCADE_B * CASCADE_H * (1 - 0.11 * CASCADE_H) * (1 + 0.046 * t)
        cs = cs_do(t)
        rec["do_out"] = cs - (cs - DO_BEFORE_CASCADE) / r ** CASCADE_STEPS
        rec["conc_out"]["codmn"] = rec["conc_out"]["codcr"] * CODMN_RATIO
        months.append(rec)
    return months


def worst(months):
    w = {x: max(mo["conc_out"][x] for mo in months) for x in CONS + ["codmn"]}
    w["do"] = min(mo["do_out"] for mo in months)
    return w


def passes(w):
    ok = {x: w[x] <= GRADE_II[x] for x in GOAL_PARAMS + ["codmn"]}
    ok["do"] = w["do"] >= GRADE_II["do"]
    return ok


# ------------------------------------------------------------- main model ---
months = simulate()
W = worst(months)
PASS = passes(W)


def ann(fn):
    return sum(fn(mo) for mo in months)


SYS = {"water": "water", "codcr": "water-codcr", "bod5": "water-bod5", "nh3n": "water-nh3n",
       "tn": "water-tn", "tp": "water-tp", "tss": "water-tss", "fc": "water-fecal-coliform"}
UNIT_F = {"water": "m3/year", "water-fecal-coliform": "1e9 CFU/year", "energy": "MWh/year",
          "biomass": "kg DM/year"}
UNIT_S = {"water": "m3", "water-fecal-coliform": "1e9 CFU", "energy": "MWh", "biomass": "kg DM"}
QN = {"water": "water volume", "codcr": "chemical oxygen demand (CODCr) mass",
      "bod5": "5-day biochemical oxygen demand (BOD5) mass", "nh3n": "ammonia nitrogen (NH3-N) mass",
      "tn": "total nitrogen mass", "tp": "total phosphorus mass",
      "tss": "total suspended solids dry mass", "fc": "fecal coliform count"}
SHORT = {"water": "Water", "codcr": "COD", "bod5": "BOD5", "nh3n": "NH3-N", "tn": "TN", "tp": "TP",
         "tss": "TSS", "fc": "Fecal coliform"}


def funit(system):
    return UNIT_F.get(system, "kg/year")


def sunit(system):
    return UNIT_S.get(system, "kg")


P = "irw-"   # design-specific ID prefix
TW = {  # key: (dtId, model, name, displayName, system, onsite)
    "site": (P + "site", "Process", "Former industrial riverfront site (14 ha)", "Riverfront site 14 ha", "water", None),
    "river_up": (P + "river-upstream", "Input", "Polluted river reach at the intake (Grade V), off-site", "River at intake (Grade V)", "water", False),
    "river_dn": (P + "river-downstream", "Output", "River reach receiving treated water below the outfall, off-site", "River below outfall", "water", False),
    "grid": (P + "grid", "Input", "Municipal electricity grid connection, off-site", "Electricity grid", "energy", False),
    "chem": (P + "chemical-depot", "Input", "Ferric coagulant supplier depot, off-site", "Coagulant supplier", "coagulant-iron", False),
    "sludge": (P + "sludge-facility", "Output", "Licensed dredged-sediment and sludge disposal facility, off-site", "Sludge disposal facility", "water-tss", False),
    "compost": (P + "compost-facility", "Output", "Green-waste composting facility receiving harvested wetland plants, off-site", "Composting facility", "biomass", False),
    "pump": (P + "intake-pump-station", "Process", "River intake screen and lift pump station", "Intake pump station", "water", True),
    "forebay": (P + "settling-forebay", "Process", "Lined settling forebay pond (2,400 m2 x 2 m)", "Settling forebay", "water", True),
    "aerated": (P + "aerated-wetland", "Process", "Aerated vertical-flow gravel wetland beds with blower house (10 cells, 20,000 m2)", "Aerated wetland beds", "water", True),
    "brick": (P + "brick-wetland", "Process", "Horizontal subsurface-flow wetland beds on crushed demolition brick (8 cells, 12,000 m2)", "Brick-media wetland beds", "water", True),
    "fws": (P + "surface-wetland", "Process", "Free-water-surface wetland with emergent margins and submerged macrophyte pools (26,000 m2)", "Surface-flow wetland", "water", True),
    "filter": (P + "filter-house", "Process", "Filter house: ozone contactor, ferric contact filtration on GAC/sand biofilters, clearwell and lift pumps", "Ozone-biofilter house", "water", True),
    "cascade": (P + "outfall-cascade", "Process", "Six-step re-aeration cascade and river outfall", "Outfall cascade", "water", True),
    "irrig": (P + "irrigation-network", "Output", "Park planting areas and their irrigation network (4 ha)", "Park irrigation network", "water", True),
}
flows = []      # dict(id, src, dst, system, qn, dn, value, method)
exchs = []      # dict(id, asset, direction, system, qn, dn, value, method)
stocks = []     # dict(id, asset, system, qn, dn, opening, closing, method, capacity)


def add_flow(src, dst, key, system, qn, dn, value, method):
    if value <= 0:
        return
    flows.append(dict(id="f_%s_%s_%s" % (src, dst, key), src=src, dst=dst, system=system,
                      qn=qn, dn=dn, value=value, method=method))


def add_ex(asset, direction, key, system, qn, dn, value, method):
    if value <= 0:
        return
    exchs.append(dict(id="x_%s_%s_%s" % (asset, key, "in" if direction == "inflow" else "out"),
                      asset=asset, direction=direction, system=system, qn=qn, dn=dn, value=value,
                      method=method))


def add_stock(asset, key, system, qn, dn, opening, closing, method, capacity=None):
    stocks.append(dict(id="s_%s_%s" % (asset, key), asset=asset, system=system, qn=qn, dn=dn,
                       opening=opening, closing=closing, method=method, capacity=capacity))


M_MODEL = "monthly P-k-C*/removal-fraction model summed over 12 months (scripts/design.py)"
keys = ["water"] + CONS
# --- conveyance links carrying water and constituents
links = [
    ("river_up", "pump", lambda mo, k: mo["river"][k]),
    ("pump", "forebay", lambda mo, k: mo["river"][k]),
    ("filter", "forebay", lambda mo, k: mo["filter"]["bw"][k]),
    ("forebay", "aerated", lambda mo, k: mo["forebay"]["out"][k]),
    ("aerated", "brick", lambda mo, k: mo["aerated"]["out"][k]),
    ("brick", "fws", lambda mo, k: mo["brick"]["out"][k]),
    ("fws", "filter", lambda mo, k: mo["fws"]["out"][k]),
    ("filter", "irrig", lambda mo, k: mo["filter"]["prod"][k] * mo["irr_share"]),
    ("filter", "cascade", lambda mo, k: mo["filter"]["prod"][k] * (1 - mo["irr_share"])),
    ("cascade", "river_dn", lambda mo, k: mo["filter"]["prod"][k] * (1 - mo["irr_share"])),
]
LINKNAME = {("filter", "forebay"): "backwash return", ("filter", "irrig"): "treated water reuse",
            ("river_up", "pump"): "river abstraction", ("cascade", "river_dn"): "treated water return"}
for src, dst, fn in links:
    for k in keys:
        v = ann(lambda mo: fn(mo, k))
        label = LINKNAME.get((src, dst), "process stream")
        add_flow(src, dst, k, SYS[k], QN[k] + " in " + label,
                 (SHORT[k] + " " + label)[:30], v, M_MODEL)

# --- water exchanges and stocks
for u in TRAIN:
    add_ex(u, "inflow", "rain", "water", "direct rainfall on the asset surface", "Rainfall",
           ann(lambda mo: mo[u]["rain"]), "assumed monthly rainfall x asset area")
    add_ex(u, "outflow", "et", "water", "evapotranspiration from the asset surface", "Evapotranspiration",
           ann(lambda mo: mo[u]["et"]), "assumed monthly ET0 x coefficient x asset area")
    add_ex(u, "outflow", "seep", "water", "leakage through the liner to ground", "Liner seepage",
           ann(lambda mo: mo[u]["seep"]), "allowance 0.1 mm/day x lined area")
    U = UNITS[u]
    vol = U["area"] * U["depth"] * U["porosity"]
    add_stock(u, "water", "water", "water held at normal operating level", "Water volume", vol, vol,
              "area x depth x porosity; level held constant", capacity=vol)
for a, v, cap in [("pump", 50.0, 60.0), ("filter", 250.0, 300.0), ("cascade", 15.0, 15.0)]:
    add_stock(a, "water", "water", "water held at normal operating level", "Water volume", v, v,
              "assumed wet well / filter and clearwell / step pool volumes", capacity=cap)

# --- constituent removals and their destinations
R = {u: {x: ann(lambda mo: mo[u]["inflow"][x] + mo[u]["dep"][x] - mo[u]["out"][x]) for x in CONS}
     for u in TRAIN}
R_DEC = {x: months[11]["forebay"]["inflow"][x] + months[11]["forebay"]["dep"][x]
         - months[11]["forebay"]["out"][x] for x in CONS}
for u in TRAIN:
    for x, lab in [("tn", "Nitrogen deposition"), ("nh3n", "Ammonium deposition"),
                   ("tp", "Phosphorus deposition")]:
        add_ex(u, "inflow", x + "_dep", SYS[x], "atmospheric deposition of " + QN[x], lab,
               ann(lambda mo: mo[u]["dep"][x]), "assumed areal deposition rate x asset area")

SINK = {"codcr": ("COD oxidised or mineralised within the asset", "COD oxidised"),
        "bod5": ("BOD5 oxidised within the asset", "BOD5 oxidised"),
        "nh3n": ("NH3-N nitrified or assimilated (leaves the ammonia pool)", "NH3-N nitrified"),
        "tn": ("nitrogen lost as N2 by denitrification", "Denitrification to N2"),
        "fc": ("fecal coliform die-off and inactivation", "Coliform die-off"),
        "tss": ("suspended solids mineralised", "Solids mineralised")}
SOURCE = {"codcr": ("COD produced within the asset from plant and algal detritus", "COD from plant detritus"),
          "bod5": ("BOD5 produced within the asset from plant and algal detritus", "BOD5 from plant detritus"),
          "tss": ("suspended solids produced within the asset (algae, detritus)", "Solids from detritus"),
          "tn": ("nitrogen released or fixed within the asset", "Nitrogen release"),
          "tp": ("phosphorus released within the asset", "Phosphorus release"),
          "nh3n": ("ammonia released by mineralisation within the asset", "Ammonia release"),
          "fc": ("fecal coliform input from wildlife within the asset", "Wildlife coliform input")}
SED = {"tss": "settled sediment dry solids", "codcr": "COD bound in settled sediment",
       "tn": "nitrogen bound in settled sediment", "tp": "phosphorus bound in settled sediment"}
# forebay: settled fractions -> sediment stock -> annual dredging (end of November)
for x in CONS:
    r = R["forebay"][x]
    if x in SED:
        add_stock("forebay", x + "_sed", SYS[x], SED[x], SHORT[x] + " in sediment", R_DEC[x], R_DEC[x],
                  "dredged each year at end of November; 1 Jan and 31 Dec both hold December's deposit")
        add_flow("forebay", "sludge", x, SYS[x], SED[x] + " removed by annual dredging",
                 SHORT[x] + " in dredged sediment", r, "equals modelled annual settling in the forebay")
    elif r > 0:
        add_ex("forebay", "outflow", x + "_sink", SYS[x], SINK[x][0], SINK[x][1], r, M_MODEL)
# wetlands
harvest_dm = {}
for u in ["aerated", "brick", "fws"]:
    H = HARVEST[u]
    dm = UNITS[u]["area"] * H["cover"] * H["yield_"]
    harvest_dm[u] = dm
    add_flow(u, "compost", "biomass", "biomass", "harvested emergent plant shoots, dry matter",
             "Harvested plant biomass", dm, "planted area x assumed harvestable yield")
    add_ex(u, "inflow", "npp", "biomass", "net primary production of harvestable shoots", "Shoot growth",
           dm, "set equal to the annual harvest")
    add_stock(u, "biomass", "biomass", "standing emergent shoot dry matter after the winter cut",
              "Standing plant biomass", 0.2 * dm, 0.2 * dm, "assumed 20 % stubble left after harvest")
    for x in CONS:
        r = R[u][x]
        if r < 0:
            add_ex(u, "inflow", x + "_src", SYS[x], SOURCE[x][0], SOURCE[x][1], -r, M_MODEL)
            continue
        if x in ("tn", "tp"):
            content = N_CONTENT if x == "tn" else P_CONTENT
            hv = min(dm * content, HARVEST_CAP * r)
            add_flow(u, "compost", x, SYS[x], QN[x] + " exported in harvested plants",
                     SHORT[x] + " in harvested plants", hv,
                     "min(yield x tissue content, 60 % of modelled net removal)")
            rest = r - hv
            if x == "tn":
                add_ex(u, "outflow", "tn_sink", SYS[x], SINK[x][0], SINK[x][1], rest,
                       "modelled net removal minus harvest export")
            else:
                cap = None
                name = "phosphorus retained in bed media, biofilm and accreted sediment"
                if u == "brick":
                    cap = UNITS[u]["area"] * UNITS[u]["depth"] * MEDIA_BULK * BRICK_SHARE * BRICK_P_CAP
                    name = "phosphorus sorbed on crushed-brick media"
                add_stock(u, "tp_ret", SYS[x], name, "Retained phosphorus", (STOCK_YEAR - 1) * rest,
                          STOCK_YEAR * rest, "linear accumulation of modelled retention; year %d after commissioning" % STOCK_YEAR,
                          capacity=cap)
        elif x == "tss":
            add_stock(u, "tss_ret", SYS[x], "solids retained in bed pores or bottom sediment",
                      "Retained solids", (STOCK_YEAR - 1) * r, STOCK_YEAR * r,
                      "linear accumulation of modelled retention (no mineralisation credited); year %d" % STOCK_YEAR)
        else:
            add_ex(u, "outflow", x + "_sink", SYS[x], SINK[x][0], SINK[x][1], r, M_MODEL)
# filter house sinks
for x in CONS:
    add_ex("filter", "outflow", x + "_sink", SYS[x], SINK[x][0] if x in SINK else x,
           SINK[x][1] if x in SINK else x, ann(lambda mo: mo["filter"]["sink"][x]), M_MODEL)

# irrigation network: water is evapotranspired by the planting; constituents stay in the soil
for k in keys:
    v = ann(lambda mo: mo["filter"]["prod"][k] * mo["irr_share"])
    if k == "water":
        add_ex("irrig", "outflow", "et", "water", "irrigation water evapotranspired by park planting",
               "Planting evapotranspiration", v, "all applied irrigation assumed consumed (deficit irrigation)")
    elif k in ("tn", "tp", "tss"):
        add_stock("irrig", k + "_soil", SYS[k], QN[k] + " retained in irrigated planting soil", SHORT[k] + " in planting soil",
                  (STOCK_YEAR - 1) * v, STOCK_YEAR * v, "linear accumulation of the applied load; year %d" % STOCK_YEAR)
    else:
        add_ex("irrig", "outflow", k + "_sink", SYS[k], SINK[k][0].replace("within the asset", "in irrigated soil"), SINK[k][1], v,
               "all applied load assumed transformed in the soil")

# --- coagulant iron
fe = ann(lambda mo: mo["filter"]["inflow"]["water"]) * FE_DOSE / 1000.0
fe_dec = months[11]["filter"]["inflow"]["water"] * FE_DOSE / 1000.0
FE_M = "dose 2 mg Fe/L x annual filter inflow"
add_flow("chem", "filter", "iron", "coagulant-iron", "iron delivered as ferric chloride coagulant", "Ferric coagulant (as Fe)", fe, FE_M)
add_flow("filter", "forebay", "iron", "coagulant-iron", "iron hydroxide floc in backwash return", "Iron floc in backwash", fe, FE_M)
add_flow("forebay", "sludge", "iron", "coagulant-iron", "iron in dredged sediment", "Iron in dredged sediment", fe, FE_M)
add_stock("forebay", "iron_sed", "coagulant-iron", "iron held in settled sediment", "Iron in sediment", fe_dec, fe_dec,
          "dredged each year at end of November; holds December's deposit")

# --- energy
q_year = ann(lambda mo: mo["river"]["water"])
e_intake = q_year * 9810.0 * H_INTAKE / PUMP_ETA / 3.6e9
qf_year = ann(lambda mo: mo["filter"]["inflow"]["water"])
e_filter = qf_year * 9810.0 * H_FILTER / PUMP_ETA / 3.6e9 + qf_year * (UV_KWH_M3 + BACKWASH_KWH_M3) / 1000.0
o2_month = [(mo["aerated"]["inflow"]["bod5"] + mo["aerated"]["dep"]["bod5"] - mo["aerated"]["out"]["bod5"])
            + 4.57 * (mo["aerated"]["inflow"]["nh3n"] + mo["aerated"]["dep"]["nh3n"] - mo["aerated"]["out"]["nh3n"])
            for mo in months]
o2_peak = max(o / d for o, d in zip(o2_month, DAYS))            # kg O2/day
air_m3_d = o2_peak * O2_SAFETY / (SOTE * 0.2784)                 # 0.2784 kg O2 per m3 air
blower_kw = air_m3_d / 86400.0 * BLOWER_DP / BLOWER_ETA / 1000.0
e_blower = blower_kw * 8760.0 / 1000.0
o2_supply = air_m3_d * SOTE * 0.2784
for dst, e, what, m in [("pump", e_intake, "intake lift pumps", "rho g Q H / eta, H = 5.5 m, eta = 0.65"),
                        ("aerated", e_blower, "bed aeration blowers", "air for 3 x peak-month oxygen demand at 4 % transfer, 25 kPa, eta = 0.60, continuous"),
                        ("filter", e_filter, "filter lift pumps, ozone generator and backwash", "rho g Q H / eta with H = 4.5 m, plus 2 mg/L ozone at 15 kWh/kg and 0.002 kWh/m3 backwash")]:
    add_flow("grid", dst, "elec", "energy", "electricity supplied to " + what, "Electricity", e, m)
    add_ex(dst, "outflow", "heat", "energy", "electricity dissipated as heat and hydraulic losses", "Dissipated heat", e,
           "equal to electricity supplied (no energy stored)")
e_total = e_intake + e_blower + e_filter

# ---------------------------------------------------------- derived checks ---
vol_tot = sum(UNITS[u]["area"] * UNITS[u]["depth"] * UNITS[u]["porosity"] for u in TRAIN)
hrt = {u: UNITS[u]["area"] * UNITS[u]["depth"] * UNITS[u]["porosity"] / Q_DESIGN for u in TRAIN}
hlr = {u: Q_DESIGN / UNITS[u]["area"] for u in TRAIN}
net_area = sum(U["area"] for U in UNITS.values()) + sum(OTHER_AREAS.values())
gross_area = net_area * LAND_FACTOR
brick_cap = UNITS["brick"]["area"] * UNITS["brick"]["depth"] * MEDIA_BULK * BRICK_SHARE * BRICK_P_CAP
brick_tp_ret = [s for s in stocks if s["id"] == "s_brick_tp_ret"][0]
brick_rate = brick_tp_ret["closing"] - brick_tp_ret["opening"]
darcy_capacity = BRICK_K_DESIGN * BRICK_GRADIENT * BRICK_CELLS * BRICK_CELL_W * UNITS["brick"]["depth"]
pore_solids = [s for s in stocks if s["id"] == "s_aerated_tss_ret"][0]
tss_rate_aer = (pore_solids["closing"] - pore_solids["opening"]) / UNITS["aerated"]["area"]   # kg/m2/yr
out_water = ann(lambda mo: mo["filter"]["prod"]["water"])
fwm = {x: to_conc(x, ann(lambda mo: mo["filter"]["prod"][x]), out_water) for x in CONS}

# design history and sensitivity (not exported to the graph)
u1 = copy.deepcopy(UNITS)
u1["aerated"]["area"] = 16000.0
u1["aerated"]["pkc"]["nh3n"] = (50.0, 1.05, 0.0, 2)      # passive unsaturated VF bed, no blowers
u1["aerated"]["pkc"]["bod5"] = (56.0, 1.0, 2.0, 2)
u1["filter"]["frac"]["tp"] = 0.15                         # plain biofiltration, no ferric dose
u1["filter"]["frac"]["codcr"] = 0.20                      # UV + biofilter, no ozone
W_iter1 = worst(simulate(units=u1))
u2 = copy.deepcopy(UNITS)
u2["filter"]["frac"]["tp"] = 0.15
u2["filter"]["frac"]["codcr"] = 0.20
u2["aerated"]["area"] = 16000.0
W_iter2 = worst(simulate(units=u2))
u4 = copy.deepcopy(UNITS)
u4["aerated"]["area"] = 16000.0                           # iteration 4: ozone added, aerated beds still 16,000 m2
W_iter4 = worst(simulate(units=u4))
W_iter4_k = worst(simulate(units=u4, k_scale=0.6))
u3 = copy.deepcopy(UNITS)
u3["aerated"]["area"] = 16000.0
u3["filter"]["frac"]["codcr"] = 0.20
W_iter3 = worst(simulate(units=u3))
PESS = dict(k_scale=0.6, cstar_scale=1.5, frac_scale=0.7)
W_pess = worst(simulate(**PESS))
pass_pess = passes(W_pess)
lo, hi = 100.0, Q_DESIGN
if all(pass_pess.values()):
    q_pess = Q_DESIGN
elif not all(passes(worst(simulate(q_day=lo, **PESS))).values()):
    q_pess = None
else:
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if all(passes(worst(simulate(q_day=mid, **PESS))).values()):
            lo = mid
        else:
            hi = mid
    q_pess = lo

ONE = {}
for nm, kw in [("rate_constants_x0.6", dict(k_scale=0.6)), ("background_conc_x1.5", dict(cstar_scale=1.5)),
               ("fixed_removal_fractions_x0.7", dict(frac_scale=0.7))]:
    w_ = worst(simulate(**kw))
    ONE[nm] = {"worst_month_effluent": w_, "pass": passes(w_)}

results = {
    "design_flow_m3_per_day": Q_DESIGN,
    "influent_mg_per_L": C_RIVER, "grade_II_limits": GRADE_II,
    "monthly": [{"month": MONTHS[i], "t_water_C": mo["t_water"],
                 "effluent": mo["conc_out"], "do_mg_per_L": mo["do_out"],
                 "stage_outlets": mo["conc_stage"]} for i, mo in enumerate(months)],
    "worst_month_effluent": W, "pass": PASS,
    "annual_flow_weighted_effluent": fwm,
    "tn_informational": {"worst_month_mg_per_L": W["tn"], "lake_grade_II_limit": GRADE_II["tn"],
                         "meets_lake_limit": W["tn"] <= GRADE_II["tn"]},
    "hydraulics": {"hrt_days": hrt, "hrt_total_days": vol_tot / Q_DESIGN, "hlr_m_per_day": hlr,
                   "brick_darcy_capacity_m3_per_day": darcy_capacity},
    "land": {"net_asset_area_m2": net_area, "gross_area_m2": gross_area,
             "share_of_site": gross_area / SITE_AREA},
    "phosphorus_media": {"capacity_kg": brick_cap, "retention_kg_per_year": brick_rate,
                         "life_years": brick_cap / brick_rate},
    "aeration": {"o2_demand_peak_kg_per_day": o2_peak, "o2_supply_kg_per_day": o2_supply,
                 "air_m3_per_day": air_m3_d, "blower_kW": blower_kw},
    "clogging": {"aerated_bed_solids_kg_per_m2_year": tss_rate_aer},
    "energy": {"intake_MWh": e_intake, "blowers_MWh": e_blower, "filter_house_MWh": e_filter,
               "total_MWh": e_total, "kWh_per_m3_treated": e_total * 1000.0 / out_water,
               "tCO2_per_year": e_total * GRID_EF},
    "removed_kg_per_year": R,
    "design_history": {"iteration1_passive_beds_no_ferric": W_iter1,
                       "iteration2_aerated_beds_no_ferric": W_iter2,
                       "iteration3_aerated_beds_ferric_uv_no_ozone": W_iter3,
    "iteration4_ozone_16000m2_aerated": W_iter4,
                       "iteration4_with_rate_constants_x0.6": W_iter4_k},
    "sensitivity_one_at_a_time": ONE,
    "sensitivity_pessimistic": {"scales": PESS, "worst_month_effluent": W_pess, "pass": pass_pess,
                                "max_compliant_flow_m3_per_day": q_pess},
}

# ------------------------------------------------------------------ export ---
MODEL_ID = {"Input": "dtmi:com:example:InputTwin;2", "Process": "dtmi:com:example:ProcessTwin;2",
            "Output": "dtmi:com:example:OutputTwin;2"}
BID = P + "boundary"
twins, rels = [], []
for key, (dt, role, name, dn, system, onsite) in TW.items():
    tw = {"$dtId": dt, "$metadata": {"$model": MODEL_ID[role]}, "name": name, "displayName": dn,
          "system": system}
    st = {s["id"]: {"quantityName": s["qn"], "displayName": s["dn"], "opening": float(s["opening"]),
                    "closing": float(s["closing"]), "unit": sunit(s["system"])}
          for s in stocks if s["asset"] == key}
    if st:
        tw["stock"] = st
    twins.append(tw)
    if onsite:
        rels.append({"$relationshipId": "c_site_" + key, "$sourceId": TW["site"][0], "$targetId": dt,
                     "$relationshipName": "spatiallyContains"})
twins.append({
    "$dtId": BID, "$metadata": {"$model": "dtmi:com:example:SpatiotemporalBoundary;2"},
    "spaceExtent": "14 ha former industrial riverfront site, from the river bank intake to the outfall; humid subtropical climate",
    "period": "Design operating year %d after commissioning, 1 January to 31 December (365 days), at 2,400 m3/day" % STOCK_YEAR,
    "isEnvironment": True,
    "stockIds": {s["id"]: True for s in stocks},
    "flowIds": {f["id"]: True for f in flows},
    "boundarySystemDefinition": {"water": {"flowUnit": "m3/year", "stockUnit": "m3", "flowToStockFactor": 1.0}},
})
rels.append({"$relationshipId": "b_site_boundary", "$sourceId": TW["site"][0], "$targetId": BID,
             "$relationshipName": "boundedBy"})
for f in flows:
    rels.append({"$relationshipId": "r_" + f["id"][2:], "$sourceId": TW[f["src"]][0], "$targetId": TW[f["dst"]][0],
                 "$relationshipName": "flowsTo",
                 "name": "%s from %s to %s" % (f["qn"], TW[f["src"]][3], TW[f["dst"]][3]),
                 "system": f["system"],
                 "flow": {f["id"]: {"quantityName": f["qn"], "displayName": f["dn"], "value": float(f["value"]),
                                    "unit": funit(f["system"])}}})
for e in exchs:
    rels.append({"$relationshipId": e["id"], "$sourceId": BID, "$targetId": TW[e["asset"]][0],
                 "$relationshipName": "boundaryExchange", "direction": e["direction"], "system": e["system"],
                 "quantityName": e["qn"], "displayName": e["dn"], "value": float(e["value"]),
                 "unit": funit(e["system"])})
with open(os.path.join(OUT, "model.json")) as fh:
    models = json.load(fh)
graph = {"digitalTwinsFileInfo": {"fileVersion": "1.0.0"}, "digitalTwinsModels": models,
         "digitalTwinsGraph": {"digitalTwins": twins, "relationships": rels}}

systems_other = sorted({f["system"] for f in flows} | {e["system"] for e in exchs} - {"water"})
ledger = {
    "design": "Industrial riverfront water system (river water Grade V to Grade II)",
    "idPrefix": P,
    "period": {"description": "design operating year %d after commissioning" % STOCK_YEAR, "days": 365,
               "basis": "full design throughput of 2,400 m3/day every day; monthly steady state"},
    "requestedSystem": "water",
    "systemUnits": {s: {"flowUnit": funit(s), "stockUnit": sunit(s), "flowToStockFactor": 1.0,
                        "note": "supporting system"} for s in systems_other if s != "water"},
    "systemNotes": [
        "water-nh3n is a subset of water-tn and water-bod5 a subset of water-codcr; they are balanced separately and never added together.",
        "Iron hydroxide floc (about 1.9 kg solids per kg Fe) is tracked only in coagulant-iron, not added to water-tss.",
        "Liner seepage carries under 0.3 % of each constituent load; that mass is lumped into the in-asset sink or retention term.",
    ],
    "schemaLimitations": [
        "Non-conservative quantities (BOD5, COD, NH3-N, fecal coliform) are consumed or produced inside assets. The schema has no transformation record, so each sink or source is recorded as a boundaryExchange on the asset with a quantityName saying so. Required extension: a per-twin 'transformation' map (quantity, value, unit, direction).",
        "Stock capacities, concentrations and monthly values have no schema field; they are recorded in this ledger (stocks[].capacity, kpis) and results/calc_results.json.",
        "Dissolved oxygen is a concentration KPI, not an accounted mass flow; it is recorded under kpis only.",
    ],
    "stocks": {s["id"]: {"asset": TW[s["asset"]][0], "system": s["system"], "unit": sunit(s["system"]),
                         "opening": s["opening"], "closing": s["closing"], "openingAt": "1 January",
                         "closingAt": "31 December", "capacity": s["capacity"], "basis": s["method"]}
               for s in stocks},
    "flows": {f["id"]: {"relationshipId": "r_" + f["id"][2:], "from": TW[f["src"]][0], "to": TW[f["dst"]][0],
                        "system": f["system"], "value": f["value"], "unit": funit(f["system"]),
                        "timeBasis": "total over the 365-day period", "basis": f["method"],
                        "boundaryStatus": "crosses boundary" if (TW[f["src"]][5] is False or TW[f["dst"]][5] is False) else "internal"}
              for f in flows},
    "exchanges": {e["id"]: {"asset": TW[e["asset"]][0], "direction": e["direction"], "system": e["system"],
                            "value": e["value"], "unit": funit(e["system"]),
                            "timeBasis": "total over the 365-day period", "basis": e["method"]} for e in exchs},
    "kpis": {
        "goal": "Outlet water meets GB 3838-2002 Grade II in every month at 2,400 m3/day with Grade V influent",
        "worstMonthEffluent": {x: {"value": W[x], "limit": GRADE_II[x], "unit": "CFU/L" if x == "fc" else "mg/L",
                                   "pass": bool(PASS[x])} for x in GOAL_PARAMS + ["codmn", "do"]},
        "totalNitrogenInformational": results["tn_informational"],
        "energy_kWh_per_m3": results["energy"]["kWh_per_m3_treated"],
        "landShareOfSite": results["land"]["share_of_site"],
        "robustnessPessimistic": {"scales": PESS, "pass": pass_pess, "worstMonthEffluent": W_pess},
    },
    "unresolved": [
        {"id": "u_flood_exchange", "asset": TW["fws"][0], "direction": "inflow", "system": "water", "quantity": "river flood overtopping volume", "unit": "m3/year", "reason": "no river stage or flood-frequency data in the brief; flood protection level of the cells is untested"},
        {"id": "u_toxics", "asset": TW["river_up"][0], "direction": "inflow", "system": "water", "quantity": "metals, oils, phenols and the other GB 3838 Table 1 items not modelled", "unit": "kg/year", "reason": "brief gives only the overall grade; these items are assumed already within Grade II in the river and are not treated or checked"},
        {"id": "u_soil_exchange", "asset": TW["site"][0], "direction": "inflow", "system": "water", "quantity": "contaminant release from former industrial soils into the lined cells", "unit": "kg/year", "reason": "no site investigation data; liner assumed to isolate cells from soil and groundwater"},
        {"id": "u_ghg", "asset": TW["fws"][0], "direction": "outflow", "system": "water", "quantity": "CH4 and N2O emitted by wetlands", "unit": "kg/year", "reason": "no defensible emission factor chosen; only grid-electricity CO2 is estimated"},
        {"id": "u_runoff", "asset": TW["fws"][0], "direction": "inflow", "system": "water", "quantity": "site stormwater runoff entering treatment cells", "unit": "m3/year", "reason": "cells are bunded and assumed to receive only direct rainfall; site drainage is outside this design"},
        {"id": "u_cost", "asset": TW["site"][0], "direction": "inflow", "system": "economy", "quantity": "capital and operating cost", "unit": "CNY", "reason": "no cost data used; only energy use is quantified"},
    ],
}
for name, obj in [("graph.json", graph), ("ledger.json", ledger), ("results/calc_results.json", results)]:
    with open(os.path.join(OUT, name), "w") as fh:
        json.dump(obj, fh, indent=1, allow_nan=False)

if __name__ == "__main__":
    print("worst-month effluent:", {k: round(v, 3) for k, v in W.items()})
    print("pass:", PASS)
    print("flow-weighted:", {k: round(v, 3) for k, v in fwm.items()})
    print("iter1:", {k: round(v, 3) for k, v in W_iter1.items()})
    print("iter2:", {k: round(v, 3) for k, v in W_iter2.items()})
    print("iter3:", {k: round(v, 3) for k, v in W_iter3.items()})
    print("iter4:", {k: round(v, 3) for k, v in W_iter4.items()}, "k x0.6 nh3n", round(W_iter4_k["nh3n"], 3))
    for nm, o in ONE.items():
        print(nm, {k: round(v, 3) for k, v in o["worst_month_effluent"].items()}, [k for k, v in o["pass"].items() if not v])
    print("pessimistic:", {k: round(v, 3) for k, v in W_pess.items()}, pass_pess, q_pess)
    for k in ["hydraulics", "land", "phosphorus_media", "aeration", "clogging", "energy"]:
        print(k, results[k])
    print("removed", {u: {x: round(v, 1) for x, v in r.items()} for u, r in R.items()})
    print(len(twins), "twins", len(rels), "relationships", len(flows), "flows", len(exchs), "exchanges", len(stocks), "stocks")
