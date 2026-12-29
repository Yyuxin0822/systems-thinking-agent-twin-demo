"""INTEGRATED energy + water + waste + food + materials design for a 6.3 ha / 12,000-person floating city.
Run: python3 calculations.py  -> graph.json, ledger.json, calculations.md, design-report.pdf, figures/
Units: energy MWh/yr; water m3/yr; waste, food, materials t/yr. Balances: energy at every asset; total mass at every asset
(water at 1 t/m3 + waste + food + materials), because mass moves between systems (food becomes waste, sludge becomes digester feed).
Protein, food energy and nitrogen are attribute flows used for KPIs (not balanced at every asset).
The five single-system folders are read only for the KPI comparison table; nothing in them is changed.
"""
import os, sys, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from emm_lib import Design, fmt, dispatch
import city_basis as cb

REQ = {'energy': ('MWh/year', 'MWh', 1.0), 'water': ('m3/year', 'm3', 1.0), 'waste': ('t/year', 't', 1.0), 'food': ('t/year', 't', 1.0), 'materials': ('t/year', 't', 1.0)}
D = Design('fc2i', 'Floating city - integrated energy, water, waste, food and materials design', REQ,
           other_units={'protein': ('t protein/year', 't protein', 1.0), 'foodenergy': ('Gcal/year', 'Gcal', 1.0), 'nitrogen': ('t N/year', 't N', 1.0)},
           space=cb.SPACE, period=cb.PERIOD, closure=[{'energy': 1.0}, {'water': 1.0, 'waste': 1.0, 'food': 1.0, 'materials': 1.0}], model_path=os.path.join(HERE, 'model.json'))
A = D.assume; calc = []; P = cb.POP; K = P * 365 / 1000; GHI = cb.GHI; roof = cb.ROOF_M2; deck = cb.DECK_M2
A('G1', 'Platform 6.3 ha and 12,000 residents (given)', None, '', 'prompt')
A('G2', 'Setting, built form, climate and all coefficients are carried over from the five single-system designs unless listed as revised below', None, '', 'assumed; see single-system reports for each coefficient')

# =============================================================== FOOD (sizes shellfish lease; fixes kitchen waste and farm loads)
diet = dict(staples=(330, 0.08, 3100), pulses=(80, 0.22, 3800), oils_sugar=(60, 0.0, 7500), vegetables=(350, 0.015, 300), fruit=(200, 0.007, 550),
            shellfish=(50, 0.12, 860), fish=(40, 0.19, 1300), seaweed=(20, 0.02, 400), eggs_dairy=(150, 0.09, 1300), mushrooms=(20, 0.03, 250), other=(100, 0.03, 2000))
KF = P * 365 / 1e6; c_waste, hub_loss, res_sh = 0.12, 0.02, 0.75
sup = {k: v[0] * KF for k, v in diet.items()}; pr = lambda k, t: t * diet[k][1]; kc = lambda k, t: t * diet[k][2] / 1000
S = sum(sup.values()); S_p = sum(pr(k, t) for k, t in sup.items()); S_k = sum(kc(k, t) for k, t in sup.items())
need = {k: t / (1 - hub_loss) for k, t in sup.items()}
vf_t, gh_m2, gh_y, resid_c = 400.0, 8000.0, 40.0, 0.20; gh_t = gh_m2 * gh_y / 1000; veg_local = vf_t + gh_t
mush_t = need['mushrooms']; ras_t = 50.0; fish_local = 0.5 * ras_t; byp = 150.0; my, meat, shell = 60.0, 0.30, 0.50; sw_ha, sw_y = 6.0, 30.0
local = dict(vegetables=veg_local, mushrooms=mush_t, shellfish=need['shellfish'], seaweed=need['seaweed'], fish=fish_local)
imp = {k: need[k] - local.get(k, 0.0) for k in need}; imp = {k: v for k, v in imp.items() if v > 1e-6}
imp_p = sum(pr(k, t) for k, t in imp.items()); imp_k = sum(kc(k, t) for k, t in imp.items())
sw_t = sw_ha * sw_y; sw_exp = sw_t - need['seaweed']
lease_ha = math.ceil(((1.10 * imp_p - pr('seaweed', sw_exp)) / diet['shellfish'][1] + need['shellfish'] + byp) / meat / my / 5) * 5
landed = lease_ha * my; meat_t = landed * meat; shell_t = landed * shell; liquor_p = landed - meat_t - shell_t; meat_exp = meat_t - need['shellfish'] - byp
exp_p = pr('shellfish', meat_exp) + pr('seaweed', sw_exp); exp_k = kc('shellfish', meat_exp) + kc('seaweed', sw_exp)
prod_p = pr('shellfish', meat_t - byp) + pr('seaweed', sw_t) + pr('vegetables', veg_local) + pr('mushrooms', mush_t) + pr('fish', fish_local)
prod_k = kc('shellfish', meat_t - byp) + kc('seaweed', sw_t) + kc('vegetables', veg_local) + kc('mushrooms', mush_t) + kc('fish', fish_local)
H_in = sum(need.values()); H_loss = H_in - S
fw_res, fw_com = c_waste * S * res_sh, c_waste * S * (1 - res_sh)
Wf = dict(vf=vf_t * 20, gh=gh_t * 60, ras=ras_t * 400, proc=landed * 1.0, mush=mush_t * 10, fhub=H_in * 0.3)   # m3/yr, potable grade
A('R1', 'REVISED (food-water): all farm, processing and hub water is drawn from the potable network (drinking-grade), not the reclaimed network', sum(Wf.values()), 'm3/yr', 'integration decision for food safety; raises potable demand')

# =============================================================== WASTE fractions (revised with food-model kitchen waste)
m = dict(paper=526.0, plastics=350.0, glass=210.0, metals=140.0, textiles=140.0, weee=105.0, sanitary=210.0, other=421.0)
m = {k: v * (0.8 * P * 365 / 1000) / 3504.0 for k, v in m.items()}
cap = dict(organics=0.85, paper=0.85, plastics=0.75, glass=0.90, metals=0.90, textiles=0.80, weee=0.95)
bulky = 0.10 * P * 365 / 1000; green = 150.0; debris = 100.0
msw = sum(m.values()) + fw_res + fw_com
A('R2', 'REVISED (waste-food): organic municipal waste is the kitchen waste computed by the food model (736 t/yr), not the 1,402 t/yr assumed in the waste-only design', msw, 't/yr municipal waste',
  f'removes a double count of organics; municipal waste becomes {msw / P / 365 * 1000:.2f} kg/person/day')
org_res = fw_res * cap['organics']; org_com = fw_com * cap['organics']; coffee = 60.0; org_com_bsf = org_com - coffee
dry = {k: m[k] * cap[k] for k in ('paper', 'plastics', 'metals')}; dry_t = sum(dry.values()); dep = {k: m[k] * cap[k] for k in ('glass', 'textiles', 'weee')}
nonorg = sum(m.values()); resid_no = nonorg - dry_t - sum(dep.values())
resid_res = 0.8 * resid_no + fw_res - org_res; resid_com = 0.2 * resid_no + fw_com - org_com
tex_reuse, tex_rcy, tex_res = 0.5 * dep['textiles'], 0.4 * dep['textiles'], 0.1 * dep['textiles']
bk_reuse, bk_rcy, bk_res = 0.30 * bulky, 0.55 * bulky, 0.15 * bulky; weee_rcy, hazard = 0.7 * dep['weee'], 0.3 * dep['weee']; d_depot = 10.0
reuse_out = tex_reuse + bk_reuse - d_depot; depot_rcy = dep['glass'] + tex_rcy + weee_rcy + bk_rcy
card = 120.0; mush_sub = card + coffee; mush_spent = 60.0; mush_loss = mush_sub - mush_t - mush_spent
bales = dry_t * 0.88 + debris * 0.40 - card; rejects = dry_t * 0.12 + debris * 0.60
crop_res = resid_c * veg_local
bsf_in = H_loss + org_com_bsf + crop_res; larvae = 0.20 * bsf_in; frass = 0.30 * bsf_in; bsf_loss = bsf_in - larvae - frass
ras_in = larvae + byp; ras_sl = 40.0; ras_loss = ras_in - ras_t - ras_sl; offal = ras_t - fish_local

# =============================================================== MATERIALS
s_hull, s_res, s_com, s_inf = 2.6 * cb.AREA_M2, 0.75 * cb.GFA_RES, 0.9 * cb.GFA_COM, 20000.0; s_good = 1.5 * P
C = {'res': s_res * 0.009, 'com': s_com * 0.009, 'hull': s_hull * 0.002, 'infra': s_inf * 0.02}; Ct = sum(C.values())
bank_reuse, bank_hub, bank_res, d_bank = 0.42 * Ct, 0.127 * Ct, 0.03 * Ct, 100.0; bank_rcy = Ct - bank_reuse - bank_hub - bank_res - d_bank
reman_out = 0.95 * bank_hub; reman_loss = bank_hub - reman_out
goods = m['textiles'] + m['weee'] + m['sanitary'] + m['other'] + bulky; pk = m['paper'] + m['plastics'] + m['glass'] + m['metals']
goods_res = 0.8 * (goods - bulky) + 0.7 * bulky; goods_com = goods - goods_res; new_goods = goods - reuse_out
A('R3', 'REVISED (materials-waste): goods and packaging entering buildings equal the non-organic waste leaving them in the waste model (goods ' + f'{goods:,.0f}, packaging {pk:,.0f} t/yr); the materials-only design assumed 1,440 t/yr of durables with 7.5 % residue', goods + pk, 't/yr', 'one consistent goods balance for both systems')
shell_dock = 400.0; accreted = 200.0
A('R4', 'REVISED (food-materials): shellfish shell replaces most mineral accretion as the source of new material; accretion arrays cut from 35,000 to 10,000 m2 (hull armour only), shell aggregate supplies ' + f'{shell_dock:.0f} t/yr of maintenance material', shell_t, 't shell/yr', 'saves about 875 MWh/yr and removes reliance on the least-proven element')
c_bio, c_vir = 0.14 * Ct, 0.076 * Ct; c_sec = Ct - bank_reuse - reman_out - shell_dock - c_bio - c_vir
g_ref, g_sec, g_bio, g_vir = 0.32 * new_goods, 0.36 * new_goods, 0.14 * new_goods, 0.18 * new_goods
p_sec, p_bio, p_vir = 0.70 * pk, 0.20 * pk, 0.10 * pk
y_sec, y_ref, y_bio, y_vir = c_sec + g_sec + p_sec, g_ref, c_bio + g_bio + p_bio, c_vir + g_vir + p_vir
mat_in = Ct + goods + pk

# =============================================================== WATER + DIGESTION (solved together: sludge cake -> digester -> liquor -> blackwater plant)
rain = cb.RAIN_M; wet_m2 = 6000.0; deck_pl = 0.6 * deck; deck_un = deck - wet_m2 - deck_pl
Pr, Nr, Pc, Nc, irr = 70 * K, 35 * K, 10 * K, 10 * K, 10200.0; cons, grey, leak = 0.08, 0.60, 0.03; d_cis = 600.0
rain_roof = roof * rain; roof_out = rain_roof * 0.85 - d_cis; rain_deck = (deck_pl + deck_un) * rain; deck_run = deck_pl * rain * 0.75; deck_unc = deck_un * rain
deck_et = rain_deck + irr - deck_run - deck_unc; rain_wet = wet_m2 * rain; et_wet = wet_m2 * 1.3
ww_r, ww_c = (Pr + Nr) * (1 - cons), (Pc + Nc) * (1 - cons); ww = ww_r + ww_c
def crop_water(w, y):   # water in, marketable yield -> (water in biomass, drain to blackwater, vapour, dry matter fixed)
    bio = y * (1 + resid_c); wb = 0.93 * bio; rest = w - wb; return wb, 0.2 * rest, 0.8 * rest, bio - wb
vf_wb, vf_dr, vf_vap, vf_dm = crop_water(Wf['vf'], vf_t); gh_wb, gh_dr, gh_vap, gh_dm = crop_water(Wf['gh'], gh_t)
ras_eff, ras_evap = 0.9 * Wf['ras'], 0.1 * Wf['ras']; proc_ww = Wf['proc'] + liquor_p
gw_in = grey * ww + Wf['fhub']; gw_out = gw_in * 0.93; gw_was = gw_in - gw_out
g_soft = g_wood = green / 2; by = dict(food=130.0, cake=70.0, green=80.0, fish=100.0)
liquor = 0.0
for _ in range(60):
    bw0 = (1 - grey) * ww + gw_was + 0.05 * roof_out + vf_dr + gh_dr + ras_eff + proc_ww + liquor
    bw_in = bw0 / (1 - 0.85 * 0.04); sludge = 0.04 * bw_in; eff = 0.96 * bw_in; centrate = 0.85 * sludge; cake = sludge - centrate
    ad_in = org_res + cake + g_soft + offal + ras_sl
    gas_m3 = org_res * by['food'] + cake * by['cake'] + g_soft * by['green'] + (offal + ras_sl) * by['fish']
    gas_t = gas_m3 * 1.15 / 1000; digestate = ad_in - gas_t; dcake = 0.30 * digestate; liquor = digestate - dcake
gas_mwh = gas_m3 * 6.0 / 1000; el_chp, heat_chp = 0.38 * gas_mwh, 0.45 * gas_mwh
comp_in = dcake + g_wood + frass + mush_spent; compost = 0.55 * comp_in; comp_loss = comp_in - compost; comp_deck = 150.0; comp_farm = compost - comp_deck
wet_out = eff + rain_wet - et_wet
np_del = Nr + Nc + irr; rec_out = np_del / (1 - leak); rec_leak = rec_out - np_del; rec_surplus = gw_out + deck_run - rec_out
awp_in = rec_surplus + wet_out; awp_prod = 0.8 * awp_in; awp_conc = awp_in - awp_prod
pot_del = Pr + Pc + sum(Wf.values()); pot_out = pot_del / (1 - leak); pot_leak = pot_out - pot_del; res_in = pot_out + 0.05 * roof_out
P_dpr = 0.40 * res_in; S_ro = res_in - roof_out - P_dpr; intake = S_ro / 0.45; brine = intake - S_ro; export_w = awp_prod - P_dpr
assert export_w > 0 and rec_surplus > 0
w_dem = Pr + Nr + Pc + Nc + irr + sum(Wf.values())
N = 12.0 * K / 1000; N_r = N * (Pr + Nr) / (Pr + Nr + Pc + Nc); N_c = N - N_r; N_rec = 0.6 * N; N_wet_in = N - N_rec; N_den = 0.5 * N_wet_in; N_sea = N_wet_in - N_den
N_crop = 0.003 * (vf_t + gh_t) * (1 + resid_c); N_farm = N_rec - N_crop; N_harv = pr('shellfish', meat_t) * 0.16
# thermal treatment
depot_res = tex_res + bk_res + reman_loss
th_in = resid_res + resid_com + rejects + depot_res + bank_res; th_slag = 0.12 * th_in; th_apc = 0.03 * th_in; th_gas = th_in - th_slag - th_apc
th_fuel = 2.5 * th_in; el_th = 0.15 * th_fuel
w_total = msw + bulky + green + cake + debris + offal + ras_sl + frass + mush_spent + H_loss + crop_res + Ct
disposal = th_apc + hazard

# =============================================================== ENERGY
gfa_r, gfa_c = cb.GFA_RES, cb.GFA_COM
E_r, E_c = gfa_r * 42 / 1000, gfa_c * 80 / 1000; Qc_r, Qc_c = gfa_r * 80 / 1000, gfa_c * 127.5 / 1000; Qd_r, Qd_c = 6200.0, 939.0; Qd = Qd_r + Qd_c
tes_share, cop, cop_h, out_frac = 0.20, 6.5, 4.5, 0.15
EU = dict(swro=3.2 * S_ro, awp=1.1 * awp_in, gw=0.6 * gw_in, bw=0.5 * bw_in, pot=0.3 * pot_out, rec=0.25 * rec_out,
          pneu=60 * (org_res + dry_t + resid_res + resid_com), mrf=30 * (dry_t + debris), depot=40 * (sum(dep.values()) + bulky) + 300e3, compo=20 * comp_in,
          vf=9000 * vf_t, gh=60 * gh_m2, mush=1500 * mush_t, ras=6000 * ras_t, bsf=200 * bsf_in, proc=80 * landed, fhub=100 * H_in,
          bio=1750 * accreted, bank=100e3, shellw=30 * shell_t, dock=50e3)
EU = {k: v / 1000 for k, v in EU.items()}; EU['ad'] = 0.10 * el_chp; EU['mob'] = 1700.0; EU['realm'] = 600.0
A('R5', 'REVISED (food-energy): vertical-farm lighting heat (90 % of its electricity) is removed by the district cooling plant', 0.9 * EU['vf'], 'MWh_th/yr', 'integration decision; adds chiller electricity')
A('R6', 'REVISED (energy): the 2,400 MWh/yr utilities placeholder of the energy-only design is replaced by the modelled plant loads below; mobility raised to 1,700 MWh/yr for lease workboats and litter skimmers', sum(v for k, v in EU.items() if k not in ('mob', 'realm')), 'MWh/yr', 'sum of modelled loads')
Q_vf = 0.9 * EU['vf']; heat_ad = 0.3 * heat_chp; heat_dhw = heat_chp - heat_ad
A('R7', 'REVISED (waste-energy): biogas engine heat not needed by the digesters goes to the hot-water plant; engine and gasifier electricity feed the microgrid', heat_dhw, 'MWh_th/yr', 'integration decision')
Qd_prod = Qd / 0.92; Q_hp = Qd_prod - heat_dhw; W_h = Q_hp / cop_h; Q_src = Q_hp - W_h
tes_gain = 0.02 * tes_share * (Qc_r + Qc_c); Q_ch = Qc_r + Qc_c + tes_gain + Q_vf; W_c = Q_ch / cop; Q_rej = Q_ch + W_c - Q_src
V_cool = Q_rej * 3.6e6 / (4.0 * 5 * 1025)
load = E_r + E_c + W_c + W_h + sum(EU.values())
pv_roof_m2 = 14000.0; pv_can_m2 = 0.30 * deck; pv_fac_m2 = 20000.0
A('R8', 'REVISED (roof allocation): roofs split into 14,000 m2 PV, 8,000 m2 greenhouses, 6,350 m2 plant/access/skylights; the energy-only design had 18,428 m2 of rooftop PV', pv_roof_m2, 'm2 PV', 'resolves the PV-greenhouse roof conflict; all roofs still drain to cisterns')
fpv_mwp, wt_mw, cf, b_cap, b_mw, cable = 13.0, 8.0, 0.36, 60.0, 15.0, 20.0
A('R9', 'REVISED (supply): floating PV raised from 8 to 13 MWp (about 10 ha of water) and the mainland cable from 15 to 20 MW to cover the added food, water and materials loads; wind (2 x 4 MW) and battery (60 MWh) unchanged', fpv_mwp, 'MWp', 'sized so that the net-positive ratio stays >= 1.10')
G_roof = pv_roof_m2 * 0.215 * 1350 / 1000; G_can = pv_can_m2 * 0.20 * 1330 / 1000; G_fac = pv_fac_m2 * 0.15 * 700 / 1000
S_roof = pv_roof_m2 * GHI / 1000; S_can = pv_can_m2 * GHI / 1000; S_fac = pv_fac_m2 * 0.55 * GHI / 1000
G_on = G_roof + G_can + G_fac; G_fpv = fpv_mwp * 1300 * 0.985; G_w = wt_mw * 8760 * cf * 0.98
G_rec = el_chp + el_th; gen_re = G_on + G_fpv + G_w + el_chp; gen = gen_re + el_th
# engine and gasifier run as flat baseload: their output (after substation loss) is netted from the load in the dispatch
sim = dispatch(G_on + G_fpv, G_w, load - G_rec * (1 - 0.025), b_cap, b_mw, rte=0.88, hub_loss=0.025)
imp_e, exp_e, chg, dis = sim['imp'], sim['exp'], sim['chg'], sim['dis']
hubloss = 0.025 * (gen + imp_e); bloss = chg - dis; cons_e = load + hubloss + bloss; ratio_e = gen_re / cons_e
self_share = 1 - imp_e * (1 - 0.025) / load
# variant checked: keep the 8 MWp floating PV of the energy-only design under the integrated load
G8 = 8.0 * 1300 * 0.985; sim8 = dispatch(G_on + G8, G_w, load - G_rec * (1 - 0.025), b_cap, b_mw, rte=0.88, hub_loss=0.025)
ratio8 = (G_on + G8 + G_w + el_chp) / (load + 0.025 * (G_on + G8 + G_w + G_rec + sim8['imp']) + sim8['chg'] - sim8['dis'])

# =============================================================== calculation record
calc += ['## Revisions made while integrating (single-system files are unchanged)', ''] + [f"- {a['id']}: {a['text']}" + (f" [{fmt(a['value'])} {a['unit']}]" if a['value'] is not None else '') for a in D.assumptions if a['id'].startswith('R')] + ['',
 '## Food', '', f'- Supply {S:,.0f} t/yr ({S_k * 1e6 / P / 365:,.0f} kcal, {S_p * 1e6 / P / 365:.0f} g protein per person per day); imports {sum(imp.values()):,.0f} t with {imp_p:,.1f} t protein, {imp_k:,.0f} Gcal',
 f'- Shellfish lease {lease_ha} ha -> {landed:,.0f} t landed: meat {meat_t:,.0f} (city {need["shellfish"]:,.0f}, fish feed {byp:,.0f}, export {meat_exp:,.0f}), shell {shell_t:,.0f}; seaweed {sw_t:,.0f} t',
 f'- Protein exported {exp_p:,.1f} / imported {imp_p:,.1f} = {exp_p / imp_p:.2f}; produced {prod_p:,.1f} / supplied {S_p:,.1f} = {prod_p / S_p:.2f}; food energy produced/supplied = {prod_k / S_k:.2f}',
 f'- Farm and food-processing water {sum(Wf.values()):,.0f} m3/yr; insect substrate {bsf_in:,.0f} t -> larvae {larvae:,.0f}, frass {frass:,.0f}', '',
 '## Water', '', f'- Demand {w_dem:,.0f} m3/yr ({w_dem / K:.0f} L/person/day incl. food uses); potable network output {pot_out:,.0f}; reclaimed network output {rec_out:,.0f}',
 f'- Blackwater plant inflow {bw_in:,.0f} (incl. farm drains {vf_dr + gh_dr:,.0f}, fish-farm effluent {ras_eff:,.0f}, seafood processing {proc_ww:,.0f}, digestate liquor {liquor:,.0f}); sludge cake to digesters {cake:,.0f} t',
 f'- Purification product {awp_prod:,.0f}: to potable blend {P_dpr:,.0f} (40 % cap), export {export_w:,.0f} ({export_w / w_dem:.1%} of demand); seawater RO {S_ro:,.0f}; brine {brine:,.0f}',
 f'- Outfall: brine {brine:,.0f} + concentrate {awp_conc:,.0f} + cooling seawater {V_cool:,.0f} m3 -> salinity {(brine * 35 / 0.55 + awp_conc * 3 + V_cool * 35) / (brine + awp_conc + V_cool):.2f} g/L (ambient 35)',
 f'- Nitrogen: wastewater {N:.1f} t; recovered {N_rec:.1f} (crops {N_crop:.1f}, exported fertiliser {N_farm:.1f}); to sea {N_sea:.1f}; removed from the bay in harvested shellfish meat protein {N_harv:.1f} t', '',
 '## Waste', '', f'- Municipal waste {msw:,.0f} t ({msw / P / 365 * 1000:.2f} kg/person/day); organics to digesters {org_res:,.0f}, to insects {org_com_bsf:,.0f}, coffee grounds to mushrooms {coffee:.0f}',
 f'- Digesters: input {ad_in:,.0f} t; biogas {gas_m3:,.0f} m3 = {gas_mwh:,.0f} MWh; engine electricity {el_chp:,.0f}, heat {heat_chp:,.0f}; compost {compost:,.0f} t',
 f'- Gasifier input {th_in:,.0f} t ({th_in / 365:.1f} t/day); electricity {el_th:,.0f} MWh; slag {th_slag:,.0f}; disposal (gas-cleaning residue + hazardous) {disposal:,.1f} t; marine litter recovered {debris:.0f} t', '',
 '## Materials', '', f'- Inputs to use {mat_in:,.0f} t (construction replacement {Ct:,.0f}, goods {goods:,.0f}, packaging {pk:,.0f}); virgin non-renewable {y_vir:,.0f} t = {y_vir / mat_in:.1%}',
 f'- New material created: shell {shell_t:,.0f} t + accreted mineral {accreted:,.0f} t = {(shell_t + accreted) / y_vir:.1f} x virgin input; residue to gasifier from materials {th_in - (fw_res - org_res) - (fw_com - org_com):,.0f} t = {(th_in - (fw_res - org_res) - (fw_com - org_com)) / mat_in:.1%} of inputs', '',
 '## Energy', '', f'- End-use electricity {load:,.0f} MWh/yr ({load / P:.2f} MWh/person): buildings {E_r + E_c:,.0f}, cooling {W_c:,.0f}, hot water {W_h:,.0f}, ' + ', '.join(f'{k} {v:,.0f}' for k, v in sorted(EU.items(), key=lambda x: -x[1])),
 f'- Generation: rooftop PV {G_roof:,.0f}, canopies {G_can:,.0f}, facade {G_fac:,.0f}, floating PV {G_fpv:,.0f}, wind {G_w:,.0f}, biogas engine {el_chp:,.0f}, gasifier {el_th:,.0f}',
 f'- Dispatch (synthetic profiles; engine and gasifier as flat baseload): import {imp_e:,.0f}, export {exp_e:,.0f}, battery in/out {chg:,.0f}/{dis:,.0f}, losses {hubloss + bloss:,.0f}; peak import {sim["peak_imp"]:.1f} MW, peak export {sim["peak_exp"]:.1f} MW',
 f'- Variant with 8 MWp floating PV (energy-only sizing) under the integrated load: ratio {ratio8:.3f}, net export {sim8["exp"] - sim8["imp"]:,.0f} MWh/yr -> rejected',
 f'- **Renewable generation {gen_re:,.0f} / consumption incl. losses {cons_e:,.0f} = {ratio_e:.3f}; net export {exp_e - imp_e:,.0f} MWh/yr; load met without import {self_share:.1%}**', '']

# =============================================================== TWINS
T = D.twin
T('platform', 'process', 'Floating city platform (6.3 ha)', 'City platform', 'energy', site=True, desc='The site. Container only; no stocks or flows attached.')
off = dict(onsite=False)
T('wind', 'input', 'Offshore wind turbines (2 x 4 MW)', 'Offshore wind 2x4 MW', 'energy', desc='Two turbines 1.5 km away on the city sea lease.', **off)
T('fpv', 'input', 'Moored floating PV field (13 MWp)', 'Floating PV field 13 MWp', 'energy', desc='About 10 ha of floating PV in the lee of the platform.', **off)
T('grid', 'output', 'Mainland grid substation via 20 MW submarine cable', 'Mainland grid substation', 'energy', desc='Takes surplus electricity and supplies during calm, cloudy spells.', **off)
T('main', 'output', 'Mainland water utility reservoir (2 km pipeline)', 'Mainland water utility', 'water', desc='Receives surplus purified water.', **off)
T('imp', 'input', 'Mainland food distributors', 'Mainland food distributors', 'food', desc='Staples, pulses, oils, fruit, eggs/dairy and the balance of vegetables and fish.', **off)
T('lease', 'input', f'Shellfish longline sea lease ({lease_ha} ha)', 'Shellfish sea lease', 'food', desc='City-operated mussel and oyster longlines about 1 km away; unfed filter feeders; removes nitrogen from the bay.', **off)
T('swf', 'input', 'Seaweed lines within the sea lease (6 ha)', 'Seaweed lines', 'food', desc='Seaweed between shellfish lines.', **off)
T('mkt', 'output', 'Mainland seafood market', 'Mainland seafood market', 'food', desc='Buys exported shellfish meat and seaweed.', **off)
T('yard', 'input', 'Mainland materials consolidation yard', 'Mainland materials yard', 'materials', desc='Recycled-content, refurbished, bio-based and virgin materials and goods by barge.', **off)
T('rcy', 'output', 'Mainland recyclers and reprocessors', 'Mainland recyclers', 'waste', desc='Take bales, glass, e-waste, sorted deconstruction materials and slag.', **off)
T('lime', 'output', 'Mainland lime and aggregate users', 'Mainland lime & aggregate', 'materials', desc='Take crushed shell for lime, grit and aggregate.', **off)
T('farm', 'output', 'Mainland farms and landscapers', 'Mainland farms', 'waste', desc='Take surplus compost and recovered fertiliser.', **off)
T('haz', 'output', 'Mainland licensed hazardous-waste facility', 'Hazardous waste facility', 'waste', desc='Only disposal route: gas-cleaning residue and hazardous household waste.', **off)
T('skim', 'input', 'Marine litter skimmer boats and litter boom', 'Litter skimmer boats & boom', 'waste', desc='Collect floating litter from the bay and land it at the platform.', **off)
T('pvroof', 'input', 'Rooftop PV arrays (14,000 m2)', 'Rooftop PV', 'energy', desc='3.0 MWp on roofs not used by greenhouses.')
T('pvcan', 'input', 'PV shade canopies over decks', 'PV deck canopies', 'energy', desc=f'{pv_can_m2:,.0f} m2 over promenades and hard deck.')
T('pvfac', 'input', 'Facade building-integrated PV', 'Facade BIPV', 'energy', desc='20,000 m2 on upper facades.')
T('hub', 'process', 'Platform main substation and microgrid', 'Microgrid substation', 'energy', desc='Connects all generators, storage, loads and the mainland cable.')
T('bess', 'process', 'Battery energy storage system (60 MWh)', 'Battery 60 MWh', 'energy', desc='LFP battery, 60 MWh / 15 MW.')
T('dcp', 'process', 'Seawater district cooling plant', 'Seawater cooling plant', 'energy', desc='Heat-recovery chillers with seawater condensers; cools buildings and the vertical farm; its seawater return dilutes the brine outfall.')
T('tes', 'process', 'Chilled-water storage tank (10,000 m3)', 'Chilled-water tank', 'energy', desc='Shifts 20 % of building cooling.')
T('dhw', 'process', 'Hot-water heat pump plant', 'Hot-water heat pumps', 'energy', desc='Lifts chiller condenser heat and takes biogas-engine heat for the hot-water loop.')
T('chp', 'process', 'Biogas engine (combined heat and power)', 'Biogas engine', 'energy', desc='Burns digester biogas for electricity and heat.')
T('therm', 'process', 'Residual waste gasifier with energy recovery', 'Residual waste gasifier', 'waste', desc='Treats non-recyclable residue from buildings, sorting, depot and material bank; slag to aggregate.')
T('roofs', 'input', 'Roof catchments and rainwater cisterns', 'Roofs & rain cisterns', 'water', desc='All roofs (PV, greenhouse and plain) drain to 6,000 m3 of cisterns.')
T('decks', 'input', 'Planted decks, green roofs and bioretention planters', 'Planted decks & bioretention', 'water', desc='Green infrastructure: filters runoff to the reclaimed tank, receives irrigation and compost, yields green waste.')
T('swro', 'input', 'Seawater reverse-osmosis plant (2 x 700 m3/day)', 'Seawater RO plant', 'water', desc='Two trains with energy recovery.')
T('pot', 'process', 'Potable blend reservoir, treatment and network', 'Potable reservoir & network', 'water', desc='Blends rain, purified recycled water and desalinated water; supplies buildings and all food uses.')
T('rec', 'process', 'Reclaimed-water tank and non-potable network', 'Reclaimed tank & network', 'water', desc='Toilets, laundry, irrigation, washdown.')
T('awp', 'process', 'Advanced water purification plant', 'Advanced purification plant', 'water', desc='UF + RO + UV-AOP; drinking-grade product for blend and export.')
T('gw', 'process', 'Greywater membrane bioreactor', 'Greywater bioreactor', 'water', desc='Treats greywater and food-hub wash water.')
T('bw', 'process', 'Blackwater anaerobic membrane bioreactor with nutrient recovery', 'Blackwater bioreactor', 'water', desc='Treats blackwater, farm drains, fish-farm effluent, seafood-processing water and digestate liquor; recovers nitrogen as fertiliser.')
T('dew', 'process', 'Sludge dewatering press', 'Sludge dewatering', 'water', desc='Centrate back to the bioreactor; cake to the digesters.')
T('wet', 'process', 'Polishing wetland in lagoon basins (6,000 m2)', 'Polishing wetland', 'water', desc='Green infrastructure: polishes effluent before purification; habitat and amenity.')
T('out', 'output', 'Sea outfall diffuser', 'Sea outfall diffuser', 'water', desc='Discharges brine and concentrate blended with cooling seawater.')
T('res', 'output', 'Residential buildings (360,000 m2, 12,000 residents)', 'Residential buildings', 'energy', desc='Homes: use electricity, cooling, hot water, water, food, goods; hold building-fabric and goods stocks; produce wastewater and sorted waste.')
T('com', 'output', 'Commercial and civic buildings (96,000 m2)', 'Commercial & civic bldgs', 'energy', desc='Shops, restaurants, offices, schools; same exchanges as homes.')
T('mob', 'output', 'Ferry terminal, workboat and e-mobility chargers', 'Ferry & e-mobility chargers', 'energy', desc='Charging for ferries, lease workboats, litter skimmers and vehicles.')
T('realm', 'output', 'Public realm and marine systems', 'Public realm & marine', 'energy', desc='Lighting, lifts, ballast pumps, mooring winches.')
T('pneu', 'process', 'Vacuum waste collection network and terminal', 'Vacuum collection terminal', 'waste', desc='Three inlets: organics, dry recyclables, residual.')
T('depot', 'process', 'Reuse, repair and remanufacturing depot', 'Reuse & reman depot', 'waste', desc='One shared asset for the waste depot and the materials repair/remanufacturing hub: takes glass, textiles, e-waste, bulky goods and bank components.')
T('mrf', 'process', 'Dry recyclables sorting plant', 'Sorting plant', 'waste', desc='Sorts paper, plastics, metals and marine litter; supplies cardboard to the mushroom farm.')
T('ad', 'process', 'Anaerobic digesters with digestate press', 'Anaerobic digesters', 'waste', desc='Digest household food waste, sludge cake, soft green waste, fish offal and sludge.')
T('compo', 'process', 'In-vessel composter', 'In-vessel composter', 'waste', desc='Composts digestate cake, woody green waste, insect frass and spent mushroom substrate.')
T('gh', 'input', 'Rooftop hydroponic greenhouses (8,000 m2)', 'Rooftop greenhouses', 'food', desc='Fruiting vegetables under daylight; fed with recovered nutrients.')
T('vf', 'input', 'Vertical farm in podium (5,000 m2 growing area)', 'Vertical farm', 'food', desc='LED-lit leafy greens and herbs; lighting heat removed by district cooling.')
T('proc', 'process', 'Seafood landing and processing hall', 'Seafood processing hall', 'food', desc='Depuration, steaming, shucking, freezing; shell goes to the shell works.')
T('mush', 'process', 'Mushroom farm', 'Mushroom farm', 'food', desc='Grows mushrooms on cardboard and coffee grounds.')
T('fhub', 'process', 'Food hub: market hall, cold store and dry-food reserve', 'Food hub & market', 'food', desc='Receives all food, holds chilled stock and a 30-day dry reserve.')
T('ras', 'process', 'Recirculating aquaculture fish farm', 'Fish farm (recirculating)', 'food', desc='Fish fed on insect larvae and shellfish trimmings.')
T('bsf', 'process', 'Black-soldier-fly insect farm', 'Insect farm', 'food', desc='Converts hub losses, commercial kitchen waste and crop residues to larvae and frass.')
T('dock', 'process', 'Materials logistics dock and consolidation centre', 'Materials dock', 'materials', desc='Barge berth and store; issues materials, goods and packaging.')
T('bank', 'process', 'Deconstruction yard and material bank', 'Material bank', 'materials', desc='Stores removed components for reuse; routes the rest.')
T('hull', 'process', 'Hull and deck modules', 'Hull & deck modules', 'materials', desc='Floating pontoons, deck plates, moorings.')
T('infra', 'process', 'Utility plant, networks and public-realm fit-out', 'Plant, networks & fit-out', 'materials', desc='Pipes, cables, plant, paving.')
T('bio', 'input', 'Mineral-accretion mesh on hull (10,000 m2)', 'Mineral-accretion mesh', 'materials', desc='Electrified mesh that grows mineral armour and reef on the hull.')
T('shellw', 'process', 'Shell crushing and lime-aggregate works', 'Shell works', 'materials', desc='Washes and crushes shellfish shell into aggregate and lime feedstock.')
T('reg', 'process', 'Material passport registry (digital platform)', 'Material passport registry', 'materials', desc='Digital asset: component database for the whole stock. No physical flows.')

# =============================================================== STOCKS
St = D.stock
St('bess_energy', 'bess', 'Electrical energy stored in battery', 'Battery charge', 30, 30, capacity='60 MWh', basis='Dispatch starts and ends at 50 %')
St('tes_heat', 'tes', 'Heat content of tank water above 5 C datum', 'Tank heat content', 46.5, 46.5, capacity='93 MWh_th', basis='Half charged at start and end')
St('cistern', 'roofs', 'Rainwater held in cisterns', 'Cistern water', 2400, 2400 + d_cis, capacity='6,000 m3', basis='Assumed 40 % full at start, 50 % at end')
St('potres', 'pot', 'Treated water in potable reservoir', 'Potable reservoir water', 3600, 3600, capacity='4,800 m3', basis='Enlarged 20 % for food uses; 75 % full')
St('rectank', 'rec', 'Reclaimed water in tank', 'Reclaimed tank water', 1800, 1800, capacity='3,000 m3', basis='60 % full')
St('wetvol', 'wet', 'Water standing in wetland basins', 'Wetland water volume', 3600, 3600, capacity='3,600 m3', basis='0.6 m depth')
St('ad_contents', 'ad', 'Substrate held in digesters', 'Digester contents', 220, 220, system='waste', capacity='400 m3', basis='Steady state')
St('compost_batch', 'compo', 'Material in composter and maturation bays', 'Compost in process', 150, 150, system='waste', capacity='200 t', basis='About 8 weeks of input')
St('depot_goods', 'depot', 'Goods held for repair and resale', 'Depot goods inventory', 40, 40 + d_depot, system='waste', capacity='80 t', basis='Assumed build-up')
reserve = (sup['staples'] + sup['pulses']) / 365 * 30
St('hub_store', 'fhub', 'Food in cold store and dry reserve', 'Food in store', 170 + reserve, 170 + reserve, capacity='450 t', basis='10 days chilled + 30-day dry reserve')
St('ras_fish', 'ras', 'Live fish in tanks', 'Live fish biomass', 20, 20, basis='Steady state'); St('vf_crop', 'vf', 'Standing crop in vertical farm', 'Standing crop', 15, 15, basis='Steady state')
St('lease_crop', 'lease', 'Shellfish on the lines', 'Shellfish on lines', 0.6 * landed, 0.6 * landed, basis='0.6 x annual harvest; outside boundary')
St('res_fabric', 'res', 'Materials in residential building fabric', 'Residential fabric stock', s_res, s_res, system='materials', basis='Replacement equals removal')
St('res_goods', 'res', 'Durable goods in homes', 'Goods in homes', 0.75 * s_good, 0.75 * s_good, system='materials', basis='Constant')
St('com_fabric', 'com', 'Materials in commercial building fabric', 'Commercial fabric stock', s_com, s_com, system='materials', basis='Replacement equals removal')
St('com_goods', 'com', 'Durable goods in commercial buildings', 'Goods in businesses', 0.25 * s_good, 0.25 * s_good, system='materials', basis='Constant')
St('hull_mass', 'hull', 'Materials in hull and deck modules', 'Hull material stock', s_hull, s_hull, basis='Replacement equals removal'); St('infra_mass', 'infra', 'Materials in plant, networks and fit-out', 'Plant & fit-out stock', s_inf, s_inf, basis='Replacement equals removal')
St('bank_inv', 'bank', 'Recovered components in material bank', 'Material bank inventory', 600, 600 + d_bank, capacity='1,200 t', basis='Assumed growth')
St('bio_mass', 'bio', 'Accreted mineral on hull mesh', 'Accreted mineral', 300, 300 + accreted, basis='Grows by accretion; no harvest')

# =============================================================== FLOWS
F = D.flow; X = D.exch; e = 'energy'; w = 'water'; ws = 'waste'; fo = 'food'; ma = 'materials'
# --- energy
for k, v, nm in (('wind', G_w, 'offshore wind'), ('fpv', G_fpv, 'floating PV'), ('pvroof', G_roof, 'rooftop PV'), ('pvcan', G_can, 'PV canopies'), ('pvfac', G_fac, 'facade BIPV'), ('chp', el_chp, 'biogas engine'), ('therm', el_th, 'gasifier steam turbine')):
    F(f'{k}_hub', k, 'hub', e, f'Electricity from {nm}', 'Electricity generated', v, 'capacity x yield less cable loss' if k in ('wind', 'fpv') else 'see calculations.md')
sm = 'simulated (synthetic profiles)'
F('grid_hub', 'grid', 'hub', e, 'Electricity imported from mainland grid', 'Grid import', imp_e, 'hourly dispatch', sm); F('hub_grid', 'hub', 'grid', e, 'Electricity exported to mainland grid', 'Grid export', exp_e, 'hourly dispatch', sm)
F('hub_bess', 'hub', 'bess', e, 'Electricity charging battery', 'Battery charging', chg, 'hourly dispatch', sm); F('bess_hub', 'bess', 'hub', e, 'Electricity discharged from battery', 'Battery discharge', dis, 'hourly dispatch', sm)
F('hub_res', 'hub', 'res', e, 'Electricity to residential buildings', 'Residential electricity', E_r, '42 kWh/m2'); F('hub_com', 'hub', 'com', e, 'Electricity to commercial buildings', 'Commercial electricity', E_c, '80 kWh/m2')
F('hub_dcp', 'hub', 'dcp', e, 'Electricity to chillers and seawater pumps', 'Chiller electricity', W_c, 'heat removed / COP 6.5'); F('hub_dhw', 'hub', 'dhw', e, 'Electricity to hot-water heat pumps', 'Heat-pump electricity', W_h, 'heat-pump output / COP 4.5')
names = dict(swro='seawater RO', awp='advanced purification', gw='greywater bioreactor', bw='blackwater bioreactor', pot='potable treatment and pumping', rec='reclaimed-water pumping', pneu='vacuum collection', mrf='sorting plant',
             depot='reuse and remanufacturing depot', compo='composter', vf='vertical farm lighting and climate', gh='greenhouses', mush='mushroom farm', ras='fish farm', bsf='insect farm', proc='seafood processing', fhub='food hub cold chain',
             bio='mineral-accretion mesh', bank='material bank', shellw='shell works', dock='materials dock', ad='digesters', mob='ferry, workboat and vehicle chargers', realm='public realm and marine systems')
for k, v in EU.items(): F(f'hub_{k}', 'hub', k, e, f'Electricity to {names[k]}', 'Electricity', v, 'specific use x throughput (single-system coefficients)', 'assumption')
F('res_dcp', 'res', 'dcp', e, 'Heat removed from residential buildings by chilled water', 'Residential cooling heat', Qc_r * (1 - tes_share), '80 kWh_th/m2'); F('com_dcp', 'com', 'dcp', e, 'Heat removed from commercial buildings', 'Commercial cooling heat', Qc_c * (1 - tes_share), '127.5 kWh_th/m2')
F('res_tes', 'res', 'tes', e, 'Residential heat absorbed by chilled-water tank', 'Res. heat to tank', Qc_r * tes_share, '20 % share'); F('com_tes', 'com', 'tes', e, 'Commercial heat absorbed by chilled-water tank', 'Com. heat to tank', Qc_c * tes_share, '20 % share')
F('tes_dcp', 'tes', 'dcp', e, 'Heat extracted from tank on recharge', 'Tank recharge heat', (Qc_r + Qc_c) * tes_share + tes_gain, 'tank inflows + gain')
F('vf_dcp', 'vf', 'dcp', e, 'Lighting heat removed from vertical farm', 'Vertical-farm cooling heat', Q_vf, 'R5')
F('dcp_dhw', 'dcp', 'dhw', e, 'Condenser heat recovered for hot water', 'Recovered condenser heat', Q_src, 'heat-pump output - electricity')
F('chp_dhw', 'chp', 'dhw', e, 'Biogas-engine heat to hot-water plant', 'Engine heat to hot water', heat_dhw, 'R7'); F('chp_ad', 'chp', 'ad', e, 'Biogas-engine heat to digesters', 'Digester heating', heat_ad, '30 % of engine heat', 'assumption')
F('ad_chp_e', 'ad', 'chp', e, 'Chemical energy of biogas', 'Biogas energy', gas_mwh, '6 kWh/m3')
F('dhw_res', 'dhw', 'res', e, 'Hot-water heat to residential buildings', 'Residential hot water', Qd_r, '40 L/person/day'); F('dhw_com', 'dhw', 'com', e, 'Hot-water heat to commercial buildings', 'Commercial hot water', Qd_c, '15 % of residential')
for k, S_, G_, nm in (('pvroof', S_roof, G_roof, 'rooftop PV'), ('pvcan', S_can, G_can, 'PV canopies'), ('pvfac', S_fac, G_fac, 'facade PV')):
    X(f'{k}_sun', k, 'inflow', e, f'Solar irradiation on {nm} modules', 'Solar irradiation', S_, 'module area x irradiation'); X(f'{k}_loss', k, 'outflow', e, f'Reflected light and heat from {nm}', 'PV heat and reflection', S_ - G_, 'irradiation - electricity', 'derived closing term')
X('hub_loss', 'hub', 'outflow', e, 'Conversion and distribution losses', 'Substation losses', hubloss, '2.5 % of energy entering'); X('bess_loss', 'bess', 'outflow', e, 'Battery round-trip losses', 'Battery losses', bloss, 'charge - discharge', sm)
X('tes_gain', 'tes', 'inflow', e, 'Heat gain through tank walls', 'Tank heat gain', tes_gain, '2 % of throughput', 'assumption'); X('dcp_sea', 'dcp', 'outflow', e, 'Heat rejected to seawater', 'Heat to seawater', Q_rej, 'heat removed + electricity - recovered')
X('dhw_loss', 'dhw', 'outflow', e, 'Hot-water loop heat loss', 'Hot-water loop loss', Qd_prod - Qd, '8 % of production')
for k, E_, Qc_, Qd_ in (('res', E_r, Qc_r, Qd_r), ('com', E_c, Qc_c, Qd_c)):
    Lk = Qd_ + out_frac * E_; X(f'{k}_gain', k, 'inflow', e, 'Solar, envelope, ventilation and occupant heat gains', 'Ambient + occupant gains', Qc_ + Lk - E_ - Qd_, 'cooling load + losses - electricity - hot water', 'derived closing term')
    X(f'{k}_heatloss', k, 'outflow', e, 'Heat leaving in drain water and exhaust air', 'Drain and exhaust heat', Lk, 'hot water + 15 % of electricity', 'assumption')
X('therm_fuel', 'therm', 'inflow', e, 'Chemical energy of residual waste', 'Waste fuel energy', th_fuel, '2.5 MWh/t', 'assumption')
# --- water
F('roofs_pot', 'roofs', 'pot', w, 'Harvested rainwater to potable treatment', 'Harvested rain', roof_out, 'roof rain x 0.85 - cistern rise'); F('swro_pot', 'swro', 'pot', w, 'Desalinated water', 'Desalinated water', S_ro, 'closes potable blend')
F('awp_pot', 'awp', 'pot', w, 'Purified recycled water to potable blend', 'Purified recycled water', P_dpr, '40 % cap'); F('awp_main', 'awp', 'main', w, 'Purified water exported to mainland', 'Purified water export', export_w, 'product - blend use')
F('pot_res', 'pot', 'res', w, 'Potable water to residential buildings', 'Residential potable', Pr, '70 L/person/day'); F('pot_com', 'pot', 'com', w, 'Potable water to commercial buildings', 'Commercial potable', Pc, '10 L/person/day')
for k in Wf: F(f'pot_{k}', 'pot', k, w, f'Potable-grade water to {names[k] if k != "vf" else "vertical farm"}', 'Food-system water', Wf[k], 'R1; specific use x output', 'assumption')
F('pot_bw', 'pot', 'bw', w, 'Rain-filter backwash', 'Filter backwash', 0.05 * roof_out, '5 % of roof water'); F('rec_res', 'rec', 'res', w, 'Reclaimed water to residential toilets and laundry', 'Residential non-potable', Nr, '35 L/person/day')
F('rec_com', 'rec', 'com', w, 'Reclaimed water to commercial buildings', 'Commercial non-potable', Nc, '10 L/person/day'); F('rec_decks', 'rec', 'decks', w, 'Reclaimed water for irrigation and washdown', 'Irrigation & washdown', irr, 'assumed', 'assumption')
F('rec_awp', 'rec', 'awp', w, 'Surplus reclaimed water to purification', 'Surplus reclaimed water', rec_surplus, 'tank inflow - supply'); F('decks_rec', 'decks', 'rec', w, 'Filtered deck runoff', 'Filtered deck runoff', deck_run, 'planted deck x rain x 0.75')
for k, w_ in (('res', ww_r), ('com', ww_c)):
    F(f'{k}_gw', k, 'gw', w, 'Greywater', 'Greywater', grey * w_, '60 % of wastewater'); F(f'{k}_bw', k, 'bw', w, 'Blackwater', 'Blackwater', (1 - grey) * w_, '40 % of wastewater')
F('fhub_gw', 'fhub', 'gw', w, 'Food-hub wash water', 'Wash water', Wf['fhub'], 'equals supply'); F('gw_rec', 'gw', 'rec', w, 'Reclaimed greywater', 'Reclaimed greywater', gw_out, '93 % recovery'); F('gw_bw', 'gw', 'bw', w, 'Greywater waste sludge stream', 'Greywater waste sludge', gw_was, '7 %')
F('vf_bw', 'vf', 'bw', w, 'Vertical-farm nutrient drain', 'Farm drain', vf_dr, '20 % of water not held in biomass'); F('gh_bw', 'gh', 'bw', w, 'Greenhouse nutrient drain', 'Farm drain', gh_dr, '20 % of water not held in biomass')
F('ras_bw', 'ras', 'bw', w, 'Fish-farm effluent', 'Fish-farm effluent', ras_eff, '90 % of make-up water'); F('proc_bw', 'proc', 'bw', w, 'Seafood cooking liquor and wash water', 'Processing wastewater', proc_ww, 'process water + liquor')
F('ad_bw', 'ad', 'bw', w, 'Digestate liquor (as water)', 'Digestate liquor', liquor, '70 % of digestate; 1 t = 1 m3'); F('bw_wet', 'bw', 'wet', w, 'Treated effluent to wetland', 'Treated effluent', eff, '96 %'); F('bw_dew', 'bw', 'dew', w, 'Thickened sludge', 'Sludge', sludge, '4 %')
F('dew_bw', 'dew', 'bw', w, 'Centrate', 'Centrate', centrate, '85 %'); F('wet_awp', 'wet', 'awp', w, 'Wetland outflow to purification', 'Polished effluent', wet_out, 'effluent + rain - ET')
F('awp_out', 'awp', 'out', w, 'Purification concentrate', 'RO concentrate', awp_conc, '20 %'); F('swro_out', 'swro', 'out', w, 'Desalination brine', 'Desalination brine', brine, 'intake - product')
F('dcp_out', 'dcp', 'out', w, 'Cooling seawater return used to dilute brine', 'Cooling seawater return', V_cool, 'heat rejected / (4.0 kJ/kgK x 5 K x 1,025 kg/m3)')
X('dcp_intake', 'dcp', 'inflow', w, 'Seawater pumped through chiller condensers', 'Cooling seawater intake', V_cool, 'equals return'); X('roofs_rain', 'roofs', 'inflow', w, 'Rain on roofs', 'Rain on roofs', rain_roof, 'roof area x 1.8 m')
X('roofs_loss', 'roofs', 'outflow', w, 'First flush, evaporation and overflow', 'Roof losses & overflow', rain_roof * 0.15, '15 %', 'assumption'); X('decks_rain', 'decks', 'inflow', w, 'Rain on open decks', 'Rain on decks', rain_deck, 'deck area x 1.8 m')
X('decks_et', 'decks', 'outflow', w, 'Evapotranspiration from planting', 'Deck evapotranspiration', deck_et, 'closing term', 'derived closing term'); X('decks_unc', 'decks', 'outflow', w, 'Uncaptured deck runoff to sea', 'Uncaptured deck runoff', deck_unc, 'unplumbed deck x rain')
X('swro_intake', 'swro', 'inflow', w, 'Seawater drawn into RO plant', 'Seawater intake', intake, 'product / 0.45'); X('pot_leak', 'pot', 'outflow', w, 'Potable network leakage', 'Potable leakage', pot_leak, '3 %', 'assumption'); X('rec_leak', 'rec', 'outflow', w, 'Reclaimed network leakage', 'Reclaimed leakage', rec_leak, '3 %', 'assumption')
X('res_cons', 'res', 'outflow', w, 'Water evaporated or consumed in homes', 'Consumptive use', (Pr + Nr) * cons, '8 %', 'assumption'); X('com_cons', 'com', 'outflow', w, 'Water evaporated or consumed in commercial buildings', 'Consumptive use', (Pc + Nc) * cons, '8 %', 'assumption')
X('wet_rain', 'wet', 'inflow', w, 'Rain on wetland', 'Rain on wetland', rain_wet, '6,000 m2 x 1.8 m'); X('wet_et', 'wet', 'outflow', w, 'Wetland evapotranspiration', 'Wetland evapotranspiration', et_wet, '1.3 m/yr', 'assumption')
X('out_sea', 'out', 'outflow', w, 'Blended brine, concentrate and cooling seawater to sea', 'Discharge to sea', brine + awp_conc + V_cool, 'sum of inflows')
X('vf_vap', 'vf', 'outflow', w, 'Water vapour vented from vertical farm', 'Transpired vapour', vf_vap, '80 % of water not held in biomass'); X('gh_vap', 'gh', 'outflow', w, 'Water vapour vented from greenhouses', 'Transpired vapour', gh_vap, '80 % of water not held in biomass')
X('ras_evap', 'ras', 'outflow', w, 'Evaporation from fish tanks', 'Tank evaporation', ras_evap, '10 %', 'assumption'); X('mush_evap', 'mush', 'outflow', w, 'Humidification water evaporated', 'Humidification vapour', Wf['mush'], 'equals supply')
# --- food
def edible(fid, a, b, cat, t, qn, dn, basis):
    F(fid, a, b, fo, qn, dn, t, basis)
    if diet[cat][1] > 0: F(fid + '_p', a, b, 'protein', 'Protein in ' + qn[0].lower() + qn[1:], 'Protein', pr(cat, t), 'food-composition factor')
    F(fid + '_k', a, b, 'foodenergy', 'Food energy in ' + qn[0].lower() + qn[1:], 'Food energy', kc(cat, t), 'food-composition factor')
fn = dict(staples='Cereals, tubers and other staples', pulses='Pulses, nuts and soy foods', oils_sugar='Oils and sugar', vegetables='Vegetables', fruit='Fruit', fish='Fish', eggs_dairy='Eggs and dairy', other='Other foods and condiments')
for k, t in imp.items(): edible(f'imp_fhub_{k}', 'imp', 'fhub', k, t, fn[k] + ' imported', fn[k].split(',')[0].split(' and')[0] + ' import', 'hub demand - city production')
edible('gh_fhub', 'gh', 'fhub', 'vegetables', gh_t, 'Greenhouse vegetables', 'Greenhouse vegetables', '8,000 m2 x 40 kg/m2'); edible('vf_fhub', 'vf', 'fhub', 'vegetables', vf_t, 'Vertical-farm greens and herbs', 'Leafy greens & herbs', '5,000 m2 x 80 kg/m2')
edible('mush_fhub', 'mush', 'fhub', 'mushrooms', mush_t, 'Mushrooms', 'Mushrooms', 'city demand'); edible('ras_fhub', 'ras', 'fhub', 'fish', fish_local, 'Fish fillets and edible portions', 'City-farmed fish', '50 % of whole fish')
edible('swf_fhub', 'swf', 'fhub', 'seaweed', need['seaweed'], 'Seaweed for city consumption', 'Seaweed', 'diet demand'); edible('swf_mkt', 'swf', 'mkt', 'seaweed', sw_exp, 'Seaweed exported', 'Seaweed export', 'yield - city demand')
F('lease_proc', 'lease', 'proc', fo, 'Whole live shellfish landed', 'Landed shellfish', landed, f'{lease_ha} ha x 60 t/ha'); F('lease_proc_p', 'lease', 'proc', 'protein', 'Protein in landed shellfish meat', 'Protein', pr('shellfish', meat_t), 'meat x 12 %')
F('lease_proc_n', 'lease', 'proc', 'nitrogen', 'Nitrogen removed from the bay in harvested shellfish meat protein', 'Harvested nitrogen', N_harv, 'meat protein x 0.16; shell and seaweed nitrogen not counted')
edible('proc_fhub', 'proc', 'fhub', 'shellfish', need['shellfish'], 'Shellfish meat for city consumption', 'Shellfish meat', 'diet demand'); edible('proc_mkt', 'proc', 'mkt', 'shellfish', meat_exp, 'Shellfish meat exported', 'Shellfish meat export', 'meat - city demand - fish feed')
F('proc_ras', 'proc', 'ras', fo, 'Shellfish trimmings as fish feed', 'Shellfish trimmings', byp, 'design choice'); F('bsf_ras', 'bsf', 'ras', fo, 'Live insect larvae as fish feed', 'Insect larvae', larvae, '20 % of substrate')
for k, sh in (('res', res_sh), ('com', 1 - res_sh)):
    F(f'fhub_{k}', 'fhub', k, fo, 'Food delivered', 'Food supply', S * sh, 'diet x share'); F(f'fhub_{k}_p', 'fhub', k, 'protein', 'Protein in food delivered', 'Protein', S_p * sh, 'sum over food groups'); F(f'fhub_{k}_k', 'fhub', k, 'foodenergy', 'Food energy in food delivered', 'Food energy', S_k * sh, 'sum over food groups')
    X(f'{k}_eat', k, 'outflow', fo, 'Food eaten (leaves as metabolism)', 'Food eaten', S * sh * (1 - c_waste), '88 % of supply')
X('gh_fix', 'gh', 'inflow', fo, 'CO2 and nutrients fixed as crop dry matter in greenhouses', 'Crop dry matter fixed', gh_dm, '7 % of biomass'); X('vf_fix', 'vf', 'inflow', fo, 'CO2 and nutrients fixed as crop dry matter in vertical farm', 'Crop dry matter fixed', vf_dm, '7 % of biomass')
X('bsf_loss', 'bsf', 'outflow', fo, 'Insect respiration and evaporation', 'Insect farm mass loss', bsf_loss, '50 % of substrate'); X('ras_loss', 'ras', 'outflow', fo, 'Fish respiration and water lost from feed', 'Fish farm mass loss', ras_loss, 'feed - fish - sludge', 'derived closing term')
# --- waste (incl. transfers that turn food or materials into waste)
F('res_pneu_org', 'res', 'pneu', ws, 'Household food waste (source separated)', 'Organics', org_res, '85 % of kitchen waste'); F('pneu_ad', 'pneu', 'ad', ws, 'Organics to digesters', 'Organics', org_res, 'equals inlet')
F('com_bsf', 'com', 'bsf', ws, 'Commercial kitchen food waste to insect farm', 'Kitchen food waste', org_com_bsf, '85 % captured less coffee grounds'); F('com_mush', 'com', 'mush', ws, 'Coffee grounds to mushroom farm', 'Coffee grounds', coffee, 'design choice')
for k, sh, r_ in (('res', 0.8, resid_res), ('com', 0.2, resid_com)):
    F(f'{k}_pneu_dry', k, 'pneu', ws, 'Dry recyclables: paper, plastics, metals', 'Dry recyclables', dry_t * sh, 'capture rates'); F(f'{k}_pneu_res', k, 'pneu', ws, 'Residual waste incl. sanitary and missorted items', 'Residual waste', r_, 'remainder')
    F(f'{k}_depot_glass', k, 'depot', ws, 'Glass', 'Glass', dep['glass'] * sh, '90 % capture'); F(f'{k}_depot_tex', k, 'depot', ws, 'Textiles', 'Textiles', dep['textiles'] * sh, '80 % capture')
    F(f'{k}_depot_weee', k, 'depot', ws, 'E-waste and hazardous items', 'E-waste & hazardous', dep['weee'] * sh, '95 % capture'); F(f'{k}_depot_bulky', k, 'depot', ws, 'Bulky goods', 'Bulky goods', bulky * (0.7 if k == 'res' else 0.3), '0.1 kg/person/day')
F('pneu_mrf', 'pneu', 'mrf', ws, 'Dry recyclables to sorting', 'Dry recyclables', dry_t, 'sum of inlets'); F('pneu_therm', 'pneu', 'therm', ws, 'Residual waste to gasifier', 'Residual waste', resid_res + resid_com, 'sum of inlets')
F('skim_mrf', 'skim', 'mrf', ws, 'Marine litter landed for sorting', 'Marine litter', debris, 'assumed', 'assumption'); F('mrf_rcy', 'mrf', 'rcy', ws, 'Sorted bales', 'Recyclable bales', bales, '88 % / 40 % recovery less cardboard to mushrooms')
F('mrf_mush', 'mrf', 'mush', ws, 'Clean cardboard as mushroom substrate', 'Cardboard substrate', card, 'design choice'); F('mrf_therm', 'mrf', 'therm', ws, 'Sorting rejects', 'Sorting rejects', rejects, '12 % / 60 %')
F('depot_rcy', 'depot', 'rcy', ws, 'Glass, textiles, e-waste and bulky materials for recycling', 'Depot recyclables', depot_rcy, 'routing shares'); F('depot_haz', 'depot', 'haz', ws, 'Hazardous household waste', 'Hazardous waste', hazard, '30 % of e-waste/hazardous')
F('depot_therm', 'depot', 'therm', ws, 'Non-recoverable depot and remanufacturing residue', 'Depot residue', depot_res, 'routing shares + 5 % reman loss')
F('bank_therm', 'bank', 'therm', ws, 'Non-recoverable deconstruction residue', 'Deconstruction residue', bank_res, '3 %'); F('fhub_bsf', 'fhub', 'bsf', ws, 'Spoiled and trimmed food from hub', 'Hub losses', H_loss, '2 % of throughput')
F('gh_bsf', 'gh', 'bsf', ws, 'Greenhouse crop residues', 'Crop residues', resid_c * gh_t, '20 % of yield'); F('vf_bsf', 'vf', 'bsf', ws, 'Vertical-farm crop residues', 'Crop residues', resid_c * vf_t, '20 % of yield')
F('bsf_compo', 'bsf', 'compo', ws, 'Insect frass to composter', 'Frass', frass, '30 % of substrate'); F('mush_compo', 'mush', 'compo', ws, 'Spent mushroom substrate', 'Spent substrate', mush_spent, 'assumed', 'assumption')
F('ras_ad', 'ras', 'ad', ws, 'Fish offal and fish-farm sludge', 'Fish offal & sludge', offal + ras_sl, '50 % of fish + sludge'); F('dew_ad', 'dew', 'ad', ws, 'Sewage sludge cake', 'Sludge cake', cake, '15 % of sludge; 1 m3 = 1 t')
F('decks_ad', 'decks', 'ad', ws, 'Soft green waste', 'Soft green waste', g_soft, 'half of green waste'); F('decks_compo', 'decks', 'compo', ws, 'Woody green waste', 'Woody green waste', g_wood, 'half of green waste')
F('ad_chp', 'ad', 'chp', ws, 'Biogas (mass)', 'Biogas', gas_t, '1.15 kg/m3'); F('ad_compo', 'ad', 'compo', ws, 'Dewatered digestate cake', 'Digestate cake', dcake, '30 % of digestate')
F('compo_decks', 'compo', 'decks', ws, 'Compost to platform planting', 'Compost to planting', comp_deck, 'equals green-waste offtake'); F('compo_farm', 'compo', 'farm', ws, 'Surplus compost', 'Compost export', comp_farm, 'compost - platform use')
F('therm_rcy', 'therm', 'rcy', ws, 'Vitrified slag for aggregate', 'Slag aggregate', th_slag, '12 %'); F('therm_haz', 'therm', 'haz', ws, 'Fly ash and gas-cleaning residue', 'Gas-cleaning residue', th_apc, '3 %')
X('compo_loss', 'compo', 'outflow', ws, 'CO2 and water vapour from composting', 'Composting mass loss', comp_loss, '45 %'); X('chp_gas', 'chp', 'outflow', ws, 'Biogas mass burned (excl. air)', 'Engine exhaust (biogas mass)', gas_t, 'equals biogas mass')
X('therm_gas', 'therm', 'outflow', ws, 'Waste mass converted to flue gas (excl. air)', 'Flue gas (waste mass)', th_gas, 'input - slag - residue'); X('mush_loss', 'mush', 'outflow', ws, 'Substrate respired and evaporated', 'Mushroom farm mass loss', mush_loss, 'closing term', 'derived closing term')
# --- materials
F('yard_dock_sec', 'yard', 'dock', ma, 'Recycled-content materials, goods and packaging', 'Recycled-content inputs', y_sec, 'remainder of demand'); F('yard_dock_ref', 'yard', 'dock', ma, 'Refurbished goods', 'Refurbished goods', y_ref, '32 % of new goods')
F('yard_dock_bio', 'yard', 'dock', ma, 'Bio-based renewable materials and goods', 'Bio-based inputs', y_bio, 'shares'); F('yard_dock_vir', 'yard', 'dock', ma, 'Virgin non-renewable materials and goods', 'Virgin non-renewable inputs', y_vir, 'shares')
F('bank_dock', 'bank', 'dock', ma, 'Components issued for direct reuse', 'Reused components', bank_reuse, '42 % of construction demand'); F('depot_dock', 'depot', 'dock', ma, 'Remanufactured components', 'Remanufactured components', reman_out, '95 % yield')
F('shellw_dock', 'shellw', 'dock', ma, 'Shell aggregate for maintenance concrete and paving', 'Shell aggregate', shell_dock, 'R4'); F('shellw_lime', 'shellw', 'lime', ma, 'Crushed shell exported', 'Shell export', shell_t - shell_dock, 'shell - platform use')
F('proc_shellw', 'proc', 'shellw', ma, 'Clean shellfish shell', 'Shell', shell_t, '50 % of landed weight')
for k, v in C.items():
    F(f'dock_{k}', 'dock', k, ma, 'Maintenance and refurbishment materials installed', 'Materials installed', v, 'stock x replacement rate'); F(f'{k}_bank', k, 'bank', ma, 'Components and materials removed', 'Materials removed', v, 'equals installation')
F('dock_res_goods', 'dock', 'res', ma, 'Goods and packaging to homes', 'Goods & packaging', goods_res - reuse_out + 0.8 * pk, 'equals non-organic waste leaving homes less reused goods')
F('dock_com_goods', 'dock', 'com', ma, 'Goods and packaging to commercial buildings', 'Goods & packaging', goods_com + 0.2 * pk, 'equals non-organic waste leaving')
F('depot_res', 'depot', 'res', ma, 'Repaired and resold goods', 'Reused goods', reuse_out, 'reuse shares less inventory build-up'); F('bank_depot', 'bank', 'depot', ma, 'Components for remanufacture', 'Components to reman', bank_hub, '12.7 %')
F('bank_rcy', 'bank', 'rcy', ma, 'Sorted deconstruction materials for recycling', 'Recycling export', bank_rcy, 'remainder')
X('bio_sea', 'bio', 'inflow', ma, 'Minerals deposited from seawater', 'Minerals from seawater', accreted, '10,000 m2 x 20 kg/m2/yr', 'assumption')
# --- nitrogen (attribute flows)
F('res_bw_n', 'res', 'bw', 'nitrogen', 'Nitrogen in residential wastewater', 'Wastewater N', N_r, '12 g N/person/day'); F('com_bw_n', 'com', 'bw', 'nitrogen', 'Nitrogen in commercial wastewater', 'Wastewater N', N_c, '12 g N/person/day')
F('bw_gh_n', 'bw', 'gh', 'nitrogen', 'Recovered nitrogen fertiliser to greenhouses', 'Recovered fertiliser N', N_crop * gh_t / veg_local, '0.3 % N in crop biomass'); F('bw_vf_n', 'bw', 'vf', 'nitrogen', 'Recovered nitrogen fertiliser to vertical farm', 'Recovered fertiliser N', N_crop * vf_t / veg_local, '0.3 % N in crop biomass')
F('bw_farm_n', 'bw', 'farm', 'nitrogen', 'Recovered nitrogen fertiliser exported', 'Fertiliser N export', N_farm, '60 % recovery less crop use'); F('bw_wet_n', 'bw', 'wet', 'nitrogen', 'Nitrogen in effluent', 'Effluent N', N_wet_in, '40 %')
F('wet_awp_n', 'wet', 'awp', 'nitrogen', 'Nitrogen in wetland outflow', 'Wetland outflow N', N_sea, '50 % removed'); F('awp_out_n', 'awp', 'out', 'nitrogen', 'Nitrogen in purification concentrate', 'Concentrate N', N_sea, 'RO rejection ~100 %')
X('out_n', 'out', 'outflow', 'nitrogen', 'Nitrogen discharged to sea', 'N discharged to sea', N_sea, 'sum of inflows')

# --- close energy at every on-platform asset that has not been closed explicitly (derived, labelled)
for k, t in D.twins.items():
    if t['site'] or not t['onsite']: continue
    i, o, ds = D.net(k, e); r = i - o - ds
    if abs(r) < 1e-6: continue
    if r > 0: X(f'{k}_diss', k, 'outflow', e, 'Electricity and heat dissipated to air, water or product', 'Heat dissipated', r, 'energy in - energy out', 'derived closing term')
    else: X(f'{k}_chem', k, 'inflow', e, 'Chemical energy of feedstock converted', 'Feedstock chemical energy', -r, 'energy out - energy in', 'derived closing term')

# =============================================================== KPIs
sal = (brine * 35 / 0.55 + awp_conc * 3 + V_cool * 35) / (brine + awp_conc + V_cool)
mat_resid = th_in - (fw_res - org_res) - (fw_com - org_com)
material_rec = ad_in + g_wood + frass + mush_spent + bales + card + depot_rcy + tex_reuse + bk_reuse + bsf_in + bank_reuse + bank_hub + bank_rcy
Kp = D.kpi
Kp('E1', 'Energy: renewable generation / consumption incl. losses (city account)', round(ratio_e, 3), '>= 1.10', '-', ratio_e >= 1.10, 'Wind, PV, floating PV and biogas; gasifier electricity is not counted as renewable')
Kp('E2', 'Energy: net electricity export to mainland', round(exp_e - imp_e), '> 0', 'MWh/yr', exp_e > imp_e, '')
Kp('E3', 'Energy: load met without grid import (synthetic dispatch)', round(self_share * 100, 1), '>= 80', '%', self_share >= 0.80, 'Indicative')
Kp('E4', 'Energy: peak grid exchange vs 20 MW cable', round(max(sim['peak_imp'], sim['peak_exp']), 1), '<= 20', 'MW', max(sim['peak_imp'], sim['peak_exp']) <= 20, 'Cable raised from 15 MW')
Kp('E5', 'Energy: end-use electricity per person', round(load / P, 2), 'report', 'MWh/person/yr', 'REPORTED', 'Was 2.95 in the energy-only design; food, water and materials plants add the difference')
Kp('W1', 'Water: drinking-grade export - freshwater import', round(export_w), '> 0', 'm3/yr', export_w > 0, 'No freshwater import')
Kp('W2', 'Water: export as share of demand', round(export_w / w_dem * 100, 1), '>= 10', '%', export_w / w_dem >= 0.10, 'Demand now includes food production')
Kp('W3', 'Water: outfall salinity after blending with cooling seawater (ambient 35)', round(sal, 2), '<= 38.5', 'g/L', sal <= 38.5, 'Target = ambient + 10 % at end of pipe; was 49.6 without blending')
Kp('S1', 'Waste: disposal share of all waste handled', round(disposal / w_total * 100, 2), '<= 2', '%', disposal / w_total <= 0.02, 'Waste handled includes deconstruction arisings and farm residues')
Kp('S2', 'Waste: marine litter recovered - waste disposed', round(debris - disposal, 1), '> 0', 't/yr', debris > disposal, 'Rests on assumed 100 t/yr of litter')
Kp('S3', 'Waste: thermal treatment share of all waste handled', round(th_in / w_total * 100, 1), '<= 25', '%', th_in / w_total <= 0.25, '')
Kp('F1', 'Food: protein exported / protein imported', round(exp_p / imp_p, 2), '>= 1.10', '-', exp_p / imp_p >= 1.10, f'{lease_ha} ha shellfish lease outside the boundary')
Kp('F2', 'Food: city protein production / protein supplied', round(prod_p / S_p, 2), '>= 1.0', '-', prod_p >= S_p, '')
Kp('F3', 'Food: city food-energy production / food energy supplied', round(prod_k / S_k, 2), '>= 1.0 for full net-positive', '-', 'NOT MET', 'Reported, not claimed; staples are imported')
Kp('M1', 'Materials: virgin non-renewable share of inputs', round(y_vir / mat_in * 100, 1), '<= 10', '%', y_vir / mat_in <= 0.10, '')
Kp('M2', 'Materials: new material created (shell + accreted mineral) / virgin non-renewable input', round((shell_t + accreted) / y_vir, 1), '>= 1.0', '-', (shell_t + accreted) >= y_vir, 'Shell alone gives the margin; no longer depends on accretion rate')
Kp('M3', 'Materials: goods, packaging and construction residue to gasifier, share of inputs', round(mat_resid / mat_in * 100, 1), '<= 6', '%', mat_resid / mat_in <= 0.06, 'Fails once sanitary, mixed and missorted goods from the waste model are counted')
Kp('X1', 'Cross-system: nitrogen removed from the bay in harvest - nitrogen discharged by the city', round(N_harv - N_sea, 1), '> 0', 't N/yr', N_harv > N_sea, 'Shellfish meat harvest vs outfall')
Kp('X2', 'Cross-system: sea area used outside the platform (lease, floating PV)', round(lease_ha + sw_ha + fpv_mwp / 1.3, 0), 'report', 'ha', 'REPORTED', f'{(lease_ha + sw_ha + fpv_mwp / 1.3) / 6.3:.0f} x the platform; plus two turbine sites')
Kp('X3', 'Cross-system: electricity recovered from waste (biogas engine + gasifier)', round(G_rec), 'report', 'MWh/yr', 'REPORTED', f'{G_rec / load:.1%} of load')

# =============================================================== spatial, SEE, findings
def sp(item, req, av, unit, note, st=None): D.spatial.append(dict(item=item, required=fmt(req) if not isinstance(req, str) else req, available=fmt(av) if not isinstance(av, str) else av, unit=unit, status=st or ('PASS' if req <= av else 'FAIL'), note=note))
sp('Roofs: PV 14,000 + greenhouses 8,000 + plant/access 6,350', 28350, roof, 'm2', 'Fully allocated. Single-system designs asked for 18,428 (PV) + 8,000 (greenhouses) + plant = over-subscribed; PV was cut. All roofs remain rain catchment.')
sp('Open deck: wetland 6,000 + planted/bioretention 20,790 + other 7,860', 34650, deck, 'm2', f'PV canopies ({pv_can_m2:,.0f} m2) stand over the 7,860 m2 of hard deck and about 2,500 m2 of shade-tolerant planting.')
svc = dict(energy=1200 + 1500, water=2200, waste=600 + 800 + 700 + 500 + 700, food=1200 + 300 + 600 + 400 + 1500, materials=1500 + 1500 + 800 + 400)
sp('Service floor below deck: energy 2,700, water 2,200, waste 3,300, food farms and processing 4,000, materials 4,200', sum(svc.values()), 0.40 * cb.AREA_M2, 'm2', 'Available = one service level under 40 % of the deck (assumed). The depot is counted once (shared by waste and materials).')
sp('Tanks in hull: chilled water 10,000, water 13,800, digesters 400', 24200, cb.AREA_M2 * 3 * 0.25, 'm3', 'Available = 25 % of a 3 m hull void (assumed); buoyancy and trim not checked.')
sp('Food hub and market in commercial floor area', 2000, 0.08 * cb.GFA_COM, 'm2', '8 % of commercial floor area assumed available.')
sp('Sea area outside the platform', f'{lease_ha + sw_ha + fpv_mwp / 1.3:,.0f}', 'sea lease', 'ha', 'Shellfish and seaweed lease, floating PV; plus turbine sites and cable/pipeline corridors. Licensing, navigation and ecology not assessed.', 'UNTESTED')
capex = dict(energy=99 - (18428 - 14000) * 0.215 / 1000 * 1.1 + 5 * 1.3 + 3, water=24, waste=32, food=37, materials=8)
D.see += [
 dict(aspect='Economic', finding='Indicative capital cost about ' + f'{sum(capex.values()):,.0f} M$ ({sum(capex.values()) * 1e6 / P:,.0f} $/person): ' + ', '.join(f'{k} {v:,.0f}' for k, v in capex.items()) + ' M$, from the single-system order-of-magnitude figures adjusted for the revisions. Sharing the depot, the sorting plant and the outfall avoids duplicate assets. No operating-cost or revenue model.', status='indicative'),
 dict(aspect='Social', finding='Residents are asked to accept recycled drinking water (40 % of the blend), a seafood-rich diet, three-stream waste sorting, refurbished goods and a gasifier on the platform. Each needs consent and governance that are not designed here. The systems create local work in mariculture, processing, repair and plant operation.', status='needs engagement'),
 dict(aspect='Environmental', finding=f'Benefits: net electricity and water export, {N_harv - N_sea:,.0f} t/yr net nitrogen removal from the bay, {debris:.0f} t/yr of litter removed, brine diluted to {sal:.1f} g/L. Burdens not assessed: thermal plume ({Q_rej:,.0f} MWh/yr of heat), shading and benthic effects of about {lease_ha + sw_ha + fpv_mwp / 1.3:,.0f} ha of sea use, gasifier emissions, embodied carbon.', status='partly assessed'),
 dict(aspect='Resilience', finding='Couplings add failure paths: a shellfish closure stops the protein export and the shell supply for materials; a digester outage sends sludge cake and food waste to the gasifier; loss of the cooling plant stops the vertical farm and the brine dilution. Buffers: 60 MWh battery, 3-4 days of potable storage, 30-day dry-food reserve, material bank.', status='qualitative')]
fd = lambda c, r, n: D.findings.append(dict(check=c, result=r, note=n))
nb = sum(1 for r in D.twin_balances() if r.get('status') == 'balanced')
fd('Energy conservation at every on-platform asset', 'pass', 'Table 4.1. End-use dissipation and feedstock chemical energy are derived closing terms and labelled as such.')
fd('Total mass conservation at every on-platform asset', 'pass', 'Water (1 t/m3) + waste + food + materials together, because mass changes system at many assets (table 4.1).')
fd('Boundary balances (energy; total mass)', 'pass', 'Table 4.2.')
fd('No double counting across systems', 'pass (by construction)', 'Each transfer is one flow record with one ID; shared assets (depot, sorting plant, outfall, buildings) exist once; organics and goods balances were reconciled (R2, R3).')
fd('Net-positive energy, water', 'pass', f'Energy ratio {ratio_e:.2f}, net export {exp_e - imp_e:,.0f} MWh; water export {export_w:,.0f} m3 ({export_w / w_dem:.0%} of demand).')
fd('Net-positive waste', 'pass (assumption-dependent)', f'Disposal {disposal:,.0f} t vs {debris:.0f} t litter recovered.')
fd('Net-positive food', 'pass in protein; fail in food energy', f'Protein export/import {exp_p / imp_p:.2f}; food-energy self-supply {prod_k / S_k:.0%}.')
fd('Net-positive materials', 'pass on M1, M2; fail on M3', f'Virgin {y_vir / mat_in:.1%}; created/virgin {(shell_t + accreted) / y_vir:.1f}; residue {mat_resid / mat_in:.1%} against a 6 % target.')
fd('Hourly energy adequacy', 'indicative', 'Synthetic 8,760 h dispatch; engine and gasifier treated as flat baseload.')
fd('Seasonal water storage, treatment performance, yields, carrying capacity, emissions', 'untested', 'As in the single-system designs: coefficients are assumed typical values.')
fd('Spatial fit', 'pass on assumed availabilities', f'Table 4.3; roofs are fully allocated; service floor {sum(svc.values()) / (0.40 * cb.AREA_M2):.0%} used.')
fd('Azure Digital Twins import', 'not performed', 'Structure checked locally only.')
U = D.unresolved
U('U1', 'wind', 'inflow', 'energy', 'Wind and solar resource at off-platform generators', 'MWh/year', 'Outside the boundary; no site data.')
U('U2', 'lease', 'inflow', 'food', 'Phytoplankton and nutrients filtered by shellfish', 't/year', 'No ecological model; carrying capacity untested.')
U('U3', 'bw', 'outflow', 'materials', 'Mass of recovered fertiliser product (struvite, ammonium sulphate)', 't/year', 'Only its nitrogen content is recorded; product mass is inside the effluent and sludge mass.')
U('U4', 'therm', 'inflow', 'waste', 'Combustion air', 't/year', 'Not estimated; flue gas recorded as waste-derived mass.')
U('U5', 'ad', 'inflow', 'water', 'Digester dilution water', 'm3/year', 'Not estimated.')
U('U6', 'proc', 'outflow', 'nitrogen', 'Nitrogen in seafood-processing and fish-farm effluents', 't N/year', 'Not estimated; would raise the load on the blackwater plant.')
U('U7', 'therm', 'outflow', 'energy', 'Usable heat from the gasifier', 'MWh/year', 'Recorded only as dissipated heat; no user assigned.')
U('U8', 'yard', 'inflow', 'materials', 'Upstream extraction and embodied carbon of imports', 't/year', 'Outside the boundary; no life-cycle data.')
D.limits += ['A twin has one `system` property, but shared assets (buildings, depot, digesters) belong to several systems; the primary system is stored on the twin and the system of each flow is stored on the flow.',
             'Mass that changes system (food to waste, sludge to digester feed, shell to material) is recorded once, labelled with the receiving system; total-mass balance groups in ledger.json make the conservation check explicit.',
             'Protein, food energy and nitrogen are extra system names with their own flowsTo links because a flow record holds one quantity.', 'Capacities, areas, yields, evidence types and hourly dispatch results are in ledger.json and calculations.md.']

# =============================================================== narrative and tables
D.narr['goals'] = [
 '<b>Request.</b> Integrate the energy, water, waste, food and materials systems into one design for the floating city (6.3 ha, 12,000 people). The five single-system designs are the starting point; they may be revised here, and their saved files are left unchanged.',
 '<b>Goals carried over.</b> Each system keeps its own definition of net-positive: energy (renewable generation at least 110 % of consumption and net export), water (no freshwater import, drinking-grade export of at least 10 % of demand), waste (disposal at most 2 % and less than the marine litter removed), '
 'food (protein export at least 110 % of protein import; food energy reported), materials (virgin non-renewable input at most 10 %, new material created at least equal to it, residue at most 6 %). Boundary: the 6.3 ha platform; period: one operating year; off-platform assets are twins outside the boundary.',
 '<b>What integration adds.</b> (1) Real loads replace placeholders. (2) Shared assets are counted once. (3) Outputs of one system become inputs of another. (4) Competing claims on roofs, floor area and feedstocks are settled. (5) Two cross-system indicators are added: net nitrogen exchange with the bay and total sea area used.']
D.narr['setting'] = cb.SETTING + ['Assumption IDs starting with R are the revisions made during integration. All other coefficients are those listed in the single-system reports.']
D.narr['design'] = [
 f'<b>One metabolism.</b> Sun, wind, rain, seawater, shellfish and imports enter; electricity, purified water, seafood, secondary materials, compost and a small residue leave. The platform holds {len([t for t in D.twins.values() if t["onsite"] and not t["site"]])} asset twins; {len([t for t in D.twins.values() if not t["onsite"]])} more sit outside the boundary.',
 f'<b>Energy.</b> End-use electricity rises from 35,363 to {load:,.0f} MWh/yr because the farms ({EU["vf"] + EU["gh"] + EU["mush"] + EU["ras"] + EU["bsf"] + EU["proc"] + EU["fhub"]:,.0f}), water plants ({EU["swro"] + EU["awp"] + EU["gw"] + EU["bw"] + EU["pot"] + EU["rec"]:,.0f}) and vertical-farm cooling are now modelled. Rooftop PV shrinks to make room for greenhouses; floating PV grows to 13 MWp; the biogas engine and gasifier add {G_rec:,.0f} MWh.',
 f'<b>Water.</b> Food production adds {sum(Wf.values()):,.0f} m3/yr of potable-grade demand and returns most of it as wastewater, so purification output rises and the export is {export_w:,.0f} m3/yr (112,088 in the water-only design). Brine is blended with {V_cool / 1e6:.1f} million m3/yr of cooling seawater.',
 f'<b>Waste and food.</b> Kitchen waste is split: households to digesters, commercial kitchens to the insect farm. Sludge cake, fish offal and green waste join the digesters; frass and spent mushroom substrate join the composter. Cardboard and coffee grounds feed mushrooms.',
 f'<b>Materials.</b> {shell_t:,.0f} t/yr of shell from seafood processing is crushed for aggregate and lime; it replaces most of the electrically grown mineral. The reuse depot and the remanufacturing hub are one asset.']
D.narr['validation'] = [
 'The integrated model was validated in the same four ways as the single systems: physical balances (energy and total mass at every on-platform asset and at the boundary), performance evidence (assumed coefficients; synthetic dispatch), spatial fit and socio-economic-environmental constraints. Each single system was validated on its own first (see its folder).',
 f'<b>Revisions triggered by checks.</b> (a) Summing single-system roof claims exceeded the roof area: PV was cut to 14,000 m2. (b) With real loads and the 8 MWp of floating PV from the energy-only design the energy ratio is {ratio8:.2f}, below 1.10; 13 MWp restores {ratio_e:.2f}, and the cable was raised to 20 MW for a peak export of {sim["peak_exp"]:.1f} MW. '
 '(c) The waste-only design counted 1,402 t/yr of organics while the food model produces 736 t/yr of kitchen waste: the food figure is used. (d) The materials-only design assumed 7.5 % residue from goods; with the waste model\'s sanitary, mixed and missorted fractions the residue target M3 fails and is reported as failed. '
 '(e) Brine salinity at the outfall was 49.6 g/L in the water-only design; routing cooling seawater to the same diffuser brings it to ambient + ' + f'{(sal / 35 - 1) * 100:.0f} %.']
D.narr['tradeoffs'] = [
 '<b>Trade-offs across systems.</b> (1) Food versus energy: the vertical farm, its cooling and seafood processing add about ' + f'{EU["vf"] + Q_vf / cop + EU["proc"]:,.0f} MWh/yr; roughly the output of the 5 MWp of floating PV that was added. (2) Food versus waste energy: sending commercial kitchen waste to insects and using the food model\'s smaller waste figure cuts biogas from 1,517 to {gas_mwh:,.0f} MWh. '
 f'(3) Roofs: greenhouses displace about 4,400 m2 of PV. (4) Water versus food: farms take drinking-grade water, raising desalination to {S_ro:,.0f} m3/yr. (5) Materials: relying on shell ties the materials claim to the shellfish lease. (6) Sea area: the city account needs about {lease_ha + sw_ha + fpv_mwp / 1.3:,.0f} ha of sea, {(lease_ha + sw_ha + fpv_mwp / 1.3) / 6.3:.0f} times the platform. '
 '(7) Not net-positive: food energy (staples are imported) and the materials residue target.',
 '<b>Unresolved quantities</b> (also in ledger.json):']
D.narr['export'] = cb.EXPORT
cp = [['Biogas engine and gasifier electricity', 'waste > energy', f'{G_rec:,.0f} MWh/yr'], ['Engine heat to hot water', 'waste > energy', f'{heat_dhw:,.0f} MWh/yr'], ['Vertical-farm lighting heat to district cooling', 'food > energy', f'{Q_vf:,.0f} MWh/yr'],
      ['Electricity to water plants', 'energy > water', f'{EU["swro"] + EU["awp"] + EU["gw"] + EU["bw"] + EU["pot"] + EU["rec"]:,.0f} MWh/yr'], ['Electricity to farms, processing, food hub', 'energy > food', f'{EU["vf"] + EU["gh"] + EU["mush"] + EU["ras"] + EU["bsf"] + EU["proc"] + EU["fhub"]:,.0f} MWh/yr'],
      ['Potable-grade water to farms and processing', 'water > food', f'{sum(Wf.values()):,.0f} m3/yr'], ['Farm drains, fish effluent, processing water to blackwater plant', 'food > water', f'{vf_dr + gh_dr + ras_eff + proc_ww:,.0f} m3/yr'],
      ['Cooling seawater return dilutes brine', 'energy > water', f'{V_cool:,.0f} m3/yr'], ['Sludge cake to digesters', 'water > waste', f'{cake:,.0f} t/yr'], ['Digestate liquor to blackwater plant', 'waste > water', f'{liquor:,.0f} m3/yr'],
      ['Recovered nitrogen to crops / exported', 'water > food', f'{N_crop:.1f} / {N_farm:.1f} t N/yr'], ['Kitchen waste, hub losses, crop residues to insects', 'food > waste > food', f'{bsf_in:,.0f} t/yr'], ['Cardboard and coffee grounds to mushrooms', 'waste > food', f'{mush_sub:,.0f} t/yr'],
      ['Fish offal, sludge, frass, spent substrate to digesters/composter', 'food > waste', f'{offal + ras_sl + frass + mush_spent:,.0f} t/yr'], ['Compost to planted decks', 'waste > green infrastructure', f'{comp_deck:,.0f} t/yr'],
      ['Shell to shell works', 'food > materials', f'{shell_t:,.0f} t/yr'], ['Goods and packaging become sorted waste', 'materials > waste', f'{goods + pk:,.0f} t/yr'], ['Reused goods and remanufactured parts', 'waste > materials', f'{reuse_out + reman_out:,.0f} t/yr'],
      ['Deconstruction and depot residue to gasifier; slag to aggregate', 'materials > waste > materials', f'{bank_res + depot_res:,.0f} / {th_slag:,.0f} t/yr']]
D.extra_tables.append(('Exchanges between systems (all are flow records in graph.json)', ['Exchange', 'Direction', 'Quantity'], cp, [55, 25, 20]))
single = {}
for d in ('energy', 'water', 'waste', 'food', 'materials'):
    try: single.update({k['id']: k['value'] for k in json.load(open(os.path.join(HERE, '..', d, 'ledger.json')))['kpis']})
    except Exception: pass
g = lambda k: fmt(single[k]) if isinstance(single.get(k), (int, float)) else str(single.get(k, 'n/a'))
cmp_ = [['Energy: generation / consumption', g('E1'), f'{ratio_e:.2f}', 'Real loads; PV roof cut; floating PV 13 MWp'], ['Energy: net export (MWh/yr)', g('E2'), fmt(exp_e - imp_e), ''],
        ['Energy: load met without import (%)', g('E5'), f'{self_share * 100:.1f}', 'Baseload from biogas engine and gasifier helps'], ['Water: export (m3/yr)', g('W2'), fmt(export_w), 'Food uses return most water to purification'],
        ['Water: export share of demand (%)', g('W3'), f'{export_w / w_dem * 100:.1f}', 'Demand larger'], ['Water: outfall salinity (g/L)', g('W10'), f'{sal:.1f}', 'Blended with cooling seawater'],
        ['Waste: disposal share (%)', g('S1'), f'{disposal / w_total * 100:.2f}', 'Wider waste base'], ['Waste: litter removed - disposal (t/yr)', g('S2'), f'{debris - disposal:.1f}', ''],
        ['Waste: net electricity (MWh/yr)', g('S6'), fmt(G_rec - EU['pneu'] - EU['mrf'] - EU['depot'] - EU['ad'] - EU['compo']), 'Less food waste to digesters'], ['Food: protein export / import', g('F1'), f'{exp_p / imp_p:.2f}', 'Unchanged'],
        ['Food: food-energy self-supply', g('F3'), f'{prod_k / S_k:.2f}', 'Not net-positive'], ['Materials: virgin share (%)', g('M1'), f'{y_vir / mat_in * 100:.1f}', 'Goods balance reconciled'],
        ['Materials: created / virgin', g('M2'), f'{(shell_t + accreted) / y_vir:.1f}', 'Shell replaces accretion'], ['Materials: residue share (%)', g('M3'), f'{mat_resid / mat_in * 100:.1f}', 'Fails 6 % target after reconciliation']]
D.extra_tables.append(('Single-system results compared with the integrated design', ['Indicator', 'Single-system', 'Integrated', 'Why it changed'], cmp_, [34, 14, 14, 38]))

# =============================================================== figures and write-out
fig = os.path.join(HERE, 'figures'); os.makedirs(fig, exist_ok=True)
cons_keys = ['mob', 'realm', 'swro', 'awp', 'gw', 'bw', 'pot', 'rec', 'pneu', 'mrf', 'depot', 'compo', 'gh', 'mush', 'ras', 'bsf', 'proc', 'fhub', 'bio', 'bank', 'shellw', 'dock']
PE = dict(wind=(0, 0), fpv=(0, 1), pvroof=(0, 2), pvcan=(0, 3), pvfac=(0, 4), therm=(0, 5.2), chp=(0, 6.4), ad=(0, 7.6), hub=(1.4, 3), bess=(1.4, 0.4), grid=(1.4, 6.6), tes=(2.8, -0.4), dcp=(2.8, 0.9), dhw=(2.8, 7.4),
          res=(4.2, -0.4), com=(4.2, 0.9), vf=(5.5, 0.2))
for i, k in enumerate(cons_keys): PE[k] = (4.2 + 1.3 * (i % 3), 2.2 + 0.85 * (i // 3))
PW = dict(roofs=(0, 0), decks=(0, 1.3), swro=(0, 2.7), pot=(1.1, 1), rec=(1.1, 3.6), awp=(1.1, 5), res=(2.2, -0.2), com=(2.2, 1.0), gw=(3.3, 0.3), bw=(3.3, 1.9), dew=(4.4, 2.6), wet=(3.3, 3.5), out=(2.2, 5), main=(0, 5), dcp=(3.3, 5),
          gh=(5.5, -1.4), vf=(5.5, -0.5), ras=(5.5, 0.4), proc=(5.5, 1.3), mush=(4.4, -1.4), fhub=(4.4, -0.5), ad=(4.4, 3.8))
PS = dict(skim=(0, -1.3), res=(0, 0), com=(0, 1.3), decks=(0, 4.2), dew=(0, 5.4), ras=(0, 6.6), pneu=(1.2, 0.3), depot=(1.2, 2.0), bsf=(1.2, 3.3), fhub=(0, 2.9), gh=(2.4, 2.9), vf=(2.4, 3.9), mrf=(2.4, -1), mush=(3.6, -1.9), therm=(2.4, 1.6), bank=(1.2, -1.5),
          ad=(2.4, 5.0), chp=(3.6, 6.2), compo=(3.6, 4.2), rcy=(4.8, -1), haz=(4.8, 2.0), farm=(4.8, 4.2))
PF = dict(imp=(0, 0), lease=(0, 2.4), swf=(0, 3.6), gh=(1.2, -1.2), vf=(1.2, 0), proc=(1.2, 2.4), mush=(1.2, 4.8), fhub=(2.4, 0.6), ras=(2.4, 3.8), bsf=(3.6, 2.6), res=(3.6, -0.6), com=(3.6, 0.9), mkt=(2.4, 5.4))
PM = dict(yard=(0, 1.2), bio=(0, 3), dock=(1.2, 1.8), res=(2.4, 0), com=(2.4, 1.1), hull=(2.4, 2.2), infra=(2.4, 3.3), bank=(3.6, 1.4), depot=(3.6, 3.6), rcy=(4.8, 2.0), proc=(0, 4.4), shellw=(1.2, 4.4), lime=(2.4, 4.8))
for s_, pos_, cap_ in (('energy', PE, 'Energy (MWh/yr): generation, storage, heat recovery and every electricity user.'), ('water', PW, 'Water (m3/yr), including food-system uses and returns and the cooling-seawater dilution of brine.'),
                       ('waste', PS, 'Waste (t/yr), including food residues and material residues that enter the waste system.'), ('food', PF, 'Food (t/yr fresh mass).'), ('materials', PM, 'Materials (t/yr) and stocks (t).')):
    pth = os.path.join(fig, f'integrated-{s_}.png'); D.diagram(pth, systems=[s_], pos=pos_, title=f'Integrated design - {s_} flows'); D.figs.append((pth, f'Figure. {cap_}'))
pth = os.path.join(fig, 'integrated-boundary-energy.png'); D.boundary_chart(pth, gi=0, topn=10); D.figs.append((pth, 'Figure. Energy crossing the platform boundary.'))
pth = os.path.join(fig, 'integrated-boundary-mass.png'); D.boundary_chart(pth, gi=1, topn=12); D.figs.append((pth, 'Figure. Mass crossing the platform boundary (tonnes; water at 1 t/m3). Cooling seawater dominates; the rest is rain, seawater for RO, shellfish, food and materials.'))
D.write(HERE, calc, readme_extra=(
 'Integrated energy, water, waste, food and materials design for the 6.3 ha, 12,000-person floating city. The five single-system designs in the sibling folders were combined and revised here; their files are unchanged. '
 f'Results: energy ratio {ratio_e:.2f} with {exp_e - imp_e:,.0f} MWh/yr net export; {export_w:,.0f} m3/yr of purified water exported with no freshwater import; disposal {disposal:,.0f} t/yr against {debris:.0f} t/yr of marine litter removed; '
 f'protein export/import {exp_p / imp_p:.2f}; new material created {(shell_t + accreted) / y_vir:.1f} x virgin input. Not met: food-energy self-supply ({prod_k / S_k:.0%}) and the 6 % materials-residue target ({mat_resid / mat_in:.1%}). '
 f'The city account depends on about {lease_ha + sw_ha + fpv_mwp / 1.3:,.0f} ha of sea outside the platform and two wind turbines. Site, climate and coefficients are labelled assumptions. See `design-report.pdf`.'))
