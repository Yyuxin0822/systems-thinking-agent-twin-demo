"""Integrated copy (adds water_plant_twin switch; the single-system version is in ../energy).
Energy system for the campus building: loads, PV, battery, hourly dispatch for one representative year.
compute() returns all numbers; populate() writes them into a twinlib.Design as stocks, flows and exchanges."""
import math, calendar
import campus as C

SYS, FU, SU = "energy", "MWh/year", "MWh"
UNITS = {SYS: dict(flowUnit=FU, stockUnit=SU, flowToStockFactor=1.0)}

# End-use intensities, kWh per m2 GFA per year (assumptions: all-electric, high-performance building in Cfa climate)
EUI = dict(lighting=9.0, plug=20.0, fans_pumps=9.0, cooling=14.0, heating=6.0, dhw=3.0, misc=5.0)   # 66 kWh/m2.yr
COP = dict(cooling=4.0, heating=3.2, dhw=3.0)       # seasonal COP incl. dehumidification / defrost (assumptions)
GROUNDS = dict(site_lighting=25 * 0.040 * 4100 / 1000.0,      # 25 LED fixtures x 40 W x 4,100 h -> 4.1 MWh
               grounds_tools=1.0,                             # electric maintenance equipment charging
               ev=6 * 8.0 * 250 / 1000.0,                     # 6 ports x 8 kWh/day x 250 days -> 12 MWh
               water_plant=4.0)                               # allowance for water pumps/treatment (refined when integrated)
MODULE = dict(wp=440.0, area=2.0)                             # 22 % module
PV = dict(roof_modules=531, canopy_modules=72, roof_field_m2=1180.0, canopy_m2=160.0,
          dc_factor=0.92,        # soiling, shading, mismatch, wiring, LID
          temp_coeff=-0.0035, inverter_eff=0.975, dc_ac_ratio=1.2)
TILT_FACTOR = [1.17, 1.12, 1.07, 1.03, 1.00, 0.99, 0.99, 1.02, 1.06, 1.11, 1.16, 1.19]  # GHI -> 10 deg south plane (assumption)
BESS = dict(kwh=200.0, kw=100.0, eta_c=0.95, eta_d=0.95, min_soc=0.20, open_soc=0.50)
DAY_CYCLE = [1.35, 1.20, 0.50, 1.10, 0.25, 1.30, 1.00, 0.80, 1.40, 1.10]   # deterministic day-to-day clearness, mean 1.0
OCC_WD = [.15, .15, .15, .15, .15, .15, .3, .6, 1, 1, 1, 1, 1, 1, 1, 1, 1, .8, .5, .5, .5, .3, .15, .15]
OCC_WE = [.15] * 9 + [.3] * 8 + [.15] * 7


def day_length(m):
    n = sum(C.DAYS[:m]) + 15
    decl = math.radians(23.45) * math.sin(2 * math.pi * (284 + n) / 365)
    ws = math.acos(-math.tan(math.radians(C.LAT_DEG)) * math.tan(decl))
    return 24 * ws / math.pi


def compute(extra_loads=None, water_plant=None, pv_scale=1.0, load_scale=1.0):
    """extra_loads: {name: MWh/yr} flat loads added by other systems (integration). water_plant overrides the allowance."""
    extra_loads = extra_loads or {}
    g = dict(GROUNDS)
    if water_plant is not None:
        g["water_plant"] = water_plant
    annual = {k: v * C.GFA_M2 / 1000.0 * load_scale for k, v in EUI.items()}      # MWh/yr
    for k, v in g.items():
        annual[k] = v * load_scale
    for k, v in extra_loads.items():
        annual[k] = v * load_scale
    # month factors
    mf = {
        "lighting": [0.35 + 0.65 * o for o in C.OCC], "plug": [0.35 + 0.65 * o for o in C.OCC],
        "fans_pumps": [0.35 + 0.65 * o for o in C.OCC], "misc": [1.0] * 12, "dhw": C.OCC,
        "cooling": [max(0.0, t - 13.0) * (0.4 + 0.6 * o) for t, o in zip(C.TMEAN_C, C.OCC)],
        "heating": [max(0.0, 15.0 - t) * (0.5 + 0.5 * o) for t, o in zip(C.TMEAN_C, C.OCC)],
        "ev": C.OCC, "grounds_tools": [1.0] * 12, "water_plant": C.OCC,
    }
    diurnal = [0.5 + 0.5 * math.cos(2 * math.pi * (h - 15) / 24) for h in range(24)]    # 1 at 15:00, 0 at 03:00
    kwp = {"roof": PV["roof_modules"] * MODULE["wp"] / 1000.0, "canopy": PV["canopy_modules"] * MODULE["wp"] / 1000.0}
    marea = {"roof": PV["roof_modules"] * MODULE["area"], "canopy": PV["canopy_modules"] * MODULE["area"]}
    hours = []          # (month, weights per end use, pv shape)
    doy = 0
    for m in range(12):
        dl = day_length(m)
        sr, ss = 12 - dl / 2, 12 + dl / 2
        shape = [max(0.0, math.sin(math.pi * (h + 0.5 - sr) / dl)) ** 1.2 if sr < h + 0.5 < ss else 0.0 for h in range(24)]
        sh = sum(shape)
        shape = [x / sh for x in shape]
        night = [1.0 if not (sr + 0.5 < h + 0.5 < ss - 0.5) else 0.0 for h in range(24)]
        for d in range(1, C.DAYS[m] + 1):
            wd = calendar.weekday(C.YEAR, m + 1, d) < 5
            occ = OCC_WD if wd else OCC_WE
            clear = DAY_CYCLE[doy % len(DAY_CYCLE)]
            doy += 1
            for h in range(24):
                w = {}
                for k in annual:
                    if k in ("lighting", "plug", "fans_pumps", "dhw", "water_plant"):
                        w[k] = mf[k][m] * occ[h]
                    elif k == "cooling":
                        w[k] = mf[k][m] * occ[h] * (0.5 + 0.5 * diurnal[h])
                    elif k == "heating":
                        w[k] = mf[k][m] * max(occ[h], 0.3) * (1.3 - 0.6 * diurnal[h])
                    elif k == "ev":
                        w[k] = mf[k][m] * (1.0 if wd and 8 <= h < 17 else 0.0)
                    elif k == "site_lighting":
                        w[k] = night[h]
                    else:
                        w[k] = 1.0          # misc, grounds tools and flat extra loads
                hours.append((m, w, shape[h] * clear))
    tot = {k: sum(hh[1][k] for hh in hours) for k in annual}
    # normalise the clearness cycle so each month keeps its mean irradiation
    msum = [0.0] * 12
    for m, _, s in hours:
        msum[m] += s
    poa_day = [g_ * f for g_, f in zip(C.GHI_KWH_M2_DAY, TILT_FACTOR)]
    tcell = [t + 4.0 + 25.0 for t in C.TMEAN_C]                       # daytime ambient + 25 K rise (assumption)
    ftemp = [1 + PV["temp_coeff"] * (tc - 25.0) for tc in tcell]
    cap, soc = BESS["kwh"], BESS["kwh"] * BESS["open_soc"]
    acc = dict(solar={"roof": 0.0, "canopy": 0.0}, dc={"roof": 0.0, "canopy": 0.0}, ac=0.0, imp=0.0, exp=0.0,
               chg=0.0, dis=0.0, load={k: 0.0 for k in annual}, peak_load=0.0, peak_exp=0.0, peak_imp=0.0,
               month_gen=[0.0] * 12, month_load=[0.0] * 12, min_soc=soc)
    for m, w, s in hours:
        poa_h = poa_day[m] * C.DAYS[m] * s / msum[m]                  # kWh/m2 in this hour
        dc = {a: kwp[a] * poa_h * PV["dc_factor"] * ftemp[m] * pv_scale for a in kwp}     # kWh
        ac = sum(dc.values()) * PV["inverter_eff"]
        ac = min(ac, sum(kwp.values()) / PV["dc_ac_ratio"])          # inverter clipping
        clip = sum(dc.values()) * PV["inverter_eff"] - ac
        if clip > 0:                                                  # clipped energy never leaves the modules
            f = (sum(dc.values()) - clip / PV["inverter_eff"]) / sum(dc.values())
            dc = {a: v * f for a, v in dc.items()}
        ld = {k: annual[k] * 1000.0 * w[k] / tot[k] for k in annual}
        load = sum(ld.values())
        net = ac - load
        chg = dis = 0.0
        if net > 0:
            chg = min(net, BESS["kw"], (cap - soc) / BESS["eta_c"])
            soc += chg * BESS["eta_c"]
            acc["exp"] += net - chg
            acc["peak_exp"] = max(acc["peak_exp"], net - chg)
        else:
            dis = min(-net, BESS["kw"], max(0.0, soc - cap * BESS["min_soc"]) * BESS["eta_d"])
            soc -= dis / BESS["eta_d"]
            acc["imp"] += -net - dis
            acc["peak_imp"] = max(acc["peak_imp"], -net - dis)
        acc["chg"] += chg
        acc["dis"] += dis
        acc["min_soc"] = min(acc["min_soc"], soc)
        acc["ac"] += ac
        for a in kwp:
            acc["solar"][a] += poa_h * marea[a] * pv_scale
            acc["dc"][a] += dc[a]
        for k in annual:
            acc["load"][k] += ld[k]
        acc["peak_load"] = max(acc["peak_load"], load)
        acc["month_gen"][m] += ac
        acc["month_load"][m] += load
    k2M = 1 / 1000.0
    r = dict(kwp=kwp, module_area=marea, annual_load=annual)
    r["solar"] = {a: v * k2M for a, v in acc["solar"].items()}
    r["dc"] = {a: v * k2M for a, v in acc["dc"].items()}
    r["ac"] = acc["ac"] * k2M
    r["inv_loss"] = sum(r["dc"].values()) - r["ac"]
    r["imp"], r["exp"], r["chg"], r["dis"] = (acc[k] * k2M for k in ("imp", "exp", "chg", "dis"))
    r["bess_open"], r["bess_close"] = cap * BESS["open_soc"] * k2M, soc * k2M
    r["bess_loss"] = r["chg"] - r["dis"] - (r["bess_close"] - r["bess_open"])
    r["end_use"] = sum(annual.values())
    r["use"] = r["end_use"] + r["bess_loss"]                    # annual site energy use incl. storage losses
    r["ratio"] = r["ac"] / r["use"]
    r["self_sufficiency"] = 1 - r["imp"] / r["end_use"]
    r["self_consumption"] = 1 - r["exp"] / r["ac"]
    r["yield_kwh_per_kwp"] = r["ac"] * 1000.0 / sum(kwp.values())
    r["peak_load_kw"], r["peak_export_kw"], r["peak_import_kw"] = acc["peak_load"], acc["peak_exp"], acc["peak_imp"]
    r["month_gen"] = [x * k2M for x in acc["month_gen"]]
    r["month_load"] = [x * k2M for x in acc["month_load"]]
    r["min_soc_kwh"] = acc["min_soc"]
    r["eui_building"] = sum(EUI.values())
    r["eui_site"] = r["use"] * 1000.0 / C.GFA_M2
    # thermal side of the heat pumps
    a = annual
    r["thermal"] = dict(heat_delivered=a["heating"] * COP["heating"], ambient_to_hp=a["heating"] * (COP["heating"] - 1),
                        cool_extracted=a["cooling"] * COP["cooling"], rejected=a["cooling"] * (COP["cooling"] + 1),
                        dhw_heat=a["dhw"] * COP["dhw"], ambient_to_hpwh=a["dhw"] * (COP["dhw"] - 1))
    r["bldg_elec"] = a["lighting"] + a["plug"] + a["fans_pumps"] + a["misc"]
    r["bldg_closure_out"] = r["bldg_elec"] + r["thermal"]["heat_delivered"] + r["thermal"]["dhw_heat"] - r["thermal"]["cool_extracted"]
    return r


def populate(D, r, extra_targets=None, water_plant_twin=True):
    """extra_targets: {load name: (twin id, flow display, description)} for loads added by other systems."""
    a, th = r["annual_load"], r["thermal"]
    yr = "total over the operating year"
    site = D.twin("site", "process", "Campus site, 0.5 ha parcel (container for on-site assets)", "Campus site 0.5 ha", SYS)
    bld = D.twin("building", "output", "Campus building, 3,400 m2 GFA on two storeys: lighting, plug loads, fans and pumps, lift, IT",
                 "Campus building", SYS, parent=site)
    roofpv = D.twin("roof-pv", "input", f"Rooftop PV array, {r['kwp']['roof']:.1f} kWp, {PV['roof_modules']} modules at 10 deg south on {PV['roof_field_m2']:,.0f} m2 of roof",
                    "Rooftop PV array", SYS, parent=bld)
    canpv = D.twin("canopy-pv", "input", f"Parking canopy PV array, {r['kwp']['canopy']:.1f} kWp, 72 modules over 160 m2 of parking",
                   "Parking canopy PV", SYS, parent=site)
    inv = D.twin("inverters", "process", f"PV string inverters and AC combiner, {sum(r['kwp'].values()) / PV['dc_ac_ratio']:.0f} kW AC", "PV inverters", SYS, parent=bld)
    swb = D.twin("switchboard", "process", "Main switchboard, utility meter and microgrid controller", "Main switchboard", SYS, parent=bld)
    bess = D.twin("bess", "process", "Battery energy storage system, LFP, 200 kWh / 100 kW, AC-coupled", "Battery", SYS, parent=site)
    hp = D.twin("heat-pumps", "process", "Air-source heat pump plant (VRF with dedicated outdoor-air unit and energy recovery)",
                "Heat pump plant", SYS, parent=bld)
    hpwh = D.twin("hpwh", "process", "Heat pump water heater with storage tank", "Heat pump water heater", SYS, parent=bld)
    ev = D.twin("ev-chargers", "output", "EV charging stations, 6 level-2 ports under the parking canopy", "EV chargers", SYS, parent=site)
    lit = D.twin("site-lighting", "output", "Site lighting (25 LED fixtures) and grounds-equipment charging", "Site lighting & tools", SYS, parent=site)
    wp = D.twin("water-plant", "output", "Water pump and treatment room (pumps, UV, controls)", "Water pump & treatment", SYS, parent=bld) if water_plant_twin else None
    grid = D.twin("grid", "output", "Utility distribution grid (off site): takes surplus, supplies shortfall", "Utility grid", SYS, onsite=False,
                  note="Acts as both source and sink; classed as output because the annual net flow is export.")
    D.set_site(site)
    D.stock(bess, "bess_energy", "electricity stored in the battery", "Stored electricity", r["bess_open"], r["bess_close"], SU, SYS,
            basis="calculated", method="hourly dispatch simulation, opening state of charge 50 %", timeBasis="opening 2027-01-01 00:00, closing 2027-12-31 24:00",
            capacity="200 kWh usable energy, 100 kW power; 20 % reserve kept for critical loads")
    sim = "hourly PV-load-battery simulation over 365 days (energy_model.py)"
    for key, tw, nm in (("roof", roofpv, "Rooftop PV array"), ("canopy", canpv, "Parking canopy PV")):
        D.exchange(tw, f"solar-{key}", "inflow", "solar irradiation on the module plane", "Sunlight on modules", r["solar"][key], FU, SYS,
                   basis="calculated", method="monthly GHI x tilt factor x module area", timeBasis=yr)
        D.flow(tw, inv, f"dc_{key}", "DC electricity from PV modules", "PV DC output", r["dc"][key], FU, SYS,
               basis="calculated", method=sim + "; kWp x plane irradiation x 0.92 x temperature factor", timeBasis=yr)
        D.exchange(tw, f"pvloss-{key}", "outflow", "sunlight reflected or released as heat by the modules", "Reflection & heat",
                   r["solar"][key] - r["dc"][key], FU, SYS, basis="closure", method="irradiation minus DC output", timeBasis=yr)
    D.flow(inv, swb, "ac_pv", "AC electricity generated on site by PV", "PV AC generation", r["ac"], FU, SYS,
           basis="calculated", method=sim + "; inverter efficiency 97.5 %, DC/AC 1.2", timeBasis=yr)
    D.exchange(inv, "inv-loss", "outflow", "inverter conversion heat loss", "Inverter heat loss", r["inv_loss"], FU, SYS,
               basis="calculated", method="DC in minus AC out", timeBasis=yr)
    D.flow(swb, bess, "bess_charge", "electricity charged to the battery", "Battery charging", r["chg"], FU, SYS, basis="calculated", method=sim, timeBasis=yr)
    D.flow(bess, swb, "bess_discharge", "electricity discharged from the battery", "Battery discharge", r["dis"], FU, SYS, basis="calculated", method=sim, timeBasis=yr)
    D.exchange(bess, "bess-loss", "outflow", "battery charge and discharge heat loss", "Battery heat loss", r["bess_loss"], FU, SYS,
               basis="calculated", method="charge - discharge - change in stored energy; 95 % each way", timeBasis=yr)
    D.flow(grid, swb, "grid_import", "electricity imported from the utility grid", "Grid import", r["imp"], FU, SYS, basis="calculated", method=sim, timeBasis=yr)
    D.flow(swb, grid, "grid_export", "surplus electricity exported to the utility grid", "Grid export", r["exp"], FU, SYS, basis="calculated", method=sim, timeBasis=yr)
    eu = "end-use intensity x 3,400 m2 (assumption), shaped by occupancy and climate"
    D.flow(swb, bld, "el_building", "electricity for lighting, plug loads, fans, pumps, lift and IT", "Building electricity", r["bldg_elec"], FU, SYS,
           basis="assumption", method=eu + ": lighting 9, plug 20, fans/pumps 9, misc 5 kWh/m2.yr", timeBasis=yr)
    D.flow(swb, hp, "el_hvac", "electricity for space cooling, dehumidification and heating", "Heat pump electricity", a["cooling"] + a["heating"], FU, SYS,
           basis="assumption", method=eu + ": cooling 14, heating 6 kWh/m2.yr", timeBasis=yr)
    D.flow(swb, hpwh, "el_dhw", "electricity for water heating", "Water heater electricity", a["dhw"], FU, SYS, basis="assumption", method=eu + ": 3 kWh/m2.yr", timeBasis=yr)
    D.flow(swb, ev, "el_ev", "electricity for EV charging", "EV charging", a["ev"], FU, SYS, basis="assumption", method="6 ports x 8 kWh/day x 250 days", timeBasis=yr)
    D.flow(swb, lit, "el_site", "electricity for site lighting and grounds equipment", "Site lighting & tools", a["site_lighting"] + a["grounds_tools"], FU, SYS,
           basis="assumption", method="25 x 40 W x 4,100 h + 1 MWh equipment charging", timeBasis=yr)
    use_flows = ["el_building", "el_hvac", "el_dhw", "el_ev", "el_site"]
    if water_plant_twin:
        D.flow(swb, wp, "el_water", "electricity for water pumping and treatment", "Water plant electricity", a["water_plant"], FU, SYS,
               basis="assumption", method="allowance of 4 MWh/yr pending the water design", timeBasis=yr)
        use_flows.append("el_water")
    for k, (tw, disp, desc, method) in (extra_targets or {}).items():
        D.flow(swb, tw, f"el_{k}", desc, disp, a[k], FU, SYS, basis="calculated", method=method, timeBasis=yr)
        D.exchange(tw, f"heat-{k}", "outflow", f"{desc}: dissipated as heat", "Dissipated heat", a[k], FU, SYS,
                   basis="closure", method="all electricity ends as heat", timeBasis=yr)
        use_flows.append(f"el_{k}")
    # thermal side
    hpm = "electricity x seasonal COP (cooling 4.0, heating 3.2, hot water 3.0; assumptions)"
    D.flow(hp, bld, "heat_delivered", "space heat delivered to the building", "Space heating", th["heat_delivered"], FU, SYS, basis="calculated", method=hpm, timeBasis=yr)
    D.flow(bld, hp, "cool_extracted", "heat removed from the building by cooling", "Heat removed by cooling", th["cool_extracted"], FU, SYS, basis="calculated", method=hpm, timeBasis=yr)
    D.exchange(hp, "hp-ambient-in", "inflow", "heat drawn from outdoor air in heating mode", "Ambient heat in", th["ambient_to_hp"], FU, SYS, basis="calculated", method=hpm, timeBasis=yr)
    D.exchange(hp, "hp-reject", "outflow", "heat rejected to outdoor air in cooling mode", "Heat rejected outdoors", th["rejected"], FU, SYS, basis="calculated", method=hpm, timeBasis=yr)
    D.flow(hpwh, bld, "dhw_heat", "heat delivered in domestic hot water", "Hot water heat", th["dhw_heat"], FU, SYS, basis="calculated", method=hpm, timeBasis=yr)
    D.exchange(hpwh, "hpwh-ambient-in", "inflow", "heat drawn from plant-room air by the water heater", "Ambient heat in", th["ambient_to_hpwh"], FU, SYS, basis="calculated", method=hpm, timeBasis=yr)
    D.exchange(bld, "bldg-net-heat", "outflow", "net heat lost by the building through envelope, ventilation and drains, after solar and occupant gains",
               "Net building heat loss", r["bldg_closure_out"], FU, SYS, basis="closure",
               method="building electricity + heating + hot water heat - heat removed by cooling; gross gains and losses not simulated", timeBasis=yr)
    D.exchange(ev, "ev-out", "outflow", "energy leaving the site in vehicle batteries, plus charger heat loss", "To vehicles & heat", a["ev"], FU, SYS,
               basis="closure", method="all charging energy leaves in vehicles or as heat", timeBasis=yr)
    D.exchange(lit, "site-light-out", "outflow", "site lighting and tools: light and heat released outdoors", "Light & heat", a["site_lighting"] + a["grounds_tools"], FU, SYS,
               basis="closure", method="all electricity ends as light and heat", timeBasis=yr)
    if water_plant_twin:
        D.exchange(wp, "water-plant-heat", "outflow", "water plant: pump work and UV dissipated as heat", "Dissipated heat", a["water_plant"], FU, SYS,
                   basis="closure", method="all electricity ends as heat", timeBasis=yr)
    D.unresolved("bldg-gross-gains", bld, "inflow", SYS, "gross solar and occupant heat gains to the building", FU,
                 "no building thermal simulation was run; only the net of gains and losses is derived by closure",
                 "building heat balance closes only through the net closure term; end-use intensities are assumptions, not simulated")
    D.unresolved("bldg-gross-losses", bld, "outflow", SYS, "gross envelope, ventilation and drain heat losses from the building", FU,
                 "no building thermal simulation was run", "as above")
    K = D.K
    D.kpi(id="E1", name="on-site generation / annual site energy use (goal: at least 105 %)", kind="goal",
          num=[f"{K}_f_ac_pv"], den=[f"{K}_f_{k}" for k in use_flows] + [f"{D.P}-x-bess-loss"], op=">=", target=1.05,
          reported=round(r["ratio"], 6), unit="ratio",
          definition="PV AC output at the inverter terminals over the year, divided by all electricity used on site: building, heat pumps, water heating, EV charging, site lighting, water plant and battery losses. Boundary: the 0.5 ha parcel. Grid exchange is netted annually.")
    D.kpi(id="E2", name="net annual export to grid (export - import)", kind="derived", num=[f"{K}_f_grid_export"], numMinus=[f"{K}_f_grid_import"],
          reported=round(r["exp"] - r["imp"], 6), unit=FU)
    return dict(site=site, building=bld, switchboard=swb, water_plant=wp, grid=grid, heat_pumps=hp)
