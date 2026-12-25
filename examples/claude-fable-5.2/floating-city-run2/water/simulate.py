#!/usr/bin/env python3
"""Daily water simulation and sizing for the floating city (run 2, water only).

6.3 ha of platforms, 12,000 people, assumed moored in Busan North Port (same setting, areas, people and
water demand as the energy design in ../energy, which is read but never changed).
Run:  python3 simulate.py   -> writes results.json next to this file.
Needs Python 3 and numpy. The random rain series uses a fixed seed, so the output is repeatable.
Every number marked ASSUMPTION is a design assumption; EVIDENCE lines cite a source in ledger.json.
"""
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
MONTH = np.repeat(np.arange(12), DAYS)
N = 365

P = dict(
    # ---------------- site and people (as in the energy design) ----------------
    people=12000, platform_m2=63000.0,
    roof_m2=31500.0,            # half the platforms are under roofs (energy design)
    canopy_m2=7000.0,           # promenade and berth canopies (energy design)
    garden_m2=6300.0,           # ASSUMPTION rain gardens and planted deck, 10 % of the platforms
    # open paved deck = platform - roofs - canopies - gardens (canopies shelter part of the deck)
    # ---------------- climate ----------------
    # EVIDENCE Busan 1991-2020 normals (Korea Meteorological Administration): rain mm and rain days
    rain_mm=[34.5, 49.6, 89.7, 140.9, 155.9, 188.4, 326.8, 266.5, 160.6, 79.6, 50.4, 33.8],
    rain_days=[5.4, 5.9, 8.3, 9.2, 9.1, 10.4, 13.6, 11.9, 9.2, 5.3, 6.0, 4.7],
    # same monthly irradiation (kWh/m2/month) and air temperature (deg C) as the energy design
    ghi=[81, 90, 112, 141, 150, 136, 131, 134, 102, 100, 80, 68],
    tair=[3.6, 5.4, 9.1, 13.8, 17.9, 21.0, 24.4, 26.1, 22.6, 17.9, 11.9, 5.8],
    seed=20261225, gamma_shape=0.7,
    # ---------------- demand ----------------
    lpcd=100.0,                 # as fixed in the energy design (ASSUMPTION; Korean homes meter 166 L)
    # ASSUMPTION end uses, L/person/day, shares guided by Korean metering (toilet 25 %, laundry 20 %)
    use_bathing=30.0, use_basins=9.0, use_kitchen=16.0, use_other_potable=9.0,
    use_laundry=14.0, use_toilets=18.0, use_cleaning=4.0,
    season=[0.93, 0.93, 0.95, 0.98, 1.01, 1.04, 1.07, 1.08, 1.04, 1.00, 0.97, 0.94],  # ASSUMPTION
    consumed_frac=0.10,         # as in the energy design: 90 % of delivered water becomes wastewater
    leak_frac=0.03,             # ASSUMPTION share of water entering each new pipe network that leaks
    peak_day=1.2,               # ASSUMPTION peak-day factor for plant sizing
    # ---------------- rain collection ----------------
    wet_loss_mm=1.0, runoff_coef=0.90,   # ASSUMPTION first millimetre lost, 90 % of the rest collected
    uf_backwash=0.05,           # ASSUMPTION share of rainwater drawn that leaves as filter backwash
    uf_cap_m3d=800.0,           # rain filtration plant capacity
    # ---------------- desalination ----------------
    ro_recovery=0.45,           # EVIDENCE seawater reverse osmosis recovers 40-50 %
    sea_salt=34.0,              # ASSUMPTION kg/m3 dissolved salt in harbour seawater
    perm_salt=0.3,              # ASSUMPTION kg/m3 in desalinated water
    recl_salt=0.5,              # ASSUMPTION kg/m3 in reclaimed water
    # ---------------- storage and operation ----------------
    res_target=0.85, res_import_level=0.80,   # mains water is called in below 80 % so 72 h always stays in store
    recl_tank_m3=1500.0, recl_target=0.80,
    mains_cap_m3d=1500.0,
    closure_days=5, closure_start=225,   # ASSUMPTION intake shut 5 days from 14 August (algal bloom or spill)
    export_frac=0.20,           # design choice: reclaimed water piped to shore, share of city demand
    sludge_water=0.001,         # 0.25 kg dry solids per m3 at 20 % solids cake -> 1 kg water per m3 treated
    # ---------------- rain gardens ----------------
    soil_mm=100.0,              # ASSUMPTION plant-available water, 0.5 m of soil at 20 %
    filter_cap_mm=300.0,        # ASSUMPTION ponding plus infiltration the gardens pass in one day
    kc=0.8, irr_low=0.4, irr_high=0.7,
    wash_l_m2_week=1.0,         # ASSUMPTION deck washing with reclaimed water on dry days
    # ---------------- electricity, kWh per m3 ----------------
    e_swro=3.5,                 # as in the energy design, per m3 desalinated, intake and pretreatment included
    e_mbr=0.76,                 # as in the energy design, per m3 of wastewater treated
    e_reuse=1.5,                # as in the energy design, per m3 of purified drinking water from wastewater
    e_lift=0.10,                # ASSUMPTION sewage collection and lift
    e_rain=0.30,                # ASSUMPTION rain ultrafiltration and UV
    e_net=0.15,                 # ASSUMPTION pumping into either pipe network (30 m head, 55 % efficiency)
    e_disinfect=0.05,           # ASSUMPTION UV and chlorine on reclaimed water
    e_export=0.20,              # ASSUMPTION pumping reclaimed water over the bridge
    energy_budget_mwh=1394.592, # the water plant's electricity in the energy design (FC2E-x-el-water-use)
    # ---------------- cost, used only to rank options (ASSUMPTION, USD) ----------------
    c_tank_m3_yr=24.0, c_elec_kwh=0.10, c_swro_m3=0.25, c_rain_fixed=19200.0, c_rain_m3=0.05,
    c_awt_m3d_yr=96.0, c_awt_m3=0.20,
    # ---------------- space, m2 of hull per unit (ASSUMPTION) ----------------
    tank_depth_m=3.0, swro_m2_per_m3d=0.15, mbr_m2_per_m3d=0.40,
)
P['hard_m2'] = P['platform_m2'] - P['roof_m2'] - P['canopy_m2'] - P['garden_m2']


def rain_series(scale=1.0):
    rng = np.random.default_rng(P['seed'])
    out = np.zeros(N); start = 0
    for m in range(12):
        k = max(1, int(round(P['rain_days'][m])))
        days = rng.choice(DAYS[m], size=k, replace=False)
        depth = rng.gamma(P['gamma_shape'], 1.0, size=k)
        out[start + days] = depth / depth.sum() * P['rain_mm'][m]
        start += DAYS[m]
    return out * scale


def et0_series():
    """Makkink reference evapotranspiration, mm/day, from monthly irradiation and air temperature."""
    v = []
    for m in range(12):
        t = P['tair'][m]; rs = P['ghi'][m] * 3.6 / DAYS[m]
        delta = 4098 * 0.6108 * math.exp(17.27 * t / (t + 237.3)) / (t + 237.3) ** 2
        v.append(0.65 * delta / (delta + 0.066) * rs / 2.45)
    return np.array(v)[MONTH]


def shares(laundry_reclaimed):
    pot = P['use_bathing'] + P['use_basins'] + P['use_kitchen'] + P['use_other_potable']
    rec = P['use_toilets'] + P['use_cleaning']
    if laundry_reclaimed: rec += P['use_laundry']
    else: pot += P['use_laundry']
    tot = pot + rec
    return pot / tot, rec / tot


def sizing(res_m3, laundry_reclaimed=True, demand_scale=1.0):
    pot_share, _ = shares(laundry_reclaimed)
    base = P['people'] * P['lpcd'] / 1000.0 * demand_scale
    peak = base * max(P['season']) * P['peak_day']
    firm = math.ceil(peak * pot_share / (1 - P['leak_frac']) / 20.0) * 20.0
    mbr = math.ceil(peak * (1 - P['consumed_frac']) * 1.05 / 50.0) * 50.0
    return dict(swro_firm_m3d=firm, swro_train_m3d=firm / 2, swro_installed_m3d=firm * 1.5, mbr_m3d=mbr)


def run(cistern_m3, res_m3, laundry_reclaimed=True, reuse_frac=0.0, rain_scale=1.0, demand_scale=1.0,
        closure_days=None, export_frac=None, leak=None, e_swro=None, keep_daily=False, design_scale=1.0):
    closure_days = P['closure_days'] if closure_days is None else closure_days
    export_frac = P['export_frac'] if export_frac is None else export_frac
    leak = P['leak_frac'] if leak is None else leak
    e_swro = P['e_swro'] if e_swro is None else e_swro
    rain = rain_series(rain_scale); et0 = et0_series()
    pot_share, rec_share = shares(laundry_reclaimed)
    season = np.array(P['season'])[MONTH]; season = season / season.mean()
    base = P['people'] * P['lpcd'] / 1000.0                    # m3/day at design demand
    dem = base * season * demand_scale
    sz = sizing(res_m3, laundry_reclaimed, design_scale)       # plant is sized for the design demand
    export_day = export_frac * base                            # the shore contract is fixed in m3/day
    closed = np.zeros(N, bool); closed[P['closure_start']:P['closure_start'] + closure_days] = True
    A_roof = P['roof_m2'] + P['canopy_m2']; A_g = P['garden_m2']; A_h = P['hard_m2']
    wash_day = P['wash_l_m2_week'] / 7.0 / 1000.0 * A_h
    smax = P['soil_mm']

    cis = 0.5 * cistern_m3; res = P['res_target'] * res_m3; rec = P['recl_target'] * P['recl_tank_m3']
    soil = 0.7 * smax
    op = dict(cistern=cis, reservoir=res, reclaimed=rec, soil=soil * A_g / 1000.0)
    keys = ['rain_roof', 'roof_loss', 'roof_runoff', 'cis_overflow', 'rain_draw', 'rain_product', 'backwash',
            'sea_feed', 'swro', 'brine', 'mains', 'reuse_product', 'awt_feed', 'awt_conc',
            'pot_to_net', 'pot_to_bld', 'pot_leak', 'rec_to_net', 'rec_to_bld', 'rec_leak', 'irrigation', 'wash',
            'wastewater', 'consumed', 'mbr_in', 'sludge_water', 'permeate', 'export', 'surplus', 'outfall',
            'rain_deck', 'deck_loss', 'garden_et', 'garden_filtered', 'garden_overflow',
            'unmet_potable', 'unmet_reclaimed', 'export_short']
    d = {k: np.zeros(N) for k in keys}
    lvl = dict(cistern=np.zeros(N), reservoir=np.zeros(N), reclaimed=np.zeros(N))

    for i in range(N):
        r = rain[i]
        # roofs and canopies -> cistern
        d['rain_roof'][i] = r / 1000.0 * A_roof
        run_roof = P['runoff_coef'] * max(r - P['wet_loss_mm'], 0.0) / 1000.0 * A_roof
        d['roof_runoff'][i] = run_roof; d['roof_loss'][i] = d['rain_roof'][i] - run_roof
        if cistern_m3 <= 0:                 # no cistern: roof water runs straight to the harbour
            d['cis_overflow'][i] = run_roof
        else:
            cis += run_roof
            if cis > cistern_m3: d['cis_overflow'][i] = cis - cistern_m3; cis = cistern_m3
        # potable supply
        pot_bld = dem[i] * pot_share; pot_net = pot_bld / (1 - leak)
        need = pot_net + max(P['res_target'] * res_m3 - res, 0.0)
        draw = min(cis, P['uf_cap_m3d'], need / (1 - P['uf_backwash'])) if cistern_m3 > 0 else 0.0
        cis -= draw
        rain_prod = draw * (1 - P['uf_backwash']); back = draw - rain_prod
        reuse = min(reuse_frac * pot_net, need - rain_prod)
        sw = 0.0 if closed[i] else min(sz['swro_firm_m3d'], max(need - rain_prod - reuse, 0.0))
        res += rain_prod + reuse + sw - pot_net
        imp = 0.0
        floor = P['res_import_level'] * res_m3
        if res < floor:
            imp = min(floor - res, P['mains_cap_m3d']); res += imp
        if res < 0: d['unmet_potable'][i] = -res; res = 0.0
        feed = sw / P['ro_recovery']
        # buildings and wastewater
        rec_bld = dem[i] * rec_share; rec_net = rec_bld / (1 - leak)
        ww = (pot_bld + rec_bld) * (1 - P['consumed_frac'])
        mbr_in = ww + back; slw = mbr_in * P['sludge_water']; perm = mbr_in - slw
        # rain gardens and deck
        d['rain_deck'][i] = r / 1000.0 * (A_g + A_h)
        run_h = P['runoff_coef'] * max(r - P['wet_loss_mm'], 0.0) / 1000.0 * A_h
        wash = wash_day if r == 0 else 0.0
        irr_mm = (P['irr_high'] * smax - soil) if (r == 0 and soil < P['irr_low'] * smax) else 0.0
        irr = irr_mm / 1000.0 * A_g
        soil += r + run_h / A_g * 1000.0 + irr_mm
        et = min(soil, P['kc'] * et0[i] * min(1.0, soil / (0.5 * smax)))
        soil -= et
        exc = max(soil - smax, 0.0); filt = min(exc, P['filter_cap_mm']); over = exc - filt
        soil -= exc
        d['deck_loss'][i] = r / 1000.0 * A_h - run_h + wash
        d['garden_et'][i] = et / 1000.0 * A_g; d['garden_filtered'][i] = filt / 1000.0 * A_g
        d['garden_overflow'][i] = over / 1000.0 * A_g
        # reclaimed water tank
        awt_feed = reuse / 0.8
        rec += perm
        out_first = rec_net + irr + wash + awt_feed
        if out_first > rec:
            d['unmet_reclaimed'][i] = out_first - rec; out_first = rec
        rec -= out_first
        ex = min(export_day, rec); rec -= ex; d['export_short'][i] = export_day - ex
        sur = max(rec - P['recl_target'] * P['recl_tank_m3'], 0.0); rec -= sur
        for k, v in (('rain_draw', draw), ('rain_product', rain_prod), ('backwash', back), ('sea_feed', feed),
                     ('swro', sw), ('brine', feed - sw), ('mains', imp), ('reuse_product', reuse),
                     ('awt_feed', awt_feed), ('awt_conc', awt_feed - reuse), ('pot_to_net', pot_net),
                     ('pot_to_bld', pot_bld), ('pot_leak', pot_net - pot_bld), ('rec_to_net', rec_net + irr + wash),
                     ('rec_to_bld', rec_bld), ('rec_leak', rec_net - rec_bld), ('irrigation', irr), ('wash', wash),
                     ('wastewater', ww), ('consumed', pot_bld + rec_bld - ww), ('mbr_in', mbr_in),
                     ('sludge_water', slw), ('permeate', perm), ('export', ex), ('surplus', sur),
                     ('outfall', feed - sw + sur + awt_feed - reuse)):
            d[k][i] = v
        lvl['cistern'][i] = cis; lvl['reservoir'][i] = res; lvl['reclaimed'][i] = rec

    a = {k: float(v.sum()) for k, v in d.items()}
    cl = dict(cistern=cis, reservoir=res, reclaimed=rec, soil=soil * A_g / 1000.0)
    el = dict(
        swro=e_swro * a['swro'] / 1000.0,
        potable_works=(P['e_rain'] * a['rain_draw'] + P['e_net'] * a['pot_to_net'] + P['e_reuse'] * a['reuse_product']) / 1000.0,
        reclamation=(P['e_mbr'] + P['e_lift']) * a['mbr_in'] / 1000.0,
        reclaimed_station=((P['e_net'] + P['e_disinfect']) * a['rec_to_net'] + P['e_export'] * a['export']) / 1000.0)
    el['total'] = sum(el.values())
    salt = dict(feed=P['sea_salt'] * a['sea_feed'] / 1000.0, permeate=P['perm_salt'] * a['swro'] / 1000.0,
                surplus=P['recl_salt'] * (a['surplus'] + a['awt_conc']) / 1000.0)
    salt['brine'] = salt['feed'] - salt['permeate']
    salt['outfall'] = salt['brine'] + salt['surplus']
    delivered = a['pot_to_bld'] + a['rec_to_bld']
    k = dict(
        delivered=delivered, net_mainland=a['export'] - a['mains'],
        net_pct=100 * (a['export'] - a['mains']) / delivered,
        self_supply_pct=100 * (1 - a['mains'] / (a['pot_to_net'] + a['rec_to_net'])),
        reclaimed_share_pct=100 * a['rec_to_bld'] / delivered,
        wastewater_put_to_use_pct=100 * (a['rec_to_net'] + a['export'] + a['awt_feed']) / a['mbr_in'],
        rain_share_of_potable_pct=100 * a['rain_product'] / a['pot_to_net'],
        roof_runoff_harvested_pct=100 * a['rain_draw'] / a['roof_runoff'] if a['roof_runoff'] else 0.0,
        roof_runoff_coef=a['roof_runoff'] / a['rain_roof'],
        deck_runoff_filtered_pct=100 * a['garden_filtered'] / max(a['garden_filtered'] + a['garden_overflow'], 1e-9),
        brine_salinity=salt['brine'] / a['brine'] * 1000.0 if a['brine'] else 0.0,
        outfall_salinity=salt['outfall'] / a['outfall'] * 1000.0 if a['outfall'] else 0.0,
        kwh_per_m3_delivered=el['total'] * 1000.0 / delivered,
        max_swro_day=float(d['swro'].max()), max_mbr_day=float(d['mbr_in'].max()),
        max_export_shortfall=a['export_short'],
        min_reservoir=float(lvl['reservoir'].min()), garden_et_mm=a['garden_et'] / A_g * 1000.0,
        et0_mm=float(et0.sum()), rain_mm=float(rain.sum()))
    cost = (P['c_tank_m3_yr'] * cistern_m3 + P['c_elec_kwh'] * el['total'] * 1000.0 + P['c_swro_m3'] * a['swro']
            + (P['c_rain_fixed'] + P['c_rain_m3'] * a['rain_draw'] if cistern_m3 > 0 else 0.0)
            + (P['c_awt_m3d_yr'] * reuse_frac * base * pot_share * max(P['season']) * P['peak_day']
               + P['c_awt_m3'] * a['reuse_product']))
    out = dict(cistern_m3=cistern_m3, reservoir_m3=res_m3, laundry_reclaimed=laundry_reclaimed, reuse_frac=reuse_frac,
               annual=a, opening=op, closing=cl, electricity=el, salt=salt, kpi=k, sizing=sz, rank_cost_usd=cost,
               export_m3d=export_day)
    if keep_daily:
        out['_d'] = d; out['_lvl'] = lvl; out['_dem'] = dem; out['_rain'] = rain
    return out


def cutoff_test(r, hours=72):
    """Typhoon cut-off: intake shut, bridge mains shut, no rain counted. Can the drinking water reservoirs carry
    full potable demand? Tried from every day of the year, starting at that day's simulated level."""
    d, lvl = r['_d'], r['_lvl']; days = hours // 24; worst = None
    for s in range(N - days):
        start = lvl['reservoir'][s - 1] if s else r['opening']['reservoir']
        need = float(d['pot_to_net'][s:s + days].sum())
        margin = start - need
        if worst is None or margin < worst['margin_m3']:
            worst = dict(start_day=s, start_level_m3=float(start), need_m3=need, margin_m3=float(margin))
    worst['hours'] = hours; worst['pass'] = worst['margin_m3'] >= 0
    return worst


def slim(r):
    return {k: v for k, v in r.items() if not k.startswith('_')}


def main():
    budget = P['energy_budget_mwh']
    STRESS = dict(rain_scale=0.65, demand_scale=1.10, closure_days=20)
    # ---- reservoir: smallest 100 m3 step that passes the 72 h cut-off in the typical and the stress year ----
    res_m3 = None
    for v in range(1000, 8001, 100):
        if (cutoff_test(run(1000.0, float(v), keep_daily=True))['pass']
                and cutoff_test(run(1000.0, float(v), keep_daily=True, **STRESS))['pass']):
            res_m3 = float(v); break
    # ---- option scan ----
    scan = []
    for cis in (0, 250, 500, 1000, 1500, 2000, 3000, 4000, 6000):
        for laundry in (True, False):
            for reuse in (0.0, 0.25, 0.5):
                t = run(float(cis), res_m3, laundry, reuse)
                s = run(float(cis), res_m3, laundry, reuse, **STRESS)
                ok = (t['kpi']['net_pct'] >= 10 and s['kpi']['net_mainland'] > 0 and t['annual']['unmet_potable'] < 1e-6
                      and s['annual']['unmet_potable'] < 1e-6 and t['electricity']['total'] <= budget and reuse == 0.0)
                why = []
                if reuse > 0: why.append('drinking water made from wastewater is excluded (law and acceptance)')
                if t['electricity']['total'] > budget: why.append('electricity above the energy design budget')
                if t['kpi']['net_pct'] < 10: why.append('net export below +10 %')
                scan.append(dict(cistern_m3=cis, laundry_reclaimed=laundry, reuse_frac=reuse, feasible=ok, reasons=why,
                                 electricity_mwh=t['electricity']['total'], stress_electricity_mwh=s['electricity']['total'],
                                 rank_cost_usd=t['rank_cost_usd'], swro_m3=t['annual']['swro'],
                                 rain_product_m3=t['annual']['rain_product'], net_pct=t['kpi']['net_pct'],
                                 stress_net_pct=s['kpi']['net_pct'], surplus_to_sea_m3=t['annual']['surplus']))
    feas = [x for x in scan if x['feasible']]
    cheapest = min(feas, key=lambda x: x['rank_cost_usd'])
    # ---- revision. The cheapest option leaves under 1 % electricity headroom and uses under a third of the roof
    # rain. Two rules are added: the option must stay inside the electricity budget in a dry year (rain -35 %),
    # and among options costing no more than 5 % above the cheapest, the one using least electricity is taken.
    robust = []
    for x in feas:
        t = run(float(x['cistern_m3']), res_m3, x['laundry_reclaimed'], 0.0, rain_scale=0.65)
        x['electricity_dry_year_mwh'] = t['electricity']['total']
        if t['electricity']['total'] <= budget: robust.append(x)
    near = [x for x in robust if x['rank_cost_usd'] <= 1.05 * cheapest['rank_cost_usd']]
    chosen = min(near, key=lambda x: x['electricity_mwh']) if near else cheapest
    C = float(chosen['cistern_m3']); L = chosen['laundry_reclaimed']
    d = run(C, res_m3, L, 0.0, keep_daily=True)
    stress = run(C, res_m3, L, 0.0, keep_daily=True, **STRESS)
    cut = cutoff_test(d); cut_stress = cutoff_test(stress)
    cut48 = cutoff_test(d, 48)

    sens = {}
    for name, kw in (('demand_plus_25pct', dict(demand_scale=1.25)),
                     ('demand_at_korean_metered_166_L', dict(demand_scale=1.658)),
                     ('rain_minus_35pct', dict(rain_scale=0.65)),
                     ('no_shore_offtake', dict(export_frac=0.0)),
                     ('export_all_surplus', dict(export_frac=0.55)),
                     ('intake_closed_20_days', dict(closure_days=20)),
                     ('network_leakage_10pct', dict(leak=0.10)),
                     ('desalination_at_4.5_kWh_m3', dict(e_swro=4.5))):
        t = run(C, res_m3, L, 0.0, **kw)
        sens[name] = dict(net_m3=t['kpi']['net_mainland'], net_pct=t['kpi']['net_pct'], mains_m3=t['annual']['mains'],
                          export_m3=t['annual']['export'], electricity_mwh=t['electricity']['total'],
                          over_energy_budget_mwh=t['electricity']['total'] - budget,
                          unmet_potable_m3=t['annual']['unmet_potable'], unmet_reclaimed_m3=t['annual']['unmet_reclaimed'],
                          export_shortfall_m3=t['annual']['export_short'], max_swro_day=t['kpi']['max_swro_day'],
                          swro_firm_m3d=t['sizing']['swro_firm_m3d'])
    for name, kw in (('no_cistern', dict(cistern_m3=0.0)), ('laundry_on_drinking_water', dict(laundry_reclaimed=False)),
                     ('half_of_drinking_water_from_wastewater', dict(reuse_frac=0.5))):
        a = dict(cistern_m3=C, res_m3=res_m3, laundry_reclaimed=L, reuse_frac=0.0); a.update(kw)
        t = run(**a)
        sens[name] = dict(net_m3=t['kpi']['net_mainland'], net_pct=t['kpi']['net_pct'], mains_m3=t['annual']['mains'],
                          export_m3=t['annual']['export'], electricity_mwh=t['electricity']['total'],
                          over_energy_budget_mwh=t['electricity']['total'] - budget, swro_m3=t['annual']['swro'])

    monthly = []
    dd = d['_d']
    for m in range(12):
        mk = MONTH == m
        monthly.append(dict(month=m + 1, rain_mm=float(d['_rain'][mk].sum()),
                            **{k: float(dd[k][mk].sum()) for k in ('pot_to_bld', 'rec_to_bld', 'rain_product', 'swro', 'mains',
                                                                    'cis_overflow', 'export', 'surplus', 'irrigation',
                                                                    'garden_et', 'garden_filtered')}))
    sz = d['sizing']
    space = dict(
        tanks_m2=(C + res_m3 + P['recl_tank_m3']) / P['tank_depth_m'],
        swro_m2=sz['swro_installed_m3d'] * P['swro_m2_per_m3d'], mbr_m2=sz['mbr_m3d'] * P['mbr_m2_per_m3d'])
    space['hull_total_m2'] = sum(space.values())
    space['hull_share_pct'] = 100 * space['hull_total_m2'] / P['platform_m2']
    space['deck_gardens_m2'] = P['garden_m2']
    space['stored_water_t_full'] = C + res_m3 + P['recl_tank_m3']
    areas = dict(roofs_m2=P['roof_m2'], canopies_m2=P['canopy_m2'], gardens_m2=P['garden_m2'], open_paved_deck_m2=P['hard_m2'],
                 total_m2=P['roof_m2'] + P['canopy_m2'] + P['garden_m2'] + P['hard_m2'])
    out = dict(params=P, stress_definition=STRESS, design=slim(d), stress=slim(stress), cutoff_72h=cut, cutoff_48h=cut48,
               cutoff_72h_stress_year=cut_stress, sensitivity=sens, scan=scan,
               selection=dict(cheapest_feasible={k: cheapest[k] for k in ('cistern_m3', 'laundry_reclaimed', 'electricity_mwh', 'rank_cost_usd')},
                              chosen={k: chosen[k] for k in ('cistern_m3', 'laundry_reclaimed', 'electricity_mwh', 'rank_cost_usd')},
                              rule='feasible = net export to the mainland >= +10 % of delivered water in the typical year and > 0 in '
                                   'the stress year, no unmet drinking water, electricity within the 1,394.6 MWh fixed in the energy '
                                   'design, and no drinking water made from wastewater; revision = also within that budget in a '
                                   'dry year (rain -35 %), then least electricity among options costing at most 5 % more than the cheapest',
                              feasible_count=len(feas), robust_count=len(robust), options=len(scan)),
               monthly=monthly, space=space, areas=areas, energy_budget_mwh=budget)
    json.dump(out, open(os.path.join(HERE, 'results.json'), 'w'), indent=1)
    k = d['kpi']; a = d['annual']
    print('reservoir %d m3, cistern %d m3, laundry reclaimed %s' % (res_m3, C, L))
    print('cheapest feasible', cheapest['cistern_m3'], cheapest['laundry_reclaimed'], round(cheapest['electricity_mwh'], 1))
    print('feasible %d, robust %d of %d' % (len(feas), len(robust), len(scan)))
    print('delivered %.0f, swro %.0f, rain %.0f, mains %.0f, export %.0f, surplus %.0f, outfall %.0f' % (
        k['delivered'], a['swro'], a['rain_product'], a['mains'], a['export'], a['surplus'], a['outfall']))
    print('net %.0f m3 (%.1f %%), stress %.0f (%.1f %%)' % (k['net_mainland'], k['net_pct'], stress['kpi']['net_mainland'], stress['kpi']['net_pct']))
    print('electricity', {x: round(v, 1) for x, v in d['electricity'].items()}, 'stress', round(stress['electricity']['total'], 1))
    print('kpi', {x: round(v, 2) for x, v in k.items()})
    print('cutoff', cut, cut_stress)
    print('space', {x: round(v, 1) for x, v in space.items()})
    for n, s in sens.items(): print(n, {x: round(v, 1) for x, v in s.items()})
    for x in scan:
        if x['reuse_frac'] == 0: print(x['cistern_m3'], x['laundry_reclaimed'], round(x['electricity_mwh'], 1), round(x['rank_cost_usd']), round(x['rain_product_m3']), x['feasible'], round(x.get('electricity_dry_year_mwh', 0), 1))


if __name__ == '__main__':
    main()
