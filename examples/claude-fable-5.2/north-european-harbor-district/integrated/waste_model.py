"""Waste metabolism model of the harbor district: generation, collection, treatment and landfill."""


def params():
    return dict(
        residents=25000, landfill_cut_target=0.60,
        # generation, t/yr (assumption: 480 kg per resident incl. shops, schools and park waste)
        gen=dict(food=2900.0, paper=2400.0, plastic=1200.0, glass=800.0, metal=300.0, garden=400.0, textiles=300.0,
                 bulky=900.0, weee=250.0, haz=50.0, other=2500.0),
        # share of each stream that residents put in the right place (assumptions)
        capture=dict(food=0.70, paper=0.75, plastic=0.45, glass=0.90, metal=0.80, garden=0.95, textiles=0.40,
                     weee=0.90, haz=0.90),
        bulky_reuse=150.0, bulky_recycle=120.0, bulky_inert=30.0, textiles_reuse_share=0.5, other_inert=70.0,
        sort_reject=0.10,        # paper and plastics sorting rejects
        dig_reject=0.08, dig_gas=0.13,
        compost_yield=150.0 / 380.0,
        bottom_ash=0.18, fly_ash=0.035, ash_metal=0.08, ash_aggregate=0.62,
        haz_residue=10.0 / 45.0,
        vac_kwh_t=90.0, vac_stock=20.0,
        # city norm (reference scenario)
        base_recycle=0.20, base_incinerate=0.50, base_landfill=0.30, base_ash=0.26,
    )


def compute(p, capture_scale=1.0, ash_to_landfill_all=False):
    g, c = p["gen"], {k: min(1.0, v * capture_scale) for k, v in p["capture"].items()}
    r, log = {}, []

    def L(name, value, unit, how):
        log.append((name, value, unit, how))
        return value

    r["total"] = L("Waste generated", sum(g.values()), "t/yr", "480 kg per resident")
    cap = {k: g[k] * c[k] for k in c}
    r["food_sep"], r["paper_sep"] = cap["food"], cap["paper"]
    r["rooms"] = cap["plastic"] + cap["glass"] + cap["metal"]
    tex_cap = cap["textiles"]
    r["rc_in"] = tex_cap + g["bulky"] + cap["weee"] + cap["haz"] + p["other_inert"]
    r["bld_residual"] = (sum(g[k] - cap[k] for k in c if k != "garden") + g["other"] - p["other_inert"])
    r["garden_comp"] = cap["garden"]
    r["garden_res"] = g["garden"] - cap["garden"]
    r["residual"] = L("Residual waste in the vacuum system", r["bld_residual"] + r["garden_res"], "t/yr",
                      "everything not sorted out")
    r["bld_total"] = r["food_sep"] + r["paper_sep"] + r["rooms"] + r["rc_in"] + r["bld_residual"]
    assert abs(r["bld_total"] + g["garden"] - r["total"]) < 1e-6
    # sorting plant
    r["mrf_in"] = r["paper_sep"] + r["rooms"]
    r["mrf_reject"] = p["sort_reject"] * (r["paper_sep"] + cap["plastic"])
    r["mrf_out"] = r["mrf_in"] - r["mrf_reject"]
    # reuse and recycling centre
    r["reuse"] = p["bulky_reuse"] + tex_cap * p["textiles_reuse_share"]
    r["rc_recyc"] = p["bulky_recycle"] + tex_cap * (1 - p["textiles_reuse_share"]) + cap["weee"]
    r["rc_fuel"] = g["bulky"] - p["bulky_reuse"] - p["bulky_recycle"] - p["bulky_inert"]
    r["rc_landfill"] = p["bulky_inert"] + p["other_inert"]
    r["rc_haz"] = cap["haz"]
    assert abs(r["reuse"] + r["rc_recyc"] + r["rc_fuel"] + r["rc_landfill"] + r["rc_haz"] - r["rc_in"]) < 1e-6
    # composting and digestion
    r["compost_out"] = r["garden_comp"] * p["compost_yield"]
    r["compost_loss"] = r["garden_comp"] - r["compost_out"]
    r["park_growth"] = g["garden"] - r["compost_out"]
    r["dig_reject"] = r["food_sep"] * p["dig_reject"]
    r["dig_gas"] = r["food_sep"] * p["dig_gas"]
    r["digestate"] = r["food_sep"] - r["dig_reject"] - r["dig_gas"]
    # energy recovery
    r["chp_in"] = L("Waste to the waste-fired CHP line", r["residual"] + r["mrf_reject"] + r["rc_fuel"]
                    + r["dig_reject"], "t/yr", "residual + sorting rejects + combustible bulky + digestion rejects")
    r["bottom"] = r["chp_in"] * p["bottom_ash"]
    r["fly"] = r["chp_in"] * p["fly_ash"]
    r["flue"] = r["chp_in"] - r["bottom"] - r["fly"]
    r["ash_metal"] = r["bottom"] * p["ash_metal"]
    r["ash_agg"] = 0.0 if ash_to_landfill_all else r["bottom"] * p["ash_aggregate"]
    r["ash_landfill"] = r["bottom"] - r["ash_metal"] - r["ash_agg"]
    r["haz_landfill"] = r["rc_haz"] * p["haz_residue"]
    r["haz_destroyed"] = r["rc_haz"] - r["haz_landfill"]
    r["landfill"] = L("Waste and residues landfilled", r["rc_landfill"] + r["fly"] + r["ash_landfill"]
                      + r["haz_landfill"], "t/yr", "inert + fly ash + unusable bottom ash + hazardous residues")
    T = r["total"]
    r["base_landfill"] = L("Landfilled at city norm", T * p["base_landfill"] + T * p["base_incinerate"] * p["base_ash"],
                           "t/yr", "30 % direct + ash from 50 % incinerated (26 % of input)")
    r["vac_t"] = r["residual"] + r["food_sep"] + r["paper_sep"]
    r["vac_el"] = r["vac_t"] * p["vac_kwh_t"] / 1000
    recycled = r["mrf_out"] + r["rc_recyc"] + r["ash_metal"]
    bio = r["digestate"] + r["dig_gas"] + r["garden_comp"]
    r["kpi"] = dict(
        landfill_cut=1 - r["landfill"] / r["base_landfill"], landfill_share=r["landfill"] / T,
        material_rate=(recycled + r["reuse"]) / T, bio_rate=bio / T, energy_rate=r["chp_in"] / T,
        recycled=recycled, bio=bio)
    L("Landfill reduction against city norm", 100 * r["kpi"]["landfill_cut"], "%", "1 - design / norm")
    r["log"] = log
    return r


def build(d, p, r, standalone=True):
    W = "waste"
    T, F, X = d.twin, d.flow, d.exchange
    T("bld", "process", "Building stock: 11,000 apartments and 110,000 m2 of schools, shops and services",
      "Buildings", W, note="Sorting at source into food, paper, packaging and residual waste.")
    T("parks", "process", "Parks, green corridors and shoreline planting on clean fill (65 ha)", "Parks", W)
    T("vac", "process", "Underground vacuum collection system with inlets for residual, food and paper, and "
      "two terminals", "Vacuum collection", W)
    T("rooms", "process", "Block recycling rooms for glass, metal and plastic packaging", "Recycling rooms", W)
    T("rc", "process", "District reuse and recycling centre (bulky, electrical, hazardous, textiles)",
      "Reuse and recycling centre", W)
    T("compost", "process", "Park composting yard", "Composting yard", W)
    T("mrf", "process", "Sorting plant for paper and packaging", "Sorting plant", W, onsite=False)
    T("recyc", "output", "Material recycling industries (paper, glass, metal, plastics, electronics)",
      "Recycling industries", W, onsite=False)
    T("dig", "process", "Co-digestion plant at the wastewater works (sludge and food waste)", "Co-digestion plant",
      W, onsite=False)
    T("farm", "output", "Arable land receiving certified digestate", "Farmland", W, onsite=False)
    T("chp_w", "process", "Waste-fired combined heat and power line with flue-gas condensation", "Waste-fired CHP",
      W, onsite=False)
    T("ash", "process", "Bottom-ash treatment plant (metal recovery and grading)", "Ash treatment", W, onsite=False)
    T("agg", "output", "Road-base and construction works using graded ash aggregate", "Construction aggregate", W,
      onsite=False)
    T("haz", "process", "Hazardous waste treatment facility", "Hazardous waste plant", W, onsite=False)
    T("landfill", "output", "Regional landfill (inert and hazardous-residue cells)", "Landfill", W, onsite=False)

    X("bld", "ws_goods", "inflow", "goods, food and packaging that become waste in the year", "Goods becoming waste",
      r["bld_total"], W, "generation excluding park waste")
    F("bld", "vac", "ws_food", "separated food waste", "Food waste", r["food_sep"], W, "70 % of food waste")
    F("bld", "vac", "ws_paper", "separated paper and cardboard", "Paper", r["paper_sep"], W, "75 % of paper")
    F("bld", "vac", "ws_resid", "residual waste", "Residual waste", r["bld_residual"], W,
      "everything not sorted out, less inert items taken to the centre")
    F("bld", "rooms", "ws_pack", "glass, metal and plastic packaging", "Packaging", r["rooms"], W,
      "glass 90 %, metal 80 %, plastics 45 % captured")
    F("bld", "rc", "ws_rc", "bulky, electrical, hazardous, textile and inert items", "Items to centre", r["rc_in"],
      W, "all bulky; 90 % of electrical and hazardous; 40 % of textiles; 70 t inert")
    X("parks", "ws_growth", "inflow", "net plant growth removed as park waste", "Plant growth", r["park_growth"], W,
      "park waste minus compost returned")
    F("parks", "compost", "ws_garden", "park and garden waste", "Park waste", r["garden_comp"], W, "95 % of park waste")
    F("parks", "vac", "ws_garden_res", "park litter in residual waste", "Park litter", r["garden_res"], W, "5 %")
    F("compost", "parks", "ws_compost", "compost returned to parks", "Compost", r["compost_out"], W,
      "about 40 % of input mass")
    X("compost", "ws_compost_loss", "outflow", "water and carbon dioxide lost in composting", "Composting loss",
      r["compost_loss"], W, "input - compost")
    d.stock("vac", "ws_vac", "waste held in terminal containers", "Waste in containers", p["vac_stock"],
            p["vac_stock"], W, "assumption: about one day of collection at both period ends", capacity=60.0)
    F("vac", "dig", "ws_food_dig", "food waste to digestion", "Food waste", r["food_sep"], W, "all separated food waste")
    F("vac", "mrf", "ws_paper_mrf", "paper to sorting", "Paper", r["paper_sep"], W, "all separated paper")
    F("vac", "chp_w", "ws_resid_chp", "residual waste to energy recovery", "Residual waste", r["residual"], W,
      "all residual waste")
    F("rooms", "mrf", "ws_pack_mrf", "packaging to sorting", "Packaging", r["rooms"], W, "all collected packaging")
    F("mrf", "recyc", "ws_mrf_out", "sorted paper and packaging to recyclers", "Sorted materials", r["mrf_out"], W,
      "input - rejects")
    F("mrf", "chp_w", "ws_mrf_rej", "sorting rejects", "Sorting rejects", r["mrf_reject"], W,
      "10 % of paper and plastics")
    X("rc", "ws_reuse", "outflow", "furniture, textiles and goods returned to use", "Reused items", r["reuse"], W,
      "150 t bulky + half of collected textiles")
    F("rc", "recyc", "ws_rc_recyc", "wood, textiles and electrical items to recyclers", "Recyclables", r["rc_recyc"],
      W, "120 t bulky + half of textiles + electrical")
    F("rc", "chp_w", "ws_rc_fuel", "combustible bulky waste", "Combustible bulky", r["rc_fuel"], W,
      "bulky - reused - recycled - inert")
    F("rc", "landfill", "ws_rc_lf", "inert waste to landfill", "Inert waste", r["rc_landfill"], W, "30 t + 70 t")
    F("rc", "haz", "ws_rc_haz", "hazardous waste", "Hazardous waste", r["rc_haz"], W, "90 % captured")
    F("dig", "chp_w", "ws_dig_rej", "digestion pre-treatment rejects", "Digestion rejects", r["dig_reject"], W,
      "8 % of food waste (bags, packaging)")
    F("dig", "farm", "ws_digestate", "digestate", "Digestate", r["digestate"], W, "input - rejects - biogas mass")
    X("dig", "ws_gas", "outflow", "mass leaving as biogas", "Biogas (mass)", r["dig_gas"], W, "13 % of input mass")
    F("chp_w", "ash", "ws_bottom", "bottom ash", "Bottom ash", r["bottom"], W, "18 % of waste burned")
    F("chp_w", "landfill", "ws_fly", "fly ash and flue-gas cleaning residue", "Fly ash", r["fly"], W,
      "3.5 % of waste burned; reagent mass neglected")
    X("chp_w", "ws_flue", "outflow", "mass leaving as flue gas (carbon dioxide and water)", "Flue gas (mass)",
      r["flue"], W, "input - ashes; combustion air excluded on both sides")
    F("ash", "recyc", "ws_ash_metal", "metals recovered from bottom ash", "Ash metals", r["ash_metal"], W, "8 %")
    F("ash", "agg", "ws_ash_agg", "graded ash used as construction aggregate", "Ash aggregate", r["ash_agg"], W,
      "62 % (assumption; depends on permits)")
    F("ash", "landfill", "ws_ash_lf", "bottom ash fraction to landfill", "Ash to landfill", r["ash_landfill"], W,
      "30 %")
    F("haz", "landfill", "ws_haz_lf", "stabilised hazardous residues", "Hazardous residues", r["haz_landfill"], W,
      "10 t per 45 t treated")
    X("haz", "ws_haz_destroyed", "outflow", "hazardous waste destroyed or recovered", "Destroyed", r["haz_destroyed"],
      W, "input - residues")
    d.stock("landfill", "ws_landfill", "district waste and residues deposited since 1 January", "Deposited waste",
            0.0, r["landfill"], W, "counted from zero at the start of the period")
    d.capacity("vac", "throughput", r["vac_t"], "t/yr", "three inlet types; 60 t container capacity at terminals")
    if standalone:
        T("sub", "input", "District substation and low-voltage grid", "District substation", "energy")
        F("sub", "vac", "ws_ref_vac_el", "electricity for vacuum fans", "Vacuum fan power", r["vac_el"], "energy",
          "90 kWh per tonne collected (assumption)", ref=True)
