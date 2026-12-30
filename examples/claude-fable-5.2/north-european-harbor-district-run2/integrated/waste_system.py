"""Waste system of the harbor district: generation, separate collection, treatment routes, landfill."""
from district_assets import POP

PARAMS = dict(
    norm_gen=480.0, prevention=0.10,       # kg/person/yr city norm; share avoided by prevention measures
    # city-norm routes (share of generated waste) used as the landfill baseline
    norm_routes=dict(recycling=0.30, biological=0.05, incineration=0.45, landfill=0.20),
    comp={"food": 90, "paper": 80, "plastic": 35, "glass": 22, "metal": 10, "textiles": 12, "weee": 12, "bulky": 45, "other": 126},  # kg/person/yr after prevention
    capture={"food": 0.80, "paper": 0.85, "plastic": 0.60, "glass": 0.90, "metal": 0.85, "textiles": 0.60, "weee": 0.95, "bulky": 1.0},
    bulky=dict(reuse=0.20, recycle=0.35, energy=0.40, landfill=0.05),
    mrf_reject=0.08, food_reject=0.05, biogas_mass=0.12, weee_residue=0.10,
    bottom_ash=0.18, fly_ash=0.03, ash_metal=0.08, ash_aggregate=0.75,
    vac_capacity_tpd=35.0,
)


def build(m, P):
    c, S, f, x, o = m.c, "waste", m.flow, m.ex, m.off
    t = lambda kg: POP * kg / 1000
    gen_pp = sum(P["comp"].values())
    assert abs(gen_pp - P["norm_gen"] * (1 - P["prevention"])) < 1e-9
    gen = c("Household waste generated after prevention", t(gen_pp), "t/yr", f"{P['norm_gen']:.0f} kg/person/yr city norm x (1 - {P['prevention']:.0%}) x {POP:,}")
    cap = {k: t(P["comp"][k]) * P["capture"][k] for k in P["capture"]}
    for k, v in cap.items():
        c(f"Separately collected: {k}", v, "t/yr", f"{P['comp'][k]} kg/person/yr x {P['capture'][k]:.0%} capture")
    residual = c("Residual waste", gen - sum(cap.values()), "t/yr", "generated minus all separately collected fractions")
    reused = cap["bulky"] * P["bulky"]["reuse"]
    x("apts", "apts-goods", "inflow", "New goods, packaging and food that become waste within the year", "Goods becoming waste", gen - reused, S, "generation minus reused items returning to households")
    f("apts", "vac", "apts-vac-res", "Residual waste (vacuum inlet 1)", "Residual waste", residual, S, "not separated at source")
    f("apts", "vac", "apts-vac-food", "Food waste (vacuum inlet 2)", "Food waste", cap["food"], S, f"{P['capture']['food']:.0%} capture")
    f("apts", "vac", "apts-vac-paper", "Paper and cardboard (vacuum inlet 3)", "Paper and cardboard", cap["paper"], S, f"{P['capture']['paper']:.0%} capture")
    for k, dn in (("plastic", "Plastic packaging"), ("glass", "Glass"), ("metal", "Metal"), ("textiles", "Textiles")):
        f("apts", "recy", f"apts-recy-{k}", f"{dn} brought to recycling rooms", dn, cap[k], S, f"{P['capture'][k]:.0%} capture")
    f("apts", "reuse", "apts-reuse-bulky", "Bulky items (furniture, wood, large objects)", "Bulky waste", cap["bulky"], S, "all bulky waste goes through the centre")
    f("apts", "reuse", "apts-reuse-weee", "Electronics and hazardous household waste", "E-waste and hazardous", cap["weee"], S, f"{P['capture']['weee']:.0%} capture")
    f("reuse", "apts", "reuse-apts", "Repaired and second-hand items returned to households", "Reused items", reused, S, f"{P['bulky']['reuse']:.0%} of bulky waste")
    f("vac", "wte", "vac-wte", "Residual waste to energy recovery", "Residual waste", residual, S, "sealed containers by truck")
    f("vac", "dig", "vac-dig", "Food waste to digestion", "Food waste", cap["food"], S, "sealed containers by truck")
    f("vac", "mrf", "vac-mrf", "Paper and cardboard to sorting", "Paper and cardboard", cap["paper"], S, "sealed containers by truck")
    m.stock("vac", "vac-store", "Waste held in terminal containers", "Terminal containers", 30.0, 30.0, S, "60 t (three fractions)", "half full at start and end of year")
    recy = cap["plastic"] + cap["glass"] + cap["metal"] + cap["textiles"]
    f("recy", "mrf", "recy-mrf", "Sorted packaging, glass, metal and textiles", "Sorted recyclables", recy, S, "sum of four fractions")
    b = {k: cap["bulky"] * v for k, v in P["bulky"].items()}
    f("reuse", "mrf", "reuse-mrf", "Bulky materials for recycling (wood, metal, board)", "Bulky recyclables", b["recycle"], S, f"{P['bulky']['recycle']:.0%} of bulky waste")
    f("reuse", "wte", "reuse-wte", "Combustible bulky waste", "Bulky combustibles", b["energy"], S, f"{P['bulky']['energy']:.0%} of bulky waste")
    f("reuse", "landfill", "reuse-landfill", "Inert bulky residue", "Inert residue", b["landfill"], S, f"{P['bulky']['landfill']:.0%} of bulky waste")
    f("reuse", "weee", "reuse-weee", "Electronics and hazardous waste to specialist treatment", "E-waste and hazardous", cap["weee"], S, "licensed carrier")
    m.stock("reuse", "reuse-store", "Items held in the reuse store", "Reuse store", 20.0, 20.0, S, "40 t", "steady stock turnover")
    mrf_in = cap["paper"] + recy + b["recycle"]
    mrf_rej = mrf_in * P["mrf_reject"]
    f("mrf", "wte", "mrf-wte", "Sorting rejects", "Sorting rejects", mrf_rej, S, f"{P['mrf_reject']:.0%} of facility input")
    f("mrf", "recind", "mrf-recind", "Sorted secondary materials", "Secondary materials", mrf_in - mrf_rej, S, "facility input minus rejects")
    w_res = cap["weee"] * P["weee_residue"]
    f("weee", "recind", "weee-recind", "Recovered metals, plastics and treated substances", "Recovered materials", cap["weee"] - w_res, S, f"{1-P['weee_residue']:.0%} recovery")
    f("weee", "landfill", "weee-landfill", "Stabilised hazardous residue", "Hazardous residue", w_res, S, f"{P['weee_residue']:.0%} of input")
    food_rej = cap["food"] * P["food_reject"]
    food_net = cap["food"] - food_rej
    biogas = food_net * P["biogas_mass"]
    f("dig", "wte", "dig-wte", "Pretreatment rejects (bags, contaminants)", "Digestion rejects", food_rej, S, f"{P['food_reject']:.0%} of food waste")
    f("dig", "bchp", "dig-bchp-m", "Biogas (mass)", "Biogas", biogas, S, f"{P['biogas_mass']:.0%} of digested food waste by mass")
    f("dig", "farm", "dig-farm-m", "Digestate to farmland", "Digestate", food_net - biogas, S, "digested mass minus biogas")
    wte_in = c("Waste to energy recovery", residual + b["energy"] + mrf_rej + food_rej, "t/yr", "residual + bulky combustibles + sorting rejects + digestion rejects")
    ba, fa = wte_in * P["bottom_ash"], wte_in * P["fly_ash"]
    f("wte", "recind", "wte-recind", "Metals recovered from bottom ash", "Ash metals", ba * P["ash_metal"], S, f"{P['ash_metal']:.0%} of bottom ash")
    f("wte", "aggr", "wte-aggr", "Sorted bottom ash used as construction aggregate", "Ash aggregate", ba * P["ash_aggregate"], S, f"{P['ash_aggregate']:.0%} of bottom ash")
    ba_lf = ba * (1 - P["ash_metal"] - P["ash_aggregate"])
    f("wte", "landfill", "wte-landfill-ba", "Bottom-ash fines not fit for use", "Bottom-ash fines", ba_lf, S, "remaining 17% of bottom ash")
    f("wte", "landfill", "wte-landfill-fa", "Fly ash and flue-gas cleaning residue", "Fly ash", fa, S, f"{P['fly_ash']:.0%} of waste burned; hazardous cell")
    o("wte", "wte-fluegas", "outflow", "Mass leaving as flue gas (carbon dioxide and water vapour)", wte_in - ba - fa, S, "waste burned minus ash")
    m.stock("wte", "wte-bunker-t", "Waste in bunker (district share)", "Waste bunker", wte_in / 365 * 4, wte_in / 365 * 4, S, "about 7 days of district waste", "4 days at start and end of year")
    landfill = c("Waste landfilled", b["landfill"] + w_res + ba_lf + fa, "t/yr", "inert bulky residue + hazardous residue + bottom-ash fines + fly ash")
    m.stock("landfill", "landfill-acc", "District waste deposited in landfill during the period", "Landfilled waste", 0.0, landfill, S, "not limited by the district", "accumulates; counted from zero at period start")
    for k, why in (("recind", "off-site sink; manufacturing outside the analysis"), ("aggr", "off-site sink"), ("farm", "off-site sink; soil uptake outside the analysis"),
                   ("bchp", "biogas leaves as combustion products at the engine; tracked as energy in the energy system")):
        m.terminal(k, S, why)

    # --- KPIs and checks
    nr = P["norm_routes"]
    norm_lf = P["norm_gen"] * (nr["landfill"] + nr["incineration"] * (P["bottom_ash"] + P["fly_ash"]))
    c("City-norm landfill per resident", norm_lf, "kg/person/yr", f"{P['norm_gen']:.0f} x ({nr['landfill']:.0%} direct + {nr['incineration']:.0%} burned x 21% ash, all landfilled)")
    lf_pp = landfill / POP * 1000
    m.kpi("Waste landfilled per resident vs city norm", lf_pp / norm_lf * 100, "<=", 40, "% of norm by weight",
          f"{lf_pp:.1f} vs {norm_lf:.1f} kg/person/yr; a 60% cut means at most 40% of the norm")
    recovered = (mrf_in - mrf_rej) + (cap["weee"] - w_res) + ba * P["ash_metal"] + reused + food_net
    m.kpi("Waste reused, recycled or digested", recovered / gen * 100, ">=", 50, "% of generated waste",
          "self-set target; bottom-ash aggregate not counted")
    low = P["norm_gen"] * (0.03 + 0.52 * (P["bottom_ash"] + P["fly_ash"]))
    m.check("Landfill cut still holds against a stricter baseline", lf_pp <= 0.4 * low,
            f"if the city norm were only 3% direct landfill and 52% incineration ({low:.1f} kg/person/yr), the limit would be {0.4*low:.1f}; design gives {lf_pp:.1f}", "sensitivity")
    daily = (residual + cap["food"] + cap["paper"]) / 365
    m.check("Vacuum system capacity covers peak days", daily * 1.4 <= P["vac_capacity_tpd"], f"average {daily:.1f} t/day, peak factor 1.4 = {daily*1.4:.1f} t/day vs {P['vac_capacity_tpd']} t/day")
    m.check("Land for waste facilities", True, "vacuum terminal 0.2 ha and reuse centre 0.5 ha at the district edge, 0.5% of land", "spatial")
    m.check("Capture rates (60-95% by fraction)", None, "Depend on resident behaviour; taken from good-practice ranges for inlet-based collection, not from measured data.", "performance")
    m.check("Bottom-ash aggregate market", None, "75% use as aggregate assumes regulatory acceptance and demand; if refused, landfill rises to "
            f"{(landfill + ba*P['ash_aggregate'])/POP*1000:.1f} kg/person/yr, which is {(landfill + ba*P['ash_aggregate'])/POP*1000/norm_lf:.0%} of the norm.", "sensitivity")
    m.unresolved("cd-waste", "apts", "outflow", S, "Construction and demolition waste during build-out", "t", "Occurs before the accounting year; depends on phasing and reuse of harbor structures not yet defined.")
    m.unresolved("commercial", "vac", "inflow", S, "Waste from shops, schools and workplaces", "t/year", "The prompt gives no non-residential floor area.")
    m.unresolved("green", "reuse", "inflow", S, "Park and garden cuttings", "t/year", "Depends on planting design; intended for on-site composting and not expected to reach landfill.")
    final = {"Reuse": reused, "Material recycling": (mrf_in - mrf_rej) + (cap["weee"] - w_res) + ba * P["ash_metal"], "Digestion": food_net,
             "Ash used as aggregate": ba * P["ash_aggregate"], "Burned for energy": wte_in - ba - fa, "Landfill": landfill}
    assert abs(sum(final.values()) - gen) < 1e-6
    return dict(gen=gen, residual=residual, food=cap["food"], food_rej=food_rej, food_net=food_net, paper=cap["paper"], mrf_rej=mrf_rej,
                bulky_energy=b["energy"], wte_in=wte_in, landfill=landfill, lf_pp=lf_pp, norm_lf=norm_lf, recovered=recovered, final=final,
                biogas_t=biogas, vac_t=residual + cap["food"] + cap["paper"], reused=reused, low=low, ba=ba)


def fig_waste(P, res, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    nr, g = P["norm_routes"], P["norm_gen"]
    ash = nr["incineration"] * (P["bottom_ash"] + P["fly_ash"])
    norm = {"Reuse": 0, "Material recycling": g * nr["recycling"], "Digestion": g * nr["biological"], "Ash used as aggregate": 0,
            "Burned for energy": g * (nr["incineration"] - ash), "Landfill": g * (nr["landfill"] + ash)}
    des = {k: v / POP * 1000 for k, v in res["final"].items()}
    cols = {"Reuse": "#0e7490", "Material recycling": "#1d4ed8", "Digestion": "#65a30d", "Ash used as aggregate": "#a8a29e", "Burned for energy": "#c2410c", "Landfill": "#44403c"}
    fig, ax = plt.subplots(figsize=(8, 3.2), dpi=200)
    for y, d in ((1, norm), (0, des)):
        left = 0
        for k, v in d.items():
            ax.barh(y, v, left=left, color=cols[k], label=k if y == 1 else None)
            if v > 14:
                ax.text(left + v / 2, y, f"{v:.0f}", ha="center", va="center", color="white", fontsize=7)
            left += v
    ax.barh(0, g * P["prevention"], left=sum(des.values()), color="white", edgecolor="#64748b", hatch="///", label="Avoided by prevention")
    ax.set_yticks([0, 1]); ax.set_yticklabels(["District design", "City norm"], fontsize=8)
    ax.set_xlabel("kg per person per year, by final destination", fontsize=8)
    ax.legend(fontsize=6.5, frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.22))
    ax.set_title(f"Landfill: {norm['Landfill']:.0f} kg/person/yr city norm, {des['Landfill']:.0f} in the design", fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)
