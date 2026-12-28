#!/usr/bin/env python3
"""Urban lakefront fish-habitat embayment: design calculations and export.

Computes geometry, land-cover, earthworks, water, planting, structure and
electricity balances, the ice-season oxygen budget and the design checks, then
writes graph.json (Azure Digital Twins Explorer envelope), ledger.json and
calc/results.json. Run:  python3 calc/design.py   (from the design folder)
All inputs marked basis="assumption" are design assumptions, not site data.
"""
import json, math, os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
PFX = "ulh-"
PERIOD = "2028-04-01/2029-03-31"
T_OPEN, T_CLOSE = "2028-04-01", "2029-03-31"

# ---------------------------------------------------------------- parameters
A = {}  # assumptions register: id -> dict
def par(pid, value, unit, basis, note):
    A[pid] = {"id": pid, "value": value, "unit": unit, "basis": basis, "note": note}
    return value

GOAL = par("goal_fish_habitat_area", 1780.0, "m2", "prompt", "Required fish habitat area.")
SITE_AREA = par("site_area", 23000.0, "m2", "prompt", "2.3 ha brownfield.")
FRONT = par("site_frontage", 180.0, "m", "assumption", "Lake frontage; site taken as a 180 m x 127.8 m rectangle.")
DEPTH_SITE = SITE_AREA / FRONT
Z_TERR = par("terrace_elevation", 2.5, "m above LWD", "assumption", "Existing made-ground surface above design low-water datum (LWD = 0.0 m).")
FILL_THK = par("fill_thickness", 3.0, "m", "assumption", "Contaminated fill thickness; base of fill at -0.5 m LWD.")
INTERFACE = par("contaminated_interface", 0.3, "m", "assumption", "Native soil below fill treated as contaminated.")
Z_CONT = Z_TERR - FILL_THK - INTERFACE          # -0.8 m: everything above is handled as contaminated
Z_HIGH = par("high_water_level", 1.2, "m above LWD", "assumption", "Seasonal/interannual high lake level; lake range 0.0 to +1.2 m.")
Z_BREACH = par("lake_level_at_breach", 0.70, "m above LWD", "assumption", "Lake level on 2028-08-01 (summer high).")
Z_WINTER = par("lake_level_ice_season", 0.30, "m above LWD", "assumption", "Mean lake level during ice cover.")
Z_CLOSE_LVL = par("lake_level_at_close", 0.40, "m above LWD", "assumption", "Lake level on 2029-03-31.")
Z_MEAN = par("lake_level_mean", 0.50, "m above LWD", "assumption", "Mean level used for exchange surface area.")
RHO_FILL = par("density_contaminated_fill", 1.8, "t/m3", "assumption", "In situ and placed bulk density of fill.")
RHO_CLAY = par("density_clay", 2.0, "t/m3", "assumption", "Native and compacted clay.")
HOTSPOT = par("hotspot_fraction", 0.10, "-", "assumption", "Share of excavated contaminated soil unsuitable for on-site containment; sent to licensed landfill. No site characterisation data.")
LINER_THK = par("isolation_clay_thickness", 0.5, "m", "assumption", "Compacted clay barrier on all excavated surfaces above -1.0 m LWD.")
LINER_K = par("isolation_clay_conductivity", 1e-9, "m/s", "assumption", "Typical compacted clay liner specification.")
LINER_DH = par("groundwater_head_difference", 1.0, "m", "assumption", "Head of groundwater in fill above embayment water.")
P_PERIOD = par("precipitation_flooded_period", 0.560, "m", "assumption", "Precipitation 2028-08-01..2029-03-31 (8 months x ~70 mm; humid continental, ~850 mm/yr).")
E_PERIOD = par("evaporation_flooded_period", 0.320, "m", "assumption", "Open-water evaporation Aug 1-Dec 14 (0.30 m) plus ice-season sublimation (0.02 m).")
RUNOFF_C = par("buffer_runoff_coefficient", 0.20, "-", "assumption", "Vegetated, clean-capped buffer and upper bank.")
SEICHE_OPEN = par("level_oscillation_open_water", 0.06, "m", "assumption", "Mean seiche/wind set-up range per cycle, ice-free.")
SEICHE_ICE = par("level_oscillation_ice", 0.03, "m", "assumption", "Mean range per cycle under ice (damped).")
CYCLES = par("oscillation_cycles_per_day", 2.0, "1/d", "assumption", "Effective level cycles per day.")
MIX = par("exchange_mixing_efficiency", 0.5, "-", "assumption", "Fraction of prism volume effectively exchanged.")
D_OPEN = par("open_water_days", 143, "d", "assumption", "Aug 1-Dec 14 (136 d) plus Mar 25-31 (7 d).")
D_ICE = par("ice_cover_days", 100, "d", "assumption", "Dec 15-Mar 24.")
FDD = par("freezing_degree_days", 800.0, "degC.d", "assumption", "Humid continental winter (range roughly 500-1200).")
STEFAN = par("stefan_coefficient", 0.024, "m/(degC.d)^0.5", "assumption", "Sheltered small water body, light snow.")
WODR = par("winter_oxygen_depletion_rate", 0.5, "g O2/m2/d", "assumption", "Areal under-ice oxygen demand, upper (eutrophic) part of published 0.2-0.9 range.")
DO_LAKE = par("lake_do_winter", 12.0, "mg/L", "assumption", "Under-ice lake dissolved oxygen.")
DO_SAT = par("do_saturation_winter", 13.5, "mg/L", "assumption", "Saturation near 1-2 degC.")
DO_MIN = par("do_criterion", 4.0, "mg/L", "assumption", "Minimum under-ice DO for warm/cool-water fish refuge.")
AIR_FLOW = par("aerator_air_flow", 6.8, "m3/h", "assumption", "About 4 cfm diffused air (doubled from 3.4 m3/h after the stress case failed).")
SOTE_PER_M = par("aerator_sote_per_m", 0.02, "1/m", "assumption", "Standard oxygen transfer efficiency per metre submergence.")
DIFF_SUB = par("diffuser_submergence", 3.0, "m", "calculated", "Diffuser near pool bed.")
ALPHA_F = par("aerator_field_factor", 0.6, "-", "assumption", "Field correction on clean-water transfer.")
AER_KW = par("aerator_power", 0.5, "kW", "assumption", "Rated compressor power.")
HS = par("design_wave_height_at_mouth", 1.0, "m", "assumption", "Significant wave height at the inlet mouth; needs a site wave study.")
SURVIVAL = par("first_season_plant_survival", 0.80, "-", "assumption", "Share of installed plants alive at period close.")
TRUCK_T = par("truck_payload", 20.0, "t", "assumption", "Tri-axle/tandem payload.")
LANDFORM_H = par("landform_waste_height", 4.0, "m", "assumption", "Height of contained soil above terrace; 3H:1V sides.")
BUFFER_W = par("riparian_buffer_width", 15.0, "m", "assumption", "Buffer beyond top of bank (12.6 m on the lake side).")
SETBACK = par("landform_lake_setback", 30.0, "m", "assumption", "Minimum distance of containment landform from the shoreline.")

# ---------------------------------------------------------------- geometry
BW, BL = 32.0, 50.0                     # basin at LWD: 32 m (normal to shore) x 50 m
CH_W, CH_L, CH_D = 12.0, 22.5, 1.5      # inlet channel at LWD; 2H:1V sides below LWD, bottom 6 m
# zones: area at LWD (m2), mean depth below LWD (m), substrate thickness (m), substrate density, lined fraction
ZONES = {
 "inlet-channel":    dict(area=CH_W*CH_L, depth=((CH_W + CH_W-4*CH_D)/2*CH_D)/CH_W, sub=0.8, rho=1.7, lined=0.33),
 "overwinter-pool":  dict(area=520.0, depth=3.3,  sub=0.2, rho=1.8,  lined=0.0),
 "submergent-shelf": dict(area=560.0, depth=1.0,  sub=0.3, rho=1.5,  lined=0.5),
 "emergent-marsh":   dict(area=290.0, depth=0.35, sub=0.4, rho=1.5,  lined=1.0),
 "spawning-shoal":   dict(area=230.0, depth=0.85, sub=0.7, rho=1.75, lined=0.6),
}
assert abs(sum(z["area"] for k, z in ZONES.items() if k != "inlet-channel") - BW*BL) < 1e-9
def off(z):       # horizontal offset of the bank from the LWD edge at elevation z (5H:1V bench, 3H:1V upper bank)
    return 5*z if z <= Z_HIGH else 5*Z_HIGH + 3*(z - Z_HIGH)
def a_open(z):    # open area of the basin excavation at elevation z >= 0
    o = off(z); return (BW + 2*o)*(BL + 2*o)
def ring_void(z0, z1, n=2000):   # volume of the void above the banks between two elevations (beyond the LWD rectangle)
    h = (z1 - z0)/n
    return sum((a_open(z0 + (i+0.5)*h) - BW*BL)*h for i in range(n))
O_HI, O_TOP = off(Z_HIGH), off(Z_TERR)
A_BENCH = a_open(Z_HIGH) - BW*BL - CH_W*O_HI                     # seasonally flooded bench, channel swath deducted
A_UBANK = a_open(Z_TERR) - a_open(Z_HIGH) - CH_W*(O_TOP - O_HI)  # upper bank
CH_OUT = CH_L - O_TOP                                            # channel reach lakeward of basin top of bank
CH_BANK_W = 2.0*Z_TERR                                           # 2H:1V armoured banks, plan width each side
A_CHBANK = 2*CH_BANK_W*CH_OUT
TOP_W, TOP_L = BW + 2*O_TOP, BL + 2*O_TOP                        # basin top-of-bank footprint
LAKE_SIDE = CH_OUT                                               # buffer width available on lake side
A_BUFFER = ((TOP_W + 2*BUFFER_W)*(TOP_L + 2*BUFFER_W) - TOP_W*TOP_L
            - (BUFFER_W - LAKE_SIDE)*(TOP_L + 2*BUFFER_W) - (CH_W + 2*CH_BANK_W)*CH_OUT)
A_BUF_TWIN = A_BUFFER + A_UBANK
A_FISH = sum(z["area"] for z in ZONES.values())

# ---------------------------------------------------------------- earthworks (m3 in situ)
cont_m3, clay_m3, lined_m2 = {}, {}, {}
for k, z in ZONES.items():
    d_tot = z["depth"] + z["sub"] + LINER_THK*z["lined"]
    c = min(-Z_CONT, d_tot)
    cont_m3[k] = z["area"]*c
    clay_m3[k] = z["area"]*(d_tot - c)
    lined_m2[k] = z["area"]*z["lined"]
cont_m3["basin-above-lwd"] = BW*BL*Z_TERR
cont_m3["bank-void"] = ring_void(0, Z_TERR)
OVEREX_BANK = LINER_THK + 0.3
cont_m3["bank-overexcavation"] = (A_BENCH + A_UBANK)*OVEREX_BANK
ch_sec = (CH_W + CH_W + 2*CH_BANK_W)/2*Z_TERR
solid_under_slope = 0.5*O_HI*Z_HIGH + (Z_HIGH + Z_TERR)/2*(O_TOP - O_HI)
cont_m3["channel-above-lwd"] = ch_sec*CH_OUT + solid_under_slope*CH_W
cont_m3["channel-bank-overexcavation"] = A_CHBANK*(0.8 + LINER_THK)
lined_m2["flood-bench"] = A_BENCH; lined_m2["upper-bank"] = A_UBANK; lined_m2["channel-banks"] = A_CHBANK
V_CONT = sum(cont_m3.values()); M_CONT = V_CONT*RHO_FILL
V_CLAY_EX = sum(clay_m3.values()); M_CLAY_EX = V_CLAY_EX*RHO_CLAY
M_OFFSITE = M_CONT*HOTSPOT; M_CELL = M_CONT - M_OFFSITE; V_CELL = M_CELL/RHO_FILL
A_LINED = sum(lined_m2.values()); M_LINER = A_LINED*LINER_THK*RHO_CLAY

# containment landform: frustum, base W x 1.4W, 3H:1V, 5 % volume allowance
def frustum(W, H):
    L = 1.4*W; w2, l2 = W - 6*H, L - 6*H
    return H/3*(W*L + w2*l2 + math.sqrt(W*L*w2*l2)), L, w2, l2
W = 30.0
while frustum(W, LANDFORM_H)[0] < 1.05*V_CELL: W += 1.0
LF_CAP, LF_L, LF_w2, LF_l2 = frustum(W, LANDFORM_H); LF_W = W
slope_f = math.sqrt(10)/3
LF_SURF = LF_w2*LF_l2 + (LF_W*LF_L - LF_w2*LF_l2)*slope_f
CAP_CLAY, CAP_SOIL = 0.4, 0.3
grow = (CAP_CLAY + CAP_SOIL)*math.sqrt(10)
LF_FW, LF_FL = LF_W + 2*grow, LF_L + 2*grow; A_LANDFORM = LF_FW*LF_FL
M_CAPCLAY = LF_SURF*CAP_CLAY*RHO_CLAY
M_CAPSOIL = LF_SURF*CAP_SOIL*1.4
M_CLAY_TO_LINER = M_LINER
M_CLAY_TO_CELL = min(M_CLAY_EX - M_LINER, M_CAPCLAY)
M_CLAY_IMPORT = M_CAPCLAY - M_CLAY_TO_CELL
assert M_CLAY_EX >= M_LINER and M_CLAY_EX - M_LINER - M_CLAY_TO_CELL < 1e-6
A_TERR_REMAIN = SITE_AREA - A_FISH - A_BENCH - A_CHBANK - A_BUF_TWIN - A_LANDFORM

# substrates (t)
sub_t = {k: z["area"]*z["sub"]*z["rho"] for k, z in ZONES.items()}
sub_t["inlet-channel"] += A_CHBANK*0.8*1.7                      # bank armour
BOULDERS = 20.0; sub_t["overwinter-pool"] += BOULDERS
M_BENCH_SOIL = A_BENCH*0.3*1.4
M_BUF_SOIL = (A_UBANK + A_BUFFER)*0.3*1.4

# ---------------------------------------------------------------- water (m3)
def vol(k, lvl): return ZONES[k]["area"]*(ZONES[k]["depth"] + lvl)
def bench_vol(lvl): return ring_void(0, lvl) - CH_W*0.5*off(lvl)*lvl
def bench_area(lvl): return a_open(lvl) - BW*BL - CH_W*off(lvl)
V_LWD = sum(vol(k, 0) for k in ZONES)
dS = {k: vol(k, Z_CLOSE_LVL) for k in ZONES}; dS["flood-bench"] = bench_vol(Z_CLOSE_LVL)
surf = {k: z["area"] for k, z in ZONES.items()}; surf["flood-bench"] = bench_area(Z_MEAN)
A_SURF = sum(surf.values())
Q_OPEN = A_SURF*SEICHE_OPEN*CYCLES*MIX; Q_ICE = A_SURF*SEICHE_ICE*CYCLES*MIX
X_TOTAL = D_OPEN*Q_OPEN + D_ICE*Q_ICE
precip = {k: z["area"]*P_PERIOD for k, z in ZONES.items()}; precip["flood-bench"] = A_BENCH*P_PERIOD
evap = {k: z["area"]*E_PERIOD for k, z in ZONES.items()}; evap["flood-bench"] = A_BENCH*E_PERIOD
P_BUF = A_BUF_TWIN*P_PERIOD; RUNOFF = P_BUF*RUNOFF_C; ET_BUF = P_BUF - RUNOFF
A_SEEP = sum(lined_m2[k] for k in ZONES) + A_BENCH
Q_SEEP = LINER_K*(LINER_DH/LINER_THK)*A_SEEP*86400            # m3/d
SEEP = Q_SEEP*(D_OPEN + D_ICE)
TREE = {"inlet-channel": None, "overwinter-pool": "inlet-channel", "submergent-shelf": "overwinter-pool",
        "spawning-shoal": "overwinter-pool", "emergent-marsh": "submergent-shelf", "flood-bench": "emergent-marsh"}
extra_in = {"flood-bench": RUNOFF, "emergent-marsh": SEEP}
def subtree(n): return [n] + [x for c in TREE if TREE[c] == n for x in subtree(c)]
link = {}
for n in TREE:
    st = subtree(n)
    X = X_TOTAL*sum(surf[s] for s in st)/A_SURF
    N = sum(dS[s] + evap[s] - precip[s] - extra_in.get(s, 0) for s in st)
    link[n] = (X + max(N, 0), X + max(-N, 0))          # (from parent into n, from n back to parent)

# ---------------------------------------------------------------- ice and oxygen
ICE = STEFAN*math.sqrt(FDD); ICE_SUB = ICE*0.917
ui_depth = {k: max(ZONES[k]["depth"] + Z_WINTER - ICE_SUB, 0) for k in ZONES}
V_UI = sum(ZONES[k]["area"]*ui_depth[k] for k in ZONES)
A_SED = sum(ZONES[k]["area"] for k in ZONES if ui_depth[k] > 0.1)
DEMAND = WODR*A_SED/1000                                     # kg/d
AER_MAX = AIR_FLOW*24*1.29*0.232*SOTE_PER_M*DIFF_SUB*ALPHA_F  # kg/d at zero DO
def do_sim(aer, qf=1.0, wodr=None):
    # aer = aerator capacity in kg O2/d at zero DO (0 = none); qf scales exchange; wodr overrides areal demand
    Q = Q_ICE*qf; DEM = DEMAND if wodr is None else wodr*A_SED/1000
    C = DO_LAKE; cmin = C; imp = exp = sup = dem = 0.0; dt = 0.05
    for _ in range(int(D_ICE/dt)):
        i = Q*DO_LAKE/1000*dt; e = Q*C/1000*dt
        s = aer*(1 - C/DO_SAT)*dt
        d = min(DEM*dt, C*V_UI/1000 + i - e + s)
        C = (C*V_UI/1000 + i - e + s - d)*1000/V_UI
        imp += i; exp += e; sup += s; dem += d; cmin = min(cmin, C)
    return dict(min_do=cmin, end_do=C, lake_import=imp, export=exp, aeration=sup, demand=dem,
                opening=DO_LAKE*V_UI/1000, closing=C*V_UI/1000)
DO_BASE, DO_AER = do_sim(0.0), do_sim(AER_MAX)
DO_AER_V1 = do_sim(AER_MAX/2)                      # first aerator size (3.4 m3/h)
STRESS = dict(qf=0.5, wodr=0.9)
DO_STRESS_V1, DO_STRESS = do_sim(AER_MAX/2, **STRESS), do_sim(AER_MAX, **STRESS)
KWH = AER_KW*24*D_ICE

# ---------------------------------------------------------------- planting, structures
plants = {"emergent-marsh": 4*ZONES["emergent-marsh"]["area"], "submergent-shelf": 2*0.5*ZONES["submergent-shelf"]["area"],
          "flood-bench": round(2*A_BENCH), "riparian-buffer": round(A_BUF_TWIN/5)}
logs = {"overwinter-pool": 8, "submergent-shelf": 6}

# ---------------------------------------------------------------- other checks
W50 = 2650*HS**3/(2.0*(2.65 - 1)**3*2.0); D50 = (W50/2650)**(1/3)
import_t = {"quarry": sum(sub_t[k] for k in ("inlet-channel", "overwinter-pool", "spawning-shoal")) + M_CLAY_IMPORT,
            "soil": sub_t["submergent-shelf"] + sub_t["emergent-marsh"] + M_BENCH_SOIL + M_BUF_SOIL + M_CAPSOIL}
trips_B = (M_OFFSITE + sum(import_t.values()))/TRUCK_T
trips_A = (M_CONT + sum(import_t.values()) - M_CLAY_IMPORT - M_CAPSOIL + (M_CLAY_EX - M_LINER))/TRUCK_T
RATES = dict(excavate=15, landfill=150, clay_place=25, aggregate=55, soil=40, plant=3.5, log=800, aeration=40000, cofferdam=250000)
cost_common = ((V_CONT + V_CLAY_EX)*RATES["excavate"] + A_LINED*LINER_THK*RATES["clay_place"]
               + sum(sub_t[k] for k in ("inlet-channel", "overwinter-pool", "spawning-shoal"))*RATES["aggregate"]
               + (sub_t["submergent-shelf"] + sub_t["emergent-marsh"] + M_BENCH_SOIL + M_BUF_SOIL)*RATES["soil"]
               + sum(plants.values())*RATES["plant"] + sum(logs.values())*RATES["log"] + RATES["aeration"] + RATES["cofferdam"])
cost_B = cost_common + M_OFFSITE*RATES["landfill"] + M_CAPCLAY/RHO_CLAY*RATES["clay_place"] + M_CLAY_IMPORT*RATES["aggregate"] + M_CAPSOIL*RATES["soil"]
cost_A = cost_common + (M_CONT + M_CLAY_EX - M_LINER)*RATES["landfill"]
RES_OPEN = sum(vol(k, Z_MEAN) for k in ZONES)/Q_OPEN

# ================================================================ graph assembly
twins, rels, L_stocks, L_flows, L_exch = {}, {}, {}, {}, {}
def twin(tid, role, name, dname, system, onsite, kind):
    assert len(dname) <= 30, dname
    twins[tid] = {"$dtId": PFX + tid, "$metadata": {"$model": f"dtmi:com:example:{role}Twin;2"},
                  "name": name, "displayName": dname, "system": system}
    twins[tid]["_onsite"] = onsite; twins[tid]["_kind"] = kind
def stock(tid, sid, system, qn, dn, opening, closing, unit, basis, note=""):
    assert len(dn) <= 30, dn
    sid = PFX + "stk-" + sid; assert sid not in L_stocks
    twins[tid].setdefault("stock", {})[sid] = {"quantityName": qn, "displayName": dn, "opening": round(opening, 3), "closing": round(closing, 3), "unit": unit}
    L_stocks[sid] = {"twin": PFX + tid, "system": system, "quantityName": qn, "unit": unit, "opening": round(opening, 3), "closing": round(closing, 3),
                     "openingTime": T_OPEN, "closingTime": T_CLOSE, "insideBoundary": twins[tid]["_onsite"], "basis": basis, "note": note}
def flow(src, dst, system, fid, qn, dn, value, unit, basis, timing, note=""):
    assert len(dn) <= 30, dn; assert value >= 0
    fid = PFX + "flw-" + fid; assert fid not in L_flows
    rid = f"{PFX}rel-{src}--{dst}--{system.replace(' ', '-')}"
    r = rels.setdefault(rid, {"$relationshipId": rid, "$sourceId": PFX + src, "$targetId": PFX + dst, "$relationshipName": "flowsTo",
                              "name": f"{system} from {twins[src]['displayName']} to {twins[dst]['displayName']}", "system": system, "flow": {}})
    r["flow"][fid] = {"quantityName": qn, "displayName": dn, "value": round(value, 3), "unit": unit}
    L_flows[fid] = {"relationshipId": rid, "source": PFX + src, "target": PFX + dst, "system": system, "quantityName": qn, "value": round(value, 3),
                    "unit": unit, "timing": timing, "basis": basis, "note": note,
                    "crossesBoundary": twins[src]["_onsite"] != twins[dst]["_onsite"]}
def exch(tid, eid, direction, system, qn, dn, value, unit, basis, timing, note=""):
    assert len(dn) <= 30, dn; assert value >= 0
    rid = PFX + "exc-" + eid; assert rid not in rels
    rels[rid] = {"$relationshipId": rid, "$sourceId": PFX + "boundary", "$targetId": PFX + tid, "$relationshipName": "boundaryExchange",
                 "direction": direction, "system": system, "quantityName": qn, "displayName": dn, "value": round(value, 3), "unit": unit}
    L_exch[rid] = {"twin": PFX + tid, "direction": direction, "system": system, "quantityName": qn, "value": round(value, 3), "unit": unit,
                   "timing": timing, "basis": basis, "note": note}
def contains(parent, child):
    rid = f"{PFX}con-{parent}--{child}"
    rels[rid] = {"$relationshipId": rid, "$sourceId": PFX + parent, "$targetId": PFX + child, "$relationshipName": "spatiallyContains"}

H, WAT, CS, CE, PL, HS_, EL = "habitat", "water", "contaminated soil", "clean earth materials", "planting", "habitat structures", "electricity"
UNITS = {H: ("m2/year", "m2"), WAT: ("m3/year", "m3"), CS: ("t/year", "t"), CE: ("t/year", "t"),
         PL: ("plants/year", "plants"), HS_: ("pieces/year", "pieces"), EL: ("kWh/year", "kWh")}
fu = lambda s: UNITS[s][0]; su = lambda s: UNITS[s][1]

twin("site", "Process", "Urban lakefront brownfield site (2.3 ha parcel)", "Lakefront brownfield site", H, True, "existing site, container")
twin("terrace", "Input", "Existing contaminated made-ground terrace (brownfield fill)", "Contaminated fill terrace", H, True, "existing")
twin("clay-stratum", "Input", "Native lakebed clay stratum beneath the fill", "Native clay stratum", CE, True, "existing")
twin("embayment", "Output", "Lake-connected fish habitat embayment (assembly of habitat zones)", "Fish habitat embayment", H, True, "proposed, container")
twin("inlet-channel", "Output", "Armoured inlet channel and rock sill connecting embayment to lake", "Inlet channel", H, True, "proposed")
twin("overwinter-pool", "Output", "Deep overwintering pool with boulder clusters and anchored logs", "Overwintering pool", H, True, "proposed")
twin("submergent-shelf", "Output", "Submergent-vegetation littoral shelf", "Submergent shelf", H, True, "proposed")
twin("emergent-marsh", "Output", "Emergent marsh fringe", "Emergent marsh fringe", H, True, "proposed")
twin("spawning-shoal", "Output", "Washed cobble-gravel spawning shoal", "Spawning shoal", H, True, "proposed")
twin("flood-bench", "Process", "Seasonally flooded wet-meadow bench (LWD to high water)", "Seasonal flood bench", H, True, "proposed")
twin("isolation-cap", "Process", "Compacted clay isolation cap on embayment banks and shallow bed", "Clay isolation cap", CE, True, "proposed")
twin("riparian-buffer", "Process", "Clean-capped riparian buffer and upper bank with runoff diversion", "Riparian buffer", H, True, "proposed")
twin("landform", "Process", "Capped on-site containment landform for excavated contaminated soil", "Containment landform", CS, True, "proposed")
twin("aeration-unit", "Process", "DO-triggered diffused aeration unit with oxygen/temperature/level sonde", "Winter aeration unit", EL, True, "proposed, physical+digital")
twin("lake", "Input", "Urban lake adjoining the site (nearshore waters)", "Lake", WAT, False, "existing, off-site")
twin("landfill", "Output", "Licensed off-site landfill for contaminated soil", "Licensed landfill", CS, False, "existing, off-site")
twin("quarry", "Input", "Regional aggregate quarry and clay borrow pit", "Quarry and clay borrow", CE, False, "existing, off-site")
twin("soil-supplier", "Input", "Certified clean topsoil and planting-substrate supply yard", "Clean soil supplier", CE, False, "existing, off-site")
twin("nursery", "Input", "Native plant nursery (local-provenance stock)", "Native plant nursery", PL, False, "existing, off-site")
twin("wood-yard", "Input", "Municipal urban-wood yard (salvaged hardwood logs with root wads)", "Urban wood yard", HS_, False, "existing, off-site")
twin("grid", "Input", "Utility electricity distribution grid service connection", "Electricity grid", EL, False, "existing, off-site")
for c in ("terrace", "clay-stratum", "embayment", "riparian-buffer", "landform"): contains("site", c)
for c in ("inlet-channel", "overwinter-pool", "submergent-shelf", "emergent-marsh", "spawning-shoal", "flood-bench", "isolation-cap", "aeration-unit"): contains("embayment", c)
rels[PFX + "bnd-site"] = {"$relationshipId": PFX + "bnd-site", "$sourceId": PFX + "site", "$targetId": PFX + "boundary", "$relationshipName": "boundedBy"}

CON = "construction, 2028-04-01..2028-07-31"; FLD = "flooded period, 2028-08-01..2029-03-31"
# ---- habitat (land/water cover area)
stock("terrace", "terrace-area", H, "brownfield terrace land area", "Brownfield land area", SITE_AREA, A_TERR_REMAIN, "m2", "calculated", "Closing = uncapped fill terrace left outside the habitat system.")
FISHQ = "fish habitat area (wetted at design low water)"
for k, z in ZONES.items():
    stock(k, k + "-fish-area", H, FISHQ, "Fish habitat area", 0, z["area"], "m2", "calculated", "Counted toward the 1,780 m2 goal.")
    flow("terrace", k, H, "area-to-" + k, "land converted to fish habitat", "Land to fish habitat", z["area"], "m2/year", "calculated", CON + "; connected to lake 2028-08-01")
stock("inlet-channel", "channel-bank-area", H, "armoured channel bank area above low water", "Armoured bank area", 0, A_CHBANK, "m2", "calculated", "Not counted as fish habitat.")
flow("terrace", "inlet-channel", H, "area-to-channel-banks", "land converted to armoured channel bank", "Land to armoured bank", A_CHBANK, "m2/year", "calculated", CON)
stock("flood-bench", "bench-area", H, "seasonally flooded bench area (LWD to +1.2 m)", "Seasonal flood bench area", 0, A_BENCH, "m2", "calculated", "Seasonal habitat; not counted toward the goal.")
flow("terrace", "flood-bench", H, "area-to-bench", "land converted to seasonally flooded bench", "Land to flood bench", A_BENCH, "m2/year", "calculated", CON)
stock("riparian-buffer", "buffer-area", H, "clean-capped riparian buffer and upper bank area", "Riparian buffer area", 0, A_BUF_TWIN, "m2", "calculated")
flow("terrace", "riparian-buffer", H, "area-to-buffer", "land converted to capped riparian buffer", "Land to riparian buffer", A_BUF_TWIN, "m2/year", "calculated", CON)
stock("landform", "landform-area", H, "containment landform footprint area", "Landform footprint", 0, A_LANDFORM, "m2", "calculated")
flow("terrace", "landform", H, "area-to-landform", "land converted to containment landform", "Land to landform", A_LANDFORM, "m2/year", "calculated", CON)
# ---- contaminated soil
M_TERR0 = SITE_AREA*(FILL_THK + INTERFACE)*RHO_FILL
stock("terrace", "terrace-contaminated", CS, "contaminated fill in place", "Contaminated fill in place", M_TERR0, M_TERR0 - M_CONT, "t", "assumption", "Site area x 3.3 m x 1.8 t/m3; no site investigation data.")
stock("landform", "landform-contaminated", CS, "contained contaminated soil", "Contained contaminated soil", 0, M_CELL, "t", "calculated")
flow("terrace", "landform", CS, "contaminated-to-landform", "excavated contaminated soil to on-site containment", "Soil to containment", M_CELL, "t/year", "calculated", CON)
flow("terrace", "landfill", CS, "contaminated-to-landfill", "hot-spot contaminated soil to licensed landfill", "Hot-spot soil to landfill", M_OFFSITE, "t/year", "assumption", CON, "10 % hot-spot share is an assumption.")
# ---- clean earth materials
M_CLAY0 = SITE_AREA*3.7*RHO_CLAY
stock("clay-stratum", "native-clay", CE, "native clay in place (to -4.5 m LWD under the site)", "Native clay in place", M_CLAY0, M_CLAY0 - M_CLAY_EX, "t", "assumption", "Bounded to the modelled depth; stratigraphy assumed.")
stock("isolation-cap", "cap-clay", CE, "compacted clay barrier", "Compacted clay barrier", 0, M_LINER, "t", "calculated")
flow("clay-stratum", "isolation-cap", CE, "clay-to-cap", "excavated native clay reused as isolation barrier", "Native clay to cap", M_CLAY_TO_LINER, "t/year", "calculated", CON)
stock("landform", "landform-cap-clay", CE, "landform clay cap", "Landform clay cap", 0, M_CAPCLAY, "t", "calculated")
stock("landform", "landform-cover-soil", CE, "landform clean cover soil", "Landform cover soil", 0, M_CAPSOIL, "t", "calculated")
flow("clay-stratum", "landform", CE, "clay-to-landform", "excavated native clay reused in landform cap", "Native clay to landform", M_CLAY_TO_CELL, "t/year", "calculated", CON)
flow("quarry", "landform", CE, "import-clay-landform", "imported clay for landform cap", "Imported cap clay", M_CLAY_IMPORT, "t/year", "calculated", CON)
flow("soil-supplier", "landform", CE, "import-soil-landform", "imported clean cover soil for landform", "Imported cover soil", M_CAPSOIL, "t/year", "calculated", CON)
SUBN = {"inlet-channel": ("armour stone and filter layer", "Armour stone", "quarry"), "overwinter-pool": ("sand-gravel bed veneer and boulder clusters", "Bed veneer and boulders", "quarry"),
        "spawning-shoal": ("washed cobble-gravel spawning substrate", "Cobble-gravel substrate", "quarry"),
        "submergent-shelf": ("clean sandy planting substrate", "Planting substrate", "soil-supplier"), "emergent-marsh": ("clean sandy planting substrate", "Planting substrate", "soil-supplier")}
for k, (qn, dn, srcn) in SUBN.items():
    stock(k, k + "-substrate", CE, qn, dn, 0, sub_t[k], "t", "calculated")
    flow(srcn, k, CE, "import-" + k, "imported " + qn, dn + " import", sub_t[k], "t/year", "calculated", CON)
stock("flood-bench", "bench-topsoil", CE, "clean topsoil", "Clean topsoil", 0, M_BENCH_SOIL, "t", "calculated")
flow("soil-supplier", "flood-bench", CE, "import-bench-topsoil", "imported clean topsoil", "Topsoil import", M_BENCH_SOIL, "t/year", "calculated", CON)
stock("riparian-buffer", "buffer-cover-soil", CE, "clean cover soil", "Clean cover soil", 0, M_BUF_SOIL, "t", "calculated")
flow("soil-supplier", "riparian-buffer", CE, "import-buffer-soil", "imported clean cover soil", "Cover soil import", M_BUF_SOIL, "t/year", "calculated", CON)
# ---- water
for n, parent in TREE.items():
    src = parent or "lake"; fin, fout = link[n]
    stock(n, n + "-water", WAT, "water volume (incl. ice)", "Water volume", 0, dS[n], "m3", "calculated", f"Closing at lake level +{Z_CLOSE_LVL} m LWD.")
    flow(src, n, WAT, f"water-{src}-to-{n}", "water inflow (initial fill, exchange and make-up)", "Water in", fin, "m3/year", "assumption", FLD, "Seiche-prism exchange estimate.")
    flow(n, src, WAT, f"water-{n}-to-{src}", "water return flow (exchange and surplus)", "Water return", fout, "m3/year", "assumption", FLD, "Seiche-prism exchange estimate.")
    exch(n, "precip-" + n, "inflow", WAT, "direct precipitation", "Precipitation", precip[n], "m3/year", "assumption", FLD)
    exch(n, "evap-" + n, "outflow", WAT, "evaporation and evapotranspiration", "Evaporation", evap[n], "m3/year", "assumption", FLD)
exch("riparian-buffer", "precip-buffer", "inflow", WAT, "precipitation on buffer", "Precipitation", P_BUF, "m3/year", "assumption", FLD)
exch("riparian-buffer", "et-buffer", "outflow", WAT, "evapotranspiration and infiltration (closure term)", "ET and infiltration", ET_BUF, "m3/year", "calculated", FLD, "By difference; soil-moisture change assumed negligible.")
flow("riparian-buffer", "flood-bench", WAT, "runoff-buffer-to-bench", "filtered runoff from clean-capped buffer", "Buffer runoff", RUNOFF, "m3/year", "assumption", FLD)
flow("terrace", "isolation-cap", WAT, "seep-terrace-to-cap", "groundwater seepage into clay barrier", "Groundwater seepage", SEEP, "m3/year", "calculated", FLD, "Darcy estimate.")
flow("isolation-cap", "emergent-marsh", WAT, "seep-cap-to-marsh", "seepage through clay barrier into embayment", "Seepage through cap", SEEP, "m3/year", "calculated", FLD, "All seepage routed to the marsh fringe (simplification).")
# ---- planting
PN = {"emergent-marsh": "emergent plugs", "submergent-shelf": "submergent plants", "flood-bench": "wet-meadow plugs", "riparian-buffer": "native shrubs and trees"}
for k, n in plants.items():
    stock(k, k + "-plants", PL, "live " + PN[k], "Live plants", 0, n*SURVIVAL, "plants", "assumption")
    flow("nursery", k, PL, "plants-to-" + k, PN[k] + " installed", "Plants installed", n, "plants/year", "calculated", "2028-08..2028-10")
    exch(k, "mortality-" + k, "outflow", PL, "first-season plant mortality", "Plant mortality", n*(1 - SURVIVAL), "plants/year", "assumption", "2028-08..2029-03")
# ---- habitat structures
for k, n in logs.items():
    stock(k, k + "-logs", HS_, "anchored hardwood logs with root wads", "Anchored logs", 0, n, "pieces", "calculated")
    flow("wood-yard", k, HS_, "logs-to-" + k, "salvaged logs with root wads installed", "Logs installed", n, "pieces/year", "calculated", "2028-07")
# ---- electricity
flow("grid", "aeration-unit", EL, "grid-to-aerator", "electricity supplied to aeration compressor", "Aerator electricity", KWH, "kWh/year", "assumption", "ice season 2028-12-15..2029-03-24", "Upper bound: continuous running for 100 days; DO-triggered operation will use less.")
exch("aeration-unit", "aerator-dissipation", "outflow", EL, "electricity dissipated as heat and compression work", "Dissipated energy", KWH, "kWh/year", "calculated", "ice season")

# ---- boundary
boundary = {"$dtId": PFX + "boundary", "$metadata": {"$model": "dtmi:com:example:SpatiotemporalBoundary;2"},
            "spaceExtent": "2.3 ha (23,000 m2) urban lakefront brownfield parcel, 180 m frontage x 127.8 m, ground surface to -4.5 m LWD, landward of the existing shoreline",
            "period": PERIOD, "isEnvironment": True,
            "stockIds": {s: True for s, r in L_stocks.items() if r["insideBoundary"]},
            "flowIds": {f: True for f, r in L_flows.items() if twins[r["source"][len(PFX):]]["_onsite"] or twins[r["target"][len(PFX):]]["_onsite"]},
            "boundarySystemDefinition": {H: {"flowUnit": "m2/year", "stockUnit": "m2", "flowToStockFactor": 1.0}}}

# ================================================================ balances
def balance():
    out = []; tot = defaultdict(lambda: [0.0, 0.0, 0.0])   # system -> [boundary in, boundary out, dStock on site]
    for tid, t in twins.items():
        if not t["_onsite"]: continue
        d = PFX + tid; systems = set()
        ds, fin, fo = defaultdict(float), defaultdict(float), defaultdict(float)
        for sid, r in L_stocks.items():
            if r["twin"] == d: ds[r["system"]] += r["closing"] - r["opening"]; systems.add(r["system"])
        for r in L_flows.values():
            if r["target"] == d: fin[r["system"]] += r["value"]; systems.add(r["system"])
            if r["source"] == d: fo[r["system"]] += r["value"]; systems.add(r["system"])
        for r in L_exch.values():
            if r["twin"] == d:
                (fin if r["direction"] == "inflow" else fo)[r["system"]] += r["value"]; systems.add(r["system"])
        for s in sorted(systems):
            resid = fin[s] - fo[s] - ds[s]
            incomplete = (tid == "terrace" and s == WAT)
            tol = max(0.05, 1e-6*max(fin[s], fo[s], abs(ds[s])))
            out.append({"twin": d, "system": s, "inflow": round(fin[s], 3), "outflow": round(fo[s], 3), "stockChange": round(ds[s], 3),
                        "residual": round(resid, 3), "unit": su(s),
                        "status": "incomplete" if incomplete else ("pass" if abs(resid) <= tol else "fail")})
            tot[s][2] += ds[s]
    for r in L_flows.values():
        if r["crossesBoundary"]:
            tot[r["system"]][0 if twins[r["target"][len(PFX):]]["_onsite"] else 1] += r["value"]
    for r in L_exch.values(): tot[r["system"]][0 if r["direction"] == "inflow" else 1] += r["value"]
    bnd = []
    for s, (i, o, d) in sorted(tot.items()):
        resid = i - o - d
        bnd.append({"system": s, "boundaryInflow": round(i, 3), "boundaryOutflow": round(o, 3), "onSiteStockChange": round(d, 3), "residual": round(resid, 3), "unit": su(s),
                    "status": "incomplete" if s == WAT else ("pass" if abs(resid) <= max(0.05, 1e-6*max(i, o, abs(d))) else "fail")})
    return out, bnd
asset_bal, bnd_bal = balance()

# ================================================================ checks
checks = []
def chk(cid, persp, desc, criterion, value, status, note=""):
    checks.append({"id": cid, "perspective": persp, "description": desc, "criterion": criterion, "value": value, "status": status, "note": note})
pf = lambda ok: "pass" if ok else "fail"
fish_closing = sum(r["closing"] for r in L_stocks.values() if r["quantityName"] == FISHQ)
chk("G1", "goal", "Fish habitat area wetted at design low water, lake-connected, clean substrate, at period close", f">= {GOAL} m2", round(fish_closing, 1), pf(fish_closing >= GOAL), "Physical habitat as built; biological use not yet demonstrated.")
area_close = sum(r["closing"] for r in L_stocks.values() if r["system"] == H)
chk("B1", "physical balance", "Site land/water-cover area conserved (sum of closing area stocks)", f"= {SITE_AREA} m2 +/- 0.05", round(area_close, 3), pf(abs(area_close - SITE_AREA) < 0.05))
nfail = [b for b in asset_bal if b["status"] == "fail"]; ninc = [b for b in asset_bal if b["status"] == "incomplete"]
chk("B2", "physical balance", "Per-asset balances, every on-site asset and system (inflow - outflow = stock change)", "all residuals within tolerance", f"{len(asset_bal)-len(nfail)-len(ninc)} pass, {len(nfail)} fail, {len(ninc)} incomplete of {len(asset_bal)}", pf(not nfail), "Incomplete: water balance of the existing fill terrace (only seepage to the cap is quantified).")
bf = [b for b in bnd_bal if b["status"] == "fail"]
chk("B3", "physical balance", "Boundary balance per system (boundary inflow - outflow = on-site stock change)", "all residuals within tolerance", f"{len(bnd_bal)-len(bf)-1} pass, {len(bf)} fail, 1 incomplete of {len(bnd_bal)}", pf(not bf), "Water is incomplete at boundary level because the terrace groundwater balance is unresolved.")
chk("B4", "physical balance", "Native clay supply covers the isolation cap; remainder to landform cap", "excavated clay >= cap clay", f"{round(M_CLAY_EX)} t excavated vs {round(M_LINER)} t cap; {round(M_CLAY_IMPORT)} t imported for landform", pf(M_CLAY_EX >= M_LINER))
chk("P1", "performance", "Ice thickness (Stefan) vs overwintering pool depth at low water", "pool mean depth - ice >= 1.5 m", f"ice {ICE:.2f} m; free depth {ZONES['overwinter-pool']['depth'] - ICE:.2f} m", pf(ZONES["overwinter-pool"]["depth"] - ICE >= 1.5))
chk("P2", "performance", "Inlet channel stays open under ice at low water", "channel depth - ice >= 0.5 m", f"{CH_D - ICE:.2f} m", pf(CH_D - ICE >= 0.5))
chk("P3a", "performance", "Ice-season dissolved oxygen, passive design (no aeration) - first design iteration", f"min DO >= {DO_MIN} mg/L", f"{DO_BASE['min_do']:.2f} mg/L", pf(DO_BASE["min_do"] >= DO_MIN), "Failed; led to adding the aeration unit.")
chk("P3b", "performance", "Ice-season dissolved oxygen with DO-triggered aeration (revised design)", f"min DO >= {DO_MIN} mg/L", f"{DO_AER['min_do']:.2f} mg/L", pf(DO_AER["min_do"] >= DO_MIN), "Well-mixed box model; depends on assumed exchange, demand and transfer efficiency.")
chk("P3c", "performance", "Stress case (exchange halved, demand 0.9 g/m2/d) with first aerator size 3.4 m3/h - second design iteration", f"min DO >= {DO_MIN} mg/L", f"{DO_STRESS_V1['min_do']:.2f} mg/L (nominal case {DO_AER_V1['min_do']:.2f})", pf(DO_STRESS_V1["min_do"] >= DO_MIN), "Failed; aerator doubled to 6.8 m3/h, 0.5 kW.")
chk("P3d", "performance", "Stress case (exchange halved, demand 0.9 g/m2/d) with final aerator 6.8 m3/h", f"min DO >= {DO_MIN} mg/L", f"{DO_STRESS['min_do']:.2f} mg/L", pf(DO_STRESS["min_do"] >= DO_MIN))
chk("P4", "performance", "Open-water mean residence time (volume at mean level / exchange)", "<= 30 d", f"{RES_OPEN:.1f} d", pf(RES_OPEN <= 30), "Exchange is an assumption; summer stagnation/algae risk not modelled.")
chk("P5", "performance", "Seepage through clay cap relative to lake exchange inflow", "<= 1 % of exchange volume", f"{SEEP:.1f} m3 = {100*SEEP/X_TOTAL:.2f} %", pf(SEEP <= 0.01*X_TOTAL), "Contaminant concentrations unknown; mass flux unresolved.")
veg = (ZONES["submergent-shelf"]["area"] + ZONES["emergent-marsh"]["area"])/A_FISH; coarse = ZONES["spawning-shoal"]["area"]/A_FISH; deep = ZONES["overwinter-pool"]["area"]/A_FISH
chk("P6", "performance", "Habitat composition: vegetated littoral 40-60 %, coarse spawning substrate >= 10 %, deep refuge >= 20 %", "all three", f"vegetated {100*veg:.1f} %, coarse {100*coarse:.1f} %, deep {100*deep:.1f} %", pf(0.4 <= veg <= 0.6 and coarse >= 0.10 and deep >= 0.20), "Criteria are design guidance chosen for mixed warm/cool-water fish; not a habitat suitability model.")
chk("P7", "performance", "Inlet armour stone size (Hudson, KD=2, 2H:1V) vs armour layer", "layer 0.8 m >= 2 x D50", f"W50 {W50:.0f} kg, D50 {D50:.2f} m, 2xD50 {2*D50:.2f} m", pf(0.8 >= 2*D50), "Design wave height assumed.")
chk("S1", "spatial", "Containment landform capacity vs contained volume (+5 %)", "capacity >= 1.05 x volume", f"{LF_CAP:.0f} m3 vs {V_CELL:.0f} m3", pf(LF_CAP >= 1.05*V_CELL))
front_need = TOP_L + 2*BUFFER_W + 5 + LF_FW; depth_need = SETBACK + LF_FL; emb_depth = CH_L + BW + O_TOP + BUFFER_W
chk("S2", "spatial", "Layout fits the parcel: frontage (embayment+buffer+gap+landform) and depth (setback+landform; embayment+buffer)", f"<= {FRONT:.0f} m frontage and <= {DEPTH_SITE:.1f} m depth", f"frontage {front_need:.1f} m; depth {depth_need:.1f} m and {emb_depth:.1f} m", pf(front_need <= FRONT and max(depth_need, emb_depth) <= DEPTH_SITE))
used = SITE_AREA - A_TERR_REMAIN
chk("S3", "spatial", "Share of parcel taken by the habitat system and containment", "<= 100 %; reported", f"{used:.0f} m2 = {100*used/SITE_AREA:.1f} %", pf(used <= SITE_AREA))
chk("S4", "spatial", "Landform base above high water and set back from the lake", "terrace >= high water + 1.0 m; setback >= 30 m", f"terrace +{Z_TERR} m vs high water +{Z_HIGH} m; setback {SETBACK:.0f} m", pf(Z_TERR >= Z_HIGH + 1.0))
chk("E1", "SEE", "Truck round trips: on-site containment (chosen) vs all contaminated soil to landfill", "reported; chosen option lower", f"chosen {trips_B:.0f} vs all-off-site {trips_A:.0f}", pf(trips_B < trips_A), "20 t payload.")
chk("E2", "SEE", "Indicative capital cost: chosen vs all-off-site disposal (unit-rate assumptions, +/-50 %)", "reported; chosen option lower", f"chosen ${cost_B/1e6:.2f} M vs ${cost_A/1e6:.2f} M", pf(cost_B < cost_A), "Not a cost estimate; rates are placeholders for comparing options.")
chk("E3", "SEE", "Lake breach scheduled outside the assumed spring-spawning in-water work restriction (Mar 15-Jul 15)", "breach date outside window", "2028-08-01", "pass", "Window assumed; confirm with the fisheries regulator.")
chk("E4", "SEE", "No lake infilling: habitat is cut into the parcel, not built on existing lakebed", "0 m2 of existing lakebed filled", "0 m2 (inlet mouth dredging footprint on lakebed not quantified)", "pass")
for cid, d in [("U1", "Contaminant concentrations in embayment water, sediment and fish tissue"), ("U2", "Sediment infilling of inlet and pool (littoral drift, runoff)"),
               ("U3", "Summer temperature, dissolved oxygen and algae"), ("U4", "Vegetation establishment and fish use of the habitat"),
               ("U5", "Geotechnical stability of cut slopes, landform and cofferdam; construction dewatering"), ("U6", "Flood, wave run-up and ice-push loads on banks and inlet"),
               ("U7", "Official DTDL parser validation and import into Azure Digital Twins")]:
    chk(cid, "untested", d, "n/a", "not evaluated", "untested")

unresolved = [
 {"id": PFX + "unr-fish", "asset": PFX + "embayment", "direction": "inflow", "system": "fish", "quantity": "fish colonisation and standing stock", "unit": "kg", "reason": "No fish community or lake population data; cannot be estimated defensibly. Fish-use performance check incomplete."},
 {"id": PFX + "unr-sediment", "asset": PFX + "inlet-channel", "direction": "inflow", "system": "sediment", "quantity": "littoral and suspended sediment deposition", "unit": "t/year", "reason": "No wave climate or sediment supply data. Long-term depth maintenance check incomplete."},
 {"id": PFX + "unr-contaminant", "asset": PFX + "emergent-marsh", "direction": "inflow", "system": "contaminant", "quantity": "contaminant mass flux with seepage", "unit": "kg/year", "reason": "Contaminant types and concentrations not given. Water/sediment quality check incomplete; only the seepage volume is quantified."},
 {"id": PFX + "unr-terrace-water", "asset": PFX + "terrace", "direction": "inflow/outflow", "system": WAT, "quantity": "precipitation, evapotranspiration, runoff and groundwater exchange of the remaining fill terrace", "unit": "m3/year", "reason": "Hydrogeology of the fill unknown. Terrace water balance and boundary water balance incomplete."},
 {"id": PFX + "unr-dewatering", "asset": PFX + "terrace", "direction": "outflow", "system": WAT, "quantity": "construction dewatering inside the cofferdam (contaminated groundwater needing treatment)", "unit": "m3", "reason": "Depends on fill permeability and cofferdam design."},
 {"id": PFX + "unr-shoreline", "asset": PFX + "inlet-channel", "direction": "outflow", "system": "demolition material", "quantity": "existing shoreline structure removed at the inlet mouth (about 22 m)", "unit": "t", "reason": "Type and section of existing shoreline protection unknown."},
 {"id": PFX + "unr-seed", "asset": PFX + "riparian-buffer", "direction": "inflow", "system": PL, "quantity": "native seed mixes on bench and buffer", "unit": "kg", "reason": "Seeding rate not designed; only plugs, shrubs and trees are counted."},
 {"id": PFX + "unr-offsite-stocks", "asset": "off-site twins", "direction": "n/a", "system": "all", "quantity": "stocks of the lake, landfill, quarry, soil supplier, nursery, wood yard and grid", "unit": "various", "reason": "Outside the boundary and not needed for on-site balances; not tracked."},
]
schema_limits = [
 {"id": "SL1", "limitation": "StockRecord has no system field, and a twin has a single system string although several assets hold stocks of more than one system.", "handling": "Each stock's system is recorded in ledger.json > stocks; unit strings differ by system except the two tonne-based soil systems.", "extension": "Add system:string to StockRecord."},
 {"id": "SL2", "limitation": "One boundary period only; no timing fields on stocks, flows or exchanges.", "handling": "Timing is in ledger.json. The 100-day ice-season oxygen budget is a sub-period balance and is recorded as the linked record ledger.json > subPeriodRecords.iceSeasonOxygenBudget instead of graph stocks/flows.", "extension": "Add optional period/timing to Quantity and StockRecord, or allow nested boundaries."},
 {"id": "SL3", "limitation": "No property for capacities, dimensions, elevations or operating set-points.", "handling": "Recorded in ledger.json > capacities.", "extension": "Add a capacity Map to Twin."},
 {"id": "SL4", "limitation": "No way to mark a quantity as assumption/calculated/evidence or unresolved in the graph.", "handling": "basis fields and the unresolved list in ledger.json.", "extension": "Add basis/status to Quantity and StockRecord."},
]
capacities = [
 {"asset": PFX + "embayment", "name": "basin at low water", "value": f"{BW:.0f} x {BL:.0f} m, {BW*BL:.0f} m2; water volume {V_LWD:.0f} m3 at LWD incl. channel"},
 {"asset": PFX + "inlet-channel", "name": "geometry", "value": f"{CH_W:.0f} m wide x {CH_L} m long at LWD, {CH_D} m deep, 2H:1V armoured sides, 0.8 m armour (D50 >= {D50:.2f} m)"},
 {"asset": PFX + "overwinter-pool", "name": "depth", "value": "3.0-3.5 m below LWD (mean 3.3 m)"},
 {"asset": PFX + "submergent-shelf", "name": "depth", "value": "0.5-1.5 m below LWD (mean 1.0 m)"},
 {"asset": PFX + "emergent-marsh", "name": "depth", "value": "0.2-0.5 m below LWD (mean 0.35 m)"},
 {"asset": PFX + "spawning-shoal", "name": "depth and substrate", "value": "0.5-1.2 m below LWD; 0.5 m washed 20-150 mm cobble-gravel on 0.2 m gravel bedding"},
 {"asset": PFX + "flood-bench", "name": "geometry", "value": "5H:1V from LWD to +1.2 m, 6 m wide"},
 {"asset": PFX + "isolation-cap", "name": "barrier", "value": f"{LINER_THK} m compacted clay, k <= {LINER_K} m/s, {A_LINED:.0f} m2"},
 {"asset": PFX + "landform", "name": "containment capacity", "value": f"{LF_CAP:.0f} m3 (base {LF_W:.0f} x {LF_L:.1f} m, {LANDFORM_H} m high, 3H:1V); footprint with cap {LF_FW:.1f} x {LF_FL:.1f} m; cap {CAP_CLAY} m clay + {CAP_SOIL} m soil"},
 {"asset": PFX + "aeration-unit", "name": "oxygen transfer", "value": f"{AER_MAX:.2f} kg O2/d at zero DO; {AER_KW} kW; starts below 6 mg/L under ice"},
]
sub = {"iceSeasonOxygenBudget": {"asset": PFX + "embayment", "period": "2028-12-15/2029-03-24", "days": D_ICE, "unit": "kg O2",
        "underIceVolume_m3": round(V_UI, 1), "iceThickness_m": round(ICE, 3), "demand_kg_per_day": round(DEMAND, 3), "exchange_m3_per_day": round(Q_ICE, 2),
        "method": "well-mixed box, zero-order areal demand, dt 0.05 d",
        "withAeration": {k: round(v, 3) for k, v in DO_AER.items()}, "withoutAeration": {k: round(v, 3) for k, v in DO_BASE.items()}, "stressCaseFinalAerator": {k: round(v, 3) for k, v in DO_STRESS.items()},
        "balanceResidual_kg": round(DO_AER["opening"] + DO_AER["lake_import"] + DO_AER["aeration"] - DO_AER["export"] - DO_AER["demand"] - DO_AER["closing"], 6)}}

results = {"fishHabitatArea_m2": fish_closing, "goal_m2": GOAL, "areas_m2": {"bench": A_BENCH, "upperBank": A_UBANK, "channelBanks": A_CHBANK, "buffer": A_BUFFER, "landform": A_LANDFORM, "terraceRemaining": A_TERR_REMAIN},
           "earthworks": {"contaminated_m3": V_CONT, "contaminated_t": M_CONT, "byPart_m3": cont_m3, "nativeClay_m3": V_CLAY_EX, "toLandfill_t": M_OFFSITE, "toLandform_t": M_CELL, "linedArea_m2": A_LINED, "capClay_t": M_LINER, "landformCapClay_t": M_CAPCLAY, "clayImport_t": M_CLAY_IMPORT, "imports_t": import_t},
           "water": {"volumeLWD_m3": V_LWD, "closingVolume_m3": sum(dS.values()), "exchangeOpen_m3_d": Q_OPEN, "exchangeIce_m3_d": Q_ICE, "exchangeTotal_m3": X_TOTAL, "seepage_m3": SEEP, "runoff_m3": RUNOFF, "residenceOpen_d": RES_OPEN},
           "oxygen": {"base": DO_BASE, "aerated": DO_AER, "aeratedV1": DO_AER_V1, "stressV1": DO_STRESS_V1, "stress": DO_STRESS, "aeratorMax_kg_d": AER_MAX, "demand_kg_d": DEMAND, "underIceVolume_m3": V_UI}, "electricity_kWh": KWH,
           "plants": plants, "logs": logs, "trips": {"chosen": trips_B, "allOffsite": trips_A}, "cost_usd": {"chosen": cost_B, "allOffsite": cost_A},
           "landform": {"W": LF_W, "L": LF_L, "capacity_m3": LF_CAP, "needed_m3": V_CELL, "footprint": [LF_FW, LF_FL]}, "armour": {"W50_kg": W50, "D50_m": D50}}

clean = lambda t: {k: v for k, v in t.items() if not k.startswith("_")}
model = json.load(open(os.path.join(OUT, "model.json")))
graph = {"digitalTwinsFileInfo": {"fileVersion": "1.0.0"}, "digitalTwinsModels": model,
         "digitalTwinsGraph": {"digitalTwins": [boundary] + [clean(t) for t in twins.values()], "relationships": list(rels.values())}}
ledger = {"meta": {"design": "Urban lakefront fish-habitat embayment", "idPrefix": PFX, "period": PERIOD, "model": "Claude Fable 5.2 (claude-fable-5-2)", "date": "2026-12-28",
                   "datum": "LWD = design low-water datum = 0.0 m; all elevations relative to it",
                   "twinKinds": {PFX + k: {"kind": t["_kind"], "insideBoundary": t["_onsite"]} for k, t in twins.items()}},
          "requestedSystem": {H: {"flowUnit": "m2/year", "stockUnit": "m2", "flowToStockFactor": 1.0, "meaning": "land/water-cover area of the parcel; fish habitat area is the stock that carries the goal"}},
          "systemUnits": {s: {"flowUnit": fu(s), "stockUnit": su(s), "flowToStockFactor": 1.0} for s in UNITS if s != H},
          "stocks": L_stocks, "flows": L_flows, "exchanges": L_exch, "capacities": capacities, "assumptions": list(A.values()),
          "unresolved": unresolved, "schemaLimitations": schema_limits, "subPeriodRecords": sub,
          "balances": {"perAsset": asset_bal, "boundary": bnd_bal}, "checks": checks}
json.dump(graph, open(os.path.join(OUT, "graph.json"), "w"), indent=1)
json.dump(ledger, open(os.path.join(OUT, "ledger.json"), "w"), indent=1)
json.dump(results, open(os.path.join(HERE, "results.json"), "w"), indent=1)
if __name__ == "__main__":
    for c in checks: print(f"{c['id']:4} {c['status']:8} {c['description'][:80]:80} {c['value']}")
    print("twins", len(twins) + 1, "relationships", len(rels), "stocks", len(L_stocks), "flows", len(L_flows), "exchanges", len(L_exch))
