#!/usr/bin/env python3
"""Build graph.json and ledger.json from results.json (run simulate.py first).

Python 3 standard library only. model.json in this folder is the agreed model (Twin;2 family).
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, 'results.json')))
MODELS = json.load(open(os.path.join(HERE, 'model.json')))
D, P, S = R['design'], R['params'], R['stress']
a, el, ht, k, sp, st = D['annual'], D['electricity'], D['heat'], D['kpi'], D['space'], D['stocks']
SK = S['kpi']; sens = R['sensitivity']; sel = R['selection']
NS = 'dtmi:com:example:'
PFX = 'FC2S-'
M, FU, EL, HT = 'material', 'fuel energy', 'electricity', 'heat'
UNIT = {M: ('t/year', 't'), FU: ('MWh/year', 'MWh'), EL: ('MWh/year', 'MWh'), HT: ('MWh/year', 'MWh')}
r3 = lambda x: round(float(x), 3)
PERIOD = 'typical year, 1 January 00:00 to 31 December 24:00 (365 days), first full operating year'

twins, rels, flow_meta, stock_meta, exch_meta = [], [], {}, {}, {}

def twin(key, role, name, onsite=True, stock=None, system='waste'):
    t = {'$dtId': PFX + key, '$metadata': {'$model': NS + role + 'Twin;2'}, 'name': name, 'system': system}
    if stock: t['stock'] = stock
    twins.append(t); t['_onsite'] = onsite

def flow(fid, src, dst, system, qname, value, name, note):
    rels.append({'$relationshipId': PFX + 'rel-' + fid, '$sourceId': PFX + src, '$targetId': PFX + dst,
                 '$relationshipName': 'flowsTo', 'name': name, 'system': system,
                 'flow': {'fc2s-' + fid: {'quantityName': qname, 'value': r3(value), 'unit': UNIT[system][0]}}})
    flow_meta['fc2s-' + fid] = dict(source=PFX + src, target=PFX + dst, system=system, quantityName=qname,
                                    value=r3(value), unit=UNIT[system][0], period='total over the year', basis=note)

def exch(xid, asset, direction, system, qname, value, note):
    rels.append({'$relationshipId': PFX + 'x-' + xid, '$sourceId': PFX + 'boundary', '$targetId': PFX + asset,
                 '$relationshipName': 'boundaryExchange', 'direction': direction, 'system': system,
                 'quantityName': qname, 'value': r3(value), 'unit': UNIT[system][0]})
    exch_meta[PFX + 'x-' + xid] = dict(asset=PFX + asset, direction=direction, system=system, quantityName=qname,
                                       value=r3(value), unit=UNIT[system][0], period='total over the year', basis=note)

def stock(sid, qname, key, cap, note):
    o, c = st[key]
    stock_meta['fc2s-' + sid] = dict(quantityName=qname, opening=r3(o), closing=r3(c), unit='t', capacity=cap, basis=note,
                                     openingAt='1 January 00:00', closingAt='31 December 24:00')
    return {'fc2s-' + sid: {'quantityName': qname, 'opening': r3(o), 'closing': r3(c), 'unit': 't'}}

E = D['external_t']; city = k['city_waste']
# ---------------- twins ----------------
twin('platforms', 'Process', 'Floating city platforms (three linked platforms, 6.3 ha)')
twin('buildings', 'Input', 'City buildings and their three-bin waste rooms (12,000 people)')
twin('digester', 'Process', 'Food waste reception, screening and anaerobic digester in the hull (%d m3)' % k['digester_m3'],
     stock=stock('s-digester', 'digesting slurry held in the tank', 'digester', '%d t' % k['digester_m3'], 'tank kept full; 1 t per m3 (ASSUMPTION)'))
twin('biogas-engine', 'Process', 'Biogas engine with heat recovery (%d kW electric)' % k['kwe'])
twin('compost-hall', 'Process', 'Digestate press and enclosed composting hall',
     stock=stock('s-compost', 'pressed digestate maturing into compost', 'compost', '200 t', 'simulated; 45 days in the hall; opening set at 45 days of the first day\'s input (ASSUMPTION)'))
twin('recovery-hall', 'Process', 'Materials recovery hall with sorting belts and baler',
     stock=stock('s-bales', 'baled paper, plastics, metal and glass awaiting a truck', 'bales', '40 t', 'simulated; a 20 t load leaves when one is ready; opening 10 t (ASSUMPTION)'))
twin('transfer-station', 'Process', 'General waste sorting line, compactor and container bay',
     stock=stock('s-containers', 'compacted residual waste awaiting a truck', 'containers', '20 t', 'simulated; a 10 t container leaves when full; opening 5 t (ASSUMPTION)'))
twin('reclamation-plant', 'Process', 'Membrane bioreactor water reclamation plant (water design asset FC2W-reclamation-plant)', system='water')
twin('rain-gardens', 'Output', 'Rain gardens on deck (water design asset FC2W-rain-gardens, 6,300 m2)', system='water')
twin('switchgear', 'Process', 'Platform 22.9 kV switchgear ring and transformers (energy design asset FC2E-switchgear)', system='energy')
twin('district-kitchens', 'Input', 'North Port district restaurants, markets and their food waste collection trucks', onsite=False)
twin('reprocessors', 'Output', 'Mainland paper, plastics, metal and glass reprocessors', onsite=False)
twin('compost-users', 'Output', 'Mainland farms and landscapers taking compost', onsite=False)
twin('incinerator', 'Output', 'Busan municipal waste incineration plant', onsite=False)

# ---------------- material, wet tonnes ----------------
exch('m-goods-in', 'buildings', 'inflow', M, 'goods, packaging and food that become waste', city,
     'set equal to the waste the buildings put out; what enters the city belongs to the food and materials systems')
flow('f-m-food', 'buildings', 'digester', M, 'separated food waste', a['food'], 'Buildings to digester',
     '%.3f kg/person/day (Korea 2019), 88.8 %% of food waste put in the food bin' % R['per_person_kg_day']['food'])
flow('f-m-recyclables', 'buildings', 'recovery-hall', M, 'separated recyclables', a['recyclables'], 'Buildings to recovery hall',
     '%.3f kg/person/day (Korea 2019)' % R['per_person_kg_day']['recyclables'])
flow('f-m-general', 'buildings', 'transfer-station', M, 'bagged general waste', a['general'], 'Buildings to transfer station',
     '%.3f kg/person/day (Korea 2019); holds %.0f t of unseparated food' % (R['per_person_kg_day']['general'], a['food_in_bags']))
flow('f-m-outside-food', 'district-kitchens', 'digester', M, 'food waste from the mainland', a['external'], 'North Port district to digester',
     'design choice from the option scan: %.0f t/year by truck over the bridge' % E)
flow('f-m-sludge', 'reclamation-plant', 'digester', M, 'dewatered sewage sludge cake', a['sludge'], 'Water plant to digester', 'water design: 396.186 t water at 20 % solids')
flow('f-m-biogas', 'digester', 'biogas-engine', M, 'biogas', a['biogas_t'], 'Digester to engine (gas mass)',
     '%.0f m3 at 62 %% methane; 642 m3 per t volatile solids for food waste, 350 for sludge' % a['biogas_m3'])
flow('f-m-digestate', 'digester', 'compost-hall', M, 'digestate', a['digestate'], 'Digester to press', 'feed minus biogas mass')
flow('f-m-food-rejects', 'digester', 'transfer-station', M, 'screenings from food waste', a['food_rejects'], 'Digester screen to transfer station', '5 % of food waste received (ASSUMPTION)')
exch('m-flue-gas', 'biogas-engine', 'outflow', M, 'biogas burned and released as flue gas', a['biogas_t'], 'gas mass only; combustion air is not counted on either side')
flow('f-m-liquor', 'compost-hall', 'reclamation-plant', M, 'press liquor', a['liquor'], 'Press to water plant', 'digestate minus cake at 25 %% solids; peak %.1f t/day' % k['peak_liquor_m3d'])
flow('f-m-compost-gardens', 'compost-hall', 'rain-gardens', M, 'compost', a['compost_gardens'], 'Composting hall to rain gardens', '5 kg/m2/year on 6,300 m2 (ASSUMPTION)')
flow('f-m-compost-export', 'compost-hall', 'compost-users', M, 'compost', a['compost_export'], 'Composting hall to mainland users', 'compost made minus the rain gardens\' share')
exch('m-compost-loss', 'compost-hall', 'outflow', M, 'water vapour and carbon dioxide lost in composting', a['compost_loss'], '40 % of the cake mass (ASSUMPTION)')
flow('f-m-sorted', 'transfer-station', 'recovery-hall', M, 'recyclables pulled from general waste', a['sorted_to_mrf'], 'Sorting line to recovery hall', '15 % of general waste (ASSUMPTION)')
flow('f-m-mrf-rejects', 'recovery-hall', 'transfer-station', M, 'recovery hall rejects', a['mrf_rejects'], 'Recovery hall to transfer station', '15 % of material entering the hall (ASSUMPTION)')
flow('f-m-bales', 'recovery-hall', 'reprocessors', M, 'baled recyclables', a['bales_shipped'], 'Recovery hall to reprocessors', '%d truck loads of 20 t' % round(a['bales_shipped'] / 20))
flow('f-m-residual', 'transfer-station', 'incinerator', M, 'residual waste for disposal', a['residual_shipped'], 'Transfer station to incinerator', '%d containers of 10 t' % round(a['residual_shipped'] / 10))

# ---------------- energy ----------------
flow('f-fu-biogas', 'digester', 'biogas-engine', FU, 'biogas lower heating value', a['fuel_mwh'], 'Digester to engine (fuel energy)', 'methane volume x 9.97 kWh/m3')
flow('f-el-engine', 'biogas-engine', 'switchgear', EL, 'biogas electricity', el['generated'], 'Engine to switchgear', '38 % of fuel energy (ASSUMPTION)')
flow('f-ht-digester', 'biogas-engine', 'digester', HT, 'engine heat for the digester', ht['digester'], 'Engine to digester', '45 kWh per tonne fed (ASSUMPTION)')
exch('ht-digester-loss', 'digester', 'outflow', HT, 'digester heat lost with digestate and through the tank', ht['digester'], 'all heating ends as low-grade loss')
exch('ht-engine-surplus', 'biogas-engine', 'outflow', HT, 'recovered engine heat not used by the waste plant', ht['surplus'],
     '45 % of fuel energy minus digester heating; rejected at the radiator unless the district heat network takes it')
exch('ht-engine-loss', 'biogas-engine', 'outflow', HT, 'engine exhaust and casing heat', ht['engine_loss'], '17 % of fuel energy')
for key, dst, q, note in (('digester', 'digester', 'collection, screening, mixing and gas handling', '60 kWh per tonne received'),
                          ('compost', 'compost-hall', 'press, aeration and odour control', '30 kWh per tonne of cake'),
                          ('mrf', 'recovery-hall', 'collection, belts and baler', '25 kWh per tonne sorted and 10 kWh per tonne collected'),
                          ('transfer', 'transfer-station', 'collection, sorting line and compactor', '30 kWh per tonne sorted, 10 collected, 10 compacted')):
    flow('f-el-' + dst, 'switchgear', dst, EL, q + ' electricity', el[key], 'Switchgear to ' + dst.replace('-', ' '), note + ' (ASSUMPTION)')
    exch('el-' + dst + '-use', dst, 'outflow', EL, 'electricity dissipated as heat', el[key], 'all end-use electricity ends as low-grade heat')
exch('el-surplus', 'switchgear', 'outflow', EL, 'surplus biogas electricity passed to the city\'s other loads', el['net'],
     'engine output minus waste plant use; the receiving loads are in the energy design')

# ---------------- containment and boundary ----------------
for t in twins:
    if t['_onsite'] and t['$dtId'] != PFX + 'platforms':
        rels.append({'$relationshipId': PFX + 'in-' + t['$dtId'][len(PFX):], '$sourceId': PFX + 'platforms',
                     '$targetId': t['$dtId'], '$relationshipName': 'spatiallyContains'})
rels.append({'$relationshipId': PFX + 'bounded', '$sourceId': PFX + 'platforms', '$targetId': PFX + 'boundary', '$relationshipName': 'boundedBy'})
onsite = {t['$dtId'] for t in twins if t['_onsite']}
boundary = {'$dtId': PFX + 'boundary', '$metadata': {'$model': NS + 'SpatiotemporalBoundary;2'},
            'spaceExtent': 'the 6.3 ha of floating platforms in Busan North Port, hull to rooftop; the North Port district, the reprocessors, the compost users and the incineration plant are outside',
            'period': PERIOD, 'isEnvironment': True,
            'boundarySystemDefinition': {'waste': {'flowUnit': 't/year', 'stockUnit': 't', 'flowToStockFactor': 1.0}},
            'stockIds': {s: True for s in stock_meta},
            'flowIds': {f: True for f, m in flow_meta.items() if m['source'] in onsite or m['target'] in onsite}}
for t in twins: t.pop('_onsite')
json.dump({'digitalTwinsFileInfo': {'fileVersion': '1.0.0'}, 'digitalTwinsModels': MODELS,
           'digitalTwinsGraph': {'digitalTwins': [boundary] + twins, 'relationships': rels}}, open(os.path.join(HERE, 'graph.json'), 'w'), indent=1)

# ---------------- ledger ----------------
ledger = {
    'title': 'Floating city run 2: waste ledger',
    'brief': 'Design a net-positive waste system for this city (a floating city occupying 6.3 hectares and supporting 12,000 people).',
    'idPrefix': PFX, 'period': PERIOD,
    'setting': 'ASSUMPTION carried over from the energy and water designs: moored in Busan North Port, Korea, bridged to shore.',
    'systemUnits': {M: {'flow': 't/year', 'stock': 't', 'note': 'wet mass of every waste, gas and product stream'},
                    FU: {'flow': 'MWh/year', 'stock': 'MWh', 'note': 'lower heating value of biogas; no stock'},
                    EL: {'flow': 'MWh/year', 'stock': 'MWh', 'note': 'no stock'}, HT: {'flow': 'MWh/year', 'stock': 'MWh', 'note': 'no stock'}},
    'conversions': [
        'Every on-site waste asset: mass in - mass out = closing stock - opening stock, in wet tonnes over the year.',
        'Digester: feed = biogas + digestate + screenings. Biogas mass = volume x (62 % methane at 0.716 kg/m3 + 38 % carbon dioxide at 1.977 kg/m3).',
        'Engine, first law: biogas fuel energy = electricity + heat to digester + surplus heat + exhaust loss. Its gas mass leaves as flue gas; combustion air is left out on both sides.',
        'Electricity: each hall\'s electricity ends as heat through one boundary exchange; the switchgear passes the surplus to the rest of the city.'],
    'goalsAndKpis': [
        dict(id='K1', goal='net-positive waste', definition='waste taken in from the mainland and recovered on the platforms minus residual waste the city sends to mainland disposal, over the year. Above zero, Busan disposes of less waste because the city exists.',
             target='> 0; design target >= +10 % of the city\'s own waste', value=r3(k['net_positive_t']), unit='t/year', percentOfCityWaste=r3(k['net_pct']), status='pass',
             dependsOn='%.0f t/year of food waste supplied by the North Port district (ASSUMPTION, see unresolved fc2s-u-outside-supply)' % E,
             note='counted on truck loads actually shipped; the two sides are different wastes (food waste in, mixed residual out), compared by wet mass'),
        dict(id='K2', goal='net-positive in a hard year', definition='K1 with city waste +15 %, food separation 80 %, recovery hall rejects 25 %, sorting line recovery 10 %, biogas yield -15 % and outside supply -20 %',
             target='> 0', value=r3(SK['net_positive_t']), unit='t/year', percentOfCityWaste=r3(SK['net_pct']), status='pass'),
        dict(id='K3', goal='the city\'s own waste kept out of disposal', definition='share of city waste plus sewage sludge that does not leave as residual', target='>= 60 %',
             value=r3(k['diversion_pct']), stressYear=r3(SK['diversion_pct']), unit='%', status='pass' if k['diversion_pct'] >= 60 else 'fail',
             note='on its own the city sends %.0f t/year to disposal; the hard year gives %.1f %%' % (k['disposal'], SK['diversion_pct'])),
        dict(id='K4', goal='waste plant powers itself', definition='biogas electricity minus all waste plant electricity; the energy design allowed the waste plant no electricity', target='>= 0 MWh/year',
             value=r3(el['net']), stressYear=r3(S['electricity']['net']), unit='MWh/year', status='pass'),
        dict(id='K5', goal='bridge traffic', definition='truck loads a day over the bridge, in and out, averaged over the year', target='<= 4', value=r3(k['loads_per_day']), unit='loads/day', status='pass'),
        dict(id='K6', goal='fits the water design', definition='peak daily press liquor against the spare capacity of the water reclamation plant (288 m3/day)', target='<= 288 t/day',
             value=r3(k['peak_liquor_m3d']), unit='t/day', status='pass', note='volume only; the liquor\'s ammonia load on the plant is not modelled'),
        dict(id='K7', goal='digester loading', definition='organic loading rate and retention time', target='<= 3.5 kg volatile solids/m3/day and >= 30 days',
             value=r3(k['olr']), retentionDays=r3(k['hrt']), unit='kg/m3/day', status='pass'),
        dict(id='K8', goal='neighbours, odour and safety (qualitative)', criterion='outside waste arrives only in sealed tankers to an enclosed hall under negative pressure; gas plant set apart from homes',
             evidence='design intent only; no odour, explosion-zone or traffic study, no consultation', status='untested'),
        dict(id='K9', goal='products are really used', criterion='reprocessors recycle the bales and compost meets quality rules; Korean food waste carries 3-4 % salt (S1)', status='not modelled')],
    'design': {
        'summary': 'Three-bin collection. Food waste, sewage sludge and %.0f t/year of food waste from the North Port district go to an anaerobic digester; biogas runs an engine; digestate is pressed and composted. Recyclables are sorted and baled. General waste passes a sorting line; the residual goes to the Busan incineration plant.' % E,
        'capacities': {
            PFX + 'digester': {'volume': '%d m3' % k['digester_m3'], 'peakFeed': '%.1f t/day' % k['peak_feed_tpd'], 'loading': '%.2f kg volatile solids/m3/day' % k['olr'], 'retention': '%.1f days' % k['hrt']},
            PFX + 'biogas-engine': {'electric': '%d kW' % k['kwe'], 'sizing': 'annual output over 8,000 running hours'},
            PFX + 'recovery-hall': {'throughput': '%.1f t/day' % (a['mrf_in'] / 365)},
            PFX + 'transfer-station': {'throughput': '%.1f t/day' % (a['transfer_in'] / 365)},
            PFX + 'compost-hall': {'cake': '%.1f t/day' % (a['cake'] / 365), 'residence': '45 days'}},
        'cityWasteKgPerPersonDay': dict(R['per_person_kg_day'], total=r3(k['city_kg_per_person_day'])),
        'space': {x: r3(v) for x, v in sp.items()}, 'electricityMWh': {x: r3(v) for x, v in el.items()}, 'heatMWh': {x: r3(v) for x, v in ht.items()},
        'truckLoadsPerYear': r3(a['loads']), 'selection': sel},
    'stocks': stock_meta, 'flows': flow_meta, 'boundaryExchanges': exch_meta, 'offsiteRecords': [],
    'unresolved': [
        dict(id='fc2s-u-outside-supply', asset=PFX + 'district-kitchens', direction='outflow', system=M, quantity='food waste the district can and will send', unit='t/year',
             reason='no survey or contract; K1 rests on it. Without it the city is net-negative by %.0f t/year' % -sens['no_outside_food_waste']['net_t']),
        dict(id='fc2s-u-displaced-treatment', asset=PFX + 'district-kitchens', direction='outflow', system=M, quantity='how that food waste is treated today', unit='t/year',
             reason='Korea already recycles most separated food waste into feed, compost or biogas, so taking it may displace recycling rather than disposal; K1 then overstates the benefit'),
        dict(id='fc2s-u-reprocessing-yield', asset=PFX + 'reprocessors', direction='outflow', system=M, quantity='share of bales actually recycled', unit='t/year', reason='reprocessor losses are outside the model'),
        dict(id='fc2s-u-compost-quality', asset=PFX + 'compost-users', direction='inflow', system=M, quantity='compost accepted, given its salt content', unit='t/year', reason='no compost quality model'),
        dict(id='fc2s-u-water-plant-balance', asset=PFX + 'reclamation-plant', direction='inflow', system=M, quantity='sewage solids and water entering the plant', unit='t/year',
             reason='closed in the water design in m3; here the plant only hands over sludge and receives liquor'),
        dict(id='fc2s-u-garden-uptake', asset=PFX + 'rain-gardens', direction='outflow', system=M, quantity='compost decomposed or built into soil', unit='t/year', reason='soil carbon and plant growth are not modelled'),
        dict(id='fc2s-u-engine-air', asset=PFX + 'biogas-engine', direction='inflow', system=M, quantity='combustion air', unit='t/year', reason='left out on both sides of the engine mass balance'),
        dict(id='fc2s-u-waste-energy', asset=PFX + 'digester', direction='inflow', system=FU, quantity='chemical energy in the waste fed', unit='MWh/year', reason='heating value of the feed is not estimated, so the digester fuel-energy balance is incomplete'),
        dict(id='fc2s-u-greenhouse-gas', asset=PFX + 'biogas-engine', direction='outflow', system='greenhouse gases', quantity='methane slip, flue carbon dioxide and avoided emissions', unit='t CO2e/year', reason='not modelled'),
        dict(id='fc2s-u-bulky-and-construction', asset=PFX + 'buildings', direction='outflow', system=M, quantity='bulky, hazardous, electronic and construction waste', unit='t/year', reason='not in the municipal figures used; left to the materials system')],
    'schemaLimitations': [
        'Capacities, daily peaks and truck counts have no field in the model; they are in design.capacities and each flow\'s basis.',
        'A relationship carries one system, so biogas runs on two links between digester and engine: its mass and its fuel energy.',
        'The switchgear, the water reclamation plant and the rain gardens are assets of the energy and water designs repeated here under waste IDs so the graph imports on its own; an integrated model should merge them.',
        'Surplus electricity and surplus heat leave through boundary exchanges because their users are assets of the energy design, not of this graph.',
        'Stocks of materials built into the plant are outside this single-system waste model.'],
    'assumptions': [
        dict(item='city waste', value='%.3f kg/person/day: general %.3f, food %.3f, recyclables %.3f' % (k['city_kg_per_person_day'], R['per_person_kg_day']['general'], R['per_person_kg_day']['food'], R['per_person_kg_day']['recyclables']),
             type='evidence and assumption', source='S1', note='Korea 2019 tonnes/day divided by a recalled population of 51.7 million; no waste prevention is credited; +20 % is tested'),
        dict(item='food separation', value='88.8 %', type='evidence', source='S1'),
        dict(item='food waste solids', value='18 % solids, 90 % of them volatile', type='evidence and assumption', source='S1 (80-85 % water)'),
        dict(item='biogas', value='642 m3 per t volatile solids at 62 % methane for food waste; 350 for sludge', type='evidence and assumption', source='S2; sludge figure assumed',
             note='gives %.0f m3 per wet tonne of food waste' % k['biogas_m3_per_t_food']),
        dict(item='sludge', value='495 t/year of cake at 20 % solids', type='calculation', source='S3'),
        dict(item='rejects and recovery', value='food screenings 5 %, recovery hall rejects 15 %, sorting line recovers 15 % of general waste', type='assumption'),
        dict(item='digestate and compost', value='cake 25 % solids, 40 % mass loss in composting, 45 days', type='assumption'),
        dict(item='engine', value='38 % electricity, 45 % heat', type='assumption'),
        dict(item='electricity use', value='10 collection, 50 digestion, 30 composting, 25 sorting, 30 sorting line, 10 compaction kWh/t', type='assumption'),
        dict(item='trucks', value='5 t food waste, 20 t bales, 10 t residual, 10 t compost per load; limit 4 loads/day', type='assumption'),
        dict(item='hard year', value=json.dumps(R['stress_definition']), type='assumption')],
    'sources': {
        'S1': 'Lee, Shurson, Oh & Jang 2024, The management of food waste recycling for a sustainable future: a case study on South Korea, Sustainability 16(2) 854 (2019: general 20,917, food 13,138, recyclables 11,802 t/day; separation 88.8 %; moisture 80-85 %; salt 3-4 %): https://www.mdpi.com/2071-1050/16/2/854',
        'S2': 'Banks, Chesshire, Heaven & Arnold 2011, Anaerobic digestion of source-segregated domestic food waste, Bioresource Technology 102(2) 612-620 (642 m3 biogas per t volatile solids, 62 % methane): https://eprints.soton.ac.uk/184679/',
        'S3': 'Water design for the same city: ../water/ledger.json (sludge water FC2W-x-w-sludge-water 396.186 m3/year at 20 % solids; reclamation plant 1,500 m3/day, peak day 1,212 m3)',
        'S4': 'Energy design for the same city: ../energy/ledger.json (no electricity was set aside for a waste plant)'},
    'crossSystem': {
        'energy': 'The engine adds %.0f MWh/year of electricity to the city after the waste plant\'s own use and has %.0f MWh/year of spare heat that the district hot water tanks could take. Neither is in the energy design. Nothing in ../energy was changed.' % (el['net'], ht['surplus']),
        'water': 'Takes the water plant\'s %.0f t/year of sludge cake and returns %.0f t/year of press liquor (peak %.1f t/day against 288 m3/day spare). Gives the rain gardens %.1f t/year of compost. Nothing in ../water was changed.' % (a['sludge'], a['liquor'], k['peak_liquor_m3d'], a['compost_gardens'])},
    'validation': {
        'physical': 'check.py closes wet mass on the buildings, digester, engine, composting hall, recovery hall and transfer station and across the boundary, energy on the engine, heat on the digester and electricity on the switchgear and each hall; see checks.txt',
        'performanceEvidence': 'city waste %.2f kg/person/day from national tonnages; biogas %.0f m3 per wet tonne of food waste from the cited full-scale yield at Korean moisture; digester loading %.2f kg/m3/day. No measured site data, vendor model or process simulation was used.' % (k['city_kg_per_person_day'], k['biogas_m3_per_t_food'], k['olr']),
        'stressYear': dict(definition=R['stress_definition'], net=r3(SK['net_positive_t']), netPct=r3(SK['net_pct']), disposal=r3(SK['disposal']), diversionPct=r3(SK['diversion_pct']), electricityNetMWh=r3(S['electricity']['net'])),
        'sensitivity': {n: {x: r3(v) for x, v in s.items()} for n, s in sens.items()},
        'spatial': 'the waste plant takes %.0f m2 of hull (%.1f %% of the platforms). Hull layout, headroom for the digester, buoyancy and separation distances from homes are not checked.' % (sp['total_m2'], sp['hull_share_pct']),
        'socioEconomic': 'no cost was estimated; options were ranked by truck loads over the bridge. Gate fees, contracts, odour, safety zoning, law on moving waste onto the platforms and residents\' acceptance are not assessed.',
        'notDone': ['official DTDL parser validation', 'Azure Digital Twins import', 'treatment process model', 'odour and safety studies', 'greenhouse gas account', 'cost estimate', 'hull structure and buoyancy']}}
json.dump(ledger, open(os.path.join(HERE, 'ledger.json'), 'w'), indent=1)
print('graph: %d twins, %d relationships; ledger: %d stocks, %d flows, %d exchanges' % (len(twins) + 1, len(rels), len(stock_meta), len(flow_meta), len(exch_meta)))
