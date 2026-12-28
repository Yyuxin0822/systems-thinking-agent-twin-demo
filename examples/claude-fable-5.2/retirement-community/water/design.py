"""Hydrologic design model: retirement-community stormwater system (8 ha site + off-site run-on).

Method (all SI):
  rainfall  : 24-h SCS/NRCS Type II design storm, assumed depths (see PARAMS)
  runoff    : NRCS curve number (Ia = 0.2 S), incremental excess
  transform : gamma unit hydrograph equivalent to the NRCS dimensionless UH (peak-rate factor 484)
  LID       : bucket models (bioretention, permeable pavement) with exfiltration / underdrain / overflow
  basin     : level-pool routing (Heun), three-stage outlet wall, emergency spillway
Run:  python3 design.py   -> results.json
"""
import json, math
import numpy as np
from scipy.optimize import least_squares

G = 9.81
EVENTS = ["2yr", "10yr", "100yr"]

PARAMS = dict(
    # ---- goals given in the prompt -------------------------------------------------
    pre_peak_m3s={"2yr": 1.57, "10yr": 3.77, "100yr": 7.06},
    reduction_target={"2yr": 0.53, "10yr": 0.64, "100yr": 0.69},
    site_area_m2=80000.0,
    # ---- assumed climate (not site specific; replace with local NOAA Atlas 14 values) --
    storm_depth_mm={"2yr": 70.0, "10yr": 104.0, "100yr": 150.0},
    window_h=72.0,
    dt_s=60.0,
    # ---- predevelopment site (calibration fixes off-site area, CN, Tc) -----------------
    site_pre_tc_h=0.35,
    # ---- post-development land allocation on the 8 ha (m2) -----------------------------
    roofs_m2=14000.0, pavement_m2=9000.0, permeable_m2=6000.0, bioretention_m2=2400.0,
    swale_m2=3000.0, basin_parcel_m2=14500.0,          # landscape = remainder
    cn_roof=98.0, cn_pavement=98.0, cn_landscape=74.0, cn_swale=74.0,
    tc_impervious_h=0.17, tc_landscape_h=0.25, tc_swale_h=0.17,
    # ---- LID ---------------------------------------------------------------------------
    subsoil_exfiltration_mm_h=2.5,                      # HSG C design rate (assumed, with safety factor)
    bio_ponding_m=0.20, bio_media_m=0.60, bio_media_drainable=0.20, bio_sump_m=0.30, bio_sump_porosity=0.40,
    bio_media_rate_mm_h=25.0,                           # design filtration rate to underdrain
    pp_reservoir_m=0.35, pp_porosity=0.40,
    # ---- basin -------------------------------------------------------------------------
    basin_side_slope=4.0,                               # H:V above permanent pool
    basin_length_to_width=3.0,
    basin_max_active_depth_m=1.8,                       # 100-yr water level limit above permanent pool
    pool_mean_depth_m=0.45,                             # shallow wetland permanent pool
    design_margin=0.95,                                 # size outlet to 95 % of allowable peak
    stage1_height_m=0.30, stage2_height_m=0.25, min_opening_width_m=0.10, cd=0.60,
    spillway_head_m=0.35, spillway_c=1.6, freeboard_m=0.30, access_strip_m=3.0,
    # ---- interceptor swale -------------------------------------------------------------
    swale_bottom_m=5.0, swale_z=4.0, swale_slope=0.004, swale_n=0.035, swale_depth_m=1.1, swale_length_m=215.0,
)

T2_T = [0, 2, 4, 6, 7, 8, 8.5, 9, 9.5, 9.75, 10, 10.5, 11, 11.5, 11.75, 12, 12.5, 13, 13.5, 14, 16, 20, 24]
T2_F = [0, .022, .048, .080, .098, .120, .133, .147, .163, .172, .181, .204, .235, .283, .357, .663, .735, .772,
        .799, .820, .880, .952, 1.0]


def time_axis(dt, window_h):
    n = int(round(window_h * 3600 / dt))
    return np.arange(n + 1) * dt          # step i covers t[i]..t[i+1]


def cum_rain(P, t):
    return P * np.interp(t / 3600.0, T2_T, T2_F)


def excess_increments(Pcum, CN):
    S = 25400.0 / CN - 254.0
    Ia = 0.2 * S
    Q = np.where(Pcum > Ia, (Pcum - Ia) ** 2 / np.maximum(Pcum + 0.8 * S, 1e-9), 0.0)
    return np.diff(Q)                      # mm per step


def unit_hydrograph(tc_h, dt):
    tp = dt / 2.0 + 0.6 * tc_h * 3600.0
    m = 3.7                                # gamma shape for PRF 484
    tt = (np.arange(int(12 * tp / dt) + 2) + 0.5) * dt
    u = (tt / tp) ** m * np.exp(m * (1 - tt / tp))
    return u / u.sum()


def runoff(P, CN, tc_h, area, t, dt):
    """Returns flow per step (m3/s, mean over step) for a subcatchment."""
    ex = excess_increments(cum_rain(P, t), CN)
    q = np.convolve(ex, unit_hydrograph(tc_h, dt))[: len(ex)]
    return q / 1000.0 * area / dt


def rain_rate(P, area, t, dt):
    return np.diff(cum_rain(P, t)) / 1000.0 * area / dt


# ------------------------------------------------------------------ predevelopment calibration
def pre_hydrograph(P, a_off, cn, tc_off, p, t, dt):
    return runoff(P, cn, tc_off, a_off, t, dt) + runoff(P, cn, p["site_pre_tc_h"], p["site_area_m2"], t, dt)


def calibrate(p):
    dt = p["dt_s"]; t = time_axis(dt, 36.0)
    def res(x):
        return [pre_hydrograph(p["storm_depth_mm"][e], x[0] * 1e4, x[1], x[2], p, t, dt).max() / p["pre_peak_m3s"][e] - 1
                for e in EVENTS]
    sol = least_squares(res, [50.0, 72.0, 0.8], bounds=([5, 50, 0.2], [400, 92, 4.0]), x_scale=[50, 10, 1])
    return dict(offsite_area_ha=float(sol.x[0]), cn=float(sol.x[1]), offsite_tc_h=float(sol.x[2]),
                residuals={e: float(r) for e, r in zip(EVENTS, sol.fun)})


# ------------------------------------------------------------------ LID buckets
def bucket(qin, dt, area, s_max, exf_mm_h, s_sump=None, ud_mm_h=0.0):
    """qin m3/s per step. Returns dict of per-step flows (m3/s) and storage (m3) series."""
    n = len(qin); S = 0.0
    exf = np.zeros(n); ud = np.zeros(n); ovf = np.zeros(n); stor = np.zeros(n + 1)
    f = exf_mm_h / 1000.0 / 3600.0 * area * dt
    k = ud_mm_h / 1000.0 / 3600.0 * area * dt
    for i in range(n):
        S += qin[i] * dt
        x = min(f, S); S -= x; exf[i] = x / dt
        if s_sump is not None and S > s_sump:
            u = min(k, S - s_sump); S -= u; ud[i] = u / dt
        if S > s_max:
            ovf[i] = (S - s_max) / dt; S = s_max
        stor[i + 1] = S
    return dict(exf=exf, ud=ud, ovf=ovf, stor=stor)


# ------------------------------------------------------------------ basin
class Basin:
    def __init__(self, A0, p):
        self.z = p["basin_side_slope"]; r = p["basin_length_to_width"]
        self.W = math.sqrt(A0 / r); self.L = r * self.W; self.A0 = A0
        self.h = np.linspace(0, 4.0, 4001)
        self.V = self.vol(self.h)
    def area(self, h):
        return (self.L + 2 * self.z * h) * (self.W + 2 * self.z * h)
    def vol(self, h):
        z = self.z
        return self.L * self.W * h + z * h ** 2 * (self.L + self.W) + 4.0 / 3.0 * z * z * h ** 3
    def stage(self, V):
        return float(np.interp(V, self.V, self.h))


def opening(h, b, z0, a, cd):
    """Rectangular opening in the outlet wall: weir flow until submerged, then orifice (continuous)."""
    H = h - z0
    if H <= 0 or b <= 0:
        return 0.0
    qw = 2.0 / 3.0 * cd * math.sqrt(2 * G) * b * H ** 1.5
    if a is None or H < a:
        return qw
    return min(qw, cd * b * a * math.sqrt(2 * G * (H - a / 2.0)))


def outlet_q(h, o, cd):
    return (opening(h, o["b1"], 0.0, o["a1"], cd) + opening(h, o.get("b2", 0), o.get("z2", 9), o.get("a2"), cd)
            + opening(h, o.get("b3", 0), o.get("z3", 9), None, cd))


def spill_q(h, o):
    H = h - o.get("z_sp", 99.0)
    return o["c_sp"] * o["b_sp"] * H ** 1.5 if H > 0 else 0.0


def route(qin, dt, basin, o, cd):
    n = len(qin); V = 0.0
    qo = np.zeros(n); qs = np.zeros(n); stor = np.zeros(n + 1); hmax = 0.0
    for i in range(n):
        h = basin.stage(V)
        a, s = outlet_q(h, o, cd), spill_q(h, o)
        Vp = max(V + (qin[i] - a - s) * dt, 0.0)
        hp = basin.stage(Vp)
        a2, s2 = outlet_q(hp, o, cd), spill_q(hp, o)
        qa, qsp = 0.5 * (a + a2), 0.5 * (s + s2)
        avail = V / dt + qin[i]
        if qa + qsp > avail:                    # cannot release more than is there
            sc = avail / (qa + qsp); qa *= sc; qsp *= sc
        V = max(V + (qin[i] - qa - qsp) * dt, 0.0)
        qo[i], qs[i], stor[i + 1] = qa, qsp, V
        hmax = max(hmax, basin.stage(V))
    return dict(qo=qo, qs=qs, stor=stor, hmax=hmax)


# ------------------------------------------------------------------ scenario assembly
def inflows(p, cal, P, dt=None, lid=True):
    dt = dt or p["dt_s"]; t = time_axis(dt, p["window_h"])
    A = {k: p[k + "_m2"] for k in ["roofs", "pavement", "permeable", "bioretention", "swale", "basin_parcel"]}
    A["landscape"] = p["site_area_m2"] - sum(A.values())
    f = {}
    f["runon"] = runoff(P, cal["cn"], cal["offsite_tc_h"], cal["offsite_area_ha"] * 1e4, t, dt)
    f["roof"] = runoff(P, p["cn_roof"], p["tc_impervious_h"], A["roofs"], t, dt)
    f["pave"] = runoff(P, p["cn_pavement"], p["tc_impervious_h"], A["pavement"], t, dt)
    f["land"] = runoff(P, p["cn_landscape"], p["tc_landscape_h"], A["landscape"], t, dt)
    f["swale_own"] = runoff(P, p["cn_swale"], p["tc_swale_h"], A["swale"], t, dt)
    rain = {k: rain_rate(P, a, t, dt) for k, a in A.items()}
    bio_sump = p["bio_sump_m"] * p["bio_sump_porosity"] * A["bioretention"]
    bio_max = bio_sump + (p["bio_ponding_m"] + p["bio_media_m"] * p["bio_media_drainable"]) * A["bioretention"]
    pp_max = p["pp_reservoir_m"] * p["pp_porosity"] * A["permeable"]
    if lid:
        bio = bucket(f["roof"] + f["pave"] + rain["bioretention"], dt, A["bioretention"], bio_max,
                     p["subsoil_exfiltration_mm_h"], bio_sump, p["bio_media_rate_mm_h"])
        pp = bucket(rain["permeable"], dt, A["permeable"], pp_max, p["subsoil_exfiltration_mm_h"])
    else:                                   # frozen / clogged: no storage, no exfiltration
        bio = bucket(f["roof"] + f["pave"] + rain["bioretention"], dt, A["bioretention"], 0.0, 0.0)
        pp = bucket(rain["permeable"], dt, A["permeable"], 0.0, 0.0)
    f["bio_out"] = bio["ud"] + bio["ovf"]
    f["pp_out"] = pp["ud"] + pp["ovf"]
    f["swale_out"] = f["runon"] + f["swale_own"]
    f["basin_in"] = f["swale_out"] + f["bio_out"] + f["pp_out"] + f["land"] + rain["basin_parcel"]
    return dict(t=t, dt=dt, A=A, f=f, rain=rain, bio=bio, pp=pp, bio_max=bio_max, bio_sump=bio_sump, pp_max=pp_max)


def bisect(fun, lo, hi, n=24):
    for _ in range(n):
        mid = 0.5 * (lo + hi)
        if fun(mid) > 0: hi = mid
        else: lo = mid
    return lo


def size_outlet(A0, p, sc):
    """Stage-by-stage sizing. Returns (outlet dict, results per event) or None if infeasible."""
    basin = Basin(A0, p); cd = p["cd"]; dt = p["dt_s"]
    allow = {e: p["pre_peak_m3s"][e] * (1 - p["reduction_target"][e]) * p["design_margin"] for e in EVENTS}
    o = dict(a1=p["stage1_height_m"], a2=p["stage2_height_m"], b1=0.0, c_sp=p["spillway_c"], b_sp=0.0)
    pk = lambda e, oo: route(sc[e]["f"]["basin_in"], dt, basin, oo, cd)
    def g1(b): return pk("2yr", dict(o, b1=b))["qo"].max() - allow["2yr"]
    if g1(0.02) > 0: return None
    o["b1"] = bisect(g1, 0.02, 6.0)
    o["z2"] = round(pk("2yr", o)["hmax"] + 0.02, 3)
    def g2(b): return pk("10yr", dict(o, b2=b))["qo"].max() - allow["10yr"]
    if g2(0.0) > 0: return None
    o["b2"] = bisect(g2, 0.0, 8.0)
    if o["b2"] < p["min_opening_width_m"]: o["b2"] = 0.0      # too narrow to build: stage 1 alone controls the 10-yr storm
    o["z3"] = round(pk("10yr", o)["hmax"] + 0.02, 3)
    def g3(b): return pk("100yr", dict(o, b3=b))["qo"].max() - allow["100yr"]
    if g3(0.0) > 0: return None
    o["b3"] = bisect(g3, 0.0, 12.0)
    if o["b3"] < p["min_opening_width_m"]: o["b3"] = 0.0      # no third stage needed
    return basin, o


def main():
    p = PARAMS; dt = p["dt_s"]; cd = p["cd"]
    cal = calibrate(p)
    sc = {e: inflows(p, cal, p["storm_depth_mm"][e]) for e in EVENTS}
    # Design revision 1: the basin and outlet are sized on the LID-offline inflows (frozen or clogged
    # bioretention and permeable pavement), so peak control does not depend on infiltration practices.
    sc_design = {e: inflows(p, cal, p["storm_depth_mm"][e], lid=False) for e in EVENTS}

    def feasible(A0):
        r = size_outlet(A0, p, sc_design)
        if r is None: return False
        basin, o = r
        return route(sc_design["100yr"]["f"]["basin_in"], dt, basin, o, cd)["hmax"] <= p["basin_max_active_depth_m"]
    A0 = 3000.0                                           # smallest floor area (50 m2 steps) meeting all limits
    step = 800.0
    while step >= 50.0:
        while not feasible(A0):
            A0 += step
            assert A0 < 20000, "no feasible basin within search range"
        A0 -= step; step /= 4.0
    A0 += step * 4.0
    assert feasible(A0)
    basin, o = size_outlet(A0, p, sc_design)
    o = {k: (round(v, 3) if k in ("b1", "b2", "b3") else v) for k, v in o.items()}   # buildable dimensions (mm)
    r100 = route(sc_design["100yr"]["f"]["basin_in"], dt, basin, o, cd)
    # emergency spillway: crest 0.10 m above the LID-offline 100-yr level; width passes the full
    # 100-yr inflow peak at the design head (outlet blocked, no storage credit)
    o["z_sp"] = round(r100["hmax"] + 0.10, 2)
    o["b_sp"] = math.ceil(sc_design["100yr"]["f"]["basin_in"].max() / (p["spillway_c"] * p["spillway_head_m"] ** 1.5))
    top = o["z_sp"] + p["spillway_head_m"] + p["freeboard_m"]

    out = dict(params=p, calibration=cal, outlet=o, events={}, sensitivity={})
    out["basin"] = dict(floor_area_m2=A0, length_m=basin.L, width_m=basin.W, side_slope=basin.z,
                        spillway_crest_m=o["z_sp"], top_of_berm_m=top,
                        area_at_top_m2=float(basin.area(top)),
                        footprint_with_access_m2=float((basin.L + 2 * basin.z * top + 2 * p["access_strip_m"]) *
                                                       (basin.W + 2 * basin.z * top + 2 * p["access_strip_m"])),
                        storage_to_spillway_crest_m3=float(basin.vol(o["z_sp"])),
                        storage_to_top_m3=float(basin.vol(top)),
                        permanent_pool_m3=A0 * p["pool_mean_depth_m"])
    cal_t = time_axis(dt, 36.0)

    def summarize(s, r, P, e=None):
        f, t = s["f"], s["t"]; vol = lambda q: float(np.sum(q) * dt)
        A = s["A"]; mm = P / 1000.0
        ipk = int(np.argmax(r["qo"]))
        after = np.where((np.arange(len(r["stor"])) * dt >= 24 * 3600) &
                         (np.array([basin.stage(v) for v in r["stor"]]) <= 0.05))[0]
        d = dict(
            storm_depth_mm=P,
            areas_m2=A,
            rain_m3={k: mm * a for k, a in A.items()},
            vol_m3=dict(runon=vol(f["runon"]), roof=vol(f["roof"]), pave=vol(f["pave"]), land=vol(f["land"]),
                        swale_own=vol(f["swale_own"]), swale_out=vol(f["swale_out"]), bio_out=vol(f["bio_out"]),
                        bio_underdrain=vol(s["bio"]["ud"]), bio_overflow=vol(s["bio"]["ovf"]),
                        bio_exfiltration=vol(s["bio"]["exf"]), pp_out=vol(f["pp_out"]),
                        pp_exfiltration=vol(s["pp"]["exf"]), basin_in=vol(f["basin_in"]),
                        basin_out=vol(r["qo"]), spill=vol(r["qs"])),
            stock_m3=dict(bio_close=float(s["bio"]["stor"][-1]), bio_peak=float(s["bio"]["stor"].max()),
                          pp_close=float(s["pp"]["stor"][-1]), pp_peak=float(s["pp"]["stor"].max()),
                          basin_close=float(r["stor"][-1]), basin_peak=float(r["stor"].max())),
            peak_m3s=dict(runon=float(f["runon"].max()), swale_out=float(f["swale_out"].max()),
                          basin_in=float(f["basin_in"].max()), outlet=float(r["qo"].max()),
                          spill=float(r["qs"].max()), site_generated=float((f["basin_in"] - f["swale_out"]).max())),
            peak_time_h=dict(runon=float(t[int(np.argmax(f["runon"]))] / 3600), basin_in=float(t[int(np.argmax(f["basin_in"]))] / 3600),
                             outlet=float(t[ipk] / 3600)),
            basin_max_depth_m=float(r["hmax"]),
            drawdown_h_after_rain_end=(float(after[0] * dt / 3600 - 24) if len(after) else None),
        )
        return d

    for e in EVENTS:
        P = p["storm_depth_mm"][e]
        r = route(sc[e]["f"]["basin_in"], dt, basin, o, cd)
        d = summarize(sc[e], r, P)
        pre_model = float(pre_hydrograph(P, cal["offsite_area_ha"] * 1e4, cal["cn"], cal["offsite_tc_h"], p, cal_t, dt).max())
        allow = p["pre_peak_m3s"][e] * (1 - p["reduction_target"][e])
        pre_site_runoff = float(np.sum(excess_increments(cum_rain(P, sc[e]["t"]), cal["cn"])) / 1000 * p["site_area_m2"])
        pre_off_runoff = float(np.sum(excess_increments(cum_rain(P, sc[e]["t"]), cal["cn"])) / 1000 * cal["offsite_area_ha"] * 1e4)
        d["kpi"] = dict(pre_peak_given_m3s=p["pre_peak_m3s"][e], pre_peak_model_m3s=pre_model,
                        target_reduction=p["reduction_target"][e], allowable_peak_m3s=allow,
                        post_peak_m3s=d["peak_m3s"]["outlet"] + d["peak_m3s"]["spill"],
                        achieved_reduction=1 - (d["peak_m3s"]["outlet"] + d["peak_m3s"]["spill"]) / p["pre_peak_m3s"][e],
                        met=bool(d["peak_m3s"]["outlet"] + d["peak_m3s"]["spill"] <= allow))
        d["offsite"] = dict(rain_m3=P / 1000 * cal["offsite_area_ha"] * 1e4, runoff_m3=pre_off_runoff,
                            abstraction_m3=P / 1000 * cal["offsite_area_ha"] * 1e4 - pre_off_runoff)
        d["pre_site_runoff_m3"] = pre_site_runoff
        # TR-55 storage estimate (Type II/III): Vs/Vr = .682 - 1.43x + 1.64x^2 - .804x^3
        x = d["peak_m3s"]["outlet"] / d["peak_m3s"]["basin_in"]
        d["tr55_storage_m3"] = float((0.682 - 1.43 * x + 1.64 * x * x - 0.804 * x ** 3) * d["vol_m3"]["basin_in"])
        out["events"][e] = d

    # ---- convergence: halve the time step for the 100-yr event
    s2 = inflows(p, cal, p["storm_depth_mm"]["100yr"], dt=dt / 2)
    r2 = route(s2["f"]["basin_in"], dt / 2, basin, o, cd)
    out["convergence"] = dict(dt_s=dt / 2, post_peak_100yr_m3s=float(r2["qo"].max()), basin_max_depth_m=float(r2["hmax"]))

    # ---- sensitivities (informational; design not re-sized)
    for name, kw in [("lid_offline", dict(lid=False, mult=1.0)), ("rain_plus15", dict(lid=True, mult=1.15))]:
        out["sensitivity"][name] = {}
        for e in EVENTS:
            P = p["storm_depth_mm"][e] * kw["mult"]
            s = inflows(p, cal, P, lid=kw["lid"]); r = route(s["f"]["basin_in"], dt, basin, o, cd)
            allow = p["pre_peak_m3s"][e] * (1 - p["reduction_target"][e])
            pk = float((r["qo"] + r["qs"]).max())
            out["sensitivity"][name][e] = dict(storm_depth_mm=P, post_peak_m3s=pk, allowable_peak_m3s=allow,
                                               basin_max_depth_m=float(r["hmax"]), spill_peak_m3s=float(r["qs"].max()),
                                               within_allowable=bool(pk <= allow))
    # blocked-outlet check: 100-yr routed through spillway only
    ob = dict(o, b1=0.0, b2=0.0, b3=0.0)
    rb = route(sc_design["100yr"]["f"]["basin_in"], dt, basin, ob, cd)
    out["sensitivity"]["outlet_blocked_100yr"] = dict(basin_max_depth_m=float(rb["hmax"]), spill_peak_m3s=float(rb["qs"].max()),
                                                      top_of_berm_m=top, freeboard_remaining_m=top - float(rb["hmax"]))

    # ---- swale normal depth for 100-yr peak
    b, z, S, n = p["swale_bottom_m"], p["swale_z"], p["swale_slope"], p["swale_n"]
    Q = out["events"]["100yr"]["peak_m3s"]["swale_out"]
    def man(y):
        a = b * y + z * y * y; per = b + 2 * y * math.sqrt(1 + z * z)
        return a / n * (a / per) ** (2 / 3) * math.sqrt(S)
    y = bisect(lambda y: man(y) - Q, 0.01, 3.0)
    a = b * y + z * y * y
    out["swale"] = dict(q100_m3s=Q, normal_depth_m=y, velocity_m_s=Q / a, design_depth_m=p["swale_depth_m"],
                        top_width_m=b + 2 * z * p["swale_depth_m"], length_m=p["swale_length_m"],
                        footprint_m2=(b + 2 * z * p["swale_depth_m"]) * p["swale_length_m"],
                        capacity_at_design_depth_m3s=man(p["swale_depth_m"]),
                        froude=Q / a / math.sqrt(G * a / (b + 2 * z * y)))
    # ---- outlet barrel (inlet control as orifice) : 1.05 m dia, invert 0.3 m below pool
    D = 1.05; head = out["sensitivity"]["lid_offline"]["100yr"]["basin_max_depth_m"] + 0.3 - D / 2
    out["barrel"] = dict(diameter_m=D, capacity_m3s=cd * math.pi * D * D / 4 * math.sqrt(2 * G * head),
                         required_m3s=out["sensitivity"]["lid_offline"]["100yr"]["post_peak_m3s"])
    # ---- LID capacities
    s = sc["100yr"]
    imp = p["roofs_m2"] + p["pavement_m2"]
    out["lid"] = dict(bio_capacity_m3=s["bio_max"], bio_sump_m3=s["bio_sump"], pp_capacity_m3=s["pp_max"],
                      bio_capture_mm_over_impervious=s["bio_max"] / imp * 1000,
                      bio_ponding_drain_h=p["bio_ponding_m"] * 1000 / p["bio_media_rate_mm_h"],
                      bio_sump_drain_h=p["bio_sump_m"] * p["bio_sump_porosity"] * 1000 / p["subsoil_exfiltration_mm_h"],
                      pp_drain_h=p["pp_reservoir_m"] * p["pp_porosity"] * 1000 / p["subsoil_exfiltration_mm_h"])
    # ---- cost (order of magnitude, assumed unit rates, USD 2026, +/-50 %)
    bz = out["basin"]
    rates = dict(basin_earthwork_per_m3=20.0, wetland_planting_liner_per_m2=30.0, outlet_and_spillway_lump=150000.0,
                 bioretention_per_m2=300.0, permeable_pavement_premium_per_m2=70.0, swale_per_m2=45.0,
                 soft_cost_contingency=0.30, om_fraction_per_year=0.03)
    items = dict(basin_earthwork=(bz["storage_to_top_m3"] + bz["permanent_pool_m3"]) * rates["basin_earthwork_per_m3"],
                 wetland_planting_liner=A0 * rates["wetland_planting_liner_per_m2"],
                 outlet_and_spillway=rates["outlet_and_spillway_lump"],
                 bioretention=p["bioretention_m2"] * rates["bioretention_per_m2"],
                 permeable_pavement_premium=p["permeable_m2"] * rates["permeable_pavement_premium_per_m2"],
                 swale=p["swale_m2"] * rates["swale_per_m2"])
    direct = sum(items.values())
    out["cost"] = dict(rates=rates, items_usd=items, direct_usd=direct, total_usd=direct * (1 + rates["soft_cost_contingency"]),
                       om_usd_per_year=direct * rates["om_fraction_per_year"])
    json.dump(out, open("results.json", "w"), indent=1)
    for e in EVENTS:
        k = out["events"][e]["kpi"]
        print(e, "pre(model) %.2f  allow %.3f  post %.3f  red %.1f%%  hmax %.2f  met %s" % (
            k["pre_peak_model_m3s"], k["allowable_peak_m3s"], k["post_peak_m3s"], 100 * k["achieved_reduction"],
            out["events"][e]["basin_max_depth_m"], k["met"]))
    print(json.dumps(dict(cal=cal, outlet=o, basin=out["basin"], swale=out["swale"], sens=out["sensitivity"],
                          conv=out["convergence"], barrel=out["barrel"], lid=out["lid"], cost=out["cost"]["total_usd"]), indent=1))
    for e in EVENTS: print(e, json.dumps({k: out["events"][e][k] for k in ["vol_m3", "stock_m3", "peak_m3s", "peak_time_h", "drawdown_h_after_rain_end", "tr55_storage_m3"]}))


if __name__ == "__main__":
    main()
