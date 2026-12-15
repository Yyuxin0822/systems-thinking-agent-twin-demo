"""Daily waste balance for the floating-city waste system (365 days). Mass in wet tonnes; biogas also in m3 and MWh of fuel.
Generation shapes are synthetic; composition, capture rates and yields are assumptions unless marked as cited in ledger-waste.json."""
import json, math, os, sys

POP = 12000
MD = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
SLUDGE = json.load(open('water_results.json'))['S_selected']['annual']['biosolids_water'] if os.path.exists('water_results.json') else 7000.0
FOOD = json.load(open('food_results.json'))['F_selected']['annual'] if os.path.exists('food_results.json') else None
MAT = json.load(open('materials_results.json'))['M_selected']['annual'] if os.path.exists('materials_results.json') else None
BASE = dict(
    shell_t=MAT['shells'] if MAT else 0.0,   # shells collected separately for the mineral works (coupled materials system)
    gh_res_t=FOOD['gh_residue'] if FOOD else 0.0, hub_spoil_t=FOOD['spoil'] if FOOD else 0.0,   # crop residues and spoiled produce (coupled food system)
    gen_kg=1.17, f_food=0.27, f_rec=0.40, cap_food=0.90, cap_rec=0.85, mrf_rec=0.88, res_org=0.20, res_rec=0.10, gen_mult=1.0,
    marine_t=100.0, marine_rec=0.30, ext_org_t=2600.0, garden_t=14.0, sludge_t=SLUDGE,
    ts_food=0.24, vs_food=0.92, y_food=642 * 0.85, ts_fines=0.40, vs_fines=0.60, y_fines=300.0,
    ts_sludge=0.044, vs_sludge=0.75, y_sludge=405.0,
    rho_gas=1.2, kwh_m3=6.18, hrt=25.0, k_gas=0.2, holder_m3=1500.0, chp_fuel_mw=0.45, eta_e=0.35, eta_h=0.50,
    dig_heat_kwh_t=35.0, capture_solids=0.95, ts_cake=0.25, compost_loss=0.40, compost_local_t=47.0, maturation_d=60.0,
    e_collect=10.0, e_mrf=30.0, e_dig=20.0, e_compost=15.0, ship_every=7,
)


def run(**o):
    p = dict(BASE); p.update(o)
    gen_d = POP * p['gen_kg'] / 1000 * p['gen_mult']
    keys = ['shells', 'gh_res', 'hub_spoil', 'generated', 'food_cap', 'rec_cap', 'mixed', 'marine', 'mrf_in', 'recyclables_out', 'fines', 'disposal', 'ext_org', 'sludge', 'dig_in',
            'gas_m3', 'gas_t', 'digestate', 'cake', 'centrate', 'garden', 'compost_made', 'compost_loss', 'compost_local', 'compost_export',
            'chp_fuel', 'chp_e', 'chp_h', 'chp_loss', 'dig_heat', 'heat_export', 'flare_m3', 'e_collect', 'e_mrf', 'e_dig', 'e_compost']
    A = dict.fromkeys(keys, 0.0)
    feed_mean = (gen_d * p['f_food'] * p['cap_food'] + (p['ext_org_t'] + p['sludge_t']) / 365)
    dig = feed_mean * p['hrt'] * 1.15; dig_ts = dig * 0.06; pool = 0.0; holder = 0.5 * p['holder_m3']
    comp = 0.0; bales = 0.0; s0 = None; day = 0
    for warm in (True, False):          # one warm-up year so stocks start near their operating level
        if not warm: s0 = (dig, holder, comp, bales)
        day = 0
        for m, nd in enumerate(MD):
            for _ in range(nd):
                seas = 1 + 0.08 * math.sin(2 * math.pi * (day - 110) / 365)        # slightly more waste in summer
                g = gen_d * seas
                food = g * p['f_food']; rec = g * p['f_rec']; res = g - food - rec
                shells = p['shell_t'] / 365
                food_c = food * p['cap_food'] - shells; rec_c = rec * p['cap_rec']
                mixed = res + (food - food_c - shells) + (rec - rec_c)
                marine = p['marine_t'] / 365 * (1 + 0.8 * math.sin(2 * math.pi * (day - 120) / 365))
                grow = max(0.0, math.sin(2 * math.pi * (day - 80) / 365)); garden = p['garden_t'] / 365 * grow * math.pi / 2
                # materials recovery facility
                rec_out = rec_c * p['mrf_rec'] + mixed * p['res_rec'] + marine * p['marine_rec']
                fines = mixed * p['res_org']
                disposal = rec_c + mixed + marine - rec_out - fines
                bales += rec_out
                shipped = bales if day % p['ship_every'] == 0 else 0.0; bales -= shipped
                # digester
                ext = p['ext_org_t'] / 365; sl = p['sludge_t'] / 365
                farm = (p['gh_res_t'] + p['hub_spoil_t']) / 365
                feed = food_c + fines + ext + sl + farm
                ts_in = (food_c + ext) * p['ts_food'] + farm * 0.10 + fines * p['ts_fines'] + sl * p['ts_sludge']
                pool += (food_c + ext) * p['ts_food'] * p['vs_food'] * p['y_food'] + farm * 0.10 * 0.85 * 450.0 + fines * p['ts_fines'] * p['vs_fines'] * p['y_fines'] + sl * p['ts_sludge'] * p['vs_sludge'] * p['y_sludge']
                gas = pool * p['k_gas']; pool -= gas; gas_t = gas * p['rho_gas'] / 1000
                dig += feed - gas_t; dig_ts += ts_in - gas_t
                out = dig / p['hrt']; out_ts = dig_ts / p['hrt']; dig -= out; dig_ts -= out_ts
                # gas holder and CHP
                holder += gas
                burn = min(holder, p['chp_fuel_mw'] * 24 * 1000 / p['kwh_m3']); holder -= burn
                flare = max(0.0, holder - p['holder_m3']); holder -= flare
                fuel = burn * p['kwh_m3'] / 1000; ce = fuel * p['eta_e']; chh = fuel * p['eta_h']
                dh = min(chh, feed * p['dig_heat_kwh_t'] / 1000)
                # dewatering and composting
                cake = out_ts * p['capture_solids'] / p['ts_cake']; cen = out - cake
                cin = cake + garden; made = cin * (1 - p['compost_loss']); comp += made
                rel = comp / p['maturation_d']; comp -= rel
                local = min(rel, p['compost_local_t'] / 365 * grow * math.pi / 2); cexp = rel - local
                if warm: day += 1; continue
                for kk, v in (('shells', shells), ('gh_res', p['gh_res_t'] / 365), ('hub_spoil', p['hub_spoil_t'] / 365), ('generated', g), ('food_cap', food_c), ('rec_cap', rec_c), ('mixed', mixed), ('marine', marine), ('mrf_in', rec_c + mixed + marine),
                              ('recyclables_out', shipped), ('fines', fines), ('disposal', disposal), ('ext_org', ext), ('sludge', sl), ('dig_in', feed),
                              ('gas_m3', gas), ('gas_t', gas_t), ('digestate', out), ('cake', cake), ('centrate', cen), ('garden', garden),
                              ('compost_made', made), ('compost_loss', cin - made), ('compost_local', local), ('compost_export', cexp),
                              ('chp_fuel', fuel), ('chp_e', ce), ('chp_h', chh), ('chp_loss', fuel - ce - chh), ('dig_heat', dh), ('heat_export', chh - dh),
                              ('flare_m3', flare), ('e_collect', (g + marine) * p['e_collect'] / 1000), ('e_mrf', (rec_c + mixed + marine) * p['e_mrf'] / 1000),
                              ('e_dig', feed * p['e_dig'] / 1000), ('e_compost', cin * p['e_compost'] / 1000)):
                    A[kk] += v
                day += 1
    A.update(dig0=s0[0], hold0=s0[1], comp0=s0[2], bales0=s0[3], dig1=dig, hold1=holder, comp1=comp, bales1=bales)
    A['burn_m3'] = A['chp_fuel'] * 1000 / p['kwh_m3']
    elec = A['e_collect'] + A['e_mrf'] + A['e_dig'] + A['e_compost']
    recovered = A['recyclables_out'] + A['compost_export'] + A['compost_local']
    ext_in = A['ext_org'] + A['marine']
    own_to_disposal = A['disposal'] - A['marine'] * (1 - p['marine_rec'])
    kpi = dict(electricity_MWh=elec, recovered_t=recovered, disposal_t=A['disposal'], external_intake_t=ext_in,
               net_disposal_burden_removed_t=ext_in - A['disposal'], strict_net_t=A['marine'] - A['disposal'],
               diversion_of_city_waste=1 - own_to_disposal / A['generated'], chp_minus_centre_MWh=A['chp_e'] - elec)
    return dict(params=p, annual=A, kpi=kpi)


if __name__ == '__main__':
    out = {'W_selected': run(), 'W_stress': run(gen_mult=1.15, cap_food=0.80, cap_rec=0.70),
           'W_no_external_organics': run(ext_org_t=0.0, chp_fuel_mw=0.25), 'W_pneumatic_collection': run(e_collect=80.0),
           'W_no_residual_sorting': run(res_org=0.0, res_rec=0.0)}
    json.dump(out, open(sys.argv[1], 'w'), indent=1)
    for n, r in out.items():
        a, q = r['annual'], r['kpi']
        print(f"{n:24s} gen {a['generated']:6.0f} disp {a['disposal']:6.0f} rec {a['recyclables_out']:6.0f} digIn {a['dig_in']:6.0f} gas {a['gas_m3']:8.0f} flare {a['flare_m3']:6.0f} chpE {a['chp_e']:5.0f} heatExp {a['heat_export']:5.0f} elec {q['electricity_MWh']:5.0f} compost {a['compost_export']+a['compost_local']:5.0f} centrate {a['centrate']:6.0f} net {q['net_disposal_burden_removed_t']:6.0f} strict {q['strict_net_t']:6.0f} div {q['diversion_of_city_waste']:.2f}")
