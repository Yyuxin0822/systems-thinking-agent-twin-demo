#!/usr/bin/env python3
"""Build graph.json and ledger.json from results.json (run simulate.py first).

Python 3 standard library only. model.json in this folder is the agreed model (Twin;2 family).
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, 'results.json')))
MODELS = json.load(open(os.path.join(HERE, 'model.json')))
D, P, H = R['design'], R['params'], R['hard']
a, el, wt, k, st = D['annual'], D['electricity'], D['water'], D['kpi'], D['stocks']
HK = H['kpi']; sens = R['sensitivity']; sel = R['selection']
NS = 'dtmi:com:example:'
PFX = 'FC2F-'
F, FE, W, EL, HT = 'food', 'food energy', 'water', 'electricity', 'heat'
UNIT = {F: ('t/year', 't'), FE: ('Gcal/year', 'Gcal'), W: ('m3/year', 'm3'), EL: ('MWh/year', 'MWh'), HT: ('MWh/year', 'MWh')}
r3 = lambda x: round(float(x), 3)
PERIOD = 'typical year, 1 January 00:00 to 31 December 24:00 (365 days), first full operating year'

twins, rels, flow_meta, stock_meta, exch_meta = [], [], {}, {}, {}

def twin(key, role, name, onsite=True, stock=None, system='food'):
    t = {'$dtId': PFX + key, '$metadata': {'$model': NS + role + 'Twin;2'}, 'name': name, 'system': system}
    if stock: t['stock'] = stock
    twins.append(t); t['_onsite'] = onsite

def flow(fid, src, dst, system, qname, value, name, note):
    rels.append({'$relationshipId': PFX + 'rel-' + fid, '$sourceId': PFX + src, '$targetId': PFX + dst,
                 '$relationshipName': 'flowsTo', 'name': name, 'system': system,
                 'flow': {'fc2f-' + fid: {'quantityName': qname, 'value': r3(value), 'unit': UNIT[system][0]}}})
    flow_meta['fc2f-' + fid] = dict(source=PFX + src, target=PFX + dst, system=system, quantityName=qname,
                                    value=r3(value), unit=UNIT[system][0], period='total over the year', basis=note)

def exch(xid, asset, direction, system, qname, value, note):
    rels.append({'$relationshipId': PFX + 'x-' + xid, '$sourceId': PFX + 'boundary', '$targetId': PFX + asset,
                 '$relationshipName': 'boundaryExchange', 'direction': direction, 'system': system,
                 'quantityName': qname, 'value': r3(value), 'unit': UNIT[system][0]})
    exch_meta[PFX + 'x-' + xid] = dict(asset=PFX + asset, direction=direction, system=system, quantityName=qname,
                                       value=r3(value), unit=UNIT[system][0], period='total over the year', basis=note)

def food(fid, src, dst, qname, t, gcal, name, note):
    """A food transfer is recorded twice: fresh mass and food energy."""
    flow('f-' + fid, src, dst, F, qname, t, name, note)
    flow('fe-' + fid, src, dst, FE, 'food energy in ' + qname, gcal, name + ' (food energy)', note)

GH, VF, SEA = D['gh_m2'], D['vf_m2'], D['sea_ha']
o, c = st['hub']
stock_meta['fc2f-s-hub'] = dict(quantityName='food held in the cold store', opening=r3(o), closing=r3(c), unit='t', capacity='%d t' % (int(st['hub_peak'] / 10) * 10 + 20),
                                basis='three days of city supply plus salted sea mustard, which peaks at %.1f t in May; simulated as a repeating yearly cycle' % st['hub_peak'],
                                openingAt='1 January 00:00', closingAt='31 December 24:00')
# ---------------- twins ----------------
twin('platforms', 'Process', 'Floating city platforms (three linked platforms, 6.3 ha)')
twin('greenhouses', 'Input', 'Rooftop greenhouses on roofs left free of solar panels (%s m2)' % format(int(GH), ','))
twin('vertical-farm', 'Input', 'Vertical farm in the podium (%d m2 of lit growing shelves)' % VF)
twin('market-hall', 'Process', 'Market hall with cold store and receiving dock',
     stock={'fc2f-s-hub': {'quantityName': 'food held in the cold store', 'opening': r3(o), 'closing': r3(c), 'unit': 't'}})
twin('buildings', 'Output', 'City homes, restaurants and shops (12,000 people)')
twin('waste-rooms', 'Output', 'Food bins and waste rooms feeding the digester and transfer station (waste design assets)', system='waste')
twin('reclaimed-tanks', 'Input', 'Reclaimed water tanks (water design asset FC2W-reclaimed-tanks)', system='water')
twin('biogas-engine', 'Input', 'Biogas engine with heat recovery (waste design asset FC2S-biogas-engine)', system='waste')
twin('switchgear', 'Input', 'Platform 22.9 kV switchgear ring and transformers (energy design asset FC2E-switchgear)', system='energy')
twin('sea-farm', 'Input', 'Leased sea mustard rope farm off the Gijang coast (%s ha)' % format(int(SEA), ','), onsite=False)
twin('wholesale-markets', 'Input', 'Busan wholesale produce, grain, meat and fish markets', onsite=False)
twin('seaweed-buyers', 'Output', 'Mainland seaweed processors and buyers', onsite=False)

# ---------------- food ----------------
food('greenhouse', 'greenhouses', 'market-hall', 'greenhouse vegetables', a['gh_t'], a['gh_gcal'], 'Greenhouses to market hall', '34 kg/m2/year, 0.15 Gcal/t')
food('vertical-farm', 'vertical-farm', 'market-hall', 'vertical farm leafy greens', a['vf_t'], a['vf_gcal'], 'Vertical farm to market hall', '59.7 kg per lit m2 per year, 0.15 Gcal/t')
food('sea-city', 'sea-farm', 'market-hall', 'sea mustard for the city', a['sea_city_t'], a['sea_city_gcal'], 'Sea farm to market hall', '20 g/person/day (ASSUMPTION), 0.45 Gcal/t')
food('sea-export', 'sea-farm', 'seaweed-buyers', 'sea mustard sold on the mainland', a['sea_export_t'], a['sea_export_gcal'], 'Sea farm to mainland buyers',
     '%.0f ha x 26.9 t/ha minus the city\'s share; landed on the mainland, not on the platforms' % SEA)
food('imports', 'wholesale-markets', 'market-hall', 'food bought from the mainland', a['import_t'], a['import_gcal'], 'Wholesale markets to market hall', 'city supply minus what the city grows')
food('supply', 'market-hall', 'buildings', 'food supplied to homes, restaurants and shops', a['supply_t'], a['supply_gcal'], 'Market hall to buildings',
     '%.2f kg and %.0f kcal per person per day: eaten plus wasted' % (k['supply_kg_per_person_day'], k['supply_kcal_per_person_day']))
food('waste', 'buildings', 'waste-rooms', 'food waste', a['waste_t'], a['waste_gcal'], 'Buildings to food bins', 'waste design: 1,113.0 t in food bins + 140.4 t in general bags; 0.8 Gcal/t (ASSUMPTION)')
exch('f-eaten', 'buildings', 'outflow', F, 'food eaten; leaves as breath, heat and to the sewer', a['eaten_t'], '1.10 kg/person/day (ASSUMPTION)')
exch('fe-eaten', 'buildings', 'outflow', FE, 'food energy eaten and metabolised', a['eaten_gcal'], '2,000 kcal/person/day (ASSUMPTION)')

# ---------------- water, electricity, heat for growing ----------------
for key, tw, nm in (('greenhouse', 'greenhouses', 'greenhouses'), ('vertical_farm', 'vertical-farm', 'vertical farm')):
    flow('f-w-' + tw, 'reclaimed-tanks', tw, W, 'reclaimed water for irrigation', wt[key], 'Reclaimed tanks to ' + nm,
         '%.1f L per kg of produce' % (P['gh_water_l_kg'] if key == 'greenhouse' else P['vf_water_l_kg']))
    exch('w-' + tw + '-produce', tw, 'outflow', W, 'water built into produce', wt[key + '_in_produce'], '95 % of fresh mass (ASSUMPTION); leaves as food')
    exch('w-' + tw + '-transpired', tw, 'outflow', W, 'water transpired and vented', wt[key] - wt[key + '_in_produce'], 'irrigation minus water in produce')
    flow('f-el-' + tw, 'switchgear', tw, EL, nm + ' electricity', el[key], 'Switchgear to ' + nm,
         '10 kWh/m2/year for pumps and fans (ASSUMPTION)' if key == 'greenhouse' else '10 kWh per kg for lights, cooling and pumps')
    exch('el-' + tw + '-use', tw, 'outflow', EL, 'electricity dissipated as heat', el[key], 'all end-use electricity ends as low-grade heat')
flow('f-ht-greenhouses', 'biogas-engine', 'greenhouses', HT, 'spare engine heat for winter heating', D['heat'], 'Biogas engine to greenhouses', '100 kWh/m2/year (ASSUMPTION)')
exch('ht-greenhouses-loss', 'greenhouses', 'outflow', HT, 'heat lost through the glazing', D['heat'], 'all heating ends as loss to the air')

# ---------------- containment and boundary ----------------
for t in twins:
    if t['_onsite'] and t['$dtId'] != PFX + 'platforms':
        rels.append({'$relationshipId': PFX + 'in-' + t['$dtId'][len(PFX):], '$sourceId': PFX + 'platforms', '$targetId': t['$dtId'], '$relationshipName': 'spatiallyContains'})
rels.append({'$relationshipId': PFX + 'bounded', '$sourceId': PFX + 'platforms', '$targetId': PFX + 'boundary', '$relationshipName': 'boundedBy'})
onsite = {t['$dtId'] for t in twins if t['_onsite']}
boundary = {'$dtId': PFX + 'boundary', '$metadata': {'$model': NS + 'SpatiotemporalBoundary;2'},
            'spaceExtent': 'the 6.3 ha of floating platforms in Busan North Port, hull to rooftop; the sea farm off Gijang, the wholesale markets and the seaweed buyers are outside',
            'period': PERIOD, 'isEnvironment': True,
            'boundarySystemDefinition': {'food': {'flowUnit': 't/year', 'stockUnit': 't', 'flowToStockFactor': 1.0}},
            'stockIds': {s: True for s in stock_meta},
            'flowIds': {f: True for f, m in flow_meta.items() if m['source'] in onsite or m['target'] in onsite}}
for t in twins: t.pop('_onsite')
json.dump({'digitalTwinsFileInfo': {'fileVersion': '1.0.0'}, 'digitalTwinsModels': MODELS,
           'digitalTwinsGraph': {'digitalTwins': [boundary] + twins, 'relationships': rels}}, open(os.path.join(HERE, 'graph.json'), 'w'), indent=1)

# ---------------- ledger ----------------
ledger = {
    'title': 'Floating city run 2: food ledger',
    'brief': 'Design a net-positive food system for this city (a floating city occupying 6.3 hectares and supporting 12,000 people).',
    'idPrefix': PFX, 'period': PERIOD,
    'setting': 'ASSUMPTION carried over from the other designs: moored in Busan North Port, Korea, bridged to shore.',
    'systemUnits': {F: {'flow': 't/year', 'stock': 't', 'note': 'fresh mass'}, FE: {'flow': 'Gcal/year', 'stock': 'Gcal', 'note': 'million kcal of food energy; no stock recorded'},
                    W: {'flow': 'm3/year', 'stock': 'm3', 'note': 'no stock'}, EL: {'flow': 'MWh/year', 'stock': 'MWh', 'note': 'no stock'}, HT: {'flow': 'MWh/year', 'stock': 'MWh', 'note': 'no stock'}},
    'conversions': [
        'Every food transfer is recorded as fresh mass and as food energy on two links between the same assets.',
        'Market hall and buildings: food in - food out = closing stock - opening stock, in tonnes and in Gcal.',
        'Greenhouses and vertical farm: reclaimed water in = water built into produce + water transpired. Produce mass is made from that water and from air; no fresh-mass balance is drawn on a farm.',
        'Electricity and heat for growing end as heat through one boundary exchange each.'],
    'goalsAndKpis': [
        dict(id='K1', goal='net-positive food', definition='food energy the city and its sea farm sell to the mainland minus food energy the city buys from the mainland, over the year',
             target='> 0; design target >= +10 % of the city\'s food supply', value=r3(k['net_gcal']), unit='Gcal/year', percentOfSupply=r3(k['net_pct']), status='pass',
             dependsOn='a %.0f ha leased sea farm, %.0f times the platform area, and buyers for %.0f t/year of sea mustard (ASSUMPTION, see unresolved)' % (SEA, k['sea_times_platform'], a['sea_export_t']),
             note='the two sides are different foods: sea mustard out, the whole diet in. The city does not feed itself; it still buys %.1f %% of its food energy' % (100 * a['import_gcal'] / a['supply_gcal'])),
        dict(id='K2', goal='net-positive in a hard year', definition='K1 with sea farm yield -30 %, greenhouse yield -15 % and food demand +5 %', target='> 0',
             value=r3(HK['net_gcal']), unit='Gcal/year', percentOfSupply=r3(HK['net_pct']), status='pass'),
        dict(id='K3', goal='net-positive on the platforms alone', definition='share of the city\'s food energy grown inside the 6.3 ha', target='>= 100 %', value=r3(k['platform_energy_share_pct']), unit='%', status='fail'),
        dict(id='K4', goal='sea farm no larger than the water area the energy design allowed itself', definition='sea farm area against 12.6 ha (twice the platforms)', target='<= 12.6 ha',
             value=r3(SEA), unit='ha', status='fail', note='inside 12.6 ha the balance is %.0f %%' % sens['sea_farm_within_12.6_ha']['net_pct']),
        dict(id='K5', goal='fresh vegetables grown on the platforms', definition='greenhouse and vertical farm output against the city\'s vegetable and kimchi intake', target='>= 20 %',
             value=r3(k['platform_veg_share_pct']), hardYear=r3(HK['platform_veg_share_pct']), unit='%', status='pass', note='the hard year gives %.1f %%' % HK['platform_veg_share_pct']),
        dict(id='K6', goal='fits the waste engine\'s spare electricity', definition='growing electricity against the biogas electricity left after the waste plant: 612 MWh typical, 338 MWh in the waste design\'s hard year',
             target='<= 337.7 MWh/year', value=r3(el['total']), unit='MWh/year', status='pass'),
        dict(id='K7', goal='fits the spare engine heat', definition='greenhouse heating against the waste engine\'s spare heat', target='<= 1,062.6 MWh/year', value=r3(D['heat']), unit='MWh/year', status='pass'),
        dict(id='K8', goal='fits the reclaimed water surplus', definition='irrigation against reclaimed water the water design sends to the outfall', target='<= 144,938 m3/year', value=r3(wt['total']), unit='m3/year', status='pass'),
        dict(id='K9', goal='fits the roofs', definition='greenhouse area against 75 % of the 11,025 m2 of roof left free of solar panels', target='<= 8,269 m2', value=r3(GH), unit='m2', status='pass'),
        dict(id='K10', goal='diet, culture and neighbours (qualitative)', criterion='residents keep an ordinary Korean diet; no one is asked to eat more seaweed; existing fishing and seaweed communities keep their grounds',
             evidence='diet set from survey figures; sea-use rights, the seaweed market and food safety of reclaimed-water irrigation were not checked', status='untested')],
    'design': {
        'summary': 'Rooftop greenhouses and a small vertical farm grow about a quarter of the city\'s vegetables, using reclaimed water, spare biogas electricity and spare engine heat. A market hall with cold store receives all food. A %.0f ha leased sea mustard farm off Gijang sells its harvest on the mainland; that export is what makes the food-energy balance positive.' % SEA,
        'capacities': {
            PFX + 'greenhouses': {'area': '%d m2' % GH, 'yield': '34 kg/m2/year'},
            PFX + 'vertical-farm': {'litShelves': '%d m2' % VF, 'floor': '%.0f m2 on five tiers' % k['vf_floor_m2'], 'yield': '59.7 kg/m2/year'},
            PFX + 'market-hall': {'coldStore': stock_meta['fc2f-s-hub']['capacity'], 'throughput': '%.1f t/day' % (a['supply_t'] / 365)},
            PFX + 'sea-farm': {'area': '%d ha' % SEA, 'yield': '26.9 t/ha', 'harvest': 'February to May', 'timesPlatformArea': r3(k['sea_times_platform'])}},
        'diet': {'eatenKgPerPersonDay': P['eaten_kg'], 'eatenKcalPerPersonDay': P['eaten_kcal'], 'suppliedKgPerPersonDay': r3(k['supply_kg_per_person_day']),
                 'suppliedKcalPerPersonDay': r3(k['supply_kcal_per_person_day']), 'vegetablesAndKimchiGramsPerPersonDay': P['veg_g']},
        'selection': sel, 'monthly': [{x: r3(v) for x, v in m.items()} for m in D['months']]},
    'stocks': stock_meta, 'flows': flow_meta, 'boundaryExchanges': exch_meta, 'offsiteRecords': [],
    'unresolved': [
        dict(id='fc2f-u-sea-lease', asset=PFX + 'sea-farm', direction='inflow', system=F, quantity='sea area that can be leased and its real yield', unit='ha',
             reason='no site survey, licence or carrying-capacity study; the yield is a 1980s national figure for sea mustard; K1 rests on it'),
        dict(id='fc2f-u-seaweed-market', asset=PFX + 'seaweed-buyers', direction='inflow', system=F, quantity='sea mustard the market will take', unit='t/year',
             reason='no market study for %.0f t/year; unsold harvest would not count as food' % a['sea_export_t']),
        dict(id='fc2f-u-sea-inputs', asset=PFX + 'sea-farm', direction='inflow', system='nutrients and light', quantity='nitrogen, phosphorus and sunlight taken up by the seaweed', unit='t/year',
             reason='not modelled, so the off-site farm\'s balance is not closed'),
        dict(id='fc2f-u-farm-nutrients', asset=PFX + 'greenhouses', direction='inflow', system='nutrients', quantity='fertiliser for the greenhouses and vertical farm; the waste design\'s compost and press liquor could supply it', unit='t/year',
             reason='no nutrient model'),
        dict(id='fc2f-u-carbon', asset=PFX + 'greenhouses', direction='inflow', system=F, quantity='carbon dioxide fixed into produce', unit='t/year', reason='about 5 % of produce mass is dry matter made from air; not estimated'),
        dict(id='fc2f-u-imports-upstream', asset=PFX + 'wholesale-markets', direction='inflow', system=F, quantity='land, water and energy behind imported food', unit='various', reason='the mainland food chain is outside the model'),
        dict(id='fc2f-u-store-electricity', asset=PFX + 'market-hall', direction='inflow', system=EL, quantity='refrigeration electricity', unit='MWh/year', reason='taken as part of the shops and services electricity already in the energy design; not separated'),
        dict(id='fc2f-u-food-energy-stock', asset=PFX + 'market-hall', direction='inflow', system=FE, quantity='food energy held in the cold store', unit='Gcal', reason='the stock is recorded in tonnes only; it opens and closes at the same level, so the yearly balance is unaffected'),
        dict(id='fc2f-u-drinks', asset=PFX + 'buildings', direction='inflow', system=F, quantity='drinks and water in cooking', unit='t/year', reason='left out of the food mass; drinking water is in the water design')],
    'schemaLimitations': [
        'A relationship carries one system, so each food transfer runs on two links: fresh mass and food energy.',
        'Capacities, yields, areas and harvest months have no field in the model; they are in design.capacities and each flow\'s basis.',
        'The switchgear, reclaimed water tanks, biogas engine and waste rooms are assets of the other designs repeated here under food IDs so the graph imports on its own; an integrated model should merge them.',
        'boundaryExchange can only point at an on-site asset, so what the off-site sea farm takes from the sea is under unresolved, not in the graph.',
        'Stocks of materials built into the greenhouses and farm are outside this single-system food model.'],
    'assumptions': [
        dict(item='diet', value='2,000 kcal and 1.10 kg of solid food eaten per person per day', type='assumption', note='the survey items listed in S2 sum to 0.83 kg; +15 % is tested'),
        dict(item='vegetables', value='158.2 g fresh vegetables + 117.3 g kimchi per person per day', type='evidence', source='S2'),
        dict(item='food waste', value='1,253.4 t/year at 0.8 Gcal/t', type='calculation and assumption', source='S4'),
        dict(item='greenhouse', value='34 kg/m2/year, 15 L/kg; electricity 10 and heat 100 kWh/m2/year', type='evidence and assumption', source='S1; electricity and heat assumed', note='the yield is for Dutch lettuce; no Busan crop model'),
        dict(item='vertical farm', value='59.7 kg per lit m2 per year, 10 kWh/kg, 16.5 L/kg', type='evidence', source='S1'),
        dict(item='food energy', value='vegetables 0.15, sea mustard 0.45 Gcal/t', type='assumption', note='recalled food-table values'),
        dict(item='sea farm', value='26.9 t/ha, harvest February to May', type='evidence and assumption', source='S3', note='the source does not say wet or dry; taken as wet'),
        dict(item='city seaweed intake', value='20 g wet per person per day', type='assumption'),
        dict(item='hard year', value=json.dumps(R['hard_definition']), type='assumption')],
    'sources': {
        'S1': 'Review of vertical farm and greenhouse lettuce performance, Agronomy for Sustainable Development 2025 (vertical farm mean 59.7 kg/m2/yr, 7.7-12.5 kWh/kg, median 60.7 g/L; unlit high-tech greenhouse about 34 kg/m2/yr, 68.5 g/L): https://link.springer.com/article/10.1007/s13593-025-01055-w',
        'S2': 'Lee, Duffey & Popkin, South Korean diet shifts 1998-2009 from the national nutrition survey (2009: fresh vegetables 158.2, kimchi 117.3, white rice 178.4 g/person/day): https://pmc.ncbi.nlm.nih.gov/articles/PMC3775464',
        'S3': 'FAO Regional Seafarming Resources Atlas, Republic of Korea, 1986-1988 figures (Undaria 26.9 t/ha on 11,369 ha, floating rope method): https://www.fao.org/4/AB708E/AB708E04.htm',
        'S4': 'Waste design for the same city: ../waste/ledger.json (food waste, biogas electricity surplus 612 MWh typical and 338 MWh hard year, spare heat 1,063 MWh)',
        'S5': 'Water design: ../water/ledger.json (surplus reclaimed water 144,938 m3/year). Energy design: ../energy/ledger.json (roofs 31,500 m2, 65 % under solar panels; 12.6 ha limit for floating solar)'},
    'crossSystem': {
        'energy': 'Uses %.0f MWh/year of electricity that the energy design did not plan for; it is covered by the waste engine\'s surplus, even in that design\'s hard year. Greenhouses take %.0f m2 of roof the energy design left free. Nothing in ../energy was changed.' % (el['total'], GH),
        'water': 'Takes %.0f m3/year of the %.0f m3 of reclaimed water otherwise sent to the outfall. Greenhouse roofs still shed rain to the cistern. Nothing in ../water was changed.' % (wt['total'], P['water_cap']),
        'waste': 'Takes %.0f of the %.0f MWh/year of spare engine heat. Sends the same %.1f t/year of food waste the waste design assumed. Nothing in ../waste was changed.' % (D['heat'], P['heat_cap'], a['waste_t'])},
    'validation': {
        'physical': 'check.py closes fresh mass and food energy on the market hall and the buildings and across the boundary, water on the greenhouses and vertical farm, and electricity and heat on each grower; see checks.txt',
        'performanceEvidence': 'supply works out at %.2f kg and %.0f kcal per person per day; on-platform yields are literature means, not a Busan crop model; the sea farm yield is an old national average. No measured site data was used.' % (k['supply_kg_per_person_day'], k['supply_kcal_per_person_day']),
        'hardYear': dict(definition=R['hard_definition'], net=r3(HK['net_gcal']), netPct=r3(HK['net_pct']), platformVegSharePct=r3(HK['platform_veg_share_pct'])),
        'sensitivity': {n: {x: r3(v) for x, v in s.items()} for n, s in sens.items()},
        'spatial': 'greenhouses %.0f m2 of roof, vertical farm %.0f m2 of floor; the sea farm is %.0f ha, %.0f times the platforms. Roof loading, greenhouse shading of solar panels and the sea farm site are not checked.' % (GH, k['vf_floor_m2'], SEA, k['sea_times_platform']),
        'socioEconomic': 'no cost was estimated. Sea-use rights, effects on existing seaweed growers, the market for the harvest, food safety rules for reclaimed water and residents\' food preferences are not assessed.',
        'notDone': ['official DTDL parser validation', 'Azure Digital Twins import', 'crop and seaweed growth models', 'nutrient balance', 'protein and micronutrient adequacy', 'cost estimate', 'structural check of roofs']}}
json.dump(ledger, open(os.path.join(HERE, 'ledger.json'), 'w'), indent=1)
print('graph: %d twins, %d relationships; ledger: %d stocks, %d flows, %d exchanges' % (len(twins) + 1, len(rels), len(stock_meta), len(flow_meta), len(exch_meta)))
