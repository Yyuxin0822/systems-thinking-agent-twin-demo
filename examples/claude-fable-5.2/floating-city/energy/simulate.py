"""Hourly energy balance for the floating-city energy system (synthetic year, 8,760 h).
All weather/load time series are SYNTHETIC shapes scaled to cited or assumed annual totals.
Units: MWh (electric) and MWh_th (thermal) per hour unless noted."""
import json, math, os, random, sys

POP = 12000
SITE_M2 = 63000.0
GFA = 189000.0            # assumption: FAR 3.0 (50 % coverage x 6 levels avg)
NONRES_SHARE = 0.30

WATER = json.load(open('water_results.json'))['S_selected']

WASTE = json.load(open('waste_results.json'))['W_selected'] if os.path.exists('waste_results.json') else None

FOODR = json.load(open('food_results.json'))['F_selected']['energy'] if os.path.exists('food_results.json') else None

MATR = json.load(open('materials_results.json'))['M_selected']['kpi'] if os.path.exists('materials_results.json') else None

WFLEX = (WATER['energy']['desal'] + WATER['energy']['purification']) / WATER['kpi']['electricity_MWh']
ACC = json.load(open('materials_results.json'))['M_selected']['electricity']['accretion'] if os.path.exists('materials_results.json') else 0.0

BASE = dict(
    integrated_controls=True, water_flex_share=WFLEX, acc_mwh=ACC,   # integration: CHP heat priority in the tank; desalination, purification and accretion run in surplus hours
    mat_mwh=MATR['electricity_MWh'] if MATR else 0.0,   # workshop, mineral works and accretion frames (coupled materials system)
    gh_mwh=FOODR['greenhouse_e'] if FOODR else 0.0, hub_mwh=(FOODR['hub'] + FOODR['boats']) if FOODR else 0.0,
    gh_heat_mwh=FOODR['greenhouse_heat'] if FOODR else 0.0,   # greenhouse and food-hub loads (coupled food system)
    chp_e_mwh=WASTE['annual']['chp_e'] if WASTE else 0.0, chp_heat_mwh=WASTE['annual']['heat_export'] if WASTE else 0.0,
    waste_mwh=WASTE['kpi']['electricity_MWh'] if WASTE else 0.0,   # biogas CHP output and resource-centre load (coupled waste system)
    # generation
    pv_plat_mwp=5.29, fpv_mwp=10.0, wind_mw=8.0,
    pv_yield=1200.0,          # kWh/kWp/yr, near-horizontal, Busan (Kim et al. 1,193.5)
    wind_cf=0.30,             # assumption
    fpv_cable_loss=0.01, wind_cable_loss=0.03,
    # storage
    bess_mwh=40.0, bess_mw=10.0, bess_eta=0.95, bess_min=0.10,
    hot_mwh=69.8, cold_mwh=27.9, hp_hot_cap=8.0, hp_cold_cap=7.0,
    cop_hot=3.3, cop_cold=6.0,
    net_loss=0.05, tank_loss_h=0.0002,
    dist_loss=0.03, grid_mw=12.0,
    # demand (annual)
    plug_res_kwh_cap=950.0, plug_nonres_kwh_m2=60.0,
    cool_kwhth_m2=35.0, heat_kwhth_m2=25.0,
    dhw_l_cap_d=40.0, dhw_dt=40.0,
    water_m3=WATER['kpi']['total_demand'], water_mwh=WATER['kpi']['electricity_MWh'],
    mob_kwh_cap=250.0, plat_mwh=1000.0,
    demand_mult=1.0, seed=7,
)

MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
SEASON = {12: 'w', 1: 'w', 2: 'w', 3: 'sp', 4: 'sp', 5: 'sp', 6: 'su', 7: 'su', 8: 'su', 9: 'a', 10: 'a', 11: 'a'}
PV_SEASON_DAILY = {'sp': 5.33, 'su': 5.29, 'a': 3.67, 'w': 3.25}   # profilesolar / NASA POWER seasonal shape
COOL_M = [0, 0, 0, 0, .05, .15, .30, .32, .15, .03, 0, 0]
HEAT_M = [.26, .21, .13, .04, 0, 0, 0, 0, 0, .02, .10, .24]
DHW_M = [1.12, 1.12, 1.08, 1.0, .95, .88, .85, .85, .9, 1.0, 1.08, 1.12]
WIND_M = [1.25, 1.2, 1.1, 1.0, .9, .85, .85, .9, .95, 1.0, 1.1, 1.2]  # assumed winter-monsoon seasonality
PLUG_H = [.55, .5, .48, .47, .48, .55, .8, 1.0, 1.1, 1.15, 1.15, 1.15, 1.15, 1.15, 1.15, 1.15, 1.2, 1.35, 1.5, 1.55, 1.45, 1.25, .95, .7]
COOL_H = [.4, .35, .3, .3, .3, .35, .5, .7, .9, 1.1, 1.3, 1.5, 1.65, 1.75, 1.8, 1.75, 1.6, 1.45, 1.3, 1.15, 1.0, .8, .6, .5]
HEAT_H = [1.0, 1.0, 1.0, 1.05, 1.15, 1.35, 1.5, 1.45, 1.2, 1.0, .85, .75, .7, .7, .7, .75, .9, 1.1, 1.25, 1.3, 1.25, 1.15, 1.05, 1.0]
DHW_H = [.2, .15, .15, .15, .3, .9, 1.9, 2.2, 1.6, 1.0, .8, .8, .9, .8, .7, .7, .8, 1.1, 1.6, 2.0, 1.9, 1.5, .9, .4]
MOB_H = [.5, .5, .5, .5, .5, .5, .5, .6, .8, 1.2, 1.9, 2.1, 2.1, 2.1, 2.0, 1.8, 1.2, .8, .6, .5, .5, .5, .5, .5]


def calendar():
    out = []
    doy = 0
    for m, nd in enumerate(MONTH_DAYS, 1):
        for d in range(nd):
            for h in range(24):
                out.append((m, doy, h))
            doy += 1
    return out


def shape(cal, month_w, hour_w, total):
    """Distribute an annual total by month weights (fractions of year or relative daily levels) and hourly shape."""
    hsum = sum(hour_w)
    raw = [month_w[m - 1] * hour_w[h] / hsum for (m, d, h) in cal]
    s = sum(raw)
    return [total * r / s for r in raw]


def month_frac_to_daily(w):
    return [w[i] / MONTH_DAYS[i] for i in range(12)]


def solar_unit(cal, rng, annual_yield):
    lat = math.radians(35.1)
    raw = []
    kt_day = {}
    for (m, d, h) in cal:
        if d not in kt_day:
            kt_day[d] = min(1.0, max(0.12, rng.betavariate(2.2, 1.3)))
        decl = math.radians(23.45) * math.sin(2 * math.pi * (284 + d + 1) / 365)
        ha = math.radians(15 * (h + 0.5 - 12))
        sinel = math.sin(lat) * math.sin(decl) + math.cos(lat) * math.cos(decl) * math.cos(ha)
        raw.append(max(sinel, 0) ** 1.2 * kt_day[d])
    # rescale each season to the cited seasonal daily-output ratios, then to the annual yield
    tot = {}; days = {}
    for (m, d, h), r in zip(cal, raw):
        s = SEASON[m]; tot[s] = tot.get(s, 0) + r
    for m, nd in enumerate(MONTH_DAYS, 1):
        days[SEASON[m]] = days.get(SEASON[m], 0) + nd
    target = {s: PV_SEASON_DAILY[s] * days[s] for s in days}
    tsum = sum(target.values())
    out = [r / tot[SEASON[m]] * target[SEASON[m]] / tsum * annual_yield for (m, d, h), r in zip(cal, raw)]
    return out  # MWh per MWp per hour


def wind_unit(cal, rng, cf):
    # AR(1) wind speed, simple power curve (cut-in 3, rated 12, cut-out 25 m/s), bisection on mean speed to hit CF
    z = []; x = 0.0
    for _ in cal:
        x = 0.97 * x + math.sqrt(1 - 0.97 ** 2) * rng.gauss(0, 1)
        z.append(x)

    def series(vmean):
        out = []
        for (m, d, h), zz in zip(cal, z):
            v = max(0.0, vmean * WIND_M[m - 1] * math.exp(0.5 * zz - 0.125))
            if v < 3 or v > 25: p = 0.0
            elif v >= 12: p = 1.0
            else: p = (v ** 3 - 27) / (12 ** 3 - 27)
            out.append(p)
        return out
    lo, hi = 3.0, 14.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if sum(series(mid)) / len(cal) < cf: lo = mid
        else: hi = mid
    return series((lo + hi) / 2), (lo + hi) / 2


def run(**over):
    p = dict(BASE); p.update(over)
    rng = random.Random(p['seed'])
    cal = calendar()
    n = len(cal)
    k = p['demand_mult']
    plug_tot = (p['plug_res_kwh_cap'] * POP + p['plug_nonres_kwh_m2'] * GFA * NONRES_SHARE) / 1000 * k
    cool_tot = p['cool_kwhth_m2'] * GFA / 1000 * k
    heat_tot = p['heat_kwhth_m2'] * GFA / 1000 * k
    dhw_tot = POP * p['dhw_l_cap_d'] * 365 * 4.186 * p['dhw_dt'] / 3600 / 1000 * k   # kg*kJ/kgK*K -> kWh -> MWh
    water_m3 = p['water_m3'] * k
    water_tot = p['water_mwh'] * k   # from simulate_water.py (coupled water system)
    mob_tot = p['mob_kwh_cap'] * POP / 1000 * k
    plat_tot = p['plat_mwh']

    ones = [1.0] * 12
    plug = shape(cal, ones, PLUG_H, plug_tot)
    cool = shape(cal, month_frac_to_daily(COOL_M), COOL_H, cool_tot)
    heat = shape(cal, month_frac_to_daily(HEAT_M), HEAT_H, heat_tot + p['gh_heat_mwh'])
    dhw = shape(cal, DHW_M, DHW_H, dhw_tot)
    water = [water_tot / n] * n
    mob = shape(cal, ones, MOB_H, mob_tot)
    plat = [plat_tot / n] * n

    su = solar_unit(cal, rng, p['pv_yield'])
    wu, vmean = wind_unit(cal, rng, p['wind_cf']) if p['wind_mw'] > 0 else ([0.0] * n, None)

    A = dict.fromkeys(['pv_plat', 'fpv_gross', 'fpv_loss', 'wind_gross', 'wind_loss', 'plug', 'water', 'mob', 'plat',
                       'hp_hot_e', 'hp_cold_e', 'q_hot_made', 'q_hot_out', 'q_hot_deliv', 'q_hot_netloss', 'q_hot_tankloss',
                       'q_cold_made', 'q_cold_out', 'q_cold_deliv', 'q_cold_netgain', 'q_cold_tankgain',
                       'chp_e', 'chp_heat', 'chp_heat_dump', 'waste', 'gh_e', 'hub_e', 'mat_e', 'dist_loss', 'bess_ch', 'bess_dis', 'bess_loss', 'imp', 'exp', 'curt', 'unmet_hot', 'unmet_cold'], 0.0)
    soc = 0.5 * p['bess_mwh']; hot = 0.5 * p['hot_mwh']; cold = 0.5 * p['cold_mwh']
    soc0, hot0, cold0 = soc, hot, cold
    dl = p['dist_loss']
    peak = dict(load=0.0, imp=0.0, exp=0.0, gen=0.0, hp_hot=0.0, hp_cold=0.0)
    monthly = [dict(gen=0.0, load=0.0, imp=0.0, exp=0.0) for _ in range(12)]
    for i, (m, d, h) in enumerate(cal):
        g_pl = p['pv_plat_mwp'] * su[i]
        g_f = p['fpv_mwp'] * su[i]; g_w = p['wind_mw'] * wu[i]
        g_chp = p['chp_e_mwh'] / n; w_load = p['waste_mwh'] * k / n; f_gh = p['gh_mwh'] / n; f_hub = p['hub_mwh'] / n; f_mat = p['mat_mwh'] / n
        gen = g_pl + g_f * (1 - p['fpv_cable_loss']) + g_w * (1 - p['wind_cable_loss']) + g_chp
        ic = p['integrated_controls']
        flex_d = (water_tot * p['water_flex_share'] + p['acc_mwh']) / 365 if ic else 0.0
        wsh = water_tot * p['water_flex_share'] / (water_tot * p['water_flex_share'] + p['acc_mwh']) if ic else 0.0
        if h == 0: rem = flex_d
        maxp = flex_d / 24 * 3
        must_f = min(maxp, max(0.0, rem - maxp * (23 - h)))
        w_fix = water[i] * (1 - p['water_flex_share']) if ic else water[i]; m_fix = f_mat - (p['acc_mwh'] / n if ic else 0.0)
        nonflex = plug[i] + w_fix + mob[i] + plat[i] + w_load + f_gh + f_hub + m_fix + must_f
        # --- hot side
        hot -= hot * p['tank_loss_h']; A['q_hot_tankloss'] += hot / (1 - p['tank_loss_h']) * p['tank_loss_h']
        h_chp = min(p['chp_heat_mwh'] / n, p['hot_mwh'] - hot); hot += h_chp; A['chp_heat'] += h_chp; A['chp_heat_dump'] += p['chp_heat_mwh'] / n - h_chp
        dem_h = heat[i] + dhw[i]; out_h = dem_h / (1 - p['net_loss'])
        must_h = min(p['hp_hot_cap'], max(0.0, out_h - hot))
        # --- cold side (cold = stored cooling energy)
        cold -= cold * p['tank_loss_h']; A['q_cold_tankgain'] += cold / (1 - p['tank_loss_h']) * p['tank_loss_h']
        out_c = cool[i] / (1 - p['net_loss'])
        must_c = min(p['hp_cold_cap'], max(0.0, out_c - cold))
        e_must = must_h / p['cop_hot'] + must_c / p['cop_cold']
        surplus = gen - (nonflex + e_must) * (1 + dl)
        extra_h = extra_c = extra_f = 0.0
        if surplus > 0:
            extra_f = max(0.0, min(maxp - must_f, rem - must_f, surplus / (1 + dl))); surplus -= extra_f * (1 + dl)
            reserve = p['chp_heat_mwh'] / n * 24 if ic else 0.0     # keep a day of CHP heat headroom in the tank
            room_h = p['hot_mwh'] - reserve - (hot + must_h - out_h)
            extra_h = max(0.0, min(p['hp_hot_cap'] - must_h, room_h, surplus / (1 + dl) * p['cop_hot']))
            surplus -= extra_h / p['cop_hot'] * (1 + dl)
            room_c = p['cold_mwh'] - (cold + must_c - out_c)
            extra_c = max(0.0, min(p['hp_cold_cap'] - must_c, room_c, max(surplus, 0) / (1 + dl) * p['cop_cold']))
        qh = must_h + extra_h; qc = must_c + extra_c
        served_h = min(out_h, hot + qh); served_c = min(out_c, cold + qc)
        A['unmet_hot'] += out_h - served_h; A['unmet_cold'] += out_c - served_c
        hot += qh - served_h; cold += qc - served_c
        eh = qh / p['cop_hot']; ec = qc / p['cop_cold']
        ef = must_f + extra_f; rem -= ef; w_i = w_fix + ef * wsh; m_i = m_fix + ef * (1 - wsh)
        deliv = nonflex + extra_f + eh + ec
        loss = deliv * dl
        net = gen - deliv - loss
        ch = dis = imp = exp = curt = 0.0
        if net >= 0:
            ch = min(net, p['bess_mw'], (p['bess_mwh'] - soc) / p['bess_eta'])
            soc += ch * p['bess_eta']; A['bess_loss'] += ch * (1 - p['bess_eta'])
            exp = min(net - ch, p['grid_mw']); curt = net - ch - exp
        else:
            dis = min(-net, p['bess_mw'], (soc - p['bess_min'] * p['bess_mwh']) * p['bess_eta'])
            soc -= dis / p['bess_eta']; A['bess_loss'] += dis / p['bess_eta'] - dis
            imp = -net - dis
        # curtailment is taken at the floating PV array (first to be curtailed)
        for key, v in (('pv_plat', g_pl), ('fpv_gross', g_f), ('fpv_loss', g_f * p['fpv_cable_loss']), ('wind_gross', g_w),
                       ('wind_loss', g_w * p['wind_cable_loss']), ('plug', plug[i]), ('water', w_i), ('mob', mob[i]),
                       ('plat', plat[i]), ('chp_e', g_chp), ('waste', w_load), ('gh_e', f_gh), ('hub_e', f_hub), ('mat_e', m_i), ('hp_hot_e', eh), ('hp_cold_e', ec), ('q_hot_made', qh), ('q_hot_out', served_h),
                       ('q_hot_deliv', served_h * (1 - p['net_loss'])), ('q_hot_netloss', served_h * p['net_loss']),
                       ('q_cold_made', qc), ('q_cold_out', served_c), ('q_cold_deliv', served_c * (1 - p['net_loss'])),
                       ('q_cold_netgain', served_c * p['net_loss']), ('dist_loss', loss), ('bess_ch', ch), ('bess_dis', dis),
                       ('imp', imp), ('exp', exp), ('curt', curt)):
            A[key] += v
        mm = monthly[m - 1]; mm['gen'] += gen; mm['load'] += deliv + loss; mm['imp'] += imp; mm['exp'] += exp
        peak['load'] = max(peak['load'], deliv + loss); peak['imp'] = max(peak['imp'], imp)
        peak['exp'] = max(peak['exp'], exp); peak['gen'] = max(peak['gen'], gen)
        peak['hp_hot'] = max(peak['hp_hot'], qh); peak['hp_cold'] = max(peak['hp_cold'], qc)
    A.update(soc0=soc0, soc1=soc, hot0=hot0, hot1=hot, cold0=cold0, cold1=cold)
    demand = dict(gh_heat=p['gh_heat_mwh'], plug=plug_tot, cool_th=cool_tot, heat_th=heat_tot, dhw_th=dhw_tot, water=water_tot, water_m3=water_m3,
                  mob=mob_tot, plat=plat_tot)
    consumption = A['plug'] + A['water'] + A['mob'] + A['plat'] + A['waste'] + A['gh_e'] + A['hub_e'] + A['mat_e'] + A['hp_hot_e'] + A['hp_cold_e']
    kpi = dict(
        consumption_end_use=consumption,
        generation_gross=A['pv_plat'] + A['fpv_gross'] + A['wind_gross'] + A['chp_e'],
        net_export=A['exp'] - A['imp'],
        net_positive_ratio=A['exp'] / A['imp'] if A['imp'] else None,
        net_surplus_share_of_consumption=(A['exp'] - A['imp']) / consumption,
        self_sufficiency=1 - A['imp'] / (consumption + A['dist_loss']),
        bess_cycles=A['bess_dis'] / p['bess_eta'] / (p['bess_mwh'] * (1 - p['bess_min'])),
        kwh_per_capita=consumption * 1000 / POP,
        wind_mean_speed_param=vmean,
    )
    return dict(params=p, annual=A, demand=demand, peak=peak, monthly=monthly, kpi=kpi)


if __name__ == '__main__':
    WS = json.load(open('water_results.json'))['S_dry_stress']['kpi']   # dry-year water electricity for the stress case
    ST = dict(pv_yield=1080.0, wind_cf=0.25, demand_mult=1.15, seed=11, water_mwh=WS['electricity_MWh'] / 1.15, water_m3=WS['total_demand'] / 1.15)
    B0 = dict(wind_mw=6.0, fpv_mwp=9.0, hp_hot_cap=6.0)
    out = {}
    out['R_selected'] = run()
    out['R_stress'] = run(**ST)
    out['B0_initial'] = run(**B0)
    out['B0_initial_stress'] = run(**B0, **ST)
    out['A_pv_only'] = run(wind_mw=0.0, fpv_mwp=27.5)
    out['R_bess20'] = run(bess_mwh=20.0, bess_mw=5.0)
    out['R_no_thermal_shift'] = run(hot_mwh=6.0, cold_mwh=3.0)
    out['R_seed2'] = run(seed=23)
    out['R_wind_outage_year'] = run(wind_mw=0.0)
    out['R_without_integrated_controls'] = run(integrated_controls=False)
    json.dump(out, open(sys.argv[1], 'w'), indent=1)
    for kname, r in out.items():
        a, q = r['annual'], r['kpi']
        print(f"{kname:20s} cons {q['consumption_end_use']:8.0f} gen {q['generation_gross']:8.0f} imp {a['imp']:7.0f} exp {a['exp']:7.0f} "
              f"curt {a['curt']:6.0f} net {q['net_export']:7.0f} SS {q['self_sufficiency']:.3f} cyc {q['bess_cycles']:.0f} "
              f"pkImp {r['peak']['imp']:.1f} pkExp {r['peak']['exp']:.1f} unmet {a['unmet_hot']+a['unmet_cold']:.1f} kWh/cap {q['kwh_per_capita']:.0f}")
