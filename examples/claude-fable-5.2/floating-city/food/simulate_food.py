"""Daily food balance for the floating-city food system (365 days). Mass in tonnes as purchased (fresh weight; shellfish shell-on).
Yields, harvest calendars and diet splits are assumptions unless marked as cited in ledger-food.json."""
import json, math, sys

POP = 12000
MD = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
LIGHT = [3.25, 3.25, 5.33, 5.33, 5.33, 5.29, 5.29, 5.29, 3.67, 3.67, 3.67, 3.25]   # same seasonal light shape as the PV model
WASTE = json.load(open('waste_results.json'))['W_selected']
FOOD_WASTE_KG = WASTE['params']['gen_kg'] * WASTE['params']['f_food']               # kg/person/day, from the waste model
BASE = dict(
    eaten_kg=1.28, kcal_intake=1859.0, protein_share=0.16, waste_kcal_density=0.5,
    veg_g=360.0, seaweed_g=25.0, shellfish_g=55.0,                 # purchased, g/person/day
    gh_ha=2.0, gh_grow_frac=0.8, gh_yield=35.0, gh_residue=0.20, gh_kwh_m2=20.0, gh_heat_kwhth_m2=50.0, gh_water_l_kg=20.0,
    beds_m2=4000.0, beds_yield=3.0,
    mussel_ha=10.0, mussel_yield=40.0, kelp_ha=10.0, kelp_yield=50.0, yield_mult=1.0,
    store_days=dict(veg=3.0, seaweed=180.0, shellfish=60.0), spoil_veg=0.03,
    hub_mwh=200.0, boat_mwh=30.0,
    kcal=dict(veg=250.0, seaweed=430.0, shellfish=0.25 * 860.0), prot=dict(veg=0.012, seaweed=0.017, shellfish=0.25 * 0.119),   # per kg / fraction, as purchased
    vf_kwh_kg=10.0, vf_yield=80.0,
)


def run(**o):
    p = dict(BASE); p.update(o); ym = p['yield_mult']
    waste_kg = FOOD_WASTE_KG
    purchased_kg = p['eaten_kg'] + waste_kg
    kcal_purch = p['kcal_intake'] * (1 + p['waste_kcal_density'] * waste_kg / p['eaten_kg'])
    prot_purch = p['kcal_intake'] * p['protein_share'] / 4 * (kcal_purch / p['kcal_intake'])      # g/person/day
    dem = dict(veg=POP * p['veg_g'] / 1e6, seaweed=POP * p['seaweed_g'] / 1e6, shellfish=POP * p['shellfish_g'] / 1e6)  # t/day
    other_d = POP * purchased_kg / 1000 - sum(dem.values())
    gh_total = p['gh_ha'] * 1e4 * p['gh_grow_frac'] * p['gh_yield'] / 1000 * ym
    beds_total = p['beds_m2'] * p['beds_yield'] / 1000 * ym
    mus_total = p['mussel_ha'] * p['mussel_yield'] * ym; kelp_total = p['kelp_ha'] * p['kelp_yield'] * ym
    lsum = sum(LIGHT[m] * MD[m] for m in range(12))
    cats = ('veg', 'seaweed', 'shellfish')
    A = dict.fromkeys(['gh_gross', 'gh_market', 'gh_residue', 'beds', 'mussel_harvest', 'kelp_harvest', 'mussel_growth', 'kelp_growth', 'spoil', 'other_import',
                       'to_buildings', 'eaten', 'food_waste'] + [f'{x}_{c}' for x in ('imp', 'exp', 'dem') for c in cats], 0.0)
    inv = {c: dem[c] * min(p['store_days'][c], 2.0) for c in cats}
    # standing biomass: mussels seeded 1 Apr, harvested Oct-Mar; kelp seeded 1 Nov, harvested Apr-Jun
    mus = 0.0; kelp = 0.0; s0 = None
    for warm in (True, False):
        if not warm: s0 = (dict(inv), mus, kelp)
        day = 0
        for m, nd in enumerate(MD):
            for _ in range(nd):
                gh = gh_total * LIGHT[m] / lsum; market = gh * (1 - p['gh_residue'])
                grow = max(0.0, math.sin(2 * math.pi * (day - 80) / 365)); beds = beds_total / 365 * grow * math.pi / 2
                mg = mus_total / 365; kg_ = kelp_total / 212 if (m >= 10 or m <= 5) else 0.0            # kelp grows Nov-Jun
                mus += mg; kelp += kg_
                mh = min(mus, mus_total / 182) if (m >= 9 or m <= 2) else 0.0; mus -= mh
                kh = min(kelp, kelp_total / 91) if 3 <= m <= 5 else 0.0; kelp -= kh
                if m == 5 and _ == nd - 1: kh += kelp; kelp = 0.0                                        # clear the lines at end of June
                spoil = (market + beds) * p['spoil_veg']
                inv['veg'] += market + beds - spoil; inv['seaweed'] += kh; inv['shellfish'] += mh
                rec = {}
                for c in cats:
                    inv[c] -= dem[c]; imp = 0.0
                    if inv[c] < 0: imp = -inv[c]; inv[c] = 0.0
                    cap = dem[c] * p['store_days'][c]; exp = max(0.0, inv[c] - cap); inv[c] -= exp
                    rec[c] = (imp, exp)
                if not warm:
                    for kk, v in (('gh_gross', gh), ('gh_market', market), ('gh_residue', gh - market), ('beds', beds), ('mussel_harvest', mh), ('kelp_harvest', kh),
                                  ('mussel_growth', mg), ('kelp_growth', kg_), ('spoil', spoil), ('other_import', other_d), ('to_buildings', other_d + sum(dem.values())),
                                  ('eaten', POP * p['eaten_kg'] / 1000), ('food_waste', POP * waste_kg / 1000)):
                        A[kk] += v
                    for c in cats:
                        A[f'imp_{c}'] += rec[c][0]; A[f'exp_{c}'] += rec[c][1]; A[f'dem_{c}'] += dem[c]
                day += 1
    A.update({f'inv0_{c}': s0[0][c] for c in cats}); A.update({f'inv1_{c}': inv[c] for c in cats})
    A.update(mus0=s0[1], mus1=mus, kelp0=s0[2], kelp1=kelp)
    K = p['kcal']; PR = p['prot']
    kcal_tot = POP * kcal_purch * 365 / 1e6; prot_tot = POP * prot_purch * 365 / 1e6        # Gcal/yr, t/yr
    prod = dict(veg=A['gh_market'] + A['beds'] - A['spoil'], seaweed=A['kelp_harvest'], shellfish=A['mussel_harvest'])
    kcal_prod = sum(prod[c] * K[c] for c in cats) / 1000; prot_prod = sum(prod[c] * PR[c] for c in cats)
    kcal_exp = sum(A[f'exp_{c}'] * K[c] for c in cats) / 1000; prot_exp = sum(A[f'exp_{c}'] * PR[c] for c in cats)
    kcal_imp_cat = sum(A[f'imp_{c}'] * K[c] for c in cats) / 1000; prot_imp_cat = sum(A[f'imp_{c}'] * PR[c] for c in cats)
    kcal_dem_cat = sum(A[f'dem_{c}'] * K[c] for c in cats) / 1000; prot_dem_cat = sum(A[f'dem_{c}'] * PR[c] for c in cats)
    kcal_other = kcal_tot - kcal_dem_cat; prot_other = prot_tot - prot_dem_cat
    mass_imp = A['other_import'] + sum(A[f'imp_{c}'] for c in cats); mass_exp = sum(A[f'exp_{c}'] for c in cats)
    gh_m2 = p['gh_ha'] * 1e4
    energy = dict(greenhouse_e=gh_m2 * p['gh_kwh_m2'] / 1000, greenhouse_heat=gh_m2 * p['gh_heat_kwhth_m2'] / 1000, hub=p['hub_mwh'], boats=p['boat_mwh'])
    water = dict(greenhouse_use_m3=A['gh_gross'] * p['gh_water_l_kg'], greenhouse_roof_rain_m3=gh_m2 * 1.5191 * 0.9)
    kpi = dict(purchased_t=A['to_buildings'], kcal_total_Gcal=kcal_tot, protein_total_t=prot_tot, kcal_produced_Gcal=kcal_prod, protein_produced_t=prot_prod,
               kcal_share=kcal_prod / kcal_tot, protein_share=prot_prod / prot_tot, mass_share=sum(prod.values()) / A['to_buildings'],
               kcal_import_Gcal=kcal_other + kcal_imp_cat, kcal_export_Gcal=kcal_exp, protein_import_t=prot_other + prot_imp_cat, protein_export_t=prot_exp,
               kcal_other_Gcal=kcal_other, protein_other_t=prot_other, mass_import_t=mass_imp, mass_export_t=mass_exp,
               net={c: A[f'exp_{c}'] - A[f'imp_{c}'] for c in cats}, production=prod,
               mussel_ha_for_protein_net_positive=prot_tot / (p['mussel_yield'] * ym * PR['shellfish']),
               greenhouse_ha_for_vegetable_self_supply=A['dem_veg'] / (p['gh_grow_frac'] * p['gh_yield'] * ym * (1 - p['gh_residue']) * (1 - p['spoil_veg']) * 10),
               vertical_farm_all_vegetables_MWh=A['dem_veg'] * p['vf_kwh_kg'], vertical_farm_growing_area_m2=A['dem_veg'] * 1000 / p['vf_yield'],
               electricity_MWh=energy['greenhouse_e'] + energy['hub'] + energy['boats'], heat_MWh_th=energy['greenhouse_heat'])
    return dict(params=p, annual=A, energy=energy, water=water, kpi=kpi)


if __name__ == '__main__':
    out = {'F_selected': run(), 'F_poor_harvest': run(yield_mult=0.7), 'F_greenhouse_4ha': run(gh_ha=4.0), 'F_ocean_farm_60ha': run(mussel_ha=40.0, kelp_ha=20.0)}
    json.dump(out, open(sys.argv[1], 'w'), indent=1)
    for n, r in out.items():
        q = r['kpi']
        print(f"{n:20s} purchased {q['purchased_t']:6.0f} kcal {q['kcal_share']:.3f} prot {q['protein_share']:.3f} mass {q['mass_share']:.3f} net {dict((k, round(v)) for k, v in q['net'].items())} imp {q['mass_import_t']:6.0f} exp {q['mass_export_t']:5.0f} elec {q['electricity_MWh']:.0f} heat {q['heat_MWh_th']:.0f}")
    q = out['F_selected']['kpi']; print({k: round(v) for k, v in q.items() if isinstance(v, float) and v > 5}); print(out['F_selected']['water'])
