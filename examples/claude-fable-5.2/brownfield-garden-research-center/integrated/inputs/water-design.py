"""Water system - brownfield garden research center.

Run:  python3 design.py
Writes graph.json, ledger.json, results.json, checks.txt, figures/*.png, design-report.pdf.
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import sitedata as S
import twinlib as T

HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
M = range(12)

# =============================================================================
# 1. DEMAND (assumptions unless marked given)
# =============================================================================
OP_DAYS = 312                       # operating days per year (6 days/week)
FTE, VISITORS = 50, 80              # people per operating day (assumption)
L_FLUSH, L_URINAL = 4.2, 0.5        # litres: dual-flush average, pint urinal
toilets_d = (FTE / 2 * 3 * L_FLUSH + FTE / 2 * (1 * L_FLUSH + 2 * L_URINAL)
             + VISITORS / 2 * 0.5 * L_FLUSH + VISITORS / 2 * (0.1 * L_FLUSH + 0.4 * L_URINAL)) / 1e3   # m3/day
taps_d = 0.5 * (3 * FTE + 0.5 * VISITORS) / 1e3
kitchen_d, showers_d, lab_d = FTE * 2 / 1e3, 5 * 30 / 1e3, 0.100
drink_d = (FTE * 1.5 + VISITORS * 0.2) / 1e3
grey_d = taps_d + kitchen_d + showers_d + lab_d          # potable water that returns to drains
potable_d = grey_d + drink_d
jan_d = 0.040
ww_avg_d = toilets_d + grey_d + jan_d
PEAK_FACTOR = 1.5                   # busy event day against the average operating day
ww_peak_d = ww_avg_d * PEAK_FACTOR
TREAT_CAP = 1.57                    # m3/day (given)

# =============================================================================
# 2. ASSETS (sizes)
# =============================================================================
A_HARD, A_GREEN = S.ROOF_PV_ZONE, S.ROOF_GREEN
A_GARDEN = S.LAND["demonstration gardens (irrigated)"]
A_SLOPES = (S.LAND["solar slope array (meadow beneath)"] + S.LAND["native meadow on slopes"]
            + S.LAND["oak-hickory woodland on steep slopes"] + S.LAND["shrubland and woodland edge"])
A_PAVE, A_LAGOON = S.LAND["permeable paving, paths and terraces"], S.LAND["lagoon (open water and emergent shelf)"]
A_RG, A_WET = S.LAND["rain gardens / bioretention"], S.LAND["constructed treatment wetland"]
assert abs(S.FOOTPRINT + A_GARDEN + A_SLOPES + A_PAVE + A_LAGOON + A_RG + A_WET - S.SITE_AREA) < 1e-6
CISTERN = 60.0                      # m3 buried concrete rainwater cistern
RECLAIM_TANK, RECLAIM_LEVEL = 8.0, 6.0
SEPTIC_VOL = 6.0                    # m3 two-chamber primary settling tank
WET_DEPTH, WET_POROSITY = 0.6, 0.38
LAGOON_POOL = 400.0                 # m3 at normal pool (400 m2, 1.0 m mean depth, 2.0 m deep zone for overwintering)
LAGOON_MIN = 300.0                  # m3: no more than 0.25 m drawdown, for aquatic life
SLUDGE_RATE = 0.4                   # m3/yr settled sludge and scum
CG = [0.7, 0.7, 0.6, 0.5, 0.35, 0.3, 0.3, 0.3, 0.4, 0.5, 0.6, 0.7]   # green roof monthly runoff share
C_SLOPE, C_GARDEN = 0.15, 0.10      # annual runoff coefficients, restored slopes / terraced gardens
EST_WEEKS = [0, 0, 0, 0, 0, 4, 4.4, 4.4, 2, 0, 0, 0]
# Revision 1 (see report): woody planting is phased over two seasons, 500 plants each, so that a dry
# establishment year does not draw the lagoon below its minimum. First pass used 1,000 plants in one season.
EST_PLANTS, EST_L = 500, 15         # woody plants watered per establishment season, litres each per week
FIRST_PASS = dict(dry_lagoon_min=288.0, dry_flush_short=0.9)


def simulate(rain=1.0, irr=1.0, years=4):
    """Monthly water balance. Returns annual totals (m3/yr) and traces for the last (periodic) year."""
    cist, lag = CISTERN * 0.5, LAGOON_POOL
    for y in range(years):
        a = dict.fromkeys(["rain_hard", "hard_cist", "hard_ff", "hard_evap", "rain_green", "green_cist", "green_et",
                           "cist_jan", "cist_gard", "cist_green", "cist_over", "lag_irr_backup", "lag_est", "rain_gard",
                           "gard_run", "gard_et", "gard_perc", "rain_slope", "slope_run", "slope_et", "slope_perc",
                           "rain_pave", "pave_evap", "pave_over", "pave_perc", "rain_wet", "wet_et", "wet_out",
                           "rain_lag", "lag_evap", "lag_over", "rain_rg", "rg_et", "rg_inf", "reclaim_wc", "reclaim_disp",
                           "short_wc", "cist_wc"], 0.0)
        tr = dict(cist=[], lag=[], reclaim_ratio=[], irr=[])
        c0, l0 = cist, lag
        for m in M:
            P, PET, f = S.PRECIP[m] / 1e3 * rain, S.PET[m] / 1e3, S.DAYS[m] / 365
            # roof
            rh, rg_ = P * A_HARD, P * A_GREEN
            irr_green = (0.015 * A_GREEN if m in (6, 7) else 0.0) * irr
            g_run = CG[m] * rg_
            inflow = 0.90 * rh + g_run
            # garden irrigation need (drip, 90 % efficient; x1.5 for dry spells hidden by monthly means)
            need_g = max(0.0, 0.8 * PET - 0.7 * P) * A_GARDEN / 0.9 * 1.5 * irr
            jan = jan_d * OP_DAYS * f
            cist += inflow
            # treatment line (flushing make-up has first call on the cistern)
            ww = ww_avg_d * OP_DAYS * f
            wet_rain = P * A_WET
            wet_et = min(1.2 * PET * A_WET, 0.9 * (ww + wet_rain))
            wet_out = ww + wet_rain - wet_et
            wc = toilets_d * OP_DAYS * f
            to_wc = min(wc, wet_out)
            mk = min(wc - to_wc, cist); cist -= mk          # revision 1: rainwater make-up valve to the reclaimed tank
            s_jan = min(jan, cist); cist -= s_jan
            s_g = min(need_g, cist); cist -= s_g
            s_gr = min(irr_green, cist); cist -= s_gr
            backup = (need_g - s_g) + (irr_green - s_gr) + (jan - s_jan)     # drawn from the lagoon instead
            est = EST_WEEKS[m] * EST_PLANTS * EST_L / 1e3 * irr
            # gardens
            gr_rain = P * A_GARDEN
            g_runoff = C_GARDEN * gr_rain
            avail = gr_rain - g_runoff + need_g
            g_et = min(0.8 * PET * A_GARDEN, avail)
            # slopes
            sl_rain = P * A_SLOPES
            sl_run = C_SLOPE * sl_rain
            avail_s = sl_rain - sl_run + est
            sl_et = min(0.9 * PET * A_SLOPES, avail_s)
            # paving
            pv = P * A_PAVE
            over = max(0.0, cist - CISTERN); cist -= over
            # lagoon
            lag += sl_run + over + P * A_LAGOON
            evap = min(PET * A_LAGOON, lag)
            lag -= evap + est + backup
            lag_over = max(0.0, lag - LAGOON_POOL); lag -= lag_over
            # rain gardens
            rg_in = 0.05 * rh + 0.05 * pv + g_runoff + lag_over + P * A_RG
            rg_et = min(1.0 * PET * A_RG, rg_in)
            for k, v in dict(rain_hard=rh, hard_cist=0.90 * rh, hard_ff=0.05 * rh, hard_evap=0.05 * rh, rain_green=rg_,
                             green_cist=g_run, green_et=rg_ - g_run + irr_green, cist_jan=s_jan, cist_gard=s_g,
                             cist_green=s_gr, cist_over=over, lag_irr_backup=backup, lag_est=est, rain_gard=gr_rain,
                             gard_run=g_runoff, gard_et=g_et, gard_perc=avail - g_et, rain_slope=sl_rain, slope_run=sl_run,
                             slope_et=sl_et, slope_perc=avail_s - sl_et, rain_pave=pv, pave_evap=0.15 * pv,
                             pave_over=0.05 * pv, pave_perc=0.80 * pv, rain_wet=wet_rain, wet_et=wet_et, wet_out=wet_out,
                             rain_lag=P * A_LAGOON, lag_evap=evap, lag_over=lag_over, rain_rg=P * A_RG, rg_et=rg_et,
                             rg_inf=rg_in - rg_et, reclaim_wc=to_wc, reclaim_disp=wet_out - to_wc, short_wc=wc - to_wc - mk, cist_wc=mk).items():
                a[k] += v
            tr["cist"].append(cist); tr["lag"].append(lag); tr["reclaim_ratio"].append(wet_out / wc)
            tr["irr"].append(need_g + irr_green + est)
    a["cist_open"], a["cist_close"], a["lag_open"], a["lag_close"] = c0, cist, l0, lag
    return a, tr


A, TR = simulate()
DRY, TRD = simulate(rain=0.7, irr=1.3)
assert A["cist_wc"] < 1e-9 and A["lag_irr_backup"] < 1e-9, "average year needs no make-up or backup"
assert abs(A["cist_open"] - A["cist_close"]) < 1e-6 and abs(A["lag_open"] - A["lag_close"]) < 1e-6

toilets_y, grey_y, drink_y, jan_y = toilets_d * OP_DAYS, grey_d * OP_DAYS, drink_d * OP_DAYS, jan_d * OP_DAYS
potable_y, ww_y = potable_d * OP_DAYS, ww_avg_d * OP_DAYS
irr_gard = A["cist_gard"]
irr_green = A["cist_green"]
irr_total = irr_gard + irr_green + A["lag_est"] + A["lag_irr_backup"]

# =============================================================================
# 3. STORM EVENT: 5-year, 24-hour
# =============================================================================
CN_SLOPE = 74.0                     # restored meadow/woodland/shrub on amended fill, HSG C, steep
RG_PONDING, RG_SOIL, RG_GRAVEL = 0.30, 0.6 * 0.25, 0.3 * 0.40      # m of water storage per m2
K_SUBSOIL = 0.002                   # m/h design exfiltration to subsoil (to be field-tested)
LAGOON_LIVE = 0.6 * 450.0           # m3: 0.6 m rise over a 400-500 m2 surface
PAVE_STORE = A_PAVE * 0.30 * 0.35   # m3 in open-graded sub-base
GREEN_RETAIN = 0.025                # m retained by green roof in a large storm


def storm(P_mm, cn=CN_SLOPE):
    P = P_mm / 1e3
    Sr = 25400 / cn - 254
    q = (P_mm - 0.2 * Sr) ** 2 / (P_mm + 0.8 * Sr) / 1e3 if P_mm > 0.2 * Sr else 0.0
    e = dict(rain_hard=P * A_HARD, rain_green=P * A_GREEN, rain_slope=P * (A_SLOPES + A_GARDEN), rain_pave=P * A_PAVE,
             rain_lag=P * A_LAGOON, rain_rg=P * A_RG, rain_wet=P * A_WET)
    e["hard_run"] = 0.95 * e["rain_hard"]
    e["hard_wet"] = e["rain_hard"] - e["hard_run"]
    e["green_ret"] = min(GREEN_RETAIN * A_GREEN, e["rain_green"])
    e["green_run"] = e["rain_green"] - e["green_ret"]
    e["roof_to_lag"] = e["hard_run"] + e["green_run"]            # cistern assumed full: passes straight through
    e["slope_run"] = q * (A_SLOPES + A_GARDEN)
    e["slope_ret"] = e["rain_slope"] - e["slope_run"]
    e["pave_stored"] = min(PAVE_STORE, e["rain_pave"])
    e["pave_over"] = e["rain_pave"] - e["pave_stored"]
    e["wet_stored"] = min(0.10 * A_WET, e["rain_wet"])
    e["wet_over"] = e["rain_wet"] - e["wet_stored"]
    lag_in = e["roof_to_lag"] + e["slope_run"] + e["rain_lag"] + e["wet_over"]
    e["lag_stored"] = min(LAGOON_LIVE, lag_in)
    e["lag_over"] = lag_in - e["lag_stored"]
    rg_in = e["lag_over"] + e["pave_over"] + e["rain_rg"]
    e["rg_inf"] = min(K_SUBSOIL * 24 * A_RG, rg_in)
    rg_cap = (RG_PONDING + RG_SOIL + RG_GRAVEL) * A_RG
    e["rg_stored"] = min(rg_cap, rg_in - e["rg_inf"])
    e["offsite"] = rg_in - e["rg_inf"] - e["rg_stored"]
    e["rg_pond_depth"] = max(0.0, e["rg_stored"] / A_RG - RG_SOIL - RG_GRAVEL)
    e["total_rain"] = P * S.SITE_AREA
    e["runoff_generated"] = e["roof_to_lag"] + e["slope_run"] + e["pave_over"] + e["wet_over"] + e["rain_lag"] + e["rain_rg"]
    return e


EV = storm(S.STORM_5YR_24H)
lo, hi = S.STORM_5YR_24H, 400.0
for _ in range(50):                 # largest 24 h depth held with no off-site discharge
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if storm(mid)["offsite"] <= 1e-9 else (lo, mid)
P_MAX = lo
EV_CN80 = storm(S.STORM_5YR_24H, cn=80.0)
Sr_pre = 25400 / 92.0 - 254
pre_runoff = (S.STORM_5YR_24H - 0.2 * Sr_pre) ** 2 / (S.STORM_5YR_24H + 0.8 * Sr_pre) / 1e3 * S.SITE_AREA
pond_drain_h = EV["rg_pond_depth"] / K_SUBSOIL
infil_per_day = K_SUBSOIL * 24 * (A_RG + A_PAVE)
recovery_days = (EV["lag_stored"] + EV["rg_stored"] + EV["pave_stored"]) / infil_per_day

# treatment sizing
bod_load = 0.150 * TREAT_CAP / A_WET * 1e3              # g BOD/m2/day at 150 mg/L after settling
hyd_load = TREAT_CAP / A_WET * 100                       # cm/day
wet_pore = A_WET * WET_DEPTH * WET_POROSITY
hrt_wet = wet_pore / TREAT_CAP
hrt_septic = SEPTIC_VOL / TREAT_CAP
disp_area, ltar = 150.0, 0.010                           # m2, m/day long-term acceptance rate
# electricity for the water system (MWh/yr)
E_w = dict(rainwater_booster=0.4 * (jan_y + irr_gard + irr_green) / 1e3, reclaimed_booster=0.4 * toilets_y / 1e3,
           sand_filter_recirculation=1.0 * ww_y / 1e3, uv=0.040 * 8760 / 1e3, lagoon_circulation=0.25 * 4000 / 1e3,
           irrigation_pump=0.5 * A["lag_est"] / 1e3, controls=0.2)
E_water = sum(E_w.values())
ENERGY_ALLOWANCE = 6.0                                   # MWh/yr reserved in the energy design

# =============================================================================
# 4. TWIN GRAPH
# =============================================================================
G = T.Graph("bgrc-wa", "1.2 ha brownfield extension site of the botanical garden and conservatory campus "
            "(building, slopes and landscape inside the property line)",
            "2030-01-01/2030-12-31 (first operating year, average rainfall 950 mm; includes first-season plant establishment)",
            "site", "Brownfield garden research center site (1.2 ha)", "Research center site", "water")
W, WU, EVS, EU = "water", "m3/year", "storm-event", "m3/event"
G.system(W, WU, "m3", 1)
G.system(EVS, EU, "m3", 1, requested=False,
         note=f"5-year 24-hour design storm, {S.STORM_5YR_24H:.0f} mm in one day; stocks open empty (live storage) before the storm and close at the end of the 24 h; separate from the annual balance")
G.system("energy", "MWh/year", "MWh", 1, requested=False, note="supporting dependency: electricity for water-system pumps and UV")

G.twin("muni", "input", "Municipal potable water main (campus service connection)", "Municipal water main", W, onsite=False)
G.twin("bldg", "process", "Education, research and office building (contains fixtures and water plant room)", "Research center building", W)
G.twin("roof", "input", f"Building roof: {A_HARD:.0f} m2 PV/hard roof and {A_GREEN:.0f} m2 green roof", "Roof catchment", W, parent="bldg")
G.twin("cistern", "process", f"Buried rainwater cistern, {CISTERN:.0f} m3, with first-flush diverter and filter", "Rainwater cistern", W)
G.twin("potfix", "process", "Potable fixtures: taps, kitchenettes, showers, lab sinks, drinking fountains", "Potable fixtures", W, parent="bldg")
G.twin("wc", "process", "Dual-flush toilets and low-flow urinals", "Toilets and urinals", W, parent="bldg")
G.twin("jan", "process", "Janitorial sinks and cleaning taps", "Janitorial sinks", W, parent="bldg")
G.twin("septic", "process", f"Two-chamber primary settling tank, {SEPTIC_VOL:.0f} m3", "Primary settling tank", W)
G.twin("wetland", "process", f"Subsurface-flow constructed treatment wetland, {A_WET:.0f} m2", "Treatment wetland", W)
G.twin("polish", "process", "Recirculating sand filter and UV disinfection unit (water plant room)", "Sand filter and UV", W, parent="bldg")
G.twin("reclaim", "process", f"Reclaimed water tank, {RECLAIM_TANK:.0f} m3, with booster pump", "Reclaimed water tank", W, parent="bldg")
G.twin("disp", "output", f"Planted subsurface dispersal bed, {disp_area:.0f} m2, under meadow in clean fill", "Dispersal bed", W)
G.twin("irr", "process", "Drip irrigation network and lagoon irrigation pump", "Irrigation network", W)
G.twin("gardens", "output", f"Demonstration gardens, {A_GARDEN:.0f} m2", "Demonstration gardens", W)
G.twin("slopes", "process", f"Restored slopes: meadow, woodland, shrubland and under-array meadow, {A_SLOPES:.0f} m2", "Restored slopes", W)
G.twin("paving", "output", f"Permeable paving with open-graded sub-base, {A_PAVE:.0f} m2", "Permeable paving", W)
G.twin("lagoon", "process", f"Lagoon, {A_LAGOON:.0f} m2, {LAGOON_POOL:.0f} m3 normal pool, clay-lined", "Lagoon", W)
G.twin("raing", "output", f"Rain gardens / bioretention cells, {A_RG:.0f} m2", "Rain gardens", W)
G.twin("panel", "input", "Site loads panel (from the energy system)", "Site loads panel", "energy")

def fl(s, d, i, q, n, v, **k): G.flow(s, d, i, q, n, v, WU, W, **k)
def ex(t, i, dr, q, n, v, **k): G.exchange(t, i, dr, q, n, v, WU, W, **k)

# stocks (annual system)
G.stock("cistern", "cistern", "rainwater stored in cistern", "Cistern water", A["cist_open"], A["cist_close"], "m3", W,
        capacity=f"{CISTERN:.0f} m3", timing="1 Jan / 31 Dec", basis=f"periodic monthly simulation; range {min(TR['cist']):.0f}-{max(TR['cist']):.0f} m3 at month ends")
G.stock("lagoon", "lagoon", "water in lagoon", "Lagoon water", A["lag_open"], A["lag_close"], "m3", W,
        capacity=f"{LAGOON_POOL:.0f} m3 normal pool + {LAGOON_LIVE:.0f} m3 storm storage above it", timing="1 Jan / 31 Dec",
        basis=f"periodic monthly simulation; lowest month end {min(TR['lag']):.0f} m3")
G.stock("reclaim", "reclaim", "treated water held for toilet flushing", "Reclaimed water", RECLAIM_LEVEL, RECLAIM_LEVEL, "m3", W,
        capacity=f"{RECLAIM_TANK:.0f} m3", basis="operating level held at 75 %; about 11 days of average toilet demand")
G.stock("septic", "septic-water", "wastewater in settling tank", "Tank liquid", SEPTIC_VOL - 1.0, SEPTIC_VOL - 1.0 - SLUDGE_RATE, "m3", W,
        basis="liquid volume = tank volume - sludge")
G.stock("septic", "septic-sludge", "settled sludge and scum", "Sludge and scum", 1.0, 1.0 + SLUDGE_RATE, "m3", W,
        basis=f"accumulates {SLUDGE_RATE} m3/yr; pumped out about every 4 years (see unresolved)", status="assumption")
G.stock("wetland", "wetland-pore", "water in wetland gravel bed", "Wetland pore water", wet_pore, wet_pore, "m3", W,
        basis=f"{A_WET:.0f} m2 x {WET_DEPTH} m x porosity {WET_POROSITY}; level held by outlet standpipe")

# annual flows
fl("muni", "potfix", "muni-potable", "municipal potable water", "Municipal potable", potable_y, basis=f"{potable_d * 1e3:.0f} L/day x {OP_DAYS} days", boundary="enters site")
ex("potfix", "drunk", "outflow", "drinking water consumed by people", "Water drunk", drink_y, basis="leaves with people; the part returned via toilets is not counted twice")
fl("potfix", "septic", "grey", "greywater from taps, showers, kitchenettes and lab sinks", "Greywater", grey_y, basis=f"{grey_d * 1e3:.0f} L/day")
fl("reclaim", "wc", "reclaim-wc", "reclaimed water for flushing", "Flush water", A["reclaim_wc"], basis=f"{toilets_d * 1e3:.0f} L/day")
fl("wc", "septic", "black", "toilet and urinal wastewater", "Blackwater", A["reclaim_wc"], basis="flush water in = wastewater out; urine and faeces volume neglected")
fl("cistern", "jan", "cist-jan", "rainwater for cleaning", "Cleaning water", A["cist_jan"], basis=f"{jan_d * 1e3:.0f} L/day")
fl("jan", "septic", "jan-ww", "janitorial wastewater", "Cleaning wastewater", A["cist_jan"])
fl("septic", "wetland", "settled", "settled wastewater", "Settled wastewater", ww_y, basis="tank contents are constant in total (sludge displaces liquid), so outflow = inflow")
ex("wetland", "rain-wet", "inflow", "rain on treatment wetland", "Rain on wetland", A["rain_wet"])
ex("wetland", "et-wet", "outflow", "evapotranspiration from treatment wetland", "Wetland ET", A["wet_et"], basis="1.2 x reference ET")
fl("wetland", "polish", "wet-out", "wetland effluent", "Wetland effluent", A["wet_out"])
fl("polish", "reclaim", "polished", "filtered and disinfected water", "Treated water", A["wet_out"], basis="no loss in filter; backwash returns upstream (not modelled)")
fl("reclaim", "disp", "surplus", "treated water surplus to flushing", "Treated surplus", A["reclaim_disp"], basis="greywater and rain exceed the closed flushing loop")
ex("disp", "disp-inf", "outflow", "infiltration and plant uptake from dispersal bed", "Dispersal infiltration", A["reclaim_disp"])
ex("roof", "rain-roof", "inflow", "rain on roof", "Rain on roof", A["rain_hard"] + A["rain_green"])
fl("roof", "cistern", "harvest", "roof runoff harvested", "Harvested rain", A["hard_cist"] + A["green_cist"], basis="90 % of PV/hard roof rain; 30-70 % of green roof rain by month")
fl("roof", "raing", "firstflush", "first-flush diversion", "First flush", A["hard_ff"], basis="5 % of PV/hard roof rain")
ex("roof", "et-roof", "outflow", "evaporation from roof and green roof evapotranspiration", "Roof evaporation and ET", A["hard_evap"] + A["green_et"])
fl("cistern", "irr", "cist-irr", "rainwater for drip irrigation", "Irrigation rainwater", irr_gard + irr_green)
fl("cistern", "lagoon", "cist-over", "cistern overflow", "Cistern overflow", A["cist_over"])
fl("lagoon", "irr", "lag-irr", "lagoon water for first-season establishment watering", "Establishment water", A["lag_est"] + A["lag_irr_backup"],
   basis=f"{EST_PLANTS} woody plants x {EST_L} L/week in dry weeks; planting phased over two seasons", status="temporary; ends after establishment")
fl("irr", "gardens", "irr-gard", "drip irrigation to demonstration gardens", "Garden irrigation", irr_gard)
fl("irr", "roof", "irr-green", "drought irrigation to green roof", "Green roof irrigation", irr_green)
fl("irr", "slopes", "irr-est", "establishment watering of new woodland and shrub plantings", "Establishment watering", A["lag_est"] + A["lag_irr_backup"])
ex("gardens", "rain-gard", "inflow", "rain on gardens", "Rain on gardens", A["rain_gard"])
ex("gardens", "et-gard", "outflow", "garden evapotranspiration", "Garden ET", A["gard_et"])
ex("gardens", "perc-gard", "outflow", "percolation below garden root zone", "Garden percolation", A["gard_perc"])
fl("gardens", "raing", "gard-run", "garden runoff", "Garden runoff", A["gard_run"])
ex("slopes", "rain-slope", "inflow", "rain on restored slopes", "Rain on slopes", A["rain_slope"])
ex("slopes", "et-slope", "outflow", "evapotranspiration from restored slopes", "Slope ET", A["slope_et"], basis="0.9 x reference ET, limited by available water")
ex("slopes", "perc-slope", "outflow", "percolation below root zone on slopes", "Slope percolation", A["slope_perc"], status="soil-moisture carry-over between months not modelled")
fl("slopes", "lagoon", "slope-run", "slope runoff collected by swales", "Slope runoff", A["slope_run"], basis=f"annual runoff coefficient {C_SLOPE}")
ex("paving", "rain-pave", "inflow", "rain on permeable paving", "Rain on paving", A["rain_pave"])
ex("paving", "evap-pave", "outflow", "evaporation from paving", "Paving evaporation", A["pave_evap"])
ex("paving", "perc-pave", "outflow", "infiltration below paving sub-base", "Paving infiltration", A["pave_perc"])
fl("paving", "raing", "pave-over", "paving overflow", "Paving overflow", A["pave_over"])
ex("lagoon", "rain-lag", "inflow", "rain on lagoon", "Rain on lagoon", A["rain_lag"])
ex("lagoon", "evap-lag", "outflow", "lagoon evaporation", "Lagoon evaporation", A["lag_evap"], basis="reference ET x surface area")
fl("lagoon", "raing", "lag-over", "lagoon overflow above normal pool", "Lagoon overflow", A["lag_over"])
ex("raing", "rain-rg", "inflow", "rain on rain gardens", "Rain on rain gardens", A["rain_rg"])
ex("raing", "et-rg", "outflow", "rain garden evapotranspiration", "Rain garden ET", A["rg_et"])
ex("raing", "inf-rg", "outflow", "infiltration from rain gardens", "Rain garden infiltration", A["rg_inf"], status="depends on field infiltration rate and clean subsoil")

# storm event system
def efl(s, d, i, q, n, v, **k): G.flow(s, d, "ev-" + i, q, n, v, EU, EVS, **k)
def eex(t, i, dr, q, n, v, **k): G.exchange(t, "ev-" + i, dr, q, n, v, EU, EVS, **k)
def est(t, i, q, n, close, cap): G.stock(t, "ev-" + i, q, n, 0.0, close, "m3", EVS, capacity=cap, timing="start and end of the 24 h design storm")

eex("roof", "rain-roof", "inflow", "design-storm rain on roof", "Storm rain on roof", EV["rain_hard"] + EV["rain_green"])
est("roof", "roof", "storm water held on roof (green roof substrate, surface wetting)", "Roof retention", EV["green_ret"] + EV["hard_wet"], f"{GREEN_RETAIN * 1e3:.0f} mm on green roof")
efl("roof", "cistern", "roof-cist", "storm roof runoff", "Storm roof runoff", EV["roof_to_lag"])
efl("cistern", "lagoon", "cist-lag", "storm overflow of a full cistern", "Storm cistern overflow", EV["roof_to_lag"], basis="cistern assumed full before the storm")
eex("slopes", "rain-slope", "inflow", "design-storm rain on slopes and gardens", "Storm rain on slopes", EV["rain_slope"])
est("slopes", "slope", "storm water retained in slope and garden soils", "Slope soil retention", EV["slope_ret"], f"SCS curve number {CN_SLOPE:.0f}")
efl("slopes", "lagoon", "slope-lag", "storm runoff from slopes and gardens", "Storm slope runoff", EV["slope_run"], basis=f"SCS curve number {CN_SLOPE:.0f}; garden terraces lumped with slopes for the event")
eex("paving", "rain-pave", "inflow", "design-storm rain on paving", "Storm rain on paving", EV["rain_pave"])
est("paving", "pave", "storm water held in paving sub-base", "Sub-base storage", EV["pave_stored"], f"{PAVE_STORE:.0f} m3")
eex("wetland", "rain-wet", "inflow", "design-storm rain on treatment wetland", "Storm rain on wetland", EV["rain_wet"])
est("wetland", "wet", "storm water held in wetland freeboard", "Wetland freeboard", EV["wet_stored"], f"{0.10 * A_WET:.0f} m3")
eex("lagoon", "rain-lag", "inflow", "design-storm rain on lagoon", "Storm rain on lagoon", EV["rain_lag"])
est("lagoon", "lag", "storm water held above lagoon normal pool", "Lagoon storm storage", EV["lag_stored"], f"{LAGOON_LIVE:.0f} m3")
efl("lagoon", "raing", "lag-rg", "storm overflow from lagoon to rain gardens", "Storm lagoon overflow", EV["lag_over"])
eex("raing", "rain-rg", "inflow", "design-storm rain on rain gardens", "Storm rain on rain gardens", EV["rain_rg"])
est("raing", "rg", "storm water held in rain garden ponding, soil and gravel", "Rain garden storage", EV["rg_stored"], f"{(RG_PONDING + RG_SOIL + RG_GRAVEL) * A_RG:.0f} m3")
eex("raing", "inf-rg", "outflow", "infiltration from rain gardens during the storm", "Storm infiltration", EV["rg_inf"], basis=f"{K_SUBSOIL * 1e3:.0f} mm/h x 24 h")

# supporting electricity
G.twin("plant", "process", "Water plant room pumps, UV lamp, lagoon circulator and controls", "Water pumps and UV", "energy", parent="bldg")
G.flow("panel", "plant", "el-water", "electricity for water-system pumps, UV and controls", "Water-system electricity", E_water, "MWh/year", "energy",
       basis="; ".join(f"{k} {v:.2f}" for k, v in E_w.items()))
G.exchange("plant", "el-heat", "outflow", "pump and lamp energy dissipated as heat", "Pump and UV heat", E_water, "MWh/year", "energy")
G.exchange("panel", "el-supply", "inflow", "electricity supplied by the energy system", "Supply from energy system", E_water, "MWh/year", "energy",
           basis="the energy system is outside this model; its supply appears as a boundary inflow")

G.unresolved_item("offsite-large-storms", "raing", "outflow", W, "overflow to the city storm sewer in storms larger than the design storm", "m3/year",
                  "needs continuous simulation with a long local rainfall record; the modelled average year has no off-site discharge", "annual boundary water balance in wet years")
G.unresolved_item("sludge-haul", "septic", "outflow", W, "sludge pumped out and hauled to the municipal septage facility", "m3 about every 4 years",
                  "outside the one-year period; this is the one part of sanitary treatment that leaves the site", "100 % on-site treatment (solids)")
G.unresolved_item("infiltration-rate", "raing", "outflow", W, "field infiltration rate and permitted infiltration zones on the brownfield", "mm/h",
                  "no geotechnical or contamination data; 2 mm/h assumed, infiltration only in clean or capped zones", "storm recovery time; annual infiltration")
G.unresolved_item("backwash", "polish", "outflow", W, "sand filter backwash returned to the settling tank", "m3/year", "internal recycle, small; not sized", "none (internal loop)")
G.unresolved_item("peak-flow", "lagoon", "outflow", EVS, "peak discharge rate during the storm", "m3/s", "volume control only was modelled; no hydrograph routing", "storm peak-rate control")

# =============================================================================
# 5. CHECKS
# =============================================================================
C = []
def chk(ok, msg): C.append(f"[{'PASS' if ok else 'FAIL'}] {msg}")

nonpot = toilets_y + jan_y + irr_total
chk(A["short_wc"] < 1e-9 and A["lag_irr_backup"] < 1e-9,
    f"KPI non-potable supply: irrigation {irr_total:.0f}, flushing {toilets_y:.0f}, cleaning {jan_y:.0f} m3/yr all met from rainwater, lagoon and reclaimed water; municipal share 0 %")
chk(min(TR["reclaim_ratio"]) >= 1.0, f"reclaimed water covers flushing in every month (lowest month {min(TR['reclaim_ratio']):.2f} x demand)")
chk(min(TR["cist"]) > 0, f"cistern never empties in the average year (lowest month end {min(TR['cist']):.0f} m3 of {CISTERN:.0f})")
chk(min(TR["lag"]) >= LAGOON_MIN, f"lagoon stays above {LAGOON_MIN:.0f} m3 (lowest month end {min(TR['lag']):.0f} m3)")
chk(DRY["short_wc"] < 1e-9 and min(TRD["lag"]) >= LAGOON_MIN,
    f"dry year (70 % rain, 130 % irrigation): flushing fully met with {DRY['cist_wc']:.1f} m3 rainwater make-up; {DRY['lag_irr_backup']:.0f} m3 of irrigation is drawn from the lagoon, which stays at {min(TRD['lag']):.0f} m3 or more (minimum {LAGOON_MIN:.0f}); no municipal water")
dry_month = 0.8 * max(S.PET) / 1e3 * A_GARDEN / 0.9 + 0.015 * A_GREEN + jan_d * 26
chk(dry_month <= CISTERN + (LAGOON_POOL - LAGOON_MIN), f"rainless peak month: garden, green roof and cleaning demand {dry_month:.0f} m3 <= full cistern {CISTERN:.0f} m3 + allowed lagoon drawdown {LAGOON_POOL - LAGOON_MIN:.0f} m3")
chk(ww_peak_d <= TREAT_CAP, f"KPI treatment: peak-day wastewater {ww_peak_d:.2f} m3/day <= {TREAT_CAP} m3/day capacity (average {ww_avg_d:.2f}); 100 % of grey and sanitary water enters the on-site train")
chk(bod_load <= 6.0, f"wetland organic loading {bod_load:.1f} g BOD/m2/day <= 6 (subsurface-flow guideline)")
chk(hyd_load <= 5.0, f"wetland hydraulic loading {hyd_load:.1f} cm/day <= 5")
chk(hrt_wet >= 5 and hrt_septic >= 2, f"retention time: settling tank {hrt_septic:.1f} days (>= 2), wetland {hrt_wet:.0f} days (>= 5) at capacity flow")
chk(A["reclaim_disp"] / 365 <= disp_area * ltar, f"dispersal bed: {A['reclaim_disp'] / 365:.2f} m3/day average <= {disp_area * ltar:.2f} m3/day acceptance ({ltar * 1e3:.0f} L/m2/day)")
chk(EV["offsite"] < 1e-9, f"KPI storm: {S.STORM_5YR_24H:.0f} mm in 24 h = {EV['total_rain']:.0f} m3 of rain, {EV['runoff_generated']:.0f} m3 to manage, off-site discharge {EV['offsite']:.0f} m3")
used = EV["lag_stored"] + EV["rg_stored"]
cap = LAGOON_LIVE + (RG_PONDING + RG_SOIL + RG_GRAVEL) * A_RG
chk(used <= cap, f"lagoon and rain garden storage used {used:.0f} of {cap:.0f} m3 ({used / cap:.0%})")
chk(EV["pave_over"] < 1e-9, f"permeable paving holds its own storm rain ({EV['rain_pave']:.0f} of {PAVE_STORE:.0f} m3)")
chk(pond_drain_h <= 72, f"rain garden surface ponding {EV['rg_pond_depth'] * 1e3:.0f} mm drains in {pond_drain_h:.0f} h (<= 72 h)")
chk(EV_CN80["offsite"] < 1e-9, f"sensitivity, poorer soils (curve number 80): off-site discharge {EV_CN80['offsite']:.0f} m3")
chk(P_MAX >= S.STORM_5YR_24H, f"largest 24 h storm held with no discharge: {P_MAX:.0f} mm (design {S.STORM_5YR_24H:.0f} mm)")
chk(E_water <= ENERGY_ALLOWANCE, f"water-system electricity {E_water:.1f} MWh/yr <= {ENERGY_ALLOWANCE} MWh/yr reserved in the energy design")
chk(abs(sum(S.LAND.values()) - S.SITE_AREA) < 1e-6, "land areas used here sum to the 12,000 m2 site")
C.append(f"[INFO] municipal potable use {potable_y:.0f} m3/yr ({potable_y / S.GFA * 1e3:.0f} L/m2/yr); without reuse and harvesting the same building and site would draw {potable_y + nonpot:.0f} m3/yr ({1 - potable_y / (potable_y + nonpot):.0%} saved)")
C.append(f"[INFO] before redevelopment (compacted yard, curve number 92) the same storm would send about {pre_runoff:.0f} m3 off site")
C.append(f"[INFO] full recovery of storm storage takes about {recovery_days:.0f} days at {K_SUBSOIL * 1e3:.0f} mm/h; a second design storm inside that window would spill by the emergency overflow")
C.append("[UNTESTED] local 5-year 24-hour rainfall depth (90 mm assumed) and peak-rate routing")
C.append("[UNTESTED] field infiltration rates, groundwater depth and contamination limits on infiltration")
C.append("[UNTESTED] effluent quality against the local reuse standard; winter performance of the wetland; health-authority approval of reclaimed-water flushing")
C.append("[UNTESTED] daily or hourly behaviour of cistern and lagoon (monthly steps used)")

results = dict(
    demand_m3_day=dict(toilets=toilets_d, potable=potable_d, greywater=grey_d, janitorial=jan_d, wastewater_avg=ww_avg_d, wastewater_peak=ww_peak_d),
    annual_m3=A, dry_year_m3=DRY, monthly=dict(month=S.MONTHS, cistern=TR["cist"], lagoon=TR["lag"], irrigation=TR["irr"],
                                               cistern_dry=TRD["cist"], lagoon_dry=TRD["lag"]),
    storm_m3=EV, storm_max_mm=P_MAX, pre_development_runoff_m3=pre_runoff, recovery_days=recovery_days,
    treatment=dict(bod_g_m2_d=bod_load, hydraulic_cm_d=hyd_load, hrt_wetland_d=hrt_wet, hrt_septic_d=hrt_septic),
    electricity_MWh=dict(E_w, total=E_water), totals=dict(potable=potable_y, toilets=toilets_y, janitorial=jan_y, irrigation=irr_total, wastewater=ww_y))
extra = {
    "designBasis": {"given": ["all irrigation, toilet flushing and janitorial water without municipal supply", "municipal water allowed for potable uses",
                              "treat 100 % of greywater and sanitary water on site, up to 1.57 m3/day, and reuse it for toilet flushing",
                              "manage the 5-year, 24-hour storm on site", "2,260 m2 building, 1.2 ha brownfield site, steep slopes, humid continental climate"],
                    "kpi": {"non-potable municipal share": "0 % of irrigation + flushing + cleaning water, every month, average and dry year",
                            "treatment": "peak-day grey + sanitary flow <= 1.57 m3/day and all of it enters the on-site train; flushing supplied from treated water",
                            "storm": f"zero off-site discharge volume for the {S.STORM_5YR_24H:.0f} mm, 24-hour storm with cistern full and lagoon at normal pool"},
                    "assumptions": ["950 mm/yr rainfall and monthly reference ET in sitedata.py are representative, not local records",
                                    f"5-year 24-hour depth {S.STORM_5YR_24H:.0f} mm is assumed", f"{FTE} staff and {VISITORS} visitors per day, {OP_DAYS} operating days",
                                    "restored soils behave as hydrologic soil group C; subsoil exfiltration 2 mm/h",
                                    "infiltration is allowed where fill is clean or capped; otherwise cells are lined and the storm KPI must be re-checked"]},
    "capacities": {"cistern": f"{CISTERN:.0f} m3", "reclaimed tank": f"{RECLAIM_TANK:.0f} m3", "settling tank": f"{SEPTIC_VOL:.0f} m3",
                   "treatment wetland": f"{A_WET:.0f} m2, {TREAT_CAP} m3/day", "lagoon": f"{LAGOON_POOL:.0f} m3 pool + {LAGOON_LIVE:.0f} m3 storm storage",
                   "rain gardens": f"{A_RG:.0f} m2, {(RG_PONDING + RG_SOIL + RG_GRAVEL) * A_RG:.0f} m3", "paving sub-base": f"{PAVE_STORE:.0f} m3",
                   "dispersal bed": f"{disp_area:.0f} m2"},
    "schemaLimitations": ["The boundary has one period. The design-storm quantities belong to a 24-hour event, so they are carried under their own system name 'storm-event' with unit m3/event and their timing is stated here.",
                          "A twin has one 'system' value; stocks of the storm-event system sit on water-system twins and are identified by stock ID in this ledger.",
                          "Monthly traces (cistern and lagoon levels) cannot be held in the stock map; they are in results.json."],
    "dependencies": {"energy system": f"{E_water:.1f} MWh/yr electricity from the site loads panel (6 MWh/yr was reserved)",
                     "municipal": "potable supply; septage haul about every 4 years; emergency overflow to the storm sewer for storms beyond the design storm"},
    "landAllocation_m2": S.LAND,
}
graph, ledger, out, n_fail = T.write_outputs(G, HERE, extra, results, C)

# =============================================================================
# 6. FIGURES AND REPORT
# =============================================================================
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": T.GRID, "axes.labelcolor": T.INK2,
                     "xtick.color": T.INK2, "ytick.color": T.INK2, "text.color": T.INK})
def clean(ax):
    ax.yaxis.grid(True, color=T.GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)

fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.8))
for ax, key, cap, ttl in ((axs[0], "cist", CISTERN, "Cistern at month end, m3"), (axs[1], "lag", LAGOON_POOL, "Lagoon at month end, m3")):
    ax.plot(range(12), TR[key], color=T.PALETTE[0], lw=2, marker="o", ms=4, label="average year")
    ax.plot(range(12), TRD[key], color=T.PALETTE[1], lw=2, marker="s", ms=4, label="dry year (70 % rain)")
    ax.axhline(cap, color=T.INK2, lw=0.8, ls="--")
    ax.text(11, cap, "full", ha="right", va="bottom", fontsize=8, color=T.INK2)
    ax.set_ylim(0, cap * 1.15); ax.set_xticks(range(12), [m[0] for m in S.MONTHS]); ax.set_title(ttl, loc="left", fontsize=10); clean(ax)
axs[0].legend(frameon=False, loc="lower left", fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figures", "storage.png"), dpi=200); plt.close(fig)

fig, ax = plt.subplots(figsize=(7.2, 2.6))
items = [("Slope soils", EV["slope_ret"]), ("Lagoon storm storage", EV["lag_stored"]), ("Rain gardens", EV["rg_stored"] + EV["rg_inf"]),
         ("Paving sub-base", EV["pave_stored"]), ("Roof and wetland", EV["green_ret"] + EV["hard_wet"] + EV["wet_stored"]), ("Off site", EV["offsite"])]
ax.barh([i[0] for i in items][::-1], [i[1] for i in items][::-1], color=T.PALETTE[0], height=0.6)
for i, (n, v) in enumerate(items[::-1]):
    ax.text(v + 6, i, f"{v:.0f} m3", va="center", fontsize=8)
ax.set_title(f"Where the {EV['total_rain']:.0f} m3 of the {S.STORM_5YR_24H:.0f} mm design storm goes", loc="left", fontsize=10)
ax.xaxis.grid(True, color=T.GRID, lw=0.6); ax.set_axisbelow(True); ax.set_xlim(0, max(i[1] for i in items) * 1.15)
for s in ("top", "right", "bottom"): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figures", "storm.png"), dpi=200); plt.close(fig)
T.diagram(G, os.path.join(HERE, "figures", "flows-annual.png"), systems={W}, title="Annual water flows, m3/year (dashed box = outside site; in:/out: = exchange with environment)")
T.diagram(G, os.path.join(HERE, "figures", "flows-storm.png"), systems={EVS}, title=f"Design storm ({S.STORM_5YR_24H:.0f} mm in 24 h), m3 per event", size="8.5,5")

row = lambda l: [l[1:l.index("]")], l[l.index("]") + 2:]]
blocks = [
    ("h", "1. Goals, KPIs and boundary"),
    ("p", "Boundary: the 1.2 ha site inside the property line, one operating year (the first, so that plant establishment watering is included), plus a separate 24-hour design-storm event. "
          "The municipal main, the septage facility and the city storm sewer are outside the boundary."),
    ("t", [["Goal (given)", "How it is measured", "Result", "Status"],
           ["Irrigation, flushing and cleaning water without municipal supply", "municipal share of these uses, each month, average and dry year", f"0 % of {nonpot:.0f} m3/yr", "pass"],
           ["Municipal water only for potable uses", "municipal main feeds potable fixtures only", f"{potable_y:.0f} m3/yr", "pass"],
           ["Treat 100 % of grey and sanitary water on site, up to 1.57 m3/day", "peak-day flow against capacity; all drains enter the on-site train", f"{ww_peak_d:.2f} m3/day peak, {ww_avg_d:.2f} average", "pass (liquid); solids hauled every ~4 years"],
           ["Reuse treated water for flushing", "treated water / flushing demand, lowest month", f"{min(TR['reclaim_ratio']):.2f}", "pass"],
           ["Manage the 5-year, 24-hour storm on site", f"off-site discharge volume for {S.STORM_5YR_24H:.0f} mm (assumed depth)", f"{EV['offsite']:.0f} m3; holds up to {P_MAX:.0f} mm", "pass"]], [3, 3.2, 2.2, 1.6]),
    ("h", "2. Design"),
    ("p", "Three loops share the site. <b>Rain loop:</b> the roof feeds a buried cistern that supplies cleaning water and drip irrigation; its overflow goes to the lagoon. "
          "<b>Reuse loop:</b> every drain in the building runs to a settling tank, a planted treatment wetland, a sand filter and UV, then to a reclaimed-water tank that feeds the toilets. "
          "Greywater from the potable fixtures tops the loop up, so more treated water is made than the toilets need; the surplus soaks away under meadow. "
          "<b>Storm loop:</b> the steep slopes drain by swales to a lagoon at the low point; the lagoon rises 0.6 m in the design storm and spills to rain gardens, which soak the water into the ground."),
    ("t", [["Asset", "Role", "Size / operating condition"],
           ["Roof catchment", "input", f"{A_HARD:.0f} m2 PV/hard roof (90 % harvested) and {A_GREEN:.0f} m2 green roof"],
           ["Rainwater cistern", "process", f"{CISTERN:.0f} m3 buried; cleaning and irrigation; overflow to lagoon"],
           ["Potable fixtures / toilets / janitorial sinks", "process", f"low-flow; {potable_d * 1e3:.0f} / {toilets_d * 1e3:.0f} / {jan_d * 1e3:.0f} L per operating day"],
           ["Primary settling tank", "process", f"{SEPTIC_VOL:.0f} m3, two chambers"],
           ["Treatment wetland", "process", f"{A_WET:.0f} m2 subsurface flow, {WET_DEPTH} m gravel, insulated with mulch for winter"],
           ["Sand filter and UV", "process", "recirculating filter and UV lamp in the plant room"],
           ["Reclaimed water tank", "process", f"{RECLAIM_TANK:.0f} m3, purple-pipe supply to toilets"],
           ["Dispersal bed", "output", f"{disp_area:.0f} m2 planted trenches under meadow, in clean fill"],
           ["Irrigation network", "process", "drip zones for gardens and green roof; lagoon pump for first-season watering"],
           ["Restored slopes / demonstration gardens", "process / output", f"{A_SLOPES:.0f} m2 and {A_GARDEN:.0f} m2; swales on contour"],
           ["Permeable paving", "output", f"{A_PAVE:.0f} m2, {PAVE_STORE:.0f} m3 sub-base storage"],
           ["Lagoon", "process", f"{A_LAGOON:.0f} m2, {LAGOON_POOL:.0f} m3 pool, {LAGOON_LIVE:.0f} m3 storm storage, clay-lined"],
           ["Rain gardens", "output", f"{A_RG:.0f} m2, {(RG_PONDING + RG_SOIL + RG_GRAVEL) * A_RG:.0f} m3 in ponding, soil and gravel"],
           ["Municipal water main", "input, off site", "potable fixtures only"]], [2.6, 1.2, 5.6]),
    ("img", os.path.join(HERE, "figures", "flows-annual.png"), 174),
    ("h2", "Design revision made during validation"),
    ("p", f"First pass: all 1,000 woody plants were watered from the lagoon in one season. In the dry-year test the lagoon fell to {FIRST_PASS['dry_lagoon_min']:.0f} m3, below its {LAGOON_MIN:.0f} m3 minimum, and wetland evaporation left flushing {FIRST_PASS['dry_flush_short']} m3 short in one month. "
          f"Revision: woody planting is phased over two seasons (500 plants each), and a normally closed rainwater make-up valve was added from the cistern to the reclaimed tank. The dry-year lagoon minimum is now {min(TRD['lag']):.0f} m3 and flushing is fully met. "
          "The make-up valve passes no water in the average year, so it has no flow entry in the graph."),
    ("h", "3. Annual water balance"),
    ("t", [["Quantity", "m3/yr"],
           ["Rain on the whole site", f"{0.95 * S.SITE_AREA:.0f}"],
           ["Municipal potable water in", f"{potable_y:.0f}"],
           ["Roof rain harvested to cistern", f"{A['hard_cist'] + A['green_cist']:.0f}"],
           ["Cistern to cleaning / garden and green roof irrigation / overflow to lagoon", f"{A['cist_jan']:.0f} / {irr_gard + irr_green:.0f} / {A['cist_over']:.0f}"],
           ["Lagoon water for first-season establishment watering", f"{A['lag_est']:.0f}"],
           ["Wastewater to treatment (flush + grey + cleaning)", f"{ww_y:.0f}"],
           ["Treated water to toilets / surplus to dispersal bed", f"{A['reclaim_wc']:.0f} / {A['reclaim_disp']:.0f}"],
           ["Evaporation and plant use, all surfaces", f"{A['hard_evap'] + A['green_et'] + A['gard_et'] + A['slope_et'] + A['pave_evap'] + A['wet_et'] + A['lag_evap'] + A['rg_et']:.0f}"],
           ["Infiltration to ground, all surfaces", f"{A['gard_perc'] + A['slope_perc'] + A['pave_perc'] + A['rg_inf'] + A['reclaim_disp']:.0f}"],
           ["Surface discharge off site (average year)", "0"]], [7, 2]),
    ("img", os.path.join(HERE, "figures", "storage.png"), 150),
    ("h", "4. Design storm"),
    ("p", f"The storm is checked with the cistern already full and the lagoon at normal pool. Slopes and gardens shed {EV['slope_run']:.0f} m3 (SCS curve number {CN_SLOPE:.0f}); roofs add {EV['roof_to_lag']:.0f} m3. "
          f"The lagoon stores {EV['lag_stored']:.0f} m3 and passes {EV['lag_over']:.0f} m3 to the rain gardens, which pond to {EV['rg_pond_depth'] * 1e3:.0f} mm and drain in {pond_drain_h:.0f} hours. "
          f"Before redevelopment the same storm would have sent about {pre_runoff:.0f} m3 off site."),
    ("img", os.path.join(HERE, "figures", "storm.png"), 150),
    ("img", os.path.join(HERE, "figures", "flows-storm.png"), 150),
    ("h", "5. Stocks and flows recorded"),
    ("p", "All quantities below are in graph.json and ledger.json. Annual quantities use the system name water; design-storm quantities use storm-event; the electricity dependency uses energy."),
    ("t", T.stock_table(G), [2.2, 4.4, 1, 1, 0.8]),
    ("t", T.flow_table(G), [2, 2, 4, 0.9, 1]),
    ("h", "6. Validation"),
    ("h2", "Physical and mathematical balance"),
    ("p", "Water in, out and stock change were summed for every on-site asset and for the boundary, separately for the year and for the storm event; all close (checks.txt). Percolation on slopes and gardens, and rain-garden infiltration, are closure terms."),
    ("h2", "Performance evidence and models"),
    ("p", "Monthly bucket model for cistern and lagoon, run to a repeating year; SCS curve-number runoff for the storm; fixture-count demand; wetland loading compared with common subsurface-flow guidelines. No continuous rainfall simulation and no effluent-quality model were run."),
    ("h2", "Spatial, social, economic and environmental constraints"),
    ("b", ["Space: all areas come from the fixed 12,000 m2 land allocation; lagoon, rain gardens and wetland take 1,050 m2 at the low point, where steep slopes naturally deliver water.",
           "Brownfield: infiltration can mobilise contaminants. Rain gardens and the dispersal bed must sit in clean or capped fill; the lagoon and wetland are lined. If infiltration is refused, the storm goal needs lined cells with pumped reuse or a metered sewer release.",
           "Health and regulation: reclaimed water is used only for flushing (purple pipe, UV, signage); irrigation uses rainwater; approval by the health authority is assumed, not confirmed.",
           "Social: the wetland, lagoon and cistern gauge are on the visitor path as exhibits. Economic: one low-energy treatment train replaces a sewer connection upgrade; costs were not estimated."]),
    ("h2", "Check results"),
    ("t", [["Result", "Check"]] + [row(l) for l in C], [1, 9]),
    ("h", "7. Assumptions, trade-offs and unresolved items"),
    ("b", [f"The 5-year depth ({S.STORM_5YR_24H:.0f} mm) and rainfall are assumed. The system holds up to {P_MAX:.0f} mm, which covers most of the humid continental range, but the local value must replace it.",
           f"Storm storage empties slowly on tight soil: about {recovery_days:.0f} days for full recovery at 2 mm/h. A second design storm inside that window would spill. A field infiltration test decides whether more soakage area is needed.",
           f"The reuse loop makes {A['reclaim_disp']:.0f} m3/yr more treated water than the toilets use. It is soaked away here; using it for subsurface irrigation would save cistern water but needs separate approval.",
           "Establishment watering is taken from the lagoon, with woody planting phased over two seasons; it stops after establishment. The habitat design must keep this phasing.",
           "Settled sludge is hauled off site about every four years; this is the one part of sanitary treatment not completed on site.",
           "Unresolved quantities are listed in ledger.json: overflow in storms beyond the design storm, sludge haul, infiltration rate, filter backwash, storm peak flow."]),
    ("h", "8. Files and import"),
    ("p", "model.json, graph.json (Explorer import file, models embedded), ledger.json, results.json, design.py, checks.txt. Checks were run locally on the exported files; the graph was not imported into Azure Digital Twins or run through the official DTDL parser. "
          "Import with Import Graph in Explorer; query <font face='Courier'>SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'bgrc-wa-')</font>."),
]
T.build_pdf(os.path.join(HERE, "design-report.pdf"), "Water system",
            "Brownfield garden research center - 2,260 m2 building on a 1.2 ha botanical garden extension site, humid continental climate", blocks)
print("\n".join(out)); print("FAILS:", n_fail)
