#!/usr/bin/env python3
"""Monthly food simulation and sizing for the floating city (run 2, food only).

6.3 ha of platforms, 12,000 people, assumed moored in Busan North Port (same setting as ../energy, ../water and
../waste, which are read but never changed).
Run:  python3 simulate.py   -> writes results.json next to this file. Python 3 standard library only.
Every number marked ASSUMPTION is a design assumption; EVIDENCE lines cite a source in ledger.json.
Food masses are fresh tonnes; food energy is in Gcal (million kcal).
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

P = dict(
    people=12000, platform_m2=63000.0,
    spare_roof_m2=11025.0,      # energy design: 31,500 m2 of roofs, 65 % under solar panels
    ghi=[81, 90, 112, 141, 150, 136, 131, 134, 102, 100, 80, 68],   # energy design, kWh/m2/month
    # ---------------- diet ----------------
    eaten_kcal=2000.0,          # ASSUMPTION food energy eaten per person per day
    eaten_kg=1.10,              # ASSUMPTION solid food eaten per person per day (survey items listed in S2 sum to 0.83 kg)
    veg_g=275.5,                # EVIDENCE fresh vegetables 158.2 g + kimchi 117.3 g per person per day (2009 survey)
    seaweed_g=20.0,             # ASSUMPTION wet sea mustard eaten per person per day
    food_waste_t=1253.4,        # waste design: 1,113.0 t in food bins + 140.4 t in general bags
    food_waste_gcal_t=0.8,      # ASSUMPTION food energy left in food waste (18 % solids)
    # ---------------- growing ----------------
    gh_yield=34.0,              # EVIDENCE kg/m2/year, unlit high-tech greenhouse lettuce
    gh_water_l_kg=15.0,         # EVIDENCE high-tech greenhouse, 68.5 g per litre
    gh_el_kwh_m2=10.0,          # ASSUMPTION pumps, fans and controls
    gh_heat_kwh_m2=100.0,       # ASSUMPTION winter heating in Busan
    vf_yield=59.7,              # EVIDENCE kg per cultivated m2 per year, literature mean for lettuce
    vf_el_kwh_kg=10.0,          # EVIDENCE 7.7-12.5 kWh per kg
    vf_water_l_kg=16.5,         # EVIDENCE literature median
    vf_tiers=5, vf_floor_factor=1.5,   # ASSUMPTION
    veg_gcal_t=0.15,            # ASSUMPTION leafy vegetables, 15 kcal per 100 g
    produce_water=0.95,         # ASSUMPTION share of produce fresh mass that is water
    sea_yield_t_ha=26.9,        # EVIDENCE Undaria (sea mustard) floating-rope culture in Korea, tonnes per hectare
    sea_gcal_t=0.45,            # ASSUMPTION raw sea mustard, 45 kcal per 100 g
    sea_harvest=[0, 0.25, 0.25, 0.25, 0.25, 0, 0, 0, 0, 0, 0, 0],   # ASSUMPTION harvest February to May
    hub_days=3.0,               # ASSUMPTION days of city food held in the market hall cold store
    # ---------------- limits from the other designs ----------------
    el_cap_typical=611.982,     # waste design: biogas electricity left after the waste plant, typical year
    el_cap_hard=337.7,          # waste design: the same in its hard year
    heat_cap=1062.636,          # waste design: spare engine heat
    water_cap=144938.4,         # water design: surplus reclaimed water sent to the outfall
    sea_limit_ha=12.6,          # the energy design's own limit for water area beside the platforms (2 x platform area)
)
N = P['people']


def run(gh_m2, vf_m2, sea_ha, sea_scale=1.0, gh_scale=1.0, demand_scale=1.0):
    eaten_t = N * P['eaten_kg'] * 365 / 1000.0 * demand_scale
    eaten_g = N * P['eaten_kcal'] * 365 / 1e6 * demand_scale
    waste_t = P['food_waste_t'] * demand_scale; waste_g = waste_t * P['food_waste_gcal_t']
    supply_t = eaten_t + waste_t; supply_g = eaten_g + waste_g
    gh_t = gh_m2 * P['gh_yield'] / 1000.0 * gh_scale; vf_t = vf_m2 * P['vf_yield'] / 1000.0
    veg_need = N * P['veg_g'] * 365 / 1e6 * demand_scale
    sea_t = sea_ha * P['sea_yield_t_ha'] * sea_scale
    sea_city = min(N * P['seaweed_g'] * 365 / 1e6 * demand_scale, sea_t); sea_exp = sea_t - sea_city
    local_t = gh_t + vf_t + sea_city
    local_g = (gh_t + vf_t) * P['veg_gcal_t'] + sea_city * P['sea_gcal_t']
    imp_t = supply_t - local_t; imp_g = supply_g - local_g
    exp_g = sea_exp * P['sea_gcal_t']
    # monthly cold store: sea mustard arrives February to May, is eaten evenly; run two years to reach a repeating cycle
    gsum = sum(P['ghi'])
    stock = 0.0; months = []
    for year in (0, 1):
        for m in range(12):
            d = DAYS[m] / 365.0
            arrive = sea_city * P['sea_harvest'][m]
            stock += arrive - sea_city * d
            if year == 0 and stock < 0:      # first year: start with enough salted sea mustard to reach the harvest
                stock = 0.0
            if year == 1:
                months.append(dict(month=m + 1, greenhouse_t=gh_t * P['ghi'][m] / gsum, vertical_farm_t=vf_t * d,
                                   sea_harvest_t=sea_t * P['sea_harvest'][m], sea_to_city_t=arrive, sea_export_t=sea_exp * P['sea_harvest'][m],
                                   imports_t=supply_t * d - gh_t * P['ghi'][m] / gsum - vf_t * d - sea_city * d,
                                   sea_stock_end_t=stock))
        if year == 0: open_sea = stock
    # shift so the yearly minimum of the salted stock is zero
    low = min(x['sea_stock_end_t'] for x in months); open_sea -= min(low, 0.0)
    for x in months: x['sea_stock_end_t'] -= min(low, 0.0)
    base = P['hub_days'] / 365.0 * supply_t
    el = dict(greenhouse=gh_m2 * P['gh_el_kwh_m2'] / 1000.0, vertical_farm=vf_t * P['vf_el_kwh_kg'])
    el['total'] = el['greenhouse'] + el['vertical_farm']
    heat = gh_m2 * P['gh_heat_kwh_m2'] / 1000.0
    water = dict(greenhouse=gh_t * P['gh_water_l_kg'], vertical_farm=vf_t * P['vf_water_l_kg'])
    water['greenhouse_in_produce'] = gh_t * P['produce_water']; water['vertical_farm_in_produce'] = vf_t * P['produce_water']
    water['total'] = water['greenhouse'] + water['vertical_farm']
    kpi = dict(net_gcal=exp_g - imp_g, net_pct=100 * (exp_g - imp_g) / supply_g, net_mass_t=sea_exp - imp_t,
               platform_energy_share_pct=100 * (gh_t + vf_t) * P['veg_gcal_t'] / supply_g,
               platform_veg_share_pct=100 * (gh_t + vf_t) / veg_need, local_mass_share_pct=100 * local_t / supply_t,
               sea_ha=sea_ha, sea_times_platform=sea_ha / (P['platform_m2'] / 1e4), electricity_mwh=el['total'], heat_mwh=heat,
               water_m3=water['total'], vf_floor_m2=vf_m2 / P['vf_tiers'] * P['vf_floor_factor'],
               supply_kg_per_person_day=supply_t / N / 365 * 1000, supply_kcal_per_person_day=supply_g / N / 365 * 1e6)
    return dict(gh_m2=gh_m2, vf_m2=vf_m2, sea_ha=sea_ha,
                annual=dict(eaten_t=eaten_t, eaten_gcal=eaten_g, waste_t=waste_t, waste_gcal=waste_g, supply_t=supply_t, supply_gcal=supply_g,
                            gh_t=gh_t, vf_t=vf_t, gh_gcal=gh_t * P['veg_gcal_t'], vf_gcal=vf_t * P['veg_gcal_t'], veg_need_t=veg_need,
                            sea_t=sea_t, sea_city_t=sea_city, sea_export_t=sea_exp, sea_city_gcal=sea_city * P['sea_gcal_t'], sea_export_gcal=exp_g,
                            import_t=imp_t, import_gcal=imp_g),
                electricity=el, heat=heat, water=water, kpi=kpi, months=months,
                stocks=dict(hub=(base + open_sea, base + months[-1]['sea_stock_end_t']), hub_peak=base + max(x['sea_stock_end_t'] for x in months)))


def main():
    HARD = dict(sea_scale=0.70, gh_scale=0.85, demand_scale=1.05)
    def sea_needed(gh, vf, hard):
        for ha in range(0, 3001, 25):
            t = run(gh, vf, float(ha)); s = run(gh, vf, float(ha), **HARD)
            if t['kpi']['net_pct'] >= 10 and (not hard or s['kpi']['net_gcal'] > 0): return float(ha)
        return None
    scan = []
    for gh in (0.0, 4000.0, 8000.0, 11000.0):
        for vf in (0.0, 250.0, 500.0, 1000.0, 2000.0):
            t = run(gh, vf, 0.0); why = []
            if t['kpi']['electricity_mwh'] > P['el_cap_typical']: why.append('electricity above the waste engine surplus')
            elif t['kpi']['electricity_mwh'] > P['el_cap_hard']: why.append('electricity above the waste engine surplus in its hard year')
            if t['kpi']['heat_mwh'] > P['heat_cap']: why.append('heat above the spare engine heat')
            if gh > P['spare_roof_m2'] * 0.75: why.append('more than 75 % of the roof left free of solar panels')
            ha1 = sea_needed(gh, vf, False); ha2 = sea_needed(gh, vf, True)
            scan.append(dict(gh_m2=gh, vf_m2=vf, feasible_on_platform=not why, reasons=why, electricity_mwh=t['kpi']['electricity_mwh'],
                             heat_mwh=t['kpi']['heat_mwh'], platform_veg_share_pct=t['kpi']['platform_veg_share_pct'],
                             platform_energy_share_pct=t['kpi']['platform_energy_share_pct'], sea_ha_typical_only=ha1, sea_ha_with_hard_year=ha2))
    first = max((x for x in scan if x['electricity_mwh'] <= P['el_cap_typical'] and x['heat_mwh'] <= P['heat_cap'] and x['gh_m2'] <= P['spare_roof_m2'] * 0.75),
                key=lambda x: x['platform_veg_share_pct'])
    chosen = max((x for x in scan if x['feasible_on_platform']), key=lambda x: x['platform_veg_share_pct'])
    GH, VF, SEA = chosen['gh_m2'], chosen['vf_m2'], chosen['sea_ha_with_hard_year']
    d = run(GH, VF, SEA); s = run(GH, VF, SEA, **HARD)
    sens = {}
    for name, kw in (('no_sea_farm', dict(sea_ha=0.0)), ('sea_farm_within_12.6_ha', dict(sea_ha=P['sea_limit_ha'])),
                     ('sea_yield_minus_50pct', dict(sea_scale=0.5)), ('sea_yield_doubled', dict(sea_scale=2.0)),
                     ('diet_plus_15pct', dict(demand_scale=1.15)), ('no_vertical_farm', dict(vf_m2=0.0)), ('no_greenhouses', dict(gh_m2=0.0))):
        b = dict(gh_m2=GH, vf_m2=VF, sea_ha=SEA); b.update(kw); t = run(**b)
        sens[name] = dict(net_gcal=t['kpi']['net_gcal'], net_pct=t['kpi']['net_pct'], import_t=t['annual']['import_t'], export_t=t['annual']['sea_export_t'],
                          platform_veg_share_pct=t['kpi']['platform_veg_share_pct'], electricity_mwh=t['kpi']['electricity_mwh'])
    out = dict(params=P, hard_definition=HARD, scan=scan,
               selection=dict(options=len(scan),
                              rule='on the platforms: the greenhouse and vertical farm sizes that give the most vegetables while staying inside the '
                                   'waste engine\'s spare electricity (typical and hard year) and spare heat and using at most 75 % of the roof '
                                   'left free of solar panels; at sea: the smallest farm, in 25 ha steps, that makes food energy exported minus '
                                   'imported >= +10 % of the city\'s supply in a typical year and > 0 in a hard year',
                              first_pass={k: first[k] for k in ('gh_m2', 'vf_m2', 'electricity_mwh', 'sea_ha_typical_only')},
                              chosen=dict(gh_m2=GH, vf_m2=VF, sea_ha=SEA, electricity_mwh=chosen['electricity_mwh'])),
               design=d, hard=s, sensitivity=sens)
    json.dump(out, open(os.path.join(HERE, 'results.json'), 'w'), indent=1)
    for x in scan: print(x['gh_m2'], x['vf_m2'], round(x['electricity_mwh']), round(x['heat_mwh']), round(x['platform_veg_share_pct'], 1), x['sea_ha_typical_only'], x['sea_ha_with_hard_year'], x['feasible_on_platform'])
    print('first', out['selection']['first_pass']); print('chosen', out['selection']['chosen'])
    print({k: round(v, 1) for k, v in d['annual'].items()}); print({k: round(v, 2) for k, v in d['kpi'].items()})
    print(d['electricity'], d['heat'], d['water'], d['stocks'])
    print('hard', {k: round(v, 2) for k, v in s['kpi'].items()})
    for n_, v in sens.items(): print(n_, {k: round(x, 1) for k, x in v.items()})


if __name__ == '__main__':
    main()
