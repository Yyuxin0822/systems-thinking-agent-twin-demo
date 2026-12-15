"""Annual steady-state material balance for the floating-city materials system, plus a first-order buoyancy check.
Mass in tonnes. Stock sizes, replacement rates and reuse shares are assumptions unless marked as cited in ledger-materials.json."""
import json, sys

POP = 12000; SITE_M2 = 63000.0; GFA = 189000.0
WS = json.load(open('waste_results.json'))['W_selected']; wa = WS['annual']
FOOD = json.load(open('food_results.json'))['F_selected']['annual']
BASE = dict(
    bldg_t_m2=0.70, hull_t_m2=2.1, hull_depth_m=7.5, min_freeboard_m=2.0,   # revised from 2.0 t/m2 and 7.0 m after the first buoyancy check left 1.98 m freeboard
    replaceable_share=0.40, replace_rate=0.02, reuse_construction=0.30, recycle_construction=0.55,
    durables_kg_cap=30.0, reuse_durables=0.40, recycle_durables=0.45,
    pv_t_mwp=65.0, fpv_t_mwp=145.0, bess_t_mwh=10.0, wind_t=2500.0, pv_life=25.0, bess_life=15.0, equip_recycle=0.90,
    shell_share_of_shellfish=0.60, shell_capture=0.60,
    accretion_m2=5000.0, accretion_kg_m2=20.0, accretion_kg_kwh=1.0, works_loss=0.05, aggregate_used_t=150.0,
    workshop_mwh=150.0, works_mwh=20.0, inventory_days=60.0,
    live_bldg_t_m2=0.15, live_deck_t_m2=0.20, soil_m2=9450.0, soil_t_m2=0.64, plant_equipment_t=3000.0, stored_water_t=15000.0,
)


def run(**o):
    p = dict(BASE); p.update(o)
    A = {}
    A['consumables'] = wa['generated'] - FOOD['food_waste']                     # non-food municipal waste = goods and packaging bought
    A['durables_out'] = POP * p['durables_kg_cap'] / 1000
    bldg = GFA * p['bldg_t_m2']; hull = SITE_M2 * p['hull_t_m2']
    A['construction_out'] = bldg * p['replaceable_share'] * p['replace_rate']
    pv = 5.29 * p['pv_t_mwp']; fpv = 10.0 * p['fpv_t_mwp']; bess = 40.0 * p['bess_t_mwh']
    A['equipment'] = (pv + fpv) / p['pv_life'] + bess / p['bess_life']
    A['reuse_durables'] = A['durables_out'] * p['reuse_durables']; A['recycle_durables'] = A['durables_out'] * p['recycle_durables']
    A['residual_durables'] = A['durables_out'] - A['reuse_durables'] - A['recycle_durables']
    A['reuse_construction'] = A['construction_out'] * p['reuse_construction']; A['recycle_construction'] = A['construction_out'] * p['recycle_construction']
    A['residual_construction'] = A['construction_out'] - A['reuse_construction'] - A['recycle_construction']
    A['recycle_equipment'] = A['equipment'] * p['equip_recycle']; A['residual_equipment'] = A['equipment'] - A['recycle_equipment']
    A['shells'] = FOOD['dem_shellfish'] * p['shell_share_of_shellfish'] * p['shell_capture']
    A['accretion'] = p['accretion_m2'] * p['accretion_kg_m2'] / 1000
    works_in = A['shells'] + A['accretion']; A['works_loss'] = works_in * p['works_loss']
    A['aggregate_used'] = min(p['aggregate_used_t'], works_in - A['works_loss']); A['aggregate_export'] = works_in - A['works_loss'] - A['aggregate_used']
    A['durables_import'] = A['durables_out'] - A['reuse_durables']
    A['maintenance_import'] = A['construction_out'] - A['reuse_construction'] - A['aggregate_used']
    A['workshop_in'] = A['durables_out'] + A['construction_out'] + A['equipment']
    A['workshop_secondary_export'] = A['recycle_durables'] + A['recycle_construction'] + A['recycle_equipment']
    A['workshop_residual'] = A['residual_durables'] + A['residual_construction'] + A['residual_equipment']
    stocks = dict(hull=hull, buildings=bldg, pv=pv, fpv=fpv, bess=bess, wind=p['wind_t'], accreted=A['accretion'] / 2,
                  workshop=A['workshop_in'] * p['inventory_days'] / 365)
    elec = dict(workshop=p['workshop_mwh'], works=p['works_mwh'], accretion=A['accretion'] * 1000 / p['accretion_kg_kwh'] / 1000)
    virgin = A['consumables'] + A['durables_import'] + A['maintenance_import'] + A['equipment']
    sec_export = wa['recyclables_out'] + A['workshop_secondary_export'] + A['aggregate_export']
    disposal = wa['disposal'] + A['workshop_residual']
    reuse = A['reuse_durables'] + A['reuse_construction']
    local = A['accretion'] + A['shells'] + wa['marine'] * WS['params']['marine_rec']
    total_in = virgin + reuse + A['aggregate_used']
    # buoyancy (Archimedes, box hull, seawater 1.025 t/m3)
    loads = dict(hull=hull, buildings=bldg, storedWater=p['stored_water_t'], liveLoadBuildings=GFA * p['live_bldg_t_m2'], liveLoadDecks=SITE_M2 * p['live_deck_t_m2'],
                 soil=p['soil_m2'] * p['soil_t_m2'], plantAndEquipment=p['plant_equipment_t'] + pv + bess)
    total = sum(loads.values()); draft = total / (1.025 * SITE_M2)
    kpi = dict(virgin_import_t=virgin, secondary_export_t=sec_export, disposal_t=disposal, reuse_t=reuse, local_generation_t=local, total_input_t=total_in,
               circular_input_rate=(reuse + A['aggregate_used']) / total_in, recovered_t=sec_export + reuse + A['aggregate_used'],
               net_A_t=sec_export - virgin, net_E_t=local - disposal, electricity_MWh=sum(elec.values()),
               accretion_m2_for_E=(disposal - (local - A['accretion'])) / p['accretion_kg_m2'] * 1000, accretion_MWh_for_E=(disposal - (local - A['accretion'])) / p['accretion_kg_kwh'],
               displacement_t=total, draft_m=draft, freeboard_m=p['hull_depth_m'] - draft, stock_total_t=hull + bldg + pv + fpv + bess + p['wind_t'],
               draft_rise_cm_per_yr_if_accreted_on_hull=A['accretion'] / (1.025 * SITE_M2) * 100)
    return dict(params=p, annual=A, stocks=stocks, loads=loads, electricity=elec, kpi=kpi)


if __name__ == '__main__':
    out = {'M_selected': run(), 'M_mineral_buildings': run(bldg_t_m2=1.45), 'M_no_reuse': run(reuse_construction=0.0, reuse_durables=0.0, recycle_construction=0.85, recycle_durables=0.85),
           'M_accretion_scaled': run(accretion_m2=95000.0, aggregate_used_t=560.0)}
    json.dump(out, open(sys.argv[1], 'w'), indent=1)
    for n, r in out.items():
        q = r['kpi']
        print(f"{n:22s} virgin {q['virgin_import_t']:6.0f} secExp {q['secondary_export_t']:6.0f} disp {q['disposal_t']:6.0f} reuse {q['reuse_t']:4.0f} local {q['local_generation_t']:5.0f} CIR {q['circular_input_rate']:.3f} A {q['net_A_t']:6.0f} E {q['net_E_t']:6.0f} MWh {q['electricity_MWh']:5.0f} draft {q['draft_m']:.2f} freeboard {q['freeboard_m']:.2f}")
    r = out['M_selected']; print({k: round(v) for k, v in r['annual'].items()}); print({k: round(v) for k, v in r['loads'].items()}, round(r['kpi']['accretion_m2_for_E']), round(r['kpi']['accretion_MWh_for_E']))
