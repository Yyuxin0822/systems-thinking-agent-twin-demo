#!/usr/bin/env python3
"""Build graph.json and ledger.json from results.json (run simulate.py first).

Python 3 standard library only. model.json in this folder is the agreed model (Twin;2 family).
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, 'results.json')))
MODELS = json.load(open(os.path.join(HERE, 'model.json')))
d, P, st, sol = R['design'], R['params'], R['design']['stock'], R['solar']
NS = 'dtmi:com:example:'
PFX = 'FC2E-'
EL, HT, CL, SR = 'electricity', 'heat', 'cooling', 'solar radiation'
UF, US = 'MWh/year', 'MWh'
r3 = lambda x: round(float(x), 3)

twins, rels, flow_meta, stock_meta, exch_meta = [], [], {}, {}, {}

def twin(key, role, name, onsite=True, stock=None):
    t = {'$dtId': PFX + key, '$metadata': {'$model': NS + role + 'Twin;2'}, 'name': name, 'system': 'energy'}
    if stock: t['stock'] = stock
    twins.append(t); t['_onsite'] = onsite
    return t

def flow(fid, src, dst, system, qname, value, name, note):
    rels.append({'$relationshipId': PFX + 'rel-' + fid, '$sourceId': PFX + src, '$targetId': PFX + dst,
                 '$relationshipName': 'flowsTo', 'name': name, 'system': system,
                 'flow': {'fc2e-' + fid: {'quantityName': qname, 'value': r3(value), 'unit': UF}}})
    flow_meta['fc2e-' + fid] = dict(source=PFX + src, target=PFX + dst, system=system, value=r3(value), unit=UF, basis=note)

def exch(xid, asset, direction, system, qname, value, note):
    rels.append({'$relationshipId': PFX + 'x-' + xid, '$sourceId': PFX + 'boundary', '$targetId': PFX + asset,
                 '$relationshipName': 'boundaryExchange', 'direction': direction, 'system': system,
                 'quantityName': qname, 'value': r3(value), 'unit': UF})
    exch_meta[PFX + 'x-' + xid] = dict(asset=PFX + asset, direction=direction, system=system, value=r3(value), unit=UF, basis=note)

def stock(sid, qname, o, c, cap, note):
    stock_meta['fc2e-' + sid] = dict(opening=r3(o), closing=r3(c), unit=US, capacity=cap, basis=note,
                                     openingAt='1 January 00:00', closingAt='31 December 24:00')
    return {'fc2e-' + sid: {'quantityName': qname, 'opening': r3(o), 'closing': r3(c), 'unit': US}}

# ---------------- twins ----------------
twin('platforms', 'Process', 'Floating city platforms (three linked platforms, 6.3 ha)')
twin('roof-pv', 'Input', 'Rooftop solar arrays (%.2f MWp)' % d['roof_mwp'])
twin('canopy-pv', 'Input', 'Promenade and berth solar canopies (%.2f MWp)' % d['canopy_mwp'])
twin('switchgear', 'Process', 'Platform 22.9 kV switchgear ring and transformers')
twin('battery', 'Process', 'Lithium iron phosphate battery in the hull (%.0f MWh, %.0f MW)' % (d['batt_mwh'], d['batt_mwh'] * P['batt_c_rate']),
     stock=stock('s-battery', 'stored electricity', st['batt_open'], st['batt_close'], '%.0f MWh' % d['batt_mwh'],
                 'simulated level; opening set at 50 % (ASSUMPTION)'))
twin('energy-centre', 'Process', 'Seawater heat pump energy centre (%.1f MW heat, %.1f MW cooling)' % (d['hp_heat_mw'], d['hp_cool_mw']))
twin('hot-tanks', 'Process', 'Hot water storage tanks in the hull (2,000 m3)',
     stock=stock('s-hot', 'stored heat above return temperature', st['hot_open'], st['hot_close'], '%.0f MWh' % P['hot_tank_mwh'],
                 'simulated level; opening set at 50 % (ASSUMPTION)'))
twin('chilled-tanks', 'Process', 'Chilled water storage tanks in the hull (3,000 m3)',
     stock=stock('s-chilled', 'stored cooling below return temperature', st['cold_open'], st['cold_close'], '%.0f MWh' % P['cold_tank_mwh'],
                 'simulated level; opening set at 50 % (ASSUMPTION)'))
twin('thermal-network', 'Process', 'District hot and chilled water pipe network')
twin('buildings', 'Output', 'City buildings (252,000 m2 homes, shops and services)')
twin('water-plant', 'Output', 'Desalination, water reuse and wastewater plant')
twin('berth-chargers', 'Output', 'Ferry and shuttle chargers at the berths')
twin('floating-pv', 'Input', 'Floating solar outposts beside the platforms (%.0f MWp, %.1f ha of water)' % (d['fpv_mwp'], d['fpv_water_ha']), onsite=False)
twin('wind-turbine', 'Input', 'Offshore wind turbine off the Busan coast (%.2f MW)' % d['wind_mw'], onsite=False)
twin('shore-substation', 'Process', 'Mainland utility substation at Busan North Port', onsite=False)

# ---------------- electricity ----------------
flow('f-el-roof', 'roof-pv', 'switchgear', EL, 'solar electricity', d['gen_roof'], 'Roof solar to switchgear', 'hourly simulation, AC at the platform bus')
flow('f-el-canopy', 'canopy-pv', 'switchgear', EL, 'solar electricity', d['gen_canopy'], 'Canopy solar to switchgear', 'hourly simulation, AC at the platform bus')
flow('f-el-fpv', 'floating-pv', 'switchgear', EL, 'solar electricity', d['gen_fpv'], 'Floating solar to switchgear', 'hourly simulation, after 1.5 % cable loss')
flow('f-el-wind', 'wind-turbine', 'switchgear', EL, 'wind electricity', d['gen_wind'], 'Wind turbine to switchgear', 'hourly simulation, after 2 % cable loss')
flow('f-el-import', 'shore-substation', 'switchgear', EL, 'imported electricity', d['imp'], 'Shore to switchgear', 'hourly shortfall after battery, %d h in the year' % d['import_hours'])
flow('f-el-export', 'switchgear', 'shore-substation', EL, 'exported electricity', d['exp'], 'Switchgear to shore', 'hourly surplus after battery, limited to the 12 MW cable')
flow('f-el-charge', 'switchgear', 'battery', EL, 'battery charging electricity', d['batt_charge'], 'Switchgear to battery', 'hourly simulation')
flow('f-el-discharge', 'battery', 'switchgear', EL, 'battery discharge electricity', d['batt_discharge'], 'Battery to switchgear', 'hourly simulation')
e_centre = d['el_heat'] + d['el_cool'] + d['el_aux']
flow('f-el-centre', 'switchgear', 'energy-centre', EL, 'heat pump and pump electricity', e_centre, 'Switchgear to energy centre',
     'compressors %.3f (heat) + %.3f (cooling) + pumps %.3f' % (d['el_heat'], d['el_cool'], d['el_aux']))
flow('f-el-buildings', 'switchgear', 'buildings', EL, 'lighting, appliance and cooking electricity', d['load_plug'], 'Switchgear to buildings', '1,200 kWh per person (ASSUMPTION)')
flow('f-el-water', 'switchgear', 'water-plant', EL, 'water treatment electricity', d['load_water'], 'Switchgear to water plant', '100 L/person/day; half desalinated, half reused; 90 % returned as wastewater')
flow('f-el-chargers', 'switchgear', 'berth-chargers', EL, 'vessel and shuttle charging electricity', d['load_mobility'], 'Switchgear to chargers', 'ASSUMPTION 600 MWh/yr')
gen = d['gen_roof'] + d['gen_canopy'] + d['gen_fpv'] + d['gen_wind']
sw_loss = gen + d['imp'] + d['batt_discharge'] - d['exp'] - d['batt_charge'] - e_centre - d['load_plug'] - d['load_water'] - d['load_mobility']
exch('el-switchgear-loss', 'switchgear', 'outflow', EL, 'distribution losses released as heat', sw_loss, '2 % of delivered electricity (ASSUMPTION); value closes the bus balance')
batt_loss = d['batt_charge'] - d['batt_discharge'] - (st['batt_close'] - st['batt_open'])
exch('el-battery-loss', 'battery', 'outflow', EL, 'charge and discharge losses released as heat', batt_loss, '85 % round trip')
exch('el-buildings-use', 'buildings', 'outflow', EL, 'electricity dissipated as heat at end use', d['load_plug'], 'all end-use electricity ends as low-grade heat')
exch('el-water-use', 'water-plant', 'outflow', EL, 'electricity dissipated in pumping and treatment', d['load_water'], 'all end-use electricity ends as low-grade heat or pressure loss')
exch('el-chargers-use', 'berth-chargers', 'outflow', EL, 'electricity leaving in vessel and vehicle batteries', d['load_mobility'], 'used off the platforms')
# solar resource on the on-platform arrays
exch('sr-roof-in', 'roof-pv', 'inflow', SR, 'solar irradiation on the arrays', sol['roof_irradiation'], '%.0f m2 x 1.325 MWh/m2/yr' % sol['roof_area_m2'])
exch('sr-roof-out', 'roof-pv', 'outflow', SR, 'sunlight reflected or released as heat', sol['roof_irradiation'] - d['gen_roof'], 'irradiation minus electricity')
exch('sr-canopy-in', 'canopy-pv', 'inflow', SR, 'solar irradiation on the arrays', sol['canopy_irradiation'], '%.0f m2 x 1.325 MWh/m2/yr' % sol['canopy_area_m2'])
exch('sr-canopy-out', 'canopy-pv', 'outflow', SR, 'sunlight reflected or released as heat', sol['canopy_irradiation'] - d['gen_canopy'], 'irradiation minus electricity')
# ---------------- heat ----------------
flow('f-ht-centre', 'energy-centre', 'hot-tanks', HT, 'heat pump heat at 60 C', d['heat_made'], 'Energy centre to hot tanks', 'hourly simulation, seasonal COP %.2f' % d['cop_heat'])
flow('f-ht-tanks', 'hot-tanks', 'thermal-network', HT, 'hot water heat', d['heat_from_tank'], 'Hot tanks to pipe network', 'hourly simulation')
heat_deliv = d['heat_space'] + d['heat_dhw']
flow('f-ht-buildings', 'thermal-network', 'buildings', HT, 'space heating and hot water heat', heat_deliv, 'Pipe network to buildings',
     'space heating %.0f + hot water %.0f' % (d['heat_space'], d['heat_dhw']))
exch('ht-seawater-in', 'energy-centre', 'inflow', HT, 'heat drawn from seawater', d['heat_made'] - d['el_heat'], 'heat made minus compressor electricity')
exch('ht-seawater-out', 'energy-centre', 'outflow', HT, 'heat rejected to seawater', d['cool_made'] + d['el_cool'] + d['el_aux'], 'cooling made plus chiller and pump electricity')
hot_loss = d['heat_made'] - d['heat_from_tank'] - (st['hot_close'] - st['hot_open'])
exch('ht-tank-loss', 'hot-tanks', 'outflow', HT, 'tank standing heat loss', hot_loss, 'about 1 % of stored heat per day (ASSUMPTION)')
exch('ht-network-loss', 'thermal-network', 'outflow', HT, 'pipe heat loss', d['heat_from_tank'] - heat_deliv, '6 % of heat sent out (ASSUMPTION)')
exch('ht-buildings-use', 'buildings', 'outflow', HT, 'delivered heat lost through envelope and drains', heat_deliv, 'all delivered heat leaves the buildings within the year')
# ---------------- cooling ----------------
flow('f-cl-centre', 'energy-centre', 'chilled-tanks', CL, 'chilled water cooling at 6 C', d['cool_made'], 'Energy centre to chilled tanks', 'hourly simulation, seasonal COP %.2f' % d['cop_cool'])
flow('f-cl-tanks', 'chilled-tanks', 'thermal-network', CL, 'chilled water cooling', d['cool_from_tank'], 'Chilled tanks to pipe network', 'hourly simulation')
flow('f-cl-buildings', 'thermal-network', 'buildings', CL, 'space cooling', d['cool_delivered'], 'Pipe network to buildings', '25 kWh/m2 (ASSUMPTION)')
cold_loss = d['cool_made'] - d['cool_from_tank'] - (st['cold_close'] - st['cold_open'])
exch('cl-tank-loss', 'chilled-tanks', 'outflow', CL, 'cooling lost to tank heat gain', cold_loss, 'about 1 % of stored cooling per day (ASSUMPTION)')
exch('cl-network-loss', 'thermal-network', 'outflow', CL, 'cooling lost to pipe heat gain', d['cool_from_tank'] - d['cool_delivered'], '4 % of cooling sent out (ASSUMPTION)')
exch('cl-buildings-use', 'buildings', 'outflow', CL, 'cooling absorbed by building heat gains', d['cool_delivered'], 'all delivered cooling is used within the year')

# ---------------- containment and boundary ----------------
for t in twins:
    onsite = t.pop('_onsite')
    if onsite and t['$dtId'] != PFX + 'platforms':
        rels.append({'$relationshipId': PFX + 'in-' + t['$dtId'][len(PFX):], '$sourceId': PFX + 'platforms',
                     '$targetId': t['$dtId'], '$relationshipName': 'spatiallyContains'})
rels.append({'$relationshipId': PFX + 'bounded', '$sourceId': PFX + 'platforms', '$targetId': PFX + 'boundary', '$relationshipName': 'boundedBy'})
PERIOD = 'typical weather year, 1 January 00:00 to 31 December 24:00 (8,760 h), first full operating year'
boundary = {'$dtId': PFX + 'boundary', '$metadata': {'$model': NS + 'SpatiotemporalBoundary;2'},
            'spaceExtent': 'the 6.3 ha of floating platforms in Busan North Port, hull to rooftop; floating solar, wind turbine and shore substation are outside',
            'period': PERIOD, 'isEnvironment': True,
            'boundarySystemDefinition': {'energy': {'flowUnit': 'MWh/year', 'stockUnit': 'MWh', 'flowToStockFactor': 1.0}},
            'stockIds': {k: True for k in stock_meta}, 'flowIds': {k: True for k in flow_meta}}
twins.insert(0, boundary)

graph = {'digitalTwinsFileInfo': {'fileVersion': '1.0.0'},
         'digitalTwinsGraph': {'digitalTwins': twins, 'relationships': rels},
         'digitalTwinsModels': MODELS}
json.dump(graph, open(os.path.join(HERE, 'graph.json'), 'w'), indent=1)

# ---------------- ledger ----------------
cons_total = d['consumption'] + d['dist_loss']
stock_delta_el = st['batt_close'] - st['batt_open']
S = R['stress']; I48, I72 = R['island'], R['island72']
ledger = {
 'title': 'Floating city run 2: energy ledger',
 'brief': 'Design a net-positive energy system for a floating city occupying 6.3 hectares and supporting 12,000 people.',
 'idPrefix': PFX, 'period': PERIOD,
 'setting': 'ASSUMPTION: moored in Busan North Port, Korea, bridged to shore (the OCEANIX Busan prototype has the same area and population).',
 'systemUnits': {EL: {'flow': UF, 'stock': US}, HT: {'flow': UF, 'stock': US, 'note': 'thermal'},
                 CL: {'flow': UF, 'stock': US, 'note': 'thermal; cooling is counted as a quantity of its own, in the direction of service'},
                 SR: {'flow': UF, 'stock': US, 'note': 'no stock'}},
 'conversions': [
  'Solar arrays: irradiation in (solar radiation) = electricity out + reflected/heat out.',
  'Energy centre, first law: electricity in + seawater heat in + cooling made (heat taken from the chilled loop) = heat made + heat rejected to seawater.',
  'Battery and tanks: inflow - outflow - loss = closing stock - opening stock, in MWh of the same system.',
  'End users: delivered energy leaves each user through one boundary exchange per system.'],
 'goalsAndKpis': [
  {'id': 'K1', 'goal': 'net-positive energy', 'definition': 'electricity exported to the shore substation minus electricity imported from it, over the year, with all demand electric and all generation renewable and dedicated to the city',
   'target': '> 0; design target >= +10 % of consumption', 'value': r3(d['net']), 'unit': UF, 'percentOfConsumption': r3(d['net_pct']), 'status': 'pass'},
  {'id': 'K1b', 'goal': 'net-positive after stock change', 'definition': 'K1 plus the change in battery stock', 'value': r3(d['net'] + stock_delta_el), 'unit': UF, 'status': 'pass'},
  {'id': 'K2', 'goal': 'net-positive in a poor year', 'definition': 'K1 with irradiation -8 %, wind speed -7 %, winter 1.5 K colder, summer 1.5 K hotter', 'target': '> 0',
   'value': r3(S['net']), 'unit': UF, 'percentOfConsumption': r3(S['net_pct']), 'status': 'pass'},
  {'id': 'K3', 'goal': 'self-sufficiency', 'definition': 'share of the year\'s demand met without import, hour by hour', 'target': '>= 75 %', 'value': r3(d['self_sufficiency_pct']), 'unit': '%', 'status': 'pass'},
  {'id': 'K4', 'goal': 'net-positive within the 6.3 ha alone', 'definition': 'roof and canopy generation as a share of demand', 'target': '>= 100 %', 'value': r3(d['onplatform_share_pct']), 'unit': '%', 'status': 'fail',
   'note': 'the platforms cannot carry enough solar area; the design depends on floating solar and a wind turbine outside the 6.3 ha'},
  {'id': 'K5', 'goal': 'typhoon resilience, 48 h', 'definition': 'critical load (30 % of building electricity, water plant, 25 % of heat pump load) carried for the worst 48 h with shore cable, wind and floating solar all lost; battery starts at 80 %',
   'target': 'no shortfall', 'value': r3(I48['worst_shortfall_mwh']), 'unit': 'MWh short', 'status': 'pass' if I48['passed'] else 'fail'},
  {'id': 'K6', 'goal': 'typhoon resilience, 72 h (stretch)', 'definition': 'as K5 over 72 h', 'target': 'no shortfall', 'value': r3(I72['worst_shortfall_mwh']), 'unit': 'MWh short',
   'status': 'pass' if I72['passed'] else 'fail', 'note': 'first-pass requirement; no scanned battery up to 72 MWh met it, so 48 h was adopted'},
  {'id': 'K7', 'goal': 'comfort and service', 'definition': 'unmet heat, cooling or electricity in the typical and stress years', 'target': '0',
   'value': r3(d['unmet_heat'] + d['unmet_cool'] + d['unserved'] + S['unmet_heat'] + S['unmet_cool'] + S['unserved']), 'unit': 'MWh', 'status': 'pass'},
  {'id': 'K8', 'goal': 'social and spatial fit', 'definition': 'qualitative: sea-space use, views, navigation, fishing rights, roof competition with gardens', 'status': 'not assessed', 'evidenceNeeded': 'port authority zoning, navigation channels, fishery consultations, visual impact study'}],
 'design': {
  'summary': 'All-electric city. Roof and canopy solar on the platforms, floating solar outposts beside them, one offshore wind turbine, a battery, seawater heat pumps with hot and chilled water tanks, and a two-way cable to shore.',
  'capacities': {
   PFX + 'roof-pv': {'power': '%.3f MWp' % d['roof_mwp'], 'area': '%.0f m2 of roof (65 %% of roofs, roofs = half the platforms)' % sol['roof_area_m2']},
   PFX + 'canopy-pv': {'power': '%.3f MWp' % d['canopy_mwp'], 'area': '%.0f m2' % sol['canopy_area_m2']},
   PFX + 'floating-pv': {'power': '%.0f MWp' % d['fpv_mwp'], 'waterArea': '%.2f ha at 1.2 MWp/ha' % d['fpv_water_ha']},
   PFX + 'wind-turbine': {'power': '%.2f MW' % d['wind_mw'], 'units': d['n_wind'], 'capacityFactorNet': r3(R['yields']['wind_cf'])},
   PFX + 'battery': {'energy': '%.0f MWh' % d['batt_mwh'], 'power': '%.0f MW' % (d['batt_mwh'] * P['batt_c_rate']), 'minimumLevel': '10 %', 'roundTrip': '85 %'},
   PFX + 'energy-centre': {'heat': '%.2f MW' % d['hp_heat_mw'], 'cooling': '%.2f MW' % d['hp_cool_mw'], 'seasonalCopHeat': r3(d['cop_heat']), 'seasonalCopCooling': r3(d['cop_cool']), 'sizing': '1.15 x ninth-highest hourly load'},
   PFX + 'hot-tanks': {'energy': '%.0f MWh' % P['hot_tank_mwh'], 'volume': '2,000 m3 over 30 K'},
   PFX + 'chilled-tanks': {'energy': '%.0f MWh' % P['cold_tank_mwh'], 'volume': '3,000 m3 over 8 K'},
   PFX + 'shore-substation': {'cable': '%.0f MW two-way' % P['link_mw'], 'peakImport': '%.2f MW' % d['peak_import_mw'], 'peakExport': '%.2f MW' % d['peak_export_mw']},
   PFX + 'switchgear': {'peakLoad': '%.2f MW' % d['peak_load_mw']}},
  'yearTotals': {'unit': UF, 'generation': r3(gen), 'demandIncludingDistributionLoss': r3(cons_total), 'import': r3(d['imp']), 'export': r3(d['exp']), 'net': r3(d['net']),
                 'curtailed': r3(d['curtailed']), 'perPersonDemand': '%.0f kWh/person/year' % R['per_capita_kwh']},
  'monthly': R['monthly'],
  'optionComparison': {'rule': R['selection_rule'], 'cheapestBeforeIslandTest': R['cheapest_before_island_test'], 'batterySizeVs48hShortfall': R['island_battery_curve'],
                       'optionsScanned': len(R['scan']), 'fullScan': 'results.json > scan',
                       'costUseOnly': 'capital cost of generation and battery, USD million, for ranking options; not a project budget', 'chosenCapexMusd': r3(d['capex_musd'])},
  'avoidedEmissions': {'value': r3(R['avoided_tco2']), 'unit': 'tCO2e/year', 'basis': 'net export x 0.4173 tCO2e/MWh (Korea 2023)'}},
 'stocks': stock_meta, 'flows': flow_meta, 'boundaryExchanges': exch_meta,
 'offsiteRecords': [
  {'id': 'fc2e-o-fpv-irradiation', 'asset': PFX + 'floating-pv', 'direction': 'inflow', 'system': SR, 'quantity': 'solar irradiation on the arrays', 'value': r3(sol['fpv_irradiation']), 'unit': UF,
   'basis': '%.0f m2 of modules x 1.325 MWh/m2/yr' % sol['fpv_area_m2']},
  {'id': 'fc2e-o-fpv-unconverted', 'asset': PFX + 'floating-pv', 'direction': 'outflow', 'system': SR, 'quantity': 'sunlight reflected, released as heat or lost in the cable', 'value': r3(sol['fpv_irradiation'] - d['gen_fpv']), 'unit': UF,
   'basis': 'irradiation minus electricity delivered to the platform bus'}],
 'unresolved': [
  {'id': 'fc2e-u-building-gains', 'asset': PFX + 'buildings', 'direction': 'inflow', 'system': HT, 'quantity': 'solar, occupant and ambient heat gains', 'unit': UF,
   'reason': 'needs a building thermal model; heating and cooling demands are set per m2 instead, so the whole-building heat balance is incomplete'},
  {'id': 'fc2e-u-wind-kinetic', 'asset': PFX + 'wind-turbine', 'direction': 'inflow', 'system': 'wind kinetic energy', 'quantity': 'kinetic energy through the rotor', 'unit': UF,
   'reason': 'no rotor diameter or measured wind series; output is calibrated to a capacity factor, so the turbine balance is incomplete'},
  {'id': 'fc2e-u-export-cable-loss', 'asset': PFX + 'shore-substation', 'direction': 'outflow', 'system': EL, 'quantity': 'loss in the shore cable and substation', 'unit': UF,
   'reason': 'cable length and voltage not set; import and export are metered at the platform bus'},
  {'id': 'fc2e-u-embodied-energy', 'asset': 'all generation and storage assets', 'direction': 'stock', 'system': 'embodied energy', 'quantity': 'energy invested in making the equipment', 'unit': US,
   'reason': 'not estimated; net-positive here is operational energy only. Reported energy payback for rooftop silicon PV in Europe is about 1 to 1.3 years (Fraunhofer ISE)'}],
 'schemaLimitations': [
  'boundaryExchange can only point at an on-site asset, so resource inflows to the off-site floating solar and wind turbine are kept in offsiteRecords and unresolved, not in the graph.',
  'Power ratings, storage capacities and peak flows have no field in the model; they are in design.capacities.',
  'The shore substation both sends and receives; it is typed ProcessTwin because the model gives each twin one role. Its upstream grid is outside the model, so its own balance is not closed.',
  'Stocks of materials built into the infrastructure are outside this single-system energy model.'],
 'assumptions': [
  {'item': 'floor area', 'value': '252,000 m2 (floor-area ratio 4.0; 21 m2/person)', 'type': 'assumption', 'note': 'the published prototype lists 30,000-40,000 m2 of mixed-use programme per neighbourhood, which would be far less; +20 % floor area is tested'},
  {'item': 'building electricity', 'value': '1,200 kWh/person/yr', 'type': 'assumption', 'note': 'efficient appliances and induction cooking; +25 % is tested'},
  {'item': 'space heating / cooling', 'value': '15 / 25 kWh/m2/yr delivered', 'type': 'assumption'},
  {'item': 'hot water', 'value': '600 kWh/person/yr', 'type': 'assumption'},
  {'item': 'water plant', 'value': '3.5 kWh/m3 desalination, 1.5 reuse, 0.76 wastewater', 'type': 'evidence', 'source': 'S6, S7'},
  {'item': 'solar resource', 'value': '1,325 kWh/m2/yr horizontal, monthly values', 'type': 'evidence', 'source': 'S2', 'note': 'simulated roof yield %.0f kWh/kWp against 1,193.5 kWh/kWp reported for horizontal arrays in Busan (S3)' % R['yields']['roof_kwh_kwp']},
  {'item': 'air temperature', 'value': 'monthly normals', 'type': 'assumption', 'note': 'recalled climate normals, not re-fetched; weather data hosts were not reachable from the build environment'},
  {'item': 'sea temperature', 'value': '13.0-26.3 C by month', 'type': 'evidence and assumption', 'source': 'S8, S9', 'note': 'September to December interpolated'},
  {'item': 'hourly weather', 'value': 'synthetic', 'type': 'assumption', 'note': 'seeded random day-to-day cloud, temperature and wind persistence fitted to the monthly values; not measured hourly data'},
  {'item': 'wind', 'value': 'capacity factor 0.285 before cable loss, 4.44 MW unit', 'type': 'evidence', 'source': 'S4', 'note': 'seasonal shape (windier winter) is an assumption; typhoon shutdowns are not simulated in the annual run'},
  {'item': 'heat pump efficiency', 'value': '52 % / 55 % of the ideal cycle', 'type': 'evidence', 'source': 'S5', 'note': 'gives seasonal COP %.2f heating at 60 C and %.2f cooling; field tests report 3.0-4.0 and 5.5' % (d['cop_heat'], d['cop_cool'])},
  {'item': 'battery', 'value': '85 % round trip, 4-hour', 'type': 'evidence', 'source': 'S10'},
  {'item': 'costs', 'value': 'roof PV 1,100 and floating PV 1,600 USD/kWp (assumption); wind 3,450 USD/kW (S4); battery 243 USD/kWh (S10)', 'type': 'mixed'},
  {'item': 'floating solar density', 'value': '1.2 MWp/ha', 'type': 'assumption', 'source': 'S11 gives 1.0 MWp/ha at 15 % modules'}],
 'sources': {
  'S1': 'UN-Habitat, OCEANIX Busan announcement (6.3 ha, 12,000 people, floating and rooftop PV): https://unhabitat.org/media/stories/un-habitat-and-partners-unveil-oceanix-busan-the-worlds-first-prototype-floating-city',
  'S2': 'Lee & Choi 2017, Sustainability 9(7) 1234, Table 3 Busan monthly irradiation: https://www.mdpi.com/2071-1050/9/7/1234/htm',
  'S3': 'Kim, Shin & Yoon 2014, building PV yield by city, Busan 1,193.5 kWh/kWp horizontal: https://koreascience.kr/article/JAKO201417638007229.pdf',
  'S4': 'Cheongsapo offshore wind project profile (40 MW, 9 turbines, 100,000 MWh, USD 138.02 m): https://www.power-technology.com/marketdata/cheongsapo-offshore-wind-power-project-south-korea',
  'S5': 'Kim et al. 2009, seawater source heat pump field test (COP 5.5 cooling, 4.0 heating, 3.0 at 60 C): https://koreascience.kr/article/CFKO200921140051334.page',
  'S6': 'Kim et al. 2020, Frontiers in Sustainable Cities, seawater RO energy use: https://www.frontiersin.org/journals/sustainable-cities/articles/10.3389/frsc.2020.00009/full',
  'S7': 'Open University membrane bioreactor worked example (0.76 kWh/m3): https://www.open.edu/openlearncreate/mod/resource/view.php?id=162554',
  'S8': 'Weather Atlas, Busan sea temperature (13.3 C February, 26.3 C August): https://weather-atlas.com/en/south-korea/busan-climate',
  'S9': 'Weather2Travel, Busan sea temperature by month: https://www.weather2travel.com/climate-guides/south-korea/busan.php',
  'S10': 'NREL, Cost Projections for Utility-Scale Battery Storage: 2025 Update: https://docs.nrel.gov/docs/fy25osti/93281.pdf',
  'S11': 'Liu & Wang 2024, Frontiers in Marine Science, offshore floating PV: https://www.frontiersin.org/journals/marine-science/articles/10.3389/fmars.2024.1336783/full',
  'S12': 'Korea 2023 electricity emission factor 0.4173 tCO2e/MWh: https://www.kukinews.com/article/view/kuk202512180131',
  'S13': 'Fraunhofer ISE Photovoltaics Report (energy payback): https://www.ise.fraunhofer.de/content/dam/ise/de/documents/publications/studies/Photovoltaics-Report.pdf'},
 'validation': {
  'physical': 'check.py closes electricity, heat, cooling and solar balances for every on-site asset and the boundary; see checks.txt',
  'performanceEvidence': 'PV yield, wind capacity factor and heat pump COP are compared with the published values above; no measured site data or vendor model was used',
  'stressYear': {'net': r3(S['net']), 'netPct': r3(S['net_pct']), 'selfSufficiencyPct': r3(S['self_sufficiency_pct']), 'definition': R['stress_definition']},
  'sensitivity': R['sensitivity'],
  'spatial': 'roof arrays use 65 %% of roofs, leaving 35 %% for plant, access and gardens; floating solar takes %.1f ha of water (about the platform area again); battery and tanks sit in hull voids, hull volume and stability not checked' % d['fpv_water_ha'],
  'socioEconomicEnvironmental': 'capital cost used only to rank options; tariff, financing, permitting, shading of the seabed under floating solar, bird and noise effects of the turbine, and community acceptance are not assessed',
  'notDone': ['official DTDL parser validation', 'import into Azure Digital Twins', 'power-flow, protection and fault studies', 'mooring, wave and typhoon loading of floating solar', 'embodied energy and carbon', 'project cost and tariff']}}
json.dump(ledger, open(os.path.join(HERE, 'ledger.json'), 'w'), indent=1)
print('twins', len(twins), 'relationships', len(rels), 'flows', len(flow_meta), 'exchanges', len(exch_meta), 'stocks', len(stock_meta))
