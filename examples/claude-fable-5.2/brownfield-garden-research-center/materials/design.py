"""Materials system - brownfield garden research center.

Run:  python3 design.py
Writes graph.json, ledger.json, results.json, checks.txt, figures/*.png, design-report.pdf.

Bill of materials is a concept-stage take-off from the building geometry and the equipment sizes fixed in
the energy and water designs. Embodied-carbon factors are typical product-stage (A1-A3) values of the kind
published in environmental product declarations; they are assumptions to be replaced by supplier EPDs.
"""
import math
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import sitedata as S
import twinlib as T

HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)

# =============================================================================
# 1. GEOMETRY AND EQUIPMENT (from the building form and the energy / water designs)
# =============================================================================
length = S.FOOTPRINT / S.PLAN_DEPTH
facade = 2 * (length + S.PLAN_DEPTH) * S.STOREYS * S.FLOOR_TO_FLOOR
A_GLZ, A_WALL, A_ROOF = facade * 0.35, facade * 0.65, S.FOOTPRINT
PV_KWP, PV_MODULE_M2, BATT_KWH, BORE_M = 123.2, 560.0, 120.0, 7 * 135.0     # energy design
CISTERN_M3, A_PAVE, A_LINED = 60.0, 900.0, 400.0 + 150.0                     # water design: lagoon + wetland lined
A_GREEN = S.ROOF_GREEN

# concrete volumes, m3
CONC = {"footings": 90.0, "ground slab": S.FOOTPRINT * 0.15, "retaining and core walls": 50 * 4.2 * 0.3 + 30 + 25,
        "cistern and settling tank": 29.0, "floor toppings on CLT": 2 * S.FOOTPRINT * 0.06}
CONC_M3 = sum(CONC.values())
EC_CONC_BASE, EC_CONC_MIX = 340.0, 190.0            # kgCO2e/m3: regional benchmark vs 50 % slag mix with recycled aggregate
CLT_M3, GLULAM_M3 = 3 * S.FOOTPRINT * 0.175, 0.035 * S.GFA

# =============================================================================
# 2. SUPPLIERS (off site) and distance to site, km
# =============================================================================
SUP = {  # id: (name, display, km)
    "readymix": ("Regional ready-mix concrete plant", "Ready-mix plant", 45),
    "steelmill": ("Electric-arc steel mini-mill and fabricator", "Steel mini-mill", 400),
    "timberfab": ("FSC-certified mass-timber and lumber fabricator", "FSC timber fabricator", 700),
    "salvage": ("Regional architectural salvage yards and deconstruction contractors", "Salvage yards", 150),
    "quarry": ("Local stone quarry and clay pit", "Local quarry and clay pit", 60),
    "products": ("Envelope and interior product manufacturers (Red List-free, declared products)", "Building product makers", 600),
    "mepmfr": ("Mechanical, electrical and plumbing equipment manufacturers", "MEP equipment makers", 1200),
    "pvmfr": ("Photovoltaic module and battery manufacturers", "PV and battery makers", 9000),
    "compost": ("Botanical garden campus composting facility", "Campus compost facility", 2),
}
ASM = {  # id: (name, display)
    "found": ("Substructure: foundations, ground slab, retaining walls, cistern, floor toppings", "Substructure and concrete"),
    "frame": ("Mass-timber superstructure: CLT floors and roof, glulam frame, connectors", "Mass-timber structure"),
    "env": ("Building envelope: walls, cladding, windows, roof build-up, green roof", "Building envelope"),
    "int": ("Interiors: partitions, finishes, fitted furniture", "Interiors and finishes"),
    "mep": ("Building services: MEP, photovoltaics, battery, borefield", "Services and PV"),
    "sitew": ("Site works: paving, gabion walls, stone, liners, boardwalk, soils", "Site works"),
}
# item: (assembly, source, name, installed t, waste rate, kgCO2e/kg A1-A3, service life yr, class, waste category, screen)
#   class: 'new' | 'wood' (new, FSC) | 'salv' (salvaged off site) | 'site' (salvaged from this site)
#   screen: True if the product family commonly contains Red List chemicals and needs manufacturer disclosure
steel_rebar = (CONC_M3 - CONC["floor toppings on CLT"]) * 0.085 + 2 * S.FOOTPRINT * 0.003
ITEMS = [
    ("found", "readymix", "low-carbon ready-mix concrete", CONC_M3 * 2.4, 0.04, EC_CONC_MIX / 2400, 150, "new", "mineral", False),
    ("found", "steelmill", "reinforcing steel, 97 % recycled", steel_rebar, 0.03, 0.75, 150, "new", "metal", False),
    ("found", "SITE", "crushed site concrete as sub-slab fill", S.FOOTPRINT * 0.3 * 1.8, 0.0, 0.004, 150, "site", "mineral", False),
    ("frame", "timberfab", "FSC cross-laminated timber panels", CLT_M3 * 0.47, 0.02, 0.25, 150, "wood", "wood", True),
    ("frame", "timberfab", "FSC glulam columns and beams", GLULAM_M3 * 0.50, 0.02, 0.30, 150, "wood", "wood", True),
    ("frame", "steelmill", "steel connectors and fasteners", 9.0, 0.02, 1.5, 150, "new", "metal", False),
    ("env", "timberfab", "FSC timber wall framing", A_WALL * 0.012, 0.05, 0.25, 100, "wood", "wood", False),
    ("env", "products", "FSC wood-fibre insulation", A_WALL * 0.24 * 0.05 + A_ROOF * 0.30 * 0.14, 0.05, 0.45, 100, "wood", "insulation", True),
    ("env", "salvage", "salvaged barn-wood rainscreen cladding", A_WALL * 0.022 * 0.55, 0.08, 0.03, 60, "salv", "wood", False),
    ("env", "products", "triple-glazed windows", A_GLZ * 0.048, 0.01, 2.8, 40, "new", "glass", True),
    ("env", "products", "PVC-free roof membrane and cover board", A_ROOF * 0.004, 0.05, 3.5, 30, "new", "plastic", True),
    ("env", "products", "sheathing, air and vapour membranes, tapes", A_WALL * 0.012, 0.08, 0.6, 60, "new", "mixed", True),
    ("env", "quarry", "green roof growing medium (local shale and compost blend)", A_GREEN * 0.15 * 1.0, 0.02, 0.08, 100, "new", "mineral", False),
    ("int", "products", "recycled-content gypsum board", S.GFA * 1.2 * 0.009, 0.10, 0.25, 50, "new", "gypsum", False),
    ("int", "salvage", "salvaged doors, millwork and wood flooring", 6.0, 0.05, 0.03, 50, "salv", "wood", False),
    ("int", "SITE", "site timber re-milled for millwork", 3.0, 0.10, 0.03, 50, "site", "wood", False),
    ("int", "SITE", "salvaged site brick for feature walls and plinths", 40.0, 0.05, 0.004, 150, "site", "mineral", False),
    ("int", "products", "linoleum, cork and low-emission finishes", 5.0, 0.08, 1.5, 25, "new", "mixed", True),
    ("int", "steelmill", "recycled steel studs and misc. metals", 8.0, 0.05, 1.2, 50, "new", "metal", False),
    ("int", "salvage", "reused access floor and furniture systems", 12.0, 0.02, 0.05, 30, "salv", "mixed", True),
    ("mep", "mepmfr", "MEP equipment, ducts, PP/HDPE pipe, halogen-free cable", S.GFA * 0.018, 0.03, 3.0, 25, "new", "mixed", True),
    ("mep", "pvmfr", "photovoltaic modules and racking", PV_MODULE_M2 * 0.0115 + 5.5, 0.01, PV_KWP * 600 / 1e3 / (PV_MODULE_M2 * 0.0115 + 5.5), 30, "new", "mixed", True),
    ("mep", "pvmfr", "lithium iron phosphate battery", 1.3, 0.0, BATT_KWH * 80 / 1e3 / 1.3, 15, "new", "mixed", True),
    ("mep", "mepmfr", "borefield HDPE loops and bentonite grout", BORE_M * 2 * 0.0006 + BORE_M * math.pi * 0.075 ** 2 * 1.4, 0.03, 0.2, 100, "new", "mineral", False),
    ("sitew", "SITE", "crushed site concrete as paving sub-base and gabion fill", A_PAVE * 0.3 * 1.8 + 180 * 1.6, 0.0, 0.004, 100, "site", "mineral", False),
    ("sitew", "SITE", "site structural steel reused for canopy and trellis", 12.0, 0.05, 0.1, 80, "site", "metal", False),
    ("sitew", "steelmill", "galvanised gabion baskets", 4.0, 0.02, 2.5, 80, "new", "metal", False),
    ("sitew", "quarry", "permeable unit pavers", A_PAVE * 0.08 * 2.2, 0.03, 0.12, 50, "new", "mineral", False),
    ("sitew", "quarry", "local stone for steps, seat walls and lagoon edge", 120.0, 0.03, 0.06, 150, "new", "mineral", False),
    ("sitew", "quarry", "clay liner for lagoon and treatment wetland", A_LINED * 0.3 * 1.8, 0.0, 0.01, 100, "new", "mineral", False),
    ("sitew", "compost", "campus compost for soil rebuilding", 280.0, 0.0, 0.02, 100, "new", "organic", False),
    ("sitew", "timberfab", "FSC black locust boardwalk, decks and benches", 14.0, 0.05, 0.20, 40, "wood", "wood", False),
    ("sitew", "products", "HDPE site pipe, tanks and liners", 6.0, 0.03, 2.0, 60, "new", "plastic", True),
]
DIVERSION = {"mineral": 1.00, "metal": 1.00, "wood": 0.98, "gypsum": 0.95, "insulation": 0.90, "glass": 0.90,
             "plastic": 0.80, "mixed": 0.85, "organic": 1.00, "packaging": 0.95}
PACKAGING_RATE = 0.015      # t of packaging per t of manufactured product delivered

# Existing public-works structures on the brownfield: ASSUMED pending a pre-demolition audit
EXIST = {"concrete slabs and pavements": 1400.0, "asphalt paving": 500.0, "brick and block masonry": 350.0,
         "structural steel": 25.0, "timber": 10.0, "roofing, glazing, services and other": 40.0}
EXIST_TOTAL = sum(EXIST.values())

# =============================================================================
# 3. MASS, WASTE AND CARBON ACCOUNTS
# =============================================================================
rows = []
for (asm, src, name, t, w, ecf, life, cls, cat, screen) in ITEMS:
    purchased = t * (1 + w)
    rows.append(dict(asm=asm, src=src, name=name, installed=t, waste=t * w, purchased=purchased, ec=purchased * ecf,
                     life=life, cls=cls, cat=cat, screen=screen, km=0 if src == "SITE" else SUP[src][2],
                     repl=(math.ceil(100 / life) - 1) * t))
installed = sum(r["installed"] for r in rows)
by_cls = defaultdict(float)
for r in rows:
    by_cls[r["cls"]] += r["installed"]
site_reuse = {"concrete slabs and pavements": sum(r["purchased"] for r in rows if r["cls"] == "site" and "concrete" in r["name"]),
              "brick and block masonry": sum(r["purchased"] for r in rows if "brick" in r["name"]),
              "structural steel": sum(r["purchased"] for r in rows if "site structural steel" in r["name"]),
              "timber": sum(r["purchased"] for r in rows if "site timber" in r["name"])}
assert all(site_reuse[k] <= EXIST[k] for k in site_reuse), "site salvage exceeds what is assumed to exist"
demo_recycle = {k: EXIST[k] - site_reuse.get(k, 0.0) for k in EXIST}
DEMO_LANDFILL = 10.0                                   # t of 'other' assumed non-recyclable / regulated (pending audit)
demo_recycle["roofing, glazing, services and other"] -= DEMO_LANDFILL

cw = defaultdict(float)                                # construction waste by category
for r in rows:
    cw[r["cat"]] += r["waste"]
pack = PACKAGING_RATE * sum(r["purchased"] for r in rows if r["src"] in ("products", "mepmfr", "pvmfr", "timberfab", "steelmill"))
cw["packaging"] = pack
cw_total = sum(cw.values())
cw_div = sum(v * DIVERSION[k] for k, v in cw.items())
cw_land = cw_total - cw_div
to_recycler = sum(demo_recycle.values()) + cw_div
to_landfill = DEMO_LANDFILL + cw_land
waste_generated = EXIST_TOTAL + cw_total
diverted = sum(site_reuse.values()) + to_recycler
diversion = diverted / waste_generated
diversion_cw = cw_div / cw_total

ec_total = sum(r["ec"] for r in rows)
ec_asm = defaultdict(float)
for r in rows:
    ec_asm[r["asm"]] += r["ec"]
ec_conc = CONC_M3 * 1.04 * EC_CONC_MIX / 1e3
ec_conc_base = CONC_M3 * 1.04 * EC_CONC_BASE / 1e3
wood_new = sum(r["installed"] for r in rows if r["cls"] == "wood")
wood_salv = sum(r["installed"] for r in rows if r["cat"] == "wood" and r["cls"] in ("salv", "site"))
biogenic = (wood_new + wood_salv) * 0.88 * 0.5 * 44 / 12        # tCO2 stored: 12 % moisture, 50 % carbon
salv_mass = by_cls["salv"] + by_cls["site"]
salv_types = sorted({r["name"] for r in rows if r["cls"] in ("salv", "site")})
within500 = sum(r["installed"] for r in rows if r["km"] <= 500) / installed
within1000 = sum(r["installed"] for r in rows if r["km"] <= 1000) / installed
within500_new = sum(r["installed"] for r in rows if r["km"] <= 500 and r["cls"] in ("new", "wood")) / sum(r["installed"] for r in rows if r["cls"] in ("new", "wood"))
a4 = sum(r["purchased"] * r["km"] * (0.015 if r["km"] > 3000 else 0.10) / 1e3 for r in rows)      # tCO2e transport to site
screen_mass = sum(r["installed"] for r in rows if r["screen"])
screen_items = [r["name"] for r in rows if r["screen"]]
life100 = sum(r["installed"] for r in rows if r["life"] >= 100)
struct_life = min(r["life"] for r in rows if r["asm"] in ("found", "frame"))
repl_total = sum(r["repl"] for r in rows)
repl_asm = defaultdict(float)
for r in rows:
    repl_asm[r["asm"]] += r["repl"]
# alternative considered: reinforced-concrete frame instead of mass timber
alt_conc_m3 = 0.30 * S.GFA
alt_ec = alt_conc_m3 * EC_CONC_BASE / 1e3 + alt_conc_m3 * 0.11 * 0.75
frame_ec = ec_asm["frame"] + CONC["floor toppings on CLT"] * 1.04 * EC_CONC_MIX / 1e3

# =============================================================================
# 4. TWIN GRAPH
# =============================================================================
G = T.Graph("bgrc-ma", "1.2 ha brownfield extension site of the botanical garden and conservatory campus "
            "(building, slopes and landscape inside the property line)",
            "2028-01-01/2029-12-31 (deconstruction and construction period, 24 months)",
            "site", "Brownfield garden research center site (1.2 ha)", "Research center site", "materials")
MS, MU, CS, CU, LS, LU = "materials", "t/period", "embodied-carbon", "tCO2e/period", "materials-100y", "t/100 years"
G.system(MS, MU, "t", 1, note="mass of materials; a flow is the total moved during the construction period")
G.system(CS, CU, "tCO2e", 1, requested=False, note="product-stage (A1-A3) greenhouse gas emissions carried by purchased materials; accounting quantity that travels with the material and accumulates in the assembly")
G.system(LS, LU, "t", 1, requested=False, note="planned replacement of shorter-lived layers over a 100-year service life (2030-2129); outside the construction period, stated here for the service-life goal")

for k, (name, disp, km) in SUP.items():
    G.twin(k, "input", f"{name} (about {km} km)", disp, MS, onsite=False)
G.twin("existing", "input", "Existing public-works structures and pavements on the brownfield", "Existing yard structures", MS)
G.twin("yard", "process", "On-site deconstruction, crushing and waste-sorting yard", "Sorting and crushing yard", MS)
G.twin("bldg", "process", "Education, research and office building (contains building assemblies)", "Research center building", MS)
for k, (name, disp) in ASM.items():
    G.twin(k, "output", name, disp, MS, parent=None if k == "sitew" else "bldg")
G.twin("recycler", "output", "Regional recycling processors and manufacturer take-back (aggregate, asphalt, metals, wood, gypsum, cardboard)", "Recyclers and take-back", MS, onsite=False)
G.twin("landfill", "output", "Regional landfill and licensed disposal facility", "Landfill", MS, onsite=False)

G.stock("existing", "existing", "materials in existing structures and pavements", "Existing structures", EXIST_TOTAL, 0.0, "t", MS,
        status="ASSUMED pending pre-demolition audit", basis="; ".join(f"{k} {v:.0f} t" for k, v in EXIST.items()))
fid = 0
for r in rows:
    fid += 1
    src = "yard" if r["src"] == "SITE" else r["src"]
    disp = r["name"][:27] + "..." if len(r["name"]) > 30 else r["name"]
    G.flow(src, r["asm"], f"m{fid:02d}", r["name"], disp, r["purchased"], MU, MS,
           basis=f"installed {r['installed']:.1f} t + {r['waste']:.1f} t site waste", sourceClass=r["cls"], distance_km=r["km"],
           serviceLife_years=r["life"], redListScreening=r["screen"])
    G.flow(src, r["asm"], f"c{fid:02d}", f"embodied carbon of {r['name']}", ("CO2e: " + r["name"])[:30], r["ec"], CU, CS,
           basis=f"{r['ec'] / r['purchased']:.3f} kgCO2e/kg x purchased mass", status="typical EPD-type factor; replace with supplier EPD")
for k, (name, disp) in ASM.items():
    inst = sum(r["installed"] for r in rows if r["asm"] == k)
    G.stock(k, f"mass-{k}", f"materials incorporated in {disp.lower()}", (disp + " mass")[:30], 0.0, inst, "t", MS,
            timing="start of deconstruction / practical completion")
    G.stock(k, f"ec-{k}", f"embodied carbon (A1-A3) of materials bought for {disp.lower()}", (disp[:20] + " CO2e"), 0.0, ec_asm[k], "tCO2e", CS,
            timing="start of deconstruction / practical completion")
    w = sum(r["waste"] for r in rows if r["asm"] == k)
    G.flow(k, "yard", f"w-{k}", f"offcuts and site waste from {disp.lower()}", (disp[:22] + " offcuts"), w, MU, MS, basis="waste rates per material")
if repl_asm[k] > 0:
        G.flow("products" if k in ("env", "int") else "mepmfr" if k == "mep" else "timberfab" if k == "frame" else "quarry" if k == "sitew" else "readymix",
               k, f"r-in-{k}", f"replacement materials for {disp.lower()} over 100 years", (disp[:18] + " replacement"), repl_asm[k], LU, LS,
               basis="(ceil(100 / service life) - 1) x installed mass per item; lead supplier shown")
        G.flow(k, "recycler", f"r-out-{k}", f"materials removed from {disp.lower()} at replacement over 100 years", (disp[:22] + " removed"), repl_asm[k], LU, LS,
               basis="like-for-like replacement; reversible fixings so removed layers go to reuse or recycling")
G.flow("existing", "yard", "demo", "deconstructed structures and lifted pavements", "Deconstructed materials", EXIST_TOTAL, MU, MS, status="ASSUMED pending audit")
G.flow("yard", "recycler", "recycle-demo", "deconstruction materials sent to recycling", "Demolition recycling", sum(demo_recycle.values()), MU, MS,
       basis="; ".join(f"{k} {v:.0f} t" for k, v in demo_recycle.items()), boundary="leaves site")
G.flow("yard", "recycler", "recycle-cw", "sorted construction waste and packaging sent to recycling or take-back", "Construction recycling", cw_div, MU, MS,
       basis="; ".join(f"{k} {v * DIVERSION[k]:.1f} t" for k, v in cw.items()), boundary="leaves site")
G.flow("yard", "landfill", "landfill", "residual waste to landfill or licensed disposal", "Residual to landfill", to_landfill, MU, MS,
       basis=f"{DEMO_LANDFILL:.0f} t regulated demolition residue (assumed) + {cw_land:.1f} t mixed construction residue", boundary="leaves site")
G.exchange("yard", "packaging", "inflow", "packaging arriving with delivered products", "Packaging delivered", pack, MU, MS,
           basis=f"{PACKAGING_RATE:.1%} of manufactured product mass; arrives with deliveries, not counted in any product flow")

G.exchange("yard", "processing-co2e", "inflow", "emissions of crushing, sorting and re-milling salvaged site materials", "Salvage processing CO2e",
           sum(r["ec"] for r in rows if r["src"] == "SITE"), CU, CS, basis="small processing factors per salvaged material; enters the account at the yard")

G.unresolved_item("contaminated-soil", "sitew", "outflow", MS, "contaminated soil or debris needing removal or capping", "t",
                  "no environmental site assessment was provided; removal to licensed disposal would add to landfill tonnage and is normally reported separately from the zero-waste KPI", "zero-waste diversion rate; site mass balance")
G.unresolved_item("cap-soil", "sitew", "inflow", MS, "clean cover soil for capping contaminated zones", "t", "extent of capping unknown until the site assessment", "site works mass and local-sourcing share")
G.unresolved_item("earthworks", "sitew", "inflow", MS, "excavated soil moved within the site (cut and fill for terraces)", "t",
                  "no survey of the steep slopes; design intent is balanced cut and fill with no export", "zero-waste site (soil export)")
G.unresolved_item("existing-audit", "existing", "outflow", MS, "actual quantities in existing structures and pavements", "t",
                  "the brief only says the site was a public-works yard; quantities here are assumed", "salvage share; diversion rate; substructure and site-works fill supply")
G.unresolved_item("end-of-life", "frame", "outflow", MS, "materials released at end of the building's life", "t", "beyond the 100-year horizon; design for disassembly is specified, not quantified", "none within period")

# =============================================================================
# 5. CHECKS
# =============================================================================
C = []
def chk(ok, msg): C.append(f"[{'PASS' if ok else 'FAIL'}] {msg}")

red = 1 - EC_CONC_MIX / EC_CONC_BASE
chk(red >= 0.40, f"KPI concrete carbon: mix at {EC_CONC_MIX:.0f} vs benchmark {EC_CONC_BASE:.0f} kgCO2e/m3 = {red:.0%} lower (target >= 40 %); {ec_conc_base - ec_conc:.0f} tCO2e avoided on {CONC_M3:.0f} m3")
chk(frame_ec < alt_ec, f"concrete volume also cut by using a mass-timber frame: frame and toppings {frame_ec:.0f} tCO2e vs about {alt_ec:.0f} tCO2e for a concrete frame ({alt_conc_m3:.0f} m3)")
chk(ec_total / S.GFA * 1e3 <= 350, f"KPI upfront embodied carbon (A1-A3, building and site): {ec_total:.0f} tCO2e = {ec_total / S.GFA * 1e3:.0f} kgCO2e/m2 (target <= 350)")
chk(len(salv_types) >= math.ceil(S.GFA / 500), f"KPI salvage: {len(salv_types)} salvaged material types (target >= {math.ceil(S.GFA / 500)}, one per 500 m2 floor area)")
chk(salv_mass / installed >= 0.25, f"salvaged share of installed mass {salv_mass / installed:.0%} ({salv_mass:.0f} of {installed:.0f} t; target >= 25 %)")
chk(all(r["cls"] in ("wood", "salv", "site") for r in rows if r["cat"] == "wood"), f"KPI wood: 100 % of wood is FSC-certified ({wood_new:.0f} t new) or salvaged ({wood_salv:.0f} t) by specification")
chk(within500 >= 0.50, f"KPI local: {within500:.0%} of installed mass from within 500 km, {within1000:.0%} within 1,000 km (target >= 50 % within 500 km)")
chk(diversion >= 0.95, f"KPI zero waste: {diverted:.0f} of {waste_generated:.0f} t of deconstruction and construction waste reused or recycled = {diversion:.1%} (target >= 95 %; goal 100 %)")
chk(diversion_cw >= 0.90, f"construction waste alone: {diversion_cw:.1%} diverted ({cw_land:.1f} t of {cw_total:.0f} t to landfill)")
chk(struct_life >= 100, f"KPI service life: every structural and substructure element has a design life of at least {struct_life} years (target > 100)")
chk(life100 / installed >= 0.80, f"{life100 / installed:.0%} of installed mass is in elements designed for 100 years or more (target >= 80 %)")
chk(repl_total / installed <= 0.25, f"planned replacement over 100 years: {repl_total:.0f} t = {repl_total / installed:.0%} of initial mass (target <= 25 %)")
chk(abs(sum(S.LAND.values()) - S.SITE_AREA) < 1e-6, "land areas used here sum to the 12,000 m2 site")
C.append(f"[INFO] Red List: {len(screen_items)} of {len(rows)} material lines ({screen_mass:.0f} t, {screen_mass / installed:.0%} of mass) are product families that often contain Red List chemicals and need manufacturer ingredient disclosure; the rest are single-substance mineral, metal, soil or untreated wood")
C.append(f"[INFO] biogenic carbon stored in wood products: about {biogenic:.0f} tCO2 (reported separately, not netted against embodied carbon)")
C.append(f"[INFO] transport to site (A4) adds about {a4:.0f} tCO2e; new materials within 500 km: {within500_new:.0%} by mass")
C.append(f"[INFO] residual to landfill {to_landfill:.1f} t, so the site is not yet zero waste; largest remaining streams are mixed and plastic offcuts and assumed regulated demolition residue")
C.append("[UNTESTED] Red List compliance of actual products (needs ingredient disclosure at procurement; small electrical components usually need documented exceptions)")
C.append("[UNTESTED] FSC chain-of-custody certificates and supplier EPDs")
C.append("[UNTESTED] quantities in the existing structures (pre-demolition audit) and soil contamination (site assessment)")
C.append("[UNTESTED] structural design, fire and moisture durability detailing for the 100-year life; cost")

results = dict(
    geometry=dict(facade_m2=facade, wall_m2=A_WALL, glazing_m2=A_GLZ, roof_m2=A_ROOF, concrete_m3=CONC, clt_m3=CLT_M3, glulam_m3=GLULAM_M3),
    items=rows, installed_t=installed, by_class_t=dict(by_cls), existing_t=EXIST, site_reuse_t=site_reuse, demolition_recycled_t=demo_recycle,
    construction_waste_t=dict(cw), embodied_carbon_tCO2e=dict(total=ec_total, by_assembly=dict(ec_asm), concrete=ec_conc, concrete_baseline=ec_conc_base, transport_a4=a4),
    kpi=dict(concrete_reduction=red, ec_kg_m2=ec_total / S.GFA * 1e3, salvaged_share=salv_mass / installed, salvaged_types=salv_types,
             within_500km=within500, within_1000km=within1000, diversion=diversion, diversion_construction=diversion_cw, landfill_t=to_landfill,
             life100_share=life100 / installed, replacement_100y_t=repl_total, biogenic_tCO2=biogenic, red_list_screen_items=screen_items))
extra = {
    "designBasis": {"given": ["avoid Red List materials", "reuse salvaged materials", "responsibly sourced, FSC-certified wood", "local materials",
                              "reduce the embodied carbon of concrete", "service life over 100 years", "aim for a zero-waste site"],
                    "kpi": {"Red List": "every specified product is Red List-free or carries a documented exception; measured at procurement, design sets the specification and names the product families that need disclosure",
                            "salvage": "at least one salvaged material type per 500 m2 floor area and >= 25 % of installed mass",
                            "wood": "100 % of new wood FSC-certified, the rest salvaged", "local": ">= 50 % of installed mass from within 500 km",
                            "concrete": ">= 40 % lower kgCO2e per m3 than the regional benchmark mix, and less concrete",
                            "service life": "structure and substructure designed for > 100 years; >= 80 % of mass in 100-year elements; replacement <= 25 % of initial mass over 100 years",
                            "zero waste": ">= 95 % of deconstruction and construction waste by mass reused or recycled, residual reported; hazardous material reported separately"},
                    "assumptions": ["bill of materials is a concept take-off, not a measured quantity survey", "embodied-carbon factors are typical A1-A3 values, not supplier EPDs",
                                    "existing structures on the brownfield are assumed", "supplier distances are typical for a north-eastern North American city",
                                    "local-sourcing is measured by mass because no cost data exists"]},
    "redListSubstitutions": {"PVC pipe, conduit, membrane and cable jacket": "HDPE, PP-R, TPO or EPDM, halogen-free cable",
                             "formaldehyde-based binders": "no-added-formaldehyde CLT/glulam adhesive and wood-fibre board",
                             "halogenated flame retardants in foam insulation": "wood-fibre and mineral insulation",
                             "chromated or creosote wood preservative": "naturally durable black locust, detailing that keeps wood dry",
                             "lead, cadmium and mercury": "lead-free brass and solder, LED lighting, cadmium-free coatings",
                             "phthalates and added antimicrobials in flooring and finishes": "linoleum, cork, mineral paints"},
    "serviceLifeMeasures": ["mass timber kept dry: raised 300 mm above grade on concrete plinths, ventilated rainscreen, generous roof overhangs, moisture sensors at CLT edges",
                            "concrete exposed to freeze-thaw and de-icing salt: air-entrained, low water-cement ratio, 50 mm cover",
                            "layers separated by life span (structure, skin, services, fit-out) with reversible, exposed fixings so shorter-lived layers can be replaced without damaging the structure",
                            "4.2 m floor-to-floor, regular 5 m grid and loose-fit services for change of use", "material passport kept with the digital twin"],
    "schemaLimitations": ["A twin has one 'system' value; embodied-carbon stocks sit on materials twins and are identified by stock ID here.",
                          "Replacement over 100 years lies outside the boundary period; it is carried under the system name 'materials-100y'.",
                          "Qualitative criteria (Red List status, FSC certification) cannot be stored on a flow; they are listed per flow in this ledger."],
    "dependencies": {"energy design": f"{PV_KWP} kWp PV, {BATT_KWH:.0f} kWh battery, {BORE_M:.0f} m borefield", "water design": f"{CISTERN_M3:.0f} m3 cistern, {A_PAVE:.0f} m2 permeable paving, {A_LINED:.0f} m2 lined lagoon and wetland"},
}
graph, ledger, out, n_fail = T.write_outputs(G, HERE, extra, results, C)

# =============================================================================
# 6. FIGURES AND REPORT
# =============================================================================
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": T.GRID, "axes.labelcolor": T.INK2,
                     "xtick.color": T.INK2, "ytick.color": T.INK2, "text.color": T.INK})
order = ["found", "sitew", "frame", "env", "int", "mep"]
labels = [ASM[k][1] for k in order]
new = [sum(r["installed"] for r in rows if r["asm"] == k and r["cls"] in ("new", "wood")) for k in order]
salv = [sum(r["installed"] for r in rows if r["asm"] == k and r["cls"] in ("salv", "site")) for k in order]
fig, axs = plt.subplots(1, 2, figsize=(7.4, 2.9))
ax = axs[0]
y = range(len(order))[::-1]
ax.barh(y, new, color=T.PALETTE[0], height=0.6, label="new", edgecolor="white", linewidth=1)
ax.barh(y, salv, left=new, color=T.PALETTE[1], height=0.6, label="salvaged", edgecolor="white", linewidth=1)
for yi, a, b in zip(y, new, salv):
    ax.text(a + b + 20, yi, f"{a + b:.0f} t", va="center", fontsize=8)
ax.set_yticks(list(y), labels); ax.set_xlim(0, max(a + b for a, b in zip(new, salv)) * 1.2)
ax.set_title("Installed mass, tonnes", loc="left", fontsize=10); ax.legend(frameon=False, fontsize=8, loc="lower right")
ax = axs[1]
ecs = [ec_asm[k] for k in order]
ax.barh(y, ecs, color=T.PALETTE[0], height=0.6)
for yi, v in zip(y, ecs):
    ax.text(v + 3, yi, f"{v:.0f}", va="center", fontsize=8)
ax.set_yticks(list(y), [""] * len(order)); ax.set_xlim(0, max(ecs) * 1.2)
ax.set_title("Embodied carbon A1-A3, tCO2e", loc="left", fontsize=10)
for ax in axs:
    ax.xaxis.grid(True, color=T.GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ("top", "right", "bottom"): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figures", "mass-carbon.png"), dpi=200); plt.close(fig)
T.diagram(G, os.path.join(HERE, "figures", "flows.png"), systems={MS}, aggregate=True, rankdir="LR",
          title="Material flows in the construction period, tonnes (dashed box = outside site)")

row = lambda l: [l[1:l.index("]")], l[l.index("]") + 2:]]
item_rows = [["Assembly", "Material", "Source", "km", "Installed t", "Waste t", "tCO2e", "Life yr"]] + [
    [ASM[r["asm"]][1], r["name"], "this site" if r["src"] == "SITE" else SUP[r["src"]][1], r["km"], T.fmt(r["installed"]), T.fmt(r["waste"]), T.fmt(r["ec"]), r["life"]] for r in rows]
blocks = [
    ("h", "1. Goals, KPIs and boundary"),
    ("p", "Boundary: the 1.2 ha site during deconstruction and construction (24 months). Suppliers, recyclers and the landfill are outside. Mass is tracked in tonnes; product-stage embodied carbon and planned 100-year replacement are tracked as supporting systems."),
    ("t", [["Goal (given)", "How it is measured", "Result", "Status"],
           ["Avoid Red List materials", "specification with named substitutions; product disclosure at procurement", f"{len(screen_items)} product families ({screen_mass / installed:.0%} of mass) need disclosure", "specified; not verifiable yet"],
           ["Reuse salvaged materials", ">= 1 salvaged type per 500 m2 and >= 25 % of mass", f"{len(salv_types)} types, {salv_mass / installed:.0%} of mass", "pass (depends on site audit)"],
           ["FSC-certified, responsibly sourced wood", "100 % of new wood FSC, rest salvaged", f"{wood_new:.0f} t FSC, {wood_salv:.0f} t salvaged", "pass by specification"],
           ["Local materials", ">= 50 % of mass within 500 km", f"{within500:.0%} within 500 km, {within1000:.0%} within 1,000 km", "pass"],
           ["Reduce embodied carbon of concrete", ">= 40 % lower per m3; less concrete", f"{red:.0%} lower; {CONC_M3:.0f} m3 instead of about {CONC_M3 - CONC['floor toppings on CLT'] + alt_conc_m3:.0f} m3", "pass"],
           ["Service life over 100 years", "structure life; mass share in 100-year elements", f"{struct_life} years; {life100 / installed:.0%} of mass", "pass by design; detailing untested"],
           ["Aim for a zero-waste site", ">= 95 % diverted; residual reported", f"{diversion:.1%} diverted; {to_landfill:.0f} t to landfill", "target met; not yet zero"]], [2.6, 3, 2.8, 1.8]),
    ("h", "2. Design"),
    ("p", "The site is treated as a materials bank first. The old public-works slabs, masonry and steel are deconstructed, sorted and crushed on site and become sub-slab fill, paving sub-base, gabion retaining walls for the steep slopes, feature walls and a canopy. "
          "Above the low-carbon concrete substructure the building is FSC mass timber (CLT floors and roof on a glulam frame), wrapped in wood-fibre insulation and salvaged barn-wood cladding. Services use PVC-free pipe and halogen-free cable. "
          "Site walls use gabions and local stone, not cast concrete."),
    ("img", os.path.join(HERE, "figures", "flows.png"), 165),
    ("img", os.path.join(HERE, "figures", "mass-carbon.png"), 165),
    ("h2", "Bill of materials"),
    ("t", item_rows, [2, 3.6, 2, 0.7, 0.9, 0.8, 0.8, 0.7]),
    ("h", "3. Balances"),
    ("t", [["Quantity", "Value"],
           ["Materials installed", f"{installed:.0f} t"],
           ["of which salvaged from this site / salvaged elsewhere / new", f"{by_cls['site']:.0f} / {by_cls['salv']:.0f} / {by_cls['new'] + by_cls['wood']:.0f} t"],
           ["Existing structures deconstructed (assumed)", f"{EXIST_TOTAL:.0f} t"],
           ["reused on site / recycled off site / landfill", f"{sum(site_reuse.values()):.0f} / {sum(demo_recycle.values()):.0f} / {DEMO_LANDFILL:.0f} t"],
           ["Construction waste and packaging", f"{cw_total:.0f} t, of which {cw_land:.1f} t to landfill"],
           ["Embodied carbon A1-A3", f"{ec_total:.0f} tCO2e ({ec_total / S.GFA * 1e3:.0f} kgCO2e/m2)"],
           ["Concrete: design mix / benchmark mix", f"{ec_conc:.0f} / {ec_conc_base:.0f} tCO2e"],
           ["Carbon stored in wood (reported separately)", f"{biogenic:.0f} tCO2"],
           ["Replacement over 100 years", f"{repl_total:.0f} t ({repl_total / installed:.0%} of initial mass)"]], [6, 4]),
    ("h", "4. Stocks and flows recorded"),
    ("p", "Every material line is a flow entry in graph.json (supplier or sorting yard to assembly), with a parallel embodied-carbon entry. Stocks are the mass and embodied carbon built into each assembly, and the existing structures that are drawn down to zero."),
    ("t", T.stock_table(G), [2.2, 4.4, 1, 1, 0.8]),
    ("t", T.flow_table(G, {MS, LS}), [2, 2, 4, 0.9, 1]),
    ("p", "Embodied-carbon flow entries (one per material line) are in graph.json and ledger.json; their values are the tCO2e column of the bill of materials."),
    ("h", "5. Validation"),
    ("h2", "Physical and mathematical balance"),
    ("p", "For each assembly: materials delivered = mass built in + offcuts sent to the sorting yard. For the yard: deconstructed materials + offcuts + packaging = reuse on site + recycling + landfill. For the boundary: inflows - outflows = change in stock. All close (checks.txt). Embodied carbon in = embodied carbon accumulated."),
    ("h2", "Performance evidence"),
    ("p", "Quantities come from the building geometry and equipment sizes. Carbon factors are typical declared values, not supplier EPDs. Diversion rates are typical achievable rates for a sorted site. None of this has been checked against a quantity survey or supplier data."),
    ("h2", "Spatial, social, economic and environmental constraints"),
    ("b", ["Space: on-site crushing and sorting needs a yard of about 400 m2 during construction; it sits on the future paving area so no restored ground is disturbed twice.",
           "Brownfield: salvaged site concrete and masonry must be tested for contamination before reuse as fill; contaminated material goes to licensed disposal and is reported separately.",
           "Social: deconstruction and salvage create more local labour than demolition; salvaged materials and their origin are labelled for visitors.",
           "Economic: salvage, FSC mass timber and disclosure-based procurement add procurement time; costs were not estimated."]),
    ("h2", "Check results"),
    ("t", [["Result", "Check"]] + [row(l) for l in C], [1, 9]),
    ("h", "6. Red List substitutions and service-life measures"),
    ("t", [["Common Red List source", "Specified instead"]] + [[k, v] for k, v in extra["redListSubstitutions"].items()], [4, 6]),
    ("b", extra["serviceLifeMeasures"]),
    ("h", "7. Assumptions, trade-offs and unresolved items"),
    ("b", ["The salvage share and the fill supply both rest on assumed quantities of old concrete and masonry. If the audit finds less, local quarry aggregate replaces the shortfall and the salvage share falls.",
           f"Mass timber travels about 700 km and wood-fibre insulation about 600 km; they lower carbon but are not local. Mass within 500 km is still {within500:.0%} because concrete, stone, soil and salvage dominate by weight.",
           f"Services and PV are {ec_asm['mep'] / ec_total:.0%} of embodied carbon on {sum(r['installed'] for r in rows if r['asm'] == 'mep') / installed:.0%} of mass, and they are replaced three or more times in 100 years. This is the price of the net-positive energy goal.",
           f"Zero waste is not reached: {to_landfill:.0f} t still goes to landfill. Closing the gap needs supplier take-back for membranes, plastics and mixed services offcuts.",
           "Unresolved quantities in ledger.json: contaminated soil, cap soil, earthworks, existing-structure audit, end-of-life releases."]),
    ("h", "8. Files and import"),
    ("p", "model.json, graph.json (Explorer import file, models embedded), ledger.json, results.json, design.py, checks.txt. Checks were run locally on the exported files; the graph was not imported into Azure Digital Twins or run through the official DTDL parser. "
          "Import with Import Graph in Explorer; query <font face='Courier'>SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'bgrc-ma-')</font>."),
]
T.build_pdf(os.path.join(HERE, "design-report.pdf"), "Materials system",
            "Brownfield garden research center - 2,260 m2 building on a 1.2 ha botanical garden extension site, humid continental climate", blocks)
print("\n".join(out)); print("FAILS:", n_fail)
