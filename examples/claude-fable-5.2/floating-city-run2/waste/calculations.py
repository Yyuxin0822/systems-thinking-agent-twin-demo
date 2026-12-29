"""Net-positive WASTE system for a 6.3 ha / 12,000-person floating city.
Run: python3 calculations.py  -> graph.json, ledger.json, calculations.md, design-report.pdf, figures/
Waste in tonnes wet mass per year (stocks t). Electricity and heat (MWh/yr) are supporting flows to/from the city microgrid.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from emm_lib import Design, fmt
import city_basis as cb

D = Design('fc2s', 'Floating city - net-positive waste system', {'waste': ('t/year', 't', 1.0)}, other_units={'energy': ('MWh/year', 'MWh', 1.0)},
           space=cb.SPACE, period=cb.PERIOD, model_path=os.path.join(HERE, 'model.json'))
A = D.assume; calc = []; P = cb.POP
A('A1', 'Platform area (given)', cb.AREA_M2, 'm2', 'prompt'); A('A2', 'Population (given)', P, 'people', 'prompt')
A('A3', 'Setting: sheltered subtropical bay near a mainland port with recyclers reachable by barge', None, '', 'assumed - no site given')
gen = A('A4', 'Municipal solid waste after prevention (reuse systems, bulk refill, deposit packaging)', 0.80, 'kg/person/day', 'design target; typical dense-city values are 1.0-1.5')
comp_ = dict(organics=0.40, paper=0.15, plastics=0.10, glass=0.06, metals=0.04, textiles=0.04, weee=0.03, sanitary=0.06, other=0.12)
A('A5', 'Composition: food/organics 40, paper 15, plastics 10, glass 6, metals 4, textiles 4, e-waste+hazardous 3, sanitary 6, other 12 %', None, '% wet mass', 'assumed typical high-organic urban mix')
cap = dict(organics=0.85, paper=0.85, plastics=0.75, glass=0.90, metals=0.90, textiles=0.80, weee=0.95)
A('A6', 'Source-separation capture: organics 85, paper 85, plastics 75, glass 90, metals 90, textiles 80, e-waste/hazardous 95 %', None, '%', 'assumed; high because of inlet-per-fraction vacuum collection and pay-as-you-throw')
res_sh = A('A7', 'Residential share of municipal waste', 0.80, 'fraction', 'assumed')
bulky = A('A8', 'Bulky items and renovation debris', 0.10 * P * 365 / 1000, 't/yr', 'assumed 0.1 kg/person/day')
green = A('A9', 'Green waste from planted decks and green roofs', 150.0, 't/yr', 'assumed about 12 kg/m2/yr on 12,000 m2 of planting')
cake = A('A10', 'Dewatered sewage sludge cake at 20 % dry solids', 1314.0, 't/yr', 'assumed 60 g dry solids/person/day; from the wastewater plant')
debris = A('A11', 'Marine litter recovered by city skimmer boats and a litter boom', 100.0, 't/yr', 'assumption with high uncertainty; no litter survey for the bay')
mrf_rec = A('A12', 'Sorting plant recovery of dry recyclables to bales', 0.88, 'fraction', 'assumed'); deb_rec = A('A13', 'Recyclable share of marine litter', 0.40, 'fraction', 'assumed')
A('A14', 'Depot routing: textiles 50 % reuse / 40 % recycle / 10 % residual; bulky 30 % reuse / 55 % recycle / 15 % residual; e-waste 70 % to recyclers, 30 % hazardous', None, '', 'assumed')
by = dict(food=130.0, cake=70.0, green=80.0)
A('A15', 'Biogas yield: food waste 130, sludge cake 70, soft green waste 80 m3 per wet tonne; 1.15 kg/m3; 6.0 kWh/m3', None, '', 'assumed typical')
A('A16', 'Biogas engine: 38 % electricity, 45 % useful heat', None, '', 'assumed')
dig_cake = A('A17', 'Digestate dewatering: cake share by mass', 0.30, 'fraction', 'assumed'); comp_y = A('A18', 'Compost yield from composter input', 0.55, 'fraction', 'assumed')
slag = A('A19', 'Thermal treatment: vitrified slag/char share of input', 0.12, 'fraction', 'assumed'); apc = A('A20', 'Thermal treatment: fly ash and gas-cleaning residue share', 0.03, 'fraction', 'assumed')
A('A21', 'Thermal treatment: fuel energy 2.5 MWh/t, 15 % net electricity', None, '', 'assumed small modular gasifier')
A('A22', 'Electricity use: vacuum collection 60, sorting 30, depot 40 kWh/t; digester parasitic 10 % of engine electricity', None, 'kWh/t', 'assumed')
A('A23', 'Indicative capital cost (vacuum network 15, plants and depot 17)', 32.0, 'M$', 'order-of-magnitude assumption')

msw = gen * P * 365 / 1000
m = {k: v * msw for k, v in comp_.items()}
org = m['organics'] * cap['organics']
dry = {k: m[k] * cap[k] for k in ('paper', 'plastics', 'metals')}; dry_t = sum(dry.values())
dep = {k: m[k] * cap[k] for k in ('glass', 'textiles', 'weee')}
resid = msw - org - dry_t - sum(dep.values())
# depot
tex_reuse, tex_rcy, tex_res = 0.5 * dep['textiles'], 0.4 * dep['textiles'], 0.1 * dep['textiles']
bk_reuse, bk_rcy, bk_res = 0.30 * bulky, 0.55 * bulky, 0.15 * bulky
weee_rcy, hazard = 0.7 * dep['weee'], 0.3 * dep['weee']
d_depot = 10.0
reuse_out = tex_reuse + bk_reuse - d_depot
depot_rcy = dep['glass'] + tex_rcy + weee_rcy + bk_rcy; depot_res = tex_res + bk_res
# sorting plant
bales = dry_t * mrf_rec + debris * deb_rec; rejects = dry_t * (1 - mrf_rec) + debris * (1 - deb_rec)
# digestion
g_soft = green / 2; g_wood = green / 2
ad_in = org + cake + g_soft
gas_m3 = org * by['food'] + cake * by['cake'] + g_soft * by['green']; gas_t = gas_m3 * 1.15 / 1000; gas_mwh = gas_m3 * 6.0 / 1000
el_chp, heat_chp = 0.38 * gas_mwh, 0.45 * gas_mwh
digestate = ad_in - gas_t; dcake = dig_cake * digestate; liquor = digestate - dcake
comp_in = dcake + g_wood; compost = comp_y * comp_in; comp_loss = comp_in - compost
comp_deck = 150.0; comp_farm = compost - comp_deck
# thermal
th_in = resid + rejects + depot_res; th_slag = slag * th_in; th_apc = apc * th_in; th_gas = th_in - th_slag - th_apc
el_th = th_in * 2.5 * 0.15
total = msw + bulky + green + cake + debris
disposal = th_apc + hazard
material = ad_in + g_wood + bales + depot_rcy + tex_reuse + bk_reuse
e_use = dict(pneu=(org + dry_t + resid) * 0.060, mrf=(dry_t + debris) * 0.030, depot=(sum(dep.values()) + bulky) * 0.040, ad=0.10 * el_chp)
e_net = el_chp + el_th - sum(e_use.values())
plast_th = m['plastics'] * (1 - cap['plastics']) + dry['plastics'] * (1 - mrf_rec) + debris * (1 - deb_rec) * 0.7
breakeven = (th_apc - apc * debris * (1 - deb_rec) + hazard) / (1 - apc * (1 - deb_rec))
calc += ['## Generation', '',
 f'- Municipal waste = {gen} kg x {P:,} x 365 = {msw:,.0f} t/yr: ' + ', '.join(f'{k} {v:,.0f}' for k, v in m.items()),
 f'- Other arisings: bulky/renovation {bulky:,.0f}; green waste {green:,.0f}; sludge cake {cake:,.0f}; marine litter {debris:,.0f}. **Total handled {total:,.0f} t/yr**', '',
 '## Routing', '',
 f'- Vacuum network: organics {org:,.0f}; dry recyclables {dry_t:,.0f}; residual bin {resid:,.0f}',
 f'- Depot: glass {dep["glass"]:,.0f}; textiles {dep["textiles"]:,.0f}; e-waste/hazardous {dep["weee"]:,.0f}; bulky {bulky:,.0f} -> reuse {tex_reuse + bk_reuse:,.0f} (of which {d_depot:.0f} added to depot stock), recycling {depot_rcy:,.0f}, hazardous {hazard:,.0f}, residual {depot_res:,.0f}',
 f'- Sorting plant: bales {bales:,.0f}; rejects {rejects:,.0f}',
 f'- Digesters: input {ad_in:,.0f}; biogas {gas_m3:,.0f} m3 = {gas_t:,.0f} t = {gas_mwh:,.0f} MWh; digestate {digestate:,.0f} -> cake {dcake:,.0f} + liquor {liquor:,.0f}',
 f'- Composter: input {comp_in:,.0f}; compost {compost:,.0f}; mass lost as CO2 and vapour {comp_loss:,.0f}',
 f'- Thermal treatment: input {th_in:,.0f} ({th_in / 365:.1f} t/day); slag {th_slag:,.0f}; gas-cleaning residue {th_apc:,.0f}; flue gas (waste-derived mass) {th_gas:,.0f}', '',
 '## Results', '',
 f'- Disposal = gas-cleaning residue {th_apc:,.1f} + hazardous {hazard:,.1f} = {disposal:,.1f} t/yr = {disposal / total:.2%} of waste handled',
 f'- **Net-positive: marine litter removed {debris:,.0f} - disposal {disposal:,.1f} = {debris - disposal:+,.1f} t/yr** (break-even litter recovery {breakeven:,.0f} t/yr)',
 f'- Material and biological recovery {material:,.0f} t = {material / total:.1%}; thermal treatment {th_in / total:.1%}',
 f'- Electricity: biogas engine {el_chp:,.0f} + thermal {el_th:,.0f} - own use {sum(e_use.values()):,.0f} = net {e_net:,.0f} MWh/yr; engine heat {heat_chp:,.0f} MWh/yr',
 f'- Fossil CO2 from thermal treatment: about {plast_th:,.0f} t plastics x 2.7 = {plast_th * 2.7:,.0f} tCO2/yr', '']

T = D.twin; W = 'waste'
T('platform', 'process', 'Floating city platform (6.3 ha)', 'City platform', W, site=True, desc='The site. Container only.')
T('res', 'input', 'Residential buildings (households)', 'Residential buildings', W, pos=(0, 0), desc='Homes of 12,000 people; waste inlets for organics, dry recyclables and residual on every floor.')
T('com', 'input', 'Commercial and civic buildings', 'Commercial & civic bldgs', W, pos=(0, 1.3), desc='Shops, restaurants, offices, schools; same three inlets plus depot service.')
T('decks', 'input', 'Planted decks and green roofs', 'Planted decks & green roofs', W, pos=(0, 4.0), desc='Green infrastructure: 12,000 m2 of planting; source of green waste and user of compost.')
T('dew', 'input', 'Wastewater plant sludge dewatering press (water model)', 'Sludge dewatering press', W, pos=(0, 5.2), terminal=True, desc='Dependency: supplies sludge cake. Designed in the water model.')
T('skim', 'input', 'Marine litter skimmer boats and litter boom', 'Litter skimmer boats & boom', W, onsite=False, pos=(0, -1.3), desc='Two electric skimmer boats and a boom on the windward side collecting floating litter from the bay; they land it at the platform.')
T('pneu', 'process', 'Vacuum waste collection network and terminal', 'Vacuum collection terminal', W, pos=(1.2, 0.3), desc='Underdeck pipe network with three fractions and a collection terminal with cyclones and containers.')
T('depot', 'process', 'Reuse, repair and recycling depot', 'Reuse & recycling depot', W, pos=(1.2, 2.0), desc='Staffed drop-off, repair cafe, swap shop and stores for glass, textiles, e-waste, hazardous items and bulky goods.')
T('mrf', 'process', 'Dry recyclables sorting plant', 'Sorting plant', W, pos=(2.4, -1.0), desc='Compact optical/magnetic sorting line and baler for paper, plastics, metals and recovered marine litter.')
T('ad', 'process', 'Anaerobic digesters with digestate press (2 x 200 m3)', 'Anaerobic digesters', W, pos=(2.4, 4.6), desc='Wet digestion of food waste, sludge cake and soft green waste; screw press splits digestate into cake and liquor.')
T('chp', 'process', 'Biogas engine (combined heat and power)', 'Biogas engine', W, pos=(3.6, 5.4), desc='Gas engine that burns biogas for electricity and heat.')
T('compo', 'process', 'In-vessel composter', 'In-vessel composter', W, pos=(3.6, 3.6), desc='Enclosed rotating-drum composter and maturation bays with biofilter for digestate cake and woody green waste.')
T('therm', 'process', 'Residual waste gasifier with energy recovery', 'Residual waste gasifier', W, pos=(2.4, 1.6), desc='Small modular gasification unit with slag vitrification, gas cleaning and steam turbine for non-recyclable residue.')
T('rcy', 'output', 'Mainland recyclers and reprocessors (by barge)', 'Mainland recyclers', W, onsite=False, pos=(4.8, -1.0), desc='Paper mills, plastics and metal reprocessors, glass works, e-waste dismantlers and aggregate users on the mainland.')
T('farm', 'output', 'Mainland farms and landscapers', 'Mainland farms', W, onsite=False, pos=(4.8, 3.6), desc='Users of surplus compost.')
T('haz', 'output', 'Mainland licensed hazardous-waste facility', 'Hazardous waste facility', W, onsite=False, pos=(4.8, 2.4), desc='Landfill cell and treatment for gas-cleaning residue and hazardous household waste. The only disposal route.')
T('bwp', 'output', 'Blackwater bioreactor (water model)', 'Blackwater bioreactor', W, pos=(2.4, 6.0), terminal=True, desc='Dependency: receives digestate liquor for treatment and nutrient recovery.')
T('esub', 'process', 'City microgrid substation (energy model)', 'Microgrid substation', 'energy', pos=(3.6, 6.6), terminal=True, desc='Dependency: takes electricity from the biogas engine and gasifier and supplies the waste plants.')

D.stock('ad_contents', 'ad', 'Substrate held in digesters', 'Digester contents', 250.0, 250.0, capacity='400 m3', basis=f'Steady state; {250 / (ad_in / 365):.0f} days retention of the wet feed (dilution water not included)')
D.stock('compost_batch', 'compo', 'Material in composter and maturation bays', 'Compost in process', 120.0, 120.0, capacity='160 t', basis='About 8 weeks of input')
D.stock('depot_goods', 'depot', 'Goods held for repair and resale', 'Depot goods inventory', 40.0, 40.0 + d_depot, capacity='80 t', basis='Assumed inventory build-up of 10 t in the year')

F = D.flow
for k, sh, nm in (('res', res_sh, 'residential'), ('com', 1 - res_sh, 'commercial')):
    F(f'{k}_pneu_org', k, 'pneu', W, f'Source-separated food and organic waste ({nm})', 'Organics', org * sh, 'A4, A5, A6, A7')
    F(f'{k}_pneu_dry', k, 'pneu', W, f'Dry recyclables: paper, plastics, metals ({nm})', 'Dry recyclables', dry_t * sh, 'A4, A5, A6, A7')
    F(f'{k}_pneu_res', k, 'pneu', W, f'Residual waste incl. sanitary and missorted items ({nm})', 'Residual waste', resid * sh, 'municipal waste - separated fractions')
    F(f'{k}_depot_glass', k, 'depot', W, f'Glass ({nm})', 'Glass', dep['glass'] * sh, 'A5, A6')
    F(f'{k}_depot_tex', k, 'depot', W, f'Textiles ({nm})', 'Textiles', dep['textiles'] * sh, 'A5, A6')
    F(f'{k}_depot_weee', k, 'depot', W, f'E-waste and hazardous household items ({nm})', 'E-waste & hazardous', dep['weee'] * sh, 'A5, A6')
    bs = 0.7 if k == 'res' else 0.3
    F(f'{k}_depot_bulky', k, 'depot', W, f'Bulky items and renovation debris ({nm})', 'Bulky & renovation', bulky * bs, 'A8', 'assumption')
F('decks_ad', 'decks', 'ad', W, 'Soft green waste to digesters', 'Soft green waste', g_soft, 'A9, half'); F('decks_compo', 'decks', 'compo', W, 'Woody green waste to composter', 'Woody green waste', g_wood, 'A9, half')
F('dew_ad', 'dew', 'ad', W, 'Sewage sludge cake to digesters', 'Sludge cake', cake, 'A10', 'assumption')
F('skim_mrf', 'skim', 'mrf', W, 'Marine litter landed for sorting', 'Marine litter', debris, 'A11', 'assumption')
F('pneu_ad', 'pneu', 'ad', W, 'Organics to digesters', 'Organics', org, 'sum of inlets'); F('pneu_mrf', 'pneu', 'mrf', W, 'Dry recyclables to sorting', 'Dry recyclables', dry_t, 'sum of inlets')
F('pneu_therm', 'pneu', 'therm', W, 'Residual waste to gasifier', 'Residual waste', resid, 'sum of inlets')
F('mrf_rcy', 'mrf', 'rcy', W, 'Sorted bales of paper, plastics and metals', 'Recyclable bales', bales, 'A12, A13'); F('mrf_therm', 'mrf', 'therm', W, 'Sorting rejects', 'Sorting rejects', rejects, '1 - A12, 1 - A13')
F('depot_res', 'depot', 'res', W, 'Repaired and resold goods returned to households', 'Reused goods', reuse_out, 'A14 less inventory build-up')
F('depot_rcy', 'depot', 'rcy', W, 'Glass, textiles, e-waste and bulky materials for recycling', 'Depot recyclables', depot_rcy, 'A14')
F('depot_haz', 'depot', 'haz', W, 'Hazardous household waste for licensed disposal', 'Hazardous waste', hazard, 'A14')
F('depot_therm', 'depot', 'therm', W, 'Non-recyclable depot residue', 'Depot residue', depot_res, 'A14')
F('ad_chp', 'ad', 'chp', W, 'Biogas (mass)', 'Biogas', gas_t, 'A15'); F('ad_compo', 'ad', 'compo', W, 'Dewatered digestate cake', 'Digestate cake', dcake, 'A17')
F('ad_bwp', 'ad', 'bwp', W, 'Digestate liquor to wastewater treatment', 'Digestate liquor', liquor, '1 - A17')
F('compo_decks', 'compo', 'decks', W, 'Compost used on platform planting', 'Compost to planting', comp_deck, 'design choice: equals green-waste offtake')
F('compo_farm', 'compo', 'farm', W, 'Surplus compost shipped to mainland', 'Compost export', comp_farm, 'compost - platform use')
F('therm_rcy', 'therm', 'rcy', W, 'Vitrified slag for aggregate use', 'Slag aggregate', th_slag, 'A19'); F('therm_haz', 'therm', 'haz', W, 'Fly ash and gas-cleaning residue', 'Gas-cleaning residue', th_apc, 'A20')
F('chp_esub_e', 'chp', 'esub', 'energy', 'Electricity from biogas engine', 'Biogas electricity', el_chp, 'A16'); F('chp_ad_e', 'chp', 'ad', 'energy', 'Engine heat for digester heating', 'Digester heat', 0.3 * heat_chp, '30 % of useful heat', 'assumption')
F('therm_esub_e', 'therm', 'esub', 'energy', 'Electricity from gasifier steam turbine', 'Gasifier electricity', el_th, 'A21')
for k, nm in (('pneu', 'vacuum collection'), ('mrf', 'sorting plant'), ('depot', 'depot'), ('ad', 'digesters')):
    F(f'esub_{k}_e', 'esub', k, 'energy', f'Electricity to {nm}', 'Electricity', e_use[k], 'A22', 'assumption')
X = D.exch
r_out = (org + dry_t + resid + sum(dep.values())) * res_sh + 0.7 * bulky; c_out = (org + dry_t + resid + sum(dep.values())) * (1 - res_sh) + 0.3 * bulky
X('res_gen', 'res', 'inflow', W, 'Food, packaging and goods discarded as waste in homes', 'Discards becoming waste', r_out - reuse_out, 'waste leaving homes - reused goods returned; goods and food enter through other systems')
X('com_gen', 'com', 'inflow', W, 'Food, packaging and goods discarded in commercial buildings', 'Discards becoming waste', c_out, 'waste leaving commercial buildings')
X('compo_loss', 'compo', 'outflow', W, 'CO2 and water vapour released in composting', 'Composting mass loss', comp_loss, '1 - A18')
X('chp_gas', 'chp', 'outflow', W, 'Biogas mass burned to CO2 and water vapour (excl. combustion air)', 'Engine exhaust (biogas mass)', gas_t, 'equals biogas mass')
X('therm_gas', 'therm', 'outflow', W, 'Waste mass converted to cleaned flue gas (excl. air)', 'Flue gas (waste mass)', th_gas, 'input - slag - residue')

D.kpi('S1', 'Waste sent to disposal (hazardous landfill) as share of all waste handled', round(disposal / total * 100, 2), '<= 2', '%', disposal / total <= 0.02, 'Nothing goes to ordinary landfill or the sea')
D.kpi('S2', 'Net waste removed from the environment: marine litter recovered - waste disposed', round(debris - disposal, 1), '> 0', 't/yr', debris - disposal > 0, f'Net-positive headline; rests on the assumed {debris:.0f} t/yr of litter (break-even {breakeven:.0f} t/yr)')
D.kpi('S3', 'Material and biological recovery (reuse, recycling, digestion, composting)', round(material / total * 100, 1), '>= 70', '%', material / total >= 0.70, 'Input-based rate')
D.kpi('S4', 'Thermal treatment share of waste handled', round(th_in / total * 100, 1), '<= 25', '%', th_in / total <= 0.25, 'Residual only; no separately collected recyclables are burned')
D.kpi('S5', 'Municipal waste generated per person', gen, '<= 0.80', 'kg/person/day', True, 'Design input; achieving it depends on prevention programmes')
D.kpi('S6', 'Net electricity from the waste system', round(e_net, 0), '> 0', 'MWh/yr', e_net > 0, 'Delivered to the city microgrid')
D.kpi('S7', 'Compost returned to platform planting vs green waste taken from it', round(comp_deck / green, 2), '>= 1.0', 't/t', comp_deck / green >= 1, 'Organic matter loop for green infrastructure')
D.kpi('S8', 'Fossil CO2 from thermal treatment', round(plast_th * 2.7, 0), 'report', 'tCO2/yr', 'REPORTED', 'From plastics in residual waste')

sp = lambda item, req, av, unit, note: D.spatial.append(dict(item=item, required=fmt(req), available=fmt(av), unit=unit, status='PASS' if req <= av else 'FAIL', note=note))
sp('Plant floor in podium/hull: terminal 600, sorting 800, digesters+engine 700, composter 500, gasifier 700', 3300, 4000, 'm2', '4,000 m2 of service floor assumed available; the energy and water models also place plant in the hull (integrated design must reconcile).')
sp('Depot (public, at deck level)', 1000, 1500, 'm2', 'Assumed part of the commercial ground floor.')
sp('Barge berth and container apron', 600, 1000, 'm2', f'About {(bales + depot_rcy + th_slag + comp_farm + disposal) / 52:,.0f} t/week outbound = one small barge per week.')
D.see += [
 dict(aspect='Economic', finding='Indicative capital cost about 32 M$ (A23). The vacuum network is the largest item; it removes collection vehicles from a car-free deck. Revenue from bales, compost and ' + f'{e_net:,.0f} MWh/yr of electricity not valued. No cost model built.', status='indicative'),
 dict(aspect='Social', finding='The 0.8 kg/person/day target and the capture rates depend on resident behaviour, pay-as-you-throw charging and the depot being convenient. The depot gives repair jobs and low-cost goods. A gasifier 100-200 m from homes needs community consent, continuous emission monitoring and odour control at the digesters and composter.', status='needs engagement'),
 dict(aspect='Environmental', finding=f'Disposal falls to {disposal:,.0f} t/yr and {debris:,.0f} t/yr of litter is taken out of the bay. Thermal treatment emits about {plast_th * 2.7:,.0f} t fossil CO2/yr and needs gas cleaning; air-quality dispersion was not modelled. Compost and liquor return nutrients to soils and to the wastewater plant.', status='partly assessed'),
 dict(aspect='Dependence on mainland', finding=f'{bales + depot_rcy + th_slag:,.0f} t/yr of secondary materials rely on mainland reprocessors and their markets; recycling yield after the barge is not modelled.', status='not assessed')]
fd = lambda c, r, n: D.findings.append(dict(check=c, result=r, note=n))
fd('Mass balance at every on-platform asset', 'pass', 'Inflow - outflow - stock change = 0 for 10 assets (table 4.1), wet tonnes, including the 10 t depot inventory rise.')
fd('Boundary mass balance', 'pass', 'Discards + litter + sludge cake = exports + gas losses + liquor + stock rise (table 4.2).')
fd('Disposal share and recovery rates (S1, S3, S4)', 'pass', f'{disposal / total:.2%} disposal; {material / total:.0%} material/biological recovery; {th_in / total:.0%} thermal.')
fd('Net-positive (S2)', 'pass (assumption-dependent)', f'Margin {debris - disposal:+.0f} t/yr; fails if litter recovery is below {breakeven:.0f} t/yr.')
fd('Waste composition, capture rates, yields', 'untested', 'All are assumed typical values; no waste audit or plant mass-balance data.')
fd('Combustion air and dilution water', 'not modelled', 'Flue gas and exhaust are recorded as waste-derived mass only; digester dilution water is not in the mass balance.')
fd('Air emissions and odour', 'untested', 'No dispersion model.')
fd('Spatial fit on the platform', 'pass', 'Table 4.3, against assumed available floor.')
fd('Azure Digital Twins import', 'not performed', 'Structure checked locally only.')
D.unresolved('U1', 'therm', 'inflow', 'waste', 'Combustion/gasification air drawn in', 't/year', 'Not estimated; outflow is recorded as waste-derived mass only.')
D.unresolved('U2', 'ad', 'inflow', 'water', 'Dilution water for wet digestion', 'm3/year', 'Depends on digester design; liquor flow is therefore understated.')
D.unresolved('U3', 'rcy', 'outflow', 'waste', 'Reprocessing losses at mainland recyclers', 't/year', 'Outside the boundary; no data.')
D.unresolved('U4', 'therm', 'outflow', 'energy', 'Useful heat from gasifier', 'MWh/year', 'Not estimated; no heat user was assigned in this single-system model.')
D.limits += ['Composition of a flow (for example plastics inside residual waste) cannot be attached to a flow record; fraction detail is in calculations.md and ledger.json.',
             'Capacities, yields and evidence types are in ledger.json keyed by ID because the schema has no fields for them.']
D.narr['goals'] = [
 '<b>Request.</b> Design a net-positive waste system for the floating city (6.3 ha, 12,000 people). No KPIs were given, so success is defined here.',
 '<b>Interpretation of net-positive.</b> Resource: solid waste, wet tonnes, including sewage sludge cake, green waste, bulky items and litter recovered from the surrounding water. Boundary: the 6.3 ha platform. Period: one operating year. '
 'Target: (1) no more than 2 % of all waste handled goes to disposal, none to ordinary landfill or the sea; (2) the city takes more waste out of the environment (marine litter) than it sends to disposal, so the net flow of waste to the environment is negative; '
 '(3) at least 70 % is recovered as material or biologically, and no more than 25 % is thermally treated.',
 'A waste system cannot create matter, so "positive" here means the city is a net remover of waste from the environment and a net supplier of secondary materials, compost and energy. Condition (2) depends on one uncertain assumption and is flagged as such.']
D.narr['setting'] = cb.SETTING
D.narr['design'] = [
 f'<b>Prevent and separate.</b> Reuse systems hold municipal waste to {gen} kg/person/day ({msw:,.0f} t/yr). A vacuum network with three inlets (organics, dry recyclables, residual) on every floor feeds a terminal; a staffed depot takes glass, textiles, e-waste, hazardous items and bulky goods and returns {tex_reuse + bk_reuse:,.0f} t/yr to use.',
 f'<b>Recover.</b> Organics, sludge cake and soft green waste ({ad_in:,.0f} t) are digested: {gas_mwh:,.0f} MWh of biogas runs an engine. Digestate cake and woody waste become {compost:,.0f} t of compost; {comp_deck:.0f} t goes back to the planted decks. A sorting plant bales {bales:,.0f} t of paper, plastics and metals, including the recyclable part of {debris:.0f} t of marine litter.',
 f'<b>Residual.</b> {th_in:,.0f} t/yr of non-recyclable residue goes to a small gasifier ({th_in / 365:.1f} t/day); slag is used as aggregate and {th_apc:,.0f} t of gas-cleaning residue plus {hazard:,.0f} t of hazardous items are the only waste disposed.']
D.narr['validation'] = [
 'Validation covers physical balance (wet mass conserved at each asset and at the boundary), performance evidence (assumed typical rates; no audit data), spatial fit and socio-economic-environmental constraints. '
 f'Sensitivity checked: without the gasifier, residual, rejects and depot residue ({th_in:,.0f} t, {th_in / total:.0%}) would go to mainland landfill and both S1 and S2 would fail; with it, disposal is {disposal:,.0f} t. The net-positive margin is {debris - disposal:+.0f} t/yr and reverses if litter recovery is below {breakeven:.0f} t/yr.']
D.narr['tradeoffs'] = [
 '<b>Trade-offs.</b> (1) Thermal treatment makes near-zero disposal possible but emits fossil CO2 and needs consent; better capture of plastics would shrink it. (2) Digestion before composting recovers energy but leaves a liquor that loads the wastewater plant. '
 '(3) The vacuum network costs more than bins but frees the deck. (4) Food waste is all digested here; a food system could use it at higher value (feed, insects), which would cut biogas. (5) The net-positive claim uses marine litter as the offset; without a litter survey this is the weakest number in the design.',
 '<b>Unresolved quantities</b> (also in ledger.json):']
D.narr['export'] = cb.EXPORT
D.extra_tables.append(('Annual waste budget (t/yr, wet)', ['Stream', 't/yr', 'Destination'],
 [['Municipal waste', fmt(msw), 'vacuum network and depot'], ['Organics captured', fmt(org), 'digesters'], ['Dry recyclables captured', fmt(dry_t), 'sorting plant'], ['Residual bin', fmt(resid), 'gasifier'],
  ['Sludge cake', fmt(cake), 'digesters'], ['Green waste', fmt(green), 'digesters / composter'], ['Bulky and renovation', fmt(bulky), 'depot'], ['Marine litter', fmt(debris), 'sorting plant'],
  ['Bales + depot recyclables + slag', fmt(bales + depot_rcy + th_slag), 'mainland recyclers'], ['Compost', fmt(compost), f'{comp_deck:.0f} platform, {comp_farm:,.0f} mainland'], ['Reused goods', fmt(tex_reuse + bk_reuse), 'households / depot stock'],
  ['Disposal', fmt(disposal), 'hazardous-waste facility']], [40, 20, 40]))
fig = os.path.join(HERE, 'figures'); os.makedirs(fig, exist_ok=True)
D.diagram(os.path.join(fig, 'waste-diagram.png'), systems=['waste']); D.figs.append((os.path.join(fig, 'waste-diagram.png'), 'Figure 1. Assets and annual waste flows (t/yr wet mass).'))
D.boundary_chart(os.path.join(fig, 'waste-boundary.png')); D.figs.append((os.path.join(fig, 'waste-boundary.png'), 'Figure 2. Waste mass crossing the platform boundary (including transfers to dependency assets).'))
D.write(HERE, calc, readme_extra=(
 f'Net-positive waste design for the 6.3 ha, 12,000-person floating city. {total:,.0f} t/yr handled (municipal waste, sludge cake, green waste, bulky items, marine litter). '
 f'{material / total:.0%} is reused, recycled, digested or composted; {th_in / total:.0%} is gasified; {disposal:,.0f} t/yr ({disposal / total:.1%}) is disposed. The city removes {debris:.0f} t/yr of marine litter, '
 f'{debris - disposal:.0f} t more than it disposes - the net-positive claim, which rests on an assumed litter quantity (break-even {breakeven:.0f} t/yr). Net electricity {e_net:,.0f} MWh/yr. See `design-report.pdf`.'))
