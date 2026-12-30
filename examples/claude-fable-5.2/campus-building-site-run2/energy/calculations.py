"""Energy system - campus building (3,400 m2 GFA) on a 0.5 ha site, humid subtropical climate.

Run:  python3 calculations.py   (writes graph.json, ledger.json, calculations.json, figures, design-report.pdf)
All inputs are labelled assumptions unless stated; nothing here is a measured or simulated-by-weather-file value.
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from emm_tools import Design, build_report

HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)

# ------------------------------------------------------------------ assumptions
A = dict(
    gfa_m2=3400.0, site_m2=5000.0, storeys=3, footprint_m2=1150.0,
    ghi_kwh_m2=1500.0,          # annual global horizontal irradiation, representative humid subtropical (Cfa) site
    ghi_range="1,300-1,700 kWh/m2/yr across Cfa cities; sensitivity run at -10 %",
    module_eff=0.22, perf_ratio=0.82,   # PR includes inverter, wiring, soiling, temperature (hot-humid) losses
    poa_roof=0.97,              # plane-of-array factor, east-west 10 deg dense layout
    poa_canopy=1.05,            # south-facing 10 deg canopy
    roof_usable_frac=0.75, roof_modules_m2=700.0, canopy_plan_m2=400.0, canopy_modules_m2=300.0,
    degradation_per_yr=0.0045, service_life_yr=25,
    # annual end uses, MWh/yr (all-electric building)
    lighting=24.0, plug_it=56.0, fans_pumps=22.0, lifts_misc=8.0,
    cooling_th=180.0, cooling_scop=4.4, heating_th=40.0, heating_scop=3.3, dhw_th=24.0, dhw_cop=3.0,
    site_lighting=3.5, ev_charging=18.0, distribution_loss_frac=0.015,
    batt_capacity_mwh=0.200, batt_usable_frac=0.90, batt_power_mw=0.100, eta_c=0.95, eta_d=0.95,
    occ_days=[19, 20, 22, 21, 21, 13, 9, 13, 22, 22, 21, 17],            # occupied days per month (220/yr)
    ghi_month_share=[5.5, 6.3, 8.2, 9.6, 10.6, 10.6, 11.0, 10.2, 8.6, 7.6, 6.0, 5.8],  # % of annual GHI, ~30 deg N
    cool_w=[0, 0, 1, 3, 8, 14, 17, 16, 10, 4, 1, 0], heat_w=[28, 22, 12, 3, 0, 0, 0, 0, 0, 3, 10, 22],
    target_ratio=1.05,
)
MD = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
MN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# ------------------------------------------------------------------ annual quantities
cool_e = A["cooling_th"] / A["cooling_scop"]
heat_e = A["heating_th"] / A["heating_scop"]
dhw_e = A["dhw_th"] / A["dhw_cop"]
direct_e = A["lighting"] + A["plug_it"] + A["fans_pumps"] + A["lifts_misc"]
bldg_e = direct_e + cool_e + heat_e + dhw_e
eui = bldg_e * 1000 / A["gfa_m2"]
sol_roof = A["ghi_kwh_m2"] * A["poa_roof"] * A["roof_modules_m2"] / 1000      # MWh incident on modules
sol_can = A["ghi_kwh_m2"] * A["poa_canopy"] * A["canopy_modules_m2"] / 1000
pv_roof = sol_roof * A["module_eff"] * A["perf_ratio"]
pv_can = sol_can * A["module_eff"] * A["perf_ratio"]
pv = pv_roof + pv_can
kwp_roof = A["roof_modules_m2"] * A["module_eff"]
kwp_can = A["canopy_modules_m2"] * A["module_eff"]

# ------------------------------------------------------------------ synthetic hourly simulation (8,760 h)
H = 8760
month = np.repeat(np.arange(12), np.array(MD) * 24)
day = np.arange(H) // 24
hr = np.arange(H) % 24
wk = (day % 7) < 5
doy = day + 1
daylen = 12 + 2.0 * np.cos(2 * np.pi * (doy - 172) / 365)
x = (hr + 0.5 - (12 - daylen / 2)) / daylen
sun = np.where((x > 0) & (x < 1), np.sin(np.pi * np.clip(x, 0, 1)), 0.0)


def shape(base, mweights=None):
    """Normalise an hourly weight vector; optionally impose monthly totals proportional to mweights."""
    s = base.astype(float).copy()
    if mweights is not None:
        for m in range(12):
            tot = s[month == m].sum()
            s[month == m] *= (mweights[m] / tot) if tot > 0 else 0
    return s / s.sum()


occf = np.array(A["occ_days"]) / np.array([np.sum(wk[(month == m) & (hr == 0)]) for m in range(12)])
occ = np.where(wk & (hr >= 7) & (hr < 21), 1.0, 0.0) * occf[month]
gen = pv * shape(sun, A["ghi_month_share"])
load = (direct_e * (0.30 * shape(np.ones(H)) + 0.70 * shape(occ))
        + cool_e * shape(np.where((hr >= 8) & (hr < 20), np.where(wk, 1.0, 0.3), 0.0), A["cool_w"])
        + heat_e * shape(np.where((hr >= 5) & (hr < 19), np.where(wk, 1.0, 0.4), 0.05), A["heat_w"])
        + dhw_e * shape(occ)
        + A["ev_charging"] * shape(np.where(wk & (hr >= 8) & (hr < 17), 1.0, 0.0))
        + A["site_lighting"] * shape(np.where(sun == 0, 1.0, 0.0)))
end_use = bldg_e + A["ev_charging"] + A["site_lighting"]
dist_loss = A["distribution_loss_frac"] * end_use
load = load * (1 + A["distribution_loss_frac"])

cap = A["batt_capacity_mwh"] * A["batt_usable_frac"]
soc0 = soc = 0.5 * cap
P = A["batt_power_mw"]
imp = exp = chg = dis = direct = 0.0
imp_m, exp_m = np.zeros(12), np.zeros(12)
for h in range(H):
    g, l = gen[h], load[h]
    d0 = min(g, l)
    direct += d0
    if g > l:
        c = min(g - l, P, (cap - soc) / A["eta_c"])
        soc += c * A["eta_c"]
        chg += c
        e = g - l - c
        exp += e
        exp_m[month[h]] += e
    else:
        d = min(l - g, P, soc * A["eta_d"])
        soc -= d / A["eta_d"]
        dis += d
        i = l - g - d
        imp += i
        imp_m[month[h]] += i
batt_loss = chg - dis - (soc - soc0)
site_use = pv + imp - exp            # all electricity consumed on site incl. distribution and battery losses
ratio = pv / site_use
deg25 = (1 - A["degradation_per_yr"]) ** A["service_life_yr"]
ratio25 = pv * deg25 / site_use
ratio_low = pv * 0.9 / site_use
ratio_low25 = pv * 0.9 * deg25 / site_use
self_suff = (direct + dis) / (site_use - batt_loss)
self_cons = (direct + chg) / pv
crit_kw = 12.0   # emergency lighting, comms/IT core, refrigeration, one lift on standby (assumption)
autonomy_h = cap * A["eta_d"] * 1000 / crit_kw
# thermal closure terms for the building zone
env_loss = A["heating_th"] + A["dhw_th"] + 0.30 * direct_e      # assumed: heating + DHW heat + 30 % of internal gains
gains = A["cooling_th"] + env_loss - direct_e - A["heating_th"] - A["dhw_th"]  # closure (not simulated)

gen_m = np.array([gen[month == m].sum() for m in range(12)])
load_m = np.array([load[month == m].sum() for m in range(12)])

# ------------------------------------------------------------------ twins, stocks, flows
U = "MWh/year"
D = Design("cbs2e", "Campus building site (run 2) - energy system",
           "0.5 ha (5,000 m2) campus site with one 3-storey, 3,400 m2 GFA building; humid subtropical (Cfa) climate; "
           "analysis boundary = site property line",
           "One typical operating year (year 1 of operation), 8,760 h",
           {"energy": {"flowUnit": U, "stockUnit": "MWh", "flowToStockFactor": 1.0}})
D.site("site", "Campus building site, 0.5 ha", "Campus site", "energy")
D.twin("bldg", "output", "Campus building, 3 storeys, 3,400 m2 GFA (conditioned zones, lighting, plug loads, fans)",
       "Campus building", "energy")
D.twin("pvroof", "input", f"Roof photovoltaic array, {A['roof_modules_m2']:.0f} m2 modules, {kwp_roof:.0f} kWp, east-west 10 deg, with string inverters",
       "Roof PV array", "energy", parent="bldg")
D.twin("pvcan", "input", f"Parking and bike-court PV canopy, {A['canopy_modules_m2']:.0f} m2 modules, {kwp_can:.0f} kWp, with string inverter",
       "PV canopy", "energy")
D.twin("msb", "process", "Main low-voltage switchboard with energy management system and revenue meter", "Main switchboard", "energy", parent="bldg")
D.twin("batt", "process", "Lithium iron phosphate battery, 200 kWh / 100 kW, outdoor enclosure", "Battery", "energy")
D.twin("hp", "process", "Rooftop air-source heat pump plant (heat-recovery VRF with dedicated outdoor-air unit and energy recovery)",
       "Air-source heat pump plant", "energy", parent="bldg")
D.twin("dhw", "process", "Heat pump water heater with 600 L storage tank", "Heat pump water heater", "energy", parent="bldg")
D.twin("evc", "output", "Electric vehicle and e-bike charging bays (8 ports, 7 kW) under the PV canopy", "EV charging bays", "energy")
D.twin("slight", "output", "Exterior LED site lighting, dark-sky compliant", "Site lighting", "energy")
D.twin("grid", "output", "Utility distribution grid (net-metered interconnection)", "Utility grid", "energy", onsite=False,
       note="Off-site. Receives net export; supplies import when PV and battery cannot cover load.")

D.stock("batt", "batt-energy", "Electrical energy stored in battery", "Battery charge", soc0, soc, "MWh", "energy",
        "Hourly simulation; starts at 50 % of usable capacity.", capacity="0.200 MWh nameplate, 0.180 MWh usable, 0.100 MW")
tank = 0.6 * 4.186 * 40 / 3600  # 600 L, 40 K above mains -> MWh
D.stock("dhw", "dhw-heat", "Heat stored in hot-water tank above mains temperature", "Hot-water tank heat", tank, tank, "MWh", "energy",
        "600 L x 4.186 kJ/kg/K x 40 K; assumed same state at start and end of year.", capacity="600 L")

c = "calculated"; a = "assumption"; s = "hourly simulation (synthetic profiles)"
D.exch("pvroof", "sun-roof", "inflow", "energy", "Solar irradiation incident on roof modules", "Sunlight on roof modules", sol_roof, U,
       "GHI 1,500 kWh/m2/yr x 0.97 x 700 m2", c)
D.flow("pvroof", "msb", "pvroof-ac", "AC electricity from roof PV array", "Roof PV electricity", pv_roof, U, "energy",
       "incident x module efficiency 0.22 x performance ratio 0.82", c)
D.exch("pvroof", "pvroof-loss", "outflow", "energy", "Reflected light and heat rejected by roof array and inverters", "Roof PV heat and reflection", sol_roof - pv_roof, U, "incident - AC output", c)
D.exch("pvcan", "sun-can", "inflow", "energy", "Solar irradiation incident on canopy modules", "Sunlight on canopy modules", sol_can, U,
       "GHI 1,500 x 1.05 x 300 m2", c)
D.flow("pvcan", "msb", "pvcan-ac", "AC electricity from PV canopy", "Canopy PV electricity", pv_can, U, "energy", "incident x 0.22 x 0.82", c)
D.exch("pvcan", "pvcan-loss", "outflow", "energy", "Reflected light and heat rejected by canopy array and inverter", "Canopy PV heat and reflection", sol_can - pv_can, U, "incident - AC output", c)
D.flow("msb", "batt", "batt-charge", "Electricity to battery charging", "Battery charging", chg, U, "energy", "surplus PV, power and capacity limited", s)
D.flow("batt", "msb", "batt-discharge", "Electricity from battery discharge", "Battery discharge", dis, U, "energy", "deficit hours", s)
D.exch("batt", "batt-loss", "outflow", "energy", "Battery conversion heat loss", "Battery heat loss", batt_loss, U, "charge - discharge - stock change (95 %/95 %)", s)
D.flow("grid", "msb", "grid-import", "Electricity imported from utility grid", "Grid import", imp, U, "energy", "hours when PV + battery < load", s)
D.flow("msb", "grid", "grid-export", "Electricity exported to utility grid", "Grid export", exp, U, "energy", "hours when PV > load + battery charging", s)
D.flow("msb", "bldg", "elec-direct", "Electricity for lighting, plug and IT loads, fans, pumps and lifts", "Building direct electricity", direct_e, U, "energy",
       "lighting 24 + plug/IT 56 + fans/pumps 22 + lifts/misc 8", a)
D.flow("msb", "hp", "elec-hp", "Electricity to heat pump plant (cooling and heating)", "Heat pump electricity", cool_e + heat_e, U, "energy",
       "180/4.4 + 40/3.3", c)
D.flow("msb", "dhw", "elec-dhw", "Electricity to heat pump water heater", "Water heater electricity", dhw_e, U, "energy", "24/3.0", c)
D.flow("msb", "evc", "elec-ev", "Electricity to EV and e-bike chargers", "EV charging electricity", A["ev_charging"], U, "energy",
       "8 ports; about 100,000 vehicle-km/yr at 0.18 kWh/km", a)
D.flow("msb", "slight", "elec-slight", "Electricity to exterior lighting", "Site lighting electricity", A["site_lighting"], U, "energy", "0.8 kW x 4,380 h", a)
D.exch("msb", "dist-loss", "outflow", "energy", "Distribution, switchgear and cable heat loss", "Distribution heat loss", dist_loss, U, "1.5 % of delivered end use", a)
D.flow("bldg", "hp", "heat-extracted", "Heat extracted from building zones by cooling", "Heat removed by cooling", A["cooling_th"], U, "energy",
       "sensible + latent cooling load 53 kWh/m2/yr", a)
D.flow("hp", "bldg", "heat-delivered", "Space heating delivered to building zones", "Space heating delivered", A["heating_th"], U, "energy", "11.8 kWh/m2/yr", a)
D.exch("hp", "hp-ambient-in", "inflow", "energy", "Ambient heat absorbed by heat pump outdoor units in heating mode", "Ambient heat to heat pump", A["heating_th"] - heat_e, U, "heating - electricity", c)
D.exch("hp", "hp-reject", "outflow", "energy", "Heat rejected to outdoor air in cooling mode", "Heat rejected by cooling", A["cooling_th"] + cool_e, U, "cooling load + compressor electricity", c)
D.exch("dhw", "dhw-ambient-in", "inflow", "energy", "Ambient heat absorbed by heat pump water heater", "Ambient heat to water heater", A["dhw_th"] - dhw_e, U, "DHW heat - electricity", c)
D.flow("dhw", "bldg", "dhw-heat", "Domestic hot water heat delivered to fixtures", "Hot water heat delivered", A["dhw_th"], U, "energy", "7.1 kWh/m2/yr", a)
D.exch("bldg", "gains", "inflow", "energy", "Net solar, occupant and outdoor-air heat gains to building zones", "Solar and occupant heat gains", gains, U,
       "Closure term of the zone heat balance; not independently simulated", "closure")
D.exch("bldg", "env-loss", "outflow", "energy", "Envelope and ventilation heat loss plus hot-water drain heat", "Envelope and drain heat loss", env_loss, U,
       "Assumed = heating + DHW heat + 30 % of internal electrical gains; not independently simulated", a)
D.exch("evc", "ev-out", "outflow", "energy", "Energy leaving the site in vehicle batteries (incl. charger heat)", "Energy leaving in vehicles", A["ev_charging"], U, "= charger electricity", c)
D.exch("slight", "slight-out", "outflow", "energy", "Light and heat emitted by exterior luminaires", "Site lighting light and heat", A["site_lighting"], U, "= electricity", c)

D.unresolve("bldg-thermal-mass", "bldg", "stock", "energy", "Heat stored in building thermal mass (opening and closing level)", "MWh",
            "No dynamic thermal simulation was run; annual change assumed zero and the stock is left out of the graph.",
            "Building zone heat balance closes only through the labelled closure term")
D.unresolve("embodied-ops", "pvroof", "inflow", "energy", "Embodied energy of PV, battery and plant replacements", "MWh/year",
            "Outside the operational-energy boundary of this single-system run; not estimated here.", "none of the operational balances")
D.limitation("Stock and flow records have no field for capacity, timing or evidence class; these are kept in ledger.json keyed by stock, flow or exchange ID.")
D.limitation("Electricity and heat share the system name 'energy' and the unit MWh/year so that heat-pump conversion balances; "
             "the ledger quantityName distinguishes electricity from heat.")

calc = dict(
    assumptions=A,
    annual=dict(building_electricity_MWh=bldg_e, EUI_kWh_m2=eui, direct_e=direct_e, cooling_e=cool_e, heating_e=heat_e, dhw_e=dhw_e,
                end_use_MWh=end_use, distribution_loss_MWh=dist_loss, battery_loss_MWh=batt_loss, site_energy_use_MWh=site_use,
                pv_roof_MWh=pv_roof, pv_canopy_MWh=pv_can, pv_total_MWh=pv, kWp_roof=kwp_roof, kWp_canopy=kwp_can,
                specific_yield_kWh_kWp=pv * 1000 / (kwp_roof + kwp_can),
                grid_import_MWh=imp, grid_export_MWh=exp, net_export_MWh=exp - imp, battery_charge_MWh=chg, battery_discharge_MWh=dis,
                pv_direct_to_load_MWh=direct),
    kpis=dict(generation_to_use_ratio_year1=ratio, target=A["target_ratio"], ratio_year25=ratio25, ratio_low_sun_year=ratio_low,
              ratio_low_sun_and_year25=ratio_low25, self_sufficiency=self_suff, self_consumption=self_cons,
              roof_modules_share_of_usable_roof=A["roof_modules_m2"] / (A["footprint_m2"] * A["roof_usable_frac"]),
              critical_load_autonomy_h=autonomy_h, required_generation_MWh=A["target_ratio"] * site_use),
    monthly=dict(months=MN, generation_MWh=gen_m.round(3).tolist(), load_MWh=load_m.round(3).tolist(),
                 import_MWh=imp_m.round(3).tolist(), export_MWh=exp_m.round(3).tolist()),
)
g, led, checks = D.export(HERE, os.path.join(HERE, "model.json"), {"kpis": calc["kpis"]})
json.dump(calc, open(os.path.join(HERE, "calculations.json"), "w"), indent=2)

# ------------------------------------------------------------------ figures
fig, ax = plt.subplots(figsize=(9, 3.6))
xx = np.arange(12)
ax.bar(xx - 0.2, gen_m, 0.4, label="PV generation", color="#e69f00")
ax.bar(xx + 0.2, load_m, 0.4, label="Site energy use", color="#0072b2")
ax.plot(xx, imp_m, "o-", color="#d55e00", ms=3, label="Grid import")
ax.plot(xx, exp_m, "s-", color="#009e73", ms=3, label="Grid export")
ax.set_xticks(xx); ax.set_xticklabels(MN); ax.set_ylabel("MWh per month"); ax.legend(fontsize=7, ncol=4)
ax.set_title("Monthly generation, use and grid exchange (synthetic hourly simulation)", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figures", "monthly-balance.png"), dpi=170); plt.close(fig)
D.diagram(os.path.join(HERE, "figures", "energy-flows.png"), "energy", "Energy system twins and annual flows")

# ------------------------------------------------------------------ report
f1 = lambda v: f"{v:,.1f}"
pc = lambda v: f"{100 * v:.1f} %"
allok = all(ch["passed"] for ch in checks)
items = [
    ("h1", "1. Goal, KPIs and interpretation"),
    ("p", "The brief asks for an energy system for a 3,400 m² campus building on a 0.5-hectare site in a humid subtropical climate, with "
          "on-site generation of at least 105 % of the site's annual energy use. No city, building programme or occupancy was given, so the "
          "design fixes those by stated assumption (section 2)."),
    ("p", "<b>How the target is measured.</b> Resource: electricity (the building is all-electric, so site energy equals electricity). "
          "Boundary: the property line of the 0.5 ha site. Period: one typical operating year. Site energy use is everything consumed inside "
          "the boundary, including EV charging, exterior lighting, distribution loss and battery loss (PV generation + grid import − grid export). "
          "Generation is the AC output of the on-site PV arrays. Target: generation ÷ use ≥ 1.05."),
    ("table", [["KPI", "Target", "Result", "Status"],
               ["K1 On-site generation ÷ site energy use, year 1", "≥ 105 %", pc(ratio), "pass (modelled)"],
               ["K2 Same ratio after 25 years of module degradation (0.45 %/yr)", "≥ 105 %", pc(ratio25), "pass (modelled)"],
               ["K3 Same ratio in a low-sun year (GHI −10 %), year 1 / year 25", "≥ 105 %", f"{pc(ratio_low)} / {pc(ratio_low25)}", "pass (modelled)" if ratio_low25 >= 1.05 else "FAIL"],
               ["K4 Building energy use intensity", "≤ 55 kWh/m²·yr", f"{eui:.1f} kWh/m²·yr", "design target, not simulated"],
               ["K5 Roof modules ÷ usable roof area", "≤ 100 %", pc(A["roof_modules_m2"] / (A["footprint_m2"] * A["roof_usable_frac"])), "pass"],
               ["K6 Share of use met on site hour by hour", "report", pc(self_suff), "synthetic simulation"],
               ["K7 Battery autonomy for a 12 kW critical load", "≥ 8 h", f"{autonomy_h:.1f} h from full", "pass (calculated)"]], [5, 1.6, 2, 2.2]),
    ("h1", "2. Design"),
    ("p", f"<b>Demand first.</b> A compact three-storey form (footprint 1,150 m²) with external shading, a tight well-insulated envelope, "
          f"energy-recovery ventilation with dehumidification, LED lighting with daylight control and all-electric heat-pump services holds the "
          f"building to {f1(bldg_e)} MWh/yr ({eui:.1f} kWh/m²·yr). Cooling and dehumidification dominate the thermal load, as expected in this climate. "
          f"Site loads add {A['ev_charging']:.0f} MWh/yr of EV and e-bike charging and {A['site_lighting']} MWh/yr of exterior lighting."),
    ("p", f"<b>Supply.</b> Two PV arrays: {A['roof_modules_m2']:.0f} m² of modules on the roof ({kwp_roof:.0f} kWp, east-west at 10°, "
          f"{f1(pv_roof)} MWh/yr) and {A['canopy_modules_m2']:.0f} m² on a canopy over the parking and bike court ({kwp_can:.0f} kWp, {f1(pv_can)} MWh/yr). "
          f"Total {f1(pv)} MWh/yr at {pv * 1000 / (kwp_roof + kwp_can):,.0f} kWh/kWp. The arrays are sized so that the 105 % target still holds "
          f"at year 25 and in a low-sun year, not only in year 1. The canopy also shades parked vehicles and paving. A 200 kWh / 100 kW battery shifts midday surplus into the evening "
          f"and carries critical loads through outages; the utility grid takes the rest of the surplus and covers nights and overcast periods."),
    ("table", [["Annual quantity", "MWh/yr"],
               ["Lighting / plug and IT / fans and pumps / lifts and misc.", f"{A['lighting']:.0f} / {A['plug_it']:.0f} / {A['fans_pumps']:.0f} / {A['lifts_misc']:.0f}"],
               [f"Cooling electricity ({A['cooling_th']:.0f} MWh heat removed, seasonal COP {A['cooling_scop']})", f1(cool_e)],
               [f"Heating electricity ({A['heating_th']:.0f} MWh delivered, seasonal COP {A['heating_scop']})", f1(heat_e)],
               [f"Hot-water electricity ({A['dhw_th']:.0f} MWh delivered, COP {A['dhw_cop']})", f1(dhw_e)],
               ["EV charging + site lighting", f1(A["ev_charging"] + A["site_lighting"])],
               ["Distribution loss + battery loss", f"{f1(dist_loss)} + {f1(batt_loss)}"],
               ["Site energy use (total)", f1(site_use)],
               ["PV generation (roof + canopy)", f1(pv)],
               ["Required generation at 105 %", f1(1.05 * site_use)],
               ["Grid import / grid export / net export", f"{f1(imp)} / {f1(exp)} / {f1(exp - imp)}"]], [7, 3]),
    ("img", os.path.join(HERE, "figures", "energy-flows.png")),
    ("img", os.path.join(HERE, "figures", "monthly-balance.png"), 0.9),
    ("h1", "3. Assumptions"),
    ("p", "All of the following are assumptions chosen for a representative humid subtropical site; none is a measurement. "
          "(1) Annual global horizontal irradiation 1,500 kWh/m² (Cfa cities span roughly 1,300–1,700). (2) Module efficiency 22 %, performance ratio 0.82 "
          "(hot, humid conditions; includes inverter loss). (3) End-use intensities in the table above; they describe a high-performance classroom, office and "
          "study building without energy-intensive laboratories or a commercial kitchen. (4) 220 occupied days per year with a summer low. "
          "(5) Hourly profiles are synthetic (sine-shaped daylight curve, schedule-based loads); they set the import/export and battery figures, not the annual totals. "
          "(6) Net metering or an equivalent export arrangement is available."),
    ("h1", "4. Validation findings"),
    ("p", f"<b>Physical and mathematical balance.</b> Every on-site asset balances (inflow − outflow − stock change = 0) and the site boundary balances; "
          f"see Appendix E. The numbers there are recomputed from the exported records, not from the working variables. Local structural checks of the export: "
          f"{'all passed' if allok else 'SOME FAILED'} (Appendix F)."),
    ("p", f"<b>Performance evidence.</b> PV yield follows from irradiation × efficiency × performance ratio; the resulting {pv * 1000 / (kwp_roof + kwp_can):,.0f} kWh/kWp "
          "is typical for this climate band. The building intensity is a design target in the range reported for net-zero education buildings; it has not been confirmed "
          "by a dynamic energy model. The building heat balance closes only through a labelled closure term (solar and occupant gains), which was not simulated."),
    ("p", f"<b>Spatial constraints.</b> Roof modules use {pc(A['roof_modules_m2'] / (A['footprint_m2'] * A['roof_usable_frac']))} of the usable roof "
          f"(75 % of 1,150 m²), leaving room for plant, access and skylights. The canopy covers 400 m² (8 % of the site) over parking that would be paved anyway, "
          "so it takes no planted land."),
    ("p", "<b>Social, economic and environmental.</b> No cost model was run. PV plus battery at this scale is commercially routine; the main economic "
          "dependency is the export tariff. The canopy gives shade and a visible teaching asset; the battery supports the building as a refuge during grid outages. "
          "Environmental trade-off: embodied carbon of PV and battery, not assessed in this single-system run."),
    ("p", f"<b>Revision made during validation.</b> A first sizing of 620 m² roof + 240 m² canopy met 105 % in year 1 but fell just short in a low-sun year "
          f"at year 25. The arrays were enlarged in two steps to 700 m² + 300 m²; the worst case tested is now {pc(ratio_low25)}."),
    ("h1", "5. Unresolved issues"),
    ("p", "Not tested: weather-file energy simulation, shading from neighbouring buildings and trees, structural capacity of the roof, utility interconnection limits, "
          "and cost. Building thermal-mass storage and embodied energy are recorded as unresolved in ledger.json. The graph was checked locally only; "
          "it has not been run through the official DTDL parser or imported into an Azure Digital Twins instance."),
]
build_report(os.path.join(HERE, "design-report.pdf"), "Campus building site (run 2) — Energy system design",
             "Environmental metabolism model · 3,400 m² building · 0.5 ha site · humid subtropical climate · typical operating year",
             items, D, led, checks)
print(json.dumps(calc["kpis"], indent=1)); print(json.dumps(calc["annual"], indent=1))
print("checks failed:", [c for c in checks if not c["passed"]])
