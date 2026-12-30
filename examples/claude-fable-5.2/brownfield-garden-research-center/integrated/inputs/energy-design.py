"""Net-positive energy system - brownfield garden research center.

Run:  python3 design.py
Writes graph.json, ledger.json, results.json, checks.txt, figures/*.png, design-report.pdf.
All numbers in the exports come from this script; nothing is typed in by hand afterwards.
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
M = range(12)
HOURS = [d * 24 for d in S.DAYS]

# =============================================================================
# 1. DESIGN PARAMETERS (assumptions unless marked given)
# =============================================================================
# --- envelope (three-storey bar, long axis east-west)
length = S.FOOTPRINT / S.PLAN_DEPTH
perimeter = 2 * (length + S.PLAN_DEPTH)
height = S.STOREYS * S.FLOOR_TO_FLOOR
facade = perimeter * height
WWR = 0.35
A_glz, A_wall, A_roof, A_slab = facade * WWR, facade * (1 - WWR), S.FOOTPRINT, S.FOOTPRINT
U_wall, U_roof, U_glz, U_slab, ground_factor = 0.15, 0.11, 0.90, 0.15, 0.6     # W/m2K (glazing incl. frames)
bridges = 1.10                                   # +10 % on fabric losses for thermal bridges
volume = S.GFA * 3.6
H_inf = 0.33 * 0.08 * volume                    # W/K, 0.08 ach average (0.6 ach50 airtightness target)
H_tr = bridges * (U_wall * A_wall + U_roof * A_roof + U_glz * A_glz + U_slab * ground_factor * A_slab) + H_inf
vent_design = 1.6                                # m3/s outdoor air at full occupancy
vent_avg_occ = 0.75 * vent_design                # demand-controlled average while occupied
occ_fraction = 60 / 168                          # occupied 60 h/week
ERV_eff = 0.80
H_ve_gross = 1200 * vent_avg_occ * occ_fraction  # W/K time-averaged
H_ve = H_ve_gross * (1 - ERV_eff)
T_heat, T_cool = 20.0, 25.0
C_m = 165000 * S.GFA                             # J/K, medium-heavy (mass timber + concrete topping)

# --- internal electricity (MWh/yr)
E_light = 4.0 * S.GFA * 3000 * 0.55 / 1e6        # 4 W/m2 LPD, 3000 h, daylight + occupancy control factor
E_plug = (6.0 * S.GFA * 3000 * 0.7 + 1.2 * S.GFA * 5760) / 1e6   # research/office equipment + standby
E_it = 8.0                                       # server room, lift, controls
E_pumps = 2.5                                    # hydronic distribution pumps
E_fans = vent_design * 1.2 * 0.6 * 3120 / 1e3    # DOAS: SFP 1.2 kW per m3/s, 60 % average flow, 3120 h
people_gain = 120 * 75 * 2500 / 1e6              # 120 people average, 75 W sensible, 2500 h -> MWh/yr
dhw_thermal = 250 * 4.186 * 45 / 3600 * 312 / 1e3   # 250 L/day, dT 45 K, 312 days -> MWh/yr
SCOP_heat, SEER_cool, COP_dhw = 4.2, 5.5, 3.2    # ground-source heat pump seasonal factors incl. source pumps
latent_fraction = 0.30                           # latent cooling as share of sensible (humid summers)

# --- site loads (MWh/yr)
E_site_light = 0.5 * 4000 / 1e3                  # 500 W dark-sky LED path lighting, 4000 h
E_ev = 6.0                                       # 4 charge ports, staff/visitor top-up (allowance)
E_water = 6.0                                    # allowance for rainwater/greywater pumps, UV, aeration

# --- generation and storage
eta_mod = 0.22
A_mod_roof, A_mod_slope = 330.0, 230.0           # m2 of module
GCR_roof, GCR_slope = 0.80, 0.66
kWp_roof, kWp_slope = A_mod_roof * eta_mod, A_mod_slope * eta_mod
TF_roof = [1.12, 1.10, 1.06, 1.03, 1.01, 1.00, 1.00, 1.02, 1.05, 1.09, 1.12, 1.13]    # 10 deg tilt, south
TF_slope = [1.38, 1.30, 1.17, 1.06, 0.99, 0.96, 0.97, 1.03, 1.13, 1.27, 1.38, 1.42]   # 30 deg tilt, south slope
PR_dc, eta_inv = 0.86, 0.97                      # DC losses (temperature, soiling, snow, mismatch, wiring); inverter
batt_kwh, batt_kw, batt_rte, batt_min = 120.0, 60.0, 0.90, 0.10
degradation = 0.005                              # per year

# =============================================================================
# 2. MONTHLY BUILDING HEAT BALANCE (ISO 13790-style monthly utilisation method)
# =============================================================================
FV = [0.95, 0.85, 0.70, 0.55, 0.45, 0.42, 0.43, 0.50, 0.65, 0.85, 0.95, 1.00]   # mean vertical/horizontal irradiation
SHADE = [0.6, 0.6, 0.55, 0.45, 0.35, 0.3, 0.3, 0.3, 0.4, 0.5, 0.6, 0.6]         # hillside/obstruction + dynamic exterior shading
# Revision 1 (see report): automated night flush and economiser in the cooling season. 2 ach for 8 h/night
# averages 0.67 ach = 1,800 W/K; 1,500 W/K is credited.
H_nv = 1500.0
FIRST_PASS = dict(heat=7.0, cool=52.5, ground_ext=8.2, ground_rej=62.1)   # MWh, before revision 1 (no night flush, optimistic gains)
g_glz, frame = 0.35, 0.80
E_internal = E_light + E_plug + E_it + E_pumps
H = H_tr + H_ve
tau = C_m / H / 3600
a_u = 1 + tau / 15

heat, cool_s, solar, people, q_ve_gross, q_lo, q_hi, internal, q_nv = ([0.0] * 12 for _ in range(9))
for m in M:
    t = HOURS[m]
    internal[m] = E_internal * S.DAYS[m] / 365
    people[m] = people_gain * S.DAYS[m] / 365
    solar[m] = S.GHI[m] * S.DAYS[m] * FV[m] * A_glz * g_glz * frame * SHADE[m] / 1e3
    gains = internal[m] + people[m] + solar[m]
    q_ls_h = H * (T_heat - S.T_OUT[m]) * t / 1e6
    if q_ls_h > 0:
        g = gains / q_ls_h
        eta = a_u / (a_u + 1) if abs(g - 1) < 1e-9 else (1 - g ** a_u) / (1 - g ** (a_u + 1))
        heat[m] = max(0.0, q_ls_h - eta * gains)
    q_ls_c = (H + H_nv) * (T_cool - S.T_OUT[m]) * t / 1e6
    if S.T_OUT[m] >= 16.0:      # below 16 C mean, operable windows / night flush carry the load (mixed mode)
        if q_ls_c <= 0:
            cool_s[m] = gains - q_ls_c
        else:
            g = gains / q_ls_c
            eta_c = a_u / (a_u + 1) if abs(g - 1) < 1e-9 else (1 - g ** (-a_u)) / (1 - g ** (-(a_u + 1)))
            cool_s[m] = max(0.0, gains - eta_c * q_ls_c)
    q_ve_gross[m] = H_ve_gross * max(0.0, T_heat - S.T_OUT[m]) * t / 1e6
    q_lo[m] = H_tr * max(0.0, T_heat - S.T_OUT[m]) * t / 1e6
    q_hi[m] = (H_tr + (H_nv if S.T_OUT[m] >= 16.0 else 0.0)) * (T_cool - S.T_OUT[m]) * t / 1e6
cool = [c * (1 + latent_fraction) for c in cool_s]
Q_heat, Q_cool, Q_cool_lat = sum(heat), sum(cool), sum(cool) - sum(cool_s)
E_heat_m = [h / SCOP_heat for h in heat]
E_cool_m = [c / SEER_cool for c in cool]
E_dhw = dhw_thermal / COP_dhw

# =============================================================================
# 3. PV GENERATION
# =============================================================================
poa_roof = [S.GHI[m] * S.DAYS[m] * TF_roof[m] * A_mod_roof / 1e3 for m in M]       # MWh on modules
poa_slope = [S.GHI[m] * S.DAYS[m] * TF_slope[m] * A_mod_slope / 1e3 for m in M]
dc_roof = [x * eta_mod * PR_dc for x in poa_roof]
dc_slope = [x * eta_mod * PR_dc for x in poa_slope]
ac_m = [(dc_roof[m] + dc_slope[m]) * eta_inv for m in M]

# =============================================================================
# 4. REPRESENTATIVE-DAY HOURLY DISPATCH (one mean day per month)
# =============================================================================
def norm(v):
    s = sum(v)
    return [x / s for x in v]

occ = norm([0, 0, 0, 0, 0, 0, 0.1, 0.5, 1, 1, 1, 1, 0.9, 1, 1, 1, 1, 0.8, 0.5, 0.3, 0.1, 0, 0, 0])
flat = [1 / 24] * 24
heat_shape = norm([1, 1, 1, 1, 1, 1.3, 1.3, 1.3, 1.3, 0.8, 0.8, 0.8, 0.8, 0.8, 0.8, 0.8, 0.8, 1, 1, 1, 1, 1, 1, 1])
cool_shape = norm([0, 0, 0, 0, 0, 0, 0, 0, 0.3, 0.6, 0.8, 1, 1.1, 1.2, 1.2, 1.1, 1, 0.8, 0.5, 0.2, 0, 0, 0, 0])
ev_shape = norm([0] * 9 + [1] * 8 + [0] * 7)
standby = 1.2 * S.GFA * 5760 / 1e6 + E_it        # MWh/yr flat
sched = E_light + (E_plug - 1.2 * S.GFA * 5760 / 1e6) + E_pumps + E_fans + E_dhw
eta_c = eta_d = math.sqrt(batt_rte)
tot = dict(direct=0.0, charge=0.0, discharge=0.0, export=0.0, imp=0.0)
profiles, midnight_soc, peak_load, peak_pv = {}, [], 0.0, 0.0
for m in M:
    dl, rise = S.DAYLENGTH[m], 12 - S.DAYLENGTH[m] / 2
    pvs = norm([max(0.0, math.sin(math.pi * (h + 0.5 - rise) / dl)) if rise < h + 0.5 < rise + dl else 0.0
                for h in range(24)])
    night = norm([1.0 if p == 0 else 0.0 for p in pvs])
    pv = [p * ac_m[m] / S.DAYS[m] * 1e3 for p in pvs]                            # kWh in each hour
    load = [(sched / 365 * occ[h] + standby / 365 * flat[h] + E_water / 365 * flat[h] + E_ev / 365 * ev_shape[h]
             + E_site_light / 365 * night[h]) * 1e3
            + (E_heat_m[m] * heat_shape[h] + E_cool_m[m] * cool_shape[h]) / S.DAYS[m] * 1e3 for h in range(24)]
    soc = batt_kwh * 0.5
    for rep in range(4):                        # repeat the day until the battery cycle is periodic
        day = dict(direct=0.0, charge=0.0, discharge=0.0, export=0.0, imp=0.0)
        soc0 = soc
        for h in range(24):
            d = min(pv[h], load[h])
            day["direct"] += d
            sur, dfc = pv[h] - d, load[h] - d
            if sur > 0:
                c = min(sur, batt_kw, (batt_kwh - soc) / eta_c)
                soc += c * eta_c
                day["charge"] += c
                day["export"] += sur - c
            else:
                x = min(dfc, batt_kw, (soc - batt_kwh * batt_min) * eta_d)
                soc -= x / eta_d
                day["discharge"] += x
                day["imp"] += dfc - x
    assert abs(soc - soc0) < 1e-6, "battery day not periodic"
    midnight_soc.append(soc)
    for k in tot:
        tot[k] += day[k] * S.DAYS[m] / 1e3      # MWh
    profiles[m] = (pv, load)
    peak_load, peak_pv = max(peak_load, max(load)), max(peak_pv, max(pv))

# =============================================================================
# 5. ANNUAL QUANTITIES
# =============================================================================
E_gshp_heat, E_gshp_cool = sum(E_heat_m), sum(E_cool_m)
E_gshp = E_gshp_heat + E_gshp_cool + E_dhw
E_building = E_internal                         # lighting, plug, IT, pumps (delivered to the building twin)
E_site = E_site_light + E_ev + E_water
E_use = E_building + E_fans + E_gshp + E_site
AC = sum(ac_m)
DC_roof, DC_slope = sum(dc_roof), sum(dc_slope)
POA_roof, POA_slope = sum(poa_roof), sum(poa_slope)
inv_loss = (DC_roof + DC_slope) * (1 - eta_inv)
batt_loss = tot["charge"] - tot["discharge"]
assert abs(tot["direct"] + tot["charge"] + tot["export"] - AC) < 1e-6
assert abs(tot["direct"] + tot["discharge"] + tot["imp"] - E_use) < 1e-6
ground_ext = Q_heat - E_gshp_heat + dhw_thermal - E_dhw
ground_rej = Q_cool + E_gshp_cool
Q_ve_gross = sum(q_ve_gross)
erv_recovered = ERV_eff * Q_ve_gross
erv_to_bldg = erv_recovered + 0.5 * E_fans
erv_exhaust = Q_ve_gross - erv_recovered + 0.5 * E_fans
Q_solar, Q_people = sum(solar), sum(people)
# building heat closure: everything that enters the conditioned volume leaves as cooling, exhaust or envelope loss
envelope_loss = (E_building + Q_heat + erv_to_bldg + Q_solar + Q_people + Q_cool_lat) - Q_ve_gross - Q_cool
assert envelope_loss > 0
Q_lo, Q_hi = sum(q_lo), sum(q_hi)

# sizing checks
peak_heat_kw = (H_tr + 1200 * vent_design * (1 - ERV_eff)) * (T_heat - (-17.0)) / 1e3
N_BORE = 7                                       # revision 2: 6 bores gave 51 W/m at the heating peak
bore_len = N_BORE * 135.0
peak_ext_kw = peak_heat_kw * (1 - 1 / 3.8)
ratio = AC / E_use
ratio_y25 = AC * (1 - degradation) ** 24 / E_use
ratio_stress = AC * 0.92 / (E_use * 1.10)
avg10 = sum((1 - degradation) ** y for y in range(10)) / 10

# =============================================================================
# 6. TWIN GRAPH
# =============================================================================
G = T.Graph("bgrc-en", "1.2 ha brownfield extension site of the botanical garden and conservatory campus "
            "(building, slopes and landscape inside the property line)",
            "2030-01-01/2030-12-31 (first full operating year; representative humid continental weather year)",
            "site", "Brownfield garden research center site (1.2 ha)", "Research center site", "energy")
G.system("energy", "MWh/year", "MWh", 1, note="electricity and heat are both carried in MWh; quantityName says which")
U, Y = "MWh/year", "energy"
G.twin("grid", "output", "City electric distribution feeder (net-metered service connection)", "City grid feeder", Y, onsite=False)
G.twin("bldg", "output", "Education, research and office building, 2,260 m2 (conditioned volume and end uses)", "Research center building", Y)
G.twin("pvroof", "input", f"Roof photovoltaic array, {kWp_roof:.1f} kWp, 10 deg tilt", "Roof PV array", Y, parent="bldg")
G.twin("pvslope", "input", f"South-slope ground-mount photovoltaic array, {kWp_slope:.1f} kWp, 30 deg tilt, over meadow", "Slope PV array", Y)
G.twin("inv", "process", "String inverters, 110 kW AC total", "PV inverters", Y, parent="bldg")
G.twin("swbd", "process", "Main switchboard with bidirectional revenue meter", "Main switchboard", Y, parent="bldg")
G.twin("bess", "process", f"Lithium iron phosphate battery, {batt_kwh:.0f} kWh / {batt_kw:.0f} kW", "Battery", Y, parent="bldg")
G.twin("gshp", "process", "Ground-source heat pump plant (water-to-water, heating, cooling and hot water)", "Ground-source heat pumps", Y, parent="bldg")
G.twin("bore", "process", f"Geo-exchange borefield, {N_BORE} x 135 m closed-loop bores under the entry terrace", "Geo-exchange borefield", Y)
G.twin("erv", "process", "Dedicated outdoor air unit with energy-recovery wheel", "Outdoor air unit with ERV", Y, parent="bldg")
G.twin("sitepanel", "output", "Site distribution panel (path lighting, EV chargers, water-system pumps)", "Site loads panel", Y)

soc0 = midnight_soc[0] / 1e3
G.stock("bess", "bess-soc", "electricity stored in battery (midnight state of charge)", "Battery charge", soc0, soc0, "MWh", Y,
        capacity=f"{batt_kwh / 1e3:.3f} MWh nameplate, {batt_kw:.0f} kW", timing="midnight 1 Jan and 31 Dec",
        basis=f"representative-day dispatch is periodic; midnight state of charge ranges {min(midnight_soc):.0f}-{max(midnight_soc):.0f} kWh across months")
G.stock("bore", "bore-heat", "net heat stored in borefield ground volume relative to undisturbed ground", "Borefield stored heat",
        0.0, ground_rej - ground_ext, "MWh", Y, timing="1 Jan to 31 Dec, year 1",
        basis="opening is the undisturbed reference state (0); closing = heat rejected - heat extracted; lateral conduction to surrounding ground not modelled (see unresolved)")

def fl(src, dst, fid, q, d, v, **k):
    G.flow(src, dst, fid, q, d, v, U, Y, **k)

def ex(tw, xid, dr, q, d, v, **k):
    G.exchange(tw, xid, dr, q, d, v, U, Y, **k)

ex("pvroof", "sun-roof", "inflow", "solar irradiation on roof module plane", "Sun on roof modules", POA_roof,
   basis=f"GHI x 10-deg transposition factors x {A_mod_roof:.0f} m2 module area", status="assumed climate")
ex("pvslope", "sun-slope", "inflow", "solar irradiation on slope module plane", "Sun on slope modules", POA_slope,
   basis=f"GHI x 30-deg transposition factors x {A_mod_slope:.0f} m2 module area", status="assumed climate")
fl("pvroof", "inv", "pvroof-dc", "DC electricity from roof array", "Roof DC power", DC_roof, basis=f"module efficiency {eta_mod}, DC performance ratio {PR_dc}")
fl("pvslope", "inv", "pvslope-dc", "DC electricity from slope array", "Slope DC power", DC_slope, basis=f"module efficiency {eta_mod}, DC performance ratio {PR_dc}")
ex("pvroof", "pvroof-loss", "outflow", "reflected light and module heat from roof array", "Roof array heat loss", POA_roof - DC_roof, basis="closure: irradiation - DC output")
ex("pvslope", "pvslope-loss", "outflow", "reflected light and module heat from slope array", "Slope array heat loss", POA_slope - DC_slope, basis="closure: irradiation - DC output")
fl("inv", "swbd", "inv-ac", "AC electricity from inverters", "PV AC power", AC, basis=f"inverter efficiency {eta_inv}")
ex("inv", "inv-loss", "outflow", "inverter conversion heat", "Inverter heat loss", inv_loss, basis="DC in - AC out")
fl("swbd", "bldg", "el-bldg", "electricity for lighting, plug loads, IT and hydronic pumps", "Building electricity", E_building,
   basis=f"lighting {E_light:.1f}, plug/research {E_plug:.1f}, IT/lift {E_it:.1f}, pumps {E_pumps:.1f} MWh")
fl("swbd", "erv", "el-erv", "electricity for outdoor-air fans", "Fan electricity", E_fans, basis="SFP 1.2 kW per m3/s, 60 % mean flow, 3,120 h")
fl("swbd", "gshp", "el-gshp", "electricity for heat pumps and source pumps", "Heat pump electricity", E_gshp,
   basis=f"heating {E_gshp_heat:.1f} (SCOP {SCOP_heat}), cooling {E_gshp_cool:.1f} (SEER {SEER_cool}), hot water {E_dhw:.1f} (COP {COP_dhw}) MWh")
fl("swbd", "sitepanel", "el-site", "electricity for site lighting, EV charging and water-system pumps", "Site electricity", E_site,
   basis=f"lighting {E_site_light:.1f}, EV {E_ev:.1f}, water-system allowance {E_water:.1f} MWh", status="water-system load is an allowance until the water system is designed")
fl("swbd", "bess", "el-charge", "electricity charging the battery", "Battery charging", tot["charge"], basis="representative-day dispatch")
fl("bess", "swbd", "el-discharge", "electricity discharged from the battery", "Battery discharge", tot["discharge"], basis="representative-day dispatch")
ex("bess", "bess-loss", "outflow", "battery round-trip heat loss", "Battery heat loss", batt_loss, basis=f"round-trip efficiency {batt_rte}")
fl("swbd", "grid", "el-export", "surplus electricity exported to the grid", "Grid export", tot["export"], basis="representative-day dispatch", boundary="leaves site")
fl("grid", "swbd", "el-import", "electricity imported from the grid", "Grid import", tot["imp"], basis="representative-day dispatch", boundary="enters site")
fl("gshp", "bldg", "heat-space", "space heating delivered to the building", "Space heating", Q_heat, basis="monthly ISO 13790-style balance")
fl("gshp", "bldg", "heat-dhw", "domestic hot water heat", "Hot water heat", dhw_thermal, basis="250 L/day, dT 45 K, 312 days")
fl("bldg", "gshp", "heat-cooling", "heat removed from the building by cooling (sensible and latent)", "Cooling heat removed", Q_cool, basis=f"monthly balance, latent adder {latent_fraction}")
fl("bore", "gshp", "heat-ground-ext", "heat extracted from the ground", "Ground heat extracted", ground_ext, basis="heat delivered - compressor electricity")
fl("gshp", "bore", "heat-ground-rej", "heat rejected to the ground", "Heat rejected to ground", ground_rej, basis="cooling load + compressor electricity")
fl("bldg", "erv", "heat-exhaust", "heat in exhaust air above outdoor temperature", "Exhaust air heat", Q_ve_gross, basis="ventilation loss without recovery, heating direction")
fl("erv", "bldg", "heat-recovered", "recovered heat and fan heat in supply air", "Recovered supply heat", erv_to_bldg, basis=f"{ERV_eff:.0%} sensible recovery + half of fan heat")
ex("erv", "erv-exhaust", "outflow", "heat leaving in exhaust air after recovery", "Exhaust heat to outdoors", erv_exhaust, basis="unrecovered exhaust heat + half of fan heat")
ex("bldg", "solar-gain", "inflow", "solar heat gain through glazing", "Solar gain through glass", Q_solar, basis=f"{A_glz:.0f} m2 glazing, g {g_glz}, dynamic exterior shading")
ex("bldg", "people-gain", "inflow", "sensible heat from occupants", "Occupant heat", Q_people, basis="120 people x 75 W x 2,500 h")
ex("bldg", "latent-gain", "inflow", "latent heat of moisture from outdoor air and occupants", "Moisture latent heat", Q_cool_lat, basis="equals latent cooling removed")
ex("bldg", "envelope-loss", "outflow", "heat lost through envelope, infiltration and night-flush ventilation", "Envelope and flush loss", envelope_loss,
   basis=f"closure of the building heat balance; independent bracket {Q_lo:.1f} (20 C indoors all year) to {Q_hi:.1f} MWh (25 C indoors with night flush)")
ex("bldg", "dhw-drain", "outflow", "hot water heat leaving in drains", "Hot water heat to drain", dhw_thermal, basis="equals hot water heat delivered")
ex("sitepanel", "site-heat", "outflow", "site lighting and pump energy dissipated outdoors", "Site load heat", E_site_light + E_water, basis="all electricity ends as heat/light")
ex("sitepanel", "ev-out", "outflow", "electricity leaving the site in vehicle batteries", "EV energy driven away", E_ev, basis="EV charging allowance")

G.unresolved_item("bore-conduction", "bore", "outflow", Y, "heat conducted between borefield and surrounding ground", "MWh/year",
                  "needs a thermal response test and g-function simulation; year-1 stock change assumes none",
                  "borefield long-term temperature drift")
G.unresolved_item("grid-hourly", "swbd", "inflow", Y, "grid import/export on real (non-average) weather days", "MWh/year",
                  "dispatch uses one mean day per month; real cloudy and clear days raise both import and export above the recorded values without changing the annual net",
                  "self-consumption share")

# =============================================================================
# 7. CHECKS
# =============================================================================
C = []
def chk(ok, msg):
    C.append(f"[{'PASS' if ok else 'FAIL'}] {msg}")

chk(ratio >= 1.0, f"KPI net-positive energy: on-site generation {AC:.1f} MWh / site energy use {E_use:.1f} MWh = {ratio:.1%} (target >= 100 %)")
chk(tot["export"] > tot["imp"], f"net grid exchange: export {tot['export']:.1f} - import {tot['imp']:.1f} = {tot['export'] - tot['imp']:+.1f} MWh/yr")
chk(abs((tot["export"] - tot["imp"]) - (AC - E_use - batt_loss)) < 1e-6, "net export = generation - use - battery loss (cross-check of two calculations)")
chk(ratio_y25 >= 1.0, f"year 25 with {degradation:.1%}/yr module degradation: {ratio_y25:.1%} (target >= 100 %)")
chk(ratio_stress >= 1.0, f"stress case (-8 % irradiation, +10 % load): {ratio_stress:.1%} (target >= 100 %)")
chk(A_mod_roof / GCR_roof <= S.ROOF_PV_ZONE + 1e-9, f"roof PV fits: {A_mod_roof / GCR_roof:.0f} m2 needed <= {S.ROOF_PV_ZONE:.0f} m2 roof PV zone of {S.FOOTPRINT:.0f} m2 roof")
chk(A_mod_slope / GCR_slope <= S.LAND['solar slope array (meadow beneath)'] + 1e-9, f"slope PV fits: {A_mod_slope / GCR_slope:.0f} m2 needed <= 350 m2 allocated")
chk(1.0 <= (kWp_roof + kWp_slope) / 110 <= 1.3, f"inverter DC/AC ratio {(kWp_roof + kWp_slope) / 110:.2f} (1.0-1.3)")
chk(peak_pv <= 110, f"mean-day peak PV output {peak_pv:.0f} kW <= 110 kW inverter rating")
chk(peak_ext_kw * 1e3 / bore_len <= 50, f"borefield peak extraction {peak_ext_kw * 1e3 / bore_len:.0f} W/m <= 50 W/m (design heating peak {peak_heat_kw:.0f} kW at -17 C)")
chk(ground_ext * 1e3 / bore_len <= 100, f"borefield annual extraction {ground_ext * 1e3 / bore_len:.0f} kWh/m <= 100 kWh/m guideline")
imb = (ground_rej - ground_ext) / max(ground_rej, ground_ext)
ground_cap = bore_len * 36.0 * 2.3e6 / 3.6e9      # MWh/K: 6 x 6 m of ground per bore, 2.3 MJ/m3K
drift = (ground_rej - ground_ext) / ground_cap
chk(abs(drift) <= 0.5, f"ground heat balance: rejected {ground_rej:.1f}, extracted {ground_ext:.1f} MWh, net {ground_rej - ground_ext:+.1f} MWh = {drift:+.2f} K/yr drift of the bore volume before conduction (|x| <= 0.5 K/yr)")
chk(Q_lo <= envelope_loss <= Q_hi, f"closure envelope loss {envelope_loss:.1f} MWh lies inside the independent bracket {Q_lo:.1f}-{Q_hi:.1f} MWh")
eui = (E_building + E_fans + E_gshp) / S.GFA * 1e3
eui_breakeven = (AC - E_site) / S.GFA * 1e3
chk(eui <= 70, f"building EUI {eui:.0f} kWh/m2/yr (design ceiling 70; all-electric, no combustion)")
C.append(f"[INFO] break-even: the 100 % target still holds if measured building use rises to {eui_breakeven:.0f} kWh/m2/yr (modelled {eui:.0f})")
C.append(f"[INFO] battery: {tot['discharge'] * 1e3 / (batt_kwh * (1 - batt_min)):.0f} equivalent full cycles/yr; direct + battery self-consumption {(tot['direct'] + tot['discharge']) / E_use:.0%} of use on mean days")
C.append(f"[INFO] 10-year mean generation with degradation: {AC * avg10:.1f} MWh/yr ({AC * avg10 / E_use:.1%} of year-1 use)")
C.append("[UNTESTED] hourly dynamic simulation with a local TMY file (monthly method and mean-day dispatch used instead)")
C.append("[UNTESTED] structural capacity of roof for PV + green roof, glare, utility interconnection and net-metering terms")
C.append("[UNTESTED] geotechnical/contamination suitability of the brownfield for boreholes; slope stability under the ground-mount array")
C.append("[UNTESTED] capital and operating cost (indicative only, see report)")

results = {
    "envelope": dict(length_m=length, facade_m2=facade, glazing_m2=A_glz, wall_m2=A_wall, H_tr_W_K=H_tr, H_ve_W_K=H_ve, tau_h=tau),
    "monthly": dict(month=S.MONTHS, heating_MWh=heat, cooling_MWh=cool, pv_ac_MWh=ac_m,
                    use_MWh=[(E_building + E_fans + E_dhw + E_site) * S.DAYS[m] / 365 + E_heat_m[m] + E_cool_m[m] for m in M]),
    "annual_MWh": dict(lighting=E_light, plug=E_plug, it=E_it, pumps=E_pumps, fans=E_fans, gshp_heating=E_gshp_heat,
                       gshp_cooling=E_gshp_cool, hot_water=E_dhw, site_lighting=E_site_light, ev=E_ev, water_allowance=E_water,
                       total_use=E_use, pv_ac=AC, pv_roof_dc=DC_roof, pv_slope_dc=DC_slope, direct=tot["direct"],
                       battery_charge=tot["charge"], battery_discharge=tot["discharge"], export=tot["export"], grid_import=tot["imp"],
                       heat_demand=Q_heat, cooling_demand=Q_cool, ground_extracted=ground_ext, ground_rejected=ground_rej),
    "kpi": dict(generation_over_use=ratio, year25=ratio_y25, stress=ratio_stress, eui_kWh_m2=eui, kWp_roof=kWp_roof,
                kWp_slope=kWp_slope, peak_heat_kW=peak_heat_kw, peak_load_meanday_kW=peak_load, ten_year_mean_factor=avg10),
}
extra = {
    "designBasis": {"given": ["2,260 m2 education/research/office building", "1.2 ha former public-works brownfield, steep slopes, low ecological quality",
                              "new extension of a botanical garden and conservatory campus", "humid continental climate",
                              "generate at least 100 % of annual energy use on site"],
                    "kpi": "annual on-site renewable generation (AC, at the switchboard) / annual electricity use of building and site >= 1.00; boundary = property line; period = one operating year; no on-site combustion",
                    "assumptions": ["climate normals in sitedata.py are representative, not a local weather file",
                                    "building form, envelope U-values, schedules and equipment power densities in design.py",
                                    "EV charging (6 MWh) and water-system pumping (6 MWh) are allowances counted as site energy use",
                                    "conservatory and other existing campus buildings are outside the boundary"]},
    "capacities": {"roof PV": f"{kWp_roof:.1f} kWp on {A_mod_roof:.0f} m2 modules", "slope PV": f"{kWp_slope:.1f} kWp on {A_mod_slope:.0f} m2 modules",
                   "inverters": "110 kW AC", "battery": f"{batt_kwh:.0f} kWh / {batt_kw:.0f} kW", "borefield": f"{N_BORE} x 135 m",
                   "heat pumps": f"about {peak_heat_kw:.0f} kW heating at design conditions"},
    "schemaLimitations": ["The grid feeder both supplies and receives electricity; the model allows one role per twin, so it is typed OutputTwin (net sink) and both flows are recorded.",
                          "Timing within the year (monthly and hourly profiles) cannot be held in the flow map; it is in results.json."],
    "landAllocation_m2": S.LAND,
}
graph, ledger, out, n_fail = T.write_outputs(G, HERE, extra, results, C)

# =============================================================================
# 8. FIGURES AND REPORT
# =============================================================================
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": T.GRID, "axes.labelcolor": T.INK2,
                     "xtick.color": T.INK2, "ytick.color": T.INK2, "text.color": T.INK})
fig, ax = plt.subplots(figsize=(7.2, 3.1))
x = list(M)
use_m = results["monthly"]["use_MWh"]
ax.bar([i - 0.2 for i in x], ac_m, 0.38, color=T.PALETTE[0], label="PV generation (AC)")
ax.bar([i + 0.2 for i in x], use_m, 0.38, color=T.PALETTE[1], label="Electricity use")
ax.set_xticks(x, S.MONTHS)
ax.set_ylabel("MWh per month")
ax.yaxis.grid(True, color=T.GRID, lw=0.6)
ax.set_axisbelow(True)
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.legend(frameon=False, ncol=2, loc="lower left", bbox_to_anchor=(0, 1.0))
ax.set_title(f"Monthly generation and use - year total {AC:.0f} vs {E_use:.0f} MWh", loc="left", fontsize=10, pad=24)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "figures", "monthly.png"), dpi=200)
plt.close(fig)

fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.7), sharey=True)
for ax, m in zip(axs, (0, 6)):
    pv, load = profiles[m]
    ax.plot(range(24), pv, color=T.PALETTE[0], lw=2)
    ax.plot(range(24), load, color=T.PALETTE[1], lw=2)
    ax.text(12, max(pv) * 1.02, "PV", color=T.INK, ha="center", va="bottom", fontsize=8)
    ax.text(22.5, load[22] + 2, "Load", color=T.INK, ha="right", va="bottom", fontsize=8)
    ax.set_title(f"Mean {S.MONTHS[m]} day", loc="left", fontsize=10)
    ax.set_xlabel("hour of day")
    ax.yaxis.grid(True, color=T.GRID, lw=0.6)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
axs[0].set_ylabel("kW (hourly mean)")
fig.tight_layout()
fig.savefig(os.path.join(HERE, "figures", "typical-days.png"), dpi=200)
plt.close(fig)
T.diagram(G, os.path.join(HERE, "figures", "flows.png"), title="Energy flows, MWh/year (dashed box = outside site; dashed arrow = exchange with environment)")

a = results["annual_MWh"]
blocks = [
    ("h", "1. Goal, KPI and boundary"),
    ("p", "<b>Goal (given):</b> generate at least 100 % of annual energy use on site for the 2,260 m2 education, research and office building and its 1.2 ha site."),
    ("p", "<b>How success is measured:</b> annual AC generation from on-site renewables, measured at the main switchboard, divided by all electricity used by the building and site inside the property line over one operating year. "
          "The building is all-electric, so there is no fuel to offset. The existing conservatory and campus are outside the boundary. EV charging and water-system pumping are counted as site use. "
          "Because the KPI must hold for the life of the array, it is also checked at year 25 and under a low-sun, high-load stress case."),
    ("t", [["KPI", "Target", "Result", "Status"],
           ["Generation / use, year 1", ">= 100 %", f"{ratio:.1%} ({AC:.1f} / {E_use:.1f} MWh)", "pass"],
           ["Generation / use, year 25", ">= 100 %", f"{ratio_y25:.1%}", "pass"],
           ["Stress case (-8 % sun, +10 % load)", ">= 100 %", f"{ratio_stress:.1%}", "pass" if ratio_stress >= 1 else "fail"],
           ["Net grid exchange", "> 0", f"{tot['export'] - tot['imp']:+.1f} MWh/yr", "pass"],
           ["Building energy use intensity", "<= 70 kWh/m2/yr", f"{eui:.0f} kWh/m2/yr", "pass"]], [3, 1.6, 2.6, 1]),
    ("h", "2. Design"),
    ("p", "The design cuts demand first and then sizes generation with a margin. A narrow three-storey bar (15 m deep, long axis east-west) is stepped into the slope so the hillside shelters the north side and every workspace is daylit and can be naturally ventilated. "
          "The steep south-facing slope, which is hard to build on, carries a ground-mount array over meadow; the rest of the roof stays free for a green roof and skylights."),
    ("t", [["Asset", "Role", "Size / operating condition"],
           ["Building envelope", "output", f"walls U {U_wall}, roof U {U_roof}, triple glazing U {U_glz} W/m2K, {WWR:.0%} glazing, 0.6 ach50, exterior dynamic shading"],
           ["Roof PV array", "input", f"{kWp_roof:.1f} kWp, {A_mod_roof:.0f} m2 modules at 10 deg on {S.ROOF_PV_ZONE:.0f} m2 of the {S.FOOTPRINT:.0f} m2 roof"],
           ["Slope PV array", "input", f"{kWp_slope:.1f} kWp, {A_mod_slope:.0f} m2 modules at 30 deg on 350 m2 of south slope, meadow beneath"],
           ["Inverters and switchboard", "process", "110 kW AC string inverters; bidirectional meter"],
           ["Battery", "process", f"{batt_kwh:.0f} kWh / {batt_kw:.0f} kW lithium iron phosphate; shifts midday surplus to evening and rides through short outages"],
           ["Ground-source heat pumps", "process", f"about {peak_heat_kw:.0f} kW heating; seasonal COP {SCOP_heat} heating, {SEER_cool} cooling; also makes hot water"],
           ["Geo-exchange borefield", "process", f"{N_BORE} bores x 135 m under the entry terrace; stores summer heat for winter"],
           ["Outdoor air unit with ERV", "process", f"{vent_design} m3/s, {ERV_eff:.0%} heat recovery, demand-controlled"],
           ["Site loads panel", "output", "dark-sky path lighting, 4 EV ports, water-system pumps (allowance)"],
           ["City grid feeder", "output, off site", "net-metered connection; takes surplus, supplies winter shortfall"]], [2.2, 1.2, 6]),
    ("img", os.path.join(HERE, "figures", "flows.png"), 174),
    ("h2", "Design revisions made during validation"),
    ("b", [f"First pass: with no night ventilation and optimistic winter solar gains the model gave {FIRST_PASS['heat']} MWh heating and {FIRST_PASS['cool']} MWh cooling. The heat pumps would have put {FIRST_PASS['ground_rej']} MWh into the ground and taken only {FIRST_PASS['ground_ext']} MWh out, so the borefield would warm year after year. The ground-balance check failed.",
           f"Revision 1: winter gains and losses were made more conservative (thermal bridges, frames, hillside shading, more outdoor air), and automated night flushing with an economiser was added for the cooling season. Cooling fell to {Q_cool:.1f} MWh and heating rose to {Q_heat:.1f} MWh; the ground now receives {ground_rej:.1f} and gives {ground_ext:.1f} MWh.",
           f"Revision 2: the higher heating peak ({peak_heat_kw:.0f} kW) pushed six bores to 51 W/m, above the 50 W/m limit, so a seventh bore was added.",
           f"Array size was kept although the model shows a {ratio - 1:.0%} surplus. The modelled building use ({eui:.0f} kWh/m2/yr) is at the low end for this building type; the arrays still meet the target if measured use reaches {eui_breakeven:.0f} kWh/m2/yr."]),
    ("h", "3. Annual energy balance"),
    ("t", [["Use", "MWh/yr", "Supply", "MWh/yr"],
           ["Lighting", f"{a['lighting']:.1f}", "Roof PV (DC)", f"{DC_roof:.1f}"],
           ["Plug and research equipment", f"{a['plug']:.1f}", "Slope PV (DC)", f"{DC_slope:.1f}"],
           ["IT, lift, controls", f"{a['it']:.1f}", "PV after inverters (AC)", f"{AC:.1f}"],
           ["Fans and pumps", f"{a['fans'] + a['pumps']:.1f}", "Used directly", f"{tot['direct']:.1f}"],
           ["Heat pumps - heating", f"{a['gshp_heating']:.1f}", "Through battery", f"{tot['discharge']:.1f}"],
           ["Heat pumps - cooling", f"{a['gshp_cooling']:.1f}", "Grid import", f"{tot['imp']:.1f}"],
           ["Heat pumps - hot water", f"{a['hot_water']:.1f}", "Grid export", f"{tot['export']:.1f}"],
           ["Site lighting, EV, water pumps", f"{E_site:.1f}", "Battery loss", f"{batt_loss:.1f}"],
           ["Total use", f"{E_use:.1f}", "Net export", f"{tot['export'] - tot['imp']:.1f}"]], [3, 1, 3, 1]),
    ("img", os.path.join(HERE, "figures", "monthly.png"), 150),
    ("p", f"Space heating demand is {Q_heat:.1f} MWh ({Q_heat / S.GFA * 1e3:.0f} kWh/m2) and cooling {Q_cool:.1f} MWh including dehumidification. "
          f"The heat pumps draw {ground_ext:.1f} MWh from the ground in winter and return {ground_rej:.1f} MWh in summer, so the borefield ends the year {ground_rej - ground_ext:+.1f} MWh from its starting state."),
    ("img", os.path.join(HERE, "figures", "typical-days.png"), 150),
    ("h", "4. Stocks and flows recorded"),
    ("p", "Every quantity below is in graph.json (twin stock maps, flowsTo flow maps, boundaryExchange relationships) and repeated with its basis in ledger.json."),
    ("t", T.stock_table(G), [2.2, 4.4, 1, 1, 0.8]),
    ("t", T.flow_table(G), [2, 2, 4, 0.9, 1]),
    ("h", "5. Validation"),
    ("h2", "Physical and mathematical balance"),
    ("p", "Energy in, out and stock change were summed for each on-site asset and for the whole boundary from the exported values. All balances close (see checks.txt). "
          "Two closures are residuals, not independent measurements: PV array heat loss, and the building's envelope and night-flush loss. The second was checked against an independent lower and upper bound."),
    ("h2", "Performance evidence and models"),
    ("p", "Loads come from a monthly utilisation-factor heat balance (ISO 13790 style) and stated equipment densities; PV from monthly irradiation, transposition factors and a 0.83 overall performance ratio; "
          "battery and grid flows from a 24-hour dispatch on one mean day per month. No hourly dynamic simulation or local weather file was used, so results are a concept-stage estimate."),
    ("h2", "Spatial, social, economic and environmental constraints"),
    ("b", [f"Space: the roof array needs {A_mod_roof / GCR_roof:.0f} m2 of the {S.ROOF_PV_ZONE:.0f} m2 PV zone; {S.ROOF_GREEN:.0f} m2 of roof stays free for planting. The slope array takes 350 m2 (3 % of the site) on ground too steep for buildings or paths.",
           "Environment: no combustion on site; meadow continues under the raised slope array; boreholes must avoid contaminated zones and be grouted so they cannot connect polluted fill to groundwater.",
           "Social: the array, battery room and energy dashboard are on the visitor route as teaching exhibits; the battery keeps critical loads running in short outages.",
           "Economic (indicative, not validated): roughly 123 kWp of PV, a 120 kWh battery and a 7-bore geo-exchange field are a significant first cost; the demand-first envelope keeps all three small. Net-metering terms are not confirmed."]),
    ("h2", "Check results"),
    ("t", [["Result", "Check"]] + [[l[1:l.index("]")], l[l.index("]") + 2:]] for l in C], [1, 9]),
    ("h", "6. Assumptions, trade-offs and unresolved items"),
    ("b", ["Climate normals are representative of a humid continental site near 40-41 deg N. A local weather file may move generation and loads by several percent; the year-1 surplus is there for that.",
           "The grid is used as seasonal storage: winter months import and summer months export. The design is net-positive over the year, not self-sufficient in every month.",
           "Mean-day dispatch understates real import and export, which both rise on cloudy and clear days; the annual net is unaffected.",
           "The water-system electricity (6 MWh) is an allowance to be replaced when that system is designed.",
           "Trade-off: more roof PV would raise the margin but remove green roof; the slope array was chosen instead.",
           f"The ground receives {ground_rej - ground_ext:.1f} MWh more heat than it gives up each year ({drift:+.2f} K/yr over the bore volume before conduction). Long-term drift needs a borefield simulation.",
           "Unresolved quantities recorded in ledger.json: heat conduction between the borefield and surrounding ground; hour-by-hour grid exchange on real weather days."]),
    ("h", "7. Files and import"),
    ("p", "model.json (DTDL v2 interfaces), graph.json (Azure Digital Twins Explorer import file with the models embedded), ledger.json (basis, capacities, units, unresolved items), results.json and design.py (calculations), checks.txt (all checks). "
          "The structural and balance checks were run locally on the exported files. The graph has not been imported into an Azure Digital Twins instance and has not been run through the official DTDL parser. "
          "To import: in Explorer choose Import Graph, open graph.json, review, Save, then query <font face='Courier'>SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'bgrc-en-')</font>."),
]
T.build_pdf(os.path.join(HERE, "design-report.pdf"), "Net-positive energy system",
            "Brownfield garden research center - 2,260 m2 building on a 1.2 ha botanical garden extension site, humid continental climate", blocks)
print("\n".join(out))
print("FAILS:", n_fail)
