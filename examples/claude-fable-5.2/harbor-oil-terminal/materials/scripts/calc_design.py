#!/usr/bin/env python3
"""Design calculation for the harbor oil terminal materials system.

Single source of truth for every number in graph.json / ledger.json / README.md.
Run:  python3 scripts/calc_design.py   (writes calc_results.json next to the graph)
All masses are tonnes (t) as weighed at the point of generation; flows are totals
over the 24-month boundary period (t/period).
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "calc_results.json")

GOAL_T = 20100.0            # stated goal: construction waste diverted from landfill
SITE_M2 = 26000.0           # 2.6 ha

# ----------------------------------------------------------------- assumptions
A = dict(
    rho_concrete=2.4, rho_asphalt=2.35, rho_steel=7.85,          # t/m3
    # existing terminal (assumed inventory, to be confirmed by pre-demolition audit)
    bund_area_m2=9000, bund_floor_thk=0.25, bund_wall_len=600, bund_wall_h=1.5, bund_wall_thk=0.3,
    big_tanks=4, big_d=20, big_h=14, big_plate=0.008, big_pad_d=21, big_pad_thk=0.6,
    small_tanks=4, small_d=12, small_h=10, small_plate=0.007, small_pad_d=13, small_pad_thk=0.5,
    tank_steel_extras=1.15,       # stairs, wind girders, nozzles, roof structure
    hardstand_m2=9500, hardstand_thk=0.30,
    asphalt_m2=3000, asphalt_thk=0.10,
    pits_trenches_m3=900,         # separator pits, pipe trenches, gantry foundations
    pipework_gantry_steel_t=250,
    bldg_masonry_concrete_t=1550, bldg_steel_t=90, bldg_timber_t=40, bldg_mixed_t=120, bldg_acm_t=25,
    quay_apron_m2=2000, bldg_footprint_m2=1200, unpaved_m2=1300,
    new_build_waste_kg_m2=15,     # park construction waste per m2 of site
    # oil staining
    stained_bund_m2=2700, stained_pits_m2=300, scabble_depth=0.025, pit_wall_thk=0.30,
    # processing
    rebar_frac_slab=40/2400, rebar_frac_struct=80/2400, rebar_frac_bldg=0.025,
    magnet_recovery=0.95, crusher_residue_frac=0.01,
    slab_salvage_cut_t=520, slab_salvage_offcut_t=20,
    steel_reuse_t=60, steel_residue_frac=0.02,
    mrf_rec_timber=0.90, mrf_rec_mixed=0.60, mrf_rec_newbuild=0.80,
    coarse_fraction_achievable=0.55,   # share of jaw-crusher output >20 mm (assumed)
    crusher_tph=150, crusher_util=0.60, shift_h=8, workdays_month=22, rain_loss=0.35,
    # park sinks
    planted_m2=15000, paved_m2=6000, wetland_m2=2000, pavilion_m2=1000,
    quay_len=200, buffer_w=15, apron_w=10, paved_in_buffer_m2=500,
    capbreak_thk=0.30, capbreak_rho=1.8,
    subbase_thk=0.25, subbase_rho=2.1,
    landform_m3=3000, landform_rho=2.0,
    gabion_len=400, gabion_w=0.5, gabion_h=1.0, gabion_rho=1.5,
    # logistics / SEE
    truck_payload=20, yard_m2=5000, pile_h=4.0, pile_fill=0.5, pile_rho=1.5, plant_pad_m2=400,
    d_landfill_km=40, d_quarry_km=50, d_mill_km=60, d_asphalt_km=25, d_recycler_km=20, d_mrf_km=20, d_haz_km=120,
    ef_truck=0.10,            # kg CO2e per t.km, laden, incl. empty return (assumed)
    ef_virgin_agg=5.0, ef_rca=2.5,   # kg CO2e/t production (assumed)
    c_landfill=65, c_crush=9, c_virgin=22, c_scabble_m2=30, c_haz=300, c_saw=60, c_steel_rev=250,  # USD, illustrative
)

def r(x): return float(round(x))

def inventory(a, scale=1.0):
    """In-situ mass by asset and material at the opening of the period (t)."""
    c = a["rho_concrete"]
    pad = lambda n, d, t: n * math.pi / 4 * d * d * t * c
    tank = lambda n, d, h, p: n * (math.pi * d * h + 2 * math.pi / 4 * d * d) * p * a["rho_steel"] * a["tank_steel_extras"]
    inv = {
        "tankfarm": {
            "concrete": pad(a["big_tanks"], a["big_pad_d"], a["big_pad_thk"]) + pad(a["small_tanks"], a["small_pad_d"], a["small_pad_thk"])
                        + a["bund_area_m2"] * a["bund_floor_thk"] * c + a["bund_wall_len"] * a["bund_wall_h"] * a["bund_wall_thk"] * c,
            "steel": tank(a["big_tanks"], a["big_d"], a["big_h"], a["big_plate"]) + tank(a["small_tanks"], a["small_d"], a["small_h"], a["small_plate"]),
        },
        "yard": {
            "concrete": a["hardstand_m2"] * a["hardstand_thk"] * c + a["pits_trenches_m3"] * c,
            "asphalt": a["asphalt_m2"] * a["asphalt_thk"] * a["rho_asphalt"],
            "steel": a["pipework_gantry_steel_t"],
        },
        "buildings": {
            "concrete": a["bldg_masonry_concrete_t"], "steel": a["bldg_steel_t"], "timber": a["bldg_timber_t"],
            "mixed": a["bldg_mixed_t"], "acm": a["bldg_acm_t"],
        },
    }
    inv = {k: {m: r(v * scale) for m, v in d.items()} for k, d in inv.items()}
    # concrete sub-classes needed for rebar content
    slab_tf = a["bund_area_m2"] * a["bund_floor_thk"] * c * scale
    slab_yd = a["hardstand_m2"] * a["hardstand_thk"] * c * scale
    inv["_slab"] = {"tankfarm": slab_tf, "yard": slab_yd}
    return inv

def design(a, scale=1.0, scabble=True, segregate=True):
    inv = inventory(a, scale)
    c = a["rho_concrete"]
    f = {}   # flows, keyed (src, dst, material)
    new_build = r(SITE_M2 * a["new_build_waste_kg_m2"] / 1000)
    f[("supplier", "compound", "newbuild")] = new_build
    # --- oil-stained concrete
    if scabble:   # remove only the stained surface skin
        haz_tf = r(a["stained_bund_m2"] * a["scabble_depth"] * c * scale)
        haz_yd = r(a["stained_pits_m2"] * a["scabble_depth"] * c * scale)
    else:         # iteration A: whole stained element consigned as hazardous
        haz_tf = r(a["stained_bund_m2"] * a["bund_floor_thk"] * c * scale)
        haz_yd = r(a["stained_pits_m2"] * a["pit_wall_thk"] * c * scale)
    f[("tankfarm", "haz", "stained_concrete")] = haz_tf
    f[("yard", "haz", "stained_concrete")] = haz_yd
    f[("buildings", "haz", "acm")] = inv["buildings"]["acm"]
    # --- concrete routing
    cut = a["slab_salvage_cut_t"] if segregate else 0.0
    off = a["slab_salvage_offcut_t"] if segregate else 0.0
    feed_tf = inv["tankfarm"]["concrete"] - haz_tf
    feed_yd = inv["yard"]["concrete"] - haz_yd - cut
    feed_b = inv["buildings"]["concrete"]
    f[("tankfarm", "crusher", "concrete")] = feed_tf
    f[("yard", "crusher", "concrete")] = feed_yd
    f[("buildings", "crusher", "concrete")] = feed_b
    if cut:
        f[("yard", "salvage", "concrete_slab")] = cut
        f[("salvage", "crusher", "concrete")] = off
        f[("salvage", "features", "concrete_slab")] = cut - off
    feed = feed_tf + feed_yd + feed_b + off
    # rebar content: slab share of each source at slab rate, remainder at structural rate
    slab_share_tf = min(1.0, inv["_slab"]["tankfarm"] / inv["tankfarm"]["concrete"])
    slab_share_yd = min(1.0, inv["_slab"]["yard"] / inv["yard"]["concrete"])
    mix = lambda s: s * a["rebar_frac_slab"] + (1 - s) * a["rebar_frac_struct"]
    rebar = r(a["magnet_recovery"] * (feed_tf * mix(slab_share_tf) + (feed_yd + off) * mix(slab_share_yd) + feed_b * a["rebar_frac_bldg"]))
    residue = r(a["crusher_residue_frac"] * feed)
    rca = feed - rebar - residue
    f[("crusher", "mill", "rebar")] = rebar
    f[("crusher", "landfill", "crusher_residue")] = residue
    # --- park sinks (geometric capacity, t)
    buffer_m2 = a["quay_len"] * a["buffer_w"]
    planted_in_buffer = buffer_m2 - a["quay_len"] * a["apron_w"]
    cap = {
        "capbreak": r((a["planted_m2"] - planted_in_buffer) * a["capbreak_thk"] * a["capbreak_rho"]),
        "subbase": r((a["paved_m2"] - a["paved_in_buffer_m2"]) * a["subbase_thk"] * a["subbase_rho"]),
        "landform": r(a["landform_m3"] * a["landform_rho"]),
        "gabion": r(a["gabion_len"] * a["gabion_w"] * a["gabion_h"] * a["gabion_rho"]),
    }
    # allocation priority: recycling-grade layers first, backfill last
    left = rca
    placed = {}
    for k in ("capbreak", "subbase", "gabion", "landform"):
        placed[k] = min(cap[k], left); left -= placed[k]
    f[("crusher", "capbreak", "rca_coarse")] = placed["capbreak"]
    f[("crusher", "subbase", "rca_graded")] = placed["subbase"]
    f[("crusher", "gabion", "rca_oversize")] = placed["gabion"]
    f[("crusher", "landform", "rca_fill")] = placed["landform"]
    f[("crusher", "recycler", "rca_surplus")] = left
    # --- steel
    steel_in = {k: inv[k]["steel"] for k in ("tankfarm", "yard", "buildings")}
    for k, v in steel_in.items():
        f[(k, "decon", "steel")] = v
    st = sum(steel_in.values())
    st_res = r(a["steel_residue_frac"] * st)
    st_reuse = a["steel_reuse_t"] if segregate else 0.0
    f[("decon", "haz", "steel_residue")] = st_res
    if st_reuse:
        f[("decon", "features", "steel_plate")] = st_reuse
    f[("decon", "mill", "steel_scrap")] = st - st_res - st_reuse
    # --- asphalt, timber, mixed, new-build waste
    f[("yard", "asphaltplant", "asphalt")] = inv["yard"]["asphalt"]
    f[("buildings", "compound", "timber")] = inv["buildings"]["timber"]
    f[("buildings", "compound", "mixed")] = inv["buildings"]["mixed"]
    if segregate:
        f[("compound", "mrf", "timber")] = inv["buildings"]["timber"]
        f[("compound", "mrf", "mixed")] = inv["buildings"]["mixed"]
        f[("compound", "mrf", "newbuild")] = new_build
        mrf_res = r(inv["buildings"]["timber"] * (1 - a["mrf_rec_timber"]) + inv["buildings"]["mixed"] * (1 - a["mrf_rec_mixed"])
                    + new_build * (1 - a["mrf_rec_newbuild"]))
        f[("mrf", "landfill", "mrf_residue")] = mrf_res
    else:         # iteration A: one mixed skip stream straight to landfill
        f[("compound", "landfill", "mixed_unsorted")] = inv["buildings"]["timber"] + inv["buildings"]["mixed"] + new_build
        mrf_res = 0.0
    f = {k: float(v) for k, v in f.items() if v > 0}
    # --- accounting
    gen = sum(sum(v for m, v in inv[k].items()) for k in ("tankfarm", "yard", "buildings")) + new_build
    S = lambda dst: sum(v for (s, d, m), v in f.items() if d == dst)
    landfill = S("landfill")
    haz = S("haz")
    onsite = sum(S(k) for k in ("capbreak", "subbase", "gabion", "landform", "features"))
    offsite_rec = S("mill") + S("asphaltplant") + S("recycler") + (S("mrf") - mrf_res)
    diverted = onsite + offsite_rec
    backfill = placed["landform"]
    coarse_needed = (placed["capbreak"] + placed["gabion"]) / rca
    return dict(inv=inv, flows=f, cap=cap, placed=placed, new_build=new_build, feed=feed, rca=rca, rebar=rebar,
                generated=gen, non_haz_generated=gen - haz, landfill=landfill, haz=haz, diverted=diverted,
                onsite=onsite, offsite_rec=offsite_rec, backfill=backfill, surplus=left,
                diversion_rate=diverted / (gen - haz), onsite_share=onsite / diverted,
                nonbackfill_share=1 - backfill / diverted, coarse_needed=coarse_needed,
                closure=gen - diverted - landfill - haz)

def schedule(a, d):
    """Monthly stockpile simulation at the crushing yard (months 1..24)."""
    feed = d["feed"]
    demo = {m: feed / 6 for m in range(3, 9)}                    # demolition months 3-8
    cap_month = a["crusher_tph"] * a["crusher_util"] * a["shift_h"] * a["workdays_month"] * (1 - a["rain_loss"])
    out_frac = (feed - d["rebar"] - d["flows"][("crusher", "landfill", "crusher_residue")]) / feed
    pl = d["placed"]
    plan = {}
    def spread(total, months):
        for m in months: plan[m] = plan.get(m, 0) + total / len(months)
    spread(pl["landform"], range(5, 10)); spread(d["surplus"], range(6, 10))
    spread(pl["capbreak"], range(9, 13)); spread(pl["subbase"], range(11, 15)); spread(pl["gabion"], [12])
    fs = ps = 0.0; rows = []; peak = 0.0; short = 0.0
    for m in range(1, 25):
        fs += demo.get(m, 0)
        crushed = min(fs, cap_month) if 4 <= m <= 10 else 0.0
        fs -= crushed; ps += crushed * out_frac
        want = plan.get(m, 0); take = min(want, ps); short += want - take; ps -= take
        peak = max(peak, fs + ps)
        rows.append(dict(month=m, feed_stock_t=round(fs), product_stock_t=round(ps), crushed_t=round(crushed)))
    area = peak / a["pile_rho"] / (a["pile_h"] * a["pile_fill"]) + a["plant_pad_m2"]
    return dict(rows=rows, peak_stock_t=round(peak), yard_area_needed_m2=round(area), crusher_capacity_t_month=round(cap_month),
                peak_month_demand_t=round(max(demo.values())), placement_shortfall_t=round(short, 1),
                end_feed_t=round(fs, 3), end_product_t=round(ps, 3))

def see(a, d, dA):
    f = d["flows"]; S = lambda dst: sum(v for (s, dd, m), v in f.items() if dd == dst)
    pay = a["truck_payload"]
    rca_on = sum(d["placed"].values())
    base_tkm = d["generated"] * a["d_landfill_km"] + rca_on * a["d_quarry_km"]
    des_tkm = (S("mill") * a["d_mill_km"] + S("asphaltplant") * a["d_asphalt_km"] + S("recycler") * a["d_recycler_km"]
               + S("mrf") * a["d_mrf_km"] + S("haz") * a["d_haz_km"] + f[("crusher", "landfill", "crusher_residue")] * a["d_landfill_km"])
    off_t = sum(S(k) for k in ("mill", "asphaltplant", "recycler", "mrf", "haz")) + f[("crusher", "landfill", "crusher_residue")]
    base_loads = math.ceil(d["generated"] / pay) + math.ceil(rca_on / pay)
    des_loads = math.ceil(off_t / pay) + math.ceil(d["new_build"] / pay) * 0
    co2_base = (base_tkm * a["ef_truck"] + rca_on * a["ef_virgin_agg"]) / 1000
    co2_des = (des_tkm * a["ef_truck"] + d["rca"] * a["ef_rca"]) / 1000
    stained_m2 = a["stained_bund_m2"] + a["stained_pits_m2"]
    cost_base = d["generated"] * a["c_landfill"] + rca_on * a["c_virgin"]
    cost_des = (d["feed"] * a["c_crush"] + stained_m2 * a["c_scabble_m2"] + S("haz") * a["c_haz"] + a["slab_salvage_cut_t"] * a["c_saw"]
                + d["landfill"] * a["c_landfill"] - S("mill") * a["c_steel_rev"])
    return dict(baseline_tkm=round(base_tkm), design_tkm=round(des_tkm), baseline_truck_loads=base_loads, design_truck_loads=des_loads,
                transport_co2e_t_baseline=round(co2_base, 1), transport_co2e_t_design=round(co2_des, 1),
                co2e_avoided_t=round(co2_base - co2_des, 1), cost_baseline_usd=round(cost_base), cost_design_usd=round(cost_des),
                cost_saving_usd=round(cost_base - cost_des), virgin_aggregate_displaced_t=rca_on)

def breakeven(a):
    lo, hi = 0.5, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if design(a, scale=mid)["diverted"] >= GOAL_T: hi = mid
        else: lo = mid
    return hi

def main():
    dA = design(A, scabble=False, segregate=False)      # iteration A (baseline design)
    dB = design(A)                                      # iteration B (adopted)
    sch = schedule(A, dB)
    sens = {str(s): round(design(A, scale=s)["diverted"]) for s in (0.90, 0.95, 1.0, 1.05, 1.10)}
    be = breakeven(A)
    areas = dict(existing=A["bund_area_m2"] + A["hardstand_m2"] + A["asphalt_m2"] + A["quay_apron_m2"] + A["bldg_footprint_m2"] + A["unpaved_m2"],
                 park=A["planted_m2"] + A["paved_m2"] + A["wetland_m2"] + A["pavilion_m2"] + A["quay_len"] * A["apron_w"])
    def pack(d):
        o = {k: v for k, v in d.items() if k not in ("flows", "inv")}
        o["flows"] = [dict(src=s, dst=t, material=m, t=v) for (s, t, m), v in d["flows"].items()]
        o["inventory"] = {k: v for k, v in d["inv"].items() if not k.startswith("_")}
        return o
    res = dict(goal_t=GOAL_T, site_m2=SITE_M2, assumptions=A, iteration_A=pack(dA), iteration_B=pack(dB), schedule=sch,
               see=see(A, dB, dA), sensitivity_diverted_t_by_arisings_scale=sens, breakeven_arisings_scale=round(be, 4), areas_m2=areas)
    json.dump(res, open(OUT, "w"), indent=1)
    for n, d in (("A", dA), ("B", dB)):
        print(f"iter {n}: generated {d['generated']:.0f}  diverted {d['diverted']:.0f}  landfill {d['landfill']:.0f}  haz {d['haz']:.0f}"
              f"  rate {d['diversion_rate']:.3f}  onsite {d['onsite_share']:.3f}  non-backfill {d['nonbackfill_share']:.3f}  closure {d['closure']:.3f}")
    print("B: feed", dB["feed"], "rca", dB["rca"], "rebar", dB["rebar"], "placed", dB["placed"], "cap", dB["cap"], "surplus", dB["surplus"], "coarse", round(dB["coarse_needed"], 3))
    print("schedule", {k: v for k, v in sch.items() if k != "rows"})
    print("see", res["see"]); print("sens", sens, "breakeven", be, "areas", areas)

if __name__ == "__main__":
    main()
