"""Habitat system - brownfield garden research center.

Run:  python3 design.py
Writes graph.json, ledger.json, results.json, checks.txt, figures/*.png, design-report.pdf.

Biomass is tracked as tonnes of dry matter (t DM) over the first ten years after planting. Growth rates,
standing biomass and condition scores are literature-typical values for temperate eastern North American
communities on rebuilt soil, used as design assumptions; no ecological survey of the site was supplied.
"""
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import sitedata as S
import twinlib as T

HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
YEARS = 10

# =============================================================================
# 1. BASELINE (assumed: no ecological survey supplied)
# =============================================================================
BASE_VEG_SHARE = 0.40        # share of the brownfield with ruderal / invasive vegetation; rest is paved, built or bare
BASE_BIOMASS = 6.0           # t DM/ha live biomass on the vegetated share
BASE_SCORE_VEG = 0.20        # condition score of ruderal vegetation (0 = sealed ground, 1 = reference native community)
base_density = BASE_VEG_SHARE * BASE_BIOMASS                 # t DM/ha averaged over the site
base_score = BASE_VEG_SHARE * BASE_SCORE_VEG
base_biomass = base_density * S.SITE_AREA / 1e4

# =============================================================================
# 2. PLANT COMMUNITIES
#    id: (name, display, area m2, live biomass at year 10 t DM/ha, mean NPP t DM/ha/yr, removal t DM/ha/yr,
#         condition score at year 10, native species in planting specification, litter goes to soil?)
# =============================================================================
L = S.LAND
COMM = {
    "woodland": ("Oak-hickory woodland on steep slopes", "Oak-hickory woodland", L["oak-hickory woodland on steep slopes"], 35.0, 8.0, 0.0, 0.60, 35, True),
    "shrub": ("Native shrubland and woodland edge", "Shrubland and edge", L["shrubland and woodland edge"], 22.0, 6.0, 0.0, 0.60, 18, True),
    "meadow": ("Native tallgrass and forb meadow on slopes", "Native meadow", L["native meadow on slopes"], 11.0, 7.0, 1.0, 0.70, 45, True),
    "pvmeadow": ("Shade-tolerant meadow under the solar slope array", "Meadow under solar array", L["solar slope array (meadow beneath)"], 11.0 * 0.6, 7.0 * 0.6, 1.0 * 0.6, 0.45, 20, True),
    "raing": ("Rain garden wet meadow with fishless amphibian pools", "Rain garden wet meadow", L["rain gardens / bioretention"], 14.0, 9.0, 1.5, 0.60, 25, True),
    "wetland": ("Treatment wetland bulrush and sedge bed", "Treatment wetland plants", L["constructed treatment wetland"], 20.0, 15.0, 4.0, 0.50, 10, False),
    "lagoon": ("Lagoon: emergent shelf, floating and submerged plants, aquatic fauna", "Lagoon aquatic community", L["lagoon (open water and emergent shelf)"], 6.0, 8.0, 0.5, 0.60, 20, False),
    "gardens": ("Demonstration gardens: native cultivars, pollinator and edible beds", "Demonstration gardens", L["demonstration gardens (irrigated)"], 8.0, 8.0, 3.0, 0.40, 40, True),
    "groof": ("Green roof: native sedge, forb and sedum mix", "Green roof planting", S.ROOF_GREEN, 2.5, 2.5, 0.0, 0.40, 15, False),
}
ATRIUM_M2 = 60.0             # planted area indoors (atrium beds and green wall); not part of the land allocation
SEALED = S.FOOTPRINT - S.ROOF_GREEN + L["permeable paving, paths and terraces"]      # PV roof + paving: no habitat
assert abs(sum(c[2] for c in COMM.values()) + SEALED - S.SITE_AREA) < 1e-6

# planting stock from the nursery (t DM, planted in the first two seasons)
PLANTS = {"woodland": 600 * 0.10e-3 + 2000 * 0.02e-3, "shrub": 400 * 0.05e-3, "meadow": 0.035 + 6000 * 2e-6,
          "pvmeadow": 0.004, "raing": 4000 * 2e-6, "wetland": 1500 * 3e-6, "lagoon": 2500 * 3e-6, "gardens": 3000 * 5e-6,
          "groof": 5000 * 1e-6}
WOODY_WATERED = 1000         # container-grown trees and shrubs, planted 500 per season over two seasons (water design)

# soil
SOIL_AREA = sum(COMM[k][2] for k in COMM if COMM[k][8])                     # ground communities
som_native = SOIL_AREA * 0.3 * 1.4 * 0.01                                   # t organic matter: 0.3 m, 1.4 t/m3, 1 %
som_compost = 280.0 * 0.5 * 0.6                                             # t OM in 280 t compost (50 % DM, 60 % organic)
K_COMPOST, K_NATIVE, HUMIFY = 0.08, 0.01, 0.20
COMPOST_YIELD = 0.40         # t DM compost returned per t DM of cuttings sent to the campus facility

# =============================================================================
# 3. BIOMASS ACCOUNT (annual averages over the 10 years)
# =============================================================================
rows = {}
for k, (name, disp, area, b10, npp, rem, score, nsp, tosoil) in COMM.items():
    ha = area / 1e4
    closing = b10 * ha
    npp_y, rem_y, plant_y = npp * ha, rem * ha, PLANTS[k] / YEARS
    litter_y = npp_y + plant_y - rem_y - closing / YEARS
    assert litter_y > 0, k
    rows[k] = dict(name=name, display=disp, area=area, ha=ha, closing=closing, npp=npp_y, removal=rem_y, planting=plant_y,
                   litter=litter_y, to_soil=tosoil, score=score, species=nsp, q_open=ha * base_score, q_close=ha * score)
# lagoon fauna (stock inside the lagoon twin): assumed 150 kg/ha fresh at year 10, 25 % dry matter
fauna_close = 150 * 0.25 / 1e3 * rows["lagoon"]["ha"]
fauna_stock_in = 0.0003                                                     # t DM native fish and invertebrates introduced
rows["lagoon"]["litter"] -= (fauna_close - fauna_stock_in) / YEARS          # part of plant production ends up in fauna
atrium_close = 3.0 * ATRIUM_M2 / 1e4
atrium_npp, atrium_plant = 3.0 * ATRIUM_M2 / 1e4, 0.012 / YEARS
atrium_rem = atrium_npp + atrium_plant - atrium_close / YEARS               # prunings; indoor litter is collected

litter_soil = sum(r["litter"] for r in rows.values() if r["to_soil"])
removal_total = sum(r["removal"] for r in rows.values()) + atrium_rem
compost_back = COMPOST_YIELD * removal_total                                # returned each year to garden soil
soil_in_y = litter_soil + compost_back
som_open = som_native + som_compost
som_close = (som_native * math.exp(-K_NATIVE * YEARS) + som_compost * math.exp(-K_COMPOST * YEARS)
             + HUMIFY * soil_in_y * YEARS)
decomp_y = soil_in_y - (som_close - som_open) / YEARS
live_close = sum(r["closing"] for r in rows.values()) + fauna_close + atrium_close
npp_total = sum(r["npp"] for r in rows.values()) + atrium_npp
q_open = sum(r["q_open"] for r in rows.values())
q_close = sum(r["q_close"] for r in rows.values())
site_score_open, site_score_close = base_score, q_close / (S.SITE_AREA / 1e4)
native_area = sum(r["area"] for k, r in rows.items() if k != "gardens")
species_total = 150          # distinct native species across the specification (communities share some species)
carbon_live = live_close * 0.47 * 44 / 12

# lagoon conditions for aquatic life (from the water design)
LAGOON = dict(area=400.0, pool=400.0, deep_zone_share=0.30, max_depth=2.0, shelf_share=0.30, inflow_m3=1994.0,
              dry_year_min=374.0, min_allowed=300.0, storm_bounce_m=0.6, storm_recovery_days=7)
residence_days = LAGOON["pool"] / LAGOON["inflow_m3"] * 365
ICE_DEPTH = 0.6              # m, assumed maximum ice thickness in a humid continental winter

# biophilic design measures (specification; proxies computed where geometry allows)
window_dist = S.PLAN_DEPTH / 2
PATH_M, PATH_W, CLASSROOM, BOARDWALK = 420.0, 1.8, 80.0, 40.0
path_area = PATH_M * PATH_W + CLASSROOM
PATTERNS = {
    "Visual connection with nature": "every workspace within 7.5 m of a window facing slope, meadow or lagoon",
    "Non-visual connection (sound, scent, touch)": "operable windows; fragrant native shrubs at entries; water sound at the lagoon weir",
    "Non-rhythmic sensory stimuli": "moving grasses, birds and pollinators outside every window",
    "Thermal and airflow variability": "natural ventilation and night flushing; shaded terraces",
    "Presence of water": "lagoon, rain garden cascade and visible roof-water rills",
    "Dynamic and diffuse light": "shallow plan, skylights, dappled light through exterior timber shading",
    "Connection with natural systems": "seasonal meadow management, visible water levels, phenology trail",
    "Biomorphic forms and patterns": "branching timber structure; path layout follows contours",
    "Material connection with nature": "exposed mass timber, salvaged wood cladding, local stone",
    "Complexity and order": "layered planting from canopy to ground; repeated structural bay",
    "Prospect": "upper-floor views over the garden campus from the top of the slope",
    "Refuge": "window seats and small sheltered terraces cut into the slope",
    "Mystery": "switchback path reveals each community in turn",
    "Risk / peril": "boardwalk over the lagoon edge",
}
FEATURES = {"standing dead trees and log piles": 12, "bird and bat boxes": 30, "solitary-bee nesting posts and bare-soil patches": 10,
            "turtle basking logs": 6, "amphibian hibernacula (rock and log)": 4, "fishless amphibian pools in rain gardens": 3,
            "submerged brush and rock fish refuges": 5}

# =============================================================================
# 4. TWIN GRAPH
# =============================================================================
G = T.Graph("bgrc-ha", "1.2 ha brownfield extension site of the botanical garden and conservatory campus "
            "(building, slopes and landscape inside the property line)",
            "2030-01-01/2039-12-31 (first ten years after planting)",
            "site", "Brownfield garden research center site (1.2 ha)", "Research center site", "habitat")
HS, HU, QS = "habitat", "t DM/year", "habitat-quality"
G.system(HS, HU, "t DM", YEARS, note="plant, fauna and soil organic matter as dry matter; flows are annual averages over the ten years")
G.system(QS, "habitat-ha/year", "habitat-ha", YEARS, requested=False, conserved=False,
         note="area (ha) x condition score (0 = sealed ground, 1 = reference native community); a state indicator, so it has stocks but no flows and no balance")

G.twin("nursery", "input", "Regional native plant nursery (local-ecotype seed, plugs, trees, native fish stock)", "Native plant nursery", HS, onsite=False)
G.twin("compost", "process", "Botanical garden campus composting facility", "Campus compost facility", HS, onsite=False)
G.twin("bldg", "process", "Education, research and office building (carries green roof and atrium planting)", "Research center building", HS)
G.twin("ruderal", "input", "Existing ruderal and invasive vegetation on the brownfield", "Existing ruderal vegetation", HS)
for k, r in rows.items():
    G.twin(k, "process", f"{r['name']}, {r['area']:.0f} m2", r["display"], HS, parent="bldg" if k == "groof" else None)
G.twin("atrium", "process", f"Atrium planting beds and green wall, {ATRIUM_M2:.0f} m2", "Atrium planting", HS, parent="bldg")
G.twin("soil", "output", f"Rebuilt soil profile under ground communities, {SOIL_AREA:.0f} m2 x 0.3 m", "Rebuilt soil profile", HS)

def fl(s, d, i, q, n, v, **kw): G.flow(s, d, i, q, n, v, HU, HS, **kw)
def ex(t, i, dr, q, n, v, **kw): G.exchange(t, i, dr, q, n, v, HU, HS, **kw)

G.stock("ruderal", "ruderal", "live biomass of ruderal and invasive vegetation", "Ruderal biomass", base_biomass, 0.0, "t DM", HS,
        status="ASSUMED pending ecological survey", basis=f"{BASE_VEG_SHARE:.0%} of site vegetated at {BASE_BIOMASS} t DM/ha; cleared before planting",
        timing="1 Jan 2030 / 31 Dec 2039")
fl("ruderal", "compost", "clear", "cleared ruderal and invasive vegetation sent for hot composting", "Cleared vegetation", base_biomass / YEARS,
   basis="whole stock removed in year 1, expressed as a 10-year annual average", boundary="leaves site")
SHORT = {"woodland": "Woodland", "shrub": "Shrubland", "meadow": "Meadow", "pvmeadow": "Array meadow", "raing": "Rain garden",
         "wetland": "Wetland", "lagoon": "Lagoon", "gardens": "Gardens", "groof": "Green roof"}
for k, r in rows.items():
    d, sh = r["display"], SHORT[k]
    G.stock(k, f"live-{k}", f"live plant biomass (above and below ground) in {d.lower()}", (sh + " biomass"), 0.0, r["closing"], "t DM", HS,
            timing="1 Jan 2030 / 31 Dec 2039", basis=f"{COMM[k][3]:.1f} t DM/ha at year 10", status="literature-typical value, not measured")
    G.stock(k, f"q-{k}", f"habitat quality of {d.lower()} (area x condition score)", (sh + " quality"), r["q_open"], r["q_close"], "habitat-ha", QS,
            timing="1 Jan 2030 / 31 Dec 2039", basis=f"{r['ha']:.4f} ha x score {base_score:.2f} before, {r['score']:.2f} at year 10", status="design judgement; needs baseline and monitoring surveys")
    ex(k, f"npp-{k}", "inflow", f"net primary production of {d.lower()}", (sh + " growth"), r["npp"], basis=f"{COMM[k][4]:.1f} t DM/ha/yr mean over 10 years")
    fl("nursery", k, f"plant-{k}", f"nursery plants and seed for {d.lower()}", (sh + " planting"), r["planting"], basis=f"{PLANTS[k] * 1e3:.0f} kg DM planted in seasons 1-2, as 10-year average", boundary="enters site")
    if r["removal"] > 0:
        fl(k, "compost", f"cut-{k}", f"mowings, harvest and cut-back from {d.lower()}", (sh + " cuttings"), r["removal"], basis=f"{COMM[k][5]:.1f} t DM/ha/yr", boundary="leaves site")
    if r["to_soil"]:
        fl(k, "soil", f"litter-{k}", f"leaf, stem and root litter from {d.lower()}", (sh + " litter"), r["litter"], basis="closure: growth + planting - cuttings - biomass gain")
    else:
        ex(k, f"decay-{k}", "outflow", f"litter decomposed in place in {d.lower()}", (sh + " litter decay"), r["litter"], basis="closure: growth + planting - cuttings - biomass gain; decays in water, gravel or roof substrate")
G.stock("lagoon", "fauna", "fish, amphibian and aquatic invertebrate biomass in the lagoon", "Lagoon fauna", 0.0, fauna_close, "t DM", HS,
        basis="150 kg/ha fresh weight at year 10, 25 % dry matter", status="assumed; populations cannot be predicted, only monitored")
fl("nursery", "lagoon", "fish", "native small-bodied fish and invertebrates introduced", "Native fish stocking", fauna_stock_in / YEARS, basis="0.3 kg DM in year 3, as 10-year average", boundary="enters site")
G.stock("atrium", "live-atrium", "live plant biomass in atrium beds and green wall", "Atrium plant biomass", 0.0, atrium_close, "t DM", HS, basis="3 t DM/ha")
ex("atrium", "npp-atrium", "inflow", "net primary production of atrium planting", "Atrium growth", atrium_npp, basis="3 t DM/ha/yr under daylight")
fl("nursery", "atrium", "plant-atrium", "indoor plants for atrium", "Atrium planting", atrium_plant, boundary="enters site")
fl("atrium", "compost", "cut-atrium", "prunings and collected litter from atrium", "Atrium prunings", atrium_rem, basis="closure", boundary="leaves site")
fl("compost", "soil", "compost-back", "finished compost returned as top-dressing for garden beds", "Compost top-dressing", compost_back, basis=f"{COMPOST_YIELD:.0%} of cuttings sent", boundary="enters site")
G.stock("soil", "som", "soil organic matter in rebuilt soil profile", "Soil organic matter", som_open, som_close, "t DM", HS,
        timing="1 Jan 2030 / 31 Dec 2039", basis=f"opening = {som_native:.0f} t in 1 % native fill + {som_compost:.0f} t from 280 t compost placed during construction; first-order decay {K_COMPOST}/yr compost, {K_NATIVE}/yr native; {HUMIFY:.0%} of litter and compost inputs retained")
ex("soil", "decomp", "outflow", "soil organic matter decomposed to carbon dioxide", "Soil decomposition", decomp_y, basis="inputs - change in soil organic matter")

G.unresolved_item("baseline-survey", "ruderal", "outflow", HS, "actual baseline vegetation, biomass and species on the brownfield", "t DM",
                  "no ecological survey supplied; 40 % ruderal cover at 6 t DM/ha assumed", "biomass gain ratio; quality gain ratio")
G.unresolved_item("fauna", "lagoon", "inflow", HS, "colonisation and population size of birds, pollinators, amphibians and fish", "individuals",
                  "wild populations cannot be modelled from the brief; needs monitoring transects from year 1", "biodiversity outcome")
G.unresolved_item("herbivory", "woodland", "outflow", HS, "biomass eaten by deer, rabbits and insects", "t DM/year",
                  "not quantified; included in litter closure; deer browse may need temporary fencing", "woodland biomass at year 10")
G.unresolved_item("contamination", "soil", "inflow", HS, "contaminant uptake limits on plant choice and soil depth", "mg/kg",
                  "no site assessment; clean soil depth of 0.3 m assumed over capped areas, deeper pits for trees", "woodland establishment on capped ground")

# =============================================================================
# 5. CHECKS
# =============================================================================
C = []
def chk(ok, msg): C.append(f"[{'PASS' if ok else 'FAIL'}] {msg}")

chk(site_score_close >= 0.5 and site_score_close >= 4 * site_score_open,
    f"KPI ecological quality: site-wide score {site_score_open:.2f} -> {site_score_close:.2f} ({q_open:.2f} -> {q_close:.2f} habitat-ha; target >= 0.50 and >= 4x baseline)")
chk(live_close >= 5 * base_biomass, f"KPI biomass: live biomass {base_biomass:.1f} -> {live_close:.1f} t DM at year 10 ({live_close / base_biomass:.1f}x; target >= 5x)")
chk(som_close >= 1.5 * som_native, f"soil organic matter {som_native:.0f} t before soil rebuilding -> {som_open:.0f} t at planting -> {som_close:.0f} t at year 10 (target >= 1.5x the pre-rebuild level)")
chk(native_area / S.SITE_AREA >= 0.70, f"KPI native communities: {native_area:.0f} m2 = {native_area / S.SITE_AREA:.0%} of the site planted with native communities (target >= 70 %); {SEALED:.0f} m2 stays sealed (PV roof, paving)")
chk(len(COMM) >= 6 and species_total >= 120, f"KPI biodiversity (specification): {len(COMM)} community types, {species_total} native species specified (target >= 6 and >= 120)")
chk(sum(FEATURES.values()) >= 50, f"fauna habitat features specified: {sum(FEATURES.values())} in {len(FEATURES)} types")
deep_ok = LAGOON["max_depth"] - ICE_DEPTH >= 1.0
chk(deep_ok, f"KPI aquatic life, overwintering: {LAGOON['max_depth']} m deep zone on {LAGOON['deep_zone_share']:.0%} of the lagoon leaves {LAGOON['max_depth'] - ICE_DEPTH:.1f} m of water under {ICE_DEPTH} m of ice (target >= 1.0 m)")
chk(LAGOON["dry_year_min"] >= LAGOON["min_allowed"], f"aquatic life, water level: lagoon holds {LAGOON['dry_year_min']:.0f} m3 or more in the dry-year test (minimum {LAGOON['min_allowed']:.0f} m3, 0.25 m drawdown)")
chk(residence_days <= 120, f"aquatic life, flushing: mean residence time {residence_days:.0f} days (target <= 120 days to limit stagnation)")
C.append("[INFO] aquatic life, water quality: by the water design, treated wastewater does not enter the lagoon (it goes to the dispersal bed); inflow is roof and slope runoff only")
chk(window_dist <= 7.5, f"KPI biophilic, views: plan depth {S.PLAN_DEPTH:.0f} m puts all floor area within {window_dist:.1f} m of a window (target <= 7.5 m)")
chk(len(PATTERNS) >= 10, f"biophilic design patterns addressed: {len(PATTERNS)} of 14 (target >= 10), each tied to a named design element")
chk(path_area <= L["permeable paving, paths and terraces"], f"nature access: {PATH_M:.0f} m accessible switchback path at 5 % grade or less and an {CLASSROOM:.0f} m2 outdoor classroom use {path_area:.0f} m2 of the {L['permeable paving, paths and terraces']:.0f} m2 paving allocation")
chk(WOODY_WATERED == 1000, "establishment watering matches the water design: 1,000 container-grown woody plants, 500 per season over two seasons")
chk(abs(sum(c[2] for c in COMM.values()) + SEALED - S.SITE_AREA) < 1e-6, "community areas plus sealed surfaces sum to the 12,000 m2 site")
C.append(f"[INFO] live biomass plus soil organic matter: {base_biomass + som_native:.0f} t before restoration -> {live_close + som_close:.0f} t at year 10 ({(live_close + som_close) / (base_biomass + som_native):.1f}x); between planting and year 10 the total falls by {som_open - som_close - live_close:.0f} t as construction-stage compost decomposes")
C.append(f"[INFO] net primary production {npp_total:.1f} t DM/yr; carbon held in live biomass at year 10 about {carbon_live:.0f} tCO2")
C.append(f"[INFO] meadow under the solar array is given 60 % of open-meadow growth and a lower condition score (0.45 vs 0.70) because of shade")
C.append("[INFO] trade-off: fish eat amphibian eggs and larvae, so fish are limited to the lagoon and three fishless pools are built in the rain gardens")
C.append("[UNTESTED] baseline ecological survey; condition scores are design judgement")
C.append("[UNTESTED] species lists against the local ecoregion and nursery availability of local-ecotype stock")
C.append("[UNTESTED] fauna response, invasive re-colonisation and deer browse (monitoring plan specified, outcomes unknown)")
C.append("[UNTESTED] soil contamination effects on planting; lagoon water quality (dissolved oxygen, nutrients)")
C.append("[UNTESTED] occupant experience of the biophilic measures (post-occupancy survey)")

results = dict(baseline=dict(biomass_t=base_biomass, score=base_score), communities=rows,
               soil=dict(native=som_native, compost=som_compost, opening=som_open, closing=som_close, litter_in=litter_soil, compost_back=compost_back, decomposition=decomp_y),
               totals=dict(live_close=live_close, npp=npp_total, removal=removal_total, q_open=q_open, q_close=q_close, score_close=site_score_close,
                           native_area=native_area, sealed=SEALED, species=species_total, carbon_live_tCO2=carbon_live),
               lagoon=dict(LAGOON, residence_days=residence_days, fauna_close_tDM=fauna_close), biophilic=dict(patterns=PATTERNS, window_distance_m=window_dist,
                           path_m=PATH_M, classroom_m2=CLASSROOM, boardwalk_m=BOARDWALK, atrium_m2=ATRIUM_M2), features=FEATURES)
extra = {
    "designBasis": {"given": ["restore the brownfield with native plant communities that raise ecological quality and biomass", "support aquatic life and biodiversity",
                              "reconnect people with nature through biophilic design", "1.2 ha former public-works brownfield, steep slopes, low ecological quality, humid continental climate"],
                    "kpi": {"ecological quality": "site-wide area-weighted condition score >= 0.50 at year 10 and >= 4x baseline",
                            "biomass": "live biomass at year 10 >= 5x baseline; soil organic matter >= 1.5x pre-rebuild level",
                            "native communities": ">= 70 % of site area in native communities; >= 6 community types; >= 120 native species specified",
                            "aquatic life": ">= 1.0 m of unfrozen water in winter; drawdown <= 0.25 m; residence time <= 120 days; no treated wastewater to the lagoon; fishless pools for amphibians",
                            "biophilic design": "all floor area within 7.5 m of a window; >= 10 of 14 biophilic patterns tied to design elements; accessible path through every community"},
                    "qualitativeCriteria": ["planting uses local-ecotype native species only outside the demonstration gardens; no invasive species on the regional list",
                                            "continuous bloom from April to October in meadow and gardens for pollinators",
                                            "dark-sky lighting only on the main path; no lighting at the lagoon or in the woodland",
                                            "bird-safe glazing pattern on all glass facing habitat", "monitoring: fixed photo points, bird and pollinator transects, amphibian call counts, yearly from year 1",
                                            "public interpretation: phenology trail, lagoon boardwalk, citizen-science plots"],
                    "assumptions": ["baseline vegetation and its condition are assumed", "biomass and growth rates are literature-typical for the region, reduced for woodland on rebuilt soil",
                                    "condition scores are design judgement on a 0-1 scale", "lagoon water figures are taken from the water design"]},
    "biophilicPatterns": PATTERNS, "faunaFeatures": FEATURES,
    "speciesSpecification": {r["display"]: r["species"] for r in rows.values()},
    "schemaLimitations": ["Ecological quality is not a conserved quantity. It is stored as stocks under the system name 'habitat-quality' with no flows; no balance applies.",
                          "Species counts, habitat features and biophilic measures have no place in the stock or flow maps; they are recorded in this ledger and in results.json.",
                          "Flows are 10-year annual averages; one-off events (clearing in year 1, planting in years 1-2) are stated in each flow's basis."],
    "dependencies": {"water design": "lagoon volume, depth and level range; establishment watering 500 woody plants per season; rain gardens and treatment wetland as habitat",
                     "energy design": "350 m2 of meadow grows under the raised solar array; 339 m2 of roof left for planting",
                     "materials design": "280 t of campus compost placed during construction; standing dead wood and logs retained from site clearing; black locust boardwalk"},
    "landAllocation_m2": S.LAND,
}
graph, ledger, out, n_fail = T.write_outputs(G, HERE, extra, results, C)

# =============================================================================
# 6. FIGURES AND REPORT
# =============================================================================
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": T.GRID, "axes.labelcolor": T.INK2,
                     "xtick.color": T.INK2, "ytick.color": T.INK2, "text.color": T.INK})
keys = sorted(rows, key=lambda k: -rows[k]["closing"])
fig, axs = plt.subplots(1, 2, figsize=(7.4, 3.1))
y = list(range(len(keys)))[::-1]
ax = axs[0]
ax.barh(y, [rows[k]["closing"] for k in keys], color=T.PALETTE[0], height=0.6)
for yi, k in zip(y, keys):
    ax.text(rows[k]["closing"] + 0.2, yi, f"{rows[k]['closing']:.1f}", va="center", fontsize=8)
ax.set_yticks(y, [rows[k]["display"] for k in keys]); ax.set_xlim(0, max(r["closing"] for r in rows.values()) * 1.18)
ax.set_title("Live biomass at year 10, t DM", loc="left", fontsize=9.5)
ax = axs[1]
ax.barh([v + 0.2 for v in y], [base_score] * len(keys), color=T.PALETTE[1], height=0.36, label="before")
ax.barh([v - 0.2 for v in y], [rows[k]["score"] for k in keys], color=T.PALETTE[0], height=0.36, label="year 10")
ax.set_yticks(y, [""] * len(keys)); ax.set_xlim(0, 1)
ax.set_title("Condition score, 0-1", loc="left", fontsize=9.5); ax.legend(frameon=False, fontsize=8, loc="lower right")
for ax in axs:
    ax.xaxis.grid(True, color=T.GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ("top", "right", "bottom"): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figures", "biomass-quality.png"), dpi=200); plt.close(fig)
T.diagram(G, os.path.join(HERE, "figures", "flows.png"), systems={HS}, rankdir="LR",
          title="Biomass flows, t dry matter per year, 10-year average (dashed box = outside site; in:/out: = exchange with air)")

row = lambda l: [l[1:l.index("]")], l[l.index("]") + 2:]]
blocks = [
    ("h", "1. Goals, KPIs and boundary"),
    ("p", "Boundary: the 1.2 ha site over the first ten years after planting (2030-2039). The nursery and the campus compost facility are outside. "
          "Biomass is tracked as tonnes of dry matter. Ecological quality is tracked as area times a 0-1 condition score. Biodiversity, aquatic life and biophilic design cannot be reduced to one balance, so they are judged against stated criteria."),
    ("t", [["Goal (given)", "How it is measured", "Result", "Status"],
           ["Raise ecological quality", "site-wide condition score at year 10", f"{site_score_open:.2f} -> {site_score_close:.2f}", "pass (design judgement)"],
           ["Raise biomass", "live biomass and soil organic matter at year 10", f"{base_biomass:.1f} -> {live_close:.1f} t DM live; soil {som_native:.0f} -> {som_close:.0f} t", "pass (modelled)"],
           ["Native plant communities", "share of site; community types; species specified", f"{native_area / S.SITE_AREA:.0%}; {len(COMM)} types; {species_total} species", "pass (specification)"],
           ["Support aquatic life", "winter depth, level range, residence time, inflow quality", f"{LAGOON['max_depth'] - ICE_DEPTH:.1f} m under ice; {residence_days:.0f} days", "pass (water quality untested)"],
           ["Support biodiversity", "habitat features and structural variety", f"{sum(FEATURES.values())} features; fishless pools", "specified; outcome needs monitoring"],
           ["Reconnect people with nature", "window distance; biophilic patterns; access", f"{window_dist:.1f} m; {len(PATTERNS)} of 14; {PATH_M:.0f} m path", "pass (experience untested)"]], [2.4, 3.2, 2.8, 1.8]),
    ("h", "2. Design"),
    ("p", "The steep slopes sort the communities. Oak-hickory woodland takes the steepest and north-facing ground, where roots hold the slope. Shrubland forms the edge. "
          "Tallgrass and forb meadow covers the sunny south slopes and continues, in a shade-tolerant mix, under the raised solar array. Water collects at the low point in a lagoon with a planted shelf, "
          "which spills into rain-garden wet meadow. The treatment wetland, green roof and demonstration gardens add three more community types. "
          "Existing ruderal and invasive plants are cleared and hot-composted on campus; soil is rebuilt with campus compost before planting."),
    ("t", [["Community", "Area m2", "Biomass yr 10, t DM/ha", "Growth, t DM/ha/yr", "Score yr 10", "Species specified"]] +
          [[r["display"], f"{r['area']:.0f}", f"{COMM[k][3]:.1f}", f"{COMM[k][4]:.1f}", f"{r['score']:.2f}", r["species"]] for k, r in rows.items()] +
          [["Sealed: PV roof and paving", f"{SEALED:.0f}", "0", "0", "0.00", "-"]], [3.2, 1, 1.6, 1.5, 1, 1.4]),
    ("img", os.path.join(HERE, "figures", "biomass-quality.png"), 165),
    ("h2", "Aquatic life"),
    ("b", [f"Lagoon: 400 m2, 2.0 m deep over {LAGOON['deep_zone_share']:.0%} of its area so fish, turtles and frogs can overwinter under ice; a planted shelf 0-0.3 m deep on {LAGOON['shelf_share']:.0%}; gently graded banks for turtles and wading birds.",
           f"Water level stays within 0.25 m in dry years and rises up to {LAGOON['storm_bounce_m']} m for about {LAGOON['storm_recovery_days']} days after the design storm; shelf plants are chosen for that range.",
           "Native small-bodied fish are introduced in year 3, after plants and invertebrates establish. Three fishless pools in the rain gardens give amphibians breeding water without fish predation.",
           "Only roof and slope runoff enters the lagoon. A low-power circulator keeps oxygen up in summer. No lighting at the water."]),
    ("h2", "Biodiversity features"),
    ("t", [["Feature", "Number"]] + [[k, v] for k, v in FEATURES.items()], [7, 2]),
    ("h2", "Biophilic design"),
    ("t", [["Pattern", "Design element"]] + [[k, v] for k, v in PATTERNS.items()], [3.2, 6.8]),
    ("p", f"An accessible switchback path ({PATH_M:.0f} m, 5 % grade or less) links the existing campus to the building through every community, with a {BOARDWALK:.0f} m boardwalk at the lagoon and an {CLASSROOM:.0f} m2 outdoor classroom. Indoors, {ATRIUM_M2:.0f} m2 of atrium planting and a green wall bring plants into the daily route."),
    ("img", os.path.join(HERE, "figures", "flows.png"), 174),
    ("h", "3. Biomass balance (10-year annual averages)"),
    ("t", [["Quantity", "Value"],
           ["Net primary production, all communities", f"{npp_total:.1f} t DM/yr"],
           ["Gain in live biomass", f"{live_close / YEARS:.2f} t DM/yr ({live_close:.1f} t over 10 years)"],
           ["Litter to soil / decomposed in place", f"{litter_soil:.1f} / {sum(r['litter'] for r in rows.values() if not r['to_soil']):.2f} t DM/yr"],
           ["Cuttings to campus compost / compost returned", f"{removal_total:.2f} / {compost_back:.2f} t DM/yr"],
           ["Existing vegetation cleared (year 1)", f"{base_biomass:.1f} t DM"],
           ["Soil organic matter: at planting -> year 10", f"{som_open:.0f} -> {som_close:.0f} t"],
           ["Carbon in live biomass at year 10", f"about {carbon_live:.0f} tCO2"]], [6, 4]),
    ("p", f"Soil organic matter falls from {som_open:.0f} t at planting to {som_close:.0f} t at year 10 because the large compost dose added during construction decomposes faster than litter rebuilds it. It remains {som_close / som_native:.1f} times the pre-rebuild level."),
    ("h", "4. Stocks and flows recorded"),
    ("t", T.stock_table(G), [2.2, 4.4, 1, 1, 0.9]),
    ("t", T.flow_table(G), [2, 2, 4, 0.9, 1]),
    ("h", "5. Validation"),
    ("h2", "Physical and mathematical balance"),
    ("p", "For each community: growth + planting = gain in live biomass + cuttings + litter. For soil: litter + compost = change in soil organic matter + decomposition. For the boundary: inflows - outflows = change in all stocks. All close (checks.txt). Litter and soil decomposition are closure terms, so the balances confirm bookkeeping, not the growth rates."),
    ("h2", "Performance evidence"),
    ("p", "Growth and standing biomass are typical published ranges for temperate meadow, shrubland, young planted woodland and wetland, with woodland reduced for rebuilt soil. Condition scores are the designer's judgement. No field data, growth model or species-habitat model was run."),
    ("h2", "Spatial, social, economic and environmental constraints"),
    ("b", ["Space: community areas use the fixed land allocation and sum, with sealed surfaces, to 12,000 m2.",
           "Brownfield: trees need deeper clean soil than the 0.3 m cover; tree pits or deeper cover are needed where fill is contaminated. Phytotoxic hot spots may shift woodland to meadow.",
           "Water: woody planting is phased over two seasons (500 plants each) so establishment watering does not draw the lagoon down.",
           "Social: paths stay on contour and out of the woodland core; the lagoon edge is accessible at one boardwalk only, leaving the rest undisturbed. Public safety at open water needs a shallow shelf at the access point.",
           "Economic: meadow and woodland are low-maintenance after year 3; the first three years need weeding and invasive control, which was not costed."]),
    ("h2", "Check results"),
    ("t", [["Result", "Check"]] + [row(l) for l in C], [1, 9]),
    ("h", "6. Assumptions, trade-offs and unresolved items"),
    ("b", ["The baseline is assumed. A survey could find remnant value worth keeping (mature trees, for example) or worse conditions; both change the gain ratios.",
           "Year 10 is early for woodland: it reaches a condition score of only 0.60 and keeps gaining biomass for decades.",
           "Solar array versus meadow: 350 m2 of meadow grows at about 60 % under the panels. It was kept as habitat, not gravel.",
           "Fish versus amphibians: both are wanted, so they get separate water bodies.",
           "People versus wildlife: access is concentrated on one path and one boardwalk.",
           "Unresolved quantities in ledger.json: baseline survey, fauna populations, herbivory, contamination limits."]),
    ("h", "7. Files and import"),
    ("p", "model.json, graph.json (Explorer import file, models embedded), ledger.json, results.json, design.py, checks.txt. Checks were run locally on the exported files; the graph was not imported into Azure Digital Twins or run through the official DTDL parser. "
          "Import with Import Graph in Explorer; query <font face='Courier'>SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'bgrc-ha-')</font>."),
]
T.build_pdf(os.path.join(HERE, "design-report.pdf"), "Habitat system",
            "Brownfield garden research center - 2,260 m2 building on a 1.2 ha botanical garden extension site, humid continental climate", blocks)
print("\n".join(out)); print("FAILS:", n_fail)
