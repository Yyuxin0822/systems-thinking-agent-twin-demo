#!/usr/bin/env python3
"""Desert floodplain habitat system - design calculation and Azure Digital Twins export.

Run:  python3 design.py     (writes graph.json and ledger.json next to this file)
Then: python3 check.py      (independent checks on the exported files)

Every number below is either a labelled design assumption (see ASSUMPTIONS) or is
calculated from those assumptions. No site survey, monitoring data or simulation
model was available; nothing here is measured.
"""
import json, math, os, random, shutil
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
PFX = "dfh-"
YEARS = ["2027-10-01/2028-09-30", "2028-10-01/2029-09-30", "2029-10-01/2030-09-30"]
PERIOD = "2027-10-01/2030-09-30"

# --------------------------------------------------------------------------
# 1. Assumptions (all labelled; none measured on a real site)
# --------------------------------------------------------------------------
BASE = dict(
    ET0=1.90,            # m/yr reference evapotranspiration, hot desert (BWh)
    P=0.09,              # m/yr precipitation
    E_pond=2.20,         # m/yr open-water evaporation
    EC_iw=1.10,          # dS/m river water salinity
    TDS=0.64,            # kg salt per m3 per dS/m
    SP_vol=0.56,         # m3 saturation-paste water per m3 soil (SP 40 % x bulk density 1.4)
    k_leach=0.15,        # Hoffman leaching coefficient, intermittent ponding on loam
    leach_evap=0.10,     # share of leaching water evaporated while ponded
    cw_factor=2.0,       # soil-water salinity at field capacity / saturation-extract salinity
    ec_cv=0.40,          # spatial coefficient of variation of root-zone ECe inside a block
    net_loss=0.03,       # irrigation network leak and flush loss, share of network inflow
    pond_area=1500.0,    # m2 lined regulating pond surface
    pond_cap=3000.0,     # m3 pond capacity
    pond_close=2400.0,   # m3 pond level at period close (80 % full); opening 0 (not yet built)
    eta_pump=0.60,       # wire-to-water efficiency
    H_lift=8.0, H_flood=4.0, H_drip=30.0,   # m total dynamic head: river lift, flood booster, drip booster
    Q_lift=420.0, Q_flood=400.0, Q_drip=120.0,  # m3/h installed pump capacities
    pv_kwp=52.0, pv_yield=1800.0,            # kWp array; kWh/kWp/yr AC yield
    pv_day_summer=6.2, pv_day_winter=3.9,    # kWh/kWp/day AC yield, June and December-January
    pv_poa=2350.0, pv_eff=0.21,              # kWh/m2/yr plane-of-array irradiation; module efficiency
    sun_h_summer=8.0, sun_h_winter=5.0,      # h/day of pumping on direct solar drive
    month_peak=0.135,    # share of annual ET0 in the peak month (June or July)
    leach_days=75,       # Dec 1 - Feb 13 leaching window (blocks A, B, D)
    sc_cover_ha=95.0, sc_removed_ha=86.0, sc_retained_ha=9.0,
    sc_t_ha=22.0,        # t dry matter/ha saltcedar removed (tops and root crowns)
    sc_growth_retained=1.5,  # t DM/ha/yr net growth on the retained 9 ha
    sc_resprout_close=0.10,  # t DM/ha resprout biomass standing on cleared ground at close
    mulch_t_plant=0.0165,    # t DM wood-chip mulch per woody plant (1.5 m2 ring, 5 cm, 0.22 t/m3)
    mulch_decay=0.10,        # share of mulch decomposed per year
    fence_m=6340.0, fence_kg_m=2.9,   # perimeter of the 127 ha planted enclosure; woven wire + posts
    cage_kg=1.2, shelter_kg=0.12,     # steel beaver cage per riparian tree; mesh shelter per container plant
    yard_cull=0.02,      # share of nursery deliveries culled in the hardening yard
)

# zones: area ha, root-zone depth m, opening ECe dS/m, post-leach ECe target (None = fixed water depth),
# planting-zone share of block area, irrigation method, leaching fraction, plants/ha,
# capillary rise m/yr over the block, groundwater EC, opening and closing soil moisture (m3/m3),
# depth to groundwater (m, description only)
ZONES = {
    "a": dict(name="Cottonwood-willow gallery forest block", short="Cottonwood-willow forest",
              area=22.0, ds=0.9, ec0=6.0, target=2.0, dw_fixed=None, fp=1.0, method="flood", LF=0.25,
              density=600, cap=0.020, ec_gw=4.0, th0=0.10, th1=0.22, dtw="1.0-2.0",
              kc=[0.35, 0.60, 0.85], canopy=None, gw=[0.30, 0.60, 0.85]),
    "b": dict(name="Mesquite bosque block", short="Mesquite bosque",
              area=45.0, ds=0.9, ec0=12.0, target=5.0, dw_fixed=None, fp=0.30, method="drip", LF=0.15,
              density=550, cap=0.0, ec_gw=6.0, th0=0.08, th1=0.22, dtw="2.0-3.5",
              kc=[0.8, 0.8, 0.8], canopy=[1.5, 3.0, 5.0], gw=[0.0, 0.30, 0.60]),
    "c": dict(name="Saltbush scrub block", short="Saltbush scrub",
              area=50.0, ds=0.9, ec0=22.0, target=None, dw_fixed=0.30, fp=0.15, method="drip", LF=0.15,
              density=500, cap=0.0, ec_gw=8.0, th0=0.08, th1=0.22, dtw=">3.5",
              kc=[0.5, 0.5, 0.35], canopy=[1.0, 2.0, 3.0], gw=[0.0, 0.15, 0.40]),
    "d": dict(name="Saltgrass-bulrush wet meadow block", short="Saltgrass wet meadow",
              area=10.0, ds=0.4, ec0=15.0, target=6.0, dw_fixed=None, fp=1.0, method="flood", LF=0.25,
              density=2000, cap=0.060, ec_gw=5.0, th0=0.25, th1=0.32, dtw="0.3-0.8",
              kc=[0.70, 0.80, 0.80], canopy=None, gw=[0.60, 0.80, 0.90]),
}
OTHER_AREA = {"retained saltcedar strip (phase 2, bird refuge)": 9.0,
              "access tracks, pond, yard, PV array, river-bank setback": 6.0}
INFRA_FOOTPRINT_HA = {"pond and berm": 0.25, "PV array": 0.05, "hardening yard": 0.30,
                      "access tracks 6 km x 5 m": 3.0}

# species: share of the block's plants, stock type, salinity survival thresholds
# (survival multiplier 1 at ECe <= lo, falling linearly to 0 at ECe >= hi; dS/m)
SPECIES = {
    "a": [("Fremont cottonwood (Populus fremontii)", 0.30, "tree", 3.0, 10.0),
          ("Goodding willow (Salix gooddingii)", 0.35, "tree", 4.0, 12.0),
          ("Coyote willow (Salix exigua)", 0.15, "tree", 4.0, 12.0),
          ("Mule-fat (Baccharis salicifolia)", 0.20, "tallpot", 6.0, 18.0)],
    "b": [("Honey mesquite (Prosopis glandulosa)", 0.25, "tallpot", 8.0, 25.0),
          ("Screwbean mesquite (Prosopis pubescens)", 0.30, "tallpot", 12.0, 35.0),
          ("Quailbush (Atriplex lentiformis)", 0.20, "tallpot", 18.0, 50.0),
          ("Wolfberry (Lycium andersonii)", 0.15, "tallpot", 10.0, 30.0),
          ("Arrowweed (Pluchea sericea)", 0.10, "tallpot", 12.0, 35.0)],
    "c": [("Four-wing saltbush (Atriplex canescens)", 0.35, "tallpot", 14.0, 40.0),
          ("Quailbush (Atriplex lentiformis)", 0.35, "tallpot", 18.0, 50.0),
          ("Alkali sacaton (Sporobolus airoides)", 0.20, "tallpot", 14.0, 40.0),
          ("Iodine bush (Allenrolfea occidentalis)", 0.10, "tallpot", 40.0, 100.0)],
    "d": [("Saltgrass (Distichlis spicata)", 0.60, "plug", 25.0, 70.0),
          ("Alkali bulrush (Bolboschoenus maritimus)", 0.25, "plug", 12.0, 35.0),
          ("Baltic rush (Juncus balticus)", 0.15, "plug", 10.0, 30.0)],
}

# annual mortality hazards (probability of death in year 1, 2, 3 after planting)
HAZ = dict(
    base=dict(tallpot=[0.04, 0.015, 0.01], pole=[0.10, 0.02, 0.01], plug=[0.05, 0.01, 0.005]),
    herb=dict(protected=dict(woody=[0.005] * 3, plug=[0.01, 0.005, 0.005]),
              open=dict(woody=[0.10, 0.05, 0.03], plug=[0.05, 0.02, 0.01])),
    irr=dict(flood=[0.005] * 3, drip_dual=[0.01, 0.005, 0.01], drip_single=[0.03, 0.02, 0.02]),
    flood=dict(a=0.01, b=0.002, c=0.0, d=0.01),   # expected annual loss to river flood scour
    comp=0.005,                                    # saltcedar resprouts, weeds, herbicide drift
)

SCENARIOS = {
    "rev0": dict(label="Rev 0: clear saltcedar, plant, single-emitter drip; no leaching, unrooted poles, no exclusion",
                 leach=False, a_target=None, tree_stock="pole", protected=False, reliable=False),
    "rev1": dict(label="Rev 1: + pre-plant leaching (block A to 3 dS/m), exclusion fence and shelters",
                 leach=True, a_target=3.0, tree_stock="pole", protected=True, reliable=False),
    "rev2": dict(label="Rev 2 (final): + block A leached to 2 dS/m, rooted tall-pot trees, dual emitters with soil-moisture telemetry",
                 leach=True, a_target=2.0, tree_stock="tallpot", protected=True, reliable=True),
}
FINAL = "rev2"
SIZING_REVISIONS = ["First sizing pass used a 100 m3/h drip booster and a 48 kWp array: check DRIP-Q failed (840 m3 peak-day drip demand against 800 m3 in 8 h). "
                    "The booster was raised to 120 m3/h and the array to 52 kWp so that PV-KW still passes with all three pumps running."]
ND = NormalDist()
QGRID = [ND.inv_cdf((i + 0.5) / 41) for i in range(41)]


def f_salt(mean_ec, lo, hi, cv):
    """Expected survival multiplier over a lognormal spatial distribution of ECe."""
    s = math.sqrt(math.log(1 + cv * cv))
    mu = math.log(mean_ec) - s * s / 2
    tot = 0.0
    for z in QGRID:
        ec = math.exp(mu + s * z)
        tot += 1.0 if ec <= lo else (0.0 if ec >= hi else (hi - ec) / (hi - lo))
    return tot / len(QGRID)


def run(P, scen, haz=HAZ, tol_scale=1.0, ec0_scale=1.0):
    """Full three-year calculation for one scenario. Returns a dict of results."""
    R = dict(zones={})
    conc_w = P["EC_iw"] * P["TDS"] / 1000.0          # t salt per m3 river water
    # ---- water demand per block -------------------------------------------
    for z, Z in ZONES.items():
        A = Z["area"] * 1e4
        Ap = A * Z["fp"]
        n = round(Z["area"] * Z["density"])
        ec0 = Z["ec0"] * ec0_scale
        if Z["canopy"] is None:
            etp = [Z["kc"][y] * P["ET0"] * A for y in range(3)]
        else:
            etp = [Z["kc"][y] * P["ET0"] * Z["canopy"][y] * n for y in range(3)]
        irr = [(1 - Z["gw"][y]) * etp[y] / (1 - Z["LF"]) for y in range(3)]
        fill = Ap * Z["ds"] * (Z["th1"] - Z["th0"])
        target = Z["target"]
        if z == "a" and scen["a_target"]:
            target = scen["a_target"]
        if scen["leach"]:
            dw = Z["dw_fixed"] if Z["dw_fixed"] else P["k_leach"] * Z["ds"] / (target / ec0)
            ec_post = ec0 * P["k_leach"] * Z["ds"] / dw
            leach = dw * Ap
            l_evap = P["leach_evap"] * leach
            l_drain = leach - l_evap - fill
        else:
            dw = fill / Ap
            ec_post, leach, l_evap, l_drain = ec0, fill, 0.0, 0.0
        R["zones"][z] = dict(n=n, A=A, Ap=Ap, etp=etp, irr=irr, fill=fill, dw=dw, ec0=ec0, ec_post=ec_post,
                             leach=leach, l_evap=l_evap, l_drain=l_drain)
    # ---- water chain: network, pond, pump ---------------------------------
    deliv = [sum(r["irr"][y] for r in R["zones"].values()) + (sum(r["leach"] for r in R["zones"].values()) if y == 0 else 0)
             for y in range(3)]
    net_in = [d / (1 - P["net_loss"]) for d in deliv]
    net_loss = [net_in[y] - deliv[y] for y in range(3)]
    pond_evap = [P["E_pond"] * P["pond_area"]] * 3
    pond_rain = [P["P"] * P["pond_area"]] * 3
    pond_d = [P["pond_close"], 0.0, 0.0]
    pump = [net_in[y] + pond_evap[y] - pond_rain[y] + pond_d[y] for y in range(3)]
    salt_pump = [pump[y] * conc_w for y in range(3)]
    conc_out = [salt_pump[y] / (net_in[y] + pond_d[y]) for y in range(3)]   # well-mixed pond, annual
    salt_pond_d = [conc_out[y] * pond_d[y] for y in range(3)]
    salt_net_in = [conc_out[y] * net_in[y] for y in range(3)]
    salt_net_loss = [conc_out[y] * net_loss[y] for y in range(3)]
    R["chain"] = dict(deliv=deliv, net_in=net_in, net_loss=net_loss, pond_evap=pond_evap, pond_rain=pond_rain,
                      pond_d=pond_d, pump=pump, salt_pump=salt_pump, conc_out=conc_out, salt_pond_d=salt_pond_d,
                      salt_net_in=salt_net_in, salt_net_loss=salt_net_loss)
    # ---- energy -----------------------------------------------------------
    kwh = lambda H: 1000 * 9.81 * H / 3.6e6 / P["eta_pump"]      # kWh per m3
    flood_v, drip_v = [], []
    for y in range(3):
        fv = dv = 0.0
        for z, r in R["zones"].items():
            v = r["irr"][y] + (r["leach"] if y == 0 else 0)
            # block C basins are pre-leached through the drip laterals
            if ZONES[z]["method"] == "flood":
                fv += v
            else:
                dv += r["irr"][y]
                if y == 0:
                    if z == "c":
                        dv += r["leach"]
                    else:
                        fv += r["leach"]
        flood_v.append(fv / (1 - P["net_loss"]))
        drip_v.append(dv / (1 - P["net_loss"]))
    e_mwh = [(pump[y] * kwh(P["H_lift"]) + flood_v[y] * kwh(P["H_flood"]) + drip_v[y] * kwh(P["H_drip"])) / 1000 for y in range(3)]
    pv_area = P["pv_kwp"] / P["pv_eff"]
    poa = [pv_area * P["pv_poa"] / 1000] * 3
    R["energy"] = dict(e=e_mwh, poa=poa, pv_loss=[poa[y] - e_mwh[y] for y in range(3)], flood_v=flood_v, drip_v=drip_v,
                       pv_potential=P["pv_kwp"] * P["pv_yield"] / 1000, kwh_lift=kwh(P["H_lift"]),
                       kwh_flood=kwh(P["H_flood"]), kwh_drip=kwh(P["H_drip"]))
    # ---- block water and salt balances ------------------------------------
    for z, r in R["zones"].items():
        Z = ZONES[z]
        A, Ap = r["A"], r["Ap"]
        cs = P["TDS"] * P["SP_vol"] * Z["ds"] / 1000.0      # t salt per m2 per dS/m
        rain = [P["P"] * A] * 3
        capv = [Z["cap"] * A] * 3
        gw = [Z["gw"][y] * r["etp"][y] + capv[y] for y in range(3)]
        et = [r["etp"][y] + rain[y] + capv[y] + (r["l_evap"] if y == 0 else 0) for y in range(3)]
        drain = [Z["LF"] * r["irr"][y] + (r["l_drain"] if y == 0 else 0) for y in range(3)]
        irr_tot = [r["irr"][y] + (r["leach"] if y == 0 else 0) for y in range(3)]
        sw_open = A * Z["ds"] * Z["th0"]
        sw_close = sw_open + r["fill"]
        # salt: planting zone (managed) + interspace (unchanged)
        s_inter = (A - Ap) * cs * r["ec0"]
        s_p0 = Ap * cs * r["ec0"]
        s_post = Ap * cs * r["ec_post"]
        salt_in = [irr_tot[y] * conc_out[y] for y in range(3)]
        salt_cap = [capv[y] * Z["ec_gw"] * P["TDS"] / 1000 for y in range(3)]
        salt_out, ec_mean, ec_end, s = [], [], [], s_post
        for y in range(3):
            leach_in = r["leach"] * conc_out[0] if y == 0 else 0.0
            inn = salt_in[y] - leach_in + salt_cap[y]
            a = Z["LF"] * r["irr"][y] * P["cw_factor"] * P["TDS"] / 1000 / (cs * Ap)
            s_new = (s * (1 - a / 2) + inn) / (1 + a / 2)
            out = s + inn - s_new
            if y == 0:
                out += s_p0 + leach_in - s_post      # reclamation leaching export
            salt_out.append(out)
            ec_mean.append((s + s_new) / 2 / (cs * Ap))
            ec_end.append(s_new / (cs * Ap))
            s = s_new
        r.update(rain=rain, capv=capv, gwin=gw, et=et, drain=drain, irr_tot=irr_tot, sw_open=sw_open, sw_close=sw_close,
                 salt_open=s_p0 + s_inter, salt_close=s + s_inter, salt_in=salt_in, salt_cap=salt_cap, salt_out=salt_out,
                 ec_mean=ec_mean, ec_end=ec_end, ec_design=max(ec_mean))
    # ---- survival ---------------------------------------------------------
    tot = dict(n=0, cohort=0.0, repl_alive=0.0, installed=0.0)
    for z, r in R["zones"].items():
        Z = ZONES[z]
        best = max(SPECIES[z], key=lambda sp: sp[3])
        fs_best = f_salt(r["ec_design"], best[3] * tol_scale, best[4] * tol_scale, P["ec_cv"])
        sp_rows, zc, zr, zinst, d_c, d_r, rep = [], 0.0, 0.0, 0.0, [0.0] * 3, [0.0] * 3, [0.0] * 3
        for (nm, share, stock, lo, hi) in SPECIES[z]:
            st = scen["tree_stock"] if stock == "tree" else stock
            cls = "plug" if st == "plug" else "woody"
            hb = haz["herb"]["protected" if scen["protected"] else "open"][cls]
            hi_ = haz["irr"]["flood"] if Z["method"] == "flood" else haz["irr"]["drip_dual" if scen["reliable"] else "drip_single"]
            s_y = [(1 - haz["base"][st][y]) * (1 - hb[y]) * (1 - hi_[y]) * (1 - haz["flood"][z]) * (1 - haz["comp"]) for y in range(3)]
            fs = f_salt(r["ec_design"], lo * tol_scale, hi * tol_scale, P["ec_cv"])
            n0 = r["n"] * share
            # cohort: salt mortality falls in year 1
            c1 = n0 * s_y[0] * fs; c2 = c1 * s_y[1]; c3 = c2 * s_y[2]
            # replacements: year-1 deaths replaced at start of year 2, year-2 deaths at start of year 3;
            # replacements at salt-killed stations use the block's most tolerant species
            r2 = n0 - c1
            r2a = r2 * s_y[0] * fs_best; r2b = r2a * s_y[1]
            r3 = (c1 - c2) + (r2 - r2a)
            r3a = r3 * s_y[0] * fs_best
            alive_r = r2b + r3a
            sp_rows.append(dict(species=nm, share=share, stock=st, planted=n0, f_salt=fs, annual_survival=s_y,
                                cohort_alive=c3, cohort_survival=c3 / n0))
            zc += c3; zr += alive_r; zinst += n0 + r2 + r3
            d_c = [d_c[0] + n0 - c1, d_c[1] + c1 - c2, d_c[2] + c2 - c3]
            d_r = [d_r[0], d_r[1] + r2 - r2a, d_r[2] + (r2a - r2b) + (r3 - r3a)]
            rep = [0.0, rep[1] + r2, rep[2] + r3]
        r.update(species=sp_rows, cohort_alive=zc, repl_alive=zr, installed=zinst, deaths_c=d_c, deaths_r=d_r, repl=rep,
                 kpi_cohort=zc / r["n"], kpi_stocking=(zc + zr) / r["n"], kpi_all_installed=(zc + zr) / zinst)
        tot["n"] += r["n"]; tot["cohort"] += zc; tot["repl_alive"] += zr; tot["installed"] += zinst
    R["kpi"] = dict(planted=tot["n"], cohort_alive=tot["cohort"], repl_alive=tot["repl_alive"], installed=tot["installed"],
                    cohort_survival=tot["cohort"] / tot["n"], stocking=(tot["cohort"] + tot["repl_alive"]) / tot["n"],
                    survival_all_installed=(tot["cohort"] + tot["repl_alive"]) / tot["installed"])
    return R


def monte_carlo(n=4000, seed=20261228):
    rnd = random.Random(seed)
    out = []
    ln = lambda s: math.exp(rnd.gauss(0, s))
    for _ in range(n):
        P = dict(BASE)
        P["k_leach"] = rnd.triangular(0.10, 0.30, 0.15)
        P["ec_cv"] = rnd.triangular(0.25, 0.60, 0.40)
        sc = {k: ln(0.35) for k in ("base", "herb", "irr", "flood", "comp")}
        clip = lambda v: [min(0.9, x) for x in v]
        hz = dict(
            base={k: clip([x * sc["base"] for x in v]) for k, v in HAZ["base"].items()},
            herb={a: {k: clip([x * sc["herb"] for x in v]) for k, v in d.items()} for a, d in HAZ["herb"].items()},
            irr={k: clip([x * sc["irr"] for x in v]) for k, v in HAZ["irr"].items()},
            flood={k: min(0.9, v * sc["flood"]) for k, v in HAZ["flood"].items()},
            comp=min(0.9, HAZ["comp"] * sc["comp"]))
        # leaching depth is fixed by the design (central assumptions); the soil response is what varies
        out.append(run_fixed_design(P, hz, tol_scale=ln(0.20), ec0_scale=ln(0.25)))
    return out


_DESIGN_DW = {}


def run_fixed_design(P, hz, tol_scale, ec0_scale):
    """Monte Carlo draw: leaching water depths stay as designed, soil response varies."""
    saved = {z: (Z["target"], Z["dw_fixed"]) for z, Z in ZONES.items()}
    try:
        for z, Z in ZONES.items():
            Z["dw_fixed"] = _DESIGN_DW[z]
        r = run(P, SCENARIOS[FINAL], haz=hz, tol_scale=tol_scale, ec0_scale=ec0_scale)
    finally:
        for z, Z in ZONES.items():
            Z["target"], Z["dw_fixed"] = saved[z]
    return r["kpi"]["cohort_survival"], r["kpi"]["stocking"]


# --------------------------------------------------------------------------
# 2. Run scenarios
# --------------------------------------------------------------------------
RES = {k: run(BASE, s) for k, s in SCENARIOS.items()}
R = RES[FINAL]
for z in ZONES:
    _DESIGN_DW[z] = R["zones"][z]["dw"]
MC = monte_carlo()
mc_c = sorted(x[0] for x in MC); mc_s = sorted(x[1] for x in MC)
pct = lambda v, q: v[min(len(v) - 1, int(q * len(v)))]
MC_SUM = dict(draws=len(MC), seed=20261228,
              cohort_survival=dict(p05=pct(mc_c, 0.05), p50=pct(mc_c, 0.50), p95=pct(mc_c, 0.95),
                                   prob_ge_0_90=sum(1 for x in mc_c if x >= 0.90) / len(mc_c)),
              stocking=dict(p05=pct(mc_s, 0.05), p50=pct(mc_s, 0.50), p95=pct(mc_s, 0.95),
                            prob_ge_0_90=sum(1 for x in mc_s if x >= 0.90) / len(mc_s)),
              varied="hazard classes x lognormal(sigma 0.35); salinity tolerance x lognormal(0.20); opening ECe x lognormal(0.25); "
                     "Hoffman k triangular(0.10, 0.15, 0.30); ECe spatial CV triangular(0.25, 0.40, 0.60). Leaching depths fixed as designed.")
# flood stress test: one damaging flood in year 2 kills 25 % of live plants in blocks A and D
ft_c = sum(r["cohort_alive"] * (0.75 if z in "ad" else 1) for z, r in R["zones"].items()) / R["kpi"]["planted"]
ft_s = sum((r["cohort_alive"] + r["repl_alive"]) * (0.75 if z in "ad" else 1) for z, r in R["zones"].items()) / R["kpi"]["planted"]

# --------------------------------------------------------------------------
# 3. Supporting quantities: biomass, materials, sizing
# --------------------------------------------------------------------------
P = BASE
woody = {z: R["zones"][z]["n"] for z in "abc"}
mulch = {z: woody[z] * P["mulch_t_plant"] for z in "abc"}
sc_open = P["sc_cover_ha"] * P["sc_t_ha"]
sc_removed = P["sc_removed_ha"] * P["sc_t_ha"]
sc_to_compost = sc_removed - sum(mulch.values())
sc_growth = [P["sc_retained_ha"] * P["sc_growth_retained"] + P["sc_removed_ha"] * P["sc_resprout_close"] / 3] * 3
sc_close = sc_open - sc_removed + sum(sc_growth)
mulch_close = {z: m * (1 - P["mulch_decay"]) ** 3 for z, m in mulch.items()}
trees_a = sum(sp["planted"] for sp in R["zones"]["a"]["species"] if "willow" in sp["species"] or "cottonwood" in sp["species"])
containers = R["zones"]["b"]["n"] + R["zones"]["c"]["n"] + (R["zones"]["a"]["n"] - trees_a)
mat = dict(fence=P["fence_m"] * P["fence_kg_m"] / 1000, cages=trees_a * P["cage_kg"] / 1000, shelters=containers * P["shelter_kg"] / 1000)
mat_total = sum(mat.values())
C = R["chain"]; E = R["energy"]
pv_area_m2 = P["pv_kwp"] / P["pv_eff"]
peak_maint = max(sum(r["irr"][y] for r in R["zones"].values()) for y in range(3))
peak_day = peak_maint * P["month_peak"] / 30 / (1 - P["net_loss"])
leach_abd = sum(R["zones"][z]["leach"] for z in "abd") / (1 - P["net_loss"])
leach_day = leach_abd / P["leach_days"]
drip_share = max(E["drip_v"][y] / (E["drip_v"][y] + E["flood_v"][y]) for y in (1, 2))
e_summer_day = peak_day * (E["kwh_lift"] + drip_share * E["kwh_drip"] + (1 - drip_share) * E["kwh_flood"])
e_winter_day = leach_day * (E["kwh_lift"] + E["kwh_flood"])
kw = lambda Q, H: 1000 * 9.81 * Q / 3600 * H / P["eta_pump"] / 1000
pump_kw = kw(P["Q_lift"], P["H_lift"]) + kw(P["Q_flood"], P["H_flood"]) + kw(P["Q_drip"], P["H_drip"])

# --------------------------------------------------------------------------
# 4. Build the graph
# --------------------------------------------------------------------------
M = "dtmi:com:example:"
twins, rels, L_stock, L_flow, L_ex = {}, {}, {}, {}, {}
ONSITE = []


def twin(tid, role, name, disp, system, onsite=True):
    assert len(disp) <= 30, disp
    twins[PFX + tid] = {"$dtId": PFX + tid, "$metadata": {"$model": M + role + ";2"}, "name": name, "displayName": disp, "system": system}
    if onsite:
        ONSITE.append(PFX + tid)


def stock(tid, sid, system, qn, disp, opening, closing, unit, basis, capacity=None):
    assert len(disp) <= 30, disp
    twins[PFX + tid].setdefault("stock", {})[PFX + sid] = dict(quantityName=qn, displayName=disp, opening=float(opening), closing=float(closing), unit=unit)
    L_stock[PFX + sid] = dict(twin=PFX + tid, system=system, openingAt="2027-10-01", closingAt="2030-09-30", basis=basis)
    if capacity:
        L_stock[PFX + sid]["capacity"] = capacity


UNITS = {"habitat": ("plants/period", "plants"), "water": ("m3/period", "m3"), "salt": ("t/period", "t"),
         "biomass": ("t DM/period", "t DM"), "energy": ("MWh/period", "MWh"), "materials": ("t/period", "t")}


def flow(src, tgt, system, fid, qn, disp, yearly, basis):
    assert len(disp) <= 30, disp
    rid = f"{PFX}rel-{src}-{tgt}-{system}"
    rel = rels.setdefault(rid, {"$relationshipId": rid, "$sourceId": PFX + src, "$targetId": PFX + tgt, "$relationshipName": "flowsTo",
                                "name": f"{twins[PFX + src]['displayName']} to {twins[PFX + tgt]['displayName']} ({system})",
                                "system": system, "flow": {}})
    rel["flow"][PFX + fid] = dict(quantityName=qn, displayName=disp, value=float(sum(yearly)), unit=UNITS[system][0])
    L_flow[PFX + fid] = dict(relationship=rid, system=system, byYear=dict(zip(YEARS, [float(v) for v in yearly])), basis=basis)


def exch(tid, direction, system, eid, qn, disp, yearly, basis):
    assert len(disp) <= 30, disp
    rid = f"{PFX}ex-{eid}"
    rels[rid] = {"$relationshipId": rid, "$sourceId": PFX + "boundary", "$targetId": PFX + tid, "$relationshipName": "boundaryExchange",
                 "direction": direction, "system": system, "quantityName": qn, "displayName": disp,
                 "value": float(sum(yearly)), "unit": UNITS[system][0]}
    L_ex[rid] = dict(asset=PFX + tid, system=system, direction=direction, byYear=dict(zip(YEARS, [float(v) for v in yearly])), basis=basis)


twin("site", "ProcessTwin", "Desert river floodplain restoration site, 142 ha", "Floodplain site 142 ha", "habitat", onsite=False)
twin("nursery", "InputTwin", "Contract native plant nursery (off site), local-provenance seed and cuttings", "Native plant nursery", "habitat", onsite=False)
twin("yard", "ProcessTwin", "On-site shade-house hardening yard for nursery stock", "Hardening yard", "habitat")
for z, Z in ZONES.items():
    twin("block-" + z, "OutputTwin", f"{Z['name']} ({Z['area']:.0f} ha, depth to groundwater {Z['dtw']} m)", Z["short"], "habitat")
twin("saltcedar", "InputTwin", "Existing invasive saltcedar (Tamarix) stand, 95 ha of cover", "Saltcedar stand", "biomass")
twin("compost", "OutputTwin", "Green-waste composting facility (off site)", "Compost facility", "biomass", onsite=False)
twin("river", "InputTwin", "Regulated desert river reach beside the site (off site)", "River reach", "water", onsite=False)
twin("pump", "ProcessTwin", "Solar pump station: screened river intake, lift pump, flood and drip booster pumps", "Solar pump station", "water")
twin("pond", "ProcessTwin", "Lined regulating pond, 3,000 m3", "Regulating pond", "water")
twin("irrig", "ProcessTwin", "Irrigation network: mainline, flood turnouts and bermed cells, dual-emitter drip laterals, soil moisture and salinity sensors with controller",
     "Irrigation network", "water")
twin("pv", "InputTwin", "Ground-mounted solar PV array, 52 kWp, direct drive to pump station", "PV array 52 kWp", "energy")
twin("fence", "ProcessTwin", "Herbivore exclusion: 6.34 km woven-wire fence, beaver cages and mesh shelters", "Exclusion fence + shelters", "materials")

Zr = R["zones"]
# ---- habitat (plants) ----
ship_init = [sum(r["n"] for r in Zr.values()) / (1 - P["yard_cull"]), 0, 0]
ship_rep = [0] + [sum(r["repl"][y] for r in Zr.values()) / (1 - P["yard_cull"]) for y in (1, 2)]
flow("nursery", "yard", "habitat", "f-nursery-initial", "Nursery plants delivered for initial planting", "Initial stock delivered", ship_init,
     "initial planting count / (1 - 2 % yard cull)")
flow("nursery", "yard", "habitat", "f-nursery-replace", "Nursery plants delivered for replacement planting", "Replacement stock delivered", ship_rep,
     "year-1 and year-2 deaths replaced one for one / (1 - 2 % yard cull)")
exch("yard", "outflow", "habitat", "yard-culls", "Plants culled in the hardening yard", "Yard culls",
     [(ship_init[y] + ship_rep[y]) * P["yard_cull"] for y in range(3)], "2 % of deliveries culled before planting (assumption)")
stock("yard", "s-yard-plants", "habitat", "Plants held in hardening yard", "Plants in yard", 0, 0, "plants",
      "yard is empty at both ends of the period; peak holding about 83,000 plants in Jan-Mar 2028", capacity="85,000 plants on 0.3 ha")
for z, r in Zr.items():
    b = "block-" + z
    flow("yard", b, "habitat", f"f-plant-initial-{z}", "Plants installed, initial planting", "Initial planting", [r["n"], 0, 0],
         f"{ZONES[z]['density']} plants/ha x {ZONES[z]['area']} ha, Feb 15 - Mar 31 2028")
    flow("yard", b, "habitat", f"f-plant-replace-{z}", "Plants installed, replacement planting", "Replacement planting", r["repl"],
         "one-for-one replacement of year-1 deaths (Feb 2029) and year-2 deaths (Feb 2030)")
    exch(b, "outflow", "habitat", f"mort-cohort-{z}", "Mortality of initially planted cohort", "Cohort mortality", r["deaths_c"],
         "survival model: stock-type, herbivory, irrigation, flood, competition hazards x salinity response")
    exch(b, "outflow", "habitat", f"mort-repl-{z}", "Mortality of replacement plants", "Replacement mortality", r["deaths_r"],
         "same hazards restarted at the replacement date")
    stock(b, f"s-cohort-{z}", "habitat", "Live plants of the initially planted cohort", "Live original plants", 0, r["cohort_alive"], "plants",
          "closing = modelled survivors of the Feb-Mar 2028 planting at the Sep 2030 census")
    stock(b, f"s-repl-{z}", "habitat", "Live replacement plants", "Live replacement plants", 0, r["repl_alive"], "plants",
          "closing = modelled survivors of the 2029 and 2030 replacement plantings")
# ---- water ----
flow("river", "pump", "water", "f-river-pump", "River water diverted", "River diversion", C["pump"], "pond inflow requirement; no loss at the intake")
flow("pump", "pond", "water", "f-pump-pond", "Water lifted to regulating pond", "Lift to pond", C["pump"], "network inflow + pond evaporation - pond rain + pond filling")
flow("pond", "irrig", "water", "f-pond-irrig", "Water released to irrigation network", "Pond release", C["net_in"], "block deliveries / (1 - 3 % network loss)")
exch("pond", "outflow", "water", "pond-evap", "Evaporation from pond surface", "Pond evaporation", C["pond_evap"], "2.2 m/yr x 1,500 m2")
exch("pond", "inflow", "water", "pond-rain", "Rain on pond surface", "Rain on pond", C["pond_rain"], "0.09 m/yr x 1,500 m2")
stock("pond", "s-pond-water", "water", "Water held in regulating pond", "Pond water", 0, P["pond_close"], "m3",
      "pond not yet built at opening; 80 % full at close", capacity="3,000 m3")
exch("irrig", "outflow", "water", "net-loss", "Network leakage and filter flush water", "Network leak and flush", C["net_loss"], "3 % of network inflow (assumption)")
for z, r in Zr.items():
    b = "block-" + z
    flow("irrig", b, "water", f"f-irrig-{z}", "Establishment irrigation water delivered", "Irrigation", r["irr"],
         "(1 - groundwater share) x plant ET / (1 - leaching fraction)")
    flow("irrig", b, "water", f"f-leach-{z}", "Pre-plant salt-leaching water delivered", "Leaching water", [r["leach"], 0, 0],
         f"{r['dw']:.3f} m over the planting zone ({ZONES[z]['fp'] * 100:.0f} % of block), Hoffman relation k = 0.15")
    exch(b, "inflow", "water", f"rain-{z}", "Precipitation on block", "Rain", r["rain"], "0.09 m/yr x block area")
    exch(b, "inflow", "water", f"gw-{z}", "Groundwater taken up by roots and capillary rise", "Groundwater uptake", r["gwin"],
         "groundwater share of plant ET (rises as roots reach the water table) + capillary rise")
    exch(b, "outflow", "water", f"et-{z}", "Evapotranspiration from block", "Evapotranspiration", r["et"],
         "plant ET (Kc x ET0 x canopy) + rain evaporated + capillary evaporation + ponded leaching water evaporated")
    exch(b, "outflow", "water", f"drain-{z}", "Drainage below root zone to shallow groundwater", "Deep drainage", r["drain"],
         "leaching fraction x irrigation + reclamation leaching drainage")
    stock(b, f"s-soilwater-{z}", "water", "Root-zone soil water", "Soil water", r["sw_open"], r["sw_close"], "m3",
          f"area x {ZONES[z]['ds']} m root zone x volumetric moisture ({ZONES[z]['th0']} opening; {ZONES[z]['th1']} in the planting zone at close)")
# ---- salt ----
flow("river", "pump", "salt", "f-salt-river-pump", "Dissolved salt in diverted river water", "Salt in diversion", C["salt_pump"], "1.1 dS/m x 0.64 kg/m3 per dS/m")
flow("pump", "pond", "salt", "f-salt-pump-pond", "Dissolved salt in water lifted to pond", "Salt to pond", C["salt_pump"], "follows water")
flow("pond", "irrig", "salt", "f-salt-pond-irrig", "Dissolved salt in pond release", "Salt in pond release", C["salt_net_in"], "well-mixed pond, evaporation concentrates")
stock("pond", "s-pond-salt", "salt", "Dissolved salt held in pond water", "Pond salt", 0, sum(C["salt_pond_d"]), "t", "pond closing volume x release concentration")
exch("irrig", "outflow", "salt", "net-salt-loss", "Salt in network leakage and flush water", "Salt in leak and flush", C["salt_net_loss"], "follows water")
for z, r in Zr.items():
    b = "block-" + z
    flow("irrig", b, "salt", f"f-salt-irrig-{z}", "Salt delivered with irrigation and leaching water", "Salt in irrigation", r["salt_in"], "delivered water x release concentration")
    if sum(r["salt_cap"]) > 0:
        exch(b, "inflow", "salt", f"salt-cap-{z}", "Salt carried into root zone by capillary rise", "Capillary salt", r["salt_cap"],
             f"capillary rise x groundwater EC {ZONES[z]['ec_gw']} dS/m")
    exch(b, "outflow", "salt", f"salt-drain-{z}", "Salt leached below root zone", "Salt leached", r["salt_out"],
         "reclamation leaching (Hoffman) + maintenance drainage at 2 x ECe")
    stock(b, f"s-salt-{z}", "salt", "Soluble salt in root zone", "Root-zone salt", r["salt_open"], r["salt_close"], "t",
          f"ECe x 0.64 kg/m3 x 0.56 m3/m3 x {ZONES[z]['ds']} m; planting zone ECe {r['ec0']:.1f} -> {r['ec_end'][2]:.1f} dS/m, interspace unchanged")
# ---- biomass ----
for z in "abc":
    flow("saltcedar", "block-" + z, "biomass", f"f-mulch-{z}", "Chipped saltcedar wood applied as mulch", "Wood-chip mulch", [mulch[z], 0, 0],
         "0.0165 t DM per woody plant (1.5 m2 ring, 5 cm deep); stem wood only, no foliage")
    exch("block-" + z, "outflow", "biomass", f"mulch-decay-{z}", "Mulch decomposed to the atmosphere", "Mulch decay",
         [mulch[z] * (1 - P["mulch_decay"]) ** y * P["mulch_decay"] for y in range(3)], "10 %/yr decay (assumption)")
    stock("block-" + z, f"s-mulch-{z}", "biomass", "Wood-chip mulch on block", "Mulch", 0, mulch_close[z], "t DM", "applied x 0.9^3")
flow("saltcedar", "compost", "biomass", "f-sc-compost", "Saltcedar foliage, fines and surplus wood hauled off site", "Hauled to compost", [sc_to_compost, 0, 0],
     "removed biomass not used as mulch")
exch("saltcedar", "inflow", "biomass", "sc-growth", "Net growth of retained saltcedar and resprouts", "Saltcedar growth", sc_growth,
     "1.5 t DM/ha/yr on 9 retained ha + resprouts on cleared ground standing at 0.1 t DM/ha at close")
stock("saltcedar", "s-saltcedar", "biomass", "Standing saltcedar biomass", "Saltcedar biomass", sc_open, sc_close, "t DM",
      "95 ha x 22 t DM/ha at opening; 86 ha cleared Oct-Nov 2027, 9 ha retained for phase 2")
# ---- energy ----
flow("pv", "pump", "energy", "f-pv-pump", "Electricity supplied to pumps", "PV electricity", E["e"],
     "rho g H V / 0.6: lift 8 m on all water, flood booster 4 m, drip booster 30 m")
exch("pv", "inflow", "energy", "pv-sun", "Solar irradiation on the PV array plane", "Solar irradiation", E["poa"], f"2,350 kWh/m2/yr x {pv_area_m2:.1f} m2 of modules")
exch("pv", "outflow", "energy", "pv-loss", "PV conversion loss and curtailed output", "PV loss + curtailment", E["pv_loss"], "residual: irradiation - electricity used")
exch("pump", "outflow", "energy", "pump-out", "Pump work delivered to water and motor/pump losses", "Pump work and losses", E["e"], "all electricity leaves as hydraulic work and heat")
# ---- materials ----
exch("fence", "inflow", "materials", "fence-in", "Fence, cage and shelter materials delivered", "Fence and shelter supply", [mat_total, 0, 0],
     "supplier not identified; steel fence 2.9 kg/m, steel cages 1.2 kg, mesh shelters 0.12 kg")
stock("fence", "s-fence", "materials", "Fence, cage and shelter materials in place", "Fence + shelters in place", 0, mat_total, "t",
      f"fence {mat['fence']:.1f} t, cages {mat['cages']:.1f} t, shelters {mat['shelters']:.1f} t")

# containment and boundary
for t in ONSITE:
    rid = f"{PFX}contains-{t[len(PFX):]}"
    rels[rid] = {"$relationshipId": rid, "$sourceId": PFX + "site", "$targetId": t, "$relationshipName": "spatiallyContains"}
rels[PFX + "site-boundedby"] = {"$relationshipId": PFX + "site-boundedby", "$sourceId": PFX + "site", "$targetId": PFX + "boundary", "$relationshipName": "boundedBy"}
boundary = {"$dtId": PFX + "boundary", "$metadata": {"$model": M + "SpatiotemporalBoundary;2"},
            "spaceExtent": "142 ha river floodplain restoration site, hot desert: land surface and root zone (0.9 m; 0.4 m in the wet meadow) from the river bank to the terrace edge. "
                           "The river, groundwater below the root zone, the nursery and the compost facility are outside.",
            "period": PERIOD + " (three water years; every flow is a total over this period)",
            "isEnvironment": True,
            "stockIds": {sid: True for sid, s in L_stock.items() if s["twin"] in ONSITE},
            "flowIds": {fid: True for fid, f in L_flow.items()
                        if rels[f["relationship"]]["$sourceId"] in ONSITE or rels[f["relationship"]]["$targetId"] in ONSITE},
            "boundarySystemDefinition": {"habitat": {"flowUnit": "plants/period", "stockUnit": "plants", "flowToStockFactor": 1.0}}}
with open(os.path.join(HERE, "model.json")) as fh:
    MODELS = json.load(fh)
graph = {"digitalTwinsFileInfo": {"fileVersion": "1.0.0"}, "digitalTwinsModels": MODELS,
         "digitalTwinsGraph": {"digitalTwins": [boundary] + list(twins.values()), "relationships": list(rels.values())}}

# --------------------------------------------------------------------------
# 5. Design checks (calculated here; export and balance checks are in check.py)
# --------------------------------------------------------------------------
checks = []


def chk(cid, perspective, desc, ok, value, limit, note=""):
    checks.append(dict(id=cid, perspective=perspective, description=desc,
                       status=("pass" if ok else "fail") if ok is not None else "untested", value=value, limit=limit, note=note))


K = R["kpi"]
chk("KPI-1", "performance", "Goal: survival of the initially planted cohort at the Sep 2030 census, whole site (no credit for replacements)",
    K["cohort_survival"] >= 0.90, round(K["cohort_survival"], 4), ">= 0.90", "primary reading of '90 % plant survival'")
for z, r in Zr.items():
    chk(f"KPI-1{z}", "performance", f"Cohort survival, block {z.upper()} ({ZONES[z]['short']})", r["kpi_cohort"] >= 0.90, round(r["kpi_cohort"], 4), ">= 0.90",
        "design criterion added here so that one robust block cannot mask a failing one")
chk("KPI-2", "performance", "Live stocking at the census: live plants (original + replacements) / plants originally installed",
    K["stocking"] >= 0.90, round(K["stocking"], 4), ">= 0.90", "secondary reading, as used in planting contracts that require replacement of dead stock")
chk("KPI-3", "performance", "Survival of every plant ever installed (original + replacements)", K["survival_all_installed"] >= 0.90,
    round(K["survival_all_installed"], 4), ">= 0.90", "reported for transparency")
chk("MC-1", "performance", "Monte Carlo probability that cohort survival >= 0.90", MC_SUM["cohort_survival"]["prob_ge_0_90"] >= 0.5,
    round(MC_SUM["cohort_survival"]["prob_ge_0_90"], 3), ">= 0.5", "4,000 draws on assumed uncertainty ranges, not on data")
chk("ST-1", "performance", "Flood stress test: cohort survival if one flood kills 25 % of blocks A and D", ft_c >= 0.90, round(ft_c, 4), ">= 0.90",
    f"stocking under the same event {ft_s:.4f}")
for z, r in Zr.items():
    lo = min(sp[3] for sp in SPECIES[z])
    chk(f"SALT-{z}", "physical", f"Block {z.upper()} planting-zone mean ECe in its worst year vs threshold of the least tolerant species",
        r["ec_design"] <= lo, round(r["ec_design"], 2), f"<= {lo} dS/m", "ECe by year: " + ", ".join(f"{v:.2f}" for v in r["ec_mean"]))
    chk(f"LEACH-{z}", "physical", f"Block {z.upper()} leaching water exceeds soil-moisture fill plus ponding evaporation (drainage > 0)",
        r["l_drain"] > 0, round(r["l_drain"]), "> 0 m3")
    worst = max(r["et"][y] / r["A"] for y in range(3))
    chk(f"ET-{z}", "physical", f"Block {z.upper()} evapotranspiration depth does not exceed reference ET", worst <= P["ET0"], round(worst, 3), f"<= {P['ET0']} m/yr")
chk("AREA", "spatial", "Block and other areas sum to the 142 ha site", abs(sum(Z["area"] for Z in ZONES.values()) + sum(OTHER_AREA.values()) - 142) < 1e-9,
    sum(Z["area"] for Z in ZONES.values()) + sum(OTHER_AREA.values()), "= 142 ha")
chk("FOOT", "spatial", "Infrastructure footprint fits in the 6 ha reserved", sum(INFRA_FOOTPRINT_HA.values()) <= 6.0, round(sum(INFRA_FOOTPRINT_HA.values()), 2), "<= 6 ha")
chk("SC-AREA", "spatial", "Cleared saltcedar area fits inside the planted blocks", P["sc_removed_ha"] <= sum(Z["area"] for Z in ZONES.values()), P["sc_removed_ha"], "<= 127 ha")
chk("PUMP-S", "physical", "River lift capacity covers the peak summer day on 8 h of solar pumping", P["Q_lift"] * P["sun_h_summer"] >= peak_day, round(peak_day), f"<= {P['Q_lift'] * P['sun_h_summer']:.0f} m3/day")
chk("PUMP-W", "physical", "River lift capacity covers the leaching-season day on 5 h of solar pumping", P["Q_lift"] * P["sun_h_winter"] >= leach_day, round(leach_day), f"<= {P['Q_lift'] * P['sun_h_winter']:.0f} m3/day")
chk("DRIP-Q", "physical", "Drip booster covers peak-day drip volume in 8 h", P["Q_drip"] * P["sun_h_summer"] >= peak_day * drip_share, round(peak_day * drip_share), f"<= {P['Q_drip'] * P['sun_h_summer']:.0f} m3/day")
chk("POND", "physical", "Pond holds at least one peak summer day", P["pond_cap"] >= peak_day, round(peak_day), f"<= {P['pond_cap']:.0f} m3")
chk("PV-S", "physical", "PV daily yield covers peak summer pumping day", P["pv_kwp"] * P["pv_day_summer"] >= e_summer_day, round(e_summer_day, 1), f"<= {P['pv_kwp'] * P['pv_day_summer']:.0f} kWh/day")
chk("PV-W", "physical", "PV daily yield covers leaching-season pumping day", P["pv_kwp"] * P["pv_day_winter"] >= e_winter_day, round(e_winter_day, 1), f"<= {P['pv_kwp'] * P['pv_day_winter']:.0f} kWh/day")
chk("PV-KW", "physical", "PV array power (80 % of kWp) covers all three pumps running together", P["pv_kwp"] * 0.8 >= pump_kw, round(pump_kw, 1), f"<= {P['pv_kwp'] * 0.8:.1f} kW",
    "if it fails, lift and boosters must be staggered through the pond")
chk("PV-YR", "physical", "Annual PV yield covers the largest annual pumping energy", E["pv_potential"] >= max(E["e"]), round(max(E["e"]), 1), f"<= {E['pv_potential']:.1f} MWh/yr")
chk("MULCH", "physical", "Mulch demand does not exceed removed saltcedar biomass", sum(mulch.values()) <= sc_removed, round(sum(mulch.values()), 1), f"<= {sc_removed:.0f} t DM")
chk("SEE-BIRD", "environmental", "Saltcedar clearing scheduled outside the bird nesting season, with 9 ha retained as refuge until native canopy develops", True,
    "Oct-Nov 2027 clearing; 9 of 95 ha retained", "schedule rule", "met by schedule; no bird survey available")
chk("SEE-WATER", "socio-economic", "River diversion within a water right or permit", None, round(max(C["pump"])), "permit volume unknown", "no water right stated in the brief")
chk("SEE-GW", "environmental", "Groundwater uptake after weaning is sustainable and the water table stays within root reach", None, round(sum(r["gwin"][2] for r in Zr.values())),
    "aquifer data unknown", "m3 in year 3; depends on river stage management")
chk("SEE-SALT", "environmental", "Leached salt does not harm the shallow aquifer or return to the root zone", None, round(sum(sum(r["salt_out"]) for r in Zr.values()), 1),
    "aquifer and return-flow data unknown", "t over the period, moved below the root zone, not removed from the floodplain")
chk("SEE-COST", "socio-economic", "Capital and three-year operating cost within budget", None, "not estimated", "no budget stated", "no cost model run")
chk("SEE-CULT", "social", "Tribal and community consultation on species (willow, arrowweed, mesquite are culturally used), access and herbicide use", None, "qualitative", "evidence: consultation record", "not performed")
chk("SEE-HERB", "environmental", "Cut-stump and resprout herbicide use near water limited to aquatic-labelled products, applied by licensed staff", None, "qualitative", "evidence: treatment records", "specified, not verified")

# --------------------------------------------------------------------------
# 6. Ledger
# --------------------------------------------------------------------------
ledger = dict(
    design="Desert floodplain habitat system", idPrefix=PFX, period=PERIOD, years=YEARS,
    generatedBy="design.py", model="claude-fable-5-2", date="2026-12-28",
    flowBasis="Graph flow and exchange values are totals over the three-year period; byYear gives the split by water year.",
    systemUnits={k: dict(flowUnit=v[0], stockUnit=v[1], flowToStockFactor=1.0) for k, v in UNITS.items() if k != "habitat"},
    requestedSystem={"habitat": dict(flowUnit="plants/period", stockUnit="plants", flowToStockFactor=1.0)},
    assumptions=dict(climate_and_site=BASE,
                     zones={z: {k: v for k, v in Z.items()} for z, Z in ZONES.items()},
                     other_area_ha=OTHER_AREA, infrastructure_footprint_ha=INFRA_FOOTPRINT_HA,
                     species={z: [dict(species=s[0], share=s[1], stock=s[2], ece_no_effect_dS_m=s[3], ece_lethal_dS_m=s[4]) for s in v] for z, v in SPECIES.items()},
                     mortality_hazards=HAZ,
                     status="All values are design assumptions typical of regulated hot-desert rivers. None is measured, and none was checked against a dataset in this run."),
    stocks=L_stock, flows=L_flow, boundaryExchanges=L_ex,
    capacities=dict(river_lift_m3_h=P["Q_lift"], flood_booster_m3_h=P["Q_flood"], drip_booster_m3_h=P["Q_drip"], pond_m3=P["pond_cap"],
                    pv_kwp=P["pv_kwp"], pump_power_kw=pump_kw, peak_summer_day_m3=peak_day, leaching_day_m3=leach_day,
                    peak_summer_day_kwh=e_summer_day, leaching_day_kwh=e_winter_day),
    results=dict(
        kpi=K, floodStressTest=dict(cohort_survival=ft_c, stocking=ft_s), monteCarlo=MC_SUM,
        revisions={k: dict(label=SCENARIOS[k]["label"], cohort_survival=RES[k]["kpi"]["cohort_survival"], stocking=RES[k]["kpi"]["stocking"],
                           by_block={z: RES[k]["zones"][z]["kpi_cohort"] for z in ZONES},
                           river_diversion_m3=sum(RES[k]["chain"]["pump"])) for k in SCENARIOS},
        blocks={z: dict(planted=r["n"], cohort_alive=r["cohort_alive"], replacements_installed=sum(r["repl"]), replacements_alive=r["repl_alive"],
                        cohort_survival=r["kpi_cohort"], stocking=r["kpi_stocking"], leaching_depth_m=r["dw"], ece_opening=r["ec0"], ece_post_leach=r["ec_post"],
                        ece_mean_by_year=r["ec_mean"], ece_end_by_year=r["ec_end"], species=r["species"]) for z, r in Zr.items()},
        water=dict(river_diversion_by_year_m3=C["pump"], delivered_by_year_m3=C["deliv"], energy_by_year_MWh=E["e"]),
        biomass=dict(saltcedar_removed_t=sc_removed, to_mulch_t=sum(mulch.values()), to_compost_t=sc_to_compost),
        materials_t=mat),
    sizingRevisions=SIZING_REVISIONS,
    checks=checks,
    unresolved=[
        dict(id="U-1", asset=PFX + "river", direction="outflow", system="water", quantity="River flow available for diversion and permitted diversion volume", unit="m3/period",
             reason="No river flow record or water right in the brief. Check SEE-WATER is incomplete."),
        dict(id="U-2", asset=PFX + "block-a", direction="inflow", system="salt", quantity="Salt accumulating at the capillary fringe below the root zone as trees take up groundwater", unit="t/period",
             reason="Below the modelled root zone; needs groundwater salinity monitoring. Long-term salt balance of blocks A, B and D is incomplete."),
        dict(id="U-3", asset=PFX + "saltcedar", direction="outflow", system="energy", quantity="Fuel for clearing machinery, chipping and haulage", unit="MWh/period",
             reason="Equipment plan not designed. The energy system covers pumping only."),
        dict(id="U-4", asset=PFX + "irrig", direction="inflow", system="materials", quantity="Pipe, drip tubing, pond liner, pumps and PV module mass", unit="t/period",
             reason="Not inventoried. The materials system covers fence, cages and shelters only."),
        dict(id="U-5", asset=PFX + "block-c", direction="inflow", system="salt", quantity="Lateral salt movement from unleached interspace into planting strips and basins", unit="t/period",
             reason="No two-dimensional salt model run. Affects SALT-b and SALT-c."),
        dict(id="U-6", asset=PFX + "block-a", direction="inflow", system="habitat", quantity="Natural recruitment and clonal spread of native plants; reinvasion by saltcedar seedlings", unit="plants/period",
             reason="Not modelled. Stocks count installed plants only."),
        dict(id="U-7", asset=PFX + "site", direction="outflow", system="habitat", quantity="Project cost", unit="currency",
             reason="No budget or unit-cost basis. Check SEE-COST is untested."),
    ],
    schemaLimitations=[
        "StockRecord has no system field, although one twin holds stocks of several systems (plants, water, salt, mulch). The stock-to-system mapping is recorded here under stocks.<id>.system.",
        "Plant mortality and yard culls are losses inside an asset, not transfers across the site boundary. The schema has no internal-loss record, so they are exported as boundaryExchange outflows of the habitat system.",
        "Quantity and StockRecord carry no time fields. Opening and closing dates and the split of each flow by water year are recorded here.",
        "Capacities (pump, pond, PV, yard) have no field on the twins and are recorded here under capacities and stocks.<id>.capacity.",
        "The irrigation controller and soil sensors are digital assets with no quantifiable stock or flow; they are part of the irrigation network twin rather than a twin of their own.",
    ],
)

with open(os.path.join(HERE, "graph.json"), "w") as fh:
    json.dump(graph, fh, indent=1)
with open(os.path.join(HERE, "ledger.json"), "w") as fh:
    json.dump(ledger, fh, indent=1)

if __name__ == "__main__":
    for k in SCENARIOS:
        r = RES[k]
        print(f"{k}: cohort {r['kpi']['cohort_survival']:.4f} stocking {r['kpi']['stocking']:.4f} | "
              + " ".join(f"{z.upper()} {r['zones'][z]['kpi_cohort']:.3f}" for z in ZONES) + f" | diversion {sum(r['chain']['pump']):,.0f} m3")
    print("MC:", json.dumps(MC_SUM["cohort_survival"]), json.dumps(MC_SUM["stocking"]))
    print(f"flood stress: cohort {ft_c:.4f} stocking {ft_s:.4f}")
    for c in checks:
        print(f"{c['status']:9s} {c['id']:10s} {c['value']} ({c['limit']}) {c['description']}")
    print(f"twins {len(twins) + 1}, relationships {len(rels)}, stocks {len(L_stock)}, flows {len(L_flow)}, exchanges {len(L_ex)}")
