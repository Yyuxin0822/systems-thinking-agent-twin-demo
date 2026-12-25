#!/usr/bin/env python3
"""Yearly materials account and sizing for the floating city (run 2, materials only).

6.3 ha of platforms, 12,000 people, assumed moored in Busan North Port (same setting as ../energy, ../water,
../waste and ../food, which are read but never changed).
Run:  python3 simulate.py   -> writes results.json next to this file. Python 3 standard library only.
Every number marked ASSUMPTION is a design assumption; EVIDENCE lines cite a source in ledger.json.
All masses are tonnes. The year is an ordinary operating year with replacement at long-run average rates.
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))

P = dict(
    people=12000, platform_m2=63000.0, floor_m2=252000.0,      # floor area as in the energy design
    # ---------------- material built into the city ----------------
    hull_concrete_m3_m2=1.0,    # ASSUMPTION concrete in hull slabs and walls per m2 of platform
    concrete_t_m3=2.4, rebar_kg_m3=150.0,                       # ASSUMPTION
    building_kg_m2=654.0,       # EVIDENCE median structural material of 124 residential buildings
    fitout_kg_m2=100.0,         # ASSUMPTION finishes, partitions, building services
    pv_mwp=5.802, pv_t_mwp=70.0, battery_mwh=60.0, battery_wh_kg=125.0,   # energy design sizes; mass factors ASSUMPTION
    other_plant_t=3000.0,       # ASSUMPTION tanks, pipes, water, waste and growing plant
    goods_stock_kg_person=500.0,   # ASSUMPTION furniture, appliances and other durable goods
    # ---------------- yearly flows ----------------
    packaging_t=2631.554,       # waste design: recyclables 999.860 + general 1,772.079 - food in bags 140.384
    bales_t=1080.0,             # waste design: baled recyclables shipped to reprocessors
    durable_kg_person=30.0,     # ASSUMPTION durable goods replaced per person per year
    repair_reuse=0.40, repair_recycle=0.42,                     # ASSUMPTION shares of discarded durables; the rest is residual
    goods_recycled_content=0.20,                                # ASSUMPTION recycled share of new goods and packaging
    life_fitout=25.0, life_plant=20.0, repair_structure=0.002, repair_hull=0.0005,   # ASSUMPTION
    bank_reuse=0.25, bank_recycle=0.50,                         # ASSUMPTION shares of removed material; the rest is disposed of
    # ---------------- mineral accretion ----------------
    accretion_kg_kwh=0.45,      # EVIDENCE field test 0.4-0.5 kg/kWh (laboratory 1.07)
    growth_cm_year=1.5,         # EVIDENCE hard limestone grows at up to 1-2 cm/year
    deposit_t_m3=2.0,           # ASSUMPTION bulk density of the deposit
    mesh_limit_m2=63000.0,      # ASSUMPTION mesh surface no larger than the platform area
    # ---------------- electricity left by the other designs, MWh/year ----------------
    energy_net=3855.9, energy_net_poor=838.35, energy_consumption=21464.6,
    water_under_budget=76.659, water_over_budget_hard=45.802,
    waste_surplus=611.982, waste_surplus_hard=337.686, food_use=229.25,
    # ---------------- floating check (ASSUMPTION) ----------------
    hull_depth_m=8.0, freeboard_m=2.0, seawater_t_m3=1.025,
    stored_water_t=11800.0,     # water design tanks 6,100 t, energy design hot and chilled tanks 5,000 t, digester 700 t
    people_t=840.0,             # 70 kg each
)
N = P['people']
EL_TYP = P['energy_net'] + P['water_under_budget'] + P['waste_surplus'] - P['food_use']
EL_HARD = P['energy_net_poor'] - P['water_over_budget_hard'] + P['waste_surplus_hard'] - P['food_use']
EL_CAP_TYP = EL_TYP - 0.10 * P['energy_consumption']      # keep the energy design's own +10 % target
EL_CAP_HARD = EL_HARD                                     # keep the energy balance at or above zero


def stock():
    hull_c = P['platform_m2'] * P['hull_concrete_m3_m2'] * P['concrete_t_m3']
    hull_s = P['platform_m2'] * P['hull_concrete_m3_m2'] * P['rebar_kg_m3'] / 1000.0
    structure = P['floor_m2'] * P['building_kg_m2'] / 1000.0
    fitout = P['floor_m2'] * P['fitout_kg_m2'] / 1000.0
    plant = P['pv_mwp'] * P['pv_t_mwp'] + P['battery_mwh'] * 1e6 / P['battery_wh_kg'] / 1e6 + P['other_plant_t']
    goods = N * P['goods_stock_kg_person'] / 1000.0
    return dict(hull=hull_c + hull_s, hull_concrete=hull_c, hull_steel=hull_s, structure=structure, fitout=fitout, plant=plant, goods=goods)


def run(secondary_share, accretion_mwh, goods_scale=1.0, bales=None):
    s = stock()
    pack = P['packaging_t'] * goods_scale
    dur = N * P['durable_kg_person'] / 1000.0 * goods_scale
    reuse = dur * P['repair_reuse']; rep_rec = dur * P['repair_recycle']; rep_res = dur - reuse - rep_rec
    new_goods = pack + dur - reuse
    m = dict(fitout=s['fitout'] / P['life_fitout'], structure=s['structure'] * P['repair_structure'],
             hull=s['hull'] * P['repair_hull'], plant=s['plant'] / P['life_plant'])
    removed = sum(m.values())
    bank_reuse = removed * P['bank_reuse']; bank_rec = removed * P['bank_recycle']; bank_res = removed - bank_reuse - bank_rec
    bought = removed - bank_reuse
    bought_sec = bought * secondary_share; bought_pri = bought - bought_sec
    goods_pri = new_goods * (1 - P['goods_recycled_content']); goods_sec = new_goods - goods_pri
    accreted = accretion_mwh * 1000.0 * P['accretion_kg_kwh'] / 1000.0
    mesh = accreted / (P['growth_cm_year'] / 100.0 * P['deposit_t_m3']) if accreted else 0.0
    bales_t = P['bales_t'] if bales is None else bales
    primary = goods_pri + bought_pri
    returned = bales_t + rep_rec + bank_rec
    net = returned + accreted - primary
    total = sum(s[x] for x in ('hull', 'structure', 'fitout', 'plant', 'goods')) + P['stored_water_t'] + P['people_t']
    draft = total / (P['platform_m2'] * P['seawater_t_m3'])
    a = dict(packaging=pack, durable_discards=dur, reused=reuse, repair_recycled=rep_rec, repair_residual=rep_res, new_goods=new_goods,
             goods_primary=goods_pri, goods_recycled=goods_sec, removed=removed, maint_fitout=m['fitout'], maint_structure=m['structure'],
             maint_hull=m['hull'], maint_plant=m['plant'], bank_reuse=bank_reuse, bank_recycled=bank_rec, bank_residual=bank_res,
             bought_secondary=bought_sec, bought_primary=bought_pri, accreted=accreted, bales=bales_t, accretion_mwh=accretion_mwh)
    k = dict(primary_drawn=primary, secondary_returned=returned, accreted=accreted, net_t=net, net_pct=100 * net / primary,
             net_without_accretion=returned - primary, mesh_m2=mesh, accretion_mwh=accretion_mwh,
             secondary_input_share_pct=100 * (goods_sec + bought_sec + bank_reuse + reuse) / (new_goods + removed + reuse),
             kept_from_disposal_pct=100 * (1 - (rep_res + bank_res) / (dur + removed)),
             stock_total=sum(s[x] for x in ('hull', 'structure', 'fitout', 'plant', 'goods')), stock_per_person=sum(s[x] for x in ('hull', 'structure', 'fitout', 'plant', 'goods')) / N,
             floating_mass=total, draft_m=draft, draft_limit_m=P['hull_depth_m'] - P['freeboard_m'],
             energy_margin_left_mwh=EL_TYP - accretion_mwh, energy_margin_left_pct=100 * (EL_TYP - accretion_mwh) / P['energy_consumption'])
    return dict(secondary_share=secondary_share, annual=a, kpi=k, stock=s)


def main():
    HARD = dict(goods_scale=1.15, bales=1020.0)      # waste design hard year: goods +15 %, 1,020 t of bales shipped
    scan = []
    for sh in (0.4, 0.6, 0.8):
        for mwh in range(0, 3001, 100):
            t = run(sh, float(mwh)); why = []
            if t['kpi']['net_pct'] < 10: why.append('net below +10 % of primary material drawn')
            if mwh > EL_CAP_TYP: why.append('electricity would cut the energy design below its +10 % target')
            if t['kpi']['mesh_m2'] > P['mesh_limit_m2']: why.append('mesh larger than the platform area')
            h = run(sh, min(float(mwh), EL_CAP_HARD), **HARD)
            scan.append(dict(secondary_share=sh, accretion_mwh=mwh, feasible=not why, reasons=why, net_t=t['kpi']['net_t'], net_pct=t['kpi']['net_pct'],
                             hard_net_t=h['kpi']['net_t'], mesh_m2=t['kpi']['mesh_m2'], energy_margin_left_pct=t['kpi']['energy_margin_left_pct']))
    feas = [x for x in scan if x['feasible']]
    chosen = min(feas, key=lambda x: (x['accretion_mwh'], -x['secondary_share'])) if feas else None
    out = dict(params=P, electricity=dict(spare_typical=EL_TYP, spare_hard=EL_HARD, cap_typical=EL_CAP_TYP, cap_hard=EL_CAP_HARD),
               hard_definition=dict(HARD, accretion_limited_to_mwh=EL_CAP_HARD), scan=scan,
               selection=dict(options=len(scan), feasible_count=len(feas),
                              rule='feasible = secondary material returned plus mineral grown minus primary material drawn >= +10 % of primary '
                                   'material drawn in an ordinary year, accretion electricity leaves the energy design at or above its own +10 % '
                                   'target, mesh no larger than the platform area; then least accretion electricity',
                              chosen=None if chosen is None else {k: chosen[k] for k in ('secondary_share', 'accretion_mwh', 'net_pct', 'hard_net_t')}))
    if chosen:
        SH, MWH = chosen['secondary_share'], float(chosen['accretion_mwh'])
        out['design'] = run(SH, MWH); out['hard'] = run(SH, min(MWH, EL_CAP_HARD), **HARD)
        sens = {}
        for name, kw in (('no_accretion', dict(accretion_mwh=0.0)), ('accretion_at_laboratory_1.07_kg_kwh', None),
                         ('secondary_share_40pct', dict(secondary_share=0.4)), ('goods_plus_15pct', dict(goods_scale=1.15))):
            if kw is None:
                old = P['accretion_kg_kwh']; P['accretion_kg_kwh'] = 1.07; t = run(SH, MWH); P['accretion_kg_kwh'] = old
            else:
                b = dict(secondary_share=SH, accretion_mwh=MWH); b.update(kw); t = run(**b)
            sens[name] = dict(net_t=t['kpi']['net_t'], net_pct=t['kpi']['net_pct'], primary_t=t['kpi']['primary_drawn'], accreted_t=t['kpi']['accreted'])
        for name, key, val in (('goods_recycled_content_0', 'goods_recycled_content', 0.0), ('fitout_life_15_years', 'life_fitout', 15.0),
                               ('reprocessors_recycle_85pct_of_what_they_get', None, None)):
            if key:
                old = P[key]; P[key] = val; t = run(SH, MWH); P[key] = old
                sens[name] = dict(net_t=t['kpi']['net_t'], net_pct=t['kpi']['net_pct'], primary_t=t['kpi']['primary_drawn'], accreted_t=t['kpi']['accreted'])
            else:
                t = run(SH, MWH); n2 = t['kpi']['secondary_returned'] * 0.85 + t['kpi']['accreted'] - t['kpi']['primary_drawn']
                sens[name] = dict(net_t=n2, net_pct=100 * n2 / t['kpi']['primary_drawn'], primary_t=t['kpi']['primary_drawn'], accreted_t=t['kpi']['accreted'])
        out['sensitivity'] = sens
    json.dump(out, open(os.path.join(HERE, 'results.json'), 'w'), indent=1)
    print('electricity', out['electricity']); print('chosen', out['selection']['chosen'], len(feas))
    for x in scan:
        if x['accretion_mwh'] % 500 == 0 or x['feasible']: print(x['secondary_share'], x['accretion_mwh'], round(x['net_t']), round(x['net_pct'], 1), round(x['hard_net_t']), round(x['mesh_m2']), round(x['energy_margin_left_pct'], 1), x['feasible'])
    if chosen:
        d = out['design']
        print({k: round(v, 1) for k, v in d['annual'].items()}); print({k: round(v, 2) for k, v in d['kpi'].items()}); print({k: round(v) for k, v in d['stock'].items()})
        print('hard', {k: round(v, 1) for k, v in out['hard']['kpi'].items()})
        for n_, v in out['sensitivity'].items(): print(n_, {k: round(x, 1) for k, x in v.items()})


if __name__ == '__main__':
    main()
