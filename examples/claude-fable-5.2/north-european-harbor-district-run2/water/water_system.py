"""Water system of the harbor district: drinking water, greywater reuse, wastewater, nutrients, rainwater."""
from district_assets import POP

PARAMS = dict(
    norm_lpd=200.0,
    uses={"Toilet flushing": 18, "Shower and bath": 38, "Basin and kitchen taps": 17, "Laundry": 12,
          "Dishwasher": 4, "Drinking and cooking": 9, "Cleaning and other": 6},   # l/person/day with efficient fixtures
    recycled_lpd=9.0, gw_collect_lpd=10.0,      # greywater returned to toilets / collected from showers (district average)
    evap_lpd=5.0, leak=0.03, infil=0.05, sludge_frac=0.008,
    rain=0.650, pan_evap=0.500,                 # m/yr
    ha=dict(groofs=9, hroofs=8, streets=38, parks=80, quays=10, canal=5, harbor=50),
    irrigation=20_000.0,
    n_load=4.4, p_load=0.55, p_load_norm=0.60,  # kg/person/yr entering wastewater
    n_rem_norm=0.70, p_rem_norm=0.90, n_rem=0.86, p_rem=0.96, n_sludge=0.16,
    effluent_chain=["wwtp", "harbor"],
)


def build(m, P):
    c, W, f, x, o = m.c, "water", m.flow, m.ex, m.off
    vol = lambda lpd: POP * lpd * 365 / 1000
    total = sum(P["uses"].values())
    c("Water service demand with efficient fixtures", total, "l/person/day", ", ".join(f"{k} {v}" for k, v in P["uses"].items()))
    tap_lpd = total - P["recycled_lpd"]
    tap = c("Drinking water delivered to apartments", vol(tap_lpd), "m³/yr", f"({total} - {P['recycled_lpd']:.0f} recycled) l/person/day x {POP:,} x 365")
    supply = c("Drinking water bought from city waterworks", tap / (1 - P["leak"]), "m³/yr", f"delivered / (1 - {P['leak']:.0%} network leakage)")
    f("waterworks", "wnet", "ww-wnet", "Drinking water supplied to district", "Drinking water supply", supply, W, "includes network leakage")
    x("wnet", "wnet-leak", "outflow", "Network leakage to ground", "Network leakage", supply - tap, W, f"{P['leak']:.0%} of supply (new network)")
    f("wnet", "apts", "wnet-apts", "Drinking water delivered to apartments", "Drinking water", tap, W, f"{tap_lpd:.0f} l/person/day")
    gw_in, gw_out = vol(P["gw_collect_lpd"]), vol(P["recycled_lpd"])
    f("apts", "gwu", "apts-gwu", "Shower and basin greywater collected", "Greywater", gw_in, W, f"{P['gw_collect_lpd']:.0f} l/person/day district average (20 l/person/day in the served half)")
    f("gwu", "apts", "gwu-apts", "Treated greywater for toilet flushing", "Recycled greywater", gw_out, W, f"{P['recycled_lpd']:.0f} l/person/day average; covers flushing in 50% of apartments")
    f("gwu", "sewer", "gwu-sewer", "Membrane backwash and reject", "Greywater reject", gw_in - gw_out, W, "10% of collected greywater")
    m.stock("gwu", "gwu-buffer", "Water in greywater buffer tanks", "Greywater buffer", 300.0, 300.0, W, "600 m³ in total", "half full at start and end of year")
    evap = vol(P["evap_lpd"])
    x("apts", "apts-evap", "outflow", "Water consumed, evaporated or taken away (cooking, drying, plants)", "Indoor consumption", evap, W, f"{P['evap_lpd']:.0f} l/person/day")
    sew_apts = tap + gw_out - gw_in - evap
    f("apts", "sewer", "apts-sewer", "Household wastewater", "Wastewater", sew_apts, W, "delivered + recycled - greywater collected - indoor consumption")
    infil = P["infil"] * (sew_apts + gw_in - gw_out)
    x("sewer", "sewer-infil", "inflow", "Groundwater infiltration into sewers", "Sewer infiltration", infil, W, f"{P['infil']:.0%} of sewage flow (new watertight network)")
    to_wwtp = c("Wastewater to treatment plant", sew_apts + gw_in - gw_out + infil, "m³/yr", "household wastewater + greywater reject + infiltration")
    f("sewer", "wwtp", "sewer-wwtp", "Wastewater to treatment", "Wastewater", to_wwtp, W, f"{to_wwtp/POP/365*1000:.0f} l/person/day")
    sludge = P["sludge_frac"] * to_wwtp
    reject = 0.75 * sludge
    f("wwtp", "dig", "wwtp-dig-w", "Water in thickened sludge", "Sludge water", sludge, W, f"{P['sludge_frac']:.1%} of inflow at about 4% dry solids")
    f("dig", "wwtp", "dig-wwtp-w", "Dewatering reject water returned to plant", "Reject water", reject, W, "75% of sludge water after dewatering")
    f("dig", "farm", "dig-farm-w", "Water in dewatered digestate", "Digestate water", sludge - reject, W, "25% of sludge water")
    effluent = c("Treated effluent discharged", to_wwtp + reject - sludge, "m³/yr", "plant inflow + reject water - sludge water")
    m.route(P["effluent_chain"], "effluent", "Treated effluent", "Treated effluent", effluent, W, "to harbor outfall diffuser")

    # --- rainwater on 150 ha land and 50 ha water
    ha, R = P["ha"], P["rain"]
    rain = {k: v * 10_000 * R for k, v in ha.items()}
    c("Rain on land (150 ha)", sum(v for k, v in rain.items() if k != "harbor"), "m³/yr", f"{R*1000:.0f} mm x 150 ha")
    for k in ("groofs", "hroofs", "streets", "parks", "quays", "canal", "harbor"):
        x(k, f"rain-{k}", "inflow", "Rain falling on the asset", "Rainfall", rain[k], W, f"{ha[k]} ha x {R*1000:.0f} mm")

    def split(key, total_in, parts):
        """parts: (kind, share, target or exchange id, quantity name, display name)"""
        out = {}
        for kind, share, tgt, qn, dn in parts:
            v = total_in * share
            if kind == "x":
                x(key, f"{key}-{tgt}", "outflow", qn, dn, v, W, f"{share:.0%} of inflow")
            else:
                f(key, tgt, f"{key}-{tgt}", qn, dn, v, W, f"{share:.0%} of inflow")
            out[tgt] = v
        return out
    g = split("groofs", rain["groofs"], [("x", .50, "et", "Evapotranspiration from green roofs", "Evapotranspiration"), ("f", .50, "raing", "Green-roof runoff", "Roof runoff")])
    m.stock("groofs", "groofs-soil", "Water held in green-roof substrate", "Substrate water", 2700.0, 2700.0, W, "5,400 m³ (60 mm field capacity x 9 ha)", "30 mm at start and end of year")
    h = split("hroofs", rain["hroofs"], [("x", .10, "evap", "Evaporation from wetted roofs", "Roof evaporation"), ("f", .90, "raing", "Hard-roof runoff", "Roof runoff")])
    rg_in = g["raing"] + h["raing"]
    rg = split("raing", rg_in, [("x", .15, "et", "Evapotranspiration from rain gardens", "Evapotranspiration"), ("x", .40, "infil", "Infiltration to groundwater", "Infiltration"), ("f", .45, "canal", "Filtered overflow to canal", "Rain-garden overflow")])
    s = split("streets", rain["streets"], [("x", .15, "evap", "Evaporation from paved surfaces", "Pavement evaporation"), ("f", .85, "swales", "Street runoff", "Street runoff")])
    sw = split("swales", s["swales"], [("x", .10, "et", "Evapotranspiration from bioswales", "Evapotranspiration"), ("x", .25, "infil", "Infiltration to groundwater", "Infiltration"), ("f", .65, "canal", "Treated street runoff", "Treated street runoff")])
    irr = P["irrigation"]
    f("canal", "parks", "canal-parks", "Irrigation water from canals", "Irrigation", irr, W, "summer irrigation of 80 ha; no drinking water used")
    pk_et = 0.60 * rain["parks"] + irr
    x("parks", "parks-et", "outflow", "Evapotranspiration from parks", "Evapotranspiration", pk_et, W, "60% of rain (390 mm) plus all irrigation")
    x("parks", "parks-infil", "outflow", "Infiltration to groundwater", "Infiltration", 0.30 * rain["parks"], W, "30% of rain on clean or remediated soil")
    f("parks", "canal", "parks-canal", "Surface runoff from parks", "Park runoff", 0.10 * rain["parks"], W, "10% of rain")
    q = split("quays", rain["quays"], [("x", .20, "evap", "Evaporation from permeable paving", "Paving evaporation"), ("x", .50, "infil", "Infiltration through permeable paving", "Infiltration"), ("f", .30, "canal", "Runoff from squares and quays", "Quay runoff")])
    canal_in = rain["canal"] + rg["canal"] + sw["canal"] + 0.10 * rain["parks"] + q["canal"]
    canal_evap = ha["canal"] * 10_000 * P["pan_evap"]
    x("canal", "canal-evap", "outflow", "Open-water evaporation from canals and ponds", "Canal evaporation", canal_evap, W, f"{ha['canal']} ha x {P['pan_evap']*1000:.0f} mm")
    to_harbor = canal_in - canal_evap - irr
    f("canal", "harbor", "canal-harbor", "Treated stormwater discharged to harbor", "Clean stormwater", to_harbor, W, "canal balance")
    m.stock("canal", "canal-water", "Water held in canals and wetland ponds", "Canal water", 40_000.0, 40_000.0, W, "60,000 m³ (0.8 m normal depth + 0.4 m freeboard on 5 ha)", "normal level at start and end of year")
    h_evap = ha["harbor"] * 10_000 * P["pan_evap"]
    x("harbor", "harbor-evap", "outflow", "Open-water evaporation from harbor basin", "Harbor evaporation", h_evap, W, f"50 ha x {P['pan_evap']*1000:.0f} mm")
    x("harbor", "harbor-sea", "outflow", "Net outflow to open sea", "Outflow to sea", rain["harbor"] + to_harbor + effluent - h_evap, W, "harbor basin balance (tidal exchange excluded, see unresolved)")
    m.unresolved("tide", "harbor", "inflow", W, "Tidal and wind-driven exchange of the harbor basin with the open sea", "m³/year", "No bathymetry or tide data given; exchange is two-way and does not change the net balance.")
    m.unresolved("basin", "harbor", "stock", W, "Water volume held in the harbor basin", "m³", "Basin depth not given.")

    # --- nitrogen and phosphorus in wastewater
    res = {}
    for S, short, load, load_norm, rem_norm, rem, sl in (("nitrogen", "n", P["n_load"], P["n_load"], P["n_rem_norm"], P["n_rem"], P["n_sludge"]),
                                                         ("phosphorus", "p", P["p_load"], P["p_load_norm"], P["p_rem_norm"], P["p_rem"], P["p_rem"])):
        L = POP * load
        x("apts", f"apts-{short}", "inflow", f"{S.capitalize()} in food and household products entering wastewater", f"{S.capitalize()} in products", L, S, f"{load} kg/person/yr x {POP:,}")
        m.route(["apts", "sewer", "wwtp"], f"{short}-raw", f"{S.capitalize()} in raw wastewater", f"{S.capitalize()} load", L, S, "household load; greywater reject carries its share via the same sewer")
        eff = L * (1 - rem)
        m.route(P["effluent_chain"], f"{short}-eff", f"{S.capitalize()} in treated effluent", f"Effluent {S}", eff, S, f"{rem:.0%} plant removal")
        x("harbor", f"harbor-{short}", "outflow", f"{S.capitalize()} leaving to open sea", f"{S.capitalize()} to sea", eff, S, "no retention in basin assumed")
        f("wwtp", "dig", f"{short}-sludge", f"{S.capitalize()} in sludge", f"Sludge {S}", L * sl, S, f"{sl:.0%} of load")
        f("dig", "farm", f"{short}-farm", f"{S.capitalize()} in digestate to farmland", f"Digestate {S}", L * sl, S, "all sludge-bound nutrient leaves with digestate")
        if rem - sl > 1e-9:
            o("wwtp", f"wwtp-{short}-air", "outflow", "Nitrogen gas released by nitrification-denitrification and anammox", L * (rem - sl), S, f"{rem-sl:.0%} of load")
        m.terminal("farm", S, "off-site sink; soil and crop uptake outside the analysis")
        norm = load_norm * (1 - rem_norm)
        dis = eff / POP
        c(f"City-norm {S} discharge", norm, "kg/person/yr", f"{load_norm} kg/person/yr x (1 - {rem_norm:.0%} removal)")
        res[short] = (dis, norm, eff)
    for k in ("waterworks", "farm"):
        m.terminal(k, W, "off-site source or sink; upstream or downstream outside the analysis")

    # --- KPIs and checks
    m.kpi("Drinking water bought per resident (incl. network leakage)", supply / POP / 365 * 1000, "<=", 100, "l/person/day",
          f"city norm {P['norm_lpd']:.0f}; {tap_lpd:.0f} at the tap")
    m.kpi("Nitrogen discharged with wastewater vs city norm", res["n"][0] / res["n"][1] * 100, "<=", 50, "% of norm",
          f"{res['n'][0]:.2f} vs {res['n'][1]:.2f} kg N/person/yr")
    m.kpi("Phosphorus discharged with wastewater vs city norm", res["p"][0] / res["p"][1] * 100, "<=", 50, "% of norm",
          f"{res['p'][0]:.3f} vs {res['p'][1]:.3f} kg P/person/yr")
    land = sum(v for k, v in rain.items() if k != "harbor")
    et = g["et"] + h["evap"] + rg["et"] + s["evap"] + sw["et"] + 0.60 * rain["parks"] + q["evap"] + canal_evap
    inf = rg["infil"] + sw["infil"] + 0.30 * rain["parks"] + q["infil"]
    c("Rain on land returned by evapotranspiration", et, "m³/yr", "roofs, rain gardens, streets, swales, parks, quays, canals (irrigation water counted once, as canal outflow)")
    c("Rain on land infiltrated to groundwater", inf, "m³/yr", "rain gardens, swales, parks, permeable paving")
    m.kpi("Rain on land returned to the natural water cycle", (et + inf + to_harbor + irr) / land * 100, ">=", 100, "% of rain on land",
          "evapotranspiration, infiltration or treated discharge to harbor; none enters the sewer")
    m.kpi("Rain on land kept on site by evapotranspiration and infiltration", (et + irr + inf) / land * 100, ">=", 50, "% of rain on land",
          "self-set target to approach pre-development hydrology")
    m.kpi("Street runoff treated before reaching open water", 100.0, ">=", 100, "% of street runoff", "all 38 ha drain to bioswales and filter basins")
    m.check("Land-use areas add up to 150 ha", sum(v for k, v in ha.items() if k != "harbor") == 150, "roofs 17, streets 38, parks 80, squares and quays 10, canals 5 ha", "spatial")
    storm = 0.050 * 10_000 * (ha["hroofs"] * .9 + ha["streets"] * .85 + ha["quays"] * .4 + ha["groofs"] * .4 + ha["parks"] * .15)
    store = 0.4 * ha["canal"] * 10_000 + 0.3 * 12_000 + 0.3 * 25_000
    c("Runoff from a 50 mm, 24-hour storm", storm, "m³", "event runoff coefficients: hard roofs 0.9, streets 0.85, quays 0.4, green roofs 0.4, parks 0.15")
    c("Detention volume available", store, "m³", "0.4 m canal freeboard on 5 ha + 0.3 m ponding in 1.2 ha rain gardens and 2.5 ha swales")
    m.check("Detention holds a 50 mm, 24-hour storm (about a 10-year event)", store >= storm, f"{store:,.0f} m³ available vs {storm:,.0f} m³ runoff; larger storms overflow by weir to the harbor")
    m.check("Greywater collected covers recycled demand", gw_in >= gw_out, f"{gw_in:,.0f} m³ collected vs {gw_out:,.0f} m³ reused")
    m.check("Share of land needed for rain gardens, swales and canals", (1.2 + 2.5 + ha["canal"]) / 150 <= 0.08, f"{1.2+2.5+ha['canal']:.1f} ha = {(1.2+2.5+ha['canal'])/150:.1%} of land", "spatial")
    m.check("Fixture demand of 104 l/person/day", None, "Based on typical efficient-fixture figures and metering effects; not verified with measured data for this population.", "performance")
    m.check("Plant removal of 86% nitrogen and 96% phosphorus", None, "Within published ranges for membrane bioreactors with sidestream treatment; no process simulation was run.", "performance")
    m.check("Infiltration on former industrial land", None, "Infiltration shares assume remediated or capped soils; no soil or groundwater survey was available. Lined cells with underdrains are the fallback.", "environmental")
    m.unresolved("metals", "sewer", "outflow", "water", "Heavy metals and organic micropollutants in wastewater", "kg/year", "No city baseline given; handled by source-control rules (no copper or zinc roofing, product guidance), judged qualitatively.")
    m.unresolved("storm-load", "canal", "outflow", "water", "Pollutant load in treated stormwater reaching the harbor", "kg/year", "Depends on traffic and materials not yet specified; no load model was run.")
    return dict(supply=supply, tap=tap, tap_lpd=tap_lpd, total=total, to_wwtp=to_wwtp, effluent=effluent, land=land, et=et + irr, inf=inf,
                to_harbor=to_harbor, n=res["n"], p=res["p"], gw_in=gw_in, gw_out=gw_out, storm=storm, store=store, sludge=sludge,
                canal_irr=irr)


def fig_water(P, res, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (a, b) = plt.subplots(1, 2, figsize=(8.6, 3.6), dpi=200, gridspec_kw={"width_ratios": [1.25, 1]})
    cols = ["#1e3a8a", "#1d4ed8", "#3b82f6", "#60a5fa", "#93c5fd", "#0e7490", "#67e8f9"]
    left = 0
    for (k, v), col in zip(P["uses"].items(), cols):
        a.barh(1, v, left=left, color=col, label=k); left += v
    a.barh(0, res["tap_lpd"], color="#1d4ed8"); a.barh(0, P["recycled_lpd"], left=res["tap_lpd"], color="#65a30d")
    a.text(res["tap_lpd"] / 2, 0, f"drinking water {res['tap_lpd']:.0f}", color="white", ha="center", va="center", fontsize=7)
    a.text(res["tap_lpd"] + P["recycled_lpd"] + 2, 0, f"recycled greywater {P['recycled_lpd']:.0f}", va="center", fontsize=7)
    a.barh(2, P["norm_lpd"], color="#94a3b8"); a.text(150, 2, "city norm 200", ha="center", va="center", fontsize=7)
    a.axvline(100, color="black", ls="--", lw=1); a.text(102, 1.5, "target 100", fontsize=7, va="center")
    a.set_yticks([0, 1, 2]); a.set_yticklabels(["Supply", "District end uses", "City norm"], fontsize=8)
    a.set_xlabel("litres per person per day", fontsize=8); a.legend(fontsize=6, frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    a.set_title("Household water", fontsize=9); a.spines[["top", "right"]].set_visible(False)
    vals = [res["et"] / 1000, res["inf"] / 1000, (res["to_harbor"]) / 1000, 0]
    b.bar(["Evapo-\ntranspiration", "Infiltration", "Treated flow\nto harbor", "To sewer"], vals, color=["#65a30d", "#a16207", "#1d4ed8", "#b91c1c"])
    for i, v in enumerate(vals):
        b.text(i, v + 8, f"{v:,.0f}", ha="center", fontsize=7)
    b.set_ylabel("thousand m³ per year", fontsize=8); b.set_title("Fate of rain falling on 150 ha of land", fontsize=9)
    b.tick_params(labelsize=7); b.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)
