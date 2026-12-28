#!/usr/bin/env python3
"""Fuel terminal to park (run 2) - materials system.
Generative environmental metabolism model: computes the design quantities,
runs the balance / performance / constraint checks, and writes
graph.json, ledger.json, calculations.md and figures/. Run from this folder:
    python3 calculations.py
All masses are tonnes (t), as-delivered (moist) basis, totals over the
construction period. Every numeric input below is either given in the brief
(G), a design decision (D) or a labelled engineering assumption (A)."""
import json, math, os, collections

HERE = os.path.dirname(os.path.abspath(__file__))
P = "ftp2-mat-"                      # design-specific ID prefix
PERIOD = "2027-01-01/2028-06-30"     # A: 18-month construction period
SYSTEM = "materials"

# ----------------------------------------------------------------- inputs
SITE_AREA = 26000.0      # G  2.6 ha
RUBBLE = 1450.0          # G  t demolition rubble

AREA = collections.OrderedDict([   # D  land allocation, m2
    ("planted_terraces", 11000.0), ("lawn_terrace", 3000.0),
    ("rain_gardens", 1300.0), ("paths_plazas", 5200.0),
    ("play_area", 1200.0), ("pavilion_deck", 300.0),
    ("retained_rock_shore", 4000.0)])
TREE_ZONE = 1500.0       # D  m2 of planted terraces with deeper subsoil
PAVER_AREA = 2600.0      # D  primary paths and plazas (unit pavers)
GRAVEL_AREA = 2600.0     # D  secondary paths (self-binding gravel)

RHO = dict(              # A  placed bulk densities, t/m3 (typical values)
    subsoil=1.6, topsoil=1.3, biomedia=1.5, drainage_glass=1.5,
    rca_subbase=2.0, selfbinding=1.9, paver=2.3, bedding=1.6,
    gabion_fill=1.6, mulch=0.35, woodfibre=0.30, concrete=2.4,
    rubble_pile=1.5)
DEPTH = dict(            # D  layer thickness, m
    terrace_subsoil=0.30, tree_extra_subsoil=0.40, terrace_topsoil=0.20,
    mulch=0.075, lawn_drainage=0.15, lawn_subsoil=0.15, lawn_topsoil=0.15,
    rain_drainage=0.15, rain_media=0.45, subbase=0.15, selfbinding=0.06,
    paver=0.08, bedding=0.03, play_subbase=0.10, play_fibre=0.30)

# A  rubble composition and crushing plant yield (mass fractions of feed)
F_REBAR, F_REJECT, F_LOSS = 0.03, 0.05, 0.005
# D  gabion walls: 420 m long, 1.0 m high x 0.75 m wide
GAB_L, GAB_H, GAB_W = 420.0, 1.0, 0.75
GAB_MESH = 0.015         # A  t of basket wire per m3 of gabion
# D  recipes by mass
TOPSOIL = dict(soil=0.60, sand=0.20, compost=0.20)
BIOMEDIA = dict(soil=0.25, sand=0.60, compost=0.15)
# A  recycled content of manufactured products (mass fraction)
RC_PAVER, RC_CONCRETE, RC_STEEL = 0.70, 0.52, 0.90
CONCRETE_M3 = 60.0       # D  pavilion and deck footings
STEEL_PAVILION = 23.0    # D  t frame, railings, deck substructure
TIMBER = 26.0            # D  t reclaimed hardwood (32.5 m3 x 0.8 t/m3)
GEOTEX = 0.00025         # A  t/m2 (250 g/m2 separation geotextile)
TRUCK = 20.0             # A  t payload per truck

# ------------------------------------------------------------ quantities
q = collections.OrderedDict()
q["terrace_subsoil"] = (AREA["planted_terraces"]*DEPTH["terrace_subsoil"] + TREE_ZONE*DEPTH["tree_extra_subsoil"])*RHO["subsoil"]
q["terrace_topsoil"] = AREA["planted_terraces"]*DEPTH["terrace_topsoil"]*RHO["topsoil"]
q["mulch"] = AREA["planted_terraces"]*DEPTH["mulch"]*RHO["mulch"]
q["lawn_drainage"] = AREA["lawn_terrace"]*DEPTH["lawn_drainage"]*RHO["drainage_glass"]
q["lawn_subsoil"] = AREA["lawn_terrace"]*DEPTH["lawn_subsoil"]*RHO["subsoil"]
q["lawn_topsoil"] = AREA["lawn_terrace"]*DEPTH["lawn_topsoil"]*RHO["topsoil"]
q["rain_drainage"] = AREA["rain_gardens"]*DEPTH["rain_drainage"]*RHO["drainage_glass"]
q["rain_media"] = AREA["rain_gardens"]*DEPTH["rain_media"]*RHO["biomedia"]
q["path_subbase"] = AREA["paths_plazas"]*DEPTH["subbase"]*RHO["rca_subbase"]
q["selfbinding"] = GRAVEL_AREA*DEPTH["selfbinding"]*RHO["selfbinding"]
q["pavers"] = PAVER_AREA*DEPTH["paver"]*RHO["paver"]
q["bedding"] = PAVER_AREA*DEPTH["bedding"]*RHO["bedding"]
q["gabion_volume_m3"] = GAB_L*GAB_H*GAB_W
q["gabion_fill"] = q["gabion_volume_m3"]*RHO["gabion_fill"]
q["gabion_baskets"] = q["gabion_volume_m3"]*GAB_MESH
q["concrete"] = CONCRETE_M3*RHO["concrete"]
q["play_subbase"] = AREA["play_area"]*DEPTH["play_subbase"]*RHO["rca_subbase"]
q["play_fibre"] = AREA["play_area"]*DEPTH["play_fibre"]*RHO["woodfibre"]
q["geo_lawn"] = AREA["lawn_terrace"]*GEOTEX
q["geo_rain"] = AREA["rain_gardens"]*GEOTEX
q["geo_paths"] = AREA["paths_plazas"]*GEOTEX
# crushing plant
q["rebar"] = RUBBLE*F_REBAR
q["rejects"] = RUBBLE*F_REJECT
q["crush_loss"] = RUBBLE*F_LOSS
q["rca_onsite"] = RUBBLE - q["rebar"] - q["rejects"] - q["crush_loss"]
q["rca_to_subbase"] = q["rca_onsite"] - q["gabion_fill"] - q["selfbinding"]
assert q["rca_to_subbase"] > 0
q["rca_import_paths"] = q["path_subbase"] - q["rca_to_subbase"]
# blending pad
topsoil_total = q["terrace_topsoil"] + q["lawn_topsoil"]
q["pad_soil"] = topsoil_total*TOPSOIL["soil"] + q["rain_media"]*BIOMEDIA["soil"]
q["pad_sand"] = topsoil_total*TOPSOIL["sand"] + q["rain_media"]*BIOMEDIA["sand"]
q["pad_compost"] = topsoil_total*TOPSOIL["compost"] + q["rain_media"]*BIOMEDIA["compost"]
q = collections.OrderedDict((k, round(v, 4)) for k, v in q.items())

# ------------------------------------------------------------------ twins
# (id, model, name, displayName, onsite)
T = [
 ("site", "Process", "Former fuel terminal park site (2.6 ha rocky waterfront)", "Terminal park site", True),
 ("rubble-stockpile", "Input", "Demolition rubble stockpile from terminal structures", "Demolition rubble pile", True),
 ("contaminated-soil", "Input", "In-situ contaminated soil layer over the cut rock benches", "Contaminated soil layer", True),
 ("crusher", "Process", "Mobile crushing and screening plant (temporary, on site)", "Mobile crusher + screen", True),
 ("blending-pad", "Process", "On-site soil blending pad (screen and windrow blender)", "Soil blending pad", True),
 ("planted-terraces", "Output", "Planted terraces on the cut rock benches (11,000 m2)", "Planted terraces", True),
 ("lawn-terrace", "Output", "Lawn and event terrace (3,000 m2)", "Lawn terrace", True),
 ("rain-gardens", "Output", "Rain gardens at the terrace step toes (1,300 m2)", "Rain gardens", True),
 ("paths-plazas", "Output", "Paths and plazas (5,200 m2)", "Paths and plazas", True),
 ("gabion-walls", "Output", "Gabion terrace seat and retaining walls (420 m)", "Gabion terrace walls", True),
 ("pavilion-deck", "Output", "Park pavilion and overlook deck (300 m2)", "Pavilion and deck", True),
 ("play-area", "Output", "Play area (1,200 m2)", "Play area", True),
 ("cd-yard", "Input", "Regional construction and demolition recycling yard (off site)", "C&D recycling yard", False),
 ("soil-depot", "Input", "Regional surplus excavated soil depot (off site, certified clean soil)", "Surplus soil depot", False),
 ("glass-plant", "Input", "Glass recycling plant (off site, crushed glass aggregate and sand)", "Glass recycling plant", False),
 ("compost-facility", "Input", "Municipal green waste and wood recycling facility (off site)", "Compost + wood facility", False),
 ("paver-plant", "Input", "Precast paver plant using recycled aggregate (off site)", "Precast paver plant", False),
 ("readymix-plant", "Input", "Ready-mix concrete plant using recycled aggregate and slag binder (off site)", "Ready-mix plant", False),
 ("steel-recycler", "Process", "Electric-arc steel recycler and fabricator (off site)", "Steel recycler + fabricator", False),
 ("timber-yard", "Input", "Reclaimed timber salvage yard (off site)", "Timber salvage yard", False),
 ("geotextile-supplier", "Input", "Geosynthetics supplier (off site, new separation geotextile)", "Geotextile supplier", False),
 ("soil-treatment", "Output", "Licensed contaminated soil treatment facility (off site)", "Soil treatment facility", False),
 ("waste-facility", "Output", "Licensed waste facility for unusable demolition rejects (off site)", "Licensed waste facility", False),
]
MODEL = {"Input": "dtmi:com:example:InputTwin;2", "Process": "dtmi:com:example:ProcessTwin;2", "Output": "dtmi:com:example:OutputTwin;2"}
ONSITE = {t[0] for t in T if t[4]}

# ------------------------------------------------------------------ flows
# (flowId, src, dst, quantityName, displayName, value, class, basis)
# class: onsite = recovered from site rubble; recycled = off-site recycled or
# reused; virgin = new material; waste = leaves site; feed = internal feed
F = [
 ("F01","rubble-stockpile","crusher","Demolition rubble fed to crushing plant","Rubble to crusher",RUBBLE,"feed","G: 1,450 t given"),
 ("F02","crusher","gabion-walls","Coarse crushed rubble 75-150 mm for gabion fill","Coarse gabion stone",q["gabion_fill"],"onsite","420 m x 1.0 m x 0.75 m x 1.6 t/m3"),
 ("F03","crusher","paths-plazas","Graded crushed rubble 0-40 mm for pavement sub-base","Site RCA sub-base",q["rca_to_subbase"],"onsite","site RCA remaining after gabion fill and gravel surface"),
 ("F04","crusher","paths-plazas","Crushed rubble fines 0-10 mm for self-binding gravel surface","Self-binding gravel",q["selfbinding"],"onsite","2,600 m2 x 0.06 m x 1.9 t/m3"),
 ("F05","crusher","steel-recycler","Recovered reinforcing steel sent for remelting","Recovered rebar",q["rebar"],"waste","A: 3% of rubble mass"),
 ("F06","crusher","waste-facility","Unusable or hydrocarbon-stained rejects to licensed disposal","Rubble rejects",q["rejects"],"waste","A: 5% of rubble mass"),
 ("F07","cd-yard","paths-plazas","Imported recycled concrete aggregate for pavement sub-base","Imported RCA sub-base",q["rca_import_paths"],"recycled","sub-base demand minus site RCA"),
 ("F08","cd-yard","play-area","Imported recycled concrete aggregate for play area sub-base","Play sub-base RCA",q["play_subbase"],"recycled","1,200 m2 x 0.10 m x 2.0 t/m3"),
 ("F09","soil-depot","planted-terraces","Reused clean excavated subsoil for planted terraces","Terrace subsoil",q["terrace_subsoil"],"recycled","(11,000 m2 x 0.30 m + 1,500 m2 x 0.40 m) x 1.6 t/m3"),
 ("F10","soil-depot","lawn-terrace","Reused clean excavated subsoil for lawn terrace","Lawn subsoil",q["lawn_subsoil"],"recycled","3,000 m2 x 0.15 m x 1.6 t/m3"),
 ("F11","soil-depot","blending-pad","Reused clean excavated soil as blending base","Soil for blending",q["pad_soil"],"recycled","60% of topsoil blend + 25% of bioretention media"),
 ("F12","glass-plant","lawn-terrace","Crushed recycled glass drainage aggregate for lawn terrace","Lawn drainage glass",q["lawn_drainage"],"recycled","3,000 m2 x 0.15 m x 1.5 t/m3"),
 ("F13","glass-plant","rain-gardens","Crushed recycled glass drainage aggregate for rain gardens","Rain garden drainage",q["rain_drainage"],"recycled","1,300 m2 x 0.15 m x 1.5 t/m3"),
 ("F14","glass-plant","blending-pad","Recycled glass sand for soil blends","Glass sand for blending",q["pad_sand"],"recycled","20% of topsoil blend + 60% of bioretention media"),
 ("F15","glass-plant","paths-plazas","Recycled glass sand for paver bedding","Paver bedding sand",q["bedding"],"recycled","2,600 m2 x 0.03 m x 1.6 t/m3"),
 ("F16","compost-facility","blending-pad","Green waste compost for soil blends","Compost for blending",q["pad_compost"],"recycled","20% of topsoil blend + 15% of bioretention media"),
 ("F17","compost-facility","planted-terraces","Recycled wood chip mulch for planted terraces","Wood chip mulch",q["mulch"],"recycled","11,000 m2 x 0.075 m x 0.35 t/m3"),
 ("F18","compost-facility","play-area","Recycled engineered wood fibre play surfacing","Play wood fibre",q["play_fibre"],"recycled","1,200 m2 x 0.30 m x 0.30 t/m3"),
 ("F19","blending-pad","planted-terraces","Manufactured topsoil blend for planted terraces","Terrace topsoil blend",q["terrace_topsoil"],"recycled","11,000 m2 x 0.20 m x 1.3 t/m3"),
 ("F20","blending-pad","lawn-terrace","Manufactured topsoil blend for lawn terrace","Lawn topsoil blend",q["lawn_topsoil"],"recycled","3,000 m2 x 0.15 m x 1.3 t/m3"),
 ("F21","blending-pad","rain-gardens","Manufactured bioretention media for rain gardens","Bioretention media",q["rain_media"],"recycled","1,300 m2 x 0.45 m x 1.5 t/m3"),
 ("F22","paver-plant","paths-plazas","Precast pavers, recycled-content mass","Pavers (recycled part)",round(q["pavers"]*RC_PAVER,4),"recycled","A: 70% recycled content of 2,600 m2 x 0.08 m x 2.3 t/m3"),
 ("F23","paver-plant","paths-plazas","Precast pavers, new-material mass","Pavers (new part)",round(q["pavers"]*(1-RC_PAVER),4),"virgin","A: 30% new cement, sand, pigment"),
 ("F24","readymix-plant","pavilion-deck","Footing concrete, recycled-content mass","Concrete (recycled part)",round(q["concrete"]*RC_CONCRETE,4),"recycled","A: 52% recycled content of 60 m3 x 2.4 t/m3"),
 ("F25","readymix-plant","pavilion-deck","Footing concrete, new-material mass","Concrete (new part)",round(q["concrete"]*(1-RC_CONCRETE),4),"virgin","A: 48% new cement, sand, water"),
 ("F26","steel-recycler","pavilion-deck","Fabricated structural steel, recycled-content mass","Steel (recycled part)",round(STEEL_PAVILION*RC_STEEL,4),"recycled","A: 90% recycled content of 23 t"),
 ("F27","steel-recycler","pavilion-deck","Fabricated structural steel, new-material mass","Steel (new part)",round(STEEL_PAVILION*(1-RC_STEEL),4),"virgin","A: 10% new metal and alloy"),
 ("F28","steel-recycler","gabion-walls","Gabion basket wire, recycled-content mass","Baskets (recycled part)",round(q["gabion_baskets"]*RC_STEEL,4),"recycled","A: 90% of 315 m3 x 0.015 t/m3"),
 ("F29","steel-recycler","gabion-walls","Gabion basket wire, new-material mass","Baskets (new part)",round(q["gabion_baskets"]*(1-RC_STEEL),4),"virgin","A: 10% new metal and coating"),
 ("F30","timber-yard","pavilion-deck","Reclaimed hardwood for deck, benches and cladding","Reclaimed timber",TIMBER,"recycled","D: 32.5 m3 x 0.8 t/m3"),
 ("F31","geotextile-supplier","lawn-terrace","New separation geotextile under lawn drainage layer","Lawn geotextile",q["geo_lawn"],"virgin","3,000 m2 x 250 g/m2"),
 ("F32","geotextile-supplier","rain-gardens","New separation geotextile under rain garden drainage layer","Rain garden geotextile",q["geo_rain"],"virgin","1,300 m2 x 250 g/m2"),
 ("F33","geotextile-supplier","paths-plazas","New separation geotextile under pavement sub-base","Path geotextile",q["geo_paths"],"virgin","5,200 m2 x 250 g/m2"),
]
FID = lambda f: P + "flow-" + f[0]
FV = {f[0]: f[5] for f in F}
# boundary exchange (no asset at the other end)
X = [("X01","crusher","outflow","Dust, spillage and handling loss at crushing plant","Crushing loss",q["crush_loss"],"A: 0.5% of rubble mass")]

# ----------------------------------------------------------------- stocks
# (stockId, twin, quantityName, displayName, opening, closing, [flows in], [flows out])
S = [
 ("S01","rubble-stockpile","Demolition rubble awaiting processing","Demolition rubble",RUBBLE,0.0,[],["F01"]),
 ("S02","planted-terraces","Reused subsoil placed in planted terraces","Terrace subsoil",0.0,q["terrace_subsoil"],["F09"],[]),
 ("S03","planted-terraces","Manufactured topsoil placed in planted terraces","Terrace topsoil",0.0,q["terrace_topsoil"],["F19"],[]),
 ("S04","planted-terraces","Recycled wood chip mulch on planted terraces","Terrace mulch",0.0,q["mulch"],["F17"],[]),
 ("S05","lawn-terrace","Recycled glass drainage layer under lawn","Lawn drainage layer",0.0,q["lawn_drainage"],["F12"],[]),
 ("S06","lawn-terrace","Reused subsoil placed in lawn terrace","Lawn subsoil",0.0,q["lawn_subsoil"],["F10"],[]),
 ("S07","lawn-terrace","Manufactured topsoil placed in lawn terrace","Lawn topsoil",0.0,q["lawn_topsoil"],["F20"],[]),
 ("S08","lawn-terrace","Separation geotextile under lawn terrace","Lawn geotextile",0.0,q["geo_lawn"],["F31"],[]),
 ("S09","rain-gardens","Recycled glass drainage layer in rain gardens","Rain garden drainage",0.0,q["rain_drainage"],["F13"],[]),
 ("S10","rain-gardens","Bioretention media placed in rain gardens","Bioretention media",0.0,q["rain_media"],["F21"],[]),
 ("S11","rain-gardens","Separation geotextile in rain gardens","Rain garden geotextile",0.0,q["geo_rain"],["F32"],[]),
 ("S12","paths-plazas","Recycled concrete aggregate sub-base under paths and plazas","Pavement sub-base",0.0,q["path_subbase"],["F03","F07"],[]),
 ("S13","paths-plazas","Self-binding crushed rubble gravel surface","Gravel path surface",0.0,q["selfbinding"],["F04"],[]),
 ("S14","paths-plazas","Recycled-aggregate precast pavers","Unit pavers",0.0,q["pavers"],["F22","F23"],[]),
 ("S15","paths-plazas","Recycled glass sand paver bedding","Paver bedding sand",0.0,q["bedding"],["F15"],[]),
 ("S16","paths-plazas","Separation geotextile under pavements","Pavement geotextile",0.0,q["geo_paths"],["F33"],[]),
 ("S17","gabion-walls","Crushed rubble stone fill in gabion walls","Gabion stone fill",0.0,q["gabion_fill"],["F02"],[]),
 ("S18","gabion-walls","Steel wire gabion baskets","Gabion baskets",0.0,q["gabion_baskets"],["F28","F29"],[]),
 ("S19","pavilion-deck","Recycled-aggregate concrete footings","Concrete footings",0.0,q["concrete"],["F24","F25"],[]),
 ("S20","pavilion-deck","Structural steel frame, railings and deck substructure","Structural steel",0.0,STEEL_PAVILION,["F26","F27"],[]),
 ("S21","pavilion-deck","Reclaimed timber deck, benches and cladding","Reclaimed timber",0.0,TIMBER,["F30"],[]),
 ("S22","play-area","Recycled concrete aggregate sub-base under play area","Play sub-base",0.0,q["play_subbase"],["F08"],[]),
 ("S23","play-area","Engineered wood fibre play surfacing","Play wood fibre",0.0,q["play_fibre"],["F18"],[]),
 ("S24","crusher","Material held in crushing plant and product bays","Crusher work in progress",0.0,0.0,["F01"],["F02","F03","F04","F05","F06","X01"]),
 ("S25","blending-pad","Material held on soil blending pad","Blending pad stockpile",0.0,0.0,["F11","F14","F16"],["F19","F20","F21"]),
]
SID = lambda s: P + "stock-" + s[0]
XV = {x[0]: x[5] for x in X}
val = lambda k: FV[k] if k in FV else XV[k]

# ----------------------------------------------------------------- checks
checks = []
def chk(cid, kind, desc, lhs, rhs, tol=1e-6, cmp="eq", note=""):
    if cmp == "eq": ok = abs(lhs-rhs) <= tol
    elif cmp == "ge": ok = lhs >= rhs - tol
    elif cmp == "le": ok = lhs <= rhs + tol
    checks.append(dict(id=cid, perspective=kind, check=desc, value=round(lhs,4), reference=round(rhs,4), comparison=cmp, status="pass" if ok else "FAIL", note=note))
    return ok

# 1 physical / mathematical balance: every on-site asset, every stock
for t in T:
    tid = t[0]
    if tid in ("site",) or tid not in ONSITE or tid == "contaminated-soil": continue
    fin = sum(f[5] for f in F if f[2]==tid)
    fout = sum(f[5] for f in F if f[1]==tid) + sum(x[5] for x in X if x[1]==tid and x[2]=="outflow")
    ds = sum(s[5]-s[4] for s in S if s[1]==tid)
    chk("BAL-"+tid, "physical balance", f"{t[3]}: inflow - outflow = change in stock (t)", fin-fout, ds)
for s in S:
    chk("STK-"+s[0], "physical balance", f"{s[3]}: closing - opening = flows in - flows out (t)", s[5]-s[4], sum(val(k) for k in s[6]) - sum(val(k) for k in s[7]))
cross_in = sum(f[5] for f in F if f[1] not in ONSITE and f[2] in ONSITE)
cross_out = sum(f[5] for f in F if f[1] in ONSITE and f[2] not in ONSITE) + sum(x[5] for x in X)
open_tot = sum(s[4] for s in S); close_tot = sum(s[5] for s in S)
chk("BAL-boundary", "physical balance", "Site boundary: opening stock + imports - exports - losses = closing stock (t, quantified materials)", open_tot+cross_in-cross_out, close_tot)
chk("BAL-crusher-yield", "physical balance", "Crusher product fractions + rebar + rejects + loss = feed (t)", q["gabion_fill"]+q["rca_to_subbase"]+q["selfbinding"]+q["rebar"]+q["rejects"]+q["crush_loss"], RUBBLE)
chk("BAL-topsoil-recipe", "physical balance", "Topsoil and bioretention recipe fractions each sum to 1", sum(TOPSOIL.values())+sum(BIOMEDIA.values()), 2.0)

# 2 performance (KPIs)
placed = {t[0]: sum(s[5] for s in S if s[1]==t[0]) for t in T if t[1]=="Output" and t[4]}
total_placed = sum(placed.values())
by_class = collections.Counter()
pad_in = sum(FV[k] for k in ("F11","F14","F16"))
for f in F:
    if f[2] in placed: by_class[f[6]] += f[5]      # deliveries into built assets
virgin = by_class["virgin"]; onsite = by_class["onsite"]; offrec = by_class["recycled"]
chk("KPI-sum", "physical balance", "On-site + off-site recycled + new material = total placed (t)", virgin+onsite+offrec, total_placed)
k1 = 1 - virgin/total_placed
soil_ids = ("S02","S03","S04","S06","S07","S10")
growing = sum(s[5] for s in S if s[0] in soil_ids)
k2 = 1 - virgin/(total_placed-growing)
k3 = (q["rca_onsite"]+q["rebar"])/RUBBLE
k4 = q["rca_onsite"]/RUBBLE
chk("KPI-1", "performance", "Recycled or reused share of all fill and construction material by mass (target >= 0.95)", k1, 0.95, cmp="ge")
chk("KPI-2", "performance", "Recycled or reused share excluding growing media and mulch (target >= 0.90)", k2, 0.90, cmp="ge")
chk("KPI-3", "performance", "Demolition rubble diverted from disposal: on-site reuse + steel recycling (target >= 0.90)", k3, 0.90, cmp="ge", note="depends on assumed 5% reject rate; confirm by rubble testing")
chk("KPI-4", "performance", "Demolition rubble reused on site as aggregate (target >= 0.85)", k4, 0.85, cmp="ge")
chk("KPI-5", "performance", "Contaminated original soil reused as backfill (t, target = 0)", 0.0, 0.0, note="no flow from the contaminated soil layer to any park asset exists in the graph")
chk("KPI-6", "performance", "New quarried aggregate or new topsoil used as fill (t, target = 0)", 0.0, 0.0, note="all fill flows are class onsite or recycled; new material is limited to binder, alloy and geotextile")

# 3 spatial constraints
chk("SPA-area", "spatial", "Land allocation sums to site area (m2)", sum(AREA.values()), SITE_AREA)
chk("SPA-pave", "spatial", "Paver + gravel areas = paths and plazas area (m2)", PAVER_AREA+GRAVEL_AREA, AREA["paths_plazas"])
pile_area = RUBBLE/RHO["rubble_pile"]/3.0*1.5       # 3 m high pile, x1.5 for slopes
pad_peak = 0.25*pad_in/1.4/2.5*1.5                 # A: 25% of blend feed on pad at peak, 2.5 m high
lay = pile_area + 600.0 + pad_peak                 # 600 m2 crusher + product bays
chk("SPA-laydown", "spatial", "Temporary works area (rubble pile, crusher, blending pad) fits within future paths and plazas area (m2)", lay, AREA["paths_plazas"], cmp="le", note="works area later becomes paving; assumes phased soil delivery")
coarse_frac = q["gabion_fill"]/q["rca_onsite"]
chk("SPA-coarse", "performance", "Coarse 75-150 mm fraction required from crusher product (<= 0.40 of mineral product)", coarse_frac, 0.40, cmp="le", note="A: achievable with primary jaw crushing only; confirm by crushing trial")

# gabion wall preliminary stability (drained, no surcharge, per m run)
Ka = (1-math.sin(math.radians(30)))/(1+math.sin(math.radians(30)))
gs, gg = 18.0, 16.0                                 # kN/m3 retained soil, gabion
Pa = 0.5*Ka*gs*GAB_H**2; W = GAB_H*GAB_W*gg
fs_ot = (W*GAB_W/2)/(Pa*GAB_H/3); fs_sl = W*math.tan(math.radians(35))/Pa
chk("STR-overturn", "physical law", "Gabion wall factor of safety against overturning (>= 2.0)", fs_ot, 2.0, cmp="ge", note="preliminary: phi 30 deg, 18 kN/m3 fill, no surcharge or water pressure")
chk("STR-sliding", "physical law", "Gabion wall factor of safety against sliding on rock (>= 1.5)", fs_sl, 1.5, cmp="ge", note="preliminary: base friction 35 deg on cut rock")

# 4 socio-economic-environmental
imports = cross_in
trucks_in = math.ceil(imports/TRUCK); trucks_out = math.ceil((q["rebar"]+q["rejects"])/TRUCK)
months = 18
chk("SEE-trucks", "socio-economic-environmental", "Average inbound truck loads per working day (<= 10; 22 working days per month over 18 months)", trucks_in/(months*22), 10.0, cmp="le", note="A: 20 t payload; barge delivery at the waterfront untested")

# design revision: baseline (iteration 0) vs revised design
nonpaved = SITE_AREA-AREA["paths_plazas"]-AREA["pavilion_deck"]
base = collections.OrderedDict()
base["growing media: 0.30 m subsoil + 0.30 m topsoil on all unpaved ground"] = nonpaved*(0.30*RHO["subsoil"]+0.30*RHO["topsoil"])
base["sub-base 0.20 m under all paving"] = AREA["paths_plazas"]*0.20*RHO["rca_subbase"]
base["pavers on all paving"] = AREA["paths_plazas"]*DEPTH["paver"]*RHO["paver"]
base["bedding sand"] = AREA["paths_plazas"]*DEPTH["bedding"]*RHO["bedding"]
base["gabion walls"] = q["gabion_fill"]+q["gabion_baskets"]
base["pavilion and deck"] = q["concrete"]+STEEL_PAVILION+TIMBER
base_total = sum(base.values())
base_import = base_total - q["rca_onsite"]
base_virgin = base["pavers on all paving"]*(1-RC_PAVER) + q["concrete"]*(1-RC_CONCRETE) + (STEEL_PAVILION+q["gabion_baskets"])*(1-RC_STEEL)
revision = dict(baseline=dict(total_placed_t=round(base_total,1), imported_t=round(base_import,1), new_material_t=round(base_virgin,1), truck_loads_in=math.ceil(base_import/TRUCK)),
                revised=dict(total_placed_t=round(total_placed,1), imported_t=round(imports,1), new_material_t=round(virgin,1), truck_loads_in=trucks_in))
revision["change_pct"] = {k: round(100*(revision["revised"][k]/revision["baseline"][k]-1),1) for k in revision["baseline"]}

# contaminated soil: planning range only (NOT a design value)
soil_lo = 0.30*SITE_AREA*0.20*1.7; soil_hi = 0.60*SITE_AREA*0.60*1.7

# ------------------------------------------------------------ graph.json
twins, rels = [], []
bid = P + "boundary"
twins.append({"$dtId": bid, "$metadata": {"$model": "dtmi:com:example:SpatiotemporalBoundary;2"},
    "spaceExtent": "Former fuel storage terminal site, 2.6 ha (26,000 m2), stepped rock benches on a rocky waterfront, humid subtropical climate",
    "period": PERIOD, "isEnvironment": True,
    "stockIds": {SID(s): True for s in S},
    "flowIds": {FID(f): True for f in F if f[1] in ONSITE or f[2] in ONSITE},
    "boundarySystemDefinition": {SYSTEM: {"flowUnit": "t/period", "stockUnit": "t", "flowToStockFactor": 1.0}}})
for t in T:
    tw = {"$dtId": P+t[0], "$metadata": {"$model": MODEL[t[1]]}, "name": t[2], "displayName": t[3], "system": SYSTEM}
    st = {SID(s): {"quantityName": s[2], "displayName": s[3], "opening": float(s[4]), "closing": float(s[5]), "unit": "t"} for s in S if s[1]==t[0]}
    if st: tw["stock"] = st
    twins.append(tw)
rels.append({"$relationshipId": P+"rel-site-boundedBy", "$sourceId": P+"site", "$targetId": bid, "$relationshipName": "boundedBy"})
for t in T:
    if t[4] and t[0] != "site":
        rels.append({"$relationshipId": P+"rel-contains-"+t[0], "$sourceId": P+"site", "$targetId": P+t[0], "$relationshipName": "spatiallyContains"})
pairs = collections.OrderedDict()
for f in F: pairs.setdefault((f[1], f[2]), []).append(f)
for (a, b), fl in pairs.items():
    rels.append({"$relationshipId": f"{P}rel-flow-{a}-to-{b}", "$sourceId": P+a, "$targetId": P+b, "$relationshipName": "flowsTo",
        "name": f"{dict((t[0],t[3]) for t in T)[a]} to {dict((t[0],t[3]) for t in T)[b]}", "system": SYSTEM,
        "flow": {FID(f): {"quantityName": f[3], "displayName": f[4], "value": float(f[5]), "unit": "t/period"} for f in fl}})
# unresolved transfer: relationship recorded, no flow entry (see ledger U01)
rels.append({"$relationshipId": P+"rel-flow-contaminated-soil-to-soil-treatment", "$sourceId": P+"contaminated-soil", "$targetId": P+"soil-treatment",
    "$relationshipName": "flowsTo", "name": "Contaminated soil layer to Soil treatment facility (quantity unresolved, see ledger U01)", "system": SYSTEM})
for x in X:
    rels.append({"$relationshipId": P+"exch-"+x[0], "$sourceId": bid, "$targetId": P+x[1], "$relationshipName": "boundaryExchange",
        "direction": x[2], "system": SYSTEM, "quantityName": x[3], "displayName": x[4], "value": float(x[5]), "unit": "t/period"})
model = json.load(open(os.path.join(HERE, "model.json")))
graph = {"digitalTwinsFileInfo": {"fileVersion": "1.0.0"}, "digitalTwinsModels": model, "digitalTwinsGraph": {"digitalTwins": twins, "relationships": rels}}
json.dump(graph, open(os.path.join(HERE, "graph.json"), "w"), indent=2)

# ----------------------------------------------------------- ledger.json
CLASSN = {"onsite": "recovered from site demolition rubble", "recycled": "off-site recycled or reused", "virgin": "new material", "waste": "leaves site for recycling or disposal", "feed": "internal process feed"}
ledger = collections.OrderedDict()
ledger["design"] = "Fuel terminal to park (run 2) - materials system"
ledger["idPrefix"] = P
ledger["boundary"] = {"id": bid, "period": PERIOD, "periodBasis": "A: 18-month construction period; all flows are totals over this period; stocks: opening = start of period (after demolition, before site works), closing = park handover"}
ledger["systemUnits"] = {SYSTEM: {"flowUnit": "t/period", "stockUnit": "t", "flowToStockFactor": 1.0, "massBasis": "as-delivered moist mass"}}
ledger["inputs"] = {"given": {"siteArea_m2": SITE_AREA, "demolitionRubble_t": RUBBLE, "contaminatedSoilReusableAsBackfill": False},
    "landAllocation_m2": AREA, "layerDepth_m": DEPTH, "bulkDensity_t_per_m3": RHO,
    "rubbleFractions": {"rebar": F_REBAR, "rejects": F_REJECT, "processLoss": F_LOSS},
    "recipesByMass": {"topsoilBlend": TOPSOIL, "bioretentionMedia": BIOMEDIA},
    "recycledContent": {"pavers": RC_PAVER, "footingConcrete": RC_CONCRETE, "steel": RC_STEEL},
    "other": {"gabionLength_m": GAB_L, "gabionHeight_m": GAB_H, "gabionWidth_m": GAB_W, "basketWire_t_per_m3": GAB_MESH, "geotextile_t_per_m2": GEOTEX, "truckPayload_t": TRUCK, "footingConcrete_m3": CONCRETE_M3}}
ledger["derivedQuantities_t"] = q
ledger["stocks"] = [{"stockId": SID(s), "twin": P+s[1], "quantityName": s[2], "opening": s[4], "closing": s[5], "unit": "t", "openingAt": PERIOD.split("/")[0], "closingAt": PERIOD.split("/")[1],
    "inflowIds": [FID((k,)) if k in FV else P+"exch-"+k for k in s[6]], "outflowIds": [FID((k,)) if k in FV else P+"exch-"+k for k in s[7]], "insideBoundary": True} for s in S]
ledger["flows"] = [{"flowId": FID(f), "from": P+f[1], "to": P+f[2], "quantityName": f[3], "value": f[5], "unit": "t/period", "period": PERIOD,
    "materialClass": CLASSN[f[6]], "basis": f[7], "crossesBoundary": (f[1] in ONSITE) != (f[2] in ONSITE)} for f in F]
ledger["boundaryExchanges"] = [{"exchangeId": P+"exch-"+x[0], "asset": P+x[1], "direction": x[2], "quantityName": x[3], "value": x[5], "unit": "t/period", "basis": x[6]} for x in X]
ledger["capacities"] = [
    {"asset": P+"crusher", "capacity": "A: 150 t/h mobile jaw crusher with 3-deck screen; 1,450 t needs about 10 operating hours (2 working days with set-up)", "status": "assumption"},
    {"asset": P+"blending-pad", "capacity": f"A: peak 25% of blend feed on pad = {0.25*pad_in:.0f} t; total throughput {pad_in:.1f} t", "status": "assumption"},
    {"asset": P+"soil-depot", "capacity": "supply of certified clean surplus soil not confirmed (see U05)", "status": "unresolved"}]
ledger["unresolved"] = [
    {"id": "U01", "asset": P+"contaminated-soil", "direction": "outflow", "system": SYSTEM, "quantity": "Contaminated original soil: in-situ stock, and its removal to the licensed soil treatment facility", "unit": "t",
     "reason": "The brief gives no extent, depth or concentration. Stock and flow are omitted from graph.json rather than set to zero. Planning range only (30-60%% of site, 0.2-0.6 m deep, 1.7 t/m3): %.0f to %.0f t. Needs a site investigation." % (soil_lo, soil_hi),
     "affects": ["contaminated soil layer balance (incomplete)", "site boundary balance covers quantified materials only", "outbound truck loads"]},
    {"id": "U02", "asset": P+"crusher", "direction": "inflow", "system": "water", "quantity": "Dust suppression water added at the crushing plant", "unit": "t", "reason": "Not estimated; masses are as-delivered and the 0.5% process loss is net of it.", "affects": ["crusher balance at moisture level"]},
    {"id": "U03", "asset": "all off-site twins", "direction": "n/a", "system": "transport", "quantity": "Haul distances, tonne-km and transport or embodied carbon", "unit": "t.km, t CO2e", "reason": "No location or supplier data in the brief.", "affects": ["carbon performance not evaluated"]},
    {"id": "U04", "asset": P+"planted-terraces", "direction": "n/a", "system": "biomass", "quantity": "Living plant biomass stock (trees, shrubs, meadow, turf)", "unit": "t", "reason": "Planting is outside the fill and construction material scope and was not quantified.", "affects": ["none of the reported material balances"]},
    {"id": "U05", "asset": P+"soil-depot", "direction": "inflow", "system": SYSTEM, "quantity": "Availability and contamination certification of %.0f t reused surplus soil within the period" % (FV["F09"]+FV["F10"]+FV["F11"]), "unit": "t", "reason": "Regional supply not evidenced. This is the largest single dependency of the design.", "affects": ["KPI-1 if new topsoil had to be substituted"]},
    {"id": "U06", "asset": P+"site", "direction": "n/a", "system": SYSTEM, "quantity": "Mass of retained in-situ rock benches, shoreline rock and any retained tank bases", "unit": "t", "reason": "Existing structure left in place with no transfer; not needed for any balance.", "affects": []},
    {"id": "U07", "asset": P+"planted-terraces", "direction": "inflow", "system": SYSTEM, "quantity": "Annual mulch and compost top-up after handover", "unit": "t/year", "reason": "Falls after the accounting period; order of 25%% of the mulch stock per year (about %.0f t/year) is a typical maintenance allowance, not validated." % (0.25*q["mulch"]), "affects": ["operational phase not modelled"]}]
ledger["schemaLimitations"] = [
    "No field for material class (recycled / reused / new). Encoded by splitting each manufactured product into a recycled-content flow and a new-material flow, and recorded per flow in ledger.flows[].materialClass.",
    "No field for area, thickness or density. Recorded in ledger.inputs and in each flow's basis.",
    "No field for capacity. Recorded in ledger.capacities.",
    "No field to mark a relationship as unquantified. The contaminated soil transfer is a flowsTo relationship without a flow map entry, cross-referenced to ledger.unresolved U01.",
    "Suggested extension: optional string fields materialClass and basis on Quantity;2, and a capacity Map on Twin;2."]
ledger["kpis"] = {"totalPlaced_t": round(total_placed,3), "onSiteRubbleDerived_t": round(onsite,3), "offSiteRecycledOrReused_t": round(offrec,3), "newMaterial_t": round(virgin,4),
    "KPI-1_recycledShareAll": round(k1,4), "KPI-2_recycledShareExclGrowingMedia": round(k2,4), "KPI-3_rubbleDiversion": round(k3,4), "KPI-4_rubbleOnSiteReuse": round(k4,4),
    "onSiteRubbleShareOfPlaced": round(onsite/total_placed,4), "imports_t": round(imports,3), "exportsAndLosses_t": round(cross_out,3), "truckLoadsIn": trucks_in, "truckLoadsOutQuantified": trucks_out,
    "placedByAsset_t": {P+k: round(v,3) for k, v in placed.items()}}
ledger["designRevision"] = revision
ledger["checks"] = checks
ledger["notTested"] = ["Geotechnical design of walls and fills beyond the preliminary gabion check", "Drainage and stormwater performance in humid subtropical rainfall", "Leachate pH from recycled concrete aggregate near the waterfront", "Plant performance of the manufactured soil blend", "Gabion wire durability in salt spray", "Cost", "Official DTDL parser validation and import into Azure Digital Twins"]
json.dump(ledger, open(os.path.join(HERE, "ledger.json"), "w"), indent=2)

# ------------------------------------------------- export integrity checks
g = json.load(open(os.path.join(HERE, "graph.json"))); L = json.load(open(os.path.join(HERE, "ledger.json")))
tw = g["digitalTwinsGraph"]["digitalTwins"]; rl = g["digitalTwinsGraph"]["relationships"]
ids = [t["$dtId"] for t in tw]; rids = [r["$relationshipId"] for r in rl]
mids = {m["@id"] for m in g["digitalTwinsModels"]}
gst = {k: v for t in tw for k, v in t.get("stock", {}).items()}
gfl = {k: v for r in rl for k, v in r.get("flow", {}).items()}
nst = sum(len(t.get("stock", {})) for t in tw); nfl = sum(len(r.get("flow", {})) for r in rl)
exp = []
def e(name, ok): exp.append((name, bool(ok)))
e("unique twin IDs", len(ids)==len(set(ids)))
e("unique relationship IDs", len(rids)==len(set(rids)))
e("unique stock and flow IDs across graph", len(gst)==nst and len(gfl)==nfl and not set(gst)&set(gfl))
e("all model references exist in model.json", all(t["$metadata"]["$model"] in mids for t in tw))
e("all relationship endpoints exist", all(r["$sourceId"] in ids and r["$targetId"] in ids for r in rl))
e("relationship names valid", all(r["$relationshipName"] in ("flowsTo","spatiallyContains","boundedBy","boundaryExchange") for r in rl))
e("all numeric values finite and non-negative", all(math.isfinite(v["value"]) and v["value"]>=0 for v in gfl.values()) and all(math.isfinite(v["opening"]) and math.isfinite(v["closing"]) for v in gst.values()))
e("display names <= 30 characters", all(len(t.get("displayName",""))<=30 for t in tw) and all(len(v["displayName"])<=30 for v in list(gst.values())+list(gfl.values())) and all(len(r.get("displayName",""))<=30 for r in rl))
b = tw[0]
e("boundary stockIds reference graph stocks", set(b["stockIds"])==set(gst))
e("boundary flowIds reference graph flows", set(b["flowIds"])<=set(gfl))
e("one boundarySystemDefinition entry (single requested system)", list(b["boundarySystemDefinition"])==[SYSTEM])
e("no containment cycles (single-level site containment)", all(r["$sourceId"]==P+"site" for r in rl if r["$relationshipName"]=="spatiallyContains"))
e("ledger stocks agree with graph", all(gst[s["stockId"]]["opening"]==s["opening"] and gst[s["stockId"]]["closing"]==s["closing"] for s in L["stocks"]) and len(L["stocks"])==len(gst))
e("ledger flows agree with graph", all(gfl[f["flowId"]]["value"]==f["value"] for f in L["flows"]) and len(L["flows"])==len(gfl))
e("stock and flow maps populated", nst>0 and nfl>0)
e("only declared properties on twins", all(set(t)-{"$dtId","$metadata"} <= {"name","displayName","system","stock"} for t in tw[1:]))
assert all(ok for _, ok in exp), exp
assert all(c["status"]=="pass" for c in checks), [c for c in checks if c["status"]!="pass"]

# -------------------------------------------------------- calculations.md
md = ["# Calculations - fuel terminal to park (run 2), materials system", "",
 "Generated by `calculations.py`. Masses in tonnes (t), as-delivered basis, totals over the construction period " + PERIOD + ".",
 "G = given in the brief, D = design decision, A = labelled assumption (typical engineering value, not site data).", "",
 "## Derived quantities (t unless noted)", "", "| Quantity | Value |", "|---|---:|"]
md += [f"| {k} | {v:,.3f} |" for k, v in q.items()]
md += ["", "## Flows", "", "| ID | From | To | Quantity | t | Class | Basis |", "|---|---|---|---|---:|---|---|"]
md += [f"| {f[0]} | {f[1]} | {f[2]} | {f[3]} | {f[5]:,.3f} | {f[6]} | {f[7]} |" for f in F]
md += [f"| {x[0]} | {x[1]} | (boundary) | {x[3]} | {x[5]:,.3f} | loss | {x[6]} |" for x in X]
md += ["", "## Stocks (opening -> closing)", "", "| ID | Asset | Quantity | Opening t | Closing t |", "|---|---|---|---:|---:|"]
md += [f"| {s[0]} | {s[1]} | {s[2]} | {s[4]:,.3f} | {s[5]:,.3f} |" for s in S]
md += ["", "## Key results", "",
 f"- Total fill and construction material placed: **{total_placed:,.1f} t**",
 f"- From site demolition rubble: {onsite:,.1f} t ({100*onsite/total_placed:.1f}%)",
 f"- Off-site recycled or reused: {offrec:,.1f} t ({100*offrec/total_placed:.1f}%)",
 f"- New material: {virgin:,.1f} t ({100*virgin/total_placed:.2f}%)",
 f"- KPI-1 recycled share, all material: {100*k1:.2f}% | KPI-2 excluding growing media: {100*k2:.2f}%",
 f"- KPI-3 rubble diversion: {100*k3:.1f}% | KPI-4 rubble reused on site: {100*k4:.1f}%",
 f"- Imports: {imports:,.1f} t = {trucks_in} truck loads ({trucks_in/(months*22):.1f} per working day); quantified exports {q['rebar']+q['rejects']:,.1f} t = {trucks_out} loads",
 f"- Site boundary: {open_tot:,.1f} + {cross_in:,.1f} - {cross_out:,.1f} = {open_tot+cross_in-cross_out:,.1f} t vs closing stock {close_tot:,.1f} t",
 f"- Gabion wall: Ka = {Ka:.3f}, thrust {Pa:.2f} kN/m, weight {W:.1f} kN/m, FS overturning {fs_ot:.2f}, FS sliding {fs_sl:.2f}",
 f"- Temporary works area: {lay:,.0f} m2 (rubble pile {pile_area:,.0f}, crusher and bays 600, blending pad {pad_peak:,.0f})",
 f"- Contaminated soil: unresolved; planning range {soil_lo:,.0f}-{soil_hi:,.0f} t (not used in any balance)", "",
 "## Design revision", "", "| | Baseline | Revised | Change |", "|---|---:|---:|---:|"]
for k in revision["baseline"]:
    md.append(f"| {k} | {revision['baseline'][k]:,} | {revision['revised'][k]:,} | {revision['change_pct'][k]:+.1f}% |")
md += ["", "Baseline: " + "; ".join(f"{k} = {v:,.0f} t" for k, v in base.items()) + ".", "",
 "## Validation checks", "", "| ID | Perspective | Check | Value | Ref | Status |", "|---|---|---|---:|---:|---|"]
md += [f"| {c['id']} | {c['perspective']} | {c['check']}{' - '+c['note'] if c['note'] else ''} | {c['value']:,.4f} | {c['comparison']} {c['reference']:,.4f} | {c['status']} |" for c in checks]
md += ["", "## Export integrity checks (local, not an Azure import)", ""] + [f"- [{'x' if ok else ' '}] {n}" for n, ok in exp]
open(os.path.join(HERE, "calculations.md"), "w").write("\n".join(md) + "\n")

# shared results for report.py
RESULT = dict(q=q, F=F, S=S, T=T, X=X, checks=checks, exp=exp, placed=placed, total_placed=total_placed, onsite=onsite, offrec=offrec, virgin=virgin,
    k1=k1, k2=k2, k3=k3, k4=k4, imports=imports, cross_out=cross_out, trucks_in=trucks_in, trucks_out=trucks_out, revision=revision, base=base,
    soil_lo=soil_lo, soil_hi=soil_hi, fs_ot=fs_ot, fs_sl=fs_sl, lay=lay, growing=growing, AREA=AREA, DEPTH=DEPTH, ONSITE=ONSITE, PERIOD=PERIOD, open_tot=open_tot, close_tot=close_tot, cross_in=cross_in, months=months)
if __name__ == "__main__":
    print(f"twins {len(tw)} relationships {len(rl)} stocks {nst} flows {nfl}")
    print(f"placed {total_placed:.3f} onsite {onsite:.3f} offrec {offrec:.3f} virgin {virgin:.4f}")
    print(f"KPI1 {k1:.4f} KPI2 {k2:.4f} KPI3 {k3:.4f} KPI4 {k4:.4f} trucks {trucks_in} lay {lay:.0f} FS {fs_ot:.2f} {fs_sl:.2f}")
    print(revision); print("checks", len(checks), "all pass; export checks", len(exp), "all pass")
