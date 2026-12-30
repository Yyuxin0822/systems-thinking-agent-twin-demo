"""Water system - campus building (3,400 m2 GFA) on a 0.5 ha site, humid subtropical climate.

Run:  python3 calculations.py   (writes graph.json, ledger.json, calculations.json, figures, design-report.pdf)
Inputs are labelled assumptions; rainfall is synthetic (seeded), not a gauge record.
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from emm_tools import Design, build_report

HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)

A = dict(
    site_m2=5000.0, roof_m2=1150.0, canopy_m2=400.0, hardscape_m2=900.0, rain_garden_m2=300.0, wetland_m2=60.0,
    irrigated_m2=900.0,
    occupants=350, occ_days=[19, 20, 22, 21, 21, 13, 9, 13, 22, 22, 21, 17],
    potable_l_p_d=8.0,          # handwashing, drinking, pantry, a few showers (low-flow fittings)
    cleaning_m3=50.0,           # building cleaning, potable grade
    flush_l_p_d=11.0,           # dual-flush 3/4.5 L WCs and waterless urinals
    rain_mm=[80, 85, 100, 95, 105, 130, 140, 130, 105, 80, 75, 75],        # 1,200 mm/yr, summer peak (Cfa)
    et0_mm=[45, 55, 85, 115, 145, 165, 175, 160, 120, 85, 55, 45],          # reference evapotranspiration
    kc=0.5, eff_rain=0.6, drip_eff=0.9, dry_spell_allowance_m3=60.0,
    roof_runoff=0.88, first_flush_frac=0.05, canopy_runoff=0.90,
    cistern_m3=150.0, reclaimed_tank_m3=20.0, fire_tank_m3=90.0, fire_test_m3=6.0,
    potable_consumed_frac=0.10, backwash_frac=0.04, mbr_recovery=0.90, sludge_frac=0.02,
    cooling_th_mwh=180.0, latent_frac=0.30, latent_kwh_per_kg=0.6806, condensate_capture=1.0,
    land_et_frac=0.45, land_infil_frac=0.40, land_runoff_frac=0.15,
    rg_infil=0.88, rg_et=0.06, rg_overflow=0.06,
    kwh_m3_potable=0.8, kwh_m3_mbr=1.8, kwh_m3_reuse=0.4,
    wet_day_prob=0.28, annual_cv=0.18, ensemble_years=30, seed=20261230,
)
MD = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
MN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
days_occ = sum(A["occ_days"])
potable_fix = A["potable_l_p_d"] * A["occupants"] * days_occ / 1000
potable = potable_fix + A["cleaning_m3"]
flush = A["flush_l_p_d"] * A["occupants"] * days_occ / 1000
pot_day = potable / days_occ
cistern_draw_day = pot_day / (1 - A["backwash_frac"])

# irrigation: monthly crop-water deficit
irr_m = np.array([max(0.0, A["kc"] * e - A["eff_rain"] * r) / A["drip_eff"] * A["irrigated_m2"] / 1000
                  for e, r in zip(A["et0_mm"], A["rain_mm"])])
irrigation = irr_m.sum() + A["dry_spell_allowance_m3"]
irr_dry = sum(max(0.0, A["kc"] * e - A["eff_rain"] * 0.7 * r) / A["drip_eff"] * A["irrigated_m2"] / 1000
              for e, r in zip(A["et0_mm"], A["rain_mm"])) + A["dry_spell_allowance_m3"]

# ------------------------------------------------------------------ daily rainfall + cistern simulation
month_of_day = np.repeat(np.arange(12), MD)
occ_day = np.zeros(365, bool)
start = 0
for m in range(12):
    idx = start + np.unique(np.round(np.linspace(0, MD[m] - 1, A["occ_days"][m])).astype(int))   # evenly spread
    occ_day[idx] = True
    start += MD[m]
rng = np.random.default_rng(A["seed"])


def rain_year(factor):
    r = np.zeros(365)
    s = 0
    for m in range(12):
        n = MD[m]
        wet = rng.random(n) < A["wet_day_prob"]
        if not wet.any():
            wet[rng.integers(n)] = True
        w = rng.exponential(1.0, n) * wet
        r[s:s + n] = w / w.sum() * A["rain_mm"][m] * factor
        s += n
    return r


def run_cistern(rain, level):
    """Daily roof-to-cistern balance. Returns totals (m3) and end level."""
    roof_run = rain / 1000 * A["roof_m2"] * A["roof_runoff"]
    ff = roof_run * A["first_flush_frac"]
    to_c = roof_run - ff
    cap = over = drawn = deficit = 0.0
    def_days = 0
    lv = np.zeros(365)
    for d in range(365):
        space = A["cistern_m3"] - level
        c = min(to_c[d], space)
        level += c
        cap += c
        over += to_c[d] - c
        if occ_day[d]:
            w = min(cistern_draw_day, level)
            level -= w
            drawn += w
            if w < cistern_draw_day - 1e-9:
                deficit += cistern_draw_day - w
                def_days += 1
        lv[d] = level
    return dict(captured=cap, overflow=over, first_flush=ff.sum(), drawn=drawn, deficit=deficit, deficit_days=def_days,
                end=level, levels=lv, roof_rain=rain.sum() / 1000 * A["roof_m2"])


typ_rain = rain_year(1.0)
warm = run_cistern(typ_rain, 0.6 * A["cistern_m3"])      # spin-up year
typ = run_cistern(typ_rain, warm["end"])                 # typical year used for the graph
open_level = warm["end"]
# 30-year synthetic ensemble with inter-annual variability
lvl = open_level
ens = []
for y in range(A["ensemble_years"]):
    f = float(np.clip(rng.normal(1.0, A["annual_cv"]), 0.6, 1.4))
    r = run_cistern(rain_year(f), lvl)
    lvl = r["end"]
    ens.append(dict(factor=round(f, 3), rain_mm=round(1200 * f), deficit_m3=round(r["deficit"], 2), deficit_days=r["deficit_days"],
                    overflow_m3=round(r["overflow"], 1), min_level_m3=round(float(r["levels"].min()), 1)))
dry = run_cistern(rain_year(0.7), open_level)            # single dry year (70 % of mean rainfall)
reliab = 1 - sum(e["deficit_days"] for e in ens) / (A["ensemble_years"] * days_occ)
# no-rain stress: occupied days of potable supply from 80 % full
stress_days_occ = 0.8 * A["cistern_m3"] / cistern_draw_day
stress_cal_days = stress_days_occ * 7 / 5

# ------------------------------------------------------------------ annual balance (typical year)
rain_tot_mm = float(typ_rain.sum())
roof_rain = typ["roof_rain"]
roof_evap = roof_rain * (1 - A["roof_runoff"])
to_ptp = typ["drawn"]
backwash = to_ptp * A["backwash_frac"]
assert occ_day.sum() == days_occ and abs(to_ptp - backwash - potable) < 1e-6 and typ["deficit"] == 0
consumed = potable * A["potable_consumed_frac"]
ww_bldg = potable - consumed + flush
mbr_in = ww_bldg + backwash
reclaimed = mbr_in * A["mbr_recovery"]
sludge = mbr_in * A["sludge_frac"]
wet_et = mbr_in - reclaimed - sludge
condensate = A["cooling_th_mwh"] * A["latent_frac"] * 1000 / A["latent_kwh_per_kg"] / 1000 * A["condensate_capture"]
surplus = reclaimed + condensate - flush - irrigation
canopy_rain = rain_tot_mm / 1000 * A["canopy_m2"]
canopy_run = canopy_rain * A["canopy_runoff"]
ground_m2 = A["site_m2"] - A["roof_m2"] - A["canopy_m2"] - A["rain_garden_m2"]
land_rain = rain_tot_mm / 1000 * ground_m2
rg_rain = rain_tot_mm / 1000 * A["rain_garden_m2"]
land_et = A["land_et_frac"] * land_rain + irrigation
land_inf = A["land_infil_frac"] * land_rain
land_run = A["land_runoff_frac"] * land_rain
rg_in = rg_rain + canopy_run + typ["first_flush"] + typ["overflow"] + surplus + A["fire_test_m3"] + land_run
rg_inf, rg_et, rg_over = A["rg_infil"] * rg_in, A["rg_et"] * rg_in, A["rg_overflow"] * rg_in
site_rain = rain_tot_mm / 1000 * A["site_m2"]
retention = 1 - rg_over / site_rain
demand = potable + flush + irrigation
e_water = (to_ptp * A["kwh_m3_potable"] + mbr_in * A["kwh_m3_mbr"] + (flush + irrigation) * A["kwh_m3_reuse"]) / 1000   # MWh/yr
e_ptp, e_mbr, e_reuse = to_ptp * A["kwh_m3_potable"] / 1000, mbr_in * A["kwh_m3_mbr"] / 1000, (flush + irrigation) * A["kwh_m3_reuse"] / 1000
# dry-year annual check: reclaimed side
dry_surplus = reclaimed + 0.85 * condensate - flush - irr_dry

# ------------------------------------------------------------------ twins, stocks, flows
U, E = "m3/year", "MWh/year"
D = Design("cbs2w", "Campus building site (run 2) - water system",
           "0.5 ha (5,000 m2) campus site with one 3-storey, 3,400 m2 GFA building; humid subtropical (Cfa) climate; "
           "analysis boundary = site property line, ground surface to root zone",
           "One typical operating year (mean rainfall 1,200 mm), 365 days",
           {"water": {"flowUnit": U, "stockUnit": "m3", "flowToStockFactor": 1.0}},
           {"energy": {"flowUnit": E, "stockUnit": "MWh", "flowToStockFactor": 1.0}})
D.site("site", "Campus building site, 0.5 ha", "Campus site", "water")
D.twin("bldg", "output", "Campus building, 3,400 m2 GFA: taps, showers, pantry, WCs and urinals for 350 occupants", "Campus building fixtures", "water")
D.twin("roof", "input", "Building roof rainwater catchment, 1,150 m2, with gutters, leaf screens and first-flush diverters", "Roof rain catchment", "water", parent="bldg")
D.twin("cistern", "process", "Buried rainwater cistern, 150 m3, under the entrance plaza", "Rainwater cistern", "water")
D.twin("ptp", "process", "Potable treatment plant: 5 micron and carbon filtration, ultrafiltration, UV, chlorine residual dosing", "Potable treatment plant", "water", parent="bldg")
D.twin("coils", "input", "Cooling-coil condensate collection on the dedicated outdoor-air units", "Cooling-coil condensate", "water", parent="bldg")
D.twin("wwt", "process", "Wastewater reclamation plant: membrane bioreactor, UV, and 60 m2 planted polishing wetland", "Wastewater reclamation plant", "water")
D.twin("rtank", "process", "Reclaimed-water tank, 20 m3, with booster set and purple-pipe network", "Reclaimed-water tank", "water")
D.twin("land", "output", f"Planted landscape and permeable paving, {ground_m2:,.0f} m2, with 900 m2 drip-irrigated planting", "Landscape and paving", "water")
D.twin("canopy", "input", "Parking and bike-court PV canopy used as rain catchment, 400 m2", "Canopy rain catchment", "water")
D.twin("rg", "output", "Rain gardens and infiltration basin, 300 m2, with overflow weir", "Rain gardens", "water")
D.twin("ftank", "process", "Fire-water tank, 90 m3, feeding sprinklers and hydrants", "Fire-water tank", "water")
D.twin("msb", "input", "Main switchboard of the site energy system (PV, battery, grid)", "Main switchboard", "energy", parent="bldg",
       note="Supporting asset of the energy system; supplies pumps and treatment.")
D.twin("main", "input", "Municipal water main (fire service connection only)", "Municipal water main", "water", onsite=False)
D.twin("storm", "output", "Municipal storm sewer receiving rain-garden overflow in large storms", "Municipal storm sewer", "water", onsite=False)
D.twin("biosolids", "output", "Regional biosolids composting facility receiving hauled membrane-bioreactor sludge", "Biosolids facility", "water", onsite=False)

D.stock("cistern", "cistern-water", "Rainwater held in cistern", "Cistern water", open_level, typ["end"], "m3", "water",
        "Daily simulation of the typical year after one spin-up year.", capacity="150 m3")
D.stock("rtank", "rtank-water", "Reclaimed water held in tank", "Reclaimed water in tank", 10.0, 10.0, "m3", "water",
        "Assumed half full at start and end of year.", capacity="20 m3")
D.stock("ftank", "ftank-water", "Fire-water reserve", "Fire-water reserve", A["fire_tank_m3"], A["fire_tank_m3"], "m3", "water",
        "Kept full; first fill is before the period. 60 min at 1,500 L/min (assumption, to be confirmed with fire authority).", capacity="90 m3")

c, a, s = "calculated", "assumption", "daily simulation (synthetic rainfall)"
D.exch("roof", "rain-roof", "inflow", "water", "Rain falling on building roof", "Rain on roof", roof_rain, U, "1,200 mm x 1,150 m2", c)
D.exch("roof", "roof-evap", "outflow", "water", "Roof wetting and evaporation loss", "Roof evaporation loss", roof_evap, U, "12 % of roof rain (runoff coefficient 0.88)", a)
D.flow("roof", "cistern", "roof-cistern", "Roof runoff delivered to cistern", "Roof runoff to cistern", typ["captured"] + typ["overflow"], U, "water", "roof runoff less first flush; the part arriving when the cistern is full leaves as overflow", s)
D.flow("roof", "rg", "roof-firstflush", "First-flush roof runoff diverted to rain gardens", "First-flush diversion", typ["first_flush"], U, "water", "5 % of roof runoff", a)
D.flow("cistern", "rg", "cistern-overflow", "Cistern overflow to rain gardens", "Cistern overflow", typ["overflow"], U, "water", "runoff arriving when cistern is full", s)
D.flow("cistern", "ptp", "cistern-ptp", "Raw rainwater drawn to potable treatment", "Raw rainwater to treatment", to_ptp, U, "water", "potable demand / (1 - 4 % backwash)", s)
D.flow("ptp", "bldg", "potable", "Potable water to building fixtures and cleaning", "Potable water supply", potable, U, "water",
       "8 L/person/day x 350 x 220 d + 50 m3 cleaning", a)
D.flow("ptp", "wwt", "backwash", "Filter backwash to wastewater reclamation", "Filter backwash", backwash, U, "water", "4 % of raw water", a)
D.flow("rtank", "bldg", "flush", "Reclaimed water for WC and urinal flushing", "Flushing water", flush, U, "water", "11 L/person/day x 350 x 220 d", a)
D.exch("bldg", "consumed", "outflow", "water", "Water drunk, evaporated or carried out of building", "Water consumed or evaporated", consumed, U, "10 % of potable supply", a)
D.flow("bldg", "wwt", "wastewater", "Greywater and blackwater from building", "Building wastewater", ww_bldg, U, "water", "potable - consumed + flushing", c)
D.flow("wwt", "rtank", "reclaimed", "Reclaimed water (unrestricted non-potable reuse quality)", "Reclaimed water", reclaimed, U, "water", "90 % recovery", a)
D.flow("wwt", "biosolids", "sludge", "Waste sludge hauled off site", "Hauled sludge", sludge, U, "water", "2 % of plant inflow", a)
D.exch("wwt", "wetland-et", "outflow", "water", "Evapotranspiration from polishing wetland", "Wetland evapotranspiration", wet_et, U, "8 % of plant inflow", a)
D.exch("coils", "vapour", "inflow", "water", "Water vapour condensed from outdoor air on cooling coils", "Condensed air moisture", condensate, U,
       "180 MWh cooling x 30 % latent / 0.6806 kWh/kg", c)
D.flow("coils", "rtank", "condensate", "Condensate to reclaimed-water tank", "Recovered condensate", condensate, U, "water", "all condensate collected", c)
D.flow("rtank", "land", "irrigation", "Reclaimed water for subsurface drip irrigation", "Irrigation water", irrigation, U, "water",
       "monthly deficit (0.5 x ET0 - 0.6 x rain) / 0.9 on 900 m2 + 60 m3 dry-spell allowance", c)
D.flow("rtank", "rg", "reclaimed-surplus", "Surplus reclaimed water released to rain gardens for infiltration", "Surplus reclaimed water", surplus, U, "water", "tank balance", c)
D.exch("land", "rain-land", "inflow", "water", "Rain falling on landscape and permeable paving", "Rain on landscape", land_rain, U, f"1,200 mm x {ground_m2:,.0f} m2", c)
D.exch("land", "land-et", "outflow", "water", "Evapotranspiration from landscape and paving", "Landscape evapotranspiration", land_et, U, "45 % of rain + all irrigation", a)
D.exch("land", "land-infil", "outflow", "water", "Infiltration below root zone under landscape and paving", "Landscape infiltration", land_inf, U, "40 % of rain", a)
D.flow("land", "rg", "land-runoff", "Surface runoff from landscape and paving to rain gardens", "Landscape runoff", land_run, U, "water", "15 % of rain", a)
D.exch("canopy", "rain-canopy", "inflow", "water", "Rain falling on PV canopy", "Rain on canopy", canopy_rain, U, "1,200 mm x 400 m2", c)
D.exch("canopy", "canopy-evap", "outflow", "water", "Canopy wetting and evaporation loss", "Canopy evaporation loss", canopy_rain - canopy_run, U, "10 % of canopy rain", a)
D.flow("canopy", "rg", "canopy-runoff", "Canopy runoff to rain gardens", "Canopy runoff", canopy_run, U, "water", "runoff coefficient 0.90", a)
D.exch("rg", "rain-rg", "inflow", "water", "Rain falling on rain gardens", "Rain on rain gardens", rg_rain, U, "1,200 mm x 300 m2", c)
D.exch("rg", "rg-infil", "outflow", "water", "Infiltration from rain gardens to groundwater", "Rain-garden infiltration", rg_inf, U, "88 % of rain-garden inflow", a)
D.exch("rg", "rg-et", "outflow", "water", "Evapotranspiration from rain gardens", "Rain-garden evapotranspiration", rg_et, U, "6 % of rain-garden inflow", a)
D.flow("rg", "storm", "storm-overflow", "Rain-garden overflow to municipal storm sewer", "Storm overflow", rg_over, U, "water", "6 % of rain-garden inflow, in large storms", a)
D.flow("main", "ftank", "fire-makeup", "Municipal water for fire-system testing and top-up", "Fire-system top-up", A["fire_test_m3"], U, "water", "quarterly flow tests", a)
D.flow("ftank", "rg", "fire-test", "Fire-system test discharge to rain gardens", "Fire test discharge", A["fire_test_m3"], U, "water", "= top-up", a)
D.exch("msb", "elec-alloc", "inflow", "energy", "Electricity allocated from site energy system to water plant", "Electricity for water plant", e_water, E,
       "sum of the three plant loads; source is the PV-battery-grid system of the energy design", c)
D.flow("msb", "ptp", "elec-ptp", "Electricity to potable treatment and pumping", "Potable plant electricity", e_ptp, E, "energy", "0.8 kWh/m3", a)
D.flow("msb", "wwt", "elec-wwt", "Electricity to membrane bioreactor and UV", "Reclamation plant electricity", e_mbr, E, "energy", "1.8 kWh/m3", a)
D.flow("msb", "rtank", "elec-reuse", "Electricity to reclaimed-water booster pumps", "Reuse pumping electricity", e_reuse, E, "energy", "0.4 kWh/m3", a)
D.exch("ptp", "heat-ptp", "outflow", "energy", "Heat dissipated by potable plant", "Potable plant heat", e_ptp, E, "= electricity", c)
D.exch("wwt", "heat-wwt", "outflow", "energy", "Heat dissipated by reclamation plant", "Reclamation plant heat", e_mbr, E, "= electricity", c)
D.exch("rtank", "heat-reuse", "outflow", "energy", "Heat dissipated by booster pumps", "Booster pump heat", e_reuse, E, "= electricity", c)

D.unresolve("soil-moisture", "land", "stock", "water", "Soil moisture held in root zone (opening and closing level)", "m3",
            "No soil-water model was run; annual change assumed zero and the stock is left out of the graph.", "Landscape balance closes on assumed ET, infiltration and runoff fractions")
D.unresolve("fire-event", "ftank", "inflow", "water", "Municipal water used in an actual fire", "m3/year",
            "Event-dependent; zero in a typical year. A fire would draw the 90 m3 reserve and then the main.", "none in typical year")
D.unresolve("occupant-liquids", "bldg", "inflow", "water", "Water brought in as drinks and food and added to wastewater by occupants", "m3/year",
            "Small relative to fixture flows and not estimated.", "Building fixture balance (under 2 % effect expected)")
D.limitation("Stock records carry no capacity field; cistern, tank and fire-reserve capacities are in ledger.json.")
D.limitation("The electricity dependency uses the supporting system name 'energy' (MWh/year), declared under systemUnits in ledger.json rather than in boundarySystemDefinition.")

kp = dict(municipal_non_fire_m3=0.0, municipal_fire_m3=A["fire_test_m3"], demand_m3=demand, potable_m3=potable, flushing_m3=flush,
          irrigation_m3=irrigation, share_demand_from_site_sources=1.0, typical_year_potable_deficit_m3=typ["deficit"],
          ensemble_reliability_occupied_days=reliab, ensemble_years_with_deficit=sum(1 for e in ens if e["deficit_days"]),
          dry_year_deficit_m3=dry["deficit"], dry_year_deficit_days=dry["deficit_days"], dry_year_reclaimed_surplus_m3=dry_surplus,
          no_rain_supply_calendar_days_from_80pct=stress_cal_days, site_rain_retained_fraction=retention,
          reclaimed_surplus_m3=surplus, electricity_MWh=e_water)
calc = dict(assumptions=A, typical_year=dict(rain_mm=rain_tot_mm, roof_rain=roof_rain, captured=typ["captured"], overflow=typ["overflow"],
            first_flush=typ["first_flush"], to_potable_plant=to_ptp, backwash=backwash, wastewater=ww_bldg, mbr_in=mbr_in, reclaimed=reclaimed,
            sludge=sludge, condensate=condensate, irrigation_monthly=irr_m.round(2).tolist(), rain_garden_inflow=rg_in,
            storm_overflow=rg_over, cistern_open=open_level, cistern_close=typ["end"], cistern_min=float(typ["levels"].min())),
            kpis=kp, ensemble=ens, dry_year=dict(deficit=dry["deficit"], deficit_days=dry["deficit_days"], min_level=float(dry["levels"].min())))
g, led, checks = D.export(HERE, os.path.join(HERE, "model.json"), {"kpis": kp})
json.dump(calc, open(os.path.join(HERE, "calculations.json"), "w"), indent=2)

# ------------------------------------------------------------------ figures
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
ax[0].plot(typ["levels"], color="#0072b2", label="typical year")
ax[0].plot(dry["levels"], color="#d55e00", label="dry year (70 % rain)")
ax[0].axhline(A["cistern_m3"], color="grey", ls=":", lw=0.8)
ax[0].set_xlabel("day of year"); ax[0].set_ylabel("cistern level, m³"); ax[0].legend(fontsize=7)
ax[0].set_title("Cistern level (daily simulation)", fontsize=9)
ax[1].bar([e["rain_mm"] for e in ens], [e["min_level_m3"] for e in ens], width=12, color="#009e73")
ax[1].set_xlabel("annual rainfall of synthetic year, mm"); ax[1].set_ylabel("lowest cistern level in year, m³")
ax[1].set_title("30 synthetic years: lowest level reached", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figures", "cistern.png"), dpi=170); plt.close(fig)
D.diagram(os.path.join(HERE, "figures", "water-flows.png"), "water", "Water system twins and annual flows",
          layers=dict(roof=0, canopy=0, coils=0, main=0, cistern=1, ftank=1, ptp=2, bldg=3, wwt=4, rtank=5, biosolids=5, land=6, rg=7, storm=8))

# ------------------------------------------------------------------ report
f0 = lambda v: f"{v:,.0f}"
pc = lambda v: f"{100 * v:.1f} %"
allok = all(ch["passed"] for ch in checks)
ndef = kp["ensemble_years_with_deficit"]
items = [
    ("h1", "1. Goal, KPIs and interpretation"),
    ("p", "The brief asks for a water system for the campus building and its site that meets 100 % of annual water demand without municipal water, "
          "except for fire suppression. The building and site are those of the energy design saved earlier in this run: 3,400 m² GFA on three storeys, "
          "1,150 m² roof, a 400 m² PV canopy, 0.5 ha site, humid subtropical climate."),
    ("p", "<b>How the target is measured.</b> Resource: water by volume. Boundary: the site property line, from roof surfaces down to the root zone. "
          "Period: one typical year with mean rainfall. Demand: potable use, toilet flushing and irrigation. Target: municipal supply to those uses = 0 m³; "
          "the only municipal flow allowed is top-up of the fire-water tank. Because an annual balance can hide dry spells, reliability is also tested day by day "
          "over 30 synthetic years and one dry year."),
    ("table", [["KPI", "Target", "Result", "Status"],
               ["W1 Municipal water to non-fire uses, typical year", "0 m³", "0 m³", "pass (modelled)"],
               ["W2 Share of annual demand met from site sources", "100 %", f"100 % of {f0(demand)} m³", "pass (modelled)"],
               ["W3 Occupied days with full potable supply, 30 synthetic years", "≥ 99 %", f"{pc(reliab)} ({ndef} of 30 years with any shortfall)", "pass" if reliab >= 0.99 else "FAIL"],
               ["W4 Potable shortfall in a dry year (70 % of mean rain)", "0 m³", f"{dry['deficit']:.1f} m³", "pass" if dry["deficit"] == 0 else "FAIL"],
               ["W5 Potable supply through a period with no rain, from 80 % full", "≥ 45 days", f"{stress_cal_days:.0f} calendar days", "pass" if stress_cal_days >= 45 else "FAIL"],
               ["W6 Municipal water, fire system only", "report", f"{A['fire_test_m3']:.0f} m³/yr test top-up", "allowed exception"],
               ["W7 Site rainfall kept out of the storm sewer", "≥ 90 %", pc(retention), "pass (assumed coefficients)" if retention >= 0.9 else "FAIL"],
               ["W8 Potable water quality", "drinking-water standard", "multi-barrier treatment specified", "not tested; needs regulator approval"]], [5, 1.8, 2.6, 2.2]),
    ("h1", "2. Design"),
    ("p", f"<b>Demand.</b> 350 occupants on 220 days. Low-flow fittings hold potable use to 8 L per person per day ({f0(potable_fix)} m³/yr) plus {A['cleaning_m3']:.0f} m³/yr "
          f"for cleaning; dual-flush WCs and waterless urinals need {f0(flush)} m³/yr. Air-source heat pumps mean there is no cooling-tower make-up. "
          f"Adapted planting on drip irrigation needs {f0(irrigation)} m³/yr including a dry-spell allowance. Total {f0(demand)} m³/yr."),
    ("p", f"<b>Two loops.</b> <i>Potable loop:</i> the roof (1,150 m²) feeds a 150 m³ buried cistern; a treatment plant (filtration, ultrafiltration, UV, chlorine residual) "
          f"supplies taps, showers and cleaning. Only {f0(to_ptp)} m³ of the {f0(roof_rain)} m³ falling on the roof is needed; the cistern volume is set by the no-rain test (W5), not by the annual balance. "
          f"<i>Reclaimed loop:</i> all building wastewater ({f0(ww_bldg)} m³) goes to a membrane bioreactor with UV and a 60 m² polishing wetland; "
          f"{f0(reclaimed)} m³ of reclaimed water plus {f0(condensate)} m³ of cooling-coil condensate supplies flushing and irrigation. "
          f"The {f0(surplus)} m³ left over is infiltrated through the rain gardens."),
    ("p", f"<b>Stormwater.</b> Canopy runoff, first flush, cistern overflow and landscape runoff go to 300 m² of rain gardens; only large-storm overflow "
          f"({f0(rg_over)} m³, {pc(rg_over / site_rain)} of site rainfall) reaches the storm sewer. "
          f"<b>Fire.</b> A 90 m³ fire tank is filled and topped up from the municipal main and is hydraulically separate from both loops. "
          f"<b>Energy dependency.</b> Pumps and treatment use about {e_water:.1f} MWh/yr, drawn from the site's PV-backed switchboard."),
    ("img", os.path.join(HERE, "figures", "water-flows.png")),
    ("img", os.path.join(HERE, "figures", "cistern.png"), 0.95),
    ("h1", "3. Assumptions"),
    ("p", "All are assumptions for a representative humid subtropical site. Rainfall 1,200 mm/yr with a summer peak; daily rainfall is synthetic "
          "(28 % wet days, exponential depths, seeded), inter-annual variation ±18 % (clipped to 60–140 %). Runoff coefficients: roof 0.88, canopy 0.90. "
          "First flush 5 %. Filter backwash 4 %. Reclamation recovery 90 %, sludge 2 %, wetland evapotranspiration 8 %. Cooling load 180 MWh/yr with 30 % latent share "
          "(from the energy design). Landscape: 45 % of rain evapotranspired, 40 % infiltrated, 15 % runoff; rain gardens infiltrate 88 % of what they receive. "
          "Fire reserve 60 minutes at 1,500 L/min. Drinking rainwater is assumed to be permitted with the treatment specified."),
    ("h1", "4. Validation findings"),
    ("p", f"<b>Physical and mathematical balance.</b> Every on-site asset and the site boundary balance in water volume (Appendix E), using the exported records. "
          f"The cistern stock changes from {open_level:.1f} to {typ['end']:.1f} m³ over the year and the flows match that change. "
          f"Local structural checks of the export: {'all passed' if allok else 'SOME FAILED'}."),
    ("p", f"<b>Performance evidence.</b> Daily simulation: no potable shortfall in the typical year (lowest level {typ['levels'].min():.0f} m³), "
          f"{dry['deficit']:.1f} m³ shortfall in the dry year (lowest level {dry['levels'].min():.0f} m³), and {pc(reliab)} of occupied days fully supplied across "
          f"30 synthetic years. The reclaimed loop keeps a surplus of {f0(dry_surplus)} m³ even in the dry year. These results rest on synthetic rainfall; "
          "a local gauge record should replace it before the cistern size is fixed."),
    ("p", "<b>Spatial constraints.</b> The cistern sits under the plaza and the plant in the building plant room, so neither takes planted land. "
          "The wetland (60 m²) and rain gardens (300 m²) use 7 % of the site. Rain collection shares the roof with the PV array without conflict."),
    ("p", "<b>Social, economic and environmental.</b> No cost model was run. Risks: public acceptance and regulation of drinking treated rainwater and of "
          "flushing with reclaimed blackwater; operator skill for the membrane plant; cross-connection control between the two loops. Benefits: no draw on the municipal "
          "supply, groundwater recharge of about " + f0(rg_inf + land_inf) + " m³/yr, and little stormwater discharge. A municipal potable connection is not provided; "
          "if the regulator requires an emergency connection it should be metered and normally closed."),
    ("p", "<b>Revision made during validation.</b> A first design used rainwater for all uses; annual harvest (about 1,640 m³ from roof and canopy) barely exceeded "
          f"demand ({f0(demand)} m³) and failed in a dry year. Reusing wastewater for flushing and irrigation cut the rain requirement to {f0(to_ptp)} m³ "
          "and let the canopy runoff go to infiltration."),
    ("h1", "5. Unresolved issues"),
    ("p", "Not tested: real rainfall records, water-quality performance of the treatment train, soil infiltration rates, fire-authority sizing of the reserve, cost. "
          "Soil moisture, water used in an actual fire and liquids brought in by occupants are recorded as unresolved in ledger.json. "
          "The graph was checked locally only; it has not been run through the official DTDL parser or imported into an Azure Digital Twins instance."),
]
build_report(os.path.join(HERE, "design-report.pdf"), "Campus building site (run 2) — Water system design",
             "Environmental metabolism model · 3,400 m² building · 0.5 ha site · humid subtropical climate · typical year",
             items, D, led, checks)
print(json.dumps(kp, indent=1)); print({k: v for k, v in calc["typical_year"].items() if k != "irrigation_monthly"})
print("checks failed:", [c for c in checks if not c["passed"]])
