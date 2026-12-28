#!/usr/bin/env python3
"""Energy design calculation for a six-story, 4,800 m2 office on a 940 m2 site, marine climate.

Pure standard-library Python. Run:  python3 calc_design.py   -> writes results.json
Method summary
  * Solar: monthly mean daily horizontal irradiation -> hourly (Collares-Pereira/Rabl), diffuse split
    (Erbs monthly correlation), isotropic-sky transposition to module / facade planes.
  * PV: area x STC efficiency, incidence-angle, temperature and system loss factors.
  * Thermal: quasi-steady monthly balance (ISO 13790 / ISO 52016-1 monthly method form).
  * Electricity: end-use build-up, then an 8,760 h dispatch with a battery and grid exchange.
All inputs are in the INPUT dictionaries below; every one is an assumption or a cited datum (see ledger.json).
"""
import json, math

# ----------------------------------------------------------------------------- inputs
SITE = dict(
    site_area_m2=940.0, gfa_m2=4800.0, storeys=6, plate_m2=800.0,
    plate_w_m=32.0, plate_d_m=25.0,          # long facades face south / north (assumed)
    floor_to_floor_m=3.9, lat_deg=47.6,       # representative marine (ASHRAE 4C) location: Seattle, WA
)
CLIMATE = dict(
    # Monthly mean daily global horizontal irradiation, kWh/m2/day (NREL 1961-1990 data manual values
    # for Seattle as recalled; source page could not be re-fetched in this run -> +/-5 % sensitivity).
    ghi_kwh_m2_day=[1.0, 1.7, 2.9, 4.2, 5.3, 5.9, 6.1, 5.3, 3.8, 2.2, 1.2, 0.8],
    # Daily mean air temperature, degC, Seattle-Tacoma 1991-2020 normals (looked up this run).
    t_mean_c=[6.0, 6.7, 8.4, 10.7, 14.2, 16.7, 19.5, 19.7, 17.0, 12.1, 8.1, 5.6],
    diurnal_amp_c=4.0, albedo=0.2, t_design_heat_c=-5.0,
)
DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

PV = dict(
    eff_stc=0.225,            # module efficiency (n-type, commercially available class)
    gamma_per_k=-0.0029,      # power temperature coefficient
    noct_c=45.0,
    canopy_tilt_deg=5.0, canopy_az_deg=0.0,   # single south-facing monoslope plane
    soiling=0.98, mismatch_wiring_dc=0.975, shading_canopy=0.97, nameplate_lid=0.99,
    inverter_eff=0.975, ac_wiring=0.99, availability=0.99,
    degradation_per_yr=0.004,
    facade_eff_stc=0.20, facade_shading=0.80,
)
ENVELOPE = dict(
    wwr={"S": 0.45, "N": 0.45, "E": 0.30, "W": 0.30},
    u_glazing=0.90, u_wall=0.15, u_roof=0.12, u_ground=0.20, ground_factor=0.5,
    psi_allowance_w_m2k=0.03,             # thermal-bridge allowance per m2 envelope
    g_glass=0.35, frame_factor=0.80,
    context_shading={"S": 0.70, "E": 0.60, "W": 0.60, "N": 0.80},   # neighbours + fixed shading
    blind_factor_summer=0.35,             # automated exterior blinds, May-Sep
    infiltration_ach=0.10, heat_capacity_j_m2k=165000.0,
    t_set_heat_c=20.0, t_set_cool_c=25.0,
    nat_vent_ach_cooling=0.6,             # operable windows + night flush, effective mean in cooling calc
)
OCC = dict(
    persons=240, attendance=0.85, workdays=250, occupied_h_per_day=11.0, work_h_per_person=8.0,
    sensible_w_per_person=75.0,
)
LOADS = dict(
    lpd_w_m2=4.0, lighting_control_factor=0.60, exterior_emergency_lighting_mwh=1.0,
    workstation_w=70.0, standby_w_per_person=5.0, it_network_kw=3.5,
    kitchenette_kwh_per_floor_day=7.0, print_mwh_per_floor=0.3, bms_security_kw=1.2,
    elevators_mwh=6.0,
    vent_design_m3s=2.4, dcv_factor=0.7, hrv_eff=0.75, sfp_kw_per_m3s=1.6,
    nat_vent_fan_saving_summer=0.4,       # May-Sep share of occupied hours with fans off
    dhw_l_per_person_day=2.0, showers_per_day=20, shower_l=30.0, dhw_dt_k=45.0, dhw_tank_loss_mwh=0.8,
    dhw_tank_l=1000.0,
)
PLANT = dict(
    cop_heating=4.2, cop_dhw=2.8, free_cooling_share=0.8, eer_active_cooling=6.0,
    pump_kw_per_kw_th=0.04,
    boreholes=8,  borehole_depth_m=150.0,
)
BATTERY = dict(capacity_kwh=200.0, power_kw=100.0, one_way_eff=0.95, soc_min=0.1, soc_max=0.95)

OPTIONS = {   # design iterations (see README "Design revision")
    "R0_roof_only":        dict(canopy_plan_m2=800.0, module_cover=0.80, facade_pv_m2=0.0),
    "R1_site_canopy":      dict(canopy_plan_m2=940.0, module_cover=0.90, facade_pv_m2=0.0),
    "R2_canopy_plus_facade": dict(canopy_plan_m2=940.0, module_cover=0.90, facade_pv_m2=138.0),
}
SELECTED = "R2_canopy_plus_facade"
GOAL_RATIO = 1.05

# ----------------------------------------------------------------------------- solar geometry
RAD = math.pi / 180.0
def day_hours(n, H_kwh, lat):
    """Hourly (solar time) global, diffuse horizontal [kWh/m2] and sun vectors for day-of-year n."""
    phi = lat * RAD
    dec = 23.45 * RAD * math.sin(2 * math.pi * (284 + n) / 365.0)
    ws = math.acos(max(-1.0, min(1.0, -math.tan(phi) * math.tan(dec))))
    gon = 1.367 * (1 + 0.033 * math.cos(2 * math.pi * n / 365.0))            # kW/m2
    H0 = 24 / math.pi * gon * (math.cos(phi) * math.cos(dec) * math.sin(ws) + ws * math.sin(phi) * math.sin(dec))
    kt = H_kwh / H0
    if ws <= 81.4 * RAD:
        kd = 1.391 - 3.560 * kt + 4.189 * kt**2 - 2.137 * kt**3
    else:
        kd = 1.311 - 3.022 * kt + 3.427 * kt**2 - 1.821 * kt**3
    kd = max(0.1, min(1.0, kd))
    a = 0.409 + 0.5016 * math.sin(ws - 60 * RAD)
    b = 0.6609 - 0.4767 * math.sin(ws - 60 * RAD)
    den = math.sin(ws) - ws * math.cos(ws)
    rows, sg, sd = [], 0.0, 0.0
    for h in range(24):
        w = (h + 0.5 - 12) * 15 * RAD
        cz = math.sin(phi) * math.sin(dec) + math.cos(phi) * math.cos(dec) * math.cos(w)
        if abs(w) >= ws or cz <= 0:
            rows.append((0.0, 0.0, cz, w, dec)); continue
        rd = math.pi / 24 * (math.cos(w) - math.cos(ws)) / den
        rt = max(0.0, (a + b * math.cos(w)) * rd)
        rows.append((rt, rd, cz, w, dec)); sg += rt; sd += rd
    out = []
    for rt, rd, cz, w, dec in rows:
        g = H_kwh * rt / sg if sg else 0.0
        d = min(g, H_kwh * kd * rd / sd) if sd else 0.0
        out.append(dict(g=g, d=d, b=g - d, cz=cz, w=w, dec=dec))
    return out, kt

def plane(hr, lat, tilt_deg, az_deg, albedo):
    """Isotropic-sky irradiation on a tilted plane [kWh/m2]: returns (beam, diffuse+ground, cos_inc)."""
    if hr["g"] <= 0: return 0.0, 0.0, 0.0
    phi, beta, gam, dec, w = lat * RAD, tilt_deg * RAD, az_deg * RAD, hr["dec"], hr["w"]
    ci = (math.sin(dec) * math.sin(phi) * math.cos(beta) - math.sin(dec) * math.cos(phi) * math.sin(beta) * math.cos(gam)
          + math.cos(dec) * math.cos(phi) * math.cos(beta) * math.cos(w)
          + math.cos(dec) * math.sin(phi) * math.sin(beta) * math.cos(gam) * math.cos(w)
          + math.cos(dec) * math.sin(beta) * math.sin(gam) * math.sin(w))
    ci = max(0.0, ci)
    rb = min(ci / max(hr["cz"], 0.087), 6.0)       # cap near horizon (zenith > 85 deg)
    beam = hr["b"] * rb
    diff = hr["d"] * (1 + math.cos(beta)) / 2 + hr["g"] * albedo * (1 - math.cos(beta)) / 2
    return beam, diff, ci

def iam(ci, b0=0.05):
    return 0.0 if ci <= 0.02 else max(0.0, 1 - b0 * (1 / ci - 1))

def build_year():
    """List of 8,760 hour records with month, hour, weekday flag, Ta and horizontal irradiation."""
    hours, n = [], 0
    for m in range(12):
        for dom in range(DAYS[m]):
            n += 1
            hrs, _ = day_hours(n, CLIMATE["ghi_kwh_m2_day"][m], SITE["lat_deg"])
            for h in range(24):
                ta = CLIMATE["t_mean_c"][m] + CLIMATE["diurnal_amp_c"] * math.cos((h + 0.5 - 15) * 15 * RAD)
                rec = dict(hrs[h]); rec.update(m=m, h=h, doy=n, ta=ta, workday=((n - 1) % 7) < 5)
                hours.append(rec)
    return hours

def pv_hourly(year, kwp, tilt, az, shading, eff_dc_extra=1.0):
    """Hourly DC energy [kWh] and plane-of-array irradiation [kWh/m2]."""
    dc, poa = [], []
    fdc = PV["soiling"] * PV["mismatch_wiring_dc"] * shading * PV["nameplate_lid"] * eff_dc_extra
    for r in year:
        bm, df, ci = plane(r, SITE["lat_deg"], tilt, az, CLIMATE["albedo"])
        g = bm + df
        geff = bm * iam(ci) + df * 0.95
        tc = r["ta"] + (PV["noct_c"] - 20) / 0.8 * g      # g in kW/m2 averaged over the hour
        dc.append(kwp * geff * (1 + PV["gamma_per_k"] * (tc - 25)) * fdc)
        poa.append(g)
    return dc, poa

# ----------------------------------------------------------------------------- thermal model
def geometry():
    w, d, ht = SITE["plate_w_m"], SITE["plate_d_m"], SITE["floor_to_floor_m"] * SITE["storeys"]
    fac = {"S": w * ht, "N": w * ht, "E": d * ht, "W": d * ht}
    glz = {k: fac[k] * ENVELOPE["wwr"][k] for k in fac}
    opaque = sum(fac.values()) - sum(glz.values())
    vol = SITE["gfa_m2"] * 3.4
    env_area = sum(fac.values()) + 2 * SITE["plate_m2"]
    return dict(height_m=ht, facade_m2=fac, glazing_m2=glz, opaque_wall_m2=opaque, volume_m3=vol, envelope_m2=env_area)

def thermal(year, internal_monthly_mwh, geo):
    E = ENVELOPE
    h_tr = (sum(geo["glazing_m2"].values()) * E["u_glazing"] + geo["opaque_wall_m2"] * E["u_wall"]
            + SITE["plate_m2"] * E["u_roof"] + SITE["plate_m2"] * E["u_ground"] * E["ground_factor"]
            + geo["envelope_m2"] * E["psi_allowance_w_m2k"])
    h_inf = 0.33 * geo["volume_m3"] * E["infiltration_ach"]
    occ_frac = OCC["workdays"] * OCC["occupied_h_per_day"] / 8760.0
    h_vent_occ = 1200.0 * LOADS["vent_design_m3s"] * LOADS["dcv_factor"] * (1 - LOADS["hrv_eff"])
    h_vent = h_vent_occ * occ_frac
    h_heat = h_tr + h_inf + h_vent
    h_cool = h_heat + 0.33 * geo["volume_m3"] * E["nat_vent_ach_cooling"]
    tau_h = E["heat_capacity_j_m2k"] * SITE["gfa_m2"] / h_heat / 3600.0
    # monthly vertical irradiation per orientation
    az = {"S": 0.0, "E": -90.0, "W": 90.0, "N": 180.0}
    vert = {k: [0.0] * 12 for k in az}
    for r in year:
        for k in az:
            bm, df, _ = plane(r, SITE["lat_deg"], 90.0, az[k], CLIMATE["albedo"])
            vert[k][r["m"]] += bm * 0.9 + df * 0.9      # 0.9: off-normal transmittance correction
    rows = []
    for m in range(12):
        hrs = DAYS[m] * 24
        summer = m in (4, 5, 6, 7, 8)
        sol = sum(geo["glazing_m2"][k] * E["frame_factor"] * E["g_glass"] * E["context_shading"][k] * vert[k][m]
                  for k in az) / 1000.0 * (E["blind_factor_summer"] if summer else 1.0)      # MWh
        gains = sol + internal_monthly_mwh[m]
        te = CLIMATE["t_mean_c"][m]
        ql_h = max(0.0, h_heat * (E["t_set_heat_c"] - te) * hrs / 1e6)
        ql_c = max(0.0, h_cool * (E["t_set_cool_c"] - te) * hrs / 1e6)
        def util(gamma, a):
            if gamma <= 0: return 1.0
            if abs(gamma - 1) < 1e-9: return a / (a + 1)
            return (1 - gamma**a) / (1 - gamma**(a + 1))
        a_h = 1 + tau_h / 15.0
        qh = max(0.0, ql_h - util(gains / ql_h, a_h) * gains) if ql_h > 0 else 0.0
        tau_c = E["heat_capacity_j_m2k"] * SITE["gfa_m2"] / h_cool / 3600.0
        a_c = 1 + tau_c / 15.0
        if ql_c > 0:
            lam = ql_c / gains                       # loss-to-gain ratio
            qc = max(0.0, gains - util(lam, a_c) * ql_c)
        else:
            qc = gains
        if qh < 0.01 * ql_h: qh = 0.0
        if qc < 0.01 * gains: qc = 0.0
        rows.append(dict(month=m + 1, solar_gain=sol, internal_gain=internal_monthly_mwh[m], loss_at_heat_set=ql_h,
                         loss_at_cool_set=ql_c, q_heat=qh, q_cool=qc))
    peak_heat_kw = (h_tr + h_inf + h_vent_occ) * (E["t_set_heat_c"] - CLIMATE["t_design_heat_c"]) / 1000.0
    return dict(h_tr=h_tr, h_inf=h_inf, h_vent_mean=h_vent, h_vent_occupied=h_vent_occ, h_heat=h_heat, h_cool=h_cool,
                tau_h_hours=tau_h, monthly=rows, peak_heat_kw=peak_heat_kw,
                vertical_irradiation_kwh_m2={k: sum(v) for k, v in vert.items()})

# ----------------------------------------------------------------------------- end uses
def end_uses(year):
    """Annual MWh by end use and monthly weights."""
    occ_h = OCC["workdays"] * OCC["occupied_h_per_day"]
    ghi = CLIMATE["ghi_kwh_m2_day"]
    lw = [(1.3 - 0.6 * g / max(ghi)) * d for g, d in zip(ghi, DAYS)]
    lw = [x / sum(lw) for x in lw]
    dw = [d / 365.0 for d in DAYS]
    light_int = LOADS["lpd_w_m2"] * SITE["gfa_m2"] * occ_h * LOADS["lighting_control_factor"] / 1e6
    plug = dict(
        workstations=OCC["persons"] * OCC["attendance"] * LOADS["workstation_w"] * OCC["work_h_per_person"] * OCC["workdays"] / 1e6,
        standby=OCC["persons"] * LOADS["standby_w_per_person"] * (8760 - OCC["work_h_per_person"] * OCC["workdays"]) / 1e6,
        it_network=LOADS["it_network_kw"] * 8760 / 1000,
        kitchenettes=LOADS["kitchenette_kwh_per_floor_day"] * SITE["storeys"] * OCC["workdays"] / 1000,
        printing=LOADS["print_mwh_per_floor"] * SITE["storeys"],
        bms_security=LOADS["bms_security_kw"] * 8760 / 1000,
    )
    fan_kw = LOADS["vent_design_m3s"] * LOADS["dcv_factor"] * LOADS["sfp_kw_per_m3s"]
    fans_m = [fan_kw * occ_h * dw[m] * (1 - (LOADS["nat_vent_fan_saving_summer"] if m in (4, 5, 6, 7, 8) else 0)) / 1000
              for m in range(12)]
    people = OCC["persons"] * OCC["attendance"] * OCC["sensible_w_per_person"] * OCC["work_h_per_person"] * OCC["workdays"] / 1e6
    dhw_l_day = OCC["persons"] * OCC["attendance"] * LOADS["dhw_l_per_person_day"] + LOADS["showers_per_day"] * LOADS["shower_l"]
    dhw_draw = dhw_l_day * 4.186 * LOADS["dhw_dt_k"] / 3600 * OCC["workdays"] / 1000
    return dict(light_int=light_int, light_ext=LOADS["exterior_emergency_lighting_mwh"], light_w=lw, day_w=dw,
                plug=plug, plug_total=sum(plug.values()), elevators=LOADS["elevators_mwh"], fans_m=fans_m,
                fans=sum(fans_m), fan_kw=fan_kw, people=people, dhw_draw=dhw_draw, dhw_l_day=dhw_l_day)

# ----------------------------------------------------------------------------- dispatch
def dispatch(year, pv_ac, loads_h, batt_kwh, batt_kw):
    eta = BATTERY["one_way_eff"]
    lo, hi = BATTERY["soc_min"] * batt_kwh, BATTERY["soc_max"] * batt_kwh
    soc0 = 0.5 * batt_kwh
    for _ in range(3):                                  # iterate to a (near) cyclic state of charge
        soc = soc0
        imp = exp = ch = dis = self_direct = 0.0; pk_imp = pk_exp = 0.0
        for i in range(len(year)):
            p, l = pv_ac[i], loads_h[i]
            direct = min(p, l); self_direct += direct
            sur, de = p - direct, l - direct
            c = min(sur, batt_kw, (hi - soc) / eta) if batt_kwh else 0.0
            soc += c * eta; ch += c
            d = min(de, batt_kw, (soc - lo) * eta) if batt_kwh else 0.0
            soc -= d / eta; dis += d
            e, im = sur - c, de - d
            exp += e; imp += im; pk_exp = max(pk_exp, e); pk_imp = max(pk_imp, im)
        end = soc
        res = dict(import_mwh=imp / 1000, export_mwh=exp / 1000, charge_mwh=ch / 1000, discharge_mwh=dis / 1000,
                   direct_mwh=self_direct / 1000, soc_open_mwh=soc0 / 1000, soc_close_mwh=end / 1000,
                   loss_mwh=(ch - dis - (end - soc0)) / 1000, peak_import_kw=pk_imp, peak_export_kw=pk_exp)
        soc0 = end
    return res

# ----------------------------------------------------------------------------- main
def evaluate(opt, year, batt_kwh=None, batt_kw=None, verbose=False):
    o = OPTIONS[opt]
    batt_kwh = BATTERY["capacity_kwh"] if batt_kwh is None else batt_kwh
    batt_kw = BATTERY["power_kw"] if batt_kw is None else batt_kw
    geo = geometry()
    eu = end_uses(year)
    # --- PV
    mod_area = o["canopy_plan_m2"] * o["module_cover"]
    kwp = mod_area * PV["eff_stc"]
    dc_c, poa_c = pv_hourly(year, kwp, PV["canopy_tilt_deg"], PV["canopy_az_deg"], PV["shading_canopy"])
    f_kwp = o["facade_pv_m2"] * PV["facade_eff_stc"]
    dc_f, poa_f = pv_hourly(year, f_kwp, 90.0, 0.0, PV["facade_shading"])
    ac_f = PV["inverter_eff"] * PV["ac_wiring"] * PV["availability"]
    # day-to-day variability (3-day cycle, energy preserving) for the dispatch only
    cyc = [0.45, 1.0, 1.55]
    pv_ac = [(dc_c[i] + dc_f[i]) * ac_f * cyc[(year[i]["doy"] - 1) % 3] for i in range(8760)]
    scale = (sum(dc_c) + sum(dc_f)) * ac_f / sum(pv_ac); pv_ac = [x * scale for x in pv_ac]
    # --- thermal: internal gains to the occupied floors
    lw, dw = eu["light_w"], eu["day_w"]
    internal_m = [eu["light_int"] * lw[m] + (eu["plug_total"] + eu["elevators"] + eu["people"] + LOADS["dhw_tank_loss_mwh"]) * dw[m]
                  + 0.5 * eu["fans_m"][m] for m in range(12)]
    th = thermal(year, internal_m, geo)
    qh_m = [r["q_heat"] for r in th["monthly"]]; qc_m = [r["q_cool"] for r in th["monthly"]]
    qh, qc = sum(qh_m), sum(qc_m)
    P = PLANT
    q_dhw = eu["dhw_draw"] + LOADS["dhw_tank_loss_mwh"]
    e_heat_m = [q / P["cop_heating"] for q in qh_m]
    e_cool_m = [q * (1 - P["free_cooling_share"]) / P["eer_active_cooling"] for q in qc_m]
    e_pump_m = [P["pump_kw_per_kw_th"] * (a + b) for a, b in zip(qh_m, qc_m)]
    e_dhw_m = [q_dhw / P["cop_dhw"] * dw[m] for m in range(12)]
    e_gshp_m = [a + b + c + d for a, b, c, d in zip(e_heat_m, e_cool_m, e_pump_m, e_dhw_m)]
    e_gshp = sum(e_gshp_m)
    q_ground_ext = (qh - sum(e_heat_m)) + (q_dhw - sum(e_dhw_m))
    q_ground_rej = qc + sum(e_cool_m) + sum(e_pump_m)
    # --- hourly load build-up [kWh]
    wd_per_m = [sum(1 for r in year if r["m"] == m and r["workday"] and r["h"] == 0) for m in range(12)]
    occ_hours_m = [w * OCC["occupied_h_per_day"] for w in wd_per_m]
    p = eu["plug"]
    cont_kw = (p["standby"] + p["it_network"] + p["bms_security"] + eu["light_ext"] + 0.25 * eu["elevators"]) * 1000 / 8760
    occ_mwh_const = p["workstations"] + p["kitchenettes"] + p["printing"] + 0.75 * eu["elevators"]
    loads_h = []
    for r in year:
        m = r["m"]; l = cont_kw
        occ = r["workday"] and 7 <= r["h"] < 18
        if occ:
            l += occ_mwh_const * 1000 / sum(occ_hours_m)
            l += (eu["light_int"] * lw[m] + eu["fans_m"][m] + e_dhw_m[m] + e_cool_m[m] + e_pump_m[m] * 0.7
                  + 0.75 * e_heat_m[m]) * 1000 / occ_hours_m[m]
        l += (0.25 * e_heat_m[m] + 0.3 * e_pump_m[m]) * 1000 / (DAYS[m] * 24)
        loads_h.append(l)
    loads_total = sum(loads_h) / 1000
    ds = dispatch(year, pv_ac, loads_h, batt_kwh, batt_kw)
    use = loads_total + ds["loss_mwh"]
    gen_ac = sum(pv_ac) / 1000
    dc_total = (sum(dc_c) + sum(dc_f)) / 1000
    res = dict(
        option=opt, geometry=geo,
        pv=dict(canopy_plan_m2=o["canopy_plan_m2"], canopy_module_m2=mod_area, canopy_kwp=kwp,
                facade_module_m2=o["facade_pv_m2"], facade_kwp=f_kwp,
                canopy_poa_kwh_m2=sum(poa_c), facade_poa_kwh_m2=sum(poa_f), ghi_kwh_m2=sum(r["g"] for r in year),
                canopy_solar_in_mwh=sum(poa_c) * mod_area / 1000, facade_solar_in_mwh=sum(poa_f) * o["facade_pv_m2"] / 1000,
                canopy_dc_mwh=sum(dc_c) / 1000, facade_dc_mwh=sum(dc_f) / 1000, dc_total_mwh=dc_total,
                gen_ac_mwh=gen_ac, conversion_loss_mwh=dc_total - gen_ac,
                canopy_yield_kwh_kwp=sum(dc_c) * ac_f / kwp, facade_yield_kwh_kwp=(sum(dc_f) * ac_f / f_kwp if f_kwp else None),
                canopy_pr=sum(dc_c) * ac_f / kwp / sum(poa_c),
                monthly_gen_ac_mwh=[sum(pv_ac[i] for i in range(8760) if year[i]["m"] == m) / 1000 for m in range(12)]),
        end_use_mwh=dict(lighting_interior=eu["light_int"], lighting_exterior_emergency=eu["light_ext"],
                         plug_equipment=eu["plug_total"], elevators=eu["elevators"], ventilation_fans=eu["fans"],
                         gshp_heating=sum(e_heat_m), gshp_cooling=sum(e_cool_m), gshp_pumps=sum(e_pump_m),
                         gshp_dhw=sum(e_dhw_m), battery_losses=ds["loss_mwh"]),
        plug_breakdown_mwh=p,
        thermal=dict(th, q_heat_mwh=qh, q_cool_mwh=qc, q_dhw_mwh=q_dhw, dhw_draw_mwh=eu["dhw_draw"],
                     dhw_tank_loss_mwh=LOADS["dhw_tank_loss_mwh"], people_gain_mwh=eu["people"],
                     solar_gain_mwh=sum(r["solar_gain"] for r in th["monthly"]),
                     ground_extracted_mwh=q_ground_ext, ground_rejected_mwh=q_ground_rej, gshp_elec_mwh=e_gshp,
                     free_cooling_mwh=qc * P["free_cooling_share"], dhw_l_day=eu["dhw_l_day"],
                     monthly_gshp_elec_mwh=e_gshp_m),
        dispatch=ds, loads_total_mwh=loads_total, use_mwh=use, gen_ac_mwh=gen_ac,
        ratio=gen_ac / use, eui_kwh_m2=use * 1000 / SITE["gfa_m2"], peak_load_kw=max(loads_h),
        peak_pv_ac_kw=max(pv_ac), fan_kw=eu["fan_kw"],
        monthly_load_mwh=[sum(loads_h[i] for i in range(8760) if year[i]["m"] == m) / 1000 for m in range(12)],
        self_sufficiency=1 - ds["import_mwh"] / use, self_consumption=1 - ds["export_mwh"] / gen_ac,
    )
    return res

def main():
    year = build_year()
    out = dict(inputs=dict(SITE=SITE, CLIMATE=CLIMATE, PV=PV, ENVELOPE=ENVELOPE, OCC=OCC, LOADS=LOADS, PLANT=PLANT,
                           BATTERY=BATTERY, OPTIONS=OPTIONS, SELECTED=SELECTED, GOAL_RATIO=GOAL_RATIO))
    out["options"] = {}
    for k in OPTIONS:
        r = evaluate(k, year)
        out["options"][k] = dict(kwp=r["pv"]["canopy_kwp"] + r["pv"]["facade_kwp"], gen_ac_mwh=r["gen_ac_mwh"],
                                 use_mwh=r["use_mwh"], ratio=r["ratio"])
    sel = evaluate(SELECTED, year)
    out["selected"] = sel
    g, u = sel["gen_ac_mwh"], sel["use_mwh"]
    deg25 = (1 - PV["degradation_per_yr"]) ** 24
    out["sensitivity"] = dict(
        year25_ratio=g * deg25 / u, year25_degradation_factor=deg25,
        use_plus15_ratio=g / (u * 1.15), solar_minus5_ratio=g * 0.95 / u,
        combined_adverse_ratio=g * 0.95 / (u * 1.15),
        combined_adverse_year25_ratio=g * 0.95 * deg25 / (u * 1.15),
        breakeven_use_mwh=g / GOAL_RATIO, breakeven_eui_kwh_m2=g / GOAL_RATIO * 1000 / SITE["gfa_m2"],
        use_headroom_pct=(g / GOAL_RATIO / u - 1) * 100,
    )
    out["battery_options"] = {}
    for cap, pw in ((0, 0), (100, 50), (200, 100), (400, 150)):
        r = evaluate(SELECTED, year, cap, pw)
        out["battery_options"][str(cap)] = dict(capacity_kwh=cap, power_kw=pw, ratio=r["ratio"], loss_mwh=r["dispatch"]["loss_mwh"],
                                                import_mwh=r["dispatch"]["import_mwh"], export_mwh=r["dispatch"]["export_mwh"],
                                                self_sufficiency=r["self_sufficiency"], peak_export_kw=r["dispatch"]["peak_export_kw"])
    P = PLANT; bh_m = P["boreholes"] * P["borehole_depth_m"]; th = sel["thermal"]
    peak_ext_kw = th["peak_heat_kw"] * (1 - 1 / P["cop_heating"])
    out["borefield"] = dict(total_m=bh_m, peak_heat_kw=th["peak_heat_kw"], peak_extraction_kw=peak_ext_kw,
                            peak_w_per_m=peak_ext_kw * 1000 / bh_m, annual_extraction_kwh_per_m=th["ground_extracted_mwh"] * 1000 / bh_m,
                            net_to_ground_mwh=th["ground_rejected_mwh"] - th["ground_extracted_mwh"])
    json.dump(out, open("results.json", "w"), indent=1)
    s = sel
    print("options:", json.dumps(out["options"], indent=1))
    print("end use MWh:", json.dumps(s["end_use_mwh"], indent=1))
    print("use %.1f gen %.1f ratio %.3f EUI %.1f" % (u, g, s["ratio"], s["eui_kwh_m2"]))
    print("pv:", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in s["pv"].items() if k != "monthly_gen_ac_mwh"})
    print("thermal: H", round(th["h_heat"]), "qh", round(th["q_heat_mwh"], 1), "qc", round(th["q_cool_mwh"], 1), "peak", round(th["peak_heat_kw"], 1),
          "solar", round(th["solar_gain_mwh"], 1), th["vertical_irradiation_kwh_m2"])
    for r in th["monthly"]: print({k: round(v, 1) for k, v in r.items()})
    print("dispatch:", {k: round(v, 2) for k, v in s["dispatch"].items()}, "peak load", round(s["peak_load_kw"], 1))
    print("sens:", json.dumps(out["sensitivity"], indent=1)); print("batt:", json.dumps(out["battery_options"], indent=1))
    print("bore:", out["borefield"])

if __name__ == "__main__":
    main()
