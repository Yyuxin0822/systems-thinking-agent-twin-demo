#!/usr/bin/env python3
"""Build graph.json and ledger.json from results.json (run simulate.py first).

Python 3 standard library only. model.json in this folder is the agreed model (Twin;2 family).
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, 'results.json')))
MODELS = json.load(open(os.path.join(HERE, 'model.json')))
D, P, H = R['design'], R['params'], R['hard']
a, k, s = D['annual'], D['kpi'], D['stock']
HK = H['kpi']; sens = R['sensitivity']; sel = R['selection']; E = R['electricity']
NS = 'dtmi:com:example:'
PFX = 'FC2M-'
M, EL = 'material', 'electricity'
UNIT = {M: ('t/year', 't'), EL: ('MWh/year', 'MWh')}
r3 = lambda x: round(float(x), 3)
PERIOD = 'ordinary operating year, 1 January 00:00 to 31 December 24:00 (365 days), with replacement at long-run average rates'

twins, rels, flow_meta, stock_meta, exch_meta = [], [], {}, {}, {}

def stock(sid, qname, o, c, cap, note):
    stock_meta['fc2m-' + sid] = dict(quantityName=qname, opening=r3(o), closing=r3(c), unit='t', capacity=cap, basis=note,
                                     openingAt='1 January 00:00', closingAt='31 December 24:00')
    return {'fc2m-' + sid: {'quantityName': qname, 'opening': r3(o), 'closing': r3(c), 'unit': 't'}}

def twin(key, role, name, onsite=True, stock=None, system='materials'):
    t = {'$dtId': PFX + key, '$metadata': {'$model': NS + role + 'Twin;2'}, 'name': name, 'system': system}
    if stock: t['stock'] = stock
    twins.append(t); t['_onsite'] = onsite

def flow(rid, src, dst, system, name, records):
    """records: list of (flow id, quantity name, value, basis). One relationship can carry several records."""
    fm = {}
    for fid, qname, value, note in records:
        fm['fc2m-' + fid] = {'quantityName': qname, 'value': r3(value), 'unit': UNIT[system][0]}
        flow_meta['fc2m-' + fid] = dict(source=PFX + src, target=PFX + dst, system=system, quantityName=qname, value=r3(value),
                                        unit=UNIT[system][0], period='total over the year', basis=note)
    rels.append({'$relationshipId': PFX + 'rel-' + rid, '$sourceId': PFX + src, '$targetId': PFX + dst, '$relationshipName': 'flowsTo',
                 'name': name, 'system': system, 'flow': fm})

like = 'as-built estimate; like-for-like replacement leaves it unchanged over the year'
bst = {}
bst.update(stock('s-structure', 'building structure and envelope', s['structure'], s['structure'], '%d t' % round(s['structure']), '252,000 m2 x 654 kg/m2 (EVIDENCE median of 124 residential buildings); ' + like))
bst.update(stock('s-fitout', 'building fit-out and services', s['fitout'], s['fitout'], '%d t' % round(s['fitout']), '252,000 m2 x 100 kg/m2 (ASSUMPTION); ' + like))
bst.update(stock('s-goods', 'furniture, appliances and other durable goods', s['goods'], s['goods'], '%d t' % round(s['goods']), '500 kg/person (ASSUMPTION); discards equal purchases plus reuse'))
# ---------------- twins ----------------
twin('platforms', 'Process', 'Floating city platforms (three linked platforms, 6.3 ha)')
twin('hulls', 'Process', 'Concrete platform hulls',
     stock=stock('s-hull', 'reinforced concrete in the hulls', s['hull'], s['hull'], '%d t' % round(s['hull']),
                 '63,000 m3 of concrete at 2.4 t/m3 plus 150 kg/m3 of steel (ASSUMPTION); ' + like))
twin('buildings', 'Process', 'City buildings and their contents (252,000 m2 of floor)', stock=bst)
twin('city-plant', 'Process', 'Solar arrays, battery, tanks and process plant of the energy, water, waste and food designs',
     stock=stock('s-plant', 'equipment and tanks', s['plant'], s['plant'], '%d t' % round(s['plant']),
                 '5.8 MWp solar at 70 t/MWp, 60 MWh battery at 125 Wh/kg, 3,000 t other plant (ASSUMPTION); ' + like))
twin('repair-centre', 'Process', 'Repair and reuse centre with dismantling benches')
twin('materials-bank', 'Process', 'Materials bank and maintenance yard for salvaged and incoming building materials')
twin('waste-plant', 'Process', 'Recovery hall and transfer station (waste design assets FC2S-recovery-hall and FC2S-transfer-station)', system='waste')
twin('switchgear', 'Input', 'Platform 22.9 kV switchgear ring and transformers (energy design asset FC2E-switchgear)', system='energy')
twin('reef-frames', 'Process', 'Mineral accretion reef frames on the harbour bed around the platforms (%s m2 of steel mesh)' % format(int(k['mesh_m2']), ','), onsite=False,
     stock=stock('s-reef', 'limestone grown on the mesh', 0.0, a['accreted'], '%d t' % (round(a['accreted']) + 1),
                 'starts bare; %.0f MWh x 0.45 kg/kWh (EVIDENCE field test)' % a['accretion_mwh']))
twin('manufacturers', 'Input', 'Mainland manufacturers, retailers\' suppliers and builders\' merchants', onsite=False)
twin('salvage-dealers', 'Input', 'Mainland salvage yards and recycled-material suppliers', onsite=False)
twin('reprocessors', 'Output', 'Mainland paper, plastics, metal, glass and construction material reprocessors', onsite=False)
twin('disposal-sites', 'Output', 'Busan incineration plant and construction waste landfill', onsite=False)

# ---------------- material ----------------
flow('goods', 'manufacturers', 'buildings', M, 'Suppliers to buildings', [
    ('f-goods-primary', 'primary material in new goods and packaging', a['goods_primary'], '80 % of new goods and packaging (ASSUMPTION 20 % recycled content)'),
    ('f-goods-recycled', 'recycled material in new goods and packaging', a['goods_recycled'], '20 % recycled content (ASSUMPTION)')])
flow('packaging', 'buildings', 'waste-plant', M, 'Buildings to recovery hall and transfer station', [
    ('f-packaging', 'used packaging and short-lived goods', a['packaging'], 'waste design: recyclables 999.860 t + general waste 1,772.079 t - food in bags 140.384 t')])
flow('bales', 'waste-plant', 'reprocessors', M, 'Recovery hall to reprocessors', [('f-bales', 'baled recyclables', a['bales'], 'waste design: 54 truck loads of 20 t')])
flow('discards', 'buildings', 'repair-centre', M, 'Buildings to repair centre', [('f-discards', 'discarded durable goods', a['durable_discards'], '30 kg/person/year (ASSUMPTION)')])
flow('reused', 'repair-centre', 'buildings', M, 'Repair centre to buildings', [('f-reused', 'repaired goods put back into use', a['reused'], '40 % of discards (ASSUMPTION)')])
flow('repair-recycled', 'repair-centre', 'reprocessors', M, 'Repair centre to reprocessors', [('f-repair-recycled', 'dismantled parts and materials', a['repair_recycled'], '42 % of discards (ASSUMPTION)')])
flow('repair-residual', 'repair-centre', 'disposal-sites', M, 'Repair centre to disposal', [('f-repair-residual', 'unrecoverable goods', a['repair_residual'], '18 % of discards (ASSUMPTION)')])
flow('bought-primary', 'manufacturers', 'materials-bank', M, 'Builders\' merchants to materials bank', [
    ('f-bought-primary', 'primary building materials', a['bought_primary'], '20 % of bought maintenance material')])
flow('bought-secondary', 'salvage-dealers', 'materials-bank', M, 'Salvage dealers to materials bank', [
    ('f-bought-secondary', 'reclaimed and recycled building materials', a['bought_secondary'], 'design rule: 80 % of bought maintenance material is secondary')])
for key, tw, q, note in (('maint_hull', 'hulls', 'hull repair material', '0.05 % of hull mass a year (ASSUMPTION)'),
                         ('buildings', 'buildings', 'fit-out and structure replacement', 'fit-out over 25 years plus 0.2 % of structure a year (ASSUMPTION)'),
                         ('maint_plant', 'city-plant', 'replacement equipment', 'plant mass over 20 years (ASSUMPTION)')):
    v = a['maint_fitout'] + a['maint_structure'] if key == 'buildings' else a[key]
    flow('install-' + tw, 'materials-bank', tw, M, 'Materials bank to ' + tw.replace('-', ' '), [('f-install-' + tw, q + ' installed', v, note + '; a quarter of all installed material is salvage reused from the bank')])
    flow('remove-' + tw, tw, 'materials-bank', M, tw.replace('-', ' ').capitalize() + ' to materials bank', [('f-remove-' + tw, 'material removed in maintenance', v, 'equal to the material installed')])
flow('bank-recycled', 'materials-bank', 'reprocessors', M, 'Materials bank to reprocessors', [('f-bank-recycled', 'removed material sent for recycling', a['bank_recycled'], '50 % of removed material (ASSUMPTION)')])
flow('bank-residual', 'materials-bank', 'disposal-sites', M, 'Materials bank to disposal', [('f-bank-residual', 'removed material disposed of', a['bank_residual'], '25 % of removed material (ASSUMPTION)')])
flow('accretion-power', 'switchgear', 'reef-frames', EL, 'Switchgear to reef frames', [
    ('f-el-accretion', 'low-voltage electricity for mineral accretion', a['accretion_mwh'], 'run on spare electricity only; %.0f of %.0f MWh spare in an ordinary year' % (a['accretion_mwh'], E['spare_typical']))])

# ---------------- containment and boundary ----------------
for t in twins:
    if t['_onsite'] and t['$dtId'] != PFX + 'platforms':
        rels.append({'$relationshipId': PFX + 'in-' + t['$dtId'][len(PFX):], '$sourceId': PFX + 'platforms', '$targetId': t['$dtId'], '$relationshipName': 'spatiallyContains'})
rels.append({'$relationshipId': PFX + 'bounded', '$sourceId': PFX + 'platforms', '$targetId': PFX + 'boundary', '$relationshipName': 'boundedBy'})
onsite = {t['$dtId'] for t in twins if t['_onsite']}
onsite_stocks = {sid for t in twins if t['_onsite'] for sid in t.get('stock', {})}
boundary = {'$dtId': PFX + 'boundary', '$metadata': {'$model': NS + 'SpatiotemporalBoundary;2'},
            'spaceExtent': 'the 6.3 ha of floating platforms in Busan North Port, hull to rooftop; the reef frames on the harbour bed, suppliers, reprocessors and disposal sites are outside',
            'period': PERIOD, 'isEnvironment': True,
            'boundarySystemDefinition': {'materials': {'flowUnit': 't/year', 'stockUnit': 't', 'flowToStockFactor': 1.0}},
            'stockIds': {x: True for x in onsite_stocks},
            'flowIds': {f: True for f, m in flow_meta.items() if m['source'] in onsite or m['target'] in onsite}}
for t in twins: t.pop('_onsite')
json.dump({'digitalTwinsFileInfo': {'fileVersion': '1.0.0'}, 'digitalTwinsModels': MODELS,
           'digitalTwinsGraph': {'digitalTwins': [boundary] + twins, 'relationships': rels}}, open(os.path.join(HERE, 'graph.json'), 'w'), indent=1)

# ---------------- ledger ----------------
ledger = {
    'title': 'Floating city run 2: materials ledger',
    'brief': 'Design a net-positive materials system for this city (a floating city occupying 6.3 hectares and supporting 12,000 people).',
    'idPrefix': PFX, 'period': PERIOD,
    'setting': 'ASSUMPTION carried over from the other designs: moored in Busan North Port, Korea, bridged to shore.',
    'systemUnits': {M: {'flow': 't/year', 'stock': 't', 'note': 'mass of goods, building materials and mineral; food and water are in their own designs'},
                    EL: {'flow': 'MWh/year', 'stock': 'MWh', 'note': 'no stock'}},
    'conversions': [
        'Every on-site asset: mass in - mass out = closing stock - opening stock, in tonnes over the year.',
        'Maintenance is like-for-like: what is installed equals what is removed, so built stocks open and close at the same level.',
        'Reef frames: mineral grown (t) = electricity (MWh) x 0.45; the mineral comes out of seawater.',
        'Floating check: draft = (built stock + stored water + people) / (63,000 m2 x 1.025 t/m3).'],
    'goalsAndKpis': [
        dict(id='K1', goal='net-positive materials', definition='secondary material the city sends to mainland reprocessors, plus mineral it grows from seawater, minus primary material it draws from the mainland, over the year',
             target='> 0; design target >= +10 % of primary material drawn', value=r3(k['net_t']), unit='t/year', percentOfPrimaryDrawn=r3(k['net_pct']), status='pass',
             dependsOn='%.0f MWh/year of spare electricity for mineral accretion at the field yield of 0.45 kg/kWh, and reprocessors using everything they receive' % a['accretion_mwh'],
             note='the three terms are different materials (mixed recyclables, limestone on a reef, new goods), compared by mass. Without accretion the balance is %.0f t' % k['net_without_accretion']),
        dict(id='K2', goal='net-positive in a hard year', definition='K1 with goods +15 %%, the waste design\'s hard-year bales, and accretion limited to the %.0f MWh spare in the energy design\'s poor year' % E['cap_hard'],
             target='> 0', value=r3(HK['net_t']), unit='t/year', percentOfPrimaryDrawn=r3(HK['net_pct']), status='fail'),
        dict(id='K3', goal='net-positive without growing mineral', definition='secondary material returned minus primary material drawn', target='> 0', value=r3(k['net_without_accretion']), unit='t/year', status='fail'),
        dict(id='K4', goal='leaves the energy design net-positive', definition='spare electricity of the four other designs after accretion, as a share of the energy design\'s consumption', target='>= +10 %',
             value=r3(k['energy_margin_left_pct']), unit='%', status='pass', note='accretion takes %.0f of %.0f MWh spare, cutting the margin from %.1f %% to %.1f %%' % (
                 a['accretion_mwh'], E['spare_typical'], 100 * E['spare_typical'] / P['energy_consumption'], k['energy_margin_left_pct'])),
        dict(id='K5', goal='reef frames no larger than the platforms', definition='steel mesh surface needed at 1.5 cm of growth a year', target='<= 63,000 m2', value=r3(k['mesh_m2']), unit='m2', status='pass'),
        dict(id='K6', goal='discarded durables and removed building material kept from disposal', definition='share reused or sent for recycling', target='>= 70 %', value=r3(k['kept_from_disposal_pct']), unit='%', status='pass'),
        dict(id='K7', goal='secondary share of everything brought into use', definition='recycled content, bought secondary material and on-platform reuse over all goods and maintenance material', target='reported',
             value=r3(k['secondary_input_share_pct']), unit='%', status='reported'),
        dict(id='K8', goal='the city still floats', definition='draft from built stock, stored water and people against an assumed 8 m hull with 2 m freeboard', target='<= 6.0 m',
             value=r3(k['draft_m']), unit='m', status='pass', note='plausibility check on assumed masses, not naval architecture'),
        dict(id='K9', goal='harbour, ecology and supply chain (qualitative)', criterion='reef frames do not obstruct shipping or harm the harbour bed; salvaged material of the needed quality can be bought',
             evidence='none gathered; no harbour survey, ecological study or supplier survey', status='untested')],
    'design': {
        'summary': 'A repair and reuse centre returns 40 % of discarded durable goods to use. A materials bank reuses a quarter of the material removed in maintenance, sends half for recycling and buys 80 % of new maintenance material from salvage and recycled sources. Mineral accretion frames on the harbour bed use spare electricity to grow limestone from seawater. Packaging and short-lived goods follow the waste design.',
        'capacities': {
            PFX + 'repair-centre': {'throughput': '%.0f t/year' % a['durable_discards']},
            PFX + 'materials-bank': {'throughput': '%.0f t/year' % (a['removed'] + a['bought_primary'] + a['bought_secondary'])},
            PFX + 'reef-frames': {'mesh': '%.0f m2' % k['mesh_m2'], 'growth': '1.5 cm/year', 'electricity': '%.0f MWh/year, about %.0f kW if run all year' % (a['accretion_mwh'], a['accretion_mwh'] / 8.76)}},
        'builtStockTonnes': {x: r3(v) for x, v in s.items()}, 'builtStockPerPersonTonnes': r3(k['stock_per_person']),
        'nonMaterialLoadsForFloatingCheck': {'storedWaterTonnes': P['stored_water_t'], 'peopleTonnes': P['people_t'], 'floatingMassTonnes': r3(k['floating_mass'])},
        'spareElectricityMWh': {x: r3(v) for x, v in E.items()}, 'selection': sel},
    'stocks': stock_meta, 'flows': flow_meta, 'boundaryExchanges': exch_meta,
    'offsiteRecords': [
        dict(id='fc2m-o-mineral-from-seawater', asset=PFX + 'reef-frames', direction='inflow', system=M, quantity='calcium carbonate deposited from seawater', value=r3(a['accreted']), unit='t/year', basis='equal to the growth of the reef stock'),
        dict(id='fc2m-o-accretion-heat', asset=PFX + 'reef-frames', direction='outflow', system=EL, quantity='accretion electricity ending as heat and hydrogen', value=r3(a['accretion_mwh']), unit='MWh/year', basis='all electricity delivered')],
    'unresolved': [
        dict(id='fc2m-u-reprocessing-yield', asset=PFX + 'reprocessors', direction='outflow', system=M, quantity='share of delivered material actually recycled', unit='t/year',
             reason='outside the model; at 85 %% the balance falls to %.0f t' % sens['reprocessors_recycle_85pct_of_what_they_get']['net_t']),
        dict(id='fc2m-u-accretion-yield', asset=PFX + 'reef-frames', direction='inflow', system=M, quantity='real deposit per kWh, its strength and what it is worth as material', unit='t/year',
             reason='one field figure; the deposit stays on the reef as habitat and wave break and is not harvested, so counting it as material supplied is a judgment'),
        dict(id='fc2m-u-construction', asset=PFX + 'hulls', direction='inflow', system=M, quantity='material and waste of first building the city', unit='t', reason='outside the yearly period; the built stock is about %.0f t' % k['stock_total']),
        dict(id='fc2m-u-waste-plant-balance', asset=PFX + 'waste-plant', direction='outflow', system=M, quantity='residual and rejects leaving the waste plant', unit='t/year', reason='closed in the waste design, which also handles food waste'),
        dict(id='fc2m-u-switchgear-supply', asset=PFX + 'switchgear', direction='inflow', system=EL, quantity='electricity arriving at the switchgear', unit='MWh/year', reason='closed in the energy design'),
        dict(id='fc2m-u-suppliers-upstream', asset=PFX + 'manufacturers', direction='inflow', system=M, quantity='ores, timber, oil and energy behind primary goods', unit='t/year', reason='the mainland supply chain is outside the model'),
        dict(id='fc2m-u-stock-growth', asset=PFX + 'buildings', direction='inflow', system=M, quantity='net growth of household goods in the first years', unit='t/year', reason='goods stock is held constant'),
        dict(id='fc2m-u-critical-materials', asset=PFX + 'city-plant', direction='outflow', system=M, quantity='battery, solar panel and membrane materials at end of life', unit='t/year', reason='counted by mass only; no recovery route by material')],
    'schemaLimitations': [
        'A flow record has no field for material type or primary/recycled content; the split is carried as separate records on one link and in each record\'s basis.',
        'boundaryExchange can only point at an on-site asset, so the mineral the off-site reef frames take from seawater is in offsiteRecords.',
        'A stock on an off-site twin cannot be listed in the boundary\'s stockIds; the reef stock is exported on its twin and left out of stockIds.',
        'Capacities, lifetimes and areas have no field in the model; they are in design.capacities and the assumptions.',
        'The switchgear and the waste plant are assets of other designs repeated here so the graph imports on its own; the city-plant twin stands for equipment those designs model one by one. An integrated model should merge them.'],
    'assumptions': [
        dict(item='hull', value='1.0 m3 of concrete per m2 of platform, 150 kg/m3 steel', type='assumption', note='no structural design; drives 45 % of the built stock'),
        dict(item='buildings', value='654 kg/m2 structure, 100 kg/m2 fit-out, 252,000 m2', type='evidence and assumption', source='S2; floor area from the energy design'),
        dict(item='plant', value='solar 70 t/MWp, battery 125 Wh/kg, other plant 3,000 t', type='assumption'),
        dict(item='goods', value='packaging and short-lived goods 2,631.6 t/year; durables 30 kg/person/year from a stock of 500 kg/person; 20 % recycled content', type='calculation and assumption', source='S3'),
        dict(item='repair centre', value='40 % reused, 42 % recycled, 18 % residual', type='assumption'),
        dict(item='maintenance', value='fit-out 25 years, plant 20 years, structure 0.2 %/year, hull 0.05 %/year', type='assumption', note='long-run averages, not the first year after building'),
        dict(item='materials bank', value='25 % reused on the platforms, 50 % recycled, 25 % disposed of; 80 % of bought material secondary', type='assumption and design rule'),
        dict(item='mineral accretion', value='0.45 kg/kWh, 1.5 cm/year, 2.0 t/m3', type='evidence and assumption', source='S1', note='laboratory yield 1.07 kg/kWh is tested'),
        dict(item='spare electricity', value='energy +3,855.9, water +76.7, waste +612.0, food -229.3 MWh in an ordinary year; +838.4, -45.8, +337.7, -229.3 in a hard year', type='calculation', source='S4'),
        dict(item='floating check', value='8 m hull, 2 m freeboard, stored water 11,800 t, people 840 t', type='assumption')],
    'sources': {
        'S1': 'Goreau 2012, Marine electrolysis for building materials and environmental restoration, in Electrolysis, IntechOpen, doi 10.5772/48783 (field 0.4-0.5 kg/kWh, laboratory 1.07 kg/kWh, hard growth up to 1-2 cm/year, up to 80 MPa): https://www.intechopen.com/chapters/40137',
        'S2': 'Heeren & Fishman 2019, A database seed for a community-driven material intensity research platform, Scientific Data 6:23 (cites a median of 654 kg/m2 for 124 residential buildings): https://pmc.ncbi.nlm.nih.gov/articles/PMC6480936',
        'S3': 'Waste design for the same city: ../waste/ledger.json (recyclables, general waste, bales shipped, hard year)',
        'S4': 'Energy, water, waste and food designs: ../energy, ../water, ../waste, ../food ledger.json and results.json (net electricity, floor area, solar and battery sizes, tank volumes)'},
    'crossSystem': {
        'energy': 'Accretion uses %.0f MWh/year, the largest claim any design makes on the energy surplus. It is run only on spare electricity. With all five designs the energy margin is %.1f %% of consumption in an ordinary year. Nothing in ../energy was changed.' % (a['accretion_mwh'], k['energy_margin_left_pct']),
        'waste': 'Takes the waste design\'s packaging stream and bales as given and adds the durable goods and building materials that design left out. Its residual (%.0f t/year) goes to the same incineration plant and to landfill, on top of the waste design\'s 1,910 t.' % (a['repair_residual'] + a['bank_residual']),
        'water and food': 'No exchange. Their tanks and plant are in the city-plant stock.'},
    'validation': {
        'physical': 'check.py closes mass on the hulls, buildings, city plant, repair centre and materials bank and for the city as a whole, and the reef stock against electricity; see checks.txt',
        'performanceEvidence': 'built stock works out at %.1f t per person; accretion uses the lower field yield; draft %.2f m. No structural design, bill of quantities or measured data was used.' % (k['stock_per_person'], k['draft_m']),
        'hardYear': dict(definition=R['hard_definition'], net=r3(HK['net_t']), netPct=r3(HK['net_pct']), accreted=r3(HK['accreted'])),
        'sensitivity': {n: {x: r3(v) for x, v in v_.items()} for n, v_ in sens.items()},
        'spatial': 'reef frames need %.0f m2 of mesh on the harbour bed beside the platforms; repair centre and materials bank floor areas were not sized. Harbour depth, shipping lanes and dredging are not checked.' % k['mesh_m2'],
        'socioEconomic': 'no cost was estimated. Supply of salvaged material, repair skills, buying rules for 80 % secondary content and harbour permits are not assessed.',
        'notDone': ['official DTDL parser validation', 'Azure Digital Twins import', 'structural design and bill of quantities', 'embodied carbon', 'construction-phase materials', 'cost estimate', 'harbour and ecology studies']}}
json.dump(ledger, open(os.path.join(HERE, 'ledger.json'), 'w'), indent=1)
print('graph: %d twins, %d relationships; ledger: %d stocks, %d flows, %d exchanges' % (len(twins) + 1, len(rels), len(stock_meta), len(flow_meta), len(exch_meta)))
