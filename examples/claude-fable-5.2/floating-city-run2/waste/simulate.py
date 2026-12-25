#!/usr/bin/env python3
"""Daily waste simulation and sizing for the floating city (run 2, waste only).

6.3 ha of platforms, 12,000 people, assumed moored in Busan North Port (same setting as ../energy and
../water, which are read but never changed).
Run:  python3 simulate.py   -> writes results.json next to this file. Python 3 standard library only.
Every number marked ASSUMPTION is a design assumption; EVIDENCE lines cite a source in ledger.json.
All masses are wet tonnes.
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
MONTH = [m for m in range(12) for _ in range(DAYS[m])]
N = 365

P = dict(
    people=12000, platform_m2=63000.0,
    # EVIDENCE Korea 2019, tonnes/day nationwide (Lee et al. 2024): bagged general waste, food waste, recyclables
    kr_general_tpd=20917.0, kr_food_tpd=13138.0, kr_recyclables_tpd=11802.0,
    kr_population=51.7e6,       # ASSUMPTION population of Korea in 2019, recalled, not re-fetched
    food_separation=0.888,      # EVIDENCE share of food waste put in the food bin (6th national survey)
    food_season=[0.92, 0.92, 0.95, 0.98, 1.02, 1.06, 1.10, 1.10, 1.05, 1.00, 0.96, 0.94],  # ASSUMPTION
    # ---------------- sorting and recovery (ASSUMPTION) ----------------
    food_reject=0.05,           # bags, bones and shells screened out of food waste before digestion
    mrf_residue=0.15,           # share of material entering the recovery hall that is rejected
    sort_recovery=0.15,         # share of bagged general waste the sorting line recovers as recyclables
    # ---------------- digestion ----------------
    food_ts=0.18,               # EVIDENCE Korean food waste is 80-85 % water
    food_vs_ts=0.90,            # ASSUMPTION
    food_biogas_m3_tvs=642.0,   # EVIDENCE Banks et al. 2011, full-scale food waste digester
    methane=0.62,               # EVIDENCE Banks et al. 2011
    sludge_t=495.232,           # dewatered sludge cake from the water design (396.186 t water / 0.8)
    sludge_ts=0.20,             # as in the water design
    sludge_vs_ts=0.75, sludge_biogas_m3_tvs=350.0,   # ASSUMPTION waste activated sludge
    ch4_kwh_m3=9.97, ch4_kg_m3=0.716, co2_kg_m3=1.977,   # physical constants at 0 deg C, lower heating value
    feed_ts=0.10, hrt_days=30.0, olr_max=3.5,        # ASSUMPTION wet digestion, feed diluted with recycled liquor
    cake_ts=0.25,               # ASSUMPTION dewatered digestate
    compost_loss=0.40,          # ASSUMPTION mass lost as vapour and CO2 while composting
    compost_days=45.0,          # ASSUMPTION residence time in the composting hall
    garden_m2=6300.0, compost_kg_m2=5.0,             # rain gardens of the water design; dose ASSUMPTION
    # ---------------- engine ----------------
    chp_el=0.38, chp_heat=0.45,                      # ASSUMPTION gas engine efficiencies on lower heating value
    digester_heat_kwh_t=45.0,   # ASSUMPTION heating feed 15 -> 38 deg C plus tank losses, per tonne fed
    # ---------------- electricity use, kWh per tonne handled (ASSUMPTION) ----------------
    e_collect=10.0, e_digest=50.0, e_compost=30.0, e_mrf=25.0, e_transfer=10.0, e_sortline=30.0,
    # ---------------- logistics (ASSUMPTION) ----------------
    truck_food_t=5.0, truck_bales_t=20.0, truck_residual_t=10.0, truck_compost_t=10.0,
    max_truck_loads_day=4.0,    # bridge traffic limit set for this design
    # ---------------- space, m2 of hull (ASSUMPTION) ----------------
    digester_depth_m=4.0, organics_hall_m2_per_tpd=25.0, mrf_m2_per_tpd=150.0, transfer_m2=250.0,
    water_plant_headroom_m3d=288.0,   # water design: 1,500 m3/day plant, 1,212 m3 peak simulated day
)
PC = {k: P['kr_' + k + '_tpd'] / P['kr_population'] * 1000.0 for k in ('general', 'food', 'recyclables')}  # kg/person/day


def biogas(t_wet, ts, vs_ts, m3_tvs):
    """Return (m3 biogas, tonnes biogas, MWh lower heating value)."""
    m3 = t_wet * ts * vs_ts * m3_tvs
    mass = m3 * (P['methane'] * P['ch4_kg_m3'] + (1 - P['methane']) * P['co2_kg_m3']) / 1000.0
    return m3, mass, m3 * P['methane'] * P['ch4_kwh_m3'] / 1000.0


def run(external_t=0.0, sortline=True, gen_scale=1.0, separation=None, mrf_residue=None, sort_recovery=None,
        yield_scale=1.0, external_scale=1.0, keep=False):
    sep = P['food_separation'] if separation is None else separation
    mres = P['mrf_residue'] if mrf_residue is None else mrf_residue
    srec = (P['sort_recovery'] if sort_recovery is None else sort_recovery) if sortline else 0.0
    n = P['people']
    season = [P['food_season'][m] for m in MONTH]; smean = sum(season) / N
    # food put in the food bin is the national separated stream; the unseparated part travels in general bags
    food_total = PC['food'] / P['food_separation']
    ext_day = external_t * external_scale / N
    k = ['food', 'food_in_bags', 'recyclables', 'general', 'external', 'sludge', 'food_rejects', 'digester_in', 'biogas_t',
         'biogas_m3', 'fuel_mwh', 'digestate', 'cake', 'liquor', 'compost_loss', 'compost_out', 'compost_gardens',
         'compost_export', 'mrf_in', 'sorted_to_mrf', 'bales_made', 'bales_shipped', 'mrf_rejects', 'transfer_in',
         'residual_shipped', 'loads']
    a = {x: 0.0 for x in k}
    # opening stocks
    st = dict(bales=10.0, containers=5.0)
    daily = []
    garden_need = P['garden_m2'] * P['compost_kg_m2'] / 1000.0
    garden_given = 0.0; comp_pile = 0.0; peak_liquor = 0.0; peak_feed = 0.0
    for i in range(N):
        f_all = n * food_total / 1000.0 * season[i] / smean * gen_scale
        food = f_all * sep; food_bag = f_all - food
        rec = n * PC['recyclables'] / 1000.0 * gen_scale
        # general bags already hold the nationally unseparated food; poorer separation moves more food into them
        gen_total = n * PC['general'] / 1000.0 * gen_scale + (food_bag - f_all * (1 - P['food_separation']))
        slu = P['sludge_t'] / N
        rej = (food + ext_day) * P['food_reject']
        fin = food + ext_day - rej
        m3a, ta, ea = biogas(fin, P['food_ts'], P['food_vs_ts'], P['food_biogas_m3_tvs'] * yield_scale)
        m3b, tb, eb = biogas(slu, P['sludge_ts'], P['sludge_vs_ts'], P['sludge_biogas_m3_tvs'] * yield_scale)
        dig_in = fin + slu; bg = ta + tb
        digestate = dig_in - bg
        solids = fin * P['food_ts'] + slu * P['sludge_ts'] - bg
        cake = solids / P['cake_ts']; liquor = digestate - cake
        if i == 0:
            comp_pile = cake * P['compost_days']; open_pile = comp_pile
        comp_pile += cake
        leaving = comp_pile / P['compost_days']; comp_pile -= leaving
        c_out = leaving * (1 - P['compost_loss']); c_loss = leaving - c_out
        to_g = min(c_out, max(garden_need - garden_given, 0.0)) if MONTH[i] in (2, 3, 9, 10) else 0.0
        garden_given += to_g
        sorted_rec = gen_total * srec
        mrf_in = rec + sorted_rec
        mrej = mrf_in * mres; bales = mrf_in - mrej
        st['bales'] += bales; shipped_b = 0.0
        while st['bales'] >= P['truck_bales_t']:
            st['bales'] -= P['truck_bales_t']; shipped_b += P['truck_bales_t']
        tr_in = gen_total + rej + mrej
        st['containers'] += tr_in - sorted_rec; shipped_r = 0.0
        while st['containers'] >= P['truck_residual_t']:
            st['containers'] -= P['truck_residual_t']; shipped_r += P['truck_residual_t']
        loads = (ext_day / P['truck_food_t'] + shipped_b / P['truck_bales_t'] + shipped_r / P['truck_residual_t']
                 + (c_out - to_g) / P['truck_compost_t'])
        for key, v in (('food', food), ('food_in_bags', food_bag), ('recyclables', rec), ('general', gen_total), ('external', ext_day),
                       ('sludge', slu), ('food_rejects', rej), ('digester_in', dig_in), ('biogas_t', bg), ('biogas_m3', m3a + m3b),
                       ('fuel_mwh', ea + eb), ('digestate', digestate), ('cake', cake), ('liquor', liquor), ('compost_loss', c_loss),
                       ('compost_out', c_out), ('compost_gardens', to_g), ('compost_export', c_out - to_g), ('mrf_in', mrf_in),
                       ('sorted_to_mrf', sorted_rec), ('bales_made', bales), ('bales_shipped', shipped_b), ('mrf_rejects', mrej),
                       ('transfer_in', tr_in), ('residual_shipped', shipped_r), ('loads', loads)):
            a[key] += v
        peak_liquor = max(peak_liquor, liquor); peak_feed = max(peak_feed, dig_in)
    # digester sizing: diluted feed volume x retention, and organic loading limit
    vs_day = ((a['food'] + a['external'] - a['food_rejects']) * P['food_ts'] * P['food_vs_ts'] + a['sludge'] * P['sludge_ts'] * P['sludge_vs_ts']) / N
    ts_day = ((a['food'] + a['external'] - a['food_rejects']) * P['food_ts'] + a['sludge'] * P['sludge_ts']) / N
    vol = max(ts_day / P['feed_ts'] * P['hrt_days'], vs_day * 1000.0 / P['olr_max'])
    vol = math.ceil(vol / 50.0) * 50.0
    fuel = a['fuel_mwh']
    el = dict(generated=fuel * P['chp_el'],
              digester=(P['e_digest'] + P['e_collect']) * (a['digester_in'] + a['food_rejects']) / 1000.0,
              compost=P['e_compost'] * a['cake'] / 1000.0,
              mrf=(P['e_mrf'] * a['mrf_in'] + P['e_collect'] * a['recyclables']) / 1000.0,
              transfer=((P['e_transfer'] + P['e_collect']) * a['general'] + P['e_transfer'] * (a['food_rejects'] + a['mrf_rejects'])
                        + P['e_sortline'] * a['general'] * (1 if sortline else 0)) / 1000.0)
    el['used'] = el['digester'] + el['compost'] + el['mrf'] + el['transfer']; el['net'] = el['generated'] - el['used']
    heat = dict(made=fuel * P['chp_heat'], digester=P['digester_heat_kwh_t'] * a['digester_in'] / 1000.0)
    heat['surplus'] = heat['made'] - heat['digester']; heat['engine_loss'] = fuel * (1 - P['chp_el'] - P['chp_heat'])
    city = a['food'] + a['recyclables'] + a['general']
    own = city + a['sludge']
    kpi = dict(city_waste=city, city_kg_per_person_day=city / n / N * 1000.0, own_waste_with_sludge=own,
               disposal=a['residual_shipped'], net_positive_t=a['external'] - a['residual_shipped'],
               net_pct=100 * (a['external'] - a['residual_shipped']) / city,
               diversion_pct=100 * (1 - (a['transfer_in'] - a['sorted_to_mrf'] - a['external'] * P['food_reject']) / own),
               materials_returned=a['bales_shipped'] + a['compost_out'],
               el_net=el['net'], loads_per_day=a['loads'] / N,
               digester_m3=vol, olr=vs_day * 1000.0 / vol, hrt=vol / (ts_day / P['feed_ts']),
               peak_liquor_m3d=peak_liquor, peak_feed_tpd=peak_feed,
               biogas_m3_per_t_food=P['food_ts'] * P['food_vs_ts'] * P['food_biogas_m3_tvs'] * yield_scale)
    kpi['kwe'] = math.ceil(fuel * P['chp_el'] * 1000.0 / 8000.0 / 10.0) * 10.0     # engine sized for 8,000 running hours
    space = dict(digester_m2=vol / P['digester_depth_m'], organics_hall_m2=P['organics_hall_m2_per_tpd'] * peak_feed,
                 mrf_m2=P['mrf_m2_per_tpd'] * a['mrf_in'] / N, transfer_m2=P['transfer_m2'])
    space['total_m2'] = sum(space.values()); space['hull_share_pct'] = 100 * space['total_m2'] / P['platform_m2']
    stocks = dict(digester=(vol, vol), compost=(open_pile, comp_pile), bales=(10.0, st['bales']), containers=(5.0, st['containers']))
    return dict(external_t=external_t, sortline=sortline, annual=a, electricity=el, heat=heat, kpi=kpi, space=space, stocks=stocks)


def main():
    STRESS = dict(gen_scale=1.15, separation=0.80, mrf_residue=0.25, sort_recovery=0.10, yield_scale=0.85, external_scale=0.80)
    scan = []
    for sortline in (True, False):
        for ext in range(0, 4001, 250):
            t = run(float(ext), sortline); s = run(float(ext), sortline, **STRESS)
            why = []
            if t['kpi']['net_pct'] < 10: why.append('net below +10 % of city waste')
            if s['kpi']['net_positive_t'] <= 0: why.append('net-negative in the hard year')
            if t['kpi']['el_net'] < 0: why.append('uses more electricity than it makes')
            if t['kpi']['loads_per_day'] > P['max_truck_loads_day']: why.append('more than 4 truck loads a day')
            if t['kpi']['peak_liquor_m3d'] > P['water_plant_headroom_m3d']: why.append('liquor exceeds water plant headroom')
            scan.append(dict(external_t=ext, sortline=sortline, feasible=not why, reasons=why, net_t=t['kpi']['net_positive_t'],
                             net_pct=t['kpi']['net_pct'], stress_net_t=s['kpi']['net_positive_t'], disposal_t=t['kpi']['disposal'],
                             el_net_mwh=t['kpi']['el_net'], loads_per_day=t['kpi']['loads_per_day'], digester_m3=t['kpi']['digester_m3'],
                             hull_m2=t['space']['total_m2']))
    feas = [x for x in scan if x['feasible']]
    typical_only = [x for x in scan if x['net_pct'] >= 10 and x['el_net_mwh'] >= 0 and x['loads_per_day'] <= P['max_truck_loads_day']]
    first = min(typical_only, key=lambda x: x['loads_per_day']) if typical_only else None
    chosen = min(feas, key=lambda x: x['loads_per_day']) if feas else None
    out = dict(params=P, per_person_kg_day=PC, stress_definition=STRESS, scan=scan,
               selection=dict(options=len(scan), feasible_count=len(feas),
                              rule='feasible = outside waste recovered minus residual sent to disposal >= +10 % of city waste in the typical year '
                                   'and > 0 in the hard year, the waste plant makes at least the electricity it uses, at most 4 truck loads a '
                                   'day over the bridge, digester liquor within the water plant headroom; then fewest truck loads',
                              first_pass=None if first is None else {k: first[k] for k in ('external_t', 'sortline', 'net_pct', 'stress_net_t', 'loads_per_day')},
                              chosen=None if chosen is None else {k: chosen[k] for k in ('external_t', 'sortline', 'net_pct', 'stress_net_t', 'loads_per_day')}))
    if chosen:
        E, SL = float(chosen['external_t']), chosen['sortline']
        out['design'] = run(E, SL); out['stress'] = run(E, SL, **STRESS)
        sens = {}
        for name, kw in (('no_outside_food_waste', dict(external_t=0.0)), ('outside_supply_minus_30pct', dict(external_scale=0.7)),
                         ('city_waste_plus_20pct', dict(gen_scale=1.2)), ('food_separation_70pct', dict(separation=0.70)),
                         ('recovery_hall_rejects_30pct', dict(mrf_residue=0.30)), ('no_sorting_line', dict(sortline=False)),
                         ('biogas_yield_minus_30pct', dict(yield_scale=0.7))):
            b = dict(external_t=E, sortline=SL); b.update(kw); t = run(**b)
            sens[name] = dict(net_t=t['kpi']['net_positive_t'], net_pct=t['kpi']['net_pct'], disposal_t=t['kpi']['disposal'],
                              diversion_pct=t['kpi']['diversion_pct'], el_net_mwh=t['kpi']['el_net'], loads_per_day=t['kpi']['loads_per_day'])
        out['sensitivity'] = sens
    json.dump(out, open(os.path.join(HERE, 'results.json'), 'w'), indent=1)
    print('per person kg/day', {k: round(v, 3) for k, v in PC.items()})
    print('first pass', out['selection']['first_pass']); print('chosen', out['selection']['chosen'], 'feasible', len(feas))
    for x in scan: print(x['external_t'], x['sortline'], round(x['net_t']), round(x['net_pct'], 1), round(x['stress_net_t']), round(x['el_net_mwh']), round(x['loads_per_day'], 2), x['digester_m3'], x['feasible'])
    if chosen:
        d = out['design']
        print({k: round(v, 1) for k, v in d['annual'].items()})
        print({k: round(v, 2) for k, v in d['kpi'].items()}); print(d['electricity']); print(d['heat']); print(d['space']); print(d['stocks'])
        print({k: round(v, 1) for k, v in out['stress']['kpi'].items()})
        for n_, s in out['sensitivity'].items(): print(n_, {k: round(v, 1) for k, v in s.items()})


if __name__ == '__main__':
    main()
