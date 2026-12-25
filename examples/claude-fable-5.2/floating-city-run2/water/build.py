#!/usr/bin/env python3
"""Build graph.json and ledger.json from results.json (run simulate.py first).

Python 3 standard library only. model.json in this folder is the agreed model (Twin;2 family).
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, 'results.json')))
MODELS = json.load(open(os.path.join(HERE, 'model.json')))
D, P = R['design'], R['params']
a, el, salt, k, sz, op, cl = D['annual'], D['electricity'], D['salt'], D['kpi'], D['sizing'], D['opening'], D['closing']
S, SK = R['stress'], R['stress']['kpi']
NS = 'dtmi:com:example:'
PFX = 'FC2W-'
W, SA, EL = 'water', 'salt', 'electricity'
UNIT = {W: ('m3/year', 'm3'), SA: ('t/year', 't'), EL: ('MWh/year', 'MWh')}
r3 = lambda x: round(float(x), 3)
PERIOD = 'typical weather year, 1 January 00:00 to 31 December 24:00 (365 days), first full operating year'

twins, rels, flow_meta, stock_meta, exch_meta = [], [], {}, {}, {}

def twin(key, role, name, onsite=True, stock=None, system='water'):
    t = {'$dtId': PFX + key, '$metadata': {'$model': NS + role + 'Twin;2'}, 'name': name, 'system': system}
    if stock: t['stock'] = stock
    twins.append(t); t['_onsite'] = onsite
    return t

def flow(fid, src, dst, system, qname, value, name, note):
    rels.append({'$relationshipId': PFX + 'rel-' + fid, '$sourceId': PFX + src, '$targetId': PFX + dst,
                 '$relationshipName': 'flowsTo', 'name': name, 'system': system,
                 'flow': {'fc2w-' + fid: {'quantityName': qname, 'value': r3(value), 'unit': UNIT[system][0]}}})
    flow_meta['fc2w-' + fid] = dict(source=PFX + src, target=PFX + dst, system=system, quantityName=qname,
                                    value=r3(value), unit=UNIT[system][0], period='total over the year', basis=note)

def exch(xid, asset, direction, system, qname, value, note):
    rels.append({'$relationshipId': PFX + 'x-' + xid, '$sourceId': PFX + 'boundary', '$targetId': PFX + asset,
                 '$relationshipName': 'boundaryExchange', 'direction': direction, 'system': system,
                 'quantityName': qname, 'value': r3(value), 'unit': UNIT[system][0]})
    exch_meta[PFX + 'x-' + xid] = dict(asset=PFX + asset, direction=direction, system=system, quantityName=qname,
                                       value=r3(value), unit=UNIT[system][0], period='total over the year', basis=note)

def stock(sid, qname, o, c, cap, note):
    stock_meta['fc2w-' + sid] = dict(quantityName=qname, opening=r3(o), closing=r3(c), unit='m3', capacity=cap, basis=note,
                                     openingAt='1 January 00:00', closingAt='31 December 24:00')
    return {'fc2w-' + sid: {'quantityName': qname, 'opening': r3(o), 'closing': r3(c), 'unit': 'm3'}}

C, V, RT = D['cistern_m3'], D['reservoir_m3'], P['recl_tank_m3']
A_roof = P['roof_m2'] + P['canopy_m2']

# ---------------- twins ----------------
twin('platforms', 'Process', 'Floating city platforms (three linked platforms, 6.3 ha)')
twin('roof-catchment', 'Input', 'Roof and canopy rain collection surfaces with gutters and downpipes (%s m2)' % format(int(A_roof), ','))
twin('rain-cistern', 'Process', 'Rainwater cistern in the hull (%s m3)' % format(int(C), ','),
     stock=stock('s-cistern', 'stored rainwater', op['cistern'], cl['cistern'], '%d m3' % C, 'simulated level; opening set at 50 % (ASSUMPTION)'))
twin('seawater-intake', 'Input', 'Screened seawater intake and feed pumps under the hull')
twin('swro-plant', 'Process', 'Seawater reverse osmosis plant (three %d m3/day trains, two on duty)' % sz['swro_train_m3d'])
twin('potable-works', 'Process', 'Drinking water works: rain ultrafiltration, remineralisation, UV and chlorine')
twin('potable-reservoirs', 'Process', 'Drinking water reservoirs in the hull (%s m3)' % format(int(V), ','),
     stock=stock('s-reservoir', 'stored drinking water', op['reservoir'], cl['reservoir'], '%d m3' % V,
                 'simulated level; held at 85 %, mains water called in below 80 %'))
twin('pipe-network', 'Process', 'Twin drinking water and reclaimed water mains in the service galleries')
twin('buildings', 'Output', 'City buildings (homes, shops and services for 12,000 people)')
twin('reclamation-plant', 'Process', 'Sewers and membrane bioreactor water reclamation plant (%s m3/day)' % format(int(sz['mbr_m3d']), ','))
twin('reclaimed-tanks', 'Process', 'Reclaimed water tanks with UV, chlorine dosing and pump station (%s m3)' % format(int(RT), ','),
     stock=stock('s-reclaimed', 'stored reclaimed water', op['reclaimed'], cl['reclaimed'], '%d m3' % RT, 'simulated level; held at 80 %'))
twin('rain-gardens', 'Process', 'Rain gardens and open deck drainage (%s m2 planted, %s m2 paved)' % (format(int(P['garden_m2']), ','), format(int(P['hard_m2']), ',')),
     stock=stock('s-soil', 'plant-available soil water in the rain gardens', op['soil'], cl['soil'], '%d m3 (100 mm over the planted area)' % (P['soil_mm'] / 1000 * P['garden_m2']),
                 'simulated soil water; opening set at 70 % (ASSUMPTION)'))
twin('outfall', 'Output', 'Brine blending chamber and harbour diffuser outfall')
twin('switchgear', 'Input', 'Platform 22.9 kV switchgear ring and transformers (energy design asset FC2E-switchgear)', system='energy')
twin('busan-mains', 'Input', 'Busan city water main at the bridge landing', onsite=False)
twin('port-reclaimed-main', 'Output', 'North Port reclaimed water main and its users on shore', onsite=False)

# ---------------- water ----------------
exch('w-rain-roofs', 'roof-catchment', 'inflow', W, 'rain on roofs and canopies', a['rain_roof'], '%.1f mm on %d m2 (Busan 1991-2020 normal)' % (k['rain_mm'], A_roof))
exch('w-roof-loss', 'roof-catchment', 'outflow', W, 'rain lost to wetting, evaporation and first flush', a['roof_loss'], 'first 1 mm of each rain day plus 10 % of the rest (ASSUMPTION)')
flow('f-w-roof-runoff', 'roof-catchment', 'rain-cistern', W, 'roof runoff', a['roof_runoff'], 'Roofs to cistern', 'daily simulation; runoff coefficient %.2f' % k['roof_runoff_coef'])
exch('w-cistern-overflow', 'rain-cistern', 'outflow', W, 'cistern overflow to the harbour', a['cis_overflow'], 'daily simulation; cistern full')
flow('f-w-rain-draw', 'rain-cistern', 'potable-works', W, 'raw rainwater', a['rain_draw'], 'Cistern to drinking water works', 'daily simulation; rain is used first, up to 800 m3/day')
exch('w-sea-intake', 'seawater-intake', 'inflow', W, 'seawater drawn from the harbour', a['sea_feed'], 'desalinated water / 0.45 recovery')
flow('f-w-sea-feed', 'seawater-intake', 'swro-plant', W, 'seawater feed', a['sea_feed'], 'Intake to reverse osmosis', 'desalinated water / 0.45 recovery')
flow('f-w-permeate', 'swro-plant', 'potable-works', W, 'desalinated water', a['swro'], 'Reverse osmosis to drinking water works', 'daily simulation; fills what rain does not')
flow('f-w-brine', 'swro-plant', 'outfall', W, 'brine', a['brine'], 'Reverse osmosis to outfall', 'feed minus desalinated water; %.1f kg/m3 salt' % k['brine_salinity'])
flow('f-w-backwash', 'potable-works', 'reclamation-plant', W, 'filter backwash water', a['backwash'], 'Drinking water works to sewer', '5 % of rainwater drawn (ASSUMPTION)')
flow('f-w-treated', 'potable-works', 'potable-reservoirs', W, 'drinking water', a['rain_product'] + a['swro'], 'Drinking water works to reservoirs',
     '%.0f m3 from rain and %.0f m3 desalinated' % (a['rain_product'], a['swro']))
flow('f-w-mains', 'busan-mains', 'potable-reservoirs', W, 'city mains water', a['mains'], 'Shore mains to reservoirs',
     'called in while the seawater intake is shut for %d days in August (ASSUMPTION)' % P['closure_days'])
flow('f-w-pot-net', 'potable-reservoirs', 'pipe-network', W, 'drinking water', a['pot_to_net'], 'Reservoirs to drinking water mains', 'building demand / (1 - 3 % leakage)')
flow('f-w-pot-bld', 'pipe-network', 'buildings', W, 'drinking water', a['pot_to_bld'], 'Drinking water mains to buildings', '64 L/person/day: bathing, basins, kitchen, other')
flow('f-w-rec-net', 'reclaimed-tanks', 'pipe-network', W, 'reclaimed water', a['rec_to_net'], 'Reclaimed tanks to reclaimed water mains', 'building use / (1 - 3 % leakage) plus irrigation and deck washing')
flow('f-w-rec-bld', 'pipe-network', 'buildings', W, 'reclaimed water', a['rec_to_bld'], 'Reclaimed water mains to buildings', '36 L/person/day: toilets, laundry, cleaning')
flow('f-w-irrigation', 'pipe-network', 'rain-gardens', W, 'reclaimed water for irrigation and deck washing', a['irrigation'] + a['wash'], 'Reclaimed water mains to gardens and deck',
     '%.0f m3 irrigation when soil water falls below 40 %%, %.0f m3 deck washing on dry days' % (a['irrigation'], a['wash']))
exch('w-pipe-leak', 'pipe-network', 'outflow', W, 'pipe leakage drained to the harbour', a['pot_leak'] + a['rec_leak'], '3 % of water entering each network (ASSUMPTION)')
flow('f-w-wastewater', 'buildings', 'reclamation-plant', W, 'wastewater', a['wastewater'], 'Buildings to sewers', '90 % of delivered water (as in the energy design)')
exch('w-buildings-consumed', 'buildings', 'outflow', W, 'water evaporated, drunk or carried out of buildings', a['consumed'], '10 % of delivered water (ASSUMPTION)')
flow('f-w-mbr-permeate', 'reclamation-plant', 'reclaimed-tanks', W, 'reclaimed water', a['permeate'], 'Reclamation plant to reclaimed tanks', 'plant inflow minus water in sludge')
exch('w-sludge-water', 'reclamation-plant', 'outflow', W, 'water in dewatered sludge cake', a['sludge_water'], '0.25 kg dry solids per m3 at 20 % solids (ASSUMPTION); cake leaves with the solid waste')
flow('f-w-export', 'reclaimed-tanks', 'port-reclaimed-main', W, 'reclaimed water sent to shore', a['export'], 'Reclaimed tanks to North Port main',
     'design choice: %.0f m3/day, 20 %% of city demand, every day' % D['export_m3d'])
flow('f-w-surplus', 'reclaimed-tanks', 'outfall', W, 'surplus reclaimed water', a['surplus'], 'Reclaimed tanks to outfall', 'what is left after building use, irrigation and export; dilutes the brine')
exch('w-outfall', 'outfall', 'outflow', W, 'blended brine and reclaimed water discharged to the harbour', a['outfall'], 'brine plus surplus; %.1f kg/m3 salt' % k['outfall_salinity'])
exch('w-rain-deck', 'rain-gardens', 'inflow', W, 'rain on the gardens and open deck', a['rain_deck'], '%.1f mm on %d m2' % (k['rain_mm'], P['garden_m2'] + P['hard_m2']))
exch('w-deck-loss', 'rain-gardens', 'outflow', W, 'evaporation from wet paving', a['deck_loss'], 'first 1 mm of each rain day, 10 % of the rest, and all washing water (ASSUMPTION)')
exch('w-garden-et', 'rain-gardens', 'outflow', W, 'evapotranspiration from the rain gardens', a['garden_et'], 'crop factor 0.8 x Makkink reference evapotranspiration, limited by soil water; %.0f mm' % k['garden_et_mm'])
exch('w-garden-drain', 'rain-gardens', 'outflow', W, 'soil-filtered drainage to the harbour', a['garden_filtered'], 'water above soil capacity, passed through the planted soil')

# ---------------- salt ----------------
exch('s-sea-intake', 'seawater-intake', 'inflow', SA, 'salt in seawater drawn', salt['feed'], '34 kg/m3 (ASSUMPTION)')
flow('f-s-sea-feed', 'seawater-intake', 'swro-plant', SA, 'salt in seawater feed', salt['feed'], 'Intake to reverse osmosis (salt)', '34 kg/m3 (ASSUMPTION)')
flow('f-s-permeate', 'swro-plant', 'potable-works', SA, 'salt in desalinated water', salt['permeate'], 'Reverse osmosis to drinking water works (salt)', '0.3 kg/m3 (ASSUMPTION)')
flow('f-s-brine', 'swro-plant', 'outfall', SA, 'salt in brine', salt['brine'], 'Reverse osmosis to outfall (salt)', 'salt in feed minus salt in desalinated water')
flow('f-s-surplus', 'reclaimed-tanks', 'outfall', SA, 'salt in surplus reclaimed water', salt['surplus'], 'Reclaimed tanks to outfall (salt)', '0.5 kg/m3 (ASSUMPTION)')
exch('s-outfall', 'outfall', 'outflow', SA, 'salt discharged to the harbour', salt['outfall'], 'brine salt plus surplus reclaimed water salt')

# ---------------- electricity ----------------
for key, dst, q, nm, note in (
        ('swro', 'swro-plant', 'desalination electricity', 'Switchgear to reverse osmosis', '3.5 kWh per m3 desalinated, intake pumps and pretreatment included'),
        ('potable_works', 'potable-works', 'drinking water works electricity', 'Switchgear to drinking water works', '0.30 kWh per m3 of rain filtered and 0.15 kWh per m3 pumped into the mains (ASSUMPTION)'),
        ('reclamation', 'reclamation-plant', 'wastewater treatment electricity', 'Switchgear to reclamation plant', '0.76 kWh/m3 membrane bioreactor plus 0.10 kWh/m3 sewage lift'),
        ('reclaimed_station', 'reclaimed-tanks', 'reclaimed water pumping and disinfection electricity', 'Switchgear to reclaimed water station',
         '0.20 kWh per m3 into the mains and 0.20 kWh per m3 pumped to shore (ASSUMPTION)')):
    flow('f-e-' + dst, 'switchgear', dst, EL, q, el[key], nm, note)
    exch('e-' + dst + '-use', dst, 'outflow', EL, 'electricity dissipated as heat and pressure loss', el[key], 'all end-use electricity ends as low-grade heat or pressure loss')

# ---------------- containment and boundary ----------------
for t in twins:
    if t['_onsite'] and t['$dtId'] != PFX + 'platforms':
        rels.append({'$relationshipId': PFX + 'in-' + t['$dtId'][len(PFX):], '$sourceId': PFX + 'platforms',
                     '$targetId': t['$dtId'], '$relationshipName': 'spatiallyContains'})
rels.append({'$relationshipId': PFX + 'bounded', '$sourceId': PFX + 'platforms', '$targetId': PFX + 'boundary', '$relationshipName': 'boundedBy'})
onsite = {t['$dtId'] for t in twins if t['_onsite']}
boundary = {'$dtId': PFX + 'boundary', '$metadata': {'$model': NS + 'SpatiotemporalBoundary;2'},
            'spaceExtent': 'the 6.3 ha of floating platforms in Busan North Port, hull to rooftop; the harbour water, the Busan city water main and the North Port reclaimed water main are outside',
            'period': PERIOD, 'isEnvironment': True,
            'boundarySystemDefinition': {'water': {'flowUnit': 'm3/year', 'stockUnit': 'm3', 'flowToStockFactor': 1.0}},
            'stockIds': {s: True for s in stock_meta},
            'flowIds': {f: True for f, m in flow_meta.items() if m['source'] in onsite or m['target'] in onsite}}
for t in twins: t.pop('_onsite')
graph = {'digitalTwinsFileInfo': {'fileVersion': '1.0.0'}, 'digitalTwinsModels': MODELS,
         'digitalTwinsGraph': {'digitalTwins': [boundary] + twins, 'relationships': rels}}
json.dump(graph, open(os.path.join(HERE, 'graph.json'), 'w'), indent=1)

# ---------------- ledger ----------------
budget = R['energy_budget_mwh']
sel = R['selection']; sens = R['sensitivity']; cut = R['cutoff_72h']; cuts = R['cutoff_72h_stress_year']; sp = R['space']
dilution = (k['outfall_salinity'] - P['sea_salt']) / (0.05 * P['sea_salt'])
dilution_brine = (k['brine_salinity'] - P['sea_salt']) / (0.05 * P['sea_salt'])
ledger = {
    'title': 'Floating city run 2: water ledger',
    'brief': 'Design a net-positive water system for this city (a floating city occupying 6.3 hectares and supporting 12,000 people).',
    'idPrefix': PFX, 'period': PERIOD,
    'setting': 'ASSUMPTION carried over from the energy design: moored in Busan North Port, Korea, bridged to shore. Roof area, canopy area, people and the 100 L/person/day demand are the energy design\'s.',
    'systemUnits': {W: {'flow': 'm3/year', 'stock': 'm3', 'note': 'all water qualities by volume; mixing volumes are added, density differences under 3 % are ignored'},
                    SA: {'flow': 't/year', 'stock': 't', 'note': 'dissolved salt; no stock; tracked only around desalination and the outfall'},
                    EL: {'flow': 'MWh/year', 'stock': 'MWh', 'note': 'no stock in this system'}},
    'conversions': [
        'Every water asset: inflows - outflows = closing stock - opening stock, in m3 over the year.',
        'Reverse osmosis: seawater feed = desalinated water / 0.45; brine = feed - desalinated water; salt in feed = salt in desalinated water + salt in brine.',
        'Buildings: wastewater = 90 % of delivered water; the rest leaves as vapour, in people and in goods.',
        'Electricity: each plant\'s electricity ends as heat or pressure loss through one boundary exchange.'],
    'goalsAndKpis': [
        dict(id='K1', goal='net-positive water', definition='reclaimed water delivered to the mainland for use there minus city mains water drawn from the mainland, over the year. Seawater and rain are not counted as mainland freshwater.',
             target='> 0; design target >= +10 % of water delivered to buildings', value=r3(k['net_mainland']), unit='m3/year', percentOfDelivered=r3(k['net_pct']), status='pass',
             dependsOn='an on-shore user taking 240 m3/day of reclaimed water every day (ASSUMPTION, see unresolved fc2w-u-offtake)',
             note='the two sides differ in quality: the export is non-drinking reclaimed water, the import is drinking water; K1 compares volumes'),
        dict(id='K2', goal='net-positive in a hard year', definition='K1 with rain -35 %, demand +10 % and the seawater intake shut for 20 days', target='> 0',
             value=r3(SK['net_mainland']), unit='m3/year', percentOfDelivered=r3(SK['net_pct']), status='pass'),
        dict(id='K3', goal='self-supply', definition='share of water put into the two pipe networks that does not come from the city mains', target='>= 99 %',
             value=r3(k['self_supply_pct']), unit='%', stressYear=r3(SK['self_supply_pct']), status='pass' if k['self_supply_pct'] >= 99 else 'fail',
             note='the hard year gives %.1f %%, below the target' % SK['self_supply_pct']),
        dict(id='K4', goal='no unmet drinking water', definition='drinking water demand not supplied, typical and hard year', target='0 m3',
             value=r3(a['unmet_potable']), stressYear=r3(S['annual']['unmet_potable']), unit='m3/year', status='pass'),
        dict(id='K5', goal='72-hour cut-off', definition='seawater intake and bridge mains both shut, no rain counted: reservoirs carry full drinking water demand for 72 h from any day of the year',
             target='margin >= 0 m3', value=r3(cut['margin_m3']), stressYear=r3(cuts['margin_m3']), unit='m3', status='pass' if cut['pass'] and cuts['pass'] else 'fail'),
        dict(id='K6', goal='stay inside the electricity fixed in the energy design', definition='electricity used by all water plant against the 1,394.6 MWh/year the energy design gave its water plant',
             target='<= %.1f MWh/year' % budget, value=r3(el['total']), stressYear=r3(S['electricity']['total']), unit='MWh/year', status='pass',
             note='the hard year needs %.1f MWh, %.1f MWh over; the energy design\'s poor-year surplus is 838 MWh' % (S['electricity']['total'], S['electricity']['total'] - budget)),
        dict(id='K7', goal='water used more than once', definition='share of treated wastewater that is reused in the city or on shore', target='>= 50 %',
             value=r3(k['wastewater_put_to_use_pct']), unit='%', reclaimedShareOfDeliveredPct=r3(k['reclaimed_share_pct']), status='pass'),
        dict(id='K8', goal='rain put to use and cleaned', definition='share of roof runoff used as drinking water; share of deck runoff filtered through rain gardens before the harbour',
             target='>= 70 % and >= 90 %', value=r3(k['roof_runoff_harvested_pct']), deckRunoffFilteredPct=r3(k['deck_runoff_filtered_pct']), unit='%', status='pass',
             note='deck filtering is checked on daily totals only; short intense bursts are not modelled'),
        dict(id='K9', goal='harbour salinity', definition='salt concentration of the blended outfall; a science panel for California recommends no more than 5 % above background 100 m from the outfall (S3)',
             value=r3(k['outfall_salinity']), unit='kg/m3', brineBeforeBlending=r3(k['brine_salinity']), dilutionNeededBlended=r3(dilution), dilutionNeededBrineAlone=r3(dilution_brine),
             status='untested', note='blending cuts the dilution the diffuser must achieve from %.1f to %.1f times; the diffuser and harbour mixing are not modelled' % (dilution_brine, dilution)),
        dict(id='K10', goal='public acceptance and health (qualitative)', criterion='no drinking water is made from wastewater; reclaimed water serves only toilets, laundry, cleaning, irrigation and shore users; drinking and reclaimed pipes are separate',
             evidence='design rule applied in the option scan; Korean law and residents\' acceptance of reclaimed water for laundry were not checked', status='criterion met by design; acceptance untested'),
        dict(id='K11', goal='nutrients and pathogens to the harbour', criterion='nitrogen, phosphorus and pathogen loads in the surplus reclaimed water and cistern overflow', status='not modelled')],
    'design': {
        'summary': 'Drinking water from roof rain and seawater reverse osmosis; all wastewater treated in a membrane bioreactor; reclaimed water for toilets, laundry, cleaning and irrigation through a second pipe network; 240 m3/day of reclaimed water piped to shore; the remaining reclaimed water dilutes the brine at the outfall; rain gardens filter deck runoff; city mains only as back-up.',
        'capacities': {
            PFX + 'roof-catchment': {'area': '%d m2 roofs + %d m2 canopies' % (P['roof_m2'], P['canopy_m2'])},
            PFX + 'rain-cistern': {'volume': '%d m3' % C},
            PFX + 'swro-plant': {'installed': '%d m3/day in three trains' % sz['swro_installed_m3d'], 'firm': '%d m3/day with one train out' % sz['swro_firm_m3d'],
                                 'recovery': '45 %', 'peakDaySimulated': '%.0f m3' % k['max_swro_day'], 'sizing': 'peak-day drinking water demand (season 1.08 x peak day 1.2) / 0.97'},
            PFX + 'potable-works': {'rainFiltration': '%d m3/day' % P['uf_cap_m3d']},
            PFX + 'potable-reservoirs': {'volume': '%d m3' % V, 'sizing': 'smallest 100 m3 step passing the 72 h cut-off in the typical and the hard year'},
            PFX + 'reclamation-plant': {'capacity': '%d m3/day' % sz['mbr_m3d'], 'peakDaySimulated': '%.0f m3' % k['max_mbr_day']},
            PFX + 'reclaimed-tanks': {'volume': '%d m3' % RT, 'exportPumps': '%.0f m3/day' % D['export_m3d']},
            PFX + 'rain-gardens': {'planted': '%d m2' % P['garden_m2'], 'paved': '%d m2' % P['hard_m2'], 'soilWater': '100 mm', 'dailyFilterCapacity': '300 mm (ASSUMPTION)'},
            PFX + 'busan-mains': {'connection': '%d m3/day' % P['mains_cap_m3d']}},
        'endUsesLitresPerPersonDay': {'drinkingWater': {'bathing': P['use_bathing'], 'basins': P['use_basins'], 'kitchen and drinking': P['use_kitchen'], 'shops and services': P['use_other_potable']},
                                      'reclaimedWater': {'toilets': P['use_toilets'], 'laundry': P['use_laundry'], 'cleaning': P['use_cleaning']}},
        'areas': R['areas'], 'space': {x: r3(v) for x, v in sp.items()},
        'electricityMWh': {x: r3(v) for x, v in el.items()},
        'selection': sel,
        'monthly': [{x: r3(v) for x, v in m.items()} for m in R['monthly']]},
    'stocks': stock_meta, 'flows': flow_meta, 'boundaryExchanges': exch_meta,
    'offsiteRecords': [],
    'unresolved': [
        dict(id='fc2w-u-offtake', asset=PFX + 'port-reclaimed-main', direction='outflow', system=W, quantity='reclaimed water actually used on shore', unit='m3/year',
             reason='no user or demand survey; K1 rests on 240 m3/day being taken every day. Without it the city is net-negative by the mains back-up alone (%.0f m3/year)' % sens['no_shore_offtake']['net_m3']),
        dict(id='fc2w-u-mains-upstream', asset=PFX + 'busan-mains', direction='inflow', system=W, quantity='water entering the city main upstream', unit='m3/year',
             reason='the mainland network is outside the model, so this off-site twin\'s balance is not closed'),
        dict(id='fc2w-u-garden-overflow', asset=PFX + 'rain-gardens', direction='outflow', system=W, quantity='unfiltered overflow in intense bursts', unit='m3/year',
             reason='the daily simulation gives none (no day exceeds 300 mm over the gardens); sub-daily storms need a storm model, so the filtered share is incomplete'),
        dict(id='fc2w-u-salt-downstream', asset=PFX + 'potable-works', direction='outflow', system=SA, quantity='salt carried on through reservoirs, buildings, the reclamation plant and the reclaimed tanks', unit='t/year',
             reason='salts added by remineralisation and by use are not estimated; the salt balance closes only on the intake, the reverse osmosis plant and the outfall'),
        dict(id='fc2w-u-nutrients', asset=PFX + 'outfall', direction='outflow', system='nitrogen and phosphorus', quantity='nutrient load discharged', unit='t/year',
             reason='no treatment process model; K11 is incomplete'),
        dict(id='fc2w-u-switchgear-supply', asset=PFX + 'switchgear', direction='inflow', system=EL, quantity='electricity arriving at the switchgear', unit='MWh/year',
             reason='generation belongs to the energy design (../energy); the switchgear balance is closed there, not here'),
        dict(id='fc2w-u-heat-pump-seawater', asset=PFX + 'outfall', direction='inflow', system=W, quantity='seawater returned by the energy centre heat pumps, which could dilute the brine further', unit='m3/year',
             reason='the energy design records heat, not seawater flow; left for the integrated model'),
        dict(id='fc2w-u-hot-water', asset=PFX + 'buildings', direction='inflow', system='heat', quantity='heat in hot water and heat recoverable from wastewater', unit='MWh/year',
             reason='hot water heat is in the energy design; wastewater heat recovery was not assessed')],
    'schemaLimitations': [
        'Capacities, peak daily flows and concentrations have no field in the model; they are in design.capacities and in each flow\'s basis.',
        'A relationship carries one system, so water and its salt run on separate flowsTo links between the same assets.',
        'boundaryExchange carries a single value; opening and closing stock times are in the ledger, not the graph.',
        'The switchgear is an energy-design asset repeated here under a water ID so the graph imports on its own; an integrated model should merge FC2W-switchgear into FC2E-switchgear.',
        'The simulated garden overflow is zero; it is left out of the graph and recorded under unresolved rather than exported as a zero.',
        'Stocks of materials built into the infrastructure (membranes, tanks, pipes) are outside this single-system water model.'],
    'assumptions': [
        dict(item='demand', value='100 L/person/day delivered to buildings, 438,000 m3/year', type='assumption', source='energy design',
             note='Korean homes meter 166 L/person/day (S2). At that level the city is net-positive by only %.1f %% and draws %.0f m3 of mains water, because the plant is sized for 100 L' % (
                 sens['demand_at_korean_metered_166_L']['net_pct'], sens['demand_at_korean_metered_166_L']['mains_m3'])),
        dict(item='end uses', value='64 L drinking water, 36 L reclaimed water per person per day', type='assumption', source='S2 shares (toilet 25 %, laundry 20 %) scaled for efficient fixtures'),
        dict(item='rain', value='1,576.7 mm/year, 99 rain days, monthly normals', type='evidence', source='S1', note='daily depths are synthetic (gamma, fixed seed) scaled to each monthly normal'),
        dict(item='evapotranspiration', value='%.0f mm/year reference (Makkink)' % k['et0_mm'], type='calculation', note='from the energy design\'s monthly irradiation and air temperature'),
        dict(item='roof runoff', value='first 1 mm lost, 90 %% of the rest; realised coefficient %.2f' % k['roof_runoff_coef'], type='assumption'),
        dict(item='desalination', value='45 % recovery; 3.5 kWh/m3; seawater 34 kg/m3; desalinated water 0.3 kg/m3', type='evidence and assumption', source='S4 (energy), recovery and salinities assumed'),
        dict(item='wastewater treatment', value='0.76 kWh/m3 membrane bioreactor + 0.10 lift', type='evidence and assumption', source='S5'),
        dict(item='other electricity', value='rain filtration 0.30, network pumping 0.15, disinfection 0.05, pumping to shore 0.20 kWh/m3', type='assumption', note='pressure boosting inside buildings is counted in building electricity'),
        dict(item='leakage', value='3 % of water entering each network', type='assumption', note='10 % is tested'),
        dict(item='seawater intake closure', value='5 days in August in the typical year, 20 days in the hard year', type='assumption', note='algal bloom, spill or maintenance'),
        dict(item='export to shore', value='240 m3/day (20 % of demand)', type='design choice', note='see unresolved fc2w-u-offtake'),
        dict(item='hard year', value='rain -35 %, demand +10 %, intake shut 20 days', type='assumption'),
        dict(item='ranking cost', value='tank 24 USD/m3/yr, electricity 0.10 USD/kWh, desalination consumables 0.25 USD/m3, rain plant 19,200 USD/yr + 0.05 USD/m3', type='assumption', note='used only to rank options; not a cost estimate'),
        dict(item='space', value='tanks 3 m deep, reverse osmosis 0.15 and bioreactor 0.40 m2 per m3/day', type='assumption')],
    'sources': {
        'S1': 'Korea Meteorological Administration 1991-2020 normals for Busan, as tabulated in the Busan weatherbox: https://wiki.riteme.site/wiki/Template:Busan_weatherbox',
        'S2': 'Kim, Lee, Kim & Jung 2008, End-use analysis of household water by metering, KSCE J. Civil and Environmental Engineering Research 28(5B) 595-601 (165.8 L/person/day; toilet 25 %, washing machine 20 %, kitchen 19 %, bath 16 %, washbasin 10 %): https://koreascience.kr/article/JAKO200830265652194.page',
        'S3': 'Jenkins et al. 2012, Management of brine discharges to coastal waters, SCCWRP Technical Report 694 (5 % salinity rise at 100 m recommended; co-disposal with wastewater among preferred methods): https://www.waterboards.ca.gov/water_issues/programs/ocean/desalination/docs/dpr.pdf',
        'S4': 'Kim et al. 2020, Frontiers in Sustainable Cities, seawater RO energy use (3.5-4.5 kWh/m3), as used in the energy design: https://www.frontiersin.org/journals/sustainable-cities/articles/10.3389/frsc.2020.00009/full',
        'S5': 'Open University membrane bioreactor worked example (0.76 kWh/m3), as used in the energy design: https://www.open.edu/openlearncreate/mod/resource/view.php?id=162554',
        'S6': 'Energy design for the same city: ../energy/ledger.json (water plant electricity FC2E-x-el-water-use 1,394.592 MWh/year; areas, people, climate inputs)'},
    'crossSystem': {
        'energy': {'budgetMWh': budget, 'usedMWh': r3(el['total']), 'headroomMWh': r3(budget - el['total']),
                   'note': 'The energy design assumed half of drinking water would be made from wastewater. This design does not; it stays inside the same electricity by using roof rain and by putting laundry on reclaimed water. Nothing in ../energy was changed.'},
        'waste': 'dewatered sludge cake (about %.0f t/year at 20 %% solids) leaves to the solid waste system, which is not designed here' % (a['sludge_water'] / 0.8)},
    'validation': {
        'physical': 'check.py closes the water balance on every on-site asset and across the boundary, salt on the intake, reverse osmosis plant and outfall, and electricity on each plant; see checks.txt',
        'performanceEvidence': 'realised roof runoff coefficient %.2f; brine %.1f kg/m3 at 45 %% recovery; garden evapotranspiration %.0f mm against %.0f mm reference; %.2f kWh per m3 delivered. No measured site data, vendor model or process simulation was used.' % (
            k['roof_runoff_coef'], k['brine_salinity'], k['garden_et_mm'], k['et0_mm'], k['kwh_per_m3_delivered']),
        'stressYear': dict(definition=R['stress_definition'], net=r3(SK['net_mainland']), netPct=r3(SK['net_pct']), mains=r3(S['annual']['mains']),
                           electricityMWh=r3(S['electricity']['total']), selfSupplyPct=r3(SK['self_supply_pct']), unmetDrinkingWater=r3(S['annual']['unmet_potable'])),
        'cutoff72h': dict(typical=cut, stressYear=cuts),
        'sensitivity': {n: {x: r3(v) for x, v in s.items()} for n, s in sens.items()},
        'spatial': 'water plant and tanks take %.0f m2 of hull (%.1f %% of the platforms) and hold up to %.0f t of water; rain gardens take %.0f m2 of deck. Areas add up to the 63,000 m2 of platforms. Hull layout, buoyancy and trim are not checked.' % (
            sp['hull_total_m2'], sp['hull_share_pct'], sp['stored_water_t_full'], sp['deck_gardens_m2']),
        'socioEconomic': 'cost was used only to rank 54 options; the cheapest feasible option (250 m3 cistern) left under 1 % electricity headroom and was replaced. Law, tariffs, the shore user, residents\' acceptance and operating skills are not assessed.',
        'notDone': ['official DTDL parser validation', 'Azure Digital Twins import', 'hydraulic network model and hourly peaks', 'treatment process and water quality model',
                    'outfall dilution model', 'sub-daily storm model', 'cost estimate', 'hull structure and buoyancy', 'embodied water and materials']}}
json.dump(ledger, open(os.path.join(HERE, 'ledger.json'), 'w'), indent=1)
print('graph: %d twins, %d relationships; ledger: %d stocks, %d flows, %d exchanges' % (
    len(twins) + 1, len(rels), len(stock_meta), len(flow_meta), len(exch_meta)))
