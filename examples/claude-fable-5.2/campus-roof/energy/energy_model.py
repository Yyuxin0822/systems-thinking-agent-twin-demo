"""Campus roof energy model: conventional dark roof vs. designed roof energy system.

Hourly quasi-steady roof heat balance on 12 months x 3 temperature day-types x 24 h,
with monthly-average-day solar geometry (Duffie & Beckman: Erbs monthly diffuse fraction,
Collares-Pereira & Rabl hourly distribution, isotropic-sky transposition) for a
20-degree south plane and a 20-degree north plane, plus a PV array on the south plane.

Run:  python3 energy_model.py   -> writes results.json
All energies are kWh over one typical year unless stated.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# ----------------------------------------------------------------------------
# Climate (assumed representative humid continental site: Chicago, IL, Koppen Dfa).
# Monthly means consistent with NOAA 1991-2020 normals (O'Hare) and NREL NSRDB
# global horizontal irradiation; recalled typical values, not re-downloaded here.
# ----------------------------------------------------------------------------
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
NDAY = [17, 47, 75, 105, 135, 162, 198, 228, 258, 288, 318, 344]  # mean day of month
TMEAN = [-3.8, -1.8, 3.9, 9.8, 15.9, 21.4, 24.1, 23.2, 19.1, 12.2, 4.6, -0.8]  # degC
DTR = [8.0, 8.5, 9.5, 11.0, 11.5, 11.0, 10.5, 10.0, 10.5, 10.5, 8.5, 7.5]  # daily range, K
TSD = [5.5, 5.5, 5.0, 4.5, 4.0, 3.5, 3.0, 3.0, 3.5, 4.5, 5.0, 5.5]  # sd of daily mean, K
GHI = [1.84, 2.64, 3.52, 4.57, 5.71, 6.33, 6.14, 5.42, 4.25, 2.99, 1.80, 1.47]  # kWh/m2/day

BASE = dict(
    lat=41.98,
    tilt=20.0,
    area_plane=1000.0,        # m2 sloped area of each plane (2 x 1000 = 2000 m2)
    albedo_dark=0.10,         # conventional dark roof, aged solar reflectance
    albedo_cool=0.60,         # white coated standing-seam metal, 3-year aged
    emittance=0.85,           # thermal emittance, both finishes
    u_roof=0.25,              # W/m2K overall roof U-value (air to air), same in baseline and design
    h_conv=15.0,              # W/m2K exterior convection
    r_int=0.11,               # m2K/W interior film (heat flow mix)
    sky_depression=10.0,      # K, T_air - T_sky, cloud-averaged
    ground_albedo=0.2,
    t_heat_below=12.0,        # degC outdoor: heating mode below
    t_cool_above=18.0,        # degC outdoor: mechanical cooling above
    set_heat=21.0, set_cool=24.0, set_dead=22.5,
    cop_cool=3.5,             # seasonal, air-source heat pump plant
    cop_heat=2.5,             # seasonal incl. defrost
    heat_is_electric=True,
    # PV
    module_wp=430.0, module_area=1.953,  # 1.722 m x 1.134 m
    gamma=-0.0035,            # 1/K power temperature coefficient
    ross_k=0.032,             # K per W/m2, close roof-parallel mount
    iam=0.97,
    dc_losses=0.98 * 0.98 * 0.985 * 0.985 * 0.99,  # soiling, mismatch, DC wiring, LID, availability
    snow_factor=[0.80, 0.85, 0.95, 1, 1, 1, 1, 1, 1, 1, 0.98, 0.85],
    inverter_eff=0.97,
    ac_wiring_eff=0.99,
    degradation=0.005, life_years=25,
    sizing_yield_margin=0.90,  # PV sized so the target still holds at year 25 with a 10 % yield shortfall
    h_gap=5.0,                # W/m2K roof-to-gap-air convection under modules (assumed)
    h_rad_gap=4.4,            # W/m2K linearised module-back-to-roof radiation (assumed)
    pv_yield_scale=1.0,
    # roof assembly heat capacity for the stock record
    c_areal=23.0,             # kJ/m2K
    # building (assumed)
    storeys=2, eui_elec=150.0,  # kWh/m2 GFA/yr total electricity of the all-electric baseline building
    min_load_fraction=0.25,
    target=16900.0,
)

SIGMA = 5.670e-8


def rad(x):
    return x * math.pi / 180.0


def solar_day(p, m):
    """Hourly (solar time, hour midpoints) irradiance W/m2 for the mean day of month m.
    Returns lists: ghi, poa_south, poa_north."""
    phi, beta = rad(p["lat"]), rad(p["tilt"])
    n = NDAY[m]
    delta = rad(23.45 * math.sin(rad(360.0 * (284 + n) / 365.0)))
    ws = math.acos(-math.tan(phi) * math.tan(delta))
    gon = 1367.0 * (1 + 0.033 * math.cos(rad(360.0 * n / 365.0)))
    h0 = (24.0 / math.pi) * gon * (math.cos(phi) * math.cos(delta) * math.sin(ws)
                                   + ws * math.sin(phi) * math.sin(delta)) / 1000.0  # kWh/m2/day
    h = GHI[m]
    kt = h / h0
    if math.degrees(ws) <= 81.4:
        fd = 1.391 - 3.560 * kt + 4.189 * kt ** 2 - 2.137 * kt ** 3
    else:
        fd = 1.311 - 3.022 * kt + 3.427 * kt ** 2 - 1.821 * kt ** 3
    hd = fd * h
    a = 0.409 + 0.5016 * math.sin(ws - rad(60))
    b = 0.6609 - 0.4767 * math.sin(ws - rad(60))
    den = math.sin(ws) - ws * math.cos(ws)
    rt, rd, geo = [], [], []
    for hr in range(24):
        w = rad(15.0 * (hr + 0.5 - 12.0))
        if abs(w) < ws:
            rd_h = (math.pi / 24.0) * (math.cos(w) - math.cos(ws)) / den
            rt_h = max(0.0, (a + b * math.cos(w)) * rd_h)
        else:
            rd_h = rt_h = 0.0
        rt.append(rt_h)
        rd.append(rd_h)
        cz = math.cos(phi) * math.cos(delta) * math.cos(w) + math.sin(phi) * math.sin(delta)
        cth = {}
        for name, gam in (("S", 0.0), ("N", math.pi)):
            cth[name] = (math.sin(delta) * math.sin(phi) * math.cos(beta)
                         - math.sin(delta) * math.cos(phi) * math.sin(beta) * math.cos(gam)
                         + math.cos(delta) * math.cos(phi) * math.cos(beta) * math.cos(w)
                         + math.cos(delta) * math.sin(phi) * math.sin(beta) * math.cos(gam) * math.cos(w)
                         + math.cos(delta) * math.sin(beta) * math.sin(gam) * math.sin(w))
        geo.append((cz, cth))
    srt, srd = sum(rt), sum(rd)
    ghi, south, north = [], [], []
    for hr in range(24):
        i_h = 1000.0 * h * rt[hr] / srt          # W/m2 (hour mean)
        id_h = min(i_h, 1000.0 * hd * rd[hr] / srd)
        ib_h = i_h - id_h
        cz, cth = geo[hr]
        out = {}
        for name in ("S", "N"):
            rb = min(max(cth[name], 0.0) / cz, 5.0) if cz > 0.05 else 0.0
            out[name] = (ib_h * rb + id_h * (1 + math.cos(beta)) / 2.0
                         + i_h * p["ground_albedo"] * (1 - math.cos(beta)) / 2.0)
        ghi.append(i_h)
        south.append(out["S"])
        north.append(out["N"])
    return ghi, south, north


def hours(p):
    """Yield (month, weight_days, hour, t_out, mode, t_in, ghi, poa_s, poa_n)."""
    for m in range(12):
        ghi, s, n = solar_day(p, m)
        for off in (-1.2247, 0.0, 1.2247):
            tm = TMEAN[m] + off * TSD[m]
            for hr in range(24):
                t = tm + 0.5 * DTR[m] * math.cos(2 * math.pi * (hr + 0.5 - 15.0) / 24.0)
                if t < p["t_heat_below"]:
                    mode, tin = "heat", p["set_heat"]
                elif t > p["t_cool_above"]:
                    mode, tin = "cool", p["set_cool"]
                else:
                    mode, tin = "dead", p["set_dead"]
                yield m, DAYS[m] / 3.0, hr, t, mode, tin, ghi[hr], s[hr], n[hr]


def conductance(p):
    """Surface-to-indoor conductance U' (W/m2K) from overall U with outside film removed."""
    h_r = 4 * p["emittance"] * SIGMA * 283.0 ** 3
    r_out = 1.0 / (p["h_conv"] + h_r)
    r_tot = 1.0 / p["u_roof"]
    return 1.0 / (r_tot - r_out), h_r


def plane(p, which, albedo):
    """Annual per-m2 results (kWh/m2) for an exposed roof plane. q>0 = heat into the zone."""
    up, h_r = conductance(p)
    r = dict(solar=0.0, reflected=0.0, ambient=0.0, gain=0.0, loss=0.0,
             cool=0.0, heat=0.0, dead=0.0, peak_cool_w=0.0, stock_t0=None)
    for m, wd, hr, t, mode, tin, ghi, s, n in hours(p):
        i = s if which == "S" else n
        tsky = t - p["sky_depression"]
        ts = ((albedo_abs := (1 - albedo) * i) + p["h_conv"] * t + h_r * tsky + up * tin) \
            / (p["h_conv"] + h_r + up)
        q = up * (ts - tin)
        amb = p["h_conv"] * (ts - t) + h_r * (ts - tsky)
        k = wd / 1000.0
        r["solar"] += i * k
        r["reflected"] += albedo * i * k
        r["ambient"] += amb * k
        r["gain"] += max(q, 0.0) * k
        r["loss"] += max(-q, 0.0) * k
        if mode == "cool":
            r["cool"] += q * k
            r["peak_cool_w"] = max(r["peak_cool_w"], q)
        elif mode == "heat":
            r["heat"] += -q * k
        else:
            r["dead"] += q * k
        if r["stock_t0"] is None:  # first hour of the January cold day: assembly mean temperature
            r["stock_t0"] = 0.5 * (ts + tin)
    return r


def pv_patch(p):
    """Per-m2 of module (flush on the south plane): PV energy and the shaded roof beneath."""
    up, _ = conductance(p)
    hg, hrg = p["h_gap"], p["h_rad_gap"]
    r = dict(solar=0.0, dc=0.0, pv_to_roof=0.0, roof_to_gap_air=0.0, gain=0.0, loss=0.0,
             cool=0.0, heat=0.0, dead=0.0, stock_t0=None)
    kwp_per_m2 = p["module_wp"] / 1000.0 / p["module_area"]
    for m, wd, hr, t, mode, tin, ghi, s, n in hours(p):
        tc = t + p["ross_k"] * s
        ts = (hg * t + hrg * tc + up * tin) / (hg + hrg + up)
        q = up * (ts - tin)
        k = wd / 1000.0
        r["solar"] += s * k
        r["dc"] += (s / 1000.0) * kwp_per_m2 * (1 + p["gamma"] * (tc - 25.0)) * p["iam"] \
            * p["dc_losses"] * p["snow_factor"][m] * p["pv_yield_scale"] * wd
        r["pv_to_roof"] += hrg * (tc - ts) * k
        r["roof_to_gap_air"] += hg * (ts - t) * k
        r["gain"] += max(q, 0.0) * k
        r["loss"] += max(-q, 0.0) * k
        if mode == "cool":
            r["cool"] += q * k
        elif mode == "heat":
            r["heat"] += -q * k
        else:
            r["dead"] += q * k
        if r["stock_t0"] is None:
            r["stock_t0"] = 0.5 * (ts + tin)
    return r


def hvac_elec(p, cool_th, heat_th):
    ec = cool_th / p["cop_cool"]
    eh = heat_th / p["cop_heat"] if p["heat_is_electric"] else 0.0
    return ec, eh


def scenario(p, alb_s, alb_n, n_modules):
    """Whole-roof annual results for given finishes and module count."""
    a = p["area_plane"]
    a_pv = n_modules * p["module_area"]
    s, n, pv = plane(p, "S", alb_s), plane(p, "N", alb_n), pv_patch(p)
    a_s = a - a_pv
    out = {"a_pv": a_pv, "a_south_exposed": a_s, "n_modules": n_modules,
           "kwp": n_modules * p["module_wp"] / 1000.0}
    keys = ("gain", "loss", "cool", "heat", "dead")
    out["south"] = {k: s[k] * a_s + pv[k] * a_pv for k in keys}
    out["south"].update(solar=s["solar"] * a_s, reflected=s["reflected"] * a_s,
                        ambient=s["ambient"] * a_s + pv["roof_to_gap_air"] * a_pv,
                        from_pv=pv["pv_to_roof"] * a_pv,
                        stock=p["c_areal"] / 3600.0 * (s["stock_t0"] * a_s + pv["stock_t0"] * a_pv))
    out["north"] = {k: n[k] * a for k in keys}
    out["north"].update(solar=n["solar"] * a, reflected=n["reflected"] * a, ambient=n["ambient"] * a,
                        stock=p["c_areal"] / 3600.0 * n["stock_t0"] * a)
    out["cool_th"] = out["south"]["cool"] + out["north"]["cool"]
    out["heat_th"] = out["south"]["heat"] + out["north"]["heat"]
    out["dead_th"] = out["south"]["dead"] + out["north"]["dead"]
    out["elec_cool"], out["elec_heat"] = hvac_elec(p, out["cool_th"], out["heat_th"])
    out["elec_hvac"] = out["elec_cool"] + out["elec_heat"]
    out["pv_solar"] = pv["solar"] * a_pv
    out["pv_dc"] = pv["dc"] * a_pv
    out["pv_ac"] = out["pv_dc"] * p["inverter_eff"] * p["ac_wiring_eff"]
    out["pv_to_roof"] = pv["pv_to_roof"] * a_pv
    out["peak_cool_w_per_m2"] = {"south": s["peak_cool_w"], "north": n["peak_cool_w"]}
    out["poa_south_kwh_m2"] = s["solar"]
    out["poa_north_kwh_m2"] = n["solar"]
    return out


def design(p, fixed=None):
    """Pick finishes that maximise demand-side electricity saving, then size PV for the target
    at end of life. `fixed` = (alb_s, alb_n, n_modules) re-evaluates a frozen design."""
    d, c = p["albedo_dark"], p["albedo_cool"]
    base = scenario(p, d, d, 0)
    variants = {}
    for name, (als, aln) in {"dark S / dark N (baseline)": (d, d), "cool S / dark N": (c, d),
                             "dark S / cool N": (d, c), "cool S / cool N": (c, c)}.items():
        v = scenario(p, als, aln, 0)
        variants[name] = {"albedo_south": als, "albedo_north": aln,
                          "elec_cool": v["elec_cool"], "elec_heat": v["elec_heat"],
                          "saving_cool": base["elec_cool"] - v["elec_cool"],
                          "saving_heat": base["elec_heat"] - v["elec_heat"],
                          "saving_net": base["elec_hvac"] - v["elec_hvac"],
                          "peak_cool_w_per_m2": v["peak_cool_w_per_m2"]}
    deg_eol = (1 - p["degradation"]) ** (p["life_years"] - 1)
    if fixed:
        cs, cn, nmod = fixed  # finish flags (True = cool) and module count
        als, aln = (c if cs else d), (c if cn else d)
        des = scenario(p, als, aln, nmod)
        chosen = None
    else:
        chosen = max(variants, key=lambda k: variants[k]["saving_net"])
        als, aln = variants[chosen]["albedo_south"], variants[chosen]["albedo_north"]
        nmod = 0
        while True:
            des = scenario(p, als, aln, nmod)
            if (base["elec_hvac"] - des["elec_hvac"]) \
                    + des["pv_ac"] * deg_eol * p["sizing_yield_margin"] >= p["target"]:
                break
            nmod += 2  # two equal strings
    demand = base["elec_hvac"] - des["elec_hvac"]
    return dict(base=base, design=des, variants=variants, chosen=chosen,
                albedo_south=als, albedo_north=aln, deg_eol=deg_eol,
                saving_demand=demand, saving_total_y1=demand + des["pv_ac"],
                saving_total_eol=demand + des["pv_ac"] * deg_eol)


def main():
    p = dict(BASE)
    r = design(p)
    des, base = r["design"], r["base"]
    frozen = (r["albedo_south"] == p["albedo_cool"], r["albedo_north"] == p["albedo_cool"], des["n_modules"])

    gfa = p["storeys"] * 2 * p["area_plane"] * math.cos(rad(p["tilt"]))
    e_base_total = p["eui_elec"] * gfa
    other_loads = e_base_total - base["elec_hvac"]
    grid = other_loads + des["elec_hvac"] - des["pv_ac"]

    # sensitivities: frozen design re-evaluated with one assumption changed at a time
    sens = {}
    cases = {
        "roof U = 0.18 W/m2K (new-build code)": dict(u_roof=0.18),
        "roof U = 0.40 W/m2K (older roof)": dict(u_roof=0.40),
        "exterior convection 10 W/m2K": dict(h_conv=10.0),
        "exterior convection 22 W/m2K": dict(h_conv=22.0),
        "cool finish aged albedo 0.50": dict(albedo_cool=0.50),
        "mode thresholds 10 / 16 degC": dict(t_heat_below=10.0, t_cool_above=16.0),
        "mode thresholds 14 / 20 degC": dict(t_heat_below=14.0, t_cool_above=20.0),
        "cooling COP 2.8, heating COP 2.0": dict(cop_cool=2.8, cop_heat=2.0),
        "heating by gas / district heat (not electricity)": dict(heat_is_electric=False),
        "PV yield -10 %": dict(pv_yield_scale=0.90),
        "PV yield +10 %": dict(pv_yield_scale=1.10),
        "combined adverse: PV -10 %, thresholds 14/20, U 0.18": dict(pv_yield_scale=0.90, t_heat_below=14.0,
                                                                    t_cool_above=20.0, u_roof=0.18),
    }
    for name, ch in cases.items():
        q = dict(p)
        q.update(ch)
        s = design(q, fixed=frozen)
        sens[name] = {"saving_demand": s["saving_demand"], "pv_ac": s["design"]["pv_ac"],
                      "saving_total_y1": s["saving_total_y1"], "saving_total_eol": s["saving_total_eol"],
                      "meets_y1": s["saving_total_y1"] >= p["target"],
                      "meets_eol": s["saving_total_eol"] >= p["target"]}

    ghi_annual = sum(g * d for g, d in zip(GHI, DAYS))
    kwp = des["kwp"]
    res = dict(
        params={k: v for k, v in p.items()},
        climate=dict(site="Chicago, IL (assumed representative humid continental, Koppen Dfa)",
                     months=MONTHS, tmean_c=TMEAN, diurnal_range_k=DTR, daily_mean_sd_k=TSD,
                     ghi_kwh_m2_day=GHI, ghi_annual_kwh_m2=ghi_annual),
        variants=r["variants"], chosen_variant=r["chosen"],
        albedo_south=r["albedo_south"], albedo_north=r["albedo_north"],
        baseline=base, design=des,
        building=dict(gfa_m2=gfa, baseline_total_elec=e_base_total, other_loads=other_loads,
                      mean_load_kw=e_base_total / 8760.0,
                      min_load_kw=p["min_load_fraction"] * e_base_total / 8760.0),
        grid_import_design=grid, grid_import_baseline=e_base_total,
        kpi=dict(target=p["target"], saving_demand=r["saving_demand"], pv_ac_y1=des["pv_ac"],
                 saving_total_y1=r["saving_total_y1"], saving_total_eol=r["saving_total_eol"],
                 degradation_factor_eol=r["deg_eol"],
                 met_y1=r["saving_total_y1"] >= p["target"], met_eol=r["saving_total_eol"] >= p["target"],
                 met_demand_only=r["saving_demand"] >= p["target"]),
        pv=dict(n_modules=des["n_modules"], kwp=kwp, module_area_m2=des["a_pv"],
                inverter_kw_ac=15.0,
                specific_yield_kwh_per_kwp=des["pv_ac"] / kwp,
                performance_ratio=des["pv_ac"] / (kwp * des["poa_south_kwh_m2"]),
                poa_south_kwh_m2=des["poa_south_kwh_m2"], poa_north_kwh_m2=des["poa_north_kwh_m2"]),
        sensitivity=sens,
    )
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump(res, f, indent=1)
    k = res["kpi"]
    print("chosen finishes:", r["chosen"])
    for n, v in r["variants"].items():
        print(f"  {n:28s} cool {v['saving_cool']:8.0f}  heat {v['saving_heat']:8.0f}  net {v['saving_net']:8.0f} kWh/yr")
    print(f"PV: {des['n_modules']} modules, {kwp:.2f} kWp, AC {des['pv_ac']:.0f} kWh/yr, "
          f"yield {res['pv']['specific_yield_kwh_per_kwp']:.0f} kWh/kWp, PR {res['pv']['performance_ratio']:.3f}")
    print(f"POA south {des['poa_south_kwh_m2']:.0f}, north {des['poa_north_kwh_m2']:.0f}, GHI {ghi_annual:.0f} kWh/m2")
    print(f"saving demand {k['saving_demand']:.0f}, total y1 {k['saving_total_y1']:.0f}, eol {k['saving_total_eol']:.0f}")
    for n, s in sens.items():
        print(f"  {n:50s} demand {s['saving_demand']:7.0f} total y1 {s['saving_total_y1']:7.0f} eol {s['saving_total_eol']:7.0f} {s['meets_y1']} {s['meets_eol']}")


if __name__ == "__main__":
    main()
