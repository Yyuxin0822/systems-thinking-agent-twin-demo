"""Net-positive FOOD system for a 6.3 ha / 12,000-person floating city.
Run: python3 calculations.py  -> graph.json, ledger.json, calculations.md, design-report.pdf, figures/
Food in tonnes fresh mass per year (stocks t). Protein (t/yr) and food energy (Gcal/yr = million kcal/yr) are tracked along the
edible supply chain as separate systems. Electricity and water are supporting dependencies.
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from emm_lib import Design, fmt
import city_basis as cb

D = Design('fc2f', 'Floating city - net-positive food system', {'food': ('t/year', 't', 1.0)},
           other_units={'protein': ('t protein/year', 't protein', 1.0), 'foodenergy': ('Gcal/year', 'Gcal', 1.0), 'energy': ('MWh/year', 'MWh', 1.0), 'water': ('m3/year', 'm3', 1.0)},
           space=cb.SPACE, period=cb.PERIOD, closure=[{'food': 1.0}, {'protein': 1.0}, {'foodenergy': 1.0}], model_path=os.path.join(HERE, 'model.json'))
A = D.assume; calc = []; P = cb.POP; K = P * 365 / 1e6   # t/yr per g/person/day
A('A1', 'Platform area (given)', cb.AREA_M2, 'm2', 'prompt'); A('A2', 'Population (given)', P, 'people', 'prompt')
A('A3', 'Setting: sheltered subtropical bay with productive (phytoplankton-rich) water suitable for shellfish; mainland port 2 km away', None, '', 'assumed - no site or water-quality data given')
# diet: g/person/day supplied, protein fraction, kcal per kg
diet = dict(staples=(330, 0.08, 3100), pulses=(80, 0.22, 3800), oils_sugar=(60, 0.0, 7500), vegetables=(350, 0.015, 300), fruit=(200, 0.007, 550),
            shellfish=(50, 0.12, 860), fish=(40, 0.19, 1300), seaweed=(20, 0.02, 400), eggs_dairy=(150, 0.09, 1300), mushrooms=(20, 0.03, 250), other=(100, 0.03, 2000))
A('A4', 'Diet supplied per person per day (g): staples 330, pulses/nuts 80, oils+sugar 60, vegetables 350, fruit 200, shellfish meat 50, fish 40, seaweed 20, eggs/dairy 150, mushrooms 20, other 100', 1400, 'g/person/day',
  'assumed plant- and seafood-rich diet; protein and energy contents are typical food-composition values')
c_waste = A('A5', 'Food wasted in homes and kitchens (peelings, plate waste)', 0.12, 'fraction of supply', 'assumed after prevention')
hub_loss = A('A6', 'Loss at the food hub (spoilage, trimming)', 0.02, 'fraction of throughput', 'assumed')
res_sh = A('A7', 'Share of food eaten at home', 0.75, 'fraction', 'assumed')
vf_t = A('A8', 'Vertical farm marketable yield (leafy greens, herbs): 5,000 m2 of growing area x 80 kg/m2/yr', 400.0, 't/yr', 'assumed typical for stacked LED hydroponics')
gh_m2 = A('A9', 'Rooftop hydroponic greenhouses', 8000.0, 'm2', 'design choice; 28 % of roof area'); gh_y = A('A10', 'Greenhouse yield (tomato, cucumber, pepper, beans)', 40.0, 'kg/m2/yr', 'assumed')
resid = A('A11', 'Crop residue as share of marketable yield', 0.20, 'fraction', 'assumed')
mush_t = A('A12', 'Mushroom farm yield on 180 t/yr of cardboard and coffee-ground substrate', 90.0, 't/yr', 'assumed 50 % of wet substrate')
my = A('A13', 'Shellfish (green mussel, oyster) longline yield, whole live weight', 60.0, 't/ha/yr', 'assumed; reported yields range roughly 30-100+; site carrying capacity not assessed')
meat = A('A14', 'Meat share of whole shellfish', 0.30, 'fraction', 'assumed'); shell = A('A15', 'Shell share of whole shellfish', 0.50, 'fraction', 'assumed')
sw_ha = A('A16', 'Seaweed lines interleaved with shellfish', 6.0, 'ha', 'design choice'); sw_y = A('A17', 'Seaweed yield, fresh', 30.0, 't/ha/yr', 'assumed')
ras_t = A('A18', 'Recirculating fish farm output (whole fish), fed only on insect larvae and shellfish trimmings', 50.0, 't/yr', 'design choice limited by on-platform feed')
byp = A('A19', 'Shellfish trimmings and undersize meat used as fish feed', 150.0, 't/yr', 'design choice')
bsf_l = A('A20', 'Black-soldier-fly larvae yield on food residues (fresh)', 0.20, 't/t substrate', 'assumed'); bsf_f = A('A21', 'Insect frass yield', 0.30, 't/t substrate', 'assumed')
margin = A('A22', 'Net-positive margin on protein trade', 1.10, 'export/import', 'design choice')
A('A23', 'Electricity: vertical farm 9 kWh/kg; greenhouse 60 kWh/m2; mushrooms 1.5 kWh/kg; fish farm 6 kWh/kg; insects 0.2 MWh/t substrate; processing 80 kWh/t landed; hub cold chain 100 kWh/t', None, '', 'assumed typical')
A('A24', 'Water: vertical farm 20 L/kg; greenhouse 60 L/kg; fish farm 400 L/kg; processing 1 m3/t; mushrooms 10 L/kg; hub 0.3 m3/t', None, '', 'assumed typical')
A('A25', 'Indicative capital cost (vertical farm 10, greenhouses 5, sea lease gear and boats 9, processing 6, fish/insect/mushroom 4, hub 3)', 37.0, 'M$', 'order-of-magnitude assumption')
A('A26', 'Strategic dry-food reserve held at the hub', 30.0, 'days of staples and pulses', 'design choice for supply interruption')

sup = {k: v[0] * K for k, v in diet.items()}                      # t/yr delivered to buildings
pr = lambda k, t: t * diet[k][1]; kc = lambda k, t: t * diet[k][2] / 1000   # t protein, Gcal
S = sum(sup.values()); S_p = sum(pr(k, t) for k, t in sup.items()); S_k = sum(kc(k, t) for k, t in sup.items())
need = {k: t / (1 - hub_loss) for k, t in sup.items()}            # into hub
gh_t = gh_m2 * gh_y / 1000; veg_local = vf_t + gh_t
mush_t = need['mushrooms']   # farm sized to city demand (about 90 t, A12)
fish_local = ras_t * 0.5
local = dict(vegetables=veg_local, mushrooms=need['mushrooms'], shellfish=need['shellfish'], seaweed=need['seaweed'], fish=fish_local)
imp = {k: need[k] - local.get(k, 0.0) for k in need}; imp = {k: v for k, v in imp.items() if v > 1e-6}
imp_p = sum(pr(k, t) for k, t in imp.items()); imp_k = sum(kc(k, t) for k, t in imp.items())
# shellfish lease sized so exported protein >= margin x imported protein
sw_t = sw_ha * sw_y; sw_exp = sw_t - need['seaweed']
meat_exp_need = (margin * imp_p - pr('seaweed', sw_exp)) / diet['shellfish'][1]
lease_ha = math.ceil((meat_exp_need + need['shellfish'] + byp) / meat / my / 5) * 5
landed = lease_ha * my; meat_t = landed * meat; shell_t = landed * shell; liquor = landed - meat_t - shell_t
meat_exp = meat_t - need['shellfish'] - byp
exp_p = pr('shellfish', meat_exp) + pr('seaweed', sw_exp); exp_k = kc('shellfish', meat_exp) + kc('seaweed', sw_exp)
prod_p = pr('shellfish', meat_t - byp) + pr('seaweed', sw_t) + pr('vegetables', veg_local) + pr('mushrooms', mush_t) + pr('fish', fish_local)
prod_k = kc('shellfish', meat_t - byp) + kc('seaweed', sw_t) + kc('vegetables', veg_local) + kc('mushrooms', mush_t) + kc('fish', fish_local)
H_in = sum(need.values()); H_loss = H_in - S
fw_res, fw_com = c_waste * S * res_sh, c_waste * S * (1 - res_sh)
crop_res = resid * veg_local
bsf_in = H_loss + fw_com + crop_res; larvae = bsf_l * bsf_in; frass = bsf_f * bsf_in; bsf_out = bsf_in - larvae - frass
ras_in = larvae + byp; ras_sl = 40.0; ras_loss = ras_in - ras_t - ras_sl; offal = ras_t - fish_local
mush_sub = 180.0; mush_spent = 60.0; mush_loss = mush_sub - mush_t - mush_spent
E = dict(vf=vf_t * 9, gh=gh_m2 * 0.060, mush=mush_t * 1.5, ras=ras_t * 6, bsf=bsf_in * 0.2, proc=landed * 0.080, hub=H_in * 0.100); Etot = sum(E.values())
Wt = dict(vf=vf_t * 20, gh=gh_t * 60, ras=ras_t * 400, proc=landed * 1.0, mush=mush_t * 10, hub=H_in * 0.3); Wtot = sum(Wt.values())
perish = (veg_local + mush_t + need['shellfish'] + need['seaweed'] + fish_local) / (need['vegetables'] + need['mushrooms'] + need['shellfish'] + need['seaweed'] + need['fish'])
ha_kcal = (imp_k - exp_k) / (my * meat * diet['shellfish'][2] / 1000)
reserve = (sup['staples'] + sup['pulses']) / 365 * 30
calc += ['## Diet and demand', '',
 '| Food group | g/person/day | t/yr supplied | protein t/yr | Gcal/yr | source |', '|---|---:|---:|---:|---:|---|'] + [
 f'| {k} | {diet[k][0]} | {sup[k]:,.0f} | {pr(k, sup[k]):,.1f} | {kc(k, sup[k]):,.0f} | {"city" if k in local and k not in imp else "city + import" if k in local else "import"} |' for k in diet] + [
 f'| **total** | {sum(v[0] for v in diet.values())} | {S:,.0f} | {S_p:,.1f} | {S_k:,.0f} | |', '',
 f'- Per person per day: {S_k * 1e6 / P / 365:,.0f} kcal and {S_p * 1e6 / P / 365:.0f} g protein supplied; {c_waste:.0%} wasted in kitchens; hub loss {hub_loss:.0%} -> purchases into hub {H_in:,.0f} t/yr', '',
 '## City production', '',
 f'- Vertical farm {vf_t:,.0f} t; rooftop greenhouses {gh_m2:,.0f} m2 x {gh_y} kg = {gh_t:,.0f} t; mushrooms {mush_t:,.0f} t; fish {ras_t:,.0f} t whole = {fish_local:,.0f} t edible',
 f'- Imports {sum(imp.values()):,.0f} t carrying {imp_p:,.1f} t protein and {imp_k:,.0f} Gcal',
 f'- Shellfish lease sized for exported protein >= {margin} x imported protein: {lease_ha} ha x {my} t/ha = {landed:,.0f} t landed -> meat {meat_t:,.0f}, shell {shell_t:,.0f}, liquor {liquor:,.0f}',
 f'- Shellfish meat: city {need["shellfish"]:,.0f}; fish feed {byp:,.0f}; export {meat_exp:,.0f} t. Seaweed {sw_t:,.0f} t: city {need["seaweed"]:,.0f}, export {sw_exp:,.0f}',
 f'- **Protein: exported {exp_p:,.1f} t vs imported {imp_p:,.1f} t -> ratio {exp_p / imp_p:.2f}; city production {prod_p:,.1f} t vs supply {S_p:,.1f} t -> {prod_p / S_p:.2f}**',
 f'- **Food energy: exported {exp_k:,.0f} Gcal vs imported {imp_k:,.0f} Gcal -> ratio {exp_k / imp_k:.2f}; city production {prod_k:,.0f} vs supply {S_k:,.0f} Gcal -> {prod_k / S_k:.2f} (not net-positive)**',
 f'- Extra shellfish lease needed for food-energy parity: {ha_kcal:,.0f} ha (not adopted)', '',
 '## Residues and loops', '',
 f'- Kitchen waste: homes {fw_res:,.0f} t (to organics recovery), commercial {fw_com:,.0f} t (to insects); hub loss {H_loss:,.0f}; crop residues {crop_res:,.0f}',
 f'- Insect farm: substrate {bsf_in:,.0f} -> larvae {larvae:,.0f} + frass {frass:,.0f} + respiration/evaporation {bsf_out:,.0f}',
 f'- Fish farm: feed {ras_in:,.0f} (larvae + shellfish trimmings) -> fish {ras_t:,.0f} + sludge {ras_sl:,.0f} + respiration/water loss {ras_loss:,.0f}; wet-feed to fish ratio {ras_in / ras_t:.1f}',
 f'- Dependencies: electricity {Etot:,.0f} MWh/yr (' + ', '.join(f'{k} {v:,.0f}' for k, v in E.items()) + f'); water {Wtot:,.0f} m3/yr', '']

T = D.twin; W = 'food'
T('platform', 'process', 'Floating city platform (6.3 ha)', 'City platform', W, site=True, desc='The site. Container only.')
T('imp', 'input', 'Mainland food distributors (via port, by electric barge)', 'Mainland food distributors', W, onsite=False, pos=(0, 0), desc='Wholesale suppliers of staples, pulses, oils, fruit, eggs/dairy and the balance of vegetables and fish.')
T('lease', 'input', f'Shellfish longline sea lease ({lease_ha} ha)', 'Shellfish sea lease', W, onsite=False, pos=(0, 2.4), desc=f'City-operated mussel and oyster longlines on a {lease_ha} ha lease about 1 km from the platform; unfed, filter-feeding. Green infrastructure outside the boundary.')
T('swf', 'input', 'Seaweed lines within the sea lease (6 ha)', 'Seaweed lines', W, onsite=False, pos=(0, 3.6), desc='Seaweed grown between shellfish lines; takes up dissolved nutrients.')
T('srt', 'input', 'Dry recyclables sorting plant (waste model)', 'Sorting plant', W, pos=(0, 4.8), terminal=True, desc='Dependency: supplies clean cardboard and coffee grounds as mushroom substrate.')
T('gh', 'input', 'Rooftop hydroponic greenhouses (8,000 m2)', 'Rooftop greenhouses', W, pos=(1.2, -1.2), desc='Naturally lit, closed-loop hydroponic greenhouses on residential roofs.')
T('vf', 'input', 'Vertical farm in podium (5,000 m2 growing area)', 'Vertical farm', W, pos=(1.2, 0), desc='Six-tier LED hydroponic farm for leafy greens and herbs on about 1,200 m2 of windowless podium floor.')
T('proc', 'process', 'Seafood landing and processing hall', 'Seafood processing hall', W, pos=(1.2, 2.4), desc='Quay, depuration tanks, steaming/shucking line, blast freezer and packing.')
T('mush', 'process', 'Mushroom farm', 'Mushroom farm', W, pos=(1.2, 4.8), desc='Oyster-mushroom grow rooms in the hull using cardboard and coffee grounds.')
T('hub', 'process', 'Food hub: market hall, cold store and dry-food reserve', 'Food hub & market', W, pos=(2.4, 0.6), desc='Receives all food, holds chilled stock and a 30-day dry reserve, supplies shops, canteens and homes.')
T('ras', 'process', 'Recirculating aquaculture fish farm', 'Fish farm (recirculating)', W, pos=(2.4, 3.8), desc='Indoor tanks (about 500 m3) growing barramundi-type fish on insect larvae and shellfish trimmings.')
T('bsf', 'process', 'Black-soldier-fly insect farm', 'Insect farm', W, pos=(3.6, 2.6), desc='Converts hub losses, commercial kitchen waste and crop residues into larvae (fish feed) and frass.')
T('res', 'output', 'Residential buildings (household kitchens)', 'Residential buildings', W, pos=(3.6, -0.6), desc='Home kitchens of 12,000 people.')
T('com', 'output', 'Commercial and civic buildings (restaurants, canteens)', 'Commercial & civic bldgs', W, pos=(3.6, 0.9), desc='Restaurants, school and workplace canteens.')
T('mkt', 'output', 'Mainland seafood market', 'Mainland seafood market', W, onsite=False, pos=(2.4, 5.4), desc='Buyers of exported shellfish meat and seaweed.')
T('lime', 'output', 'Mainland lime and aggregate works', 'Mainland lime works', W, onsite=False, pos=(0, 1.2), desc='Takes clean shell for lime, poultry grit and aggregate.')
T('org', 'output', 'Organics recovery: digesters and composter (waste model)', 'Digesters & composter', W, pos=(4.8, 2.6), terminal=True, desc='Dependency: receives household food waste, frass, spent substrate, fish offal and sludge.')
T('bwp', 'output', 'Blackwater bioreactor (water model)', 'Blackwater bioreactor', W, pos=(1.2, 3.6), terminal=True, desc='Dependency: receives shellfish cooking liquor and wash water.')
T('esub', 'input', 'City microgrid substation (energy model)', 'Microgrid substation', 'energy', pos=(4.8, 4.8), terminal=True, desc='Dependency: electricity supply.')
T('wsup', 'input', 'Reclaimed-water tank and network (water model)', 'Reclaimed-water network', 'water', pos=(3.6, 4.8), terminal=True, desc='Dependency: water supply for farms, processing and washdown.')

D.stock('hub_store', 'hub', 'Food held in cold store and dry reserve', 'Food in store', 170.0 + reserve, 170.0 + reserve, capacity='450 t', basis=f'10 days of chilled turnover + 30-day dry reserve ({reserve:,.0f} t); steady state')
D.stock('ras_fish', 'ras', 'Live fish in tanks', 'Live fish biomass', 20.0, 20.0, capacity='20 t at 40 kg/m3', basis='Steady state')
D.stock('vf_crop', 'vf', 'Standing crop in vertical farm', 'Standing crop', 15.0, 15.0, basis='About two weeks of yield; steady state')
D.stock('lease_crop', 'lease', 'Shellfish on the lines', 'Shellfish on lines', 0.6 * landed, 0.6 * landed, basis='Assumed 0.6 x annual harvest; outside the boundary')

F = D.flow
def edible(fid, a, b, cat, t, qn, dn, basis, kind='calculated'):
    F(fid, a, b, W, qn, dn, t, basis, kind)
    if diet[cat][1] > 0: F(fid + '_p', a, b, 'protein', 'Protein in ' + qn[0].lower() + qn[1:], 'Protein', pr(cat, t), 'food-composition factor (A4)')
    F(fid + '_k', a, b, 'foodenergy', 'Food energy in ' + qn[0].lower() + qn[1:], 'Food energy', kc(cat, t), 'food-composition factor (A4)')
names = dict(staples='Cereals, tubers and other staples', pulses='Pulses, nuts and soy foods', oils_sugar='Oils and sugar', vegetables='Vegetables', fruit='Fruit', fish='Fish', eggs_dairy='Eggs and dairy', other='Other foods and condiments')
for k, t in imp.items(): edible(f'imp_hub_{k}', 'imp', 'hub', k, t, names[k] + ' imported', names[k].split(',')[0].split(' and')[0] + ' import', 'hub demand - city production')
edible('gh_hub', 'gh', 'hub', 'vegetables', gh_t, 'Greenhouse vegetables', 'Greenhouse vegetables', 'A9 x A10')
edible('vf_hub', 'vf', 'hub', 'vegetables', vf_t, 'Vertical-farm greens and herbs', 'Leafy greens & herbs', 'A8')
edible('mush_hub', 'mush', 'hub', 'mushrooms', mush_t, 'Mushrooms', 'Mushrooms', 'A12')
edible('ras_hub', 'ras', 'hub', 'fish', fish_local, 'Fish fillets and edible portions', 'City-farmed fish', 'A18 x 50 % edible')
edible('swf_hub', 'swf', 'hub', 'seaweed', need['seaweed'], 'Seaweed for city consumption', 'Seaweed', 'diet demand')
edible('swf_mkt', 'swf', 'mkt', 'seaweed', sw_exp, 'Seaweed exported', 'Seaweed export', 'yield - city demand')
F('lease_proc', 'lease', 'proc', W, 'Whole live shellfish landed', 'Landed shellfish', landed, 'lease area x A13')
F('lease_proc_p', 'lease', 'proc', 'protein', 'Protein in landed shellfish meat', 'Protein', pr('shellfish', meat_t), 'meat x 12 %')
F('lease_proc_k', 'lease', 'proc', 'foodenergy', 'Food energy in landed shellfish meat', 'Food energy', kc('shellfish', meat_t), 'meat x 860 kcal/kg')
edible('proc_hub', 'proc', 'hub', 'shellfish', need['shellfish'], 'Shellfish meat for city consumption', 'Shellfish meat', 'diet demand')
edible('proc_mkt', 'proc', 'mkt', 'shellfish', meat_exp, 'Shellfish meat exported', 'Shellfish meat export', 'meat - city demand - fish feed')
F('proc_ras', 'proc', 'ras', W, 'Shellfish trimmings and undersize meat as fish feed', 'Shellfish trimmings', byp, 'A19')
F('proc_lime', 'proc', 'lime', W, 'Clean shell', 'Shell', shell_t, 'A15'); F('proc_bwp', 'proc', 'bwp', W, 'Cooking liquor, byssus and wash water', 'Processing liquor', liquor, 'landed - meat - shell')
Sp, Sk = S_p, S_k
for k, sh in (('res', res_sh), ('com', 1 - res_sh)):
    F(f'hub_{k}', 'hub', k, W, 'Food delivered to ' + ('homes' if k == 'res' else 'restaurants and canteens'), 'Food supply', S * sh, 'A4 x A7')
    F(f'hub_{k}_p', 'hub', k, 'protein', 'Protein in food delivered', 'Protein', Sp * sh, 'sum over food groups'); F(f'hub_{k}_k', 'hub', k, 'foodenergy', 'Food energy in food delivered', 'Food energy', Sk * sh, 'sum over food groups')
F('hub_bsf', 'hub', 'bsf', W, 'Spoiled and trimmed food from hub', 'Hub losses', H_loss, 'A6')
F('com_bsf', 'com', 'bsf', W, 'Commercial kitchen food waste', 'Kitchen food waste', fw_com, 'A5'); F('res_org', 'res', 'org', W, 'Household food waste', 'Household food waste', fw_res, 'A5')
F('gh_bsf', 'gh', 'bsf', W, 'Greenhouse crop residues', 'Crop residues', resid * gh_t, 'A11'); F('vf_bsf', 'vf', 'bsf', W, 'Vertical-farm crop residues', 'Crop residues', resid * vf_t, 'A11')
F('bsf_ras', 'bsf', 'ras', W, 'Live insect larvae as fish feed', 'Insect larvae', larvae, 'A20'); F('bsf_org', 'bsf', 'org', W, 'Insect frass', 'Frass', frass, 'A21')
F('ras_org_offal', 'ras', 'org', W, 'Fish offal and frames', 'Fish offal', offal, '50 % of whole fish'); F('ras_org_sludge', 'ras', 'org', W, 'Fish-farm sludge', 'Fish sludge', ras_sl, 'assumed', 'assumption')
F('srt_mush', 'srt', 'mush', W, 'Cardboard and coffee grounds as mushroom substrate', 'Mushroom substrate', mush_sub, 'A12', 'assumption'); F('mush_org', 'mush', 'org', W, 'Spent mushroom substrate', 'Spent substrate', mush_spent, 'assumed', 'assumption')
for k, nm in (('vf', 'vertical farm'), ('gh', 'greenhouses'), ('mush', 'mushroom farm'), ('ras', 'fish farm'), ('bsf', 'insect farm'), ('proc', 'seafood processing'), ('hub', 'food hub cold chain')):
    F(f'esub_{k}_e', 'esub', k, 'energy', f'Electricity to {nm}', 'Electricity', E[k], 'A23', 'assumption')
    if k in Wt: F(f'wsup_{k}_w', 'wsup', k, 'water', f'Water to {nm}', 'Water', Wt[k], 'A24', 'assumption')
X = D.exch
X('gh_grow', 'gh', 'inflow', W, 'Biomass grown in greenhouses from CO2, water and nutrients', 'Crop growth', gh_t * (1 + resid), 'yield + residues'); X('vf_grow', 'vf', 'inflow', W, 'Biomass grown in vertical farm from CO2, water and nutrients', 'Crop growth', vf_t * (1 + resid), 'yield + residues')
X('res_eat', 'res', 'outflow', W, 'Food eaten at home (leaves the food system as metabolism)', 'Food eaten', S * res_sh * (1 - c_waste), '1 - A5'); X('com_eat', 'com', 'outflow', W, 'Food eaten in restaurants and canteens', 'Food eaten', S * (1 - res_sh) * (1 - c_waste), '1 - A5')
X('bsf_loss', 'bsf', 'outflow', W, 'Insect respiration and evaporation', 'Insect farm mass loss', bsf_out, '1 - A20 - A21'); X('ras_loss', 'ras', 'outflow', W, 'Fish respiration and water lost from feed', 'Fish farm mass loss', ras_loss, 'feed - fish - sludge', 'derived closing term')
X('mush_loss', 'mush', 'outflow', W, 'Substrate respired and evaporated', 'Mushroom farm mass loss', mush_loss, 'substrate - mushrooms - spent substrate', 'derived closing term')
for s_, f_, cat_ in (('protein', pr, None), ('foodenergy', kc, None)):
    tag = 'p' if s_ == 'protein' else 'k'; q = 'Protein' if s_ == 'protein' else 'Food energy'
    X(f'gh_syn_{tag}', 'gh', 'inflow', s_, f'{q} formed in greenhouse crops', f'{q} formed', f_('vegetables', gh_t), 'equals content of yield')
    X(f'vf_syn_{tag}', 'vf', 'inflow', s_, f'{q} formed in vertical-farm crops', f'{q} formed', f_('vegetables', vf_t), 'equals content of yield')
    X(f'mush_syn_{tag}', 'mush', 'inflow', s_, f'{q} formed in mushrooms', f'{q} formed', f_('mushrooms', mush_t), 'equals content of yield')
    X(f'ras_syn_{tag}', 'ras', 'inflow', s_, f'{q} in edible fish (from feed outside the edible chain)', f'{q} formed', f_('fish', fish_local), 'equals content of edible fish')
    X(f'proc_byp_{tag}', 'proc', 'outflow', s_, f'{q} in shellfish trimmings sent to fish feed', f'{q} to feed', f_('shellfish', byp), 'leaves the edible chain')
    tot = Sp if s_ == 'protein' else Sk
    hub_in = sum(f['value'] for f in D.flows.values() if f['dst'] == 'hub' and f['system'] == s_)
    X(f'hub_loss_{tag}', 'hub', 'outflow', s_, f'{q} in hub losses (to insect farm)', f'{q} in losses', hub_in - tot, 'hub inflow - deliveries')
    for k, sh in (('res', res_sh), ('com', 1 - res_sh)): X(f'{k}_use_{tag}', k, 'outflow', s_, f'{q} eaten or discarded', f'{q} eaten or wasted', tot * sh, 'equals delivery')

r1, r2, r3 = exp_p / imp_p, prod_p / S_p, prod_k / S_k
D.kpi('F1', 'Protein trade balance: protein exported / protein imported (city account incl. sea lease)', round(r1, 2), '>= 1.10', '-', r1 >= 1.10, 'Net-positive headline; both trade flows are in the graph')
D.kpi('F2', 'City protein production / protein supplied to residents', round(r2, 2), '>= 1.0', '-', r2 >= 1.0, f'{prod_p:,.0f} t produced vs {S_p:,.0f} t supplied')
D.kpi('F3', 'City food-energy production / food energy supplied to residents', round(r3, 2), '>= 1.0 for full net-positive', '-', 'NOT MET', f'Reported, not claimed. Parity would need about {ha_kcal:,.0f} ha more shellfish lease')
D.kpi('F4', 'Platform-only protein production / protein supplied', round((pr('vegetables', veg_local) + pr('mushrooms', mush_t) + pr('fish', fish_local)) / S_p, 3), 'report', '-', 'REPORTED', 'Farms on the 6.3 ha alone cannot feed 12,000 people')
D.kpi('F5', 'City-grown share of perishables (vegetables, mushrooms, seafood, seaweed) by mass', round(perish * 100, 1), '>= 50', '%', perish >= 0.5, 'Freshness and supply resilience')
D.kpi('F6', 'Food lost or wasted, as share of food entering the hub', round((H_loss + fw_res + fw_com) / H_in * 100, 1), '<= 15', '%', (H_loss + fw_res + fw_com) / H_in <= 0.15, 'All of it goes to insects or organics recovery; none to disposal')
D.kpi('F7', 'Imported animal feed', 0.0, '= 0', 't/yr', True, 'Fish are fed only on larvae and shellfish trimmings; shellfish and seaweed are unfed')
D.kpi('F8', 'Dry-food reserve at the hub', 30.0, '>= 30', 'days', True, f'{reserve:,.0f} t of staples and pulses in the hub stock')
D.kpi('F9', 'Sea lease required (shellfish + seaweed)', lease_ha + sw_ha, 'report', 'ha', 'REPORTED', f'{(lease_ha + sw_ha) / 6.3:.0f} x the platform area, outside the boundary')
D.kpi('F10', 'Electricity and water dependency', f'{Etot:,.0f} MWh; {Wtot:,.0f} m3', 'report', 'per year', 'REPORTED', f'Vertical farm alone {E["vf"]:,.0f} MWh')

sp = lambda item, req, av, unit, note, st=None: D.spatial.append(dict(item=item, required=fmt(req) if not isinstance(req, str) else req, available=fmt(av) if not isinstance(av, str) else av, unit=unit, status=st or ('PASS' if req <= av else 'FAIL'), note=note))
sp('Rooftop greenhouses', gh_m2, cb.ROOF_M2, 'm2', '28 % of roofs. The energy model uses 65 % of roofs for PV: together 93 %, leaving little for plant and access - a conflict for the integrated design.')
sp('Indoor floor: vertical farm 1,200, mushrooms 300, fish 600, insects 400, processing 1,500, hub 2,000', 6000, 0.08 * cb.GFA_COM + 4000, 'm2', 'Available = 8 % of commercial floor area + 4,000 m2 of hull service floor (assumed).')
sp('Quay for workboats and landing', 80, 250, 'm', f'{landed / 250:,.0f} t landed per working day; 250 m of working quay assumed on the leeward edge.')
sp('Sea lease (off-platform)', str(lease_ha + sw_ha), 'sea lease', 'ha', 'Needs a marine farming licence, navigation corridors and a carrying-capacity study.', 'UNTESTED')
D.see += [
 dict(aspect='Economic', finding=f'Indicative capital cost about 37 M$ (A25). The shellfish lease is the productive core: {meat_exp:,.0f} t/yr of export meat. Vertical-farm vegetables cost {E["vf"]:,.0f} MWh/yr of electricity; no price or cost model was built.', status='indicative'),
 dict(aspect='Social', finding='Diet assumes 50 g/day of shellfish meat and 20 g/day of seaweed per person, which suits some food cultures and not others; allergy and preference need alternatives. Roughly 100-150 jobs in mariculture, processing and farming (not modelled). Visible food production supports food literacy.', status='qualitative'),
 dict(aspect='Environmental', finding=f'Shellfish and seaweed are unfed and remove about {(pr("shellfish", meat_t) + pr("seaweed", sw_t)) * 0.16:,.0f} t of nitrogen per year in harvested protein, against about {S_p * 0.16:,.0f} t N/yr in the food the city eats. Risks not assessed: phytoplankton depletion (carrying capacity), biodeposits under the lines, harmful algal blooms and shellfish-toxin closures, heavy metals near a port, biosecurity.', status='partly assessed'),
 dict(aspect='Resilience', finding='A bloom or pollution event would stop both the main protein source and the export; the 30-day dry reserve, mainland imports and frozen stock cover short closures only.', status='partly assessed')]
fd = lambda c, r, n: D.findings.append(dict(check=c, result=r, note=n))
fd('Fresh-mass balance at every on-platform asset', 'pass', 'Table 4.1; crop growth is an explicit inflow, eating and respiration explicit outflows.')
fd('Protein and food-energy balance along the edible chain', 'pass', 'Hub, processing hall, farms and buildings close in t protein and Gcal (table 4.1).')
fd('Boundary balances', 'pass', 'Table 4.2 for food mass, protein and food energy.')
fd('Net-positive in protein (F1, F2)', 'pass', f'Export/import {r1:.2f}; production/supply {r2:.2f}. Depends on a {lease_ha} ha lease outside the boundary.')
fd('Net-positive in food energy (F3)', 'fail', f'City production covers {r3:.0%} of food energy. Staples, oils and pulses are imported. Not claimed.')
fd('Platform-only self-sufficiency', 'fail (by physics)', 'Reported in F4.')
fd('Yields and carrying capacity', 'untested', 'Shellfish, seaweed, greenhouse and vertical-farm yields are assumed typical values; no site water-quality, growth or carrying-capacity model.')
fd('Nutritional adequacy', 'partly tested', f'{S_k * 1e6 / P / 365:,.0f} kcal and {S_p * 1e6 / P / 365:.0f} g protein per person per day supplied; micronutrients not assessed.')
fd('Spatial fit on the platform', 'pass', 'Table 4.3; roof conflict with PV noted.')
fd('Azure Digital Twins import', 'not performed', 'Structure checked locally only.')
D.unresolved('U1', 'lease', 'inflow', 'food', 'Phytoplankton and nutrients filtered from the bay by shellfish', 't/year', 'Asset is outside the boundary; no ecological model.')
D.unresolved('U2', 'gh', 'inflow', 'nutrients', 'Fertiliser nutrients (N, P, K) for hydroponics', 't/year', 'Not separated from the crop-growth inflow; intended source is nutrients recovered from wastewater.')
D.unresolved('U3', 'imp', 'inflow', 'land', 'Farmland behind imported food', 'ha', 'Outside the boundary; not estimated.')
D.unresolved('U4', 'lease', 'outflow', 'energy', 'Workboat energy for the lease', 'MWh/year', 'Not estimated.')
D.limits += ['A flow record holds one quantity, so protein and food energy are carried as two extra systems with their own flowsTo links instead of attributes of the food-mass flow.',
             'Yields per hectare, areas and evidence types are in ledger.json because the schema has no fields for them.']
D.narr['goals'] = [
 '<b>Request.</b> Design a net-positive food system for the floating city (6.3 ha, 12,000 people). No KPIs were given, so success is defined here.',
 f'<b>What is physically possible.</b> 12,000 people need about {S_k / 1000:,.1f} billion kcal and {S_p:,.0f} t of protein a year. Conventional farming would need thousands of hectares; the platform has 6.3. No arrangement of farms on the platform can feed the city. '
 'The sea around it can produce protein efficiently: unfed shellfish and seaweed need no land, feed, freshwater or fertiliser.',
 '<b>Interpretation of net-positive.</b> Resource: food, measured as protein (the nutrient the city can produce at scale) and reported in food energy as well. Boundary: the 6.3 ha platform; the city account adds a city-operated sea lease outside it. Period: one year. '
 f'Target: the city exports at least {margin:.2f} times the protein it imports, and produces at least as much protein as its residents are supplied; no imported animal feed. '
 'Food-energy parity is reported honestly as <b>not met</b>: grain, oil and pulses are imported, and closing that gap with shellfish alone would need a much larger lease (KPI F3).']
D.narr['setting'] = cb.SETTING
D.narr['design'] = [
 f'<b>Sea lease (outside the boundary).</b> {lease_ha} ha of mussel and oyster longlines with 6 ha of seaweed lines land {landed:,.0f} t of shellfish and {sw_t:,.0f} t of seaweed a year. A processing hall on the platform yields {meat_t:,.0f} t of meat: {need["shellfish"]:,.0f} t for the city, {meat_exp:,.0f} t for export.',
 f'<b>On the platform.</b> Rooftop greenhouses ({gh_t:,.0f} t) and a vertical farm ({vf_t:,.0f} t) grow {veg_local / need["vegetables"]:.0%} of vegetables; a mushroom farm uses cardboard and coffee grounds; an insect farm turns {bsf_in:,.0f} t of residues into larvae that, with shellfish trimmings, feed a small fish farm ({ras_t:.0f} t). '
 f'A food hub holds chilled stock and a 30-day dry reserve. Imports ({sum(imp.values()):,.0f} t) are staples, pulses, oils, fruit, eggs/dairy and the balance of vegetables and fish.']
D.narr['validation'] = [
 'Validation covers physical balance (fresh mass, protein and food energy at each asset and at the boundary), performance evidence (assumed typical yields; no growth or ecological model), spatial fit and socio-economic-environmental constraints. '
 f'The lease area is an output of the protein target: the code sizes it so that exported protein is at least {margin:.2f} x imported protein and rounds up to 5 ha. A food-energy target was tested and rejected because it would add about {ha_kcal:,.0f} ha of lease.']
D.narr['tradeoffs'] = [
 '<b>Trade-offs.</b> (1) Protein-positive is achieved with sea area, not platform area, and with one species group; a bloom or closure stops it. (2) Vertical farming gives fresh greens at a high electricity cost; greenhouses are cheaper in energy but take roof area that PV also wants. '
 '(3) Using kitchen waste for insects raises its value but takes feedstock from biogas, and feeding post-consumer waste to insects is restricted in some jurisdictions (only commercial kitchen and pre-consumer residues are used here). (4) The diet is an assumption; a diet with more animal products would raise imports and the lease.',
 '<b>Unresolved quantities</b> (also in ledger.json):']
D.narr['export'] = cb.EXPORT
D.extra_tables.append(('Diet and sourcing (delivered to kitchens)', ['Food group', 'g/person/day', 't/yr', 'Protein t/yr', 'Gcal/yr', 'Source'],
 [[k, str(diet[k][0]), fmt(sup[k]), f'{pr(k, sup[k]):.1f}', fmt(kc(k, sup[k])), 'city' if k in local and k not in imp else 'city + import' if k in local else 'import'] for k in diet] +
 [['total', '1400', fmt(S), f'{S_p:.1f}', fmt(S_k), '']], [22, 14, 14, 14, 14, 22]))
fig = os.path.join(HERE, 'figures'); os.makedirs(fig, exist_ok=True)
D.diagram(os.path.join(fig, 'food-diagram.png'), systems=['food']); D.figs.append((os.path.join(fig, 'food-diagram.png'), 'Figure 1. Assets and annual food flows (t/yr fresh mass).'))
D.boundary_chart(os.path.join(fig, 'food-boundary.png'), gi=1, title=f'Protein crossing the platform boundary (t protein/yr): exported {exp_p:,.0f} vs imported {imp_p:,.0f}'); D.figs.append((os.path.join(fig, 'food-boundary.png'), 'Figure 2. Protein crossing the platform boundary over the year.'))
D.write(HERE, calc, readme_extra=(
 f'Net-positive food design for the 6.3 ha, 12,000-person floating city. Net-positive is defined and met in protein: the city exports {exp_p:,.0f} t/yr of protein and imports {imp_p:,.0f} t '
 f'(ratio {r1:.2f}); it produces {r2:.2f} x the protein its residents are supplied. This depends on a {lease_ha} ha shellfish lease with 6 ha of seaweed outside the 6.3 ha boundary. '
 f'In food energy the city produces only {r3:.0%} of supply - not net-positive, and reported as such. Farms on the platform (greenhouses, vertical farm, mushrooms, insects, fish) supply {veg_local / need["vegetables"]:.0%} of vegetables. '
 f'Dependencies: {Etot:,.0f} MWh/yr electricity, {Wtot:,.0f} m3/yr water. See `design-report.pdf`.'))
