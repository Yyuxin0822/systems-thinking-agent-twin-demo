"""Daily water balance for the floating-city water system (synthetic year, 365 days). Units: m3/day, totals m3/yr.
Rainfall is a SYNTHETIC daily series scaled to the cited annual total; demand splits and recoveries are assumptions."""
import json, os, random, sys

POP = 12000
MD = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
RAIN_M = [34.5, 49.6, 89.7, 140, 155, 188, 327, 266, 160, 79, 50, 33]   # Jan-Mar cited (KMA 1991-2020); rest approximate shape
RAIN_ANNUAL = 1519.1                                                     # mm, WMO/NOAA normals for Busan
WET_DAYS = 75
SEAS = [0.2, 0.3, 0.6, 1.0, 1.4, 1.5, 1.6, 1.8, 1.3, 0.9, 0.5, 0.3]      # irrigation / evapotranspiration seasonality (assumed)

CENTRATE_D = json.load(open('waste_results.json'))['W_selected']['annual']['centrate'] / 365 if os.path.exists('waste_results.json') else 0.0   # digester return liquor (coupled waste system)

BASE = dict(
    centrate_d=CENTRATE_D,
    potable_l=80.0, np_build_l=30.0, irr_l=10.0, demand_mult=1.0, rain_mult=1.0, seed=5,
    eff_catch_m2=31500 * 0.9 + 22050 * 0.75 + 9450 * 0.25, site_m2=63000.0,
    cistern=5000.0, rain_treat_cap=800.0, rain_treat_loss=0.02,
    potable_res=3000.0, leak=0.02,
    f_consumed=0.08, f_grey=0.65, np_evap=0.05,
    gw_recovery=0.95, awp_recovery=0.80, awp_cap=600.0,
    ww_recovery=0.97,
    wetland_m2=6000.0, wetland_et_mm=1000.0,
    reclaimed_res=2000.0, export_cap=800.0,
    desal_cap=700.0, desal_recovery=0.45,
    reuse=True, desal_outage=(), awp_outage=(),
    e_desal=4.0, e_rain=0.3, e_gw=0.8, e_awp=1.75, e_ww=1.0, e_dist=0.4, e_wet=0.05,
)


def rainfall(rng, mult):
    scale = RAIN_ANNUAL / sum(RAIN_M) * mult
    out = []
    for m, nd in enumerate(MD):
        nwet = max(2, round(WET_DAYS * (RAIN_M[m] ** 0.5) / sum(x ** 0.5 for x in RAIN_M)))
        days = set(rng.sample(range(nd), min(nwet, nd)))
        w = {d: rng.expovariate(1.0) for d in days}
        s = sum(w.values())
        out += [(m, RAIN_M[m] * scale * w[d] / s if d in days else 0.0) for d in range(nd)]
    return out


def run(**over):
    p = dict(BASE); p.update(over)
    rng = random.Random(p['seed'])
    rain = rainfall(rng, p['rain_mult'])
    k = p['demand_mult']
    P = POP * p['potable_l'] / 1000 * k; NPB = POP * p['np_build_l'] / 1000 * k
    irr_mean = POP * p['irr_l'] / 1000 * k
    smean = sum(SEAS[m] * MD[m] for m in range(12)) / 365
    keys = ['rain_gross', 'harvest', 'not_harvested', 'cis_overflow', 'rain_to_works', 'backwash', 'awp_feed', 'awp_prod', 'awp_conc',
            'desal_prod', 'desal_intake', 'brine', 'imp', 'potable', 'leak', 'consumed', 'grey', 'black', 'np_build', 'np_evap',
            'gw_to_awp', 'gw_to_res', 'gw_reject', 'ww_in', 'effluent', 'biosolids_water', 'centrate', 'wet_rain', 'wet_et', 'polished',
            'irrigation', 'export', 'res_overflow', 'np_short']
    A = dict.fromkeys(keys, 0.0)
    cis = 0.5 * p['cistern']; pot = p['potable_res']; rec = 0.5 * p['reclaimed_res']
    s0 = (cis, pot, rec)
    peak = dict(desal=0.0, imp=0.0, export=0.0)
    for day, (m, r) in enumerate(rain):
        # --- rain
        gross = r / 1000 * p['site_m2']; harv = r / 1000 * p['eff_catch_m2']
        A['rain_gross'] += gross; A['harvest'] += harv; A['not_harvested'] += gross - harv
        cis += harv
        # --- demand
        np_b = NPB; irr = 0.0 if r > 5 else irr_mean * SEAS[m] / smean
        pot_dem = P if p['reuse'] else P + np_b + irr
        need = pot_dem * (1 + p['leak'])
        pot -= need
        room = p['potable_res'] - pot
        # rain first
        feed = min(cis, p['rain_treat_cap'], room / (1 - p['rain_treat_loss'])); cis -= feed
        rw = feed * (1 - p['rain_treat_loss']); bw = feed - rw; pot += rw; room -= rw
        over = max(0.0, cis - p['cistern']); cis -= over
        # buildings
        consumed = P * p['f_consumed']; grey = P * p['f_grey']; black = P - consumed - grey
        npe = np_b * p['np_evap']; black += np_b - npe
        gw_ok = grey * p['gw_recovery']; gw_rej = grey - gw_ok
        if not p['reuse']:
            black += grey; grey = gw_ok = gw_rej = 0.0
        # advanced purification of reclaimed greywater
        awp_feed = 0.0 if (day in p['awp_outage'] or not p['reuse']) else min(gw_ok, p['awp_cap'], room / p['awp_recovery'])
        awp_prod = awp_feed * p['awp_recovery']; pot += awp_prod; room -= awp_prod
        gw_res = gw_ok - awp_feed
        # desalination
        des = 0.0 if day in p['desal_outage'] else min(p['desal_cap'], room); pot += des; room -= des
        imp = 0.0
        if pot < 0: imp = -pot; pot = 0.0
        # wastewater
        ww_in = black + gw_rej + bw + p['centrate_d']; eff = ww_in * p['ww_recovery']; bio = ww_in - eff
        wr = r / 1000 * p['wetland_m2']; wet = p['wetland_et_mm'] / 365 / 1000 * p['wetland_m2'] * SEAS[m] / smean
        wet = min(wet, eff + wr); pol = eff + wr - wet
        # reclaimed reservoir
        if p['reuse']:
            rec += pol + gw_res
            use = np_b + irr; short = max(0.0, use - rec)
            if short > 0: irr = max(0.0, irr - short); use = np_b + irr
            rec -= use
            surplus = max(0.0, rec - p['reclaimed_res']); rec -= surplus
            exp = min(surplus, p['export_cap']); ro = surplus - exp
        else:
            short = 0.0; exp = 0.0; ro = pol
        for kk, v in (('cis_overflow', over), ('rain_to_works', feed), ('backwash', bw), ('awp_feed', awp_feed), ('awp_prod', awp_prod),
                      ('awp_conc', awp_feed - awp_prod), ('desal_prod', des), ('desal_intake', des / p['desal_recovery']),
                      ('brine', des / p['desal_recovery'] - des), ('imp', imp), ('potable', pot_dem), ('leak', pot_dem * p['leak']),
                      ('consumed', consumed), ('grey', grey), ('black', black), ('np_build', np_b), ('np_evap', npe),
                      ('gw_to_awp', awp_feed), ('gw_to_res', gw_res), ('gw_reject', gw_rej), ('ww_in', ww_in), ('effluent', eff),
                      ('biosolids_water', bio), ('centrate', p['centrate_d']), ('wet_rain', wr), ('wet_et', wet), ('polished', pol), ('irrigation', irr),
                      ('export', exp), ('res_overflow', ro), ('np_short', short)):
            A[kk] += v
        peak['desal'] = max(peak['desal'], des); peak['imp'] = max(peak['imp'], imp); peak['export'] = max(peak['export'], exp)
    A.update(cis0=s0[0], pot0=s0[1], rec0=s0[2], cis1=cis, pot1=pot, rec1=rec)
    delivered = A['potable'] + (A['np_build'] + A['irrigation'] + A['export'] if p['reuse'] else 0)
    energy = dict(desal=A['desal_prod'] * p['e_desal'], rain=A['rain_to_works'] * p['e_rain'], greywater=A['grey'] * p['e_gw'],
                  purification=A['awp_prod'] * p['e_awp'], wastewater=A['ww_in'] * p['e_ww'], distribution=delivered * p['e_dist'],
                  wetlands=A['effluent'] * p['e_wet'])
    energy = {kk: v / 1000 for kk, v in energy.items()}   # MWh/yr
    supply = A['rain_to_works'] - A['backwash'] + A['awp_prod'] + A['desal_prod'] + A['imp']
    kpi = dict(net_export=A['export'] - A['imp'], electricity_MWh=sum(energy.values()),
               total_demand=A['potable'] + (A['np_build'] + A['irrigation'] if p['reuse'] else 0),
               rain_share_potable=(A['rain_to_works'] - A['backwash']) / supply, reuse_share_potable=A['awp_prod'] / supply,
               desal_share_potable=A['desal_prod'] / supply,
               kwh_per_m3_demand=sum(energy.values()) * 1000 / (A['potable'] + (A['np_build'] + A['irrigation'] if p['reuse'] else 0)))
    return dict(params={kk: (list(v) if isinstance(v, (tuple, range)) else v) for kk, v in p.items()}, annual=A, energy=energy, peak=peak, kpi=kpi)


if __name__ == '__main__':
    ST = dict(rain_mult=0.6, demand_mult=1.15, seed=9)
    out = {
        'S_selected': run(),
        'S_dry_stress': run(**ST),
        'S_desal_outage_30d': run(desal_outage=tuple(range(0, 30))),
        'S_purification_outage_30d_dry': run(awp_outage=tuple(range(0, 30)), **ST),
        'N_no_potable_reuse': run(awp_cap=0.0, desal_cap=1200.0),
        'D_desal_only_no_reuse': run(reuse=False, desal_cap=1800.0),
        'S_cistern_3000': run(cistern=3000.0),
    }
    json.dump(out, open(sys.argv[1], 'w'), indent=1)
    for n, r in out.items():
        a, q = r['annual'], r['kpi']
        print(f"{n:30s} dem {q['total_demand']:8.0f} rain {a['rain_to_works']:6.0f} ovf {a['cis_overflow']:6.0f} awp {a['awp_prod']:7.0f} desal {a['desal_prod']:7.0f} "
              f"imp {a['imp']:6.0f} exp {a['export']:6.0f} resOvf {a['res_overflow']:6.0f} net {q['net_export']:7.0f} MWh {q['electricity_MWh']:6.0f} kWh/m3 {q['kwh_per_m3_demand']:.2f} short {a['np_short']:.0f} pkDes {r['peak']['desal']:.0f}")
