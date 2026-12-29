"""Net-positive MATERIALS system for a 6.3 ha / 12,000-person floating city.
Run: python3 calculations.py  -> graph.json, ledger.json, calculations.md, design-report.pdf, figures/
Materials in tonnes per year (stocks t). Electricity is a supporting dependency.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from emm_lib import Design, fmt
import city_basis as cb

D = Design('fc2m', 'Floating city - net-positive materials system', {'materials': ('t/year', 't', 1.0)}, other_units={'energy': ('MWh/year', 'MWh', 1.0)},
           space=cb.SPACE, period=cb.PERIOD, model_path=os.path.join(HERE, 'model.json'))
A = D.assume; calc = []; P = cb.POP
A('A1', 'Platform area (given)', cb.AREA_M2, 'm2', 'prompt'); A('A2', 'Population (given)', P, 'people', 'prompt')
A('A3', 'Setting: city already built; the year modelled is an operating year (maintenance, refurbishment, goods), not construction', None, '', 'assumed')
s_hull = A('A4', 'Hull and deck modules (concrete and steel pontoons), 2.6 t/m2 of platform', 2.6 * cb.AREA_M2, 't', 'assumed')
s_res = A('A5', 'Residential building fabric (mass-timber hybrid, demountable), 0.75 t/m2 floor', 0.75 * cb.GFA_RES, 't', 'assumed lightweight construction')
s_com = A('A6', 'Commercial and civic building fabric, 0.9 t/m2 floor', 0.9 * cb.GFA_COM, 't', 'assumed')
s_inf = A('A7', 'Utility plant, networks and public-realm fit-out', 20000.0, 't', 'assumed'); s_good = A('A8', 'Durable goods in use (furniture, appliances, equipment), 1.5 t/person', 1.5 * P, 't', 'assumed')
r_bld = A('A9', 'Annual replacement rate of building fabric', 0.009, '1/yr', 'assumed; fit-out and services cycles in long-life structure'); r_hull = A('A10', 'Annual replacement rate of hull and deck', 0.002, '1/yr', 'assumed; marine maintenance')
r_inf = A('A11', 'Annual replacement rate of plant and fit-out', 0.02, '1/yr', 'assumed')
dn = A('A12', 'Durable goods purchased and discarded', 0.120 * P, 't/yr', 'assumed 120 kg/person/yr'); pk = A('A13', 'Packaging and short-lived goods (paper, plastics, glass, metals)', 1226.0, 't/yr', 'assumed; consistent with a 0.8 kg/person/day municipal waste target')
reuse_c = A('A14', 'Construction inputs met by direct reuse from the material bank', 0.42, 'fraction', 'design target enabled by demountable construction and passports')
reman_c = A('A15', 'Removed construction components sent to remanufacture', 0.127, 'fraction', 'design target'); reman_y = A('A16', 'Remanufacturing yield', 0.95, 'fraction', 'assumed')
bio_c = A('A17', 'Construction inputs that are bio-based renewable (certified timber, bamboo, cork)', 0.14, 'fraction', 'design choice'); vir_c = A('A18', 'Construction inputs that are virgin non-renewable (sealants, coatings, specialist parts)', 0.076, 'fraction', 'assumed irreducible share')
A('A19', 'Durable goods supply: 30 % repaired/reused on platform, 21 % refurbished imports, 24 % recycled-content, 10 % bio-based, 15 % virgin non-renewable', None, '', 'design target')
A('A20', 'Packaging supply: 70 % recycled content, 20 % bio-based, 10 % virgin non-renewable', None, '', 'design target')
res_bank = A('A21', 'Residual share of deconstruction arisings', 0.03, 'fraction', 'assumed'); A('A22', 'Durable discards: 30 % repaired, 62.5 % exported for recycling, 7.5 % residual; packaging: 90 % recycled, 10 % residual', None, '', 'assumed')
acc = A('A23', 'Mineral accretion on electrified steel mesh (calcium carbonate / magnesium hydroxide from seawater)', 20.0, 'kg/m2/yr', 'assumed from reported 1-2 cm/yr growth; high uncertainty, no site trial')
mesh = A('A24', 'Electrified mesh area under the hull and on breakwater frames', 35000.0, 'm2', 'design choice; 56 % of hull underside'); kwh_acc = A('A25', 'Electricity per kg of accreted mineral', 1.75, 'kWh/kg', 'assumed from reported 1-2 kWh/kg')
harv = A('A26', 'Accreted mineral harvested as panels and aggregate for maintenance', 200.0, 't/yr', 'design choice; the rest stays as growing reef and hull armour')
d_bank = A('A27', 'Material-bank inventory growth in the year', 100.0, 't', 'assumed')
A('A28', 'Electricity: remanufacturing hub 300, material bank 100, sorting 30 kWh/t', None, 'MWh/yr', 'assumed'); A('A29', 'Indicative capital cost (material bank, hub, dock, mesh arrays, passport platform)', 14.0, 'M$', 'order-of-magnitude assumption')

C = {'resfab': s_res * r_bld, 'comfab': s_com * r_bld, 'hull': s_hull * r_hull, 'infra': s_inf * r_inf}; Ct = sum(C.values())
bank_reuse = reuse_c * Ct; bank_hub = reman_c * Ct; bank_res = res_bank * Ct; bank_rcy = Ct - bank_reuse - bank_hub - bank_res - d_bank
reman_out = reman_y * bank_hub; hub_repair = 0.30 * dn; hub_rcy = 0.625 * dn; hub_res = 0.075 * dn + (bank_hub - reman_out)
accreted = acc * mesh / 1000
c_bio = bio_c * Ct; c_vir = vir_c * Ct; c_sec = Ct - bank_reuse - reman_out - harv - c_bio - c_vir
d_reman, d_sec, d_bio, d_vir = 0.21 * dn, 0.24 * dn, 0.10 * dn, 0.15 * dn
p_sec, p_bio, p_vir = 0.70 * pk, 0.20 * pk, 0.10 * pk
y_sec, y_reman, y_bio, y_vir = c_sec + d_sec + p_sec, d_reman, c_bio + d_bio + p_bio, c_vir + d_vir + p_vir
inputs = Ct + dn + pk; mrf_rcy = 0.9 * pk; mrf_res = 0.1 * pk
residual = bank_res + hub_res + mrf_res; exports = bank_rcy + hub_rcy + mrf_rcy
E = dict(bio=accreted * kwh_acc, hub=300.0, bank=100.0, mrf=pk * 0.03); Etot = sum(E.values())
calc += ['## Stocks', '', f'- Hull {s_hull:,.0f} t; residential fabric {s_res:,.0f} t; commercial fabric {s_com:,.0f} t; plant and fit-out {s_inf:,.0f} t; goods in use {s_good:,.0f} t; total {s_hull + s_res + s_com + s_inf + s_good:,.0f} t ({(s_hull + s_res + s_com + s_inf + s_good) / P:.0f} t/person)', '',
 '## Annual material demand', '', '- Construction-type replacement: ' + ', '.join(f'{k} {v:,.0f}' for k, v in C.items()) + f' = {Ct:,.0f} t', f'- Durable goods {dn:,.0f} t; packaging and short-lived goods {pk:,.0f} t; **total inputs to use {inputs:,.0f} t/yr = {inputs / P * 1000:.0f} kg/person**', '',
 '## Supply by origin', '',
 f'- Construction: reuse from bank {bank_reuse:,.0f}; remanufactured {reman_out:,.0f}; accreted mineral {harv:,.0f}; recycled-content imports {c_sec:,.0f}; bio-based {c_bio:,.0f}; virgin non-renewable {c_vir:,.0f}',
 f'- Durables: repaired on platform {hub_repair:,.0f}; refurbished imports {d_reman:,.0f}; recycled-content {d_sec:,.0f}; bio-based {d_bio:,.0f}; virgin {d_vir:,.0f}', f'- Packaging: recycled-content {p_sec:,.0f}; bio-based {p_bio:,.0f}; virgin {p_vir:,.0f}',
 f'- **Virgin non-renewable input = {y_vir:,.0f} t = {y_vir / inputs:.1%} of inputs**', '', '## End of use', '',
 f'- Material bank: in {Ct:,.0f}; reuse {bank_reuse:,.0f}; to remanufacture {bank_hub:,.0f}; recycling export {bank_rcy:,.0f}; residual {bank_res:,.0f}; inventory +{d_bank:,.0f}',
 f'- Hub: repaired {hub_repair:,.0f}; remanufactured {reman_out:,.0f}; recycling export {hub_rcy:,.0f}; residual {hub_res:,.0f}. Sorting plant: recycled {mrf_rcy:,.0f}; residual {mrf_res:,.0f}',
 f'- Residual to thermal treatment {residual:,.0f} t = {residual / inputs:.1%}; secondary materials exported {exports:,.0f} t', '', '## Material created', '',
 f'- Mineral accretion = {mesh:,.0f} m2 x {acc} kg/m2/yr = {accreted:,.0f} t/yr; harvested {harv:,.0f}; stock growth {accreted - harv:,.0f}; electricity {E["bio"]:,.0f} MWh',
 f'- **Net-positive ratio = material created from seawater {accreted:,.0f} / virgin non-renewable input {y_vir:,.0f} = {accreted / y_vir:.2f}** (break-even accretion rate {y_vir / mesh * 1000:.1f} kg/m2/yr)', '']

T = D.twin; W = 'materials'
T('platform', 'process', 'Floating city platform (6.3 ha)', 'City platform', W, site=True, desc='The site. Container only.')
T('yard', 'input', 'Mainland materials consolidation yard (by barge)', 'Mainland materials yard', W, onsite=False, pos=(0, 1.2), desc='Suppliers of recycled-content, refurbished, bio-based and virgin materials and goods, consolidated for one barge run.')
T('bio', 'input', 'Mineral-accretion mesh arrays under hull and on breakwater', 'Mineral-accretion arrays', W, pos=(0, 3), desc='35,000 m2 of low-voltage electrified steel mesh that grows limestone-like mineral from seawater; also reef habitat and hull armour. Green/blue infrastructure.')
T('dock', 'process', 'Materials logistics dock and consolidation centre', 'Materials dock', W, pos=(1.2, 1.8), desc='Receives barges, holds materials and goods, issues them to maintenance crews and shops.')
T('reg', 'process', 'Material passport registry (digital platform)', 'Material passport registry', W, pos=(1.2, -0.4), desc='Digital asset: database of every component in the stock (composition, fixings, condition, location); schedules recovery and matches bank stock to demand. No material flows.')
T('resfab', 'process', 'Residential building fabric (demountable, 360,000 m2)', 'Residential building fabric', W, pos=(2.4, 0), desc='Structure, envelope, interiors and services of homes; bolted, layered, passport-tagged.')
T('comfab', 'process', 'Commercial and civic building fabric (96,000 m2)', 'Commercial building fabric', W, pos=(2.4, 1.1), desc='Structure, envelope, interiors and services of non-residential buildings.')
T('hull', 'process', 'Hull and deck modules', 'Hull & deck modules', W, pos=(2.4, 2.2), desc='Floating concrete and steel pontoons, deck plates, moorings.')
T('infra', 'process', 'Utility plant, networks and public-realm fit-out', 'Plant, networks & fit-out', W, pos=(2.4, 3.3), desc='Pipes, cables, plant, paving, street furniture.')
T('goods', 'output', 'Goods in use in homes and businesses', 'Goods in use', W, pos=(2.4, 4.6), desc='Furniture, appliances, equipment (stock) and packaged short-lived goods passing through.')
T('bank', 'process', 'Deconstruction yard and material bank', 'Material bank', W, pos=(3.6, 1.4), desc='Receives removed components, tests and stores them for reuse; sends the rest to remanufacture or recycling.')
T('hub', 'process', 'Repair and remanufacturing hub', 'Repair & reman hub', W, pos=(3.6, 3.6), desc='Workshops that repair goods and remanufacture building components.')
T('mrf', 'process', 'Dry recyclables sorting plant', 'Sorting plant', W, pos=(3.6, 5.2), desc='Sorts and bales packaging and short-lived goods.')
T('rcy', 'output', 'Mainland recyclers and reprocessors (by barge)', 'Mainland recyclers', W, onsite=False, pos=(4.8, 2.6), desc='Receive secondary materials the platform cannot reuse.')
T('therm', 'output', 'Residual waste gasifier (waste model)', 'Residual waste gasifier', W, pos=(4.8, 4.6), terminal=True, desc='Dependency: takes non-recoverable residue.')
T('esub', 'input', 'City microgrid substation (energy model)', 'Microgrid substation', 'energy', pos=(0, 4.6), terminal=True, desc='Dependency: electricity supply.')
for k, v, nm, dn_ in (('hull', s_hull, 'Materials in hull and deck modules', 'Hull material stock'), ('resfab', s_res, 'Materials in residential building fabric', 'Residential fabric stock'),
                      ('comfab', s_com, 'Materials in commercial building fabric', 'Commercial fabric stock'), ('infra', s_inf, 'Materials in plant, networks and fit-out', 'Plant & fit-out stock'), ('goods', s_good, 'Durable goods in use', 'Durable goods stock')):
    D.stock(f'{k}_mass', k, nm, dn_, v, v, basis='Replacement equals removal: stock held constant over the year')
D.stock('bank_inv', 'bank', 'Recovered components held in material bank', 'Material bank inventory', 600.0, 600.0 + d_bank, capacity='1,200 t', basis='A27')
D.stock('bio_mass', 'bio', 'Accreted mineral on mesh arrays', 'Accreted mineral', 1000.0, 1000.0 + accreted - harv, basis='Assumed 1,000 t at start of year; grows by accretion less harvest')
F = D.flow
F('yard_dock_sec', 'yard', 'dock', W, 'Recycled-content materials, goods and packaging', 'Recycled-content inputs', y_sec, 'remainder of demand after other origins')
F('yard_dock_reman', 'yard', 'dock', W, 'Refurbished and remanufactured goods', 'Refurbished goods', y_reman, 'A19'); F('yard_dock_bio', 'yard', 'dock', W, 'Bio-based renewable materials and goods', 'Bio-based inputs', y_bio, 'A17, A19, A20')
F('yard_dock_vir', 'yard', 'dock', W, 'Virgin non-renewable materials and goods', 'Virgin non-renewable inputs', y_vir, 'A18, A19, A20')
F('bio_dock', 'bio', 'dock', W, 'Harvested accreted-mineral panels and aggregate', 'Accreted mineral products', harv, 'A26'); F('bank_dock', 'bank', 'dock', W, 'Components issued for direct reuse', 'Reused components', bank_reuse, 'A14 x construction demand')
F('hub_dock', 'hub', 'dock', W, 'Remanufactured components', 'Remanufactured components', reman_out, 'A15 x A16')
for k, v in C.items():
    F(f'dock_{k}', 'dock', k, W, 'Maintenance and refurbishment materials installed', 'Materials installed', v, 'stock x replacement rate'); F(f'{k}_bank', k, 'bank', W, 'Components and materials removed', 'Materials removed', v, 'equals installation (constant stock)')
F('dock_goods_dur', 'dock', 'goods', W, 'New and refurbished durable goods', 'Durable goods', dn - hub_repair, 'A12 less repaired goods'); F('dock_goods_pk', 'dock', 'goods', W, 'Packaging and short-lived goods', 'Packaging & short-lived', pk, 'A13', 'assumption')
F('goods_hub', 'goods', 'hub', W, 'Discarded durable goods', 'Discarded durables', dn, 'A12 (constant stock)'); F('hub_goods', 'hub', 'goods', W, 'Repaired goods returned to use', 'Repaired goods', hub_repair, 'A22')
F('goods_mrf', 'goods', 'mrf', W, 'Used packaging and short-lived goods', 'Used packaging', pk, 'A13')
F('bank_hub', 'bank', 'hub', W, 'Components for remanufacture', 'Components to reman', bank_hub, 'A15'); F('bank_rcy', 'bank', 'rcy', W, 'Sorted materials for recycling', 'Recycling export', bank_rcy, 'arisings - reuse - reman - residual - inventory growth')
F('bank_therm', 'bank', 'therm', W, 'Non-recoverable deconstruction residue', 'Residue', bank_res, 'A21'); F('hub_rcy', 'hub', 'rcy', W, 'Goods and parts for recycling', 'Recycling export', hub_rcy, 'A22')
F('hub_therm', 'hub', 'therm', W, 'Non-recoverable workshop residue', 'Residue', hub_res, 'A22 + remanufacturing loss'); F('mrf_rcy', 'mrf', 'rcy', W, 'Baled packaging materials', 'Recyclable bales', mrf_rcy, 'A22'); F('mrf_therm', 'mrf', 'therm', W, 'Sorting residue', 'Residue', mrf_res, 'A22')
for k, nm in (('bio', 'mineral-accretion arrays'), ('hub', 'repair and remanufacturing hub'), ('bank', 'material bank'), ('mrf', 'sorting plant')): F(f'esub_{k}_e', 'esub', k, 'energy', f'Electricity to {nm}', 'Electricity', E[k], 'A25 / A28', 'assumption')
D.exch('bio_sea', 'bio', 'inflow', W, 'Dissolved calcium, magnesium and carbonate deposited from seawater', 'Minerals from seawater', accreted, 'A23 x A24', 'assumption')

circ = (bank_reuse + reman_out + hub_repair) / inputs
D.kpi('M1', 'Virgin non-renewable share of material inputs', round(y_vir / inputs * 100, 1), '<= 10', '%', y_vir / inputs <= 0.10, 'Inputs = construction replacement + durables + packaging')
D.kpi('M2', 'Material created from seawater / virgin non-renewable material consumed', round(accreted / y_vir, 2), '>= 1.0', '-', accreted / y_vir >= 1.0, f'Net-positive headline; rests on assumed accretion rate (break-even {y_vir / mesh * 1000:.1f} kg/m2/yr)')
D.kpi('M3', 'Residual sent to thermal treatment as share of inputs', round(residual / inputs * 100, 1), '<= 6', '%', residual / inputs <= 0.06, 'No landfill of bulk materials')
D.kpi('M4', 'Construction inputs met by reuse + remanufacture on the platform', round((bank_reuse + reman_out) / Ct * 100, 1), '>= 50', '%', (bank_reuse + reman_out) / Ct >= 0.5, 'High-value retention')
D.kpi('M5', 'Inputs met by on-platform loops (reuse, remanufacture, repair)', round(circ * 100, 1), 'report', '%', 'REPORTED', 'Rest is imported, mostly recycled-content or bio-based')
D.kpi('M6', 'Net change in material stock on the platform', round(d_bank + accreted - harv, 0), '>= 0', 't/yr', d_bank + accreted - harv >= 0, 'In-use stocks constant; bank and accreted mineral grow')
D.kpi('M7', 'Stock covered by material passports', 100, '= 100', '% of mass', True, 'Design requirement on the registry; not a modelled result')
D.kpi('M8', 'Material inputs per person', round(inputs / P * 1000, 0), 'report', 'kg/person/yr', 'REPORTED', 'Excludes food, water, fuels')
D.kpi('M9', 'Electricity dependency', round(Etot, 0), 'report', 'MWh/yr', 'REPORTED', f'Accretion arrays {E["bio"]:,.0f} MWh')
sp = lambda item, req, av, unit, note: D.spatial.append(dict(item=item, required=fmt(req), available=fmt(av), unit=unit, status='PASS' if req <= av else 'FAIL', note=note))
sp('Electrified mesh under hull and on breakwater', mesh, cb.AREA_M2, 'm2', 'Available = hull underside; competes with intakes, moorings and inspection access.')
sp('Material bank yard and store', 1500, 2000, 'm2', f'{600 + d_bank:,.0f} t inventory at about 0.5 t/m2; hull service floor assumed.'); sp('Repair and remanufacturing hub', 1200, 1500, 'm2', 'Workshops at deck level in the commercial floor area.')
sp('Materials dock and barge berth', 800, 1000, 'm2', f'{(y_sec + y_reman + y_bio + y_vir) / 52:,.0f} t/week inbound and {exports / 52:,.0f} t/week outbound.')
D.see += [dict(aspect='Economic', finding='Indicative capital cost about 14 M$ (A29). Reuse and remanufacture replace purchases of about ' + f'{bank_reuse + reman_out + hub_repair:,.0f} t/yr; labour for careful deconstruction is the main operating cost. No cost model built.', status='indicative'),
 dict(aspect='Social', finding='Repair hub and material bank give skilled local jobs and low-cost goods. Reuse rates depend on building standards (bolted, layered, tagged construction) being enforced from the first build, and on residents accepting refurbished goods.', status='qualitative'),
 dict(aspect='Environmental', finding=f'Virgin non-renewable input is {y_vir:,.0f} t/yr. Accretion arrays use {E["bio"]:,.0f} MWh/yr, release hydrogen at the cathode and chlorine species at the anode (not assessed), and create reef habitat. Embodied carbon of inputs not modelled.', status='partly assessed'),
 dict(aspect='Dependence on mainland', finding=f'{exports:,.0f} t/yr of secondary materials and {y_sec + y_reman + y_bio:,.0f} t/yr of circular or bio-based inputs rely on mainland markets and certification.', status='not assessed')]
fd = lambda c, r, n: D.findings.append(dict(check=c, result=r, note=n))
fd('Mass balance at every on-platform asset', 'pass', 'Table 4.1, including bank inventory growth and accreted-mineral stock growth.')
fd('Boundary mass balance', 'pass', f'Imports + seawater minerals = exports + residue + stock growth of {d_bank + accreted - harv:,.0f} t (table 4.2).')
fd('Virgin input and residual limits (M1, M3)', 'pass', f'{y_vir / inputs:.1%} virgin; {residual / inputs:.1%} residual.')
fd('Net-positive (M2)', 'pass (assumption-dependent)', f'Ratio {accreted / y_vir:.2f}; fails if accretion is below {y_vir / mesh * 1000:.1f} kg/m2/yr or reuse targets are missed.')
fd('Mineral accretion rate, strength and energy', 'untested', 'Taken from reported ranges for electro-accretion; no trial, no structural test of harvested panels.')
fd('Reuse and remanufacturing rates', 'untested', 'Design targets, not observed rates; depend on demountable construction.')
fd('Construction-phase materials', 'not modelled', 'The initial build (about 560,000 t) is outside this operating-year balance.')
fd('Spatial fit on the platform', 'pass', 'Table 4.3.'); fd('Azure Digital Twins import', 'not performed', 'Structure checked locally only.')
D.unresolved('U1', 'yard', 'inflow', 'materials', 'Upstream extraction behind imported materials', 't/year', 'Outside the boundary; no life-cycle data.')
D.unresolved('U2', 'bio', 'outflow', 'materials', 'Hydrogen and chlorine species released at electrodes', 't/year', 'Not estimated.')
D.unresolved('U3', 'hull', 'outflow', 'materials', 'Corrosion and abrasion losses to the sea', 't/year', 'Not estimated; assumed inside the replacement rate.')
D.unresolved('U4', 'reg', 'inflow', 'energy', 'Electricity for the passport registry servers', 'MWh/year', 'Negligible and not estimated.')
D.limits += ['The registry is a digital asset with no material flow, so it appears only as a contained twin; its coverage KPI is in ledger.json.', 'Origin class (recycled, bio-based, virgin) is expressed as separate flow records between the same two twins; material composition cannot be attached to a record.',
             'Replacement rates and capacities are in ledger.json because the schema has no fields for them.']
D.narr['goals'] = ['<b>Request.</b> Design a net-positive materials system for the floating city (6.3 ha, 12,000 people). No KPIs were given, so success is defined here.',
 '<b>Interpretation of net-positive.</b> Resource: solid materials in buildings, hull, infrastructure, goods and packaging (food, water and fuels excluded). Boundary: the 6.3 ha platform. Period: one operating year of an already-built city. '
 'Target: (1) virgin non-renewable materials are no more than 10 % of inputs; (2) the city creates at least as much new durable material as the virgin non-renewable material it consumes; (3) no more than 6 % of inputs ends as residue; (4) the stock on the platform does not shrink. '
 'Exporting recyclables is not counted as "positive" because any recycling city does that; the test is whether primary material is regenerated faster than it is used up.',
 'The initial construction of the city is outside this balance and would dominate a whole-life account.']
D.narr['setting'] = cb.SETTING
D.narr['design'] = [f'<b>Keep the stock.</b> About {(s_hull + s_res + s_com + s_inf + s_good) / 1000:,.0f} thousand tonnes are in use. Buildings are demountable and every component has a digital passport. Each year {Ct:,.0f} t of components are replaced; removed parts go to a material bank, which returns {bank_reuse:,.0f} t for direct reuse and {bank_hub:,.0f} t for remanufacture.',
 f'<b>Goods.</b> A repair and remanufacturing hub returns {hub_repair:,.0f} t of the {dn:,.0f} t of durables discarded each year; packaging ({pk:,.0f} t) is 90 % recycled content or bio-based and 90 % recycled.',
 f'<b>Grow material.</b> {mesh:,.0f} m2 of electrified mesh under the hull and on breakwater frames deposits about {accreted:,.0f} t/yr of limestone-like mineral from seawater. {harv:,.0f} t is harvested as panels and aggregate; the rest thickens reef and hull armour.',
 f'<b>Import the remainder.</b> {y_sec + y_reman + y_bio:,.0f} t of recycled-content, refurbished and bio-based inputs and {y_vir:,.0f} t of virgin non-renewable inputs arrive by barge; {exports:,.0f} t of secondary materials leave.']
D.narr['validation'] = ['Validation covers physical balance (mass conserved at each asset and at the boundary, with stock changes), performance evidence (design targets and reported ranges; nothing measured), spatial fit and socio-economic-environmental constraints. '
 f'Sensitivity checked in the calculation: the net-positive ratio is {accreted / y_vir:.2f}; it falls below 1 if accretion is under {y_vir / mesh * 1000:.1f} kg/m2/yr (assumed {acc:.0f}) or if virgin input rises by more than {accreted - y_vir:,.0f} t/yr.']
D.narr['tradeoffs'] = ['<b>Trade-offs.</b> (1) The net-positive claim rests on mineral accretion, the least proven element, and costs about ' + f'{E["bio"]:,.0f} MWh/yr of electricity. A by-product source of mineral (for example shell from a shellfish industry) would be cheaper if the city had one. '
 '(2) High reuse needs more labour, storage and standardisation, and limits architectural variety. (3) Bio-based imports move the burden to forests elsewhere. (4) A constant stock assumes no growth of the city.', '<b>Unresolved quantities</b> (also in ledger.json):']
D.narr['export'] = cb.EXPORT
D.extra_tables.append(('Annual material budget (t/yr)', ['Item', 't/yr', 'Share of inputs'],
 [['Total inputs to use', fmt(inputs), '100 %'], ['Reused from material bank', fmt(bank_reuse), f'{bank_reuse / inputs:.0%}'], ['Remanufactured + repaired on platform', fmt(reman_out + hub_repair), f'{(reman_out + hub_repair) / inputs:.0%}'],
  ['Accreted mineral products', fmt(harv), f'{harv / inputs:.0%}'], ['Recycled-content + refurbished imports', fmt(y_sec + y_reman), f'{(y_sec + y_reman) / inputs:.0%}'], ['Bio-based imports', fmt(y_bio), f'{y_bio / inputs:.0%}'],
  ['Virgin non-renewable imports', fmt(y_vir), f'{y_vir / inputs:.1%}'], ['Secondary materials exported', fmt(exports), ''], ['Residual to thermal treatment', fmt(residual), f'{residual / inputs:.1%}'], ['Mineral accreted from seawater', fmt(accreted), f'{accreted / y_vir:.2f} x virgin input']], [45, 20, 35]))
fig = os.path.join(HERE, 'figures'); os.makedirs(fig, exist_ok=True)
D.diagram(os.path.join(fig, 'materials-diagram.png'), systems=['materials']); D.figs.append((os.path.join(fig, 'materials-diagram.png'), 'Figure 1. Assets, stocks (t) and annual material flows (t/yr).'))
D.boundary_chart(os.path.join(fig, 'materials-boundary.png')); D.figs.append((os.path.join(fig, 'materials-boundary.png'), 'Figure 2. Materials crossing the platform boundary over the year.'))
D.write(HERE, calc, readme_extra=(f'Net-positive materials design for the 6.3 ha, 12,000-person floating city in an operating year. Inputs {inputs:,.0f} t/yr; {y_vir / inputs:.1%} virgin non-renewable ({y_vir:,.0f} t); '
 f'{(bank_reuse + reman_out) / Ct:.0%} of construction replacement comes from on-platform reuse and remanufacture; residual {residual / inputs:.1%}. Mineral-accretion arrays create about {accreted:,.0f} t/yr of new material from seawater, '
 f'{accreted / y_vir:.2f} x the virgin input - the net-positive claim, which rests on an assumed accretion rate. Initial construction is outside the balance. See `design-report.pdf`.'))
