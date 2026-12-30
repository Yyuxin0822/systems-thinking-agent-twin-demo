"""Water metabolism model of the harbor district: drinking water, wastewater, pollutants and rainwater."""


def params():
    return dict(
        # --- given in the brief
        residents=25000, norm_lpd=200.0, target_lpd=100.0, pollutant_cut=0.50,
        land_ha=150.0, water_ha=50.0,
        # --- household water use, litres per person per day (design assumptions)
        use_design=[("Shower and bath", 35.0), ("Toilet", 13.0), ("Laundry", 10.0), ("Kitchen and dishwasher", 13.0),
                    ("Wash basin", 11.0), ("Drinking and cooking", 5.0), ("Cleaning and other", 5.0)],
        use_norm=[("Shower and bath", 65.0), ("Toilet", 45.0), ("Laundry", 30.0), ("Kitchen and dishwasher", 25.0),
                  ("Wash basin", 15.0), ("Drinking and cooking", 5.0), ("Cleaning and other", 15.0)],
        nonres_lpd=3.6,          # schools, shops, services: litres per resident per day
        leak_frac=0.03,          # new welded PE network with district metering
        consumed_frac=0.05,      # share of delivered water not returned to the sewer
        sewer_infiltration=0.05, # groundwater entering tight new sewers, share of sewage
        sludge_ds_kg_p=20.0, sludge_ds_share=0.25,
        # --- rain (assumptions)
        rain_mm=550.0, harbor_evap_mm=500.0,
        ha=dict(groof=10.0, croof=10.0, streets=40.0, yards=20.0, parks=65.0, canal=5.0),
        groof_et=0.50, croof_evap=0.10, cistern_m3=10000.0, cistern_parks=7000.0, cistern_streets=3000.0,
        cistern_stock=300.0, cistern_cap=600.0,
        streets_evap=0.15, treat_share=0.90, swt_loss=0.05, swt_cap_m3=6000.0, first_flush_mm=15.0,
        yards_et=0.40, yards_inf=0.30, parks_et=0.55, parks_inf=0.25,
        canal_evap=25000.0, canal_open=40000.0, canal_close=41000.0, canal_cap=55000.0,
        harbor_depth_m=5.0,
        # --- pollutants in raw wastewater (assumptions)
        n_norm_gpd=13.5, n_design_gpd=13.0,     # g N per person per day
        p_norm_gpd=2.0, p_design_gpd=1.5,       # g P per person per day (phosphate-free products)
        # metals index (Cu+Zn+Pb+Ni+Cr+Cd+Hg), g per person per year by source: (city norm, design)
        metals=[("Households: food, body care, products", 8.75, 7.875),
                ("Tap-water pipes and fittings", 6.25, 1.25),
                ("Stormwater in combined sewers", 6.25, 0.0),
                ("Shops, schools, services", 2.5, 1.75),
                ("Groundwater leaking into sewers", 1.25, 0.625)],
        # treatment: city norm plant versus the district line (enhanced nitrogen removal, filtration)
        n_removal_norm=0.60, p_removal_norm=0.90,
        n_eff=0.15, n_sludge=0.18, p_eff=0.03, metals_sludge=0.80,
        # metals washed off traffic surfaces
        street_metals_kg=100.0, swt_retention=0.70,
    )


def compute(p):
    r, log = {}, []

    def L(name, value, unit, how):
        log.append((name, value, unit, how))
        return value

    P = p["residents"]
    hh = sum(v for _, v in p["use_design"])
    r["hh_lpd"] = L("Household drinking water use", hh, "l/person/day", "sum of end uses")
    res = hh * P * 365 / 1000
    non = p["nonres_lpd"] * P * 365 / 1000
    deliv = res + non
    supply = L("Drinking water supplied to the district", deliv / (1 - p["leak_frac"]), "m3/yr",
               "(households + premises) / (1 - 3 % leakage)")
    r.update(res=res, non=non, deliv=deliv, supply=supply, leak=supply - deliv)
    r["all_lpd"] = L("Drinking water per resident incl. premises and leakage", supply / P / 365 * 1000,
                     "l/person/day", "supply / 25,000 / 365")
    r["norm_supply"] = p["norm_lpd"] * P * 365 / 1000
    sewage = deliv * (1 - p["consumed_frac"])
    infil = sewage * p["sewer_infiltration"]
    ww = L("Wastewater reaching the treatment works", sewage + infil, "m3/yr", "95 % of deliveries + 5 % infiltration")
    sludge_w = p["sludge_ds_kg_p"] * P / 1000 / p["sludge_ds_share"] * (1 - p["sludge_ds_share"])
    r.update(sewage=sewage, consumed=deliv - sewage, infil=infil, ww=ww, sludge_w=sludge_w, effluent=ww - sludge_w)
    # rain
    mm = p["rain_mm"]
    rain = {k: a * 10 * mm for k, a in p["ha"].items()}     # ha x 10 x mm = m3
    r["rain"] = rain
    r["rain_land"] = L("Rain on land", sum(rain.values()), "m3/yr", "150 ha x 550 mm")
    r["rain_harbor"] = p["water_ha"] * 10 * mm
    g_et = rain["groof"] * p["groof_et"]
    c_ev = rain["croof"] * p["croof_evap"]
    c_canal = rain["croof"] - c_ev - p["cistern_m3"]
    s_ev = rain["streets"] * p["streets_evap"] + p["cistern_streets"]
    s_run = rain["streets"] + p["cistern_streets"] - s_ev
    s_treat = s_run * p["treat_share"]
    swt_loss = s_treat * p["swt_loss"]
    y_et, y_inf = rain["yards"] * p["yards_et"], rain["yards"] * p["yards_inf"]
    y_run = rain["yards"] - y_et - y_inf
    pk_et = rain["parks"] * p["parks_et"] + p["cistern_parks"]
    pk_inf = rain["parks"] * p["parks_inf"]
    pk_run = rain["parks"] + p["cistern_parks"] - pk_et - pk_inf
    canal_in = rain["canal"] + (rain["groof"] - g_et) + c_canal + (s_treat - swt_loss) + y_run + pk_run
    canal_out = canal_in - p["canal_evap"] - (p["canal_close"] - p["canal_open"])
    bypass = s_run - s_treat
    h_evap = p["water_ha"] * 10 * p["harbor_evap_mm"]
    h_sea = r["rain_harbor"] + canal_out + bypass - h_evap
    r.update(g_et=g_et, g_run=rain["groof"] - g_et, c_ev=c_ev, c_canal=c_canal, s_ev=s_ev, s_run=s_run,
             s_treat=s_treat, bypass=bypass, swt_loss=swt_loss, swt_out=s_treat - swt_loss, y_et=y_et, y_inf=y_inf,
             y_run=y_run, pk_et=pk_et, pk_inf=pk_inf, pk_run=pk_run, canal_in=canal_in, canal_out=canal_out,
             h_evap=h_evap, h_sea=h_sea)
    et = g_et + c_ev + s_ev + swt_loss + y_et + pk_et + p["canal_evap"]
    inf = y_inf + pk_inf
    to_h = canal_out + bypass
    r.update(ret_et=et, ret_inf=inf, ret_harbor=to_h)
    L("Land rain returned by evaporation and plants", et, "m3/yr", "sum over surfaces (includes re-used cistern water)")
    L("Land rain returned by infiltration", inf, "m3/yr", "courtyards 30 %, parks 25 %")
    L("Land rain returned to the harbor through canals", to_h, "m3/yr", "canal outflow + street overflow")
    r["first_flush"] = L("First-flush volume from traffic surfaces", p["ha"]["streets"] * 10 * p["first_flush_mm"]
                         * (1 - p["streets_evap"]), "m3", "40 ha x 15 mm x 0.85")
    # pollutants
    g2t = P * 365 / 1e6
    n_norm, n_des = p["n_norm_gpd"] * g2t, p["n_design_gpd"] * g2t
    p_norm, p_des = p["p_norm_gpd"] * g2t, p["p_design_gpd"] * g2t
    m_norm = sum(a for _, a, _ in p["metals"]) * P / 1000
    m_des = sum(b for _, _, b in p["metals"]) * P / 1000
    m_bld = (p["metals"][0][2] + p["metals"][1][2] + p["metals"][3][2]) * P / 1000
    m_inf = p["metals"][4][2] * P / 1000
    r.update(n_norm=n_norm, n_des=n_des, p_norm=p_norm, p_des=p_des, m_norm=m_norm, m_des=m_des, m_bld=m_bld,
             m_inf=m_inf)
    r["n_eff"], r["n_sl"] = n_des * p["n_eff"], n_des * p["n_sludge"]
    r["n_air"] = n_des - r["n_eff"] - r["n_sl"]
    r["p_eff"] = p_des * p["p_eff"]
    r["p_sl"] = p_des - r["p_eff"]
    r["m_sl"] = m_des * p["metals_sludge"]
    r["m_eff"] = m_des - r["m_sl"]
    r["n_eff_norm"] = n_norm * (1 - p["n_removal_norm"])
    r["p_eff_norm"] = p_norm * (1 - p["p_removal_norm"])
    sm = p["street_metals_kg"]
    r["sm_treat"] = sm * p["treat_share"]
    r["sm_bypass"] = sm - r["sm_treat"]
    r["sm_kept"] = r["sm_treat"] * p["swt_retention"]
    r["sm_canal"] = r["sm_treat"] - r["sm_kept"]
    k = dict(
        metals_cut=1 - m_des / m_norm, n_raw_cut=1 - n_des / n_norm, p_raw_cut=1 - p_des / p_norm,
        n_sea_cut=1 - r["n_eff"] / r["n_eff_norm"], p_sea_cut=1 - r["p_eff"] / r["p_eff_norm"],
        water_cut=1 - r["all_lpd"] / p["norm_lpd"],
        storm_to_sewer=0.0, et_share=et / r["rain_land"], inf_share=inf / r["rain_land"],
        harbor_share=to_h / r["rain_land"],
    )
    r["kpi"] = k
    L("Metals index in raw wastewater", m_des, "kg/yr", "sum of sources x 25,000")
    L("Metals index, city norm", m_norm, "kg/yr", "sum of sources x 25,000")
    L("Nitrogen to the sea after treatment", r["n_eff"], "t/yr", "13 g/person/day, 15 % in effluent")
    L("Nitrogen to the sea, city norm", r["n_eff_norm"], "t/yr", "13.5 g/person/day, 60 % removal")
    L("Phosphorus to the sea after treatment", r["p_eff"], "t/yr", "1.5 g/person/day, 3 % in effluent")
    L("Phosphorus to the sea, city norm", r["p_eff_norm"], "t/yr", "2.0 g/person/day, 90 % removal")
    r["log"] = log
    return r


def path_flow(d, path, fid, qname, display, value, system, basis):
    for i in range(len(path) - 1):
        d.flow(path[i], path[i + 1], f"{fid}_{i + 1}" if len(path) > 2 else fid, qname, display, value, system, basis)


def build(d, p, r, sludge_path=("wwtp", "farm")):
    W, N, PH, M = "water", "nitrogen", "phosphorus", "metals"
    T, F, X = d.twin, d.flow, d.exchange
    T("wworks", "input", "City waterworks and trunk main", "City waterworks", W, onsite=False)
    T("wnet", "process", "Drinking water network of the district (metered zones)", "Drinking water network", W)
    T("bld", "process", "Building stock: 11,000 apartments and 110,000 m2 of schools, shops and services",
      "Buildings", W, note="Water-efficient fittings and appliances, apartment-level metering.")
    T("sewer", "process", "Separate sanitary sewer network (no stormwater connections)", "Sanitary sewers", W)
    T("groof", "process", "Green roofs (10 ha, extensive planting)", "Green roofs", W)
    T("croof", "process", "Other roofs (10 ha) with downpipes to cisterns and canals", "Other roofs", W)
    T("cist", "process", "Rainwater cisterns for irrigation and street cleaning (600 m3)", "Rainwater cisterns", W)
    T("streets", "process", "Streets, quays and other traffic surfaces (40 ha)", "Streets and quays", W)
    T("swt", "process", "Stormwater treatment: settling basins and planted biofilters (1.5 ha)",
      "Stormwater treatment", W)
    T("yards", "process", "Courtyards with permeable paving and rain gardens (20 ha)", "Courtyards", W)
    T("parks", "process", "Parks, green corridors and shoreline planting on clean fill (65 ha)", "Parks", W)
    T("canal", "process", "Stormwater canals and ponds (5 ha)", "Stormwater canals", W)
    T("harbor", "output", "Harbor basin inside the district (50 ha of water)", "Harbor basin", W)
    T("wwtp", "process", "Wastewater treatment works (district share)", "Wastewater works", W, onsite=False,
      note="District line with enhanced nitrogen removal, phosphorus precipitation and filtration.")
    T("outfall", "output", "Sea outfall of the wastewater works", "Sea outfall", W, onsite=False)
    T("farm", "output", "Arable land receiving certified biosolids", "Farmland", W, onsite=False)

    # drinking water and wastewater
    F("wworks", "wnet", "wt_supply", "drinking water supplied", "Drinking water supply", r["supply"], W,
      "deliveries / 0.97")
    F("wnet", "bld", "wt_deliv", "drinking water delivered to buildings", "Drinking water", r["deliv"], W,
      "25,000 x (92 household + 3.6 premises) l/day")
    X("wnet", "wt_leak", "outflow", "network leakage to ground", "Leakage", r["leak"], W, "3 % of supply")
    F("bld", "sewer", "wt_sewage", "household and premises wastewater", "Wastewater", r["sewage"], W,
      "95 % of deliveries")
    X("bld", "wt_consumed", "outflow", "water evaporated or consumed in buildings", "Consumed water",
      r["consumed"], W, "5 % of deliveries")
    X("sewer", "wt_infil", "inflow", "groundwater infiltrating into sewers", "Sewer infiltration", r["infil"], W,
      "5 % of sewage")
    F("sewer", "wwtp", "wt_ww", "wastewater to treatment works", "Wastewater", r["ww"], W, "sewage + infiltration")
    F("wwtp", "outfall", "wt_effluent", "treated effluent", "Treated effluent", r["effluent"], W,
      "inflow - water in dewatered sludge")
    path_flow(d, sludge_path, "wt_sludge_water", "water contained in dewatered biosolids", "Water in biosolids",
              r["sludge_w"], W, "20 kg dry solids per person per year at 25 % dry solids")
    # rain
    names = dict(groof="green roofs", croof="other roofs", streets="streets and quays", yards="courtyards",
                 parks="parks", canal="canals and ponds")
    for k, v in r["rain"].items():
        X(k, "wt_rain_" + k, "inflow", "rain on " + names[k], "Rain", v, W,
          f"{p['ha'][k]:.0f} ha x {p['rain_mm']:.0f} mm")
    X("harbor", "wt_rain_harbor", "inflow", "rain on the harbor basin", "Rain", r["rain_harbor"], W, "50 ha x 550 mm")
    X("groof", "wt_et_groof", "outflow", "evapotranspiration from green roofs", "Evapotranspiration", r["g_et"], W,
      "50 % annual retention (assumption)")
    F("groof", "canal", "wt_groof_run", "green roof runoff", "Roof runoff", r["g_run"], W, "rain - retention")
    X("croof", "wt_ev_croof", "outflow", "evaporation from other roofs", "Evaporation", r["c_ev"], W, "10 % of rain")
    F("croof", "cist", "wt_croof_cist", "roof runoff harvested", "Harvested rain", p["cistern_m3"], W,
      "demand of irrigation and street cleaning")
    F("croof", "canal", "wt_croof_run", "roof runoff to canals", "Roof runoff", r["c_canal"], W,
      "rain - evaporation - harvested")
    F("cist", "parks", "wt_irrig", "rainwater for irrigation", "Irrigation water", p["cistern_parks"], W,
      "assumption: about 11 mm per year on 65 ha")
    F("cist", "streets", "wt_clean", "rainwater for street cleaning", "Street cleaning water", p["cistern_streets"],
      W, "assumption")
    d.stock("cist", "wt_cistern", "rainwater held in cisterns", "Cistern water", p["cistern_stock"],
            p["cistern_stock"], W, "assumed half full at both period ends", capacity=p["cistern_cap"])
    X("streets", "wt_ev_streets", "outflow", "evaporation from traffic surfaces", "Evaporation", r["s_ev"], W,
      "15 % of rain + all cleaning water")
    F("streets", "swt", "wt_street_treat", "street runoff to treatment", "Street runoff", r["s_treat"], W,
      "90 % of annual runoff arrives in events within the 15 mm first-flush capacity (assumption)")
    F("streets", "harbor", "wt_street_bypass", "street runoff overflowing treatment in heavy rain",
      "Heavy-rain overflow", r["bypass"], W, "10 % of annual runoff")
    X("swt", "wt_swt_loss", "outflow", "evapotranspiration from biofilters", "Evapotranspiration", r["swt_loss"], W,
      "5 % of inflow")
    F("swt", "canal", "wt_swt_out", "treated street runoff", "Treated runoff", r["swt_out"], W, "inflow - losses")
    X("yards", "wt_et_yards", "outflow", "evapotranspiration from courtyards", "Evapotranspiration", r["y_et"], W,
      "40 % of rain")
    X("yards", "wt_inf_yards", "outflow", "infiltration to groundwater under courtyards", "Infiltration", r["y_inf"],
      W, "30 % of rain")
    F("yards", "canal", "wt_yard_run", "courtyard runoff", "Courtyard runoff", r["y_run"], W, "30 % of rain")
    X("parks", "wt_et_parks", "outflow", "evapotranspiration from parks", "Evapotranspiration", r["pk_et"], W,
      "55 % of rain + all irrigation water")
    X("parks", "wt_inf_parks", "outflow", "infiltration to groundwater under parks", "Infiltration", r["pk_inf"], W,
      "25 % of rain; limited because infiltration is allowed only through clean fill")
    F("parks", "canal", "wt_park_run", "park runoff", "Park runoff", r["pk_run"], W, "20 % of rain")
    X("canal", "wt_ev_canal", "outflow", "evaporation from canals and ponds", "Evaporation", p["canal_evap"], W,
      "500 mm on 5 ha")
    d.stock("canal", "wt_canal", "water held in canals and ponds", "Canal water", p["canal_open"], p["canal_close"],
            W, "5 ha x 0.8 m on 1 January; 2 cm higher on 31 December (assumption)", capacity=p["canal_cap"])
    F("canal", "harbor", "wt_canal_out", "canal outflow over weirs to the harbor", "Canal outflow", r["canal_out"],
      W, "inflows - evaporation - stock change")
    X("harbor", "wt_ev_harbor", "outflow", "evaporation from the harbor basin", "Evaporation", r["h_evap"], W,
      "50 ha x 500 mm")
    X("harbor", "wt_sea", "outflow", "net outflow from the basin to the open sea (closure term)",
      "Net outflow to sea", r["h_sea"], W, "rain + canal outflow + overflow - evaporation, at constant basin volume")
    hv = p["water_ha"] * 1e4 * p["harbor_depth_m"]
    d.stock("harbor", "wt_harbor", "water in the harbor basin", "Basin water", hv, hv, W,
            "50 ha x 5 m mean depth (assumption); sea level taken as equal at both period ends")
    # nitrogen and phosphorus
    for sysn, sid, tot, eff, sl, label in [(N, "n", r["n_des"], r["n_eff"], r["n_sl"], "nitrogen"),
                                           (PH, "p", r["p_des"], r["p_eff"], r["p_sl"], "phosphorus")]:
        X("bld", f"wt_{sid}_in", "inflow", f"{label} in food and household products entering wastewater",
          label.capitalize() + " input", tot, sysn, "per-person load x 25,000 x 365")
        F("bld", "sewer", f"wt_{sid}_sewage", f"{label} in wastewater", label.capitalize(), tot, sysn,
          "per-person load x 25,000 x 365")
        F("sewer", "wwtp", f"wt_{sid}_ww", f"{label} in wastewater", label.capitalize(), tot, sysn, "pass-through")
        F("wwtp", "outfall", f"wt_{sid}_eff", f"{label} in treated effluent", label.capitalize() + " to sea", eff,
          sysn, "treatment performance of the district line (assumption)")
        path_flow(d, sludge_path, f"wt_{sid}_sludge", f"{label} in biosolids", label.capitalize() + " in biosolids",
                  sl, sysn, "treatment performance of the district line (assumption)")
    X("wwtp", "wt_n_air", "outflow", "nitrogen released to air as N2 by denitrification", "Nitrogen to air",
      r["n_air"], N, "67 % of inflow")
    # metals
    X("bld", "wt_m_in", "inflow", "metals from products, food, pipes and premises entering wastewater",
      "Metals input", r["m_bld"], M, "source table x 25,000")
    F("bld", "sewer", "wt_m_sewage", "metals index in wastewater", "Metals", r["m_bld"], M, "source table x 25,000")
    X("sewer", "wt_m_infil", "inflow", "metals in infiltrating groundwater", "Metals in infiltration", r["m_inf"],
      M, "0.625 g/person/yr")
    F("sewer", "wwtp", "wt_m_ww", "metals index in wastewater", "Metals", r["m_des"], M, "sum")
    path_flow(d, sludge_path, "wt_m_sludge", "metals index in biosolids", "Metals in biosolids", r["m_sl"], M,
              "80 % bound to sludge")
    F("wwtp", "outfall", "wt_m_eff", "metals index in treated effluent", "Metals to sea", r["m_eff"], M, "20 %")
    X("streets", "wt_sm_in", "inflow", "metals deposited on traffic surfaces by vehicles and air",
      "Traffic metals", p["street_metals_kg"], M, "assumption: no copper or zinc roofing, so traffic dominates")
    F("streets", "swt", "wt_sm_treat", "metals in street runoff to treatment", "Metals in runoff", r["sm_treat"], M,
      "90 % with the treated runoff")
    F("streets", "harbor", "wt_sm_bypass", "metals in heavy-rain overflow", "Metals in overflow", r["sm_bypass"],
      M, "10 %")
    d.stock("swt", "wt_sm_sediment", "metals retained in basin sediment and biofilter soil", "Retained metals", 0.0,
            r["sm_kept"], M, "70 % retention; empty at commissioning on 1 January")
    F("swt", "canal", "wt_sm_canal", "metals in treated runoff", "Metals", r["sm_canal"], M, "30 % passes")
    F("canal", "harbor", "wt_sm_harbor", "metals in canal outflow", "Metals", r["sm_canal"], M,
      "no retention credited in canals (conservative)")
    d.stock("harbor", "wt_sm_basin", "district-runoff metals accumulated in harbor water and sediment",
            "Runoff metals in basin", 0.0, r["sm_canal"] + r["sm_bypass"], M,
            "upper bound: export to the open sea is unresolved, so all inflow is booked as accumulation")
    d.capacity("swt", "first-flush storage", p["swt_cap_m3"], "m3", "sized for 15 mm on 40 ha of traffic surface")
    d.capacity("canal", "storage to bank level", p["canal_cap"], "m3", "5 ha x 1.1 m")
    d.capacity("cist", "storage", p["cistern_cap"], "m3", "about three weeks of summer irrigation")
