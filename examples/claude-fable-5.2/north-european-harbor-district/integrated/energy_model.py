"""Energy metabolism model of the harbor district: parameters, calculation and twin graph."""
DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
CW = 1.163  # kWh per m3 per K, volumetric heat capacity of water


def params():
    """All inputs. 'given' values come from the brief; the rest are labeled design assumptions."""
    return dict(
        # --- given in the brief
        residents=25000, apartments=11000, area_total_ha=200, area_water_ha=50,
        cap_exhaust=100.0, cap_exhaust_el=20.0, cap_extract=80.0, cap_extract_el=25.0, use_target=0.80,
        # --- district form (assumptions)
        A_res=990000.0,          # m2 heated floor area: 11,000 apartments x 90 m2 incl. common areas
        A_nonres=110000.0,       # m2 schools, shops, services (10 % of the total)
        roof_m2=200000.0,        # building footprint: 1.1 Mm2 over about 5.5 storeys
        # --- building heat balance, kWh per m2 heated floor area per year (assumptions)
        q_transmission=36.0, q_ventilation=34.0, q_infiltration=5.0,
        vent_recovery=0.75,      # seasonal efficiency of exhaust-air heat extraction (balanced ventilation exchangers)
        q_solar_useful=11.0, q_internal_useful=12.5, q_emission_loss=2.0,
        q_circulation=5.0,       # hot-water circulation losses
        el_services=16.0,        # fans 6, pumps 2, lifts 2, common lighting 4, other 2
        el_household_per_apt=2500.0,   # kWh/apartment/yr (excluded from the cap)
        el_tenant_per_m2=50.0,         # kWh/m2/yr tenant electricity in non-residential premises (excluded)
        # --- hot water
        water_lpd=150.0,         # litres/person/day: assumption until the water design fixes it
        hot_share=0.33, dhw_dT=47.0,   # 8 C mains to 55 C
        dhw_nonres_kwh_m2=2.0,
        # --- district heating
        net_loss_frac=0.09, pump_frac=0.008,
        tank_in=4000.0, tank_out=3925.0, tank_loss=30.0, tank_open=280.0, tank_close=325.0, tank_cap=465.0,
        hdd=[.17, .155, .135, .09, .04, .005, 0, 0, .03, .08, .125, .17],
        # --- waste and wastewater resource (assumptions until the waste and water designs fix them)
        waste_fuel_t=5500.0, waste_lhv=2.9,        # t/yr combustible residual waste, MWh/t
        food_waste_t=2000.0, food_biogas=1.1,      # t/yr collected food waste, MWh biogas per t
        sludge_biogas_kwh_p=60.0,                  # kWh biogas per person per year from sewage sludge
        ww_m3=25000 * 150.0 * 365 / 1000,          # m3/yr wastewater reaching the works
        ww_temp=[10, 10, 10.5, 12, 14, 16.5, 18.5, 19, 17, 14.5, 12.5, 10.5],  # C effluent
        ww_t_min=4.0,            # C lowest discharge temperature after the heat pump
        t_mains=8.0,             # C mains water
        hp_cop=3.3, hp_cap_mw=3.2, hp_avail=0.95,
        chpw_el=0.20, chpw_heat=0.75,              # waste line with flue-gas condensation (LHV basis)
        chpb_el=0.27, chpb_heat=0.68,              # forest-residue line
        dig_heat_frac=0.12, dig_flare=0.02, upg_slip=0.01, upg_el_frac=0.04,
        wwtp_el_kwh_m3=0.45,
        # --- electricity
        pv_m2=40000.0, pv_kwp_m2=0.2, pv_yield=850.0, pv_irr=1000.0, pv_self=0.85, pv_services_kwh_m2=3.0,
        sub_loss=0.03,
        metabolic_w=80.0, presence=0.6,
        fuel_stock=5000.0,
        extra_el=[],             # (twin key, MWh/yr, id, quantity name, label) added by an integrated design
    )


def compute(p):
    r = {}
    log = []

    def L(name, value, unit, how):
        log.append((name, value, unit, how))
        return value

    A = L("Heated floor area", p["A_res"] + p["A_nonres"], "m2", "990,000 residential + 110,000 other")
    r["A"] = A
    # building heat balance
    recovered = p["q_ventilation"] * p["vent_recovery"]
    space = (p["q_transmission"] + p["q_ventilation"] + p["q_infiltration"] - recovered
             - p["q_solar_useful"] - p["q_internal_useful"] + p["q_emission_loss"])
    L("Space heating delivered", space, "kWh/m2/yr",
      "36 transmission + 34 ventilation + 5 infiltration - 25.5 recovered - 11 solar - 12.5 internal + 2 emission")
    hot_l = p["water_lpd"] * p["hot_share"]
    dhw_p = hot_l * CW * p["dhw_dT"] / 1000 * 365
    L("Hot water heat per resident", dhw_p, "kWh/person/yr", f"{hot_l:.1f} l/d x 1.163 Wh/l/K x 47 K x 365")
    dhw = (dhw_p * p["residents"] + p["dhw_nonres_kwh_m2"] * p["A_nonres"]) / 1000
    L("Hot water heat", dhw, "MWh/yr", "residents + 2 kWh/m2 in non-residential premises")
    space_mwh = space * A / 1000
    circ = p["q_circulation"] * A / 1000
    dh_bld = L("District heat delivered to buildings", space_mwh + dhw + circ, "MWh/yr",
               "space heating + hot water + circulation losses")
    r.update(space=space_mwh, dhw=dhw, circ=circ, dh_bld=dh_bld, recovered=recovered * A / 1000)
    net_loss = dh_bld * p["net_loss_frac"] / (1 - p["net_loss_frac"])
    tank_net = p["tank_in"] - p["tank_out"]
    X = L("Heat fed into the network by plants", dh_bld + net_loss + tank_net, "MWh/yr",
          "delivered + 9 % pipe loss + net heat to the accumulator")
    pump = p["pump_frac"] * X
    r.update(net_loss=net_loss, X=X, pump=pump)
    # waste and wastewater resource
    Fw = L("Fuel energy of combustible waste", p["waste_fuel_t"] * p["waste_lhv"], "MWh/yr", "tonnes x heating value by stream")
    food_bg = p["food_waste_t"] * p["food_biogas"]
    sludge_bg = p["sludge_biogas_kwh_p"] * p["residents"] / 1000
    biogas = L("Biogas potential (food waste + sludge)", food_bg + sludge_bg, "MWh/yr",
               "collected food waste x 1.1 MWh/t + 25,000 x 60 kWh")
    dig_heat = p["dig_heat_frac"] * biogas
    r.update(Fw=Fw, food_bg=food_bg, sludge_bg=sludge_bg, biogas=biogas, dig_heat=dig_heat)
    chpw_heat, chpw_el = Fw * p["chpw_heat"], Fw * p["chpw_el"]
    r.update(chpw_heat=chpw_heat, chpw_el=chpw_el, chpw_loss=Fw - chpw_heat - chpw_el)
    # monthly dispatch: waste CHP base load, then effluent heat pump, then forest-residue CHP
    cop = p["hp_cop"]
    mon = []
    for m in range(12):
        d = DAYS[m]
        load = space_mwh * p["hdd"][m] + (dhw + circ + net_loss + tank_net) * d / 365
        w = chpw_heat * d / 365
        assert load >= w, "waste CHP heat exceeds load"
        src_av = p["ww_m3"] * d / 365 * CW * (p["ww_temp"][m] - p["ww_t_min"]) / 1000
        hp_max = min(src_av * cop / (cop - 1), p["hp_cap_mw"] * 24 * d * p["hp_avail"])
        dh_part = min(hp_max - dig_heat * d / 365, load - w)
        hp = dh_part + dig_heat * d / 365
        mon.append(dict(month=MONTHS[m], load=load, wasteCHP=w, heatPumpToNetwork=dh_part,
                        heatPumpToDigester=dig_heat * d / 365, biofuelCHP=load - w - dh_part,
                        effluentHeatAvailable=src_av, effluentHeatUsed=hp * (cop - 1) / cop,
                        heatPumpElectricity=hp / cop))
    r["monthly"] = mon
    S = lambda k: sum(x[k] for x in mon)
    r.update(hp_dh=S("heatPumpToNetwork"), hp_src=S("effluentHeatUsed"), hp_el=S("heatPumpElectricity"),
             ww_heat=S("effluentHeatAvailable"), chpb_heat=S("biofuelCHP"))
    L("Extractable effluent heat (cooling to 4 C)", r["ww_heat"], "MWh/yr", "sum of monthly volume x 1.163 x (T - 4)")
    L("Effluent heat used by the heat pump", r["hp_src"], "MWh/yr", "monthly dispatch, limited by load in summer")
    L("Heat pump heat to the network", r["hp_dh"], "MWh/yr", "source heat x COP/(COP-1) minus digester heating")
    Fb = r["chpb_heat"] / p["chpb_heat"]
    r.update(Fb=Fb, chpb_el=Fb * p["chpb_el"], chpb_loss=Fb * (1 - p["chpb_el"] - p["chpb_heat"]))
    L("Forest-residue fuel", Fb, "MWh/yr", "remaining heat / 0.68")
    assert abs(chpw_heat + r["hp_dh"] + r["chpb_heat"] - X) < 1e-6
    # biogas chain
    bg_up = biogas * (1 - p["dig_flare"])
    upg_el = p["upg_el_frac"] * biogas
    biomethane = bg_up * (1 - p["upg_slip"])
    r.update(bg_up=bg_up, flare=biogas - bg_up, upg_el=upg_el, biomethane=biomethane, slip=bg_up - biomethane)
    L("Biomethane delivered", biomethane, "MWh/yr", "biogas x 0.98 x 0.99")
    # electricity
    el_serv = p["el_services"] * A / 1000
    el_house = (p["el_household_per_apt"] * p["apartments"] + p["el_tenant_per_m2"] * p["A_nonres"]) / 1000
    pv_irr = p["pv_m2"] * p["pv_irr"] / 1000
    pv_gen = p["pv_m2"] * p["pv_kwp_m2"] * p["pv_yield"] / 1000
    pv_bld = pv_gen * p["pv_self"]
    pv_exp = pv_gen - pv_bld
    pv_serv = min(p["pv_services_kwh_m2"] * A / 1000, pv_bld)
    wwtp_el = p["wwtp_el_kwh_m3"] * p["ww_m3"] / 1000
    extra = sum(e[1] for e in p["extra_el"])
    sub_out = (el_serv + el_house - pv_bld) + r["hp_el"] + wwtp_el + upg_el + pump + extra
    sub_in = sub_out / (1 - p["sub_loss"])
    grid = sub_in - pv_exp - chpw_el - r["chpb_el"]
    assert grid >= 0
    r.update(el_serv=el_serv, el_house=el_house, pv_irr=pv_irr, pv_gen=pv_gen, pv_bld=pv_bld, pv_exp=pv_exp,
             pv_serv=pv_serv, wwtp_el=wwtp_el, sub_out=sub_out, sub_in=sub_in, sub_loss=sub_in - sub_out,
             grid=grid, bld_el_sub=el_serv + el_house - pv_bld)
    L("Rooftop PV generation", pv_gen, "MWh/yr", "40,000 m2 x 0.2 kWp/m2 x 850 kWh/kWp")
    L("Electricity through the district substation", sub_in, "MWh/yr", "loads / 0.97")
    L("Green-label grid import", grid, "MWh/yr", "substation input - PV surplus - CHP electricity")
    # building closure terms
    ww_bld = r["ww_heat"]
    mains = p["ww_m3"] * CW * (p["t_mains"] - p["ww_t_min"]) / 1000
    solar = p["q_solar_useful"] * A / 1000
    metab = p["residents"] * p["metabolic_w"] / 1000 * 8760 * p["presence"] / 1000
    b_in = dh_bld + el_serv + el_house + mains + solar + metab
    b_out = ww_bld          # waste and biogas energy enter and leave buildings unchanged
    r.update(mains=mains, solar=solar, metab=metab, bld_loss=b_in - b_out)
    # KPIs
    k = {}
    k["dh_kwh_m2"] = dh_bld / A * 1000
    k["el_kwh_m2"] = (el_serv - pv_serv) / A * 1000
    k["el_kwh_m2_no_pv"] = el_serv / A * 1000
    k["purchased_kwh_m2"] = k["dh_kwh_m2"] + k["el_kwh_m2"]
    k["purchased_kwh_m2_no_pv"] = k["dh_kwh_m2"] + k["el_kwh_m2_no_pv"]
    k["extractable"] = Fw + biogas + r["ww_heat"]
    k["used_waste"] = chpw_heat + chpw_el
    k["used_biogas"] = biomethane
    k["used_ww"] = r["hp_src"]
    k["used"] = k["used_waste"] + k["used_biogas"] + k["used_ww"]
    k["use_share"] = k["used"] / k["extractable"]
    k["ww_use_share"] = r["hp_src"] / r["ww_heat"]
    k["heat_share_waste"] = chpw_heat / X
    k["heat_share_hp"] = r["hp_dh"] / X
    k["heat_share_bio"] = r["chpb_heat"] / X
    k["local_el_share"] = (pv_gen + chpw_el + r["chpb_el"]) / (sub_in + pv_bld)
    k["peak_mw"] = max(x["load"] / (24 * d) for x, d in zip(mon, DAYS)) * 2.0
    r["kpi"] = k
    L("Purchased energy, excluding household electricity", k["purchased_kwh_m2"], "kWh/m2/yr",
      "district heat + building-services electricity net of PV")
    L("Share of extractable waste and wastewater energy used", k["use_share"] * 100, "%", "used / extractable")
    r["log"] = log
    return r


def path_flow(d, path, fid, qname, display, value, system, basis, ref=False):
    for i in range(len(path) - 1):
        d.flow(path[i], path[i + 1], f"{fid}_{i + 1}" if len(path) > 2 else fid, qname, display, value, system,
               basis, ref=ref)


def build(d, p, r, standalone=True, ww_path=("bld", "wwtp"), waste_routes=None, food_path=("bld", "wterm", "dig")):
    E = "energy"
    T = d.twin
    T("bld", "process", "Building stock: 11,000 apartments and 110,000 m2 of schools, shops and services",
      "Buildings", E, note="1.1 million m2 heated floor area with exhaust-air heat extraction.")
    T("pv", "input", "Rooftop photovoltaic arrays (40,000 m2, 8 MWp)", "Rooftop PV", E)
    T("sub", "process", "District substation and low-voltage grid", "District substation", E)
    T("dhn", "process", "District heating network (pipes and building substations)", "Heat network", E)
    T("tank", "process", "Hot-water accumulator tank (10,000 m3)", "Heat accumulator", E)
    if standalone:
        T("wterm", "process", "Waste collection terminals of the district", "Waste terminals", "waste")
    T("grid", "input", "Regional grid connection under a green-label supply contract (hydro and wind)",
      "Green-label grid supply", E, onsite=False)
    T("fuel", "input", "Forest-residue wood-chip fuel terminal", "Wood-chip terminal", E, onsite=False)
    T("chp_w", "process", "Waste-fired combined heat and power line with flue-gas condensation",
      "Waste-fired CHP", E, onsite=False)
    T("chp_b", "process", "Forest-residue combined heat and power line", "Biofuel CHP", E, onsite=False)
    T("wwtp", "process", "Wastewater treatment works (district share)", "Wastewater works", "water", onsite=False)
    T("hp", "process", "Effluent heat pump station at the wastewater works", "Effluent heat pump", E,
      onsite=False)
    T("dig", "process", "Co-digestion plant at the wastewater works (sludge and food waste)", "Co-digestion plant",
      E, onsite=False)
    T("upg", "process", "Biogas upgrading unit", "Biogas upgrading", E, onsite=False)
    T("depot", "output", "Biomethane filling station at the city bus depot", "Bus depot biomethane", E, onsite=False)
    T("outfall", "output", "Sea outfall of the wastewater works", "Sea outfall", "water", onsite=False)

    F, X = d.flow, d.exchange
    # heat
    F("chp_w", "dhn", "en_chpw_heat", "district heat from waste CHP", "Waste CHP heat", r["chpw_heat"], E,
      "75 % of waste fuel energy; base load, fully absorbed in every month (monthly dispatch)")
    F("hp", "dhn", "en_hp_heat", "district heat from effluent heat pump", "Heat pump heat", r["hp_dh"], E,
      "monthly dispatch; COP 3.3")
    F("chp_b", "dhn", "en_chpb_heat", "district heat from biofuel CHP", "Biofuel CHP heat", r["chpb_heat"], E,
      "remaining load after waste heat and heat pump, monthly dispatch")
    F("dhn", "bld", "en_dh_bld", "district heat delivered to buildings", "District heat", r["dh_bld"], E,
      "space heating + hot water + circulation losses")
    F("dhn", "tank", "en_tank_in", "heat charged to accumulator", "Tank charging", p["tank_in"], E,
      "assumption: about 9 full cycles per year")
    F("tank", "dhn", "en_tank_out", "heat discharged from accumulator", "Tank discharging", p["tank_out"], E,
      "charging - standing loss - stock change")
    X("tank", "en_tank_loss", "outflow", "accumulator standing heat loss", "Tank heat loss", p["tank_loss"], E,
      "assumption")
    d.stock("tank", "en_tank_heat", "heat stored in accumulator above 45 C return temperature", "Stored heat",
            p["tank_open"], p["tank_close"], E,
            "assumed charge state on 1 January and 31 December; capacity 10,000 m3 x 40 K x 1.163 kWh/m3K",
            capacity=p["tank_cap"])
    F("sub", "dhn", "en_pump_el", "electricity for network pumps", "Pump electricity", r["pump"], E,
      "0.8 % of heat fed into the network")
    X("dhn", "en_net_loss", "outflow", "pipe heat loss to ground including dissipated pump energy",
      "Network heat loss", r["net_loss"] + r["pump"], E, "9 % of network input + pump electricity")
    F("hp", "dig", "en_dig_heat", "process heat to digesters", "Digester heating", r["dig_heat"], E,
      "12 % of biogas energy")
    # electricity
    F("pv", "bld", "en_pv_bld", "PV electricity used in buildings", "PV self-use", r["pv_bld"], E,
      "85 % of generation used behind the meters (annual assumption; hourly matching not simulated)")
    F("pv", "sub", "en_pv_exp", "PV surplus to district grid", "PV surplus", r["pv_exp"], E, "15 % of generation")
    X("pv", "en_pv_sun", "inflow", "solar irradiation on PV modules", "Sunlight on PV", r["pv_irr"], E,
      "40,000 m2 x 1,000 kWh/m2 in the module plane")
    X("pv", "en_pv_loss", "outflow", "reflected and thermal losses of PV modules", "PV conversion loss",
      r["pv_irr"] - r["pv_gen"], E, "irradiation - generation")
    F("grid", "sub", "en_grid", "green-label grid electricity", "Green grid electricity", r["grid"], E,
      "balance of the substation")
    F("chp_w", "sub", "en_chpw_el", "electricity from waste CHP", "Waste CHP power", r["chpw_el"], E,
      "20 % of waste fuel energy")
    F("chp_b", "sub", "en_chpb_el", "electricity from biofuel CHP", "Biofuel CHP power", r["chpb_el"], E,
      "27 % of fuel energy")
    F("sub", "bld", "en_el_bld", "electricity delivered to buildings", "Electricity to buildings",
      r["bld_el_sub"], E, "building services + household and tenant electricity - PV self-use")
    F("sub", "hp", "en_hp_el", "electricity for effluent heat pump", "Heat pump power", r["hp_el"], E, "heat / COP")
    F("sub", "wwtp", "en_wwtp_el", "electricity for wastewater treatment", "Treatment power", r["wwtp_el"], E,
      f"{p['wwtp_el_kwh_m3']} kWh per m3 treated")
    F("sub", "upg", "en_upg_el", "electricity for biogas upgrading", "Upgrading power", r["upg_el"], E,
      "4 % of biogas energy")
    X("sub", "en_sub_loss", "outflow", "transformer and cable losses", "Grid losses", r["sub_loss"], E,
      "3 % of substation input")
    for key, mwh, fid, qn, lab in p["extra_el"]:
        F("sub", key, fid, qn, lab, mwh, E, "supporting electricity demand of another system")
        X(key, fid + "_heat", "outflow", "electricity dissipated as heat: " + qn, "Dissipated heat", mwh, E,
          "all electricity ends as low-grade heat")
    # fuels and waste energy
    F("fuel", "chp_b", "en_chips", "forest-residue fuel energy (LHV)", "Wood chips", r["Fb"], E, "heat / 0.68")
    d.stock("fuel", "en_chip_pile", "wood-chip stock at the terminal attributed to the district",
            "Wood-chip pile", p["fuel_stock"], p["fuel_stock"], E,
            "assumption: about five weeks of winter fuel, same level at both period ends")
    if waste_routes is None:
        waste_routes = [(("bld", "wterm", "chp_w"), r["Fw"], "en_waste_fuel",
                         "chemical energy of combustible residual waste (LHV)", "Waste fuel energy",
                         "5,500 t x 2.9 MWh/t (assumption pending the waste design)")]
    for path, mwh, fid, qn, lab, basis in waste_routes:
        path_flow(d, path, fid, qn, lab, mwh, E, basis)
    path_flow(d, food_path, "en_food_bg", "biogas potential of collected food waste", "Food-waste biogas",
              r["food_bg"], E, "collected food waste x 1.1 MWh/t")
    path_flow(d, ww_path, "en_sludge_bg", "biogas potential of sewage solids", "Sludge biogas potential",
              r["sludge_bg"], E, "60 kWh per person per year")
    F("wwtp", "dig", "en_sludge_dig", "biogas potential of sewage sludge", "Sludge to digesters", r["sludge_bg"], E,
      "all sludge digested")
    path_flow(d, ww_path, "en_ww_heat", "sensible heat of wastewater above 4 C discharge limit",
              "Wastewater heat", r["ww_heat"], E,
              "monthly volume x 1.163 kWh/m3K x (effluent temperature - 4 C); sewer losses are inside the "
              "building closure term")
    F("wwtp", "hp", "en_ww_src", "effluent heat extracted by heat pump", "Extracted effluent heat", r["hp_src"], E,
      "monthly dispatch")
    F("wwtp", "outfall", "en_ww_rest", "effluent heat above 4 C left unused", "Unused effluent heat",
      r["ww_heat"] - r["hp_src"], E, "extractable - extracted")
    X("wwtp", "en_wwtp_heat", "outflow", "treatment electricity dissipated as heat", "Dissipated heat",
      r["wwtp_el"], E, "all electricity ends as low-grade heat")
    X("chp_w", "en_chpw_loss", "outflow", "stack and radiation losses of waste CHP", "Waste CHP losses",
      r["chpw_loss"], E, "5 % of fuel energy")
    X("chp_b", "en_chpb_loss", "outflow", "stack and radiation losses of biofuel CHP", "Biofuel CHP losses",
      r["chpb_loss"], E, "5 % of fuel energy")
    F("dig", "upg", "en_biogas", "raw biogas", "Raw biogas", r["bg_up"], E, "98 % of biogas produced")
    X("dig", "en_flare", "outflow", "biogas flared", "Flared biogas", r["flare"], E, "2 %")
    X("dig", "en_dig_loss", "outflow", "digester heat loss", "Digester heat loss", r["dig_heat"], E,
      "process heat leaves as warm digestate and shell losses")
    F("upg", "depot", "en_biomethane", "upgraded biomethane", "Biomethane", r["biomethane"], E, "99 % of raw biogas")
    X("upg", "en_upg_loss", "outflow", "methane slip and dissipated upgrading electricity", "Upgrading losses",
      r["slip"] + r["upg_el"], E, "1 % slip + electricity")
    # building closure
    goods = sum(w[1] for w in waste_routes if w[0][0] == "bld") + r["biogas"]
    X("bld", "en_goods", "inflow", "chemical energy of goods and food that later leaves as waste and sewage solids",
      "Energy in goods and food", goods, E, "equal to the tracked waste and biogas energy leaving buildings")
    for w in waste_routes:
        if w[0][0] != "bld":
            X(w[0][0], w[2] + "_src", "inflow", "chemical energy fixed by plant growth: " + w[3], "Energy in biomass",
              w[1], E, "equal to the tracked waste energy")
    X("bld", "en_mains", "inflow", "sensible heat of mains water above 4 C", "Heat in mains water", r["mains"], E,
      "water volume x 1.163 x (8 - 4) K")
    X("bld", "en_solar", "inflow", "useful passive solar heat gains", "Passive solar gains", r["solar"], E,
      "11 kWh/m2 (assumption)")
    X("bld", "en_metab", "inflow", "occupant metabolic heat", "Occupant heat", r["metab"], E,
      "25,000 x 80 W x 60 % presence")
    X("bld", "en_bld_loss", "outflow", "heat lost from buildings and sewers to air and ground (closure term)",
      "Building heat loss", r["bld_loss"], E,
      "closure: all inputs minus wastewater heat and waste energy; includes 25.5 kWh/m2 of ventilation heat that "
      "is recovered and re-used before it finally leaves")
    # capacities
    d.capacity("hp", "heat output", p["hp_cap_mw"], "MW", "sized to the largest monthly effluent heat usable")
    d.capacity("pv", "peak power", p["pv_m2"] * p["pv_kwp_m2"] / 1000, "MWp", "40,000 m2 x 0.2 kWp/m2")
    d.capacity("tank", "storage", p["tank_cap"], "MWh", "10,000 m3 x 40 K")
    d.capacity("dhn", "design peak load (indicative)", r["kpi"]["peak_mw"], "MW",
               "2 x mean January load; peak covered by the CHP lines and their bio-oil reserve boilers")
    d.capacity("bld", "exhaust-air heat recovered and re-used inside buildings", r["recovered"], "MWh/yr",
               "34 kWh/m2 ventilation loss x 75 % recovery; internal to the building twin, not a flow between assets")
    if standalone:
        W = "waste"
        F("bld", "wterm", "ws_ref_residual", "combustible residual waste", "Residual waste", p["waste_fuel_t"], W,
          "assumption pending the waste design", ref=True)
        F("wterm", "chp_w", "ws_ref_residual2", "combustible residual waste", "Residual waste", p["waste_fuel_t"],
          W, "assumption pending the waste design", ref=True)
        F("bld", "wterm", "ws_ref_food", "separately collected food waste", "Food waste", p["food_waste_t"], W,
          "assumption pending the waste design", ref=True)
        F("wterm", "dig", "ws_ref_food2", "separately collected food waste", "Food waste", p["food_waste_t"], W,
          "assumption pending the waste design", ref=True)
        F("bld", "wwtp", "wt_ref_ww", "wastewater", "Wastewater", p["ww_m3"], "water",
          "150 l/person/day (assumption pending the water design)", ref=True)
        F("wwtp", "outfall", "wt_ref_eff", "treated effluent", "Treated effluent", p["ww_m3"], "water",
          "equal to inflow; sludge water neglected", ref=True)
