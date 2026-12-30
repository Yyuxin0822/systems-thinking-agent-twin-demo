"""Energy system of the harbor district: demand, supply, monthly heat dispatch, twins, stocks, flows, KPIs."""
from district_assets import POP, APTS, AREA_M2

DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
F_SPACE = [.19, .17, .14, .08, .03, 0, 0, 0, .02, .07, .12, .18]      # share of annual space heating
F_SOLAR = [.01, .03, .08, .12, .16, .17, .17, .13, .08, .03, .01, .01]  # share of annual solar thermal yield

PARAMS = dict(
    space=28.0, dhw=25.0,            # kWh/m2/yr heat demand at the building
    bld_el=13.0,                     # kWh/m2/yr building-services electricity (fans, pumps, lifts, common lighting)
    hh_el_apt=2.5,                   # MWh/yr household electricity per apartment (outside the purchased-energy cap)
    st_area=10_000, st_yield=0.40,   # m2, MWh/m2/yr
    pv_area=50_000, pv_yield=0.153, irr=1.0,  # m2, MWh/m2/yr electricity, MWh/m2/yr in-plane irradiation
    ww_m3=POP * 0.150 * 365, ww_dT=8.0, ww_avail=0.95, cop_ww=3.2,
    cop_sw=2.9, sw_cap=7.0, sw_avail=0.90, boiler_cap=12.0, boiler_eff=0.90,
    dh_loss=0.08, pump_frac=0.005, tank_charge=3000.0, tank_eff=0.98,
    batt_charge=1460.0, batt_eff=0.90, sub_loss=0.02,
    cod_kwh_pd=0.463,                # kWh/person/day chemical energy in wastewater (120 g COD x 3.86 kWh/kg)
    lhv=2.8,                         # MWh/t residual combustible waste
    fuel_paths=[(["apts", "wte"], 5500.0, "residual")],   # (asset chain, tonnes/yr, label)
    food_chain=["apts", "dig"], food_net_t=1500.0, food_rej_t=0.0, mrf_rej_t=0.0,
    ww_chain=["apts", "wwtp"], wwtp_kwh_m3=0.6,
    extra_loads=[],                  # (asset key, flow id, quantity name, MWh/yr, basis) electricity for other systems' assets
)


def build(m, P):
    c, E = m.c, "energy"
    A = AREA_M2
    space = c("Space heating demand at buildings", P["space"] * A / 1000, "MWh/yr", f"{P['space']} kWh/m² x {A:,} m² heated floor area")
    dhw = c("Domestic hot water demand at buildings", P["dhw"] * A / 1000, "MWh/yr", f"{P['dhw']:.1f} kWh/m² x {A:,} m²")
    st = c("Solar thermal yield", P["st_area"] * P["st_yield"], "MWh/yr", f"{P['st_area']:,} m² x {P['st_yield']} MWh/m²")
    bel = c("Building-services electricity", P["bld_el"] * A / 1000, "MWh/yr", f"{P['bld_el']} kWh/m² x {A:,} m²")
    hh = c("Household electricity", APTS * P["hh_el_apt"], "MWh/yr", f"{APTS:,} apartments x {P['hh_el_apt']} MWh")
    delivered = c("District heat delivered to buildings (purchased heat)", space + dhw - st, "MWh/yr", "space heating + hot water - solar thermal")

    # --- energy in waste and wastewater
    fuel_t = sum(t for _, t, _ in P["fuel_paths"]) + P["food_rej_t"] + P["mrf_rej_t"]
    fuel = c("Combustible waste fuel energy (lower heating value)", fuel_t * P["lhv"], "MWh/yr", f"{fuel_t:,.1f} t x {P['lhv']} MWh/t")
    wwheat = c("Extractable heat in treated wastewater", P["ww_m3"] * 1.163 * P["ww_dT"] / 1000, "MWh/yr",
               f"{P['ww_m3']:,.0f} m³ x 1.163 kWh/m³K x {P['ww_dT']} K cooling")
    cod = c("Chemical energy in wastewater organics", POP * 365 * P["cod_kwh_pd"] / 1000, "MWh/yr", f"{POP:,} persons x 365 d x {P['cod_kwh_pd']} kWh/person/day")
    sludge = c("Chemical energy captured in sludge", 0.60 * cod, "MWh/yr", "60% of wastewater organics to primary and surplus sludge")
    oxid = cod - sludge
    bg_sl = c("Biogas from sludge", 0.58 * sludge, "MWh/yr", "58% of sludge energy converted in mesophilic digestion")
    food_org = P["food_net_t"] * 1.5
    rej_e = P["food_rej_t"] * P["lhv"]
    mrf_e = P["mrf_rej_t"] * P["lhv"]
    bg_food = c("Biogas from food waste", P["food_net_t"] * 0.9, "MWh/yr", f"{P['food_net_t']:,.0f} t x 0.9 MWh/t (about 140 m³ biogas/t at 6.5 kWh/m³)")
    biogas = bg_sl + bg_food
    digestate = sludge - bg_sl + food_org - bg_food
    extractable = c("Extractable energy in waste and wastewater", fuel + biogas + wwheat, "MWh/yr",
                    "waste fuel LHV + biogas potential of sludge and food waste + heat from cooling treated wastewater by the design temperature drop")

    # --- conversion plants
    wte_h, wte_e, wte_l = 0.72 * fuel, 0.18 * fuel, 0.10 * fuel
    c("Waste CHP heat / electricity", wte_h, "MWh/yr", f"72% heat (with flue-gas condensation), 18% electricity = {wte_e:,.0f} MWh, 10% loss")
    src = c("Wastewater heat taken by heat pump", wwheat * P["ww_avail"], "MWh/yr", f"{P['ww_avail']:.0%} availability of the effluent flow")
    ww_q = c("Wastewater heat pump output", src * P["cop_ww"] / (P["cop_ww"] - 1), "MWh/yr", f"COP {P['cop_ww']}: output = source x COP/(COP-1)")
    ww_e = ww_q / P["cop_ww"]
    b_e, b_dig, b_h, b_l = 0.38 * biogas, 0.10 * biogas, 0.37 * biogas, 0.15 * biogas
    c("Biogas CHP electricity / heat to network", b_e, "MWh/yr", f"38% electricity, 37% heat to network = {b_h:,.0f} MWh, 10% digester heating, 15% loss")

    # --- monthly heat dispatch
    tank_loss = P["tank_charge"] * (1 - P["tank_eff"])
    rows, sw_q, boil_q, export = [], 0.0, 0.0, 0.0
    for i, d in enumerate(DAYS):
        dem = space * F_SPACE[i] + dhw * d / 365 - st * F_SOLAR[i]
        need = dem / (1 - P["dh_loss"]) + tank_loss * d / 365
        must = (wte_h + ww_q + b_h) * d / 365
        sw = min(max(need - must, 0), P["sw_cap"] * d * 24 * P["sw_avail"])
        bo = max(need - must - sw, 0)
        ex = max(must - need, 0)
        rows.append(dict(month=MONTHS[i], demand=dem, need=need, wte=wte_h * d / 365, ww=ww_q * d / 365, bg=b_h * d / 365, sw=sw, boiler=bo, export=ex))
        sw_q += sw; boil_q += bo; export += ex
    c("Seawater heat pump output", sw_q, "MWh/yr", f"monthly dispatch after must-run sources; capacity {P['sw_cap']} MW x {P['sw_avail']:.0%} availability, COP {P['cop_sw']}")
    c("Pellet peak boiler output", boil_q, "MWh/yr", "monthly dispatch residual in the coldest months")
    c("Surplus heat exported to city network", export, "MWh/yr", "months where must-run waste, wastewater and biogas heat exceeds district demand")
    sw_e = sw_q / P["cop_sw"]; sw_src = sw_q - sw_e
    pellets = boil_q / P["boiler_eff"]
    pump = P["pump_frac"] * delivered
    net_loss = P["dh_loss"] * delivered / (1 - P["dh_loss"])
    c("District heating network loss", net_loss, "MWh/yr", f"{P['dh_loss']:.0%} of heat fed in for district use")

    # --- twins, flows, exchanges
    f, x, o = m.flow, m.ex, m.off
    apts_chem = 0.0
    for chain, t, label in P["fuel_paths"]:
        m.route(chain, f"fuel-{label}", f"Chemical energy in {label} combustible waste (LHV)", "Waste fuel energy", t * P["lhv"], E, f"{t:,.1f} t x {P['lhv']} MWh/t")
        apts_chem += t * P["lhv"]
    m.route(P["food_chain"], "foodwaste", "Chemical energy in source-separated food waste", "Food-waste energy", food_org + rej_e, E,
            f"{P['food_net_t']:,.0f} t x 1.5 MWh/t" + (f" + {P['food_rej_t']:.0f} t rejects x {P['lhv']} MWh/t" if rej_e else ""))
    m.route(P["ww_chain"], "wwheat", "Sensible heat in wastewater above discharge temperature", "Wastewater heat", wwheat, E, "see extractable heat in treated wastewater")
    m.route(P["ww_chain"], "wwcod", "Chemical energy in wastewater organics", "Wastewater organics energy", cod, E, "120 g COD/person/day x 3.86 kWh/kg COD")
    apts_chem += food_org + rej_e + cod
    x("apts", "apts-goods", "inflow", "Chemical energy in food and goods that become waste and wastewater organics", "Energy in goods and food", apts_chem, E, "equals energy leaving in waste, food waste and wastewater organics")
    x("apts", "apts-heatloss", "outflow", "Heat dissipated from buildings to outdoor air", "Building heat loss", delivered + st + bel + hh - wwheat, E, "delivered heat and electricity minus heat leaving with wastewater")
    f("dh", "apts", "dh-apts", "District heat delivered to buildings", "District heat", delivered, E, "purchased heat; counts toward the 80 kWh/m² cap")
    f("st", "apts", "st-apts", "Solar heat for hot water", "Solar heat", st, E, "on-site, not purchased")
    x("st", "st-sun", "inflow", "Solar irradiation on collectors", "Solar irradiation", P["st_area"] * P["irr"], E, f"{P['st_area']:,} m² x {P['irr']} MWh/m² in-plane")
    x("st", "st-loss", "outflow", "Optical and thermal collector losses", "Collector losses", P["st_area"] * P["irr"] - st, E, "irradiation minus useful heat")
    pv = c("PV generation", P["pv_area"] * P["pv_yield"], "MWh/yr", f"{P['pv_area']:,} m² x 0.18 kWp/m² x 850 kWh/kWp")
    x("pv", "pv-sun", "inflow", "Solar irradiation on PV modules", "Solar irradiation", P["pv_area"] * P["irr"], E, f"{P['pv_area']:,} m² x {P['irr']} MWh/m² in-plane")
    x("pv", "pv-loss", "outflow", "Reflected light and module heat", "PV conversion losses", P["pv_area"] * P["irr"] - pv, E, "irradiation minus electricity")
    f("pv", "sub", "pv-sub", "PV electricity", "PV electricity", pv, E, "annual yield")

    # off-site treatment plant, digesters, biogas CHP, waste CHP
    wwtp_el = P["wwtp_kwh_m3"] * P["ww_m3"] / 1000
    f("grid", "wwtp", "grid-wwtp", "Electricity for wastewater treatment (district share)", "Treatment electricity", wwtp_el, E, f"{P['wwtp_kwh_m3']} kWh/m³ x {P['ww_m3']:,.0f} m³; green-labelled")
    f("wwtp", "wwhp", "wwtp-wwhp", "Heat extracted from treated wastewater", "Effluent heat", src, E, "source side of heat pump")
    f("wwtp", "dig", "wwtp-dig", "Chemical energy in sludge", "Sludge energy", sludge, E, "60% of wastewater organics")
    o("wwtp", "wwtp-oxid", "outflow", "Organics oxidised in aeration", oxid, E, "40% of wastewater organics")
    o("wwtp", "wwtp-heat", "outflow", "Effluent heat not recovered (heat pump downtime)", wwheat - src, E, f"{1-P['ww_avail']:.0%} of extractable heat")
    o("wwtp", "wwtp-el", "outflow", "Treatment electricity dissipated as heat", wwtp_el, E, "all electricity ends as low-grade heat")
    f("dig", "bchp", "dig-bchp", "Biogas (chemical energy)", "Biogas", biogas, E, "sludge biogas + food-waste biogas")
    f("dig", "farm", "dig-farm", "Residual chemical energy in digestate", "Digestate energy", digestate, E, "substrate energy not converted to biogas")
    f("bchp", "dig", "bchp-dig", "Heat for digester", "Digester heating", b_dig, E, "10% of biogas energy")
    o("dig", "dig-heat", "outflow", "Digester heat loss", b_dig, E, "digester heating dissipated")
    f("bchp", "sub", "bchp-sub", "Biogas CHP electricity", "Biogas electricity", b_e, E, "38% electrical efficiency")
    f("bchp", "dh", "bchp-dh", "Biogas CHP heat", "Biogas heat", b_h, E, "37% of biogas energy")
    o("bchp", "bchp-loss", "outflow", "Engine exhaust and radiation losses", b_l, E, "15% of biogas energy")
    if rej_e:
        f("dig", "wte", "dig-wte", "Chemical energy in food-waste pretreatment rejects", "Reject fuel energy", rej_e, E, f"{P['food_rej_t']:.0f} t x {P['lhv']} MWh/t")
    if mrf_e:
        o("mrf", "mrf-rej-in", "inflow", "Chemical energy of sorting rejects arriving with recyclables (energy of recycled materials not tracked)", mrf_e, E, f"{P['mrf_rej_t']:.1f} t x {P['lhv']} MWh/t")
        f("mrf", "wte", "mrf-wte", "Chemical energy in sorting rejects", "Reject fuel energy", mrf_e, E, f"{P['mrf_rej_t']:.1f} t x {P['lhv']} MWh/t")
    f("wte", "dh", "wte-dh", "Waste CHP heat", "Waste heat", wte_h, E, "72% of fuel energy")
    f("wte", "sub", "wte-sub", "Waste CHP electricity", "Waste electricity", wte_e, E, "18% of fuel energy")
    o("wte", "wte-loss", "outflow", "Stack and radiation losses", wte_l, E, "10% of fuel energy")
    m.stock("wte", "wte-bunker", "Fuel energy in waste bunker (district share)", "Waste bunker", fuel / 365 * 4, fuel / 365 * 4, E, "about 7 days of district waste", "4 days of fuel at start and end of year")

    # energy centre
    f("sub", "wwhp", "sub-wwhp", "Electricity for wastewater heat pump", "Heat pump electricity", ww_e, E, f"output / COP {P['cop_ww']}")
    f("wwhp", "dh", "wwhp-dh", "Wastewater heat pump heat", "Wastewater heat pump heat", ww_q, E, "source heat + compressor electricity")
    x("swhp", "sw-heat", "inflow", "Heat taken from harbor seawater", "Seawater heat", sw_src, E, "output x (1 - 1/COP)")
    f("sub", "swhp", "sub-swhp", "Electricity for seawater heat pump", "Heat pump electricity", sw_e, E, f"output / COP {P['cop_sw']}")
    f("swhp", "dh", "swhp-dh", "Seawater heat pump heat", "Seawater heat pump heat", sw_q, E, "monthly dispatch")
    f("pellets", "boiler", "pel-boiler", "Wood pellets (chemical energy)", "Wood pellets", pellets, E, f"boiler output / {P['boiler_eff']} efficiency; about {pellets/4.8:,.0f} t")
    f("boiler", "dh", "boiler-dh", "Peak boiler heat", "Peak boiler heat", boil_q, E, "monthly dispatch")
    x("boiler", "boiler-loss", "outflow", "Flue-gas loss", "Boiler flue loss", pellets - boil_q, E, "10% of pellet energy")
    m.stock("boiler", "silo", "Pellet energy in silo", "Pellet silo", 480.0, 480.0, E, "960 MWh (200 t)", "half full at start and end of year")
    f("dh", "tank", "dh-tank", "Heat charged to storage", "Storage charging", P["tank_charge"], E, "about 13 full-cycle equivalents for daily peak shaving")
    f("tank", "dh", "tank-dh", "Heat discharged from storage", "Storage discharge", P["tank_charge"] * P["tank_eff"], E, f"{P['tank_eff']:.0%} round trip")
    x("tank", "tank-loss", "outflow", "Storage standing loss", "Storage heat loss", tank_loss, E, "2% of charged heat")
    m.stock("tank", "tank", "Heat in accumulator tank", "Stored heat", 116.0, 116.0, E, "232 MWh (5,000 m³, 40 K)", "half charged at start and end of year")
    f("sub", "dh", "sub-dh", "Electricity for network pumps", "Pump electricity", pump, E, f"{P['pump_frac']:.1%} of delivered heat")
    x("dh", "dh-loss", "outflow", "Pipe heat loss to ground (incl. pump heat)", "Network heat loss", net_loss + pump, E, f"{P['dh_loss']:.0%} of heat fed in + pump electricity")
    f("dh", "citydh", "dh-citydh", "Surplus heat exported to city network", "Surplus heat export", export, E, "summer surplus of must-run sources")

    # electricity
    f("sub", "apts", "sub-apts-bld", "Building-services electricity", "Building electricity", bel, E, "purchased; counts toward the cap")
    f("sub", "apts", "sub-apts-hh", "Household electricity", "Household electricity", hh, E, "outside the purchased-energy cap")
    f("sub", "batt", "sub-batt", "Battery charging", "Battery charging", P["batt_charge"], E, "0.4 cycles/day x 10 MWh x 365")
    f("batt", "sub", "batt-sub", "Battery discharge", "Battery discharge", P["batt_charge"] * P["batt_eff"], E, f"{P['batt_eff']:.0%} round trip")
    x("batt", "batt-loss", "outflow", "Battery conversion loss", "Battery loss", P["batt_charge"] * (1 - P["batt_eff"]), E, "10% of charged energy")
    m.stock("batt", "batt", "Electricity stored in battery", "Battery charge", 5.0, 5.0, E, "10 MWh", "half charged at start and end of year")
    extra = 0.0
    for key, fid, qn, val, basis in P["extra_loads"]:
        f("sub", key, fid, qn, "Electricity", val, E, basis)
        x(key, fid + "-heat", "outflow", f"{qn} dissipated as heat", "Dissipated heat", val, E, "all electricity ends as low-grade heat")
        extra += val
    out_el = bel + hh + ww_e + sw_e + pump + P["batt_charge"] + extra
    loss_el = P["sub_loss"] * out_el
    x("sub", "sub-loss", "outflow", "Transformer and cable losses", "Distribution loss", loss_el, E, f"{P['sub_loss']:.0%} of distributed electricity")
    grid = c("Green-labelled grid electricity to district", out_el + loss_el - pv - wte_e - b_e - P["batt_charge"] * P["batt_eff"], "MWh/yr", "substation balance: loads + losses - on-site and waste-derived generation")
    f("grid", "sub", "grid-sub", "Green-labelled grid electricity", "Green grid electricity", grid, E, "balance of substation; certified renewable origin")
    for k in ("grid", "pellets", "citydh", "farm"):
        m.terminal(k, E, "off-site source or sink; upstream or downstream outside the analysis")

    # --- KPIs and checks
    purchased = (delivered + bel) / A * 1000
    m.kpi("Purchased energy excl. household electricity", purchased, "<=", 80, "kWh/m²/yr",
          "heat-extraction path; rooftop PV is not credited (conservative)")
    m.kpi("Purchased electricity within that total", bel / A * 1000, "<=", 25, "kWh/m²/yr", "building services only")
    heat_in = wte_h + ww_q + b_h + sw_q + boil_q + st
    m.kpi("Heating from renewable or waste energy", 100.0, ">=", 100, "% of heat supplied",
          f"waste CHP {wte_h/heat_in:.0%}, wastewater heat pump {ww_q/heat_in:.0%}, seawater heat pump {sw_q/heat_in:.0%}, pellets {boil_q/heat_in:.0%}, biogas {b_h/heat_in:.0%}, solar {st/heat_in:.0%}; no fossil source in the design")
    m.kpi("Grid electricity carrying a recognised green label", 100.0, ">=", 100, "% of grid electricity",
          "contractual requirement, verified by certificate audit rather than by the model")
    used = wte_h + wte_e + b_e + b_h + b_dig + src
    m.kpi("Extractable energy in waste and wastewater that is used", used / extractable * 100, ">=", 80, "%",
          f"{used:,.0f} of {extractable:,.0f} MWh; relies on exporting {export:,.0f} MWh summer surplus to the city network")
    c("Used share if exported surplus were not counted", (used - export) / extractable * 100, "%", "sensitivity: export counted as unused")
    peak = (space / 2400 + 1.5 * dhw / 8760) / (1 - P["dh_loss"])
    firm = (wte_h + ww_q + b_h) / 8760 + P["sw_cap"] + P["boiler_cap"]
    c("Design peak heat load at energy centre", peak, "MW", "space heating over 2,400 full-load hours + 1.5 x mean hot-water load, divided by network efficiency")
    m.check("Peak heat capacity covers design load", firm >= peak, f"firm capacity {firm:.1f} MW vs design peak {peak:.1f} MW")
    n1 = firm - P["sw_cap"] + 4.0
    m.check("Peak heat with largest heat pump out (N-1) plus storage", n1 >= peak, f"{n1:.1f} MW including 4 MW tank discharge for 58 h vs {peak:.1f} MW")
    m.check("Monthly dispatch leaves no unmet heat demand", all(r["boiler"] <= P["boiler_cap"] * d * 24 for r, d in zip(rows, DAYS)),
            f"seawater heat pump {sw_q:,.0f} MWh, boiler {boil_q:,.0f} MWh, export {export:,.0f} MWh; largest monthly boiler duty {max(r['boiler'] for r in rows):,.0f} MWh, within {P['boiler_cap']} MW x hours in every month")
    roof = AREA_M2 / 6
    m.check("Roof area for PV and solar thermal", P["pv_area"] + P["st_area"] <= 0.5 * roof,
            f"{P['pv_area']+P['st_area']:,} m² of about {roof:,.0f} m² roof (floor area / 6 storeys)", "spatial")
    swflow = P["sw_cap"] * (1 - 1 / P["cop_sw"]) * 1000 / (4.0 * 3) / 1000
    m.check("Seawater intake flow is modest for a 50 ha basin", swflow < 1.0, f"{swflow:.2f} m³/s at 3 K cooling at full load", "spatial")
    m.check("Grid import is positive (no hidden annual surplus)", grid > 0, f"{grid:,.0f} MWh/yr")
    m.check(f"Building demand levels ({P['space']:.0f} + {P['dhw']:.0f} kWh/m² heat, {P['bld_el']:.0f} kWh/m² electricity)", None,
            "Taken as design requirements for the envelope and services; not verified by building energy simulation.", "performance")
    m.check("Hourly electricity and heat matching", None, "Only a monthly heat dispatch and annual electricity balance were run; hourly PV surplus and battery operation were not simulated.", "performance")
    return dict(rows=rows, purchased=purchased, delivered=delivered, grid=grid, export=export, sw_q=sw_q, boil_q=boil_q, ww_q=ww_q,
                wte_h=wte_h, wte_e=wte_e, b_h=b_h, b_e=b_e, st=st, pv=pv, used=used, extractable=extractable, wwheat=wwheat,
                fuel=fuel, biogas=biogas, peak=peak, firm=firm, bel=bel, hh=hh, ww_e=ww_e, sw_e=sw_e, dhw=dhw, space=space, pellets=pellets)


def fig_monthly(res, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    r = res["rows"]
    fig, ax = plt.subplots(figsize=(8, 3.8), dpi=200)
    bottom = [0.0] * 12
    for key, lab, col in [("wte", "Waste CHP heat", "#7c2d12"), ("ww", "Wastewater heat pump", "#c2410c"), ("bg", "Biogas CHP heat", "#65a30d"),
                          ("sw", "Seawater heat pump", "#0e7490"), ("boiler", "Pellet peak boiler", "#a16207")]:
        v = [x[key] / 1000 for x in r]
        ax.bar(MONTHS, v, bottom=bottom, label=lab, color=col, width=0.72)
        bottom = [a + b for a, b in zip(bottom, v)]
    ax.plot(MONTHS, [x["need"] / 1000 for x in r], color="black", marker="o", ms=3.5, lw=1.4, label="District need incl. network loss")
    ax.set_ylabel("GWh per month"); ax.set_title("Monthly heat supply to the district heating network", fontsize=10)
    ax.legend(fontsize=7, frameon=False, ncol=2); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def fig_kpi(m, path, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ks = m.kpis
    fig, ax = plt.subplots(figsize=(8, 0.5 * len(ks) + 1.2), dpi=200)
    for i, k in enumerate(reversed(ks)):
        ratio = k["value"] / k["target"] if k["target"] else 0
        ax.barh(i, ratio, color="#15803d" if k["passed"] else "#b91c1c", height=0.55)
        ax.text(ratio + 0.02, i, f"{k['value']:,.1f} {k['unit']} (target {k['op']} {k['target']:,.1f})", va="center", fontsize=7)
    ax.axvline(1.0, color="black", lw=1, ls="--")
    ax.set_yticks(range(len(ks))); ax.set_yticklabels([k["name"] for k in reversed(ks)], fontsize=7)
    ax.set_xlim(0, max(2.2, max(k["value"] / k["target"] for k in ks if k["target"]) * 1.9)); ax.set_xlabel("Modelled value / target (dashed line = target)", fontsize=8)
    ax.set_title(title, fontsize=10); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)
