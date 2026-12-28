"""Integrated copy (splits the food land into its three assets, adds plant energy by asset; single-system version in ../water).
Water system for the campus building: daily water balance for one representative year plus a drought test.
compute() returns all numbers; populate() writes them into a twinlib.Design."""
import calendar
import campus as C

SYS, FU, SU = "water", "m3/year", "m3"
UNITS = {SYS: dict(flowUnit=FU, stockUnit=SU, flowToStockFactor=1.0)}
SUPPORT = {"energy": dict(flowUnit="MWh/year", stockUnit="MWh", flowToStockFactor=1.0)}

CATCH = dict(roof=C.FOOTPRINT_M2, canopy=160.0)       # m2; PV modules sit above the roof membrane and shed rain onto it
RUNOFF_COEFF = 0.90                                   # wetting, splash and evaporation loss 10 %
FIRST_FLUSH_MM = 0.5                                  # per wet day, diverted to the rain garden
WET_DAYS = [10, 9, 10, 9, 10, 10, 11, 10, 8, 7, 8, 10]
STORM_W = [0.05, 0.10, 0.25, 0.05, 0.15, 0.03, 0.20, 0.07, 0.06, 0.04]   # share pattern of monthly rain per wet day
USE_L = dict(students=dict(potable=5.0, flush=7.0), staff=dict(potable=11.0, flush=9.0), visitors=dict(potable=3.0, flush=5.0))
PEOPLE = dict(students=C.STUDENTS, staff=C.STAFF, visitors=C.VISITORS)
CONSUMED = 0.05                 # share of potable water not returned to drain
BACKWASH = 0.03                 # share of treated throughput used for filter backwash, sent to the septic tank
SEPTAGE = 3.0                   # m3/yr pump-out allowance; accrues only on days with inflow, so about 2.1 m3/yr results
CISTERN = dict(cap=150.0, open=90.0, reserve=30.0)     # reserve: no backup to the reclaimed tank below this level
RECLAIM = dict(cap=20.0, open=10.0, low=4.0)
WETLAND = dict(area=250.0, kc=1.1, pore=250.0 * 0.8 * 0.35)
GARDEN = dict(area=300.0, kc=1.0, ponding_m3=300.0 * 0.30, gravel_m3=300.0 * 0.75 * 0.40, infil_mm_h=12.5)
FOOD = dict(outdoor=560.0, hoop=40.0, kc_season=0.9, kc_off=0.6, eff_rain=0.75, drip_eff=0.9, hoop_factor=0.7,
            soil_m3=600.0 * 0.30 * 0.25)
CONDENSATE = 50.0               # m3/yr from the outdoor-air cooling coil, Jun-Sep (estimate)
FIRE = dict(pipe_m3=3.0, test=6.0)
STORM_10Y_24H_MM = 127.0        # recalled NOAA Atlas 14 order of magnitude for central NC; not re-verified
PLANT_KWH = dict(pump_kwh_m3=0.22, uv_w=120.0, wetland_kwh_m3=0.30, controls_w=100.0)


def daily_rain(scale=1.0, dry=None):
    """Deterministic synthetic daily rainfall (mm) that preserves monthly normals. dry=(start_doy, n) forces a dry spell."""
    out = []
    for m in range(12):
        n, nd = WET_DAYS[m], C.DAYS[m]
        w = [STORM_W[(i + m) % len(STORM_W)] for i in range(n)]
        days = {int((i + 0.5) * nd / n): w[i] / sum(w) for i in range(n)}
        out += [C.PRECIP_MM[m] * days.get(d, 0.0) * scale for d in range(nd)]
    if dry:
        for d in range(dry[0], dry[0] + dry[1]):
            out[d] = 0.0
    return out


def compute(rain_scale=1.0, dry=None, cistern_cap=None, irrigation_scale=1.0):
    cap = cistern_cap or CISTERN["cap"]
    rain = daily_rain(rain_scale, dry)
    acatch = sum(CATCH.values())
    cool_w = [max(0.0, t - 20.0) * o for t, o in zip(C.TMEAN_C, C.OCC)]
    cw = sum(cool_w[m] * C.WEEKDAYS[m] for m in range(12))
    cis, rec = CISTERN["open"] * cap / CISTERN["cap"], RECLAIM["open"]
    A = {k: 0.0 for k in ("rain_roof", "rain_canopy", "roof_loss", "runoff", "first_flush", "to_cistern", "cis_overflow", "cis_to_skid",
                          "cis_to_reclaim", "potable", "backwash", "flush", "consumed", "ww", "septic_out", "wet_rain", "wet_et",
                          "wet_out", "condensate", "irrigation", "rec_overflow", "food_rain", "food_et", "gar_rain", "gar_et",
                          "unmet_potable", "unmet_flush", "unmet_irr", "demand_potable", "demand_flush", "demand_irr")}
    min_cis, min_rec, wet_deficit, doy = cis, rec, 0.0, 0
    month_rows = []
    for m in range(12):
        kc = FOOD["kc_season"] if 3 <= m <= 9 else FOOD["kc_off"]
        irr_mm = max(0.0, kc * C.ET0_MM[m] - FOOD["eff_rain"] * C.PRECIP_MM[m] * rain_scale)
        irr_day = (irr_mm * FOOD["outdoor"] + C.ET0_MM[m] * FOOD["hoop_factor"] * FOOD["hoop"]) / 1000.0 / FOOD["drip_eff"] / C.DAYS[m] * irrigation_scale
        food_et_day = (kc * C.ET0_MM[m] * FOOD["outdoor"] + C.ET0_MM[m] * FOOD["hoop_factor"] * FOOD["hoop"]) / 1000.0 / C.DAYS[m]
        mrow = dict(month=C.MONTHS[m], rain_mm=0.0, to_cistern=0.0, potable=0.0, flush=0.0, irrigation=0.0, backup=0.0)
        for d in range(1, C.DAYS[m] + 1):
            p = rain[doy]
            doy += 1
            wd = calendar.weekday(C.YEAR, m + 1, d) < 5
            occ = C.OCC[m] if wd else 0.0
            dem_pot = sum(PEOPLE[k] * USE_L[k]["potable"] for k in PEOPLE) * occ / 1000.0
            dem_fl = sum(PEOPLE[k] * USE_L[k]["flush"] for k in PEOPLE) * occ / 1000.0
            # catchment
            gross = p / 1000.0 * acatch
            runoff = gross * RUNOFF_COEFF
            ff = min(runoff, FIRST_FLUSH_MM / 1000.0 * acatch) if p > 0 else 0.0
            A["rain_roof"] += p / 1000.0 * CATCH["roof"]
            A["rain_canopy"] += p / 1000.0 * CATCH["canopy"]
            A["roof_loss"] += gross - runoff
            A["runoff"] += runoff
            A["first_flush"] += ff
            cis += runoff - ff
            A["to_cistern"] += runoff - ff
            # potable
            draw_need = dem_pot / (1 - BACKWASH)
            draw = min(draw_need, cis)
            cis -= draw
            pot = draw * (1 - BACKWASH)
            A["cis_to_skid"] += draw
            A["potable"] += pot
            A["backwash"] += draw * BACKWASH
            A["unmet_potable"] += dem_pot - pot
            A["demand_potable"] += dem_pot
            # reclaimed tank: inflows of the day arrive first
            cond = CONDENSATE * cool_w[m] * (1 if wd else 0) / cw
            A["condensate"] += cond
            ww = pot * (1 - CONSUMED)            # flush water is added below once delivered
            # flush and irrigation from the reclaimed tank, backed up from the cistern above its reserve
            need = dem_fl + irr_day
            if rec - need < RECLAIM["low"]:
                back = min(max(0.0, cis - CISTERN["reserve"]), RECLAIM["cap"] - rec + need)
                back = max(0.0, min(back, need + RECLAIM["low"] - rec))
                cis -= back
                rec += back
                A["cis_to_reclaim"] += back
                mrow["backup"] += back
            fl = min(dem_fl, rec)
            rec -= fl
            ir = min(irr_day, rec)
            rec -= ir
            A["flush"] += fl
            A["irrigation"] += ir
            A["unmet_flush"] += dem_fl - fl
            A["unmet_irr"] += irr_day - ir
            A["demand_flush"] += dem_fl
            A["demand_irr"] += irr_day
            A["consumed"] += pot * CONSUMED
            ww += fl
            A["ww"] += ww
            sep_in = ww + draw * BACKWASH
            sep_out = max(0.0, sep_in - SEPTAGE / 365.0)
            A["septic_out"] += sep_out
            wr = p / 1000.0 * WETLAND["area"]
            we = C.ET0_MM[m] / C.DAYS[m] * WETLAND["kc"] / 1000.0 * WETLAND["area"]
            avail = sep_out + wr - we - wet_deficit
            wout = max(0.0, avail)
            wet_deficit = max(0.0, -avail)
            A["wet_rain"] += wr
            A["wet_et"] += we
            A["wet_out"] += wout
            rec += wout + cond
            if rec > RECLAIM["cap"]:
                A["rec_overflow"] += rec - RECLAIM["cap"]
                rec = RECLAIM["cap"]
            if cis > cap:
                A["cis_overflow"] += cis - cap
                cis = cap
            A["food_rain"] += p / 1000.0 * (FOOD["outdoor"] + FOOD["hoop"])
            A["food_et"] += food_et_day
            A["gar_rain"] += p / 1000.0 * GARDEN["area"]
            A["gar_et"] += C.ET0_MM[m] / C.DAYS[m] * GARDEN["kc"] / 1000.0 * GARDEN["area"]
            min_cis, min_rec = min(min_cis, cis), min(min_rec, rec)
            mrow["rain_mm"] += p
            mrow["to_cistern"] += runoff - ff
            mrow["potable"] += pot
            mrow["flush"] += fl
            mrow["irrigation"] += ir
        mrow["cistern_end"] = cis
        month_rows.append(mrow)
    r = dict(A)
    r.update(cis_open=CISTERN["open"] * cap / CISTERN["cap"], cis_close=cis, rec_open=RECLAIM["open"], rec_close=rec, min_cistern=min_cis,
             min_reclaim=min_rec, wet_pore_open=WETLAND["pore"], wet_pore_close=WETLAND["pore"] - wet_deficit, months=month_rows,
             cistern_cap=cap)
    r["septage"] = (A["ww"] + A["backwash"]) - A["septic_out"]
    r["demand"] = A["demand_potable"] + A["demand_flush"] + A["demand_irr"]
    r["delivered"] = A["potable"] + A["flush"] + A["irrigation"]
    r["unmet"] = r["demand"] - r["delivered"]
    r["food_percolation"] = A["food_rain"] + A["irrigation"] - A["food_et"]
    r["gar_in"] = A["first_flush"] + A["cis_overflow"] + A["rec_overflow"] + A["gar_rain"] + FIRE["test"]
    r["gar_infiltration"] = r["gar_in"] - A["gar_et"]
    # 10-year 24-hour storm retention, cistern assumed full
    inflow = STORM_10Y_24H_MM / 1000.0 * (acatch * RUNOFF_COEFF + GARDEN["area"])
    capacity = GARDEN["ponding_m3"] + GARDEN["gravel_m3"] + GARDEN["infil_mm_h"] * 24 / 1000.0 * GARDEN["area"]
    r["storm"] = dict(inflow_m3=inflow, capacity_m3=capacity)
    pumped = A["cis_to_skid"] + A["flush"] + A["irrigation"]
    hoop_irr = sum(C.ET0_MM) * FOOD["hoop_factor"] * FOOD["hoop"] / 1000.0 / FOOD["drip_eff"] * irrigation_scale * (A["irrigation"] / A["demand_irr"])
    out_irr = A["irrigation"] - hoop_irr
    hoop_et = sum(C.ET0_MM) * FOOD["hoop_factor"] * FOOD["hoop"] / 1000.0
    out_et = A["food_et"] - hoop_et
    fr = {"market_garden": 380.0 / 560.0, "orchard": 180.0 / 560.0}
    rain_m = sum(rain) / 1000.0
    sp = {"market_garden": dict(irr=out_irr * fr["market_garden"], rain=rain_m * 420.0, et=out_et * fr["market_garden"], soil=FOOD["soil_m3"] * 380 / 600),
          "orchard": dict(irr=out_irr * fr["orchard"], rain=rain_m * 180.0, et=out_et * fr["orchard"], soil=FOOD["soil_m3"] * 180 / 600),
          "hoophouse": dict(irr=hoop_irr, rain=0.0, et=hoop_et, soil=FOOD["soil_m3"] * 40 / 600)}
    for v in sp.values():
        v["perc"] = v["rain"] + v["irr"] - v["et"]
    r["food_split"] = sp
    r["plant_split_MWh"] = dict(
        potable=(A["cis_to_skid"] * PLANT_KWH["pump_kwh_m3"] + (PLANT_KWH["uv_w"] + PLANT_KWH["controls_w"]) / 2 * 8.76) / 1000.0,
        reclaim=((A["flush"] + A["irrigation"]) * PLANT_KWH["pump_kwh_m3"] + (PLANT_KWH["uv_w"] + PLANT_KWH["controls_w"]) / 2 * 8.76) / 1000.0,
        wetland=A["septic_out"] * PLANT_KWH["wetland_kwh_m3"] / 1000.0)
    r["plant_MWh"] = (pumped * PLANT_KWH["pump_kwh_m3"] + A["septic_out"] * PLANT_KWH["wetland_kwh_m3"]
                      + (PLANT_KWH["uv_w"] + PLANT_KWH["controls_w"]) * 8.76) / 1000.0
    return r


def populate(D, r, energy_supply=True, food_twins=None):
    yr = "total over the operating year"
    sim = "daily water balance over 365 days (water_model.py)"
    site = D.twin("site", "process", "Campus site, 0.5 ha parcel (container for on-site assets)", "Campus site 0.5 ha", SYS)
    bld = D.twin("building", "output", "Campus building, 3,400 m2 GFA: taps, showers, kitchenette, bottle fillers and dual-plumbed toilets",
                 "Campus building", SYS, parent=site)
    roof = D.twin("roof", "input", "Building roof membrane, gutters and downpipes, 1,700 m2 catchment (PV modules above it)", "Building roof catchment", SYS, parent=bld)
    can = D.twin("canopy-pv", "input", "Parking canopy roof and gutter, 160 m2 catchment", "Parking canopy catchment", SYS, parent=site)
    ffd = D.twin("first-flush", "process", "First-flush diverters and vortex pre-filter on the rainwater mains", "First-flush & pre-filter", SYS, parent=site)
    cis = D.twin("cistern", "process", f"Rainwater cistern, {CISTERN['cap']:.0f} m3, concrete, below the plaza", "Rainwater cistern", SYS, parent=site)
    skid = D.twin("potable-skid", "process", "Potable treatment skid: 5 and 1 micron filters, carbon, UV, residual chlorine", "Potable treatment skid", SYS, parent=bld)
    sep = D.twin("septic-tank", "process", "Two-chamber primary settling (septic) tank, 15 m3", "Primary settling tank", SYS, parent=site)
    wet = D.twin("wetland", "process", "Vertical-flow treatment wetland, 250 m2, planted gravel bed 0.8 m deep", "Treatment wetland", SYS, parent=site)
    rec = D.twin("reclaim-plant", "process", "Reclaimed-water plant: sand filter, UV and 20 m3 reclaimed-water tank", "Reclaimed water tank & UV", SYS, parent=site)
    food = None if food_twins else D.twin("food-beds", "output", "Food-growing beds, orchard and hoophouse, 600 m2, drip irrigated", "Food beds & orchard", SYS, parent=site)
    gar = D.twin("rain-garden", "output", "Bioretention rain garden, 300 m2, 0.3 m ponding over 0.75 m gravel storage", "Rain garden", SYS, parent=site)
    fire = D.twin("fire-system", "process", "Wet-pipe fire sprinkler and standpipe system", "Fire sprinkler system", SYS, parent=bld)
    hp = D.twin("heat-pumps", "input", "Outdoor-air cooling coil of the heat pump plant (condensate drain)", "Cooling coil condensate", SYS, parent=bld)
    main = D.twin("fire-main", "input", "Municipal water main, dedicated fire service connection (off site)", "Municipal fire main", SYS, onsite=False)
    haul = D.twin("septage", "output", "Septage hauler and municipal treatment works (off site)", "Septage haulage", SYS, onsite=False)
    D.set_site(site)
    c = lambda **k: dict(dict(basis="calculated", method=sim, timeBasis=yr), **k)
    D.stock(cis, "cistern_water", "rainwater stored in the cistern", "Stored rainwater", r["cis_open"], r["cis_close"], SU, SYS,
            basis="calculated", method=sim + "; opening level 90 m3 (assumption)", timeBasis="opening 2027-01-01, closing 2027-12-31",
            capacity="%.0f m3; lowest level in the year %.1f m3" % (r["cistern_cap"], r["min_cistern"]))
    D.stock(rec, "reclaim_water", "treated water stored in the reclaimed-water tank", "Stored reclaimed water", r["rec_open"], r["rec_close"], SU, SYS,
            basis="calculated", method=sim + "; opening level 10 m3 (assumption)", timeBasis="opening 2027-01-01, closing 2027-12-31", capacity="20 m3")
    D.stock(sep, "septic_volume", "water and sludge held in the settling tank", "Tank contents", 15.0, 15.0, SU, SYS, basis="assumption",
            method="tank runs full; sludge removed equals sludge accumulated over the year", timeBasis="opening 2027-01-01, closing 2027-12-31", capacity="15 m3")
    D.stock(wet, "wetland_pore_water", "pore water held in the wetland bed", "Pore water", r["wet_pore_open"], r["wet_pore_close"], SU, SYS,
            basis="calculated", method="250 m2 x 0.8 m x 0.35 porosity; drawdown when evapotranspiration exceeds inflow", timeBasis="opening 2027-01-01, closing 2027-12-31")
    if food:
        D.stock(food, "soil_water", "plant-available water in the root zone", "Root-zone water", FOOD["soil_m3"], FOOD["soil_m3"], SU, SYS, basis="assumption",
                method="600 m2 x 0.30 m x 0.25; assumed equal at the start and end of the year", timeBasis="opening 2027-01-01, closing 2027-12-31")
    D.stock(fire, "fire_pipe_water", "water held in the wet-pipe sprinkler system", "Water in pipes", FIRE["pipe_m3"], FIRE["pipe_m3"], SU, SYS, basis="assumption",
            method="pipework volume estimate", timeBasis="opening 2027-01-01, closing 2027-12-31")
    rainm = "station monthly normals x catchment area, synthetic daily pattern"
    D.exchange(roof, "rain-roof", "inflow", "rain falling on the building roof", "Rain on roof", r["rain_roof"], FU, SYS, **c(method=rainm))
    D.exchange(can, "rain-canopy", "inflow", "rain falling on the parking canopy", "Rain on canopy", r["rain_canopy"], FU, SYS, **c(method=rainm))
    sh = CATCH["roof"] / sum(CATCH.values())
    D.exchange(roof, "roof-loss", "outflow", "roof wetting, splash and evaporation loss", "Wetting & evaporation", r["roof_loss"] * sh, FU, SYS, **c(basis="assumption", method="10 % of rain on the catchment"))
    D.exchange(can, "canopy-loss", "outflow", "canopy wetting, splash and evaporation loss", "Wetting & evaporation", r["roof_loss"] * (1 - sh), FU, SYS, **c(basis="assumption", method="10 % of rain on the catchment"))
    D.flow(roof, ffd, "runoff_roof", "roof runoff to the rainwater main", "Roof runoff", r["runoff"] * sh, FU, SYS, **c(method="rain x 0.90 runoff coefficient"))
    D.flow(can, ffd, "runoff_canopy", "canopy runoff to the rainwater main", "Canopy runoff", r["runoff"] * (1 - sh), FU, SYS, **c(method="rain x 0.90 runoff coefficient"))
    D.flow(ffd, cis, "to_cistern", "filtered rainwater to the cistern", "Rainwater to cistern", r["to_cistern"], FU, SYS, **c())
    D.flow(ffd, gar, "first_flush", "first-flush water diverted to the rain garden", "First flush", r["first_flush"], FU, SYS, **c(method="0.5 mm per wet day"))
    D.flow(cis, skid, "cistern_to_skid", "rainwater drawn for potable treatment", "Raw rainwater", r["cis_to_skid"], FU, SYS, **c())
    D.flow(cis, rec, "cistern_backup", "rainwater backup to the reclaimed-water tank", "Rainwater backup", r["cis_to_reclaim"], FU, SYS, **c(method=sim + "; only when the cistern holds more than 30 m3"))
    D.flow(cis, gar, "cistern_overflow", "cistern overflow to the rain garden", "Cistern overflow", r["cis_overflow"], FU, SYS, **c())
    D.flow(skid, bld, "potable", "potable water to taps, showers, kitchenette and bottle fillers", "Potable water", r["potable"], FU, SYS,
           **c(method="litres per person-day x person-days (assumption): students 5, staff 11, visitors 3"))
    D.flow(skid, sep, "backwash", "filter backwash to the settling tank", "Filter backwash", r["backwash"], FU, SYS, **c(basis="assumption", method="3 % of treated throughput"))
    D.flow(rec, bld, "flush", "reclaimed water to toilets and urinals", "Toilet flushing", r["flush"], FU, SYS,
           **c(method="litres per person-day x person-days (assumption): students 7, staff 9, visitors 5"))
    irr_flows = []
    if food:
        D.flow(rec, food, "irrigation", "reclaimed water to drip irrigation", "Drip irrigation", r["irrigation"], FU, SYS,
               **c(method="monthly crop coefficient x ET0 less 75 % of rain, 560 m2 outdoors + 40 m2 hoophouse, drip efficiency 0.9"))
        irr_flows.append(f"{D.K}_f_irrigation")
    else:
        for k, tw in food_twins.items():
            v, nm = r["food_split"][k], k.replace("_", " ")
            D.stock(tw, f"soil_water_{k}", f"plant-available water in the {nm} root zone", "Root-zone water", v["soil"], v["soil"], SU, SYS, basis="assumption",
                    method="area x 0.30 m x 0.25; assumed equal at the start and end of the year", timeBasis="opening 2027-01-01, closing 2027-12-31")
            D.flow(rec, tw, f"irrigation_{k}", f"reclaimed water for drip irrigation of the {nm}", "Drip irrigation", v["irr"], FU, SYS,
                   **c(method="monthly crop coefficient x ET0 less 75 % of rain, drip efficiency 0.9; outdoor need split by area"))
            irr_flows.append(f"{D.K}_f_irrigation_{k}")
            if v["rain"]:
                D.exchange(tw, f"rain-{k}", "inflow", f"rain falling on the {nm}" + (" (including run-off from the hoophouse cover)" if k == "market_garden" else ""), "Rain on food land", v["rain"], FU, SYS, **c(method=rainm))
            D.exchange(tw, f"et-{k}", "outflow", f"crop evapotranspiration from the {nm}", "Crop evapotranspiration", v["et"], FU, SYS, **c(method="crop coefficient x ET0 x area"))
            D.exchange(tw, f"percolation-{k}", "outflow", f"deep percolation below the {nm} root zone", "Deep percolation", v["perc"], FU, SYS, **c(basis="closure", method="rain + irrigation - evapotranspiration"))
    D.flow(rec, gar, "reclaim_overflow", "surplus treated water to the rain garden for infiltration", "Surplus treated water", r["rec_overflow"], FU, SYS, **c())
    D.flow(bld, sep, "wastewater", "wastewater from fixtures and toilets", "Wastewater", r["ww"], FU, SYS, **c(method="95 % of potable water plus all flush water"))
    D.exchange(bld, "consumed", "outflow", "water drunk, evaporated or carried away, not returned to drain", "Consumed & evaporated", r["consumed"], FU, SYS, **c(basis="assumption", method="5 % of potable water"))
    D.flow(sep, wet, "settled", "settled wastewater dosed to the wetland", "Settled wastewater", r["septic_out"], FU, SYS, **c())
    D.flow(sep, haul, "septage", "sludge and scum pumped out and hauled off site", "Septage", r["septage"], FU, SYS, **c(method="pump-out allowance of 3 m3/yr, accrued only on days with inflow"))
    D.exchange(wet, "rain-wetland", "inflow", "rain falling on the wetland", "Rain on wetland", r["wet_rain"], FU, SYS, **c(method=rainm))
    D.exchange(wet, "et-wetland", "outflow", "evapotranspiration from the wetland", "Evapotranspiration", r["wet_et"], FU, SYS, **c(method="ET0 x 1.1 x 250 m2"))
    D.flow(wet, rec, "wetland_effluent", "wetland effluent to sand filter, UV and reclaimed-water tank", "Wetland effluent", r["wet_out"], FU, SYS, **c())
    D.flow(hp, rec, "condensate", "cooling-coil condensate to the reclaimed-water tank", "Condensate", r["condensate"], FU, SYS, **c(basis="assumption",
           method="2.5 m3/s outdoor air x 5 g/kg moisture removed x about 880 occupied cooling hours, rounded to 50 m3"))
    D.exchange(hp, "air-moisture", "inflow", "moisture condensed out of outdoor air", "Moisture from air", r["condensate"], FU, SYS, **c(basis="closure", method="equals condensate collected"))
    if food:
        D.exchange(food, "rain-food", "inflow", "rain falling on the food-growing land", "Rain on food land", r["food_rain"], FU, SYS, **c(method=rainm))
        D.exchange(food, "et-food", "outflow", "crop evapotranspiration", "Crop evapotranspiration", r["food_et"], FU, SYS, **c(method="crop coefficient x ET0 x area"))
        D.exchange(food, "percolation-food", "outflow", "deep percolation below the root zone to groundwater", "Deep percolation", r["food_percolation"], FU, SYS, **c(basis="closure", method="rain + irrigation - evapotranspiration"))
    D.exchange(gar, "rain-garden", "inflow", "rain falling on the rain garden", "Rain on rain garden", r["gar_rain"], FU, SYS, **c(method=rainm))
    D.exchange(gar, "et-garden", "outflow", "evapotranspiration from the rain garden", "Evapotranspiration", r["gar_et"], FU, SYS, **c(method="ET0 x 1.0 x 300 m2"))
    D.exchange(gar, "infiltration-garden", "outflow", "infiltration from the rain garden to groundwater", "Infiltration to ground", r["gar_infiltration"], FU, SYS, **c(basis="closure", method="inflows - evapotranspiration"))
    D.flow(main, fire, "fire_test", "municipal water for fire-system testing and flushing", "Fire test water", FIRE["test"], FU, SYS, basis="assumption",
           method="annual main-drain and flow tests, estimate", timeBasis=yr)
    D.flow(fire, gar, "fire_test_drain", "fire-test water discharged to the rain garden", "Fire test discharge", FIRE["test"], FU, SYS, basis="assumption", method="equals test water drawn", timeBasis=yr)
    D.unresolved("fire-event", fire, "inflow", SYS, "municipal water drawn during an actual fire", FU, "event-based, not an annual quantity; depends on the fire code demand and hydrant flow test",
                 "none: fire suppression is excluded from the goal by the brief")
    D.unresolved("storm-overflow", gar, "outflow", SYS, "overflow to the public storm sewer in storms beyond the 10-year, 24-hour event", FU,
                 "needs event-based design-storm modelling with local rainfall statistics", "site stormwater discharge is untested beyond the single storm check")
    D.unresolved("other-surfaces", site, "inflow", SYS, "rain, evapotranspiration, infiltration and runoff on the 2,150 m2 of paving and native landscape not connected to the water system", FU,
                 "these surfaces neither supply nor draw on the water system; no hydrological model of them was built", "whole-site hydrological balance is incomplete; the water-supply balance is not affected")
    if energy_supply:
        swb = D.twin("switchboard", "input", "Main switchboard (energy system) supplying the water plant", "Main switchboard", "energy", parent=bld)
        D.flow(swb, skid, "el_water", "electricity for water pumping, UV and controls", "Water plant electricity", r["plant_MWh"], "MWh/year", "energy",
               basis="calculated", method="pumped volume x 0.22 kWh/m3 + wetland dosing 0.30 kWh/m3 + 220 W UV and controls", timeBasis=yr)
        D.exchange(skid, "plant-heat", "outflow", "pump work and UV dissipated as heat", "Dissipated heat", r["plant_MWh"], "MWh/year", "energy",
                   basis="closure", method="all electricity ends as heat", timeBasis=yr)
    K = D.K
    D.kpi(id="W1", name="share of annual non-fire water demand met from on-site sources (goal: 100 %)", kind="goal",
          num=[f"{K}_f_potable", f"{K}_f_flush"] + irr_flows, denConst=round(r["demand"], 6), op=">=", target=1.0,
          reported=round(r["delivered"] / r["demand"], 6), unit="ratio",
          definition="Water delivered to potable fixtures, toilets and irrigation from rainwater, reclaimed water and condensate, divided by the simulated demand for those uses. Boundary: the 0.5 ha parcel; period: one year; municipal water is allowed only for fire suppression.")
    D.kpi(id="W2", name="municipal water used for anything other than fire suppression", kind="goal", reported=0.0, op="<=", target=0.0, unit=FU,
          definition="There is no pipe from the municipal main to any asset except the fire sprinkler system; build.py tests this on the flow list (check I14).")
    return dict(site=site, building=bld, skid=skid, food=food, wetland=wet, reclaim=rec, garden=gar, cistern=cis)
