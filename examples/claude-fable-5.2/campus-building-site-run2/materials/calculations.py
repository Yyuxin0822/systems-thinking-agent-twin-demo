"""Materials system - campus building (3,400 m2 GFA) on a 0.5 ha site, humid subtropical climate.

Run:  python3 calculations.py   (writes graph.json, ledger.json, calculations.json, figures, design-report.pdf)
Quantities and carbon factors are labelled assumptions (early-design take-off), not a bill of quantities or EPD data.
"""
import json, os
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from emm_tools import Design, build_report

HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)

GFA = 3400.0
# category: supplier twin, incorporated t in building / in site works, waste share of delivered mass,
#           A1-A3 factor (tCO2e per t delivered), haul distance km, waste routing (fractions sum to 1)
CATS = {
    "concrete": dict(label="Low-carbon concrete (50 % cement replacement)", sup="readymix", bldg=1650.0, sitew=100.0, waste=0.03, ef=0.075, km=30,
                     route=dict(recycler=0.97, landfill=0.03)),
    "aggregate": dict(label="Recycled crushed aggregate (sub-base, paving base)", sup="recycler", bldg=0.0, sitew=850.0, waste=0.02, ef=0.005, km=30,
                      route=dict(recycler=1.0)),
    "timber": dict(label="Mass timber (CLT floors, glulam frame, canopy)", sup="timber", bldg=370.0, sitew=14.0, waste=0.02, ef=0.25, km=600,
                   route=dict(sitew=0.50, mrf=0.45, landfill=0.05)),
    "steel": dict(label="Steel (recycled rebar, connectors, sections)", sup="steel", bldg=90.0, sitew=5.0, waste=0.02, ef=0.87, km=400,
                  route=dict(steel=1.0)),
    "envelope": dict(label="Envelope (timber-frame walls, wood-fibre insulation, cladding, glazing)", sup="products", bldg=190.0, sitew=0.0, waste=0.05, ef=1.15, km=500,
                     route=dict(products=0.60, mrf=0.30, landfill=0.10)),
    "fitout": dict(label="Interior fit-out (partitions, finishes, ceilings, joinery)", sup="products", bldg=150.0, sitew=0.0, waste=0.08, ef=0.90, km=500,
                   route=dict(products=0.50, mrf=0.38, landfill=0.12)),
    "services": dict(label="Building services (heat pumps, ducts, pipes, cables)", sup="products", bldg=60.0, sitew=0.0, waste=0.03, ef=3.20, km=500,
                     route=dict(steel=0.70, mrf=0.20, landfill=0.10)),
    "pv": dict(label="PV arrays, mounting and battery (220 kWp, 200 kWh)", sup="products", bldg=16.0, sitew=6.0, waste=0.01, ef=6.18, km=500,
               route=dict(products=1.0)),
    "waterinfra": dict(label="Water infrastructure (precast cistern, tanks, pipework)", sup="products", bldg=0.0, sitew=75.0, waste=0.02, ef=0.18, km=500,
                       route=dict(recycler=0.90, landfill=0.10)),
    "reclaimed": dict(label="Reclaimed components (brick paving, doors, raised floor, joinery)", sup="salvage", bldg=40.0, sitew=70.0, waste=0.05, ef=0.02, km=50,
                      route=dict(recycler=0.90, landfill=0.10)),
}
A = dict(gfa_m2=GFA, packaging_t=12.0, packaging_route=dict(products=0.70, mrf=0.25, landfill=0.05), packaging_ef=0.0,
         truck_tco2e_per_tkm=0.00011, site_energy_kwh_m2=15.0, grid_tco2e_per_mwh=0.40, waste_handling_tco2e_per_t=0.02,
         excavated_soil_t=1400.0, baseline_kgco2e_m2=600.0,
         biogenic_tco2_per_t_timber=0.5 * 0.88 * 44 / 12,     # 50 % carbon in dry wood, 12 % moisture
         recycled_content=dict(aggregate=1.0, reclaimed=1.0, steel=0.90, concrete=0.10, timber=0.0, envelope=0.15, fitout=0.20, services=0.20, pv=0.05, waterinfra=0.10),
         offset_split=dict(biochar=0.30, forest=0.70), target_diversion=0.92,
         construction_months=18)
DEST_ONSITE = {"sitew"}
for k, v in CATS.items():
    v["inc"] = v["bldg"] + v["sitew"]
    v["delivered"] = v["inc"] / (1 - v["waste"])
    v["wasted"] = v["delivered"] - v["inc"]
    v["a13"] = v["delivered"] * v["ef"]
    v["a4"] = v["delivered"] * v["km"] * A["truck_tco2e_per_tkm"]
    assert abs(sum(v["route"].values()) - 1) < 1e-9
pack = A["packaging_t"]
pack_a4 = pack * 500 * A["truck_tco2e_per_tkm"]
inc_bldg = sum(v["bldg"] for v in CATS.values())
inc_sitew = sum(v["sitew"] for v in CATS.values())
delivered = sum(v["delivered"] for v in CATS.values()) + pack
# waste routing
waste_to = defaultdict(float)
waste_by_cat = {}
for k, v in CATS.items():
    for d, f in v["route"].items():
        waste_to[d] += v["wasted"] * f
    waste_by_cat[k] = {d: v["wasted"] * f for d, f in v["route"].items()}
for d, f in A["packaging_route"].items():
    waste_to[d] += pack * f
waste_by_cat["packaging"] = {d: pack * f for d, f in A["packaging_route"].items()}
waste_total = sum(waste_to.values())
landfill = waste_to["landfill"]
diversion = 1 - landfill / waste_total
inert = CATS["concrete"]["wasted"] + CATS["aggregate"]["wasted"]
inert_landfill = waste_by_cat["concrete"].get("landfill", 0)
diversion_ex_inert = 1 - (landfill - inert_landfill) / (waste_total - inert)
landfill_double = min(1.0, 2 * landfill / waste_total)
diversion_stress = 1 - landfill_double
reuse_onsite = waste_to["sitew"]
stock_bldg = inc_bldg
stock_sitew = inc_sitew + reuse_onsite
# carbon
site_mwh = A["site_energy_kwh_m2"] * GFA / 1000
a5_energy = site_mwh * A["grid_tco2e_per_mwh"]
a5_waste = waste_total * A["waste_handling_tco2e_per_t"]
a13 = sum(v["a13"] for v in CATS.values())
a4 = sum(v["a4"] for v in CATS.values()) + pack_a4
a5 = a5_energy + a5_waste
carbon = a13 + a4 + a5
intensity = carbon * 1000 / GFA
baseline = A["baseline_kgco2e_m2"] * GFA / 1000
reduction = 1 - carbon / baseline
pvc = CATS["pv"]["a13"] + CATS["pv"]["a4"]
intensity_ex_pv = (carbon - pvc) * 1000 / GFA
# carbon attributed to building vs site works: category carbon by incorporated share; packaging and A5 by incorporated mass share
share_b = inc_bldg / (inc_bldg + inc_sitew)
c_bldg = sum((v["a13"] + v["a4"]) * v["bldg"] / v["inc"] for v in CATS.values()) + (pack_a4 + a5) * share_b
c_sitew = carbon - c_bldg
bio_del = CATS["timber"]["delivered"] * A["biogenic_tco2_per_t_timber"]
bio = {d: CATS["timber"]["wasted"] * f * A["biogenic_tco2_per_t_timber"] for d, f in CATS["timber"]["route"].items()}
bio_bldg = CATS["timber"]["bldg"] * A["biogenic_tco2_per_t_timber"]
bio_sitew = CATS["timber"]["sitew"] * A["biogenic_tco2_per_t_timber"] + bio["sitew"]
rc_mass = sum(CATS[k]["inc"] * f for k, f in A["recycled_content"].items())
rc_share = rc_mass / (inc_bldg + inc_sitew)
off = {k: carbon * f for k, f in A["offset_split"].items()}

# ------------------------------------------------------------------ twins, stocks, flows
U, C, B, E = "t/construction phase", "tCO2e/construction phase", "tCO2/construction phase", "MWh/construction phase"
D = Design("cbs2m", "Campus building site (run 2) - materials system",
           "0.5 ha (5,000 m2) campus site with one 3-storey, 3,400 m2 GFA building; humid subtropical (Cfa) climate; analysis boundary = site property line during construction",
           "Construction phase, 18 months from site mobilisation to practical completion (life-cycle modules A1-A5)",
           {"materials": {"flowUnit": U, "stockUnit": "t", "flowToStockFactor": 1.0}},
           {"embodied-carbon": {"flowUnit": C, "stockUnit": "tCO2e", "flowToStockFactor": 1.0},
            "biogenic-carbon": {"flowUnit": B, "stockUnit": "tCO2", "flowToStockFactor": 1.0},
            "energy": {"flowUnit": E, "stockUnit": "MWh", "flowToStockFactor": 1.0}})
D.site("site", "Campus building site, 0.5 ha", "Campus site", "materials")
D.twin("yard", "process", "Construction logistics yard with segregated waste-sorting station (seven streams)", "Logistics and sorting yard", "materials")
D.twin("bldg", "output", "Campus building, 3 storeys, 3,400 m2 GFA: mass-timber frame on low-carbon concrete substructure, demountable connections", "Campus building", "materials")
D.twin("sitew", "output", "Site works: permeable paving, PV canopy, cistern, earth berms, raised garden beds and benches", "Site works and landscape", "materials")
D.twin("readymix", "input", "Regional ready-mix plant supplying low-carbon concrete", "Low-carbon concrete plant", "materials", onsite=False)
D.twin("recycler", "process", "Regional construction-and-demolition recycling yard (supplies recycled aggregate, takes back inert waste)", "C&D recycling yard", "materials", onsite=False)
D.twin("timber", "input", "Mass-timber fabrication plant using certified forest timber", "Mass-timber plant", "materials", onsite=False)
D.twin("steel", "process", "Electric-arc-furnace steel mill and fabricator (supplies recycled steel, takes back scrap)", "Recycled-steel mill", "materials", onsite=False)
D.twin("products", "process", "Building-product manufacturers and distributors with take-back schemes (envelope, fit-out, services, PV)", "Product manufacturers", "materials", onsite=False)
D.twin("salvage", "input", "Regional salvage and reuse depot", "Salvage depot", "materials", onsite=False)
D.twin("mrf", "output", "Regional materials recovery facility (wood to board mill, cardboard, plastics, plasterboard)", "Materials recovery facility", "materials", onsite=False)
D.twin("landfill", "output", "Regional landfill", "Landfill", "materials", onsite=False)
D.twin("biochar", "output", "Biochar carbon-removal plant issuing durable removal credits", "Biochar removal plant", "embodied-carbon", onsite=False,
       note="Off-site offset supplier; 30 % of the residual.")
D.twin("forest", "output", "Regional reforestation project issuing verified removal credits", "Reforestation project", "embodied-carbon", onsite=False,
       note="Off-site offset supplier; 70 % of the residual.")
D.twin("grid", "input", "Utility distribution grid supplying the all-electric construction site", "Utility grid", "energy", onsite=False)

D.stock("bldg", "bldg-materials", "Materials incorporated in the building", "Building material stock", 0.0, stock_bldg, "t", "materials", "Sum of incorporated mass by category.")
D.stock("sitew", "sitew-materials", "Materials incorporated in site works, incl. reused timber offcuts", "Site-works material stock", 0.0, stock_sitew, "t", "materials", "Incorporated mass + offcuts reused on site.")
D.stock("sitew", "sitew-soil", "Excavated soil reused in berms and garden beds", "Reused excavated soil", 0.0, A["excavated_soil_t"], "t", "materials", "All excavated soil stays on site.")
D.stock("bldg", "bldg-soil", "In-situ soil within foundation and cistern excavation", "Soil in excavation zone", A["excavated_soil_t"], 0.0, "t", "materials",
        "About 780 m3 at 1.8 t/m3 (assumption); removed during the period.")
D.stock("yard", "yard-materials", "Materials and waste held in the logistics yard", "Yard inventory", 0.0, 0.0, "t", "materials", "Empty at mobilisation and at completion.")
D.stock("bldg", "bldg-carbon", "Un-offset embodied carbon liability of the building (A1-A5)", "Un-offset carbon, building", 0.0, 0.0, "tCO2e", "embodied-carbon",
        "Accounting stock: attributed emissions minus retired removals.")
D.stock("sitew", "sitew-carbon", "Un-offset embodied carbon liability of site works (A1-A5)", "Un-offset carbon, site works", 0.0, 0.0, "tCO2e", "embodied-carbon",
        "Accounting stock: attributed emissions minus retired removals.")
D.stock("bldg", "bldg-biogenic", "Biogenic carbon dioxide stored in building timber", "Carbon stored in timber", 0.0, bio_bldg, "tCO2", "biogenic-carbon",
        "Reported separately; not counted as an offset.")
D.stock("sitew", "sitew-biogenic", "Biogenic carbon dioxide stored in canopy timber and reused offcuts", "Carbon stored, site timber", 0.0, bio_sitew, "tCO2", "biogenic-carbon",
        "Reported separately; not counted as an offset.")

c, a = "calculated", "assumption"
sup_a13, sup_a4 = defaultdict(float), defaultdict(float)
for k, v in CATS.items():
    D.flow(v["sup"], "yard", f"deliv-{k}", f"Delivered: {v['label']}", f"Delivered {k}", v["delivered"], U, "materials", f"incorporated {v['inc']:.0f} t / (1 - {v['waste']:.0%} waste)", a)
    if v["bldg"]:
        D.flow("yard", "bldg", f"inc-bldg-{k}", f"Incorporated in building: {v['label']}", f"Installed {k}", v["bldg"], U, "materials", "early-design take-off", a)
    if v["sitew"]:
        D.flow("yard", "sitew", f"inc-sitew-{k}", f"Incorporated in site works: {v['label']}", f"Installed {k} (site)", v["sitew"], U, "materials", "early-design take-off", a)
    sup_a13[v["sup"]] += v["a13"]
    sup_a4[v["sup"]] += v["a4"]
D.flow("products", "yard", "deliv-packaging", "Delivered packaging (pallets, crates, film, cardboard)", "Delivered packaging", pack, U, "materials", "about 3.5 kg per m2 GFA", a)
sup_a4["products"] += pack_a4
names = dict(recycler="C&D recycling yard", steel="steel mill", products="manufacturer take-back", mrf="materials recovery facility", landfill="landfill")
for d, val in waste_to.items():
    if d == "sitew":
        D.flow("yard", "sitew", "waste-reuse-sitew", "Timber offcuts reused on site for raised beds and benches", "Offcuts reused on site", val, U, "materials", "50 % of timber offcuts", a)
    else:
        D.flow("yard", d, f"waste-{d}", f"Sorted construction waste to {names[d]}", f"Waste to {d}", val, U, "materials", "sum of category waste x routing share", c)
D.flow("bldg", "sitew", "soil", "Excavated soil moved to berms and garden beds", "Excavated soil reused", A["excavated_soil_t"], U, "materials", "balanced cut and fill", a)
# embodied carbon (accounting quantities)
for s_ in sup_a13:
    D.flow(s_, "yard", f"c-a13-{s_}", "Product-stage emissions attributed to delivered materials (A1-A3)", "Product-stage carbon", sup_a13[s_], C, "embodied-carbon", "delivered mass x factor", c)
    D.flow(s_, "yard", f"c-a4-{s_}", "Transport-to-site emissions attributed to delivered materials (A4)", "Transport carbon", sup_a4[s_], C, "embodied-carbon", "mass x distance x 0.11 kg/tkm", c)
D.exch("yard", "c-a5", "inflow", "embodied-carbon", "Construction-process emissions attributed to the project (A5: site electricity and waste handling)", "Construction-process carbon", a5, C,
       f"{site_mwh:.0f} MWh x 0.40 + waste x 0.02", c)
D.flow("yard", "bldg", "c-bldg", "Embodied carbon attributed to the building (A1-A5)", "Carbon attributed, building", c_bldg, C, "embodied-carbon", "category carbon by incorporated share", c)
D.flow("yard", "sitew", "c-sitew", "Embodied carbon attributed to site works (A1-A5)", "Carbon attributed, site works", c_sitew, C, "embodied-carbon", "remainder", c)
for o in ("biochar", "forest"):
    f = A["offset_split"][o]
    D.flow("bldg", o, f"off-bldg-{o}", f"Building carbon liability neutralised by retired removal credits ({o})", "Offset, building", c_bldg * f, C, "embodied-carbon", f"{f:.0%} of liability", c)
    D.flow("sitew", o, f"off-sitew-{o}", f"Site-works carbon liability neutralised by retired removal credits ({o})", "Offset, site works", c_sitew * f, C, "embodied-carbon", f"{f:.0%} of liability", c)
# biogenic carbon in timber
D.flow("timber", "yard", "bio-deliv", "Biogenic carbon dioxide stored in delivered timber", "Stored carbon delivered", bio_del, B, "biogenic-carbon", "timber mass x 1.61 tCO2/t", c)
D.flow("yard", "bldg", "bio-bldg", "Biogenic carbon dioxide stored in building timber", "Stored carbon to building", bio_bldg, B, "biogenic-carbon", "timber mass x 1.61", c)
D.flow("yard", "sitew", "bio-sitew", "Biogenic carbon dioxide stored in canopy timber and reused offcuts", "Stored carbon to site works", bio_sitew, B, "biogenic-carbon", "timber mass x 1.61", c)
D.flow("yard", "mrf", "bio-mrf", "Biogenic carbon dioxide in offcuts sent to board mill", "Stored carbon to recovery", bio["mrf"], B, "biogenic-carbon", "offcut mass x 1.61", c)
D.flow("yard", "landfill", "bio-landfill", "Biogenic carbon dioxide in offcuts sent to landfill", "Stored carbon to landfill", bio["landfill"], B, "biogenic-carbon", "offcut mass x 1.61", c)
# site energy
D.flow("grid", "yard", "site-elec", "Electricity for the all-electric construction site (cranes, tools, cabins)", "Site electricity", site_mwh, E, "energy", "15 kWh per m2 GFA", a)
D.exch("yard", "site-heat", "outflow", "energy", "Heat dissipated by site plant and cabins", "Site plant heat", site_mwh, E, "= electricity", c)

D.unresolve("b-c-modules", "bldg", "inflow", "embodied-carbon", "Life-cycle emissions after completion (maintenance, replacement, end of life: modules B and C)", "tCO2e",
            "Outside the construction-phase boundary; not estimated. PV, battery and services replacement will add to whole-life carbon.", "Whole-life carbon not assessed")
D.unresolve("demolition", "yard", "inflow", "materials", "Demolition or site-clearance arisings from any existing structures", "t",
            "The brief describes no existing buildings; the site is assumed clear. Would need its own diversion plan.", "Diversion KPI covers new-build waste only")
D.unresolve("water-construction", "yard", "inflow", "materials", "Water used in construction (concrete curing, dust suppression)", "m3",
            "Not a material mass flow of this system and not estimated.", "none")
D.limitation("Embodied carbon is an attribute of material flows, not a physical transfer between assets. It is exported as flows of the supporting system 'embodied-carbon' "
             "and as zero-balance accounting stocks; offsets appear as liability handed to the removal projects because flow values must be nonnegative.")
D.limitation("The Quantity record cannot tag a flow with its material category or waste stream; the category is carried in flow IDs, quantityName and ledger.json.")

kp = dict(waste_total_t=waste_total, landfill_t=landfill, diversion_rate=diversion, target_diversion=A["target_diversion"], diversion_excl_inert=diversion_ex_inert,
          diversion_if_landfill_fraction_doubles=diversion_stress, waste_share_of_delivered=waste_total / delivered, delivered_t=delivered,
          incorporated_t=inc_bldg + inc_sitew, incorporated_t_per_m2=(inc_bldg + inc_sitew) / GFA, excavated_soil_reused_share=1.0,
          embodied_carbon_tCO2e=carbon, A1_A3=a13, A4=a4, A5=a5, intensity_kgCO2e_m2=intensity, intensity_excl_pv_battery=intensity_ex_pv,
          baseline_tCO2e=baseline, reduction_vs_baseline=reduction, offsets_retired_tCO2e=sum(off.values()), offset_share_of_residual=1.0,
          offsets=off, biogenic_storage_tCO2_not_counted=bio_bldg + bio_sitew, recycled_or_reused_content_share=rc_share,
          carbon_at_plus20pct_factors=carbon * 1.2, site_electricity_MWh=site_mwh)
calc = dict(assumptions=A, categories={k: {kk: vv for kk, vv in v.items()} for k, v in CATS.items()}, waste_by_destination=dict(waste_to),
            waste_by_category=waste_by_cat, kpis=kp)
g, led, checks = D.export(HERE, os.path.join(HERE, "model.json"), {"kpis": kp})
json.dump(calc, open(os.path.join(HERE, "calculations.json"), "w"), indent=2)

# ------------------------------------------------------------------ figures
fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.8))
ks = list(CATS)
ax[0].barh(ks, [CATS[k]["a13"] for k in ks], color="#0072b2", label="A1–A3 product")
ax[0].barh(ks, [CATS[k]["a4"] for k in ks], left=[CATS[k]["a13"] for k in ks], color="#e69f00", label="A4 transport")
ax[0].invert_yaxis(); ax[0].set_xlabel("tCO₂e"); ax[0].legend(fontsize=7); ax[0].tick_params(labelsize=7)
ax[0].set_title(f"Embodied carbon by category (total {carbon:,.0f} tCO₂e incl. A5 {a5:.0f})", fontsize=9)
dests = ["recycler", "steel", "products", "mrf", "sitew", "landfill"]
dl = ["C&D recycler", "Steel mill", "Take-back", "Recovery facility", "Reused on site", "Landfill"]
dc = ["#56b4e9", "#999999", "#009e73", "#f0e442", "#117733", "#d55e00"]
wk = list(waste_by_cat)
left = np.zeros(len(wk))
for d, lab, col in zip(dests, dl, dc):
    vals = np.array([waste_by_cat[k].get(d, 0.0) for k in wk])
    ax[1].barh(wk, vals, left=left, color=col, label=lab)
    left += vals
ax[1].invert_yaxis(); ax[1].set_xlabel("t of construction waste"); ax[1].legend(fontsize=6.5); ax[1].tick_params(labelsize=7)
ax[1].set_title(f"Waste by category and destination ({100 * diversion:.1f} % diverted)", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figures", "carbon-and-waste.png"), dpi=170); plt.close(fig)
D.diagram(os.path.join(HERE, "figures", "material-flows.png"), "materials", "Materials system twins and construction-phase flows",
          layers=dict(readymix=0, timber=0, salvage=0, recycler=0, steel=0, products=0, yard=1, bldg=2, sitew=3, mrf=3, landfill=3))

# ------------------------------------------------------------------ report
f0 = lambda v: f"{v:,.0f}"
f1 = lambda v: f"{v:,.1f}"
pc = lambda v: f"{100 * v:.1f} %"
allok = all(ch["passed"] for ch in checks)
cat_rows = [["Category", "Incorporated t", "Waste t", "Factor tCO₂e/t", "A1–A3 tCO₂e", "A4 tCO₂e"]] + [
    [v["label"], f0(v["inc"]), f1(v["wasted"]), f"{v['ef']:.3g}", f1(v["a13"]), f1(v["a4"])] for v in CATS.values()] + [
    ["Total (packaging adds 12 t of waste and %.1f tCO₂e of transport)" % pack_a4, f0(inc_bldg + inc_sitew), f1(waste_total - pack), "", f1(a13), f1(a4 - pack_a4)]]
items = [
    ("h1", "1. Goal, KPIs and interpretation"),
    ("p", "The brief asks for a materials system for the campus building and its site that keeps at least 92 % of construction waste out of landfill, "
          "keeps the embodied carbon of construction as low as possible, and offsets the rest. The building and site are those of the earlier designs in this run "
          "(3,400 m² GFA on three storeys, PV roof and canopy, cistern, gardens)."),
    ("p", "<b>How the targets are measured.</b> <i>Waste:</i> mass of construction waste leaving the works (offcuts, damaged material, packaging), with landfill as the only "
          "non-diverted destination; reuse on site, manufacturer take-back and recycling count as diverted, and incineration is not used. Excavated soil is tracked separately. "
          "<i>Carbon:</i> upfront embodied carbon, life-cycle modules A1–A5 (products, transport, construction), in tCO₂e, for building and site works including PV and battery. "
          "'As low as possible' is read as a reduction against a conventional concrete-framed building of the same size, with every major element given its lowest-carbon practical option. "
          "<i>Offset:</i> removal credits retired at completion equal to 100 % of the remaining A1–A5 emissions. Carbon stored in timber is reported but not counted. "
          "Boundary: the site during the 18-month construction phase."),
    ("table", [["KPI", "Target", "Result", "Status"],
               ["M1 Construction waste diverted from landfill (by mass)", "≥ 92 %", f"{pc(diversion)} ({f1(landfill)} of {f1(waste_total)} t to landfill)", "pass (modelled)" if diversion >= 0.92 else "FAIL"],
               ["M1b Same, leaving out concrete and aggregate waste", "report", pc(diversion_ex_inert), "below 92 %" if diversion_ex_inert < 0.92 else "above 92 %"],
               ["M1c Same as M1 if the landfilled fraction doubles (poor sorting)", "≥ 92 %", pc(diversion_stress), "pass" if diversion_stress >= 0.92 else "FAIL — sorting discipline is critical"],
               ["M2 Upfront embodied carbon A1–A5", "as low as possible", f"{f0(carbon)} tCO₂e = {f0(intensity)} kgCO₂e/m²", f"{pc(reduction)} below assumed baseline"],
               ["M3 Residual A1–A5 emissions offset", "100 %", f"{f0(sum(off.values()))} tCO₂e retired", "pass by design; procurement not done"],
               ["M4 Excavated soil kept on site", "100 %", f"{f0(A['excavated_soil_t'])} t reused", "pass (assumed balanced cut and fill)"],
               ["M5 Reused or recycled content, by mass", "report", pc(rc_share), "reported"],
               ["M6 Design for disassembly", "bolted, reversible connections; material passport", "specified", "qualitative"]], [4.6, 2, 3.2, 2.6]),
    ("h1", "2. Design"),
    ("p", f"<b>Use less, then choose lower-carbon.</b> A glulam and cross-laminated-timber frame replaces a concrete frame above ground; concrete is confined to foundations, ground slab, "
          f"cores and thin toppings and uses 50 % cement replacement. Reinforcement is recycled electric-arc-furnace steel. Sub-base and paving base are recycled crushed aggregate. "
          f"Walls are prefabricated timber cassettes with wood-fibre insulation. Reclaimed brick, doors, raised floor and joinery come from a regional salvage depot. "
          f"Incorporated mass is {f0(inc_bldg + inc_sitew)} t ({(inc_bldg + inc_sitew) / GFA:.2f} t/m²), of which {pc(rc_share)} is reused or recycled content."),
    ("table", cat_rows, [5.2, 1.2, 1, 1.2, 1.2, 1]),
    ("p", f"<b>Waste.</b> Prefabrication and take-off-based ordering hold waste to {pc(waste_total / delivered)} of delivered mass ({f1(waste_total)} t). A logistics yard sorts seven streams: "
          f"inert material back to the recycling yard that supplies the aggregate ({f1(waste_to['recycler'])} t), metals to the steel mill ({f1(waste_to['steel'])} t), "
          f"pallets, crates and offcuts to manufacturer take-back ({f1(waste_to['products'])} t), wood, cardboard, film and plasterboard to a recovery facility ({f1(waste_to['mrf'])} t), "
          f"timber offcuts into garden beds and benches on site ({f1(reuse_onsite)} t), and {f1(landfill)} t of mixed residual to landfill. "
          f"All {f0(A['excavated_soil_t'])} t of excavated soil is reused in berms and garden beds."),
    ("p", f"<b>Carbon.</b> A1–A3 {f0(a13)} + A4 {f0(a4)} + A5 {f0(a5)} = {f0(carbon)} tCO₂e, or {f0(intensity)} kgCO₂e/m² ({f0(intensity_ex_pv)} without PV and battery), against an assumed "
          f"{A['baseline_kgco2e_m2']:.0f} kgCO₂e/m² for a conventional equivalent. Building services, envelope and fit-out now dominate; the structure is no longer the largest item. "
          f"<b>Offset.</b> {f0(off['biochar'])} tCO₂e of durable biochar removals and {f0(off['forest'])} tCO₂e of verified reforestation removals are retired at practical completion. "
          f"The timber also holds {f0(bio_bldg + bio_sitew)} tCO₂ of biogenic carbon, reported separately."),
    ("img", os.path.join(HERE, "figures", "material-flows.png")),
    ("img", os.path.join(HERE, "figures", "carbon-and-waste.png"), 0.98),
    ("h1", "3. Assumptions"),
    ("p", "Quantities are an early-design take-off by element, not a measured bill of quantities. Carbon factors are generic mid-range values for each product type and should be replaced "
          "by supplier environmental product declarations. Transport 0.11 kgCO₂e per tonne-km by road. Site electricity 15 kWh/m² at 0.40 tCO₂e/MWh. Baseline 600 kgCO₂e/m². "
          "Waste rates of 1–8 % by category assume prefabrication. The site is assumed clear, with no demolition. Regional outlets (recycling yard, steel mill, recovery facility, "
          "take-back schemes, salvage depot) are assumed to exist within the stated haul distances."),
    ("h1", "4. Validation findings"),
    ("p", f"<b>Physical and mathematical balance.</b> Mass balances close for the yard, building and site works and for the site boundary; the embodied-carbon and biogenic-carbon "
          f"accounts close in their own units (Appendix E). Local structural checks of the export: {'all passed' if allok else 'SOME FAILED'}."),
    ("p", f"<b>Performance evidence.</b> No life-cycle-assessment tool or product declarations were used. With all carbon factors 20 % higher the total would be {f0(carbon * 1.2)} tCO₂e and the "
          f"offset purchase would rise in proportion. The diversion result is sensitive to sorting: because inert waste is heavy, the headline figure is {pc(diversion)}, "
          f"but for non-inert waste alone it is {pc(diversion_ex_inert)}, and if the landfilled fraction doubled the headline would be {pc(diversion_stress)}."),
    ("p", "<b>Spatial constraints.</b> The sorting yard needs about 150 m² during construction; it sits on the future parking court, so no planted area is disturbed. "
          "Soil reuse needs about 780 m³ of fill capacity in berms and beds, which the landscape areas can take at an average depth of about 0.35 m over 2,200 m²."),
    ("p", "<b>Social, economic and environmental.</b> No cost model was run. Mass timber and take-back contracts need early supplier engagement; durable removal credits cost far more than "
          "forestry credits, which is why only 30 % are specified. Offsets do not undo the emissions; reduction comes first. Forestry credits carry reversal risk. "
          "Timber needs careful moisture protection during construction in this climate."),
    ("p", "<b>Revision made during validation.</b> The first waste routing sent 15–20 % of envelope and fit-out waste to landfill and gave 93.5 % diversion, too close to the target. "
          "Take-back and recovery shares were raised for those streams, which are the ones that decide the result."),
    ("h1", "5. Unresolved issues"),
    ("p", "Not tested: supplier declarations, actual outlet availability, cost, and whole-life carbon after completion (modules B and C), which is recorded as unresolved in ledger.json "
          "together with possible demolition arisings and construction water. Offset credits are specified, not purchased. The graph was checked locally only; it has not been run through "
          "the official DTDL parser or imported into an Azure Digital Twins instance."),
]
build_report(os.path.join(HERE, "design-report.pdf"), "Campus building site (run 2) — Materials system design",
             "Environmental metabolism model · 3,400 m² building · 0.5 ha site · humid subtropical climate · 18-month construction phase",
             items, D, led, checks)
print(json.dumps(kp, indent=1)); print("checks failed:", [c for c in checks if not c["passed"]])
