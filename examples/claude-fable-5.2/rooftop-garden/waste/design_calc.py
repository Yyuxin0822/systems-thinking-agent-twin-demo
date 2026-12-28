#!/usr/bin/env python3
"""Rooftop-garden food-waste composting system: weekly mass-balance simulation and export.

Run:  python3 design_calc.py            -> writes graph.json, ledger.json (final design, intake 4.75 t/yr)
      python3 design_calc.py --intake 4.70 --no-export   -> design iteration 1 (fails the goal)

All masses are wet (as-is) tonnes unless stated. Nitrogen is tracked in kg N. Electricity in kWh.
The accounting period is 52 operating weeks (year 1, started from empty vessels). A second year is
simulated only to obtain steady-state peak inventories for capacity checks (recorded in ledger.json
under "projections", because the DTDL model carries a single period).
"""
import argparse, json, math, os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
P = "rgw-"  # design-specific ID prefix

# ----------------------------------------------------------------------------- assumptions
A = {
 "goal_food_waste_diverted_t_per_year": dict(v=4.7, u="t/year", basis="stated in prompt"),
 "site_area_m2": dict(v=560.0, u="m2", basis="stated in prompt"),
 "n_cafes": dict(v=3, u="-", basis="stated in prompt"),
 "weeks_per_period": dict(v=52, u="weeks", basis="design choice: 52 operating weeks = accounting year"),
 "food_waste_delivered_t_per_year": dict(v=4.75, u="t/year", basis="design value after revision 1: goal 4.7 plus allowance for food lost with rejected contaminants (see README)"),
 "cafe_split": dict(v=[1/3, 1/3, 1/3], u="-", basis="assumption: equal shares, no cafe-level data given"),
 "contaminant_fraction_of_delivered": dict(v=0.02, u="t/t delivered", basis="assumption: source-separated back-of-house stream with staff training; typical 1-5 %"),
 "adhering_food_per_contaminant": dict(v=0.25, u="t food/t contaminant", basis="assumption: food stuck to/inside rejected packaging"),
 "receiving_buffer_days": dict(v=2.0, u="days", basis="design choice: caddies held <=2 days before loading (hot humid climate, odour/fly control)"),
 "fw_moisture": dict(v=0.75, u="t water/t wet", basis="typical cafe food waste incl. coffee grounds, 70-80 %"),
 "fw_C_dm": dict(v=0.48, u="t C/t DM", basis="typical food waste"),
 "fw_N_dm": dict(v=0.030, u="t N/t DM", basis="typical food waste, C:N ~ 14-18"),
 "garden_residue_t_per_year": dict(v=0.30, u="t/year", basis="assumption: 1.0 kg/m2/yr trimmings and spent crops x 300 m2 beds"),
 "gr_moisture": dict(v=0.80, u="t water/t wet", basis="typical fresh green residues"),
 "gr_C_dm": dict(v=0.45, u="t C/t DM", basis="typical green residues"),
 "gr_N_dm": dict(v=0.020, u="t N/t DM", basis="typical green residues"),
 "chip_moisture": dict(v=0.20, u="t water/t wet", basis="assumption: air-dry wood chips stored under cover in humid air"),
 "chip_C_dm": dict(v=0.50, u="t C/t DM", basis="typical wood"),
 "chip_N_dm": dict(v=0.003, u="t N/t DM", basis="typical wood chips with some bark/leaf"),
 "mix_moisture_target": dict(v=0.62, u="t water/t wet", basis="design setpoint within the 50-65 % composting window"),
 "moisture_after_vessel": dict(v=0.55, u="t water/t wet", basis="design setpoint at vessel discharge"),
 "moisture_finished": dict(v=0.45, u="t water/t wet", basis="design setpoint for cured, screenable compost"),
 "vessel_weeks": dict(v=4, u="weeks", basis="design choice: mean in-vessel retention"),
 "curing_weeks": dict(v=8, u="weeks", basis="design choice: covered curing"),
 "deg_fw_vessel": dict(v=0.50, u="fraction of initial DM", basis="assumption: food/green DM degraded in active phase"),
 "deg_fw_curing": dict(v=0.15, u="fraction of initial DM", basis="assumption: further food/green DM degraded in curing (total 65 %)"),
 "deg_chip_vessel": dict(v=0.10, u="fraction of initial DM", basis="assumption: wood degrades slowly"),
 "deg_chip_curing": dict(v=0.05, u="fraction of initial DM", basis="assumption"),
 "n_loss_vessel": dict(v=0.25, u="fraction of initial N", basis="assumption: gaseous N loss in active phase, typical 15-40 %"),
 "n_loss_curing": dict(v=0.05, u="fraction of initial N", basis="assumption"),
 "overs_fraction_of_chip_dm": dict(v=0.35, u="fraction", basis="assumption: share of remaining wood retained on 10 mm screen and recycled"),
 "chip_order_up_to_t": dict(v=0.20, u="t", basis="design choice: fresh-chip store topped up every 4 weeks (~6 weeks of use)"),
 "chip_delivery_interval_weeks": dict(v=4, u="weeks", basis="design choice"),
 "compost_application_interval_weeks": dict(v=4, u="weeks", basis="design choice: top-dress beds every 4 weeks (year-round growing season)"),
 "bed_area_m2": dict(v=300.0, u="m2", basis="assumption: 300 m2 growing beds of the 560 m2 roof; rest paths, seating, access, compost yard"),
 "stoich_O2_per_dm": dict(v=6*31.998/162.14, u="t O2/t DM degraded", basis="C6H10O5 + 6 O2 -> 6 CO2 + 5 H2O (cellulose surrogate)"),
 "stoich_CO2_per_dm": dict(v=6*44.009/162.14, u="t CO2/t DM degraded", basis="same stoichiometry"),
 "stoich_H2O_per_dm": dict(v=(162.14+6*31.998-6*44.009)/162.14, u="t H2O/t DM degraded", basis="same stoichiometry, closed by mass"),
 "electricity_fan_W": dict(v=40.0, u="W", basis="assumption: continuous exhaust fan through biofilter"),
 "electricity_drive_kW": dict(v=0.37, u="kW", basis="assumption: drum drive motor"),
 "electricity_drive_h_per_day": dict(v=1.0, u="h/day", basis="assumption: intermittent rotation"),
 "biofilter_media_t": dict(v=0.15, u="t", basis="assumption: ~0.3 m3 wood-chip/compost media, installed before the period, not replaced in period"),
}
def a(k): return A[k]["v"]

O2, CO2, H2O = a("stoich_O2_per_dm"), a("stoich_CO2_per_dm"), a("stoich_H2O_per_dm")

def simulate(intake, years=2):
    W = a("weeks_per_period")
    fw_week = intake / W
    cf = a("contaminant_fraction_of_delivered")
    contam_week = fw_week * cf / (1 - cf)
    adh_week = contam_week * a("adhering_food_per_contaminant")
    sorted_week = fw_week - adh_week
    buf = sorted_week * a("receiving_buffer_days") / 7.0
    gr_week = a("garden_residue_t_per_year") / W
    mt = a("mix_moisture_target")
    fwm, grm, chm, ovm = a("fw_moisture"), a("gr_moisture"), a("chip_moisture"), a("moisture_finished")
    VW, CW = a("vessel_weeks"), a("curing_weeks")

    flows = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))  # year -> key -> [t, kgN]
    def rec(y, key, m, n=0.0):
        flows[y][key][0] += m; flows[y][key][1] += n

    recv = dict(m=0.0, n=0.0)
    chips = dict(m=0.0, n=0.0)            # fresh chips in bulking store
    overs = dict(dm=0.0, m=0.0, n=0.0)    # recycled overs in bulking store
    vessel, curing = [], []
    store = dict(m=0.0, n=0.0)
    beds = dict(m=0.0, n=0.0)
    snaps, weekly = {}, []
    def mass(b): return b["fw"] + b["gr"] + b["ch"] + b["w"]
    def snapshot():
        return {
          "receiving": (recv["m"], recv["n"]),
          "bulking": (chips["m"] + overs["m"], chips["n"] + overs["n"]),
          "composter": (sum(mass(b) for b in vessel), sum(b["n"] for b in vessel)*1000),
          "curing": (sum(mass(b) for b in curing), sum(b["n"] for b in curing)*1000),
          "store": (store["m"], store["n"]),
          "beds": (beds["m"], beds["n"]),
        }
    snaps[0] = snapshot()
    mixlog = []

    def age(b, stage, y, src):
        if stage == "v":
            dfw, dch, dn, T = a("deg_fw_vessel")/VW, a("deg_chip_vessel")/VW, a("n_loss_vessel")/VW, VW
            m0, m1 = mt, a("moisture_after_vessel")
        else:
            dfw, dch, dn, T = a("deg_fw_curing")/CW, a("deg_chip_curing")/CW, a("n_loss_curing")/CW, CW
            m0, m1 = a("moisture_after_vessel"), a("moisture_finished")
        d = b["fw0"]*dfw + b["gr0"]*dfw + b["ch0"]*dch
        b["fw"] -= b["fw0"]*dfw; b["gr"] -= b["gr0"]*dfw; b["ch"] -= b["ch0"]*dch
        b["age"] += 1
        target = m0 + (m1 - m0) * b["age"] / T
        dm = b["fw"] + b["gr"] + b["ch"]
        w_target = dm * target / (1 - target)
        evap = b["w"] + d*H2O - w_target
        assert evap >= -1e-12, ("negative evaporation", stage, b["age"], evap)
        b["w"] = w_target
        nl = b["n0"] * dn; b["n"] -= nl
        rec(y, src+"_O2", d*O2); rec(y, src+"_CO2", d*CO2); rec(y, src+"_vap", evap); rec(y, src+"_Ngas", 0.0, nl*1000)

    for wk in range(1, years*W + 1):
        y = (wk - 1)//W + 1
        # 1 deliveries, sorting, rejects
        for i, s in enumerate(a("cafe_split")):
            rec(y, f"cafe{i}_food", fw_week*s, fw_week*s*(1-fwm)*a("fw_N_dm")*1000)
            rec(y, f"cafe{i}_contam", contam_week*s)
        nfw = (1-fwm)*a("fw_N_dm")*1000   # kg N per t food waste
        rec(y, "reject_contam", contam_week); rec(y, "reject_food", adh_week, adh_week*nfw)
        recv["m"] += sorted_week; recv["n"] += sorted_week*nfw
        f = recv["m"] - buf
        recv["m"] -= f; recv["n"] -= f*nfw
        rec(y, "recv_to_comp", f, f*nfw)
        # 2 garden residues
        g = gr_week; gn = g*(1-grm)*a("gr_N_dm")*1000
        rec(y, "beds_to_comp", g, gn); rec(y, "beds_growth", g)
        beds["n"] -= gn
        # 3 bulking: fresh-chip top-up, then use all recycled overs and solve chips for target moisture
        if (wk - 1) % a("chip_delivery_interval_weeks") == 0:
            d = a("chip_order_up_to_t") - chips["m"]
            dn = d*(1-chm)*a("chip_N_dm")*1000
            chips["m"] += d; chips["n"] += dn; rec(y, "chips_in", d, dn)
        o = overs["m"]
        x = ((fwm-mt)*f + (grm-mt)*g + (ovm-mt)*o) / (mt-chm)
        assert x >= 0 and x <= chips["m"] + 1e-12, ("chip store", wk, x, chips["m"])
        xn = x*(1-chm)*a("chip_N_dm")*1000
        chips["m"] -= x; chips["n"] -= xn
        rec(y, "bulk_chips", x, xn); rec(y, "bulk_overs", o, overs["n"])
        b = dict(fw=f*(1-fwm), gr=g*(1-grm), ch=x*(1-chm) + overs["dm"],
                 w=f*fwm + g*grm + x*chm + (o - overs["dm"]), n=(f*nfw + gn + xn + overs["n"])/1000, age=0)
        C = b["fw"]*a("fw_C_dm") + b["gr"]*a("gr_C_dm") + b["ch"]*a("chip_C_dm")
        mixlog.append(dict(week=wk, mass=mass(b), moisture=b["w"]/mass(b), CN=C/b["n"], chips=x, overs=o))
        overs = dict(dm=0.0, m=0.0, n=0.0)
        b["fw0"], b["gr0"], b["ch0"], b["n0"] = b["fw"], b["gr"], b["ch"], b["n"]
        # 4 ageing; curing first so a batch moved this week is not aged twice
        for c in curing: age(c, "c", y, "cur")
        vessel.append(b)
        for v in vessel: age(v, "v", y, "comp")
        peak_mid = snapshot()
        done = [c for c in curing if c["age"] >= CW]; curing = [c for c in curing if c["age"] < CW]
        for c in done:
            rec(y, "cur_to_screen", mass(c), c["n"]*1000)
            odm = c["ch"]*a("overs_fraction_of_chip_dm"); om = odm/(1-ovm); on = odm*a("chip_N_dm")*1000
            overs["dm"] += odm; overs["m"] += om; overs["n"] += on
            rec(y, "screen_overs", om, on)
            fm, fn = mass(c) - om, c["n"]*1000 - on
            store["m"] += fm; store["n"] += fn; rec(y, "screen_fines", fm, fn)
        out = [v for v in vessel if v["age"] >= VW]; vessel = [v for v in vessel if v["age"] < VW]
        for v in out:
            v["age"] = 0   # curing losses stay expressed as fractions of the initial DM and N
            rec(y, "comp_to_cur", mass(v), v["n"]*1000); curing.append(v)
        # 5 compost application
        if wk % a("compost_application_interval_weeks") == 2 and store["m"] > 0:
            rec(y, "store_to_beds", store["m"], store["n"])
            beds["m"] += store["m"]; beds["n"] += store["n"]; store = dict(m=0.0, n=0.0)
        s = snapshot(); weekly.append(dict(week=wk, end=s, mid=peak_mid))
        if wk % W == 0: snaps[y] = s
    return dict(flows=flows, snaps=snaps, weekly=weekly, mix=mixlog,
                fw_week=fw_week, contam_week=contam_week, adh_week=adh_week)

# ----------------------------------------------------------------------------- export
TWINS = [  # id, model, name, displayName, system, onsite
 ("site", "Process", "Rooftop garden site (560 m2 roof)", "Rooftop garden", "waste", None),
 ("cafe-a", "Input", "Partner cafe A kitchen (off-site, local)", "Cafe A", "waste", False),
 ("cafe-b", "Input", "Partner cafe B kitchen (off-site, local)", "Cafe B", "waste", False),
 ("cafe-c", "Input", "Partner cafe C kitchen (off-site, local)", "Cafe C", "waste", False),
 ("chip-depot", "Input", "Local arborist wood-chip depot (off-site)", "Wood-chip depot", "waste", False),
 ("building-panel", "Input", "Host building electrical distribution board (below roof, off-boundary)", "Building power panel", "electricity", False),
 ("receiving", "Process", "Receiving and sorting station: weigh scale, sorting table, 4 x 60 L sealed caddies", "Receiving station", "waste", True),
 ("bulking-store", "Process", "Covered bulking-agent bin, 1.2 m3 (fresh wood chips + recycled screen overs)", "Bulking-agent bin", "waste", True),
 ("composter", "Process", "Insulated in-vessel rotary drum composter, 1.6 m3 gross", "In-vessel composter", "waste", True),
 ("biofilter", "Process", "Exhaust biofilter box, 0.3 m3 wood-chip/compost media", "Exhaust biofilter", "waste", True),
 ("curing-bays", "Process", "Three covered rodent-proof curing bays, 3 x 0.8 m3", "Curing bays", "waste", True),
 ("screen", "Process", "10 mm compost screen (hand trommel)", "Compost screen", "waste", True),
 ("compost-store", "Process", "Lidded finished-compost bin, 0.75 m3", "Finished-compost bin", "waste", True),
 ("beds", "Output", "Rooftop garden growing beds, 300 m2", "Growing beds", "waste", True),
 ("landfill", "Output", "Municipal landfill via existing building general-waste collection (off-site)", "Municipal landfill", "waste", False),
]
CAP = {  # capacities and physical data used in checks
 "composter": dict(gross_m3=1.6, working_fill=0.70, bulk_density_t_m3=0.60, tare_t=0.50, footprint_m2=2.88),
 "curing-bays": dict(gross_m3=2.4, working_fill=0.85, bulk_density_t_m3=0.50, tare_t=0.12, footprint_m2=3.0),
 "bulking-store": dict(gross_m3=1.2, working_fill=0.90, bulk_density_t_m3=0.25, tare_t=0.05, footprint_m2=1.2),
 "compost-store": dict(gross_m3=0.75, working_fill=0.90, bulk_density_t_m3=0.60, tare_t=0.04, footprint_m2=1.0),
 "receiving": dict(gross_m3=0.24, working_fill=0.85, bulk_density_t_m3=0.60, tare_t=0.06, footprint_m2=3.0),
 "biofilter": dict(footprint_m2=1.0), "screen": dict(footprint_m2=1.5),
 "yard_circulation_m2": 8.0, "yard_area_limit_fraction_of_site": 0.05,
 "peaking_factor": 1.25,
 "assumed_roof_allowable_load_kPa": 4.8,
 "bed_application_cap_kg_m2_yr": 10.0,
 "available_N_cap_g_m2_yr": 20.0, "first_year_N_mineralisation_fraction": 0.15,
}

def export(sim, intake):
    F, S = sim["flows"][1], sim["snaps"]
    r6 = lambda v: round(float(v), 6); r4 = lambda v: round(float(v), 4)
    twins, rels, ledger_flows, ledger_stocks, ledger_ex = [], [], {}, {}, {}
    stock_of = {"receiving": ("receiving", "Sorted food waste awaiting loading", "Food waste buffer"),
                "bulking": ("bulking-store", "Bulking agent in store (fresh chips + overs)", "Bulking agent"),
                "composter": ("composter", "Composting mass in vessel", "Vessel contents"),
                "curing": ("curing-bays", "Compost in curing bays", "Curing compost"),
                "store": ("compost-store", "Screened finished compost in store", "Finished compost"),
                "beds": ("beds", "System compost in growing media net of biomass exchange (as-applied wet mass, cumulative)", "Compost in beds")}
    stocks = defaultdict(dict)
    for k, (tw, qn, dn) in stock_of.items():
        sid = f"{P}stk-{tw}-mass"
        stocks[tw][sid] = dict(quantityName=qn, displayName=dn, opening=r6(S[0][k][0]), closing=r6(S[1][k][0]), unit="t")
        ledger_stocks[sid] = dict(asset=P+tw, system="waste", openingAt="start of week 1", closingAt="end of week 52", basis="calculated (design_calc.py)")
        sidn = f"{P}stk-{tw}-n"
        nq = "Nitrogen in " + qn[0].lower() + qn[1:]
        if k == "beds": nq = "Net nitrogen added to growing media by the waste system (compost N in minus residue N out)"
        stocks[tw][sidn] = dict(quantityName=nq, displayName="N: " + dn, opening=r4(S[0][k][1]), closing=r4(S[1][k][1]), unit="kg")
        ledger_stocks[sidn] = dict(asset=P+tw, system="nitrogen", openingAt="start of week 1", closingAt="end of week 52", basis="calculated (design_calc.py)")
    bm = a("biofilter_media_t"); sid = f"{P}stk-biofilter-media"
    stocks["biofilter"][sid] = dict(quantityName="Biofilter media mass", displayName="Biofilter media", opening=bm, closing=bm, unit="t")
    ledger_stocks[sid] = dict(asset=P+"biofilter", system="waste", openingAt="start of week 1", closingAt="end of week 52", basis="assumption; media not replaced in period")

    M = {"Input": "dtmi:com:example:InputTwin;2", "Process": "dtmi:com:example:ProcessTwin;2", "Output": "dtmi:com:example:OutputTwin;2"}
    for tid, role, name, dn, system, onsite in TWINS:
        t = {"$dtId": P+tid, "$metadata": {"$model": M[role]}, "name": name, "displayName": dn, "system": system}
        if stocks.get(tid): t["stock"] = stocks[tid]
        twins.append(t)
        if onsite:
            rels.append({"$relationshipId": f"{P}rel-contains-{tid}", "$sourceId": P+"site", "$targetId": P+tid, "$relationshipName": "spatiallyContains"})
    rels.append({"$relationshipId": P+"rel-site-boundedby", "$sourceId": P+"site", "$targetId": P+"boundary", "$relationshipName": "boundedBy"})

    def link(src, dst, system, name, entries):
        """entries: list of (flowkey-suffix, quantityName, displayName, value, basis)"""
        unit = {"waste": "t/year", "nitrogen": "kg/year", "electricity": "kWh/year"}[system]
        tag = {"waste": "w", "nitrogen": "n", "electricity": "e"}[system]
        fl = {}
        for suf, qn, dn, val, basis in entries:
            fid = f"{P}flw-{tag}-{src}-{dst}-{suf}"
            assert len(dn) <= 30, dn
            fl[fid] = dict(quantityName=qn, displayName=dn, value=(r6(val) if system == "waste" else r4(val)), unit=unit)
            ledger_flows[fid] = dict(source=P+src, target=P+dst, system=system, period="52 weeks (accounting period)", basis=basis)
        if all(v["value"] == 0 for v in fl.values()): return
        rels.append({"$relationshipId": f"{P}rel-{tag}-{src}-{dst}", "$sourceId": P+src, "$targetId": P+dst,
                     "$relationshipName": "flowsTo", "name": name, "system": system, "flow": fl})
    def exch(tw, direction, system, suf, qn, dn, val, basis):
        unit = {"waste": "t/year", "nitrogen": "kg/year", "electricity": "kWh/year"}[system]
        rid = f"{P}exc-{tw}-{suf}"
        assert len(dn) <= 30, dn
        rels.append({"$relationshipId": rid, "$sourceId": P+"boundary", "$targetId": P+tw, "$relationshipName": "boundaryExchange",
                     "direction": direction, "system": system, "quantityName": qn, "displayName": dn,
                     "value": (r6(val) if system == "waste" else r4(val)), "unit": unit})
        ledger_ex[rid] = dict(asset=P+tw, direction=direction, system=system, period="52 weeks (accounting period)", basis=basis)

    calc = "calculated (design_calc.py weekly simulation)"
    for i, c in enumerate("abc"):
        link(f"cafe-{c}", "receiving", "waste", f"Cafe {c.upper()} source-separated organics delivery", [
            ("food", "Food waste delivered (wet mass)", "Food waste", F[f"cafe{i}_food"][0], "design intake x assumed equal split"),
            ("contam", "Contaminants delivered with food waste (packaging, stickers)", "Contaminants", F[f"cafe{i}_contam"][0], "assumed 2 % of delivered mass")])
        link(f"cafe-{c}", "receiving", "nitrogen", f"Cafe {c.upper()} nitrogen in food waste", [
            ("food", "Nitrogen in delivered food waste", "N in food waste", F[f"cafe{i}_food"][1], calc)])
    link("receiving", "landfill", "waste", "Sorting rejects to general waste and landfill", [
        ("contam", "Contaminants rejected at sorting", "Rejected contaminants", F["reject_contam"][0], calc),
        ("food", "Food waste adhering to rejected contaminants", "Food lost with rejects", F["reject_food"][0], calc)])
    link("receiving", "landfill", "nitrogen", "Nitrogen in rejects", [("food", "Nitrogen in food lost with rejects", "N in rejects", F["reject_food"][1], calc)])
    link("receiving", "composter", "waste", "Sorted food waste loaded to composter", [("food", "Sorted food waste loaded (wet mass)", "Sorted food waste", F["recv_to_comp"][0], calc)])
    link("receiving", "composter", "nitrogen", "Nitrogen in loaded food waste", [("food", "Nitrogen in sorted food waste", "N in sorted food", F["recv_to_comp"][1], calc)])
    link("beds", "composter", "waste", "Garden residues to composter", [("residue", "Garden trimmings and spent crops (wet mass)", "Garden residues", F["beds_to_comp"][0], "assumed 1.0 kg/m2/yr x 300 m2")])
    link("beds", "composter", "nitrogen", "Nitrogen in garden residues", [("residue", "Nitrogen in garden residues", "N in residues", F["beds_to_comp"][1], calc)])
    link("chip-depot", "bulking-store", "waste", "Fresh wood-chip deliveries", [("chips", "Fresh wood chips delivered (wet mass)", "Fresh wood chips", F["chips_in"][0], calc)])
    link("chip-depot", "bulking-store", "nitrogen", "Nitrogen in wood chips", [("chips", "Nitrogen in fresh wood chips", "N in wood chips", F["chips_in"][1], calc)])
    link("bulking-store", "composter", "waste", "Bulking agent to composter", [
        ("chips", "Fresh wood chips dosed to composter", "Wood chips dosed", F["bulk_chips"][0], calc),
        ("overs", "Recycled screen overs dosed to composter", "Recycled overs dosed", F["bulk_overs"][0], calc)])
    link("bulking-store", "composter", "nitrogen", "Nitrogen in bulking agent", [
        ("chips", "Nitrogen in dosed wood chips", "N in chips dosed", F["bulk_chips"][1], calc),
        ("overs", "Nitrogen in dosed recycled overs", "N in overs dosed", F["bulk_overs"][1], calc)])
    link("composter", "biofilter", "waste", "Composter exhaust to biofilter", [
        ("co2", "Carbon dioxide from aerobic degradation in vessel", "CO2 exhaust", F["comp_CO2"][0], calc),
        ("vapour", "Water vapour evaporated in vessel", "Water vapour exhaust", F["comp_vap"][0], "calculated by water-balance closure to the discharge moisture setpoint")])
    link("composter", "biofilter", "nitrogen", "Gaseous nitrogen in exhaust", [("ngas", "Gaseous nitrogen loss from vessel (NH3, N2, N2O; speciation not modelled)", "N gas exhaust", F["comp_Ngas"][1], calc)])
    link("composter", "curing-bays", "waste", "Active-phase compost to curing", [("compost", "Active-phase compost discharged (wet mass)", "Fresh compost", F["comp_to_cur"][0], calc)])
    link("composter", "curing-bays", "nitrogen", "Nitrogen in discharged compost", [("compost", "Nitrogen in active-phase compost", "N in fresh compost", F["comp_to_cur"][1], calc)])
    link("curing-bays", "screen", "waste", "Cured compost to screen", [("compost", "Cured compost to screening (wet mass)", "Cured compost", F["cur_to_screen"][0], calc)])
    link("curing-bays", "screen", "nitrogen", "Nitrogen in cured compost", [("compost", "Nitrogen in cured compost", "N in cured compost", F["cur_to_screen"][1], calc)])
    link("screen", "bulking-store", "waste", "Screen overs recycled as bulking agent", [("overs", "Screen overs returned to bulking bin (wet mass)", "Screen overs", F["screen_overs"][0], calc)])
    link("screen", "bulking-store", "nitrogen", "Nitrogen in screen overs", [("overs", "Nitrogen in screen overs", "N in overs", F["screen_overs"][1], calc)])
    link("screen", "compost-store", "waste", "Screened compost to store", [("fines", "Screened finished compost (wet mass)", "Screened compost", F["screen_fines"][0], calc)])
    link("screen", "compost-store", "nitrogen", "Nitrogen in screened compost", [("fines", "Nitrogen in screened compost", "N in screened compost", F["screen_fines"][1], calc)])
    link("compost-store", "beds", "waste", "Compost applied to growing beds", [("compost", "Finished compost applied to beds (wet mass)", "Compost applied", F["store_to_beds"][0], calc)])
    link("compost-store", "beds", "nitrogen", "Nitrogen applied to growing beds", [("compost", "Nitrogen in compost applied to beds", "N applied", F["store_to_beds"][1], calc)])
    kwh = (a("electricity_fan_W")/1000*24 + a("electricity_drive_kW")*a("electricity_drive_h_per_day")) * 7 * a("weeks_per_period")
    link("building-panel", "composter", "electricity", "Electricity to composter drive and fan", [("power", "Electricity supplied to drum drive and exhaust fan", "Electricity", kwh, "assumed 40 W fan continuous + 0.37 kW drive 1 h/day, 364 days")])
    exch("composter", "outflow", "electricity", "heat", "Electricity dissipated as heat from drive and fan", "Drive and fan heat", kwh, "all electricity ends as heat (no electrical storage)")
    exch("composter", "inflow", "waste", "o2", "Atmospheric oxygen consumed by degradation in vessel", "O2 uptake (vessel)", F["comp_O2"][0], calc)
    exch("biofilter", "outflow", "waste", "co2", "Carbon dioxide released to atmosphere via biofilter", "CO2 to air (biofilter)", F["comp_CO2"][0], calc)
    exch("biofilter", "outflow", "waste", "vapour", "Water vapour released to atmosphere via biofilter", "Vapour to air (biofilter)", F["comp_vap"][0], calc)
    exch("biofilter", "outflow", "nitrogen", "ngas", "Gaseous nitrogen released via biofilter (retention in media not modelled)", "N gas to air (biofilter)", F["comp_Ngas"][1], calc)
    exch("curing-bays", "inflow", "waste", "o2", "Atmospheric oxygen consumed by degradation in curing", "O2 uptake (curing)", F["cur_O2"][0], calc)
    exch("curing-bays", "outflow", "waste", "co2", "Carbon dioxide released from curing bays", "CO2 to air (curing)", F["cur_CO2"][0], calc)
    exch("curing-bays", "outflow", "waste", "vapour", "Water vapour evaporated from curing bays", "Vapour to air (curing)", F["cur_vap"][0], "calculated by water-balance closure to the finished moisture setpoint")
    exch("curing-bays", "outflow", "nitrogen", "ngas", "Gaseous nitrogen loss from curing bays", "N gas to air (curing)", F["cur_Ngas"][1], calc)
    exch("beds", "inflow", "waste", "growth", "Plant biomass growth leaving beds as residues (atmospheric carbon and irrigation water fixed in trimmings)", "Residue biomass growth", F["beds_growth"][0], "set equal to garden residue mass (assumption)")

    stock_ids = {sid: True for tw in stocks.values() for sid in tw}
    flow_ids = {fid: True for r in rels if r["$relationshipName"] == "flowsTo" for fid in r["flow"]}
    boundary = {"$dtId": P+"boundary", "$metadata": {"$model": "dtmi:com:example:SpatiotemporalBoundary;2"},
                "spaceExtent": "560 m2 rooftop garden (roof slab surface and everything on it), humid subtropical city; cafes, wood-chip depot, building power panel and landfill are outside",
                "period": "2027-01-04/2028-01-03", "isEnvironment": True,
                "stockIds": stock_ids, "flowIds": flow_ids,
                "boundarySystemDefinition": {"waste": {"flowUnit": "t/year", "stockUnit": "t", "flowToStockFactor": 1.0}}}
    twins.insert(0, boundary)
    model = json.load(open(os.path.join(HERE, "model.json")))
    graph = {"digitalTwinsFileInfo": {"fileVersion": "1.0.0"}, "digitalTwinsModels": model,
             "digitalTwinsGraph": {"digitalTwins": twins, "relationships": rels}}

    # steady-state projection (year 2) and peaks, for capacity checks
    wk2 = [w for w in sim["weekly"] if w["week"] > 52]
    peaks = {k: round(max(max(w["end"][k][0], w["mid"][k][0]) for w in wk2), 6) for k in stock_of}
    peaks_y1 = {k: round(max(max(w["end"][k][0], w["mid"][k][0]) for w in sim["weekly"] if w["week"] <= 52), 6) for k in stock_of}
    F2 = sim["flows"][2]
    mix1 = [m for m in sim["mix"] if m["week"] <= 52]
    ledger = {
      "meta": {"design": "Rooftop garden food-waste composting system", "idPrefix": P, "model": "dtmi:com:example:*;2 (bundled model.json)",
               "accountingPeriod": "2027-01-04/2028-01-03 (52 operating weeks, year 1, start-up from empty vessels)",
               "generatedBy": "design_calc.py", "intake_food_waste_t_per_year": intake},
      "systemUnits": {"waste": {"flowUnit": "t/year", "stockUnit": "t", "flowToStockFactor": 1.0, "note": "wet (as-is) mass; requested system, also in boundarySystemDefinition"},
                      "nitrogen": {"flowUnit": "kg/year", "stockUnit": "kg", "flowToStockFactor": 1.0, "note": "supporting system: total N"},
                      "electricity": {"flowUnit": "kWh/year", "stockUnit": "kWh", "flowToStockFactor": 1.0, "note": "supporting system; no electrical stock"}},
      "assumptions": {k: {"value": v["v"], "unit": v["u"], "basis": v["basis"]} for k, v in A.items()},
      "capacities": CAP,
      "stocks": ledger_stocks, "flows": ledger_flows, "exchanges": ledger_ex,
      "graphValues": {"stocks": {sid: {"opening": s["opening"], "closing": s["closing"], "unit": s["unit"]} for tw in stocks.values() for sid, s in tw.items()},
                      "flows": {fid: {"value": f["value"], "unit": f["unit"]} for r in rels if r["$relationshipName"] == "flowsTo" for fid, f in r["flow"].items()},
                      "exchanges": {r["$relationshipId"]: {"value": r["value"], "unit": r["unit"], "direction": r["direction"]} for r in rels if r["$relationshipName"] == "boundaryExchange"}},
      "recipe": {"weeks": len(mix1), "moisture_min": round(min(m["moisture"] for m in mix1), 4), "moisture_max": round(max(m["moisture"] for m in mix1), 4),
                 "CN_min": round(min(m["CN"] for m in mix1), 2), "CN_max": round(max(m["CN"] for m in mix1), 2),
                 "weekly_batch_mass_t_mean": round(sum(m["mass"] for m in mix1)/len(mix1), 6)},
      "projections": {"note": "Year-2 (steady-state) values from the same simulation. Not in graph.json: the model carries one period (schema limitation SL-1).",
                      "peak_stock_t_year2": peaks, "peak_stock_t_year1": peaks_y1,
                      "year2_flows_t_per_year": {k: round(v[0], 6) for k, v in sorted(F2.items())},
                      "year2_flows_kgN_per_year": {k: round(v[1], 4) for k, v in sorted(F2.items()) if v[1]},
                      "year2_closing_stock_t": {k: round(v[0], 6) for k, v in sim["snaps"][2].items()}},
      "unresolved": [
        {"id": "UNR-1", "asset": P+"beds", "direction": "outflow", "system": "waste", "quantity": "In-bed mineralisation of applied compost (CO2, water) after application", "unit": "t/year", "reason": "No site soil data or decay model; bed stock is reported as cumulative as-applied mass. Bed balance is complete only on that basis."},
        {"id": "UNR-2", "asset": P+"beds", "direction": "outflow", "system": "nitrogen", "quantity": "Nitrogen exported in harvested crops, leached to roof drainage or denitrified", "unit": "kg/year", "reason": "Crop plan, irrigation and drainage data not given; bed N stock is net N added by the waste system, not soil N. N-loading check is partial."},
        {"id": "UNR-3", "asset": P+"cafe-a, "+P+"cafe-b, "+P+"cafe-c", "direction": "outflow", "system": "waste", "quantity": "Cafe food waste not captured by this system (still to general waste)", "unit": "t/year", "reason": "Total cafe generation not given; supply of 4.75 t/year is assumed available, not verified."},
        {"id": "UNR-4", "asset": P+"composter, "+P+"curing-bays", "direction": "outflow", "system": "waste", "quantity": "Methane and nitrous oxide share of gaseous losses", "unit": "t/year", "reason": "Gas speciation not modelled; carbon loss is booked entirely as CO2 and N loss as total N."},
        {"id": "UNR-5", "asset": P+"site", "direction": "n/a", "system": "structure", "quantity": "Allowable superimposed load of the roof slab under the compost yard", "unit": "kPa", "reason": "No structural data; 4.8 kPa assumed. Structural check is provisional until an engineer confirms."},
        {"id": "UNR-6", "asset": P+"receiving", "direction": "inflow", "system": "transport", "quantity": "Energy and labour for hand-cart/cargo-bike collection and lift trips", "unit": "kWh/year, h/year", "reason": "Cafe distances and building access not given."},
        {"id": "UNR-7", "asset": P+"composter", "direction": "outflow", "system": "waste", "quantity": "Leachate export", "unit": "t/year", "reason": "Design returns drum condensate/leachate to the feed (closed sump), so net export is taken as none by design; not quantified separately from the vessel stock."}],
      "schemaLimitations": [
        {"id": "SL-1", "limitation": "Model has one period per boundary and no time series; start-up vs steady-state years and weekly peaks cannot be stored in the graph.", "handling": "Year 1 exported; year-2 values and peaks in ledger.projections."},
        {"id": "SL-2", "limitation": "Stock and flow records have no fields for composition (moisture, C, N fractions), capacity, evidence or uncertainty.", "handling": "Recorded in ledger.assumptions and ledger.capacities; nitrogen exported as its own system."},
        {"id": "SL-3", "limitation": "Stock records carry no system field; nitrogen stocks sit beside mass stocks on the same twin.", "handling": "ledger.stocks maps each stockId to its system and unit."}],
    }
    json.dump(graph, open(os.path.join(HERE, "graph.json"), "w"), indent=2)
    json.dump(ledger, open(os.path.join(HERE, "ledger.json"), "w"), indent=2)
    return graph, ledger

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--intake", type=float, default=a("food_waste_delivered_t_per_year"))
    ap.add_argument("--no-export", action="store_true")
    args = ap.parse_args()
    sim = simulate(args.intake)
    F = sim["flows"][1]
    delivered = sum(F[f"cafe{i}_food"][0] for i in range(3))
    diverted = delivered - F["reject_food"][0]
    print(f"intake (food waste delivered)      {delivered:.4f} t/yr")
    print(f"contaminants delivered             {F['reject_contam'][0]:.4f} t/yr")
    print(f"food lost to landfill with rejects {F['reject_food'][0]:.4f} t/yr")
    print(f"FOOD WASTE DIVERTED FROM LANDFILL  {diverted:.4f} t/yr  (goal 4.7) -> {'MET' if diverted >= 4.7 else 'NOT MET'}")
    for k in sorted(F): print(f"  {k:16s} {F[k][0]:10.5f} t  {F[k][1]:9.3f} kgN")
    print("closing stocks year 1:", {k: round(v[0], 4) for k, v in sim["snaps"][1].items()})
    if not args.no_export:
        export(sim, args.intake); print("wrote graph.json, ledger.json")
