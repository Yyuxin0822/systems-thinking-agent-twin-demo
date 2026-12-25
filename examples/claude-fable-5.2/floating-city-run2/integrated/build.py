#!/usr/bin/env python3
"""Merge the five single-system designs of floating-city run 2 into one graph and one ledger.

Reads ../energy, ../water, ../waste, ../food and ../materials (graph.json, ledger.json, results.json) and never
writes to them. Writes graph.json and ledger.json in this folder. Python 3 standard library only.

What the merge does:
  1. joins twins that stand for the same asset in several designs;
  2. removes transfers that two designs both recorded, and placeholders one design used for another's assets;
  3. recomputes the few quantities that change once the designs are connected (see CHANGES below).
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
UP = os.path.dirname(HERE)
SYS = [('energy', 'e', 'FC2E-'), ('water', 'w', 'FC2W-'), ('waste', 's', 'FC2S-'), ('food', 'f', 'FC2F-'), ('materials', 'm', 'FC2M-')]
G = {n: json.load(open(os.path.join(UP, n, 'graph.json'))) for n, _, _ in SYS}
L = {n: json.load(open(os.path.join(UP, n, 'ledger.json'))) for n, _, _ in SYS}
R = {n: json.load(open(os.path.join(UP, n, 'results.json'))) for n, _, _ in SYS}
MODELS = json.load(open(os.path.join(HERE, 'model.json')))
NS = 'dtmi:com:example:'; PFX = 'FC2I-'
r3 = lambda x: round(float(x), 3)
PERIOD = 'typical year, 1 January 00:00 to 31 December 24:00 (365 days), in full operation, with maintenance at long-run average rates'

# ---------------- 1. twins that are one asset ----------------
OWNER = {  # canonical key -> (design that owns the asset, role, name override or None, system label)
    'platforms': ('energy', 'Process', None, 'city'),
    'buildings': ('materials', 'Process', 'City buildings and their contents: homes, restaurants, shops and services (252,000 m2, 12,000 people)', 'city'),
    'switchgear': ('energy', 'Process', None, 'energy'),
    'reclamation-plant': ('water', 'Process', None, 'water'),
    'reclaimed-tanks': ('water', 'Process', None, 'water'),
    'rain-gardens': ('water', 'Process', None, 'water'),
    'biogas-engine': ('waste', 'Process', None, 'waste'),
    'reprocessors': ('materials', 'Output', None, 'materials'),
}
DROP_TWINS = {('energy', 'water-plant'): 'placeholder for the water design\'s plant; replaced by the seawater reverse osmosis plant, drinking water works, reclamation plant and reclaimed water station',
              ('food', 'waste-rooms'): 'placeholder for the waste design\'s digester and transfer station',
              ('materials', 'waste-plant'): 'placeholder for the waste design\'s recovery hall and transfer station'}
MERGED = {}   # canonical key -> list of original twin ids

# ---------------- 2. transfers recorded twice or through a placeholder ----------------
DROP_RELS = {
    'FC2E-rel-f-el-water': 'energy design\'s single allowance for the water plant; replaced by the water design\'s four electricity flows',
    'FC2E-x-el-water-use': 'goes with the allowance above',
    'FC2S-x-m-goods-in': 'the waste design let goods and food appear at the buildings; they now arrive through the food and materials flows',
    'FC2S-x-el-surplus': 'the waste design passed its spare electricity out of its graph; it now stays on the shared switchgear',
    'FC2W-x-w-sludge-water': 'the water in sludge cake now leaves inside the waste design\'s sludge flow to the digester',
    'FC2F-rel-f-waste': 'food waste is already carried by the waste design\'s flows from buildings to the digester and the transfer station',
    'FC2F-rel-fe-waste': 'its food energy is recorded once, as an outflow from the buildings',
    'FC2M-rel-packaging': 'packaging is already carried by the waste design\'s recyclables and general waste flows',
    'FC2M-rel-bales': 'bales are already carried by the waste design\'s flow from the recovery hall to reprocessors',
}

# ---------------- 3. quantities that change once connected ----------------
wa, we = R['water']['design']['annual'], R['water']['design']['electricity']
sa, se, sh = R['waste']['design']['annual'], R['waste']['design']['electricity'], R['waste']['design']['heat']
fd = R['food']['design']; ma = R['materials']['design']['annual']
eg = {k: v for r in G['energy']['digitalTwinsGraph']['relationships'] if r['$relationshipName'] == 'flowsTo' for k, v in r['flow'].items()}
liquor = sa['liquor']                                  # t, taken as m3 of water
food_water = fd['water']['total']
permeate = wa['permeate'] + liquor
surplus = wa['surplus'] - food_water + liquor
salt_surplus = R['water']['params']['recl_salt'] * surplus / 1000.0
outfall_w = wa['brine'] + surplus
outfall_s = R['water']['design']['salt']['brine'] + salt_surplus
e_recl = we['reclamation'] + liquor * (R['water']['params']['e_mbr'] + R['water']['params']['e_lift']) / 1000.0
water_el = we['swro'] + we['potable_works'] + e_recl + we['reclaimed_station']
old_water_allowance = eg['fc2e-f-el-water']['value']
reef = ma['accretion_mwh']
export = (eg['fc2e-f-el-export']['value'] + old_water_allowance - water_el - se['used'] - fd['electricity']['total'] - reef + se['generated'])
heat_surplus = sh['surplus'] - fd['heat']
CHANGES = {  # original relationship id -> (new flow/exchange id suffix, new value, why)
    'FC2E-rel-f-el-export': ('f-el-export', export, 'export after the water, waste, food and reef loads and the biogas engine are put on the switchgear; hourly dispatch was not re-run'),
    'FC2S-x-ht-engine-surplus': ('ht-engine-surplus', heat_surplus, 'spare engine heat left after the greenhouses take theirs'),
    'FC2W-rel-f-w-mbr-permeate': ('f-w-mbr-permeate', permeate, 'reclaimed water after the waste design\'s press liquor is added to the plant inflow (1 t taken as 1 m3)'),
    'FC2W-rel-f-w-surplus': ('f-w-surplus', surplus, 'surplus reclaimed water after irrigation for the food design and the added press liquor'),
    'FC2W-rel-f-s-surplus': ('f-s-surplus', salt_surplus, '0.5 kg/m3 on the new surplus'),
    'FC2W-x-w-outfall': ('w-outfall', outfall_w, 'brine plus the new surplus'),
    'FC2W-x-s-outfall': ('s-outfall', outfall_s, 'brine salt plus the new surplus salt'),
    'FC2W-rel-f-e-reclamation-plant': ('f-e-reclamation-plant', e_recl, '0.86 kWh/m3 on the added press liquor'),
    'FC2W-x-e-reclamation-plant-use': ('e-reclamation-plant-use', e_recl, '0.86 kWh/m3 on the added press liquor'),
}

twins, rels, flow_meta, stock_meta, exch_meta, changed, onsite = {}, [], {}, {}, {}, [], set()
STOCK_SYSTEM = {'fc2e-s-battery': 'electricity', 'fc2e-s-hot': 'heat', 'fc2e-s-chilled': 'cooling'}

def canon(design, key):
    return PFX + key

for name, letter, pfx in SYS:
    g = G[name]['digitalTwinsGraph']; led = L[name]
    inside = {r['$targetId'] for r in g['relationships'] if r['$relationshipName'] == 'spatiallyContains'}
    for t in g['digitalTwins']:
        key = t['$dtId'][len(pfx):]
        if key == 'boundary' or (name, key) in DROP_TWINS: continue
        cid = canon(name, key)
        MERGED.setdefault(key, []).append(t['$dtId'])
        if t['$dtId'] in inside or key == 'platforms': onsite.add(cid)
        own = OWNER.get(key)
        if cid not in twins:
            twins[cid] = {'$dtId': cid, '$metadata': {'$model': t['$metadata']['$model']}, 'name': t['name'], 'system': t['system']}
        if own and own[0] == name:
            twins[cid]['$metadata']['$model'] = NS + own[1] + 'Twin;2'
            twins[cid]['name'] = own[2] or t['name']; twins[cid]['system'] = own[3]
        for sid, rec in t.get('stock', {}).items():
            twins[cid].setdefault('stock', {})[sid] = rec
            stock_meta[sid] = dict(led['stocks'][sid], asset=cid, design=name,
                                   system=STOCK_SYSTEM.get(sid, {'water': 'water', 'waste': 'material', 'food': 'food', 'materials': 'material'}.get(name)))
    for r in g['relationships']:
        n = r['$relationshipName']
        if n not in ('flowsTo', 'boundaryExchange'): continue
        rid = r['$relationshipId']
        if rid in DROP_RELS: continue
        new = {'$relationshipId': PFX + letter + '-' + rid[len(pfx):], '$relationshipName': n,
               '$sourceId': PFX + 'boundary' if n == 'boundaryExchange' else canon(name, r['$sourceId'][len(pfx):]),
               '$targetId': canon(name, r['$targetId'][len(pfx):])}
        ch = CHANGES.get(rid)
        if n == 'flowsTo':
            new.update(name=r['name'], system=r['system'], flow={})
            for fid, rec in r['flow'].items():
                rec = dict(rec); meta = dict(led['flows'][fid], design=name); nid = fid
                if ch:
                    nid = 'fc2i-' + ch[0]
                    changed.append(dict(id=nid, was=fid, design=name, oldValue=rec['value'], newValue=r3(ch[1]), unit=rec['unit'], reason=ch[2]))
                    rec['value'] = r3(ch[1]); meta.update(value=r3(ch[1]), basis=ch[2], changedFrom=fid)
                new['flow'][nid] = rec
                meta.update(source=new['$sourceId'], target=new['$targetId']); flow_meta[nid] = meta
        else:
            new.update(direction=r['direction'], system=r['system'], quantityName=r['quantityName'], value=r['value'], unit=r['unit'])
            meta = dict(led['boundaryExchanges'][rid], design=name, asset=new['$targetId'])
            if ch:
                new['$relationshipId'] = PFX + 'x-' + ch[0]
                changed.append(dict(id=new['$relationshipId'], was=rid, design=name, oldValue=r['value'], newValue=r3(ch[1]), unit=r['unit'], reason=ch[2]))
                new['value'] = r3(ch[1]); meta.update(value=r3(ch[1]), basis=ch[2], changedFrom=rid)
            exch_meta[new['$relationshipId']] = meta
        rels.append(new)

# one new record: food energy leaving the buildings in food waste (the mass travels on the waste design's flows)
fe_waste = fd['annual']['waste_gcal']
rels.append({'$relationshipId': PFX + 'x-fe-food-waste', '$sourceId': PFX + 'boundary', '$targetId': PFX + 'buildings', '$relationshipName': 'boundaryExchange',
             'direction': 'outflow', 'system': 'food energy', 'quantityName': 'food energy leaving in food waste', 'value': r3(fe_waste), 'unit': 'Gcal/year'})
exch_meta[PFX + 'x-fe-food-waste'] = dict(asset=PFX + 'buildings', direction='outflow', system='food energy', quantityName='food energy leaving in food waste', value=r3(fe_waste),
                                          unit='Gcal/year', period='total over the year', design='integrated',
                                          basis='1,253.4 t x 0.8 Gcal/t; the tonnes go to the digester and transfer station as waste; food energy is not followed through digestion')

for cid in sorted(onsite):
    if cid != PFX + 'platforms':
        rels.append({'$relationshipId': PFX + 'in-' + cid[len(PFX):], '$sourceId': PFX + 'platforms', '$targetId': cid, '$relationshipName': 'spatiallyContains'})
rels.append({'$relationshipId': PFX + 'bounded', '$sourceId': PFX + 'platforms', '$targetId': PFX + 'boundary', '$relationshipName': 'boundedBy'})
boundary = {'$dtId': PFX + 'boundary', '$metadata': {'$model': NS + 'SpatiotemporalBoundary;2'},
            'spaceExtent': 'the 6.3 ha of floating platforms in Busan North Port, hull to rooftop; floating solar, wind turbine, sea farm, reef frames and every mainland asset are outside',
            'period': PERIOD, 'isEnvironment': True,
            'boundarySystemDefinition': {
                'energy': {'flowUnit': 'MWh/year', 'stockUnit': 'MWh', 'flowToStockFactor': 1.0},
                'water': {'flowUnit': 'm3/year', 'stockUnit': 'm3', 'flowToStockFactor': 1.0},
                'waste': {'flowUnit': 't/year', 'stockUnit': 't', 'flowToStockFactor': 1.0},
                'food': {'flowUnit': 't/year', 'stockUnit': 't', 'flowToStockFactor': 1.0},
                'materials': {'flowUnit': 't/year', 'stockUnit': 't', 'flowToStockFactor': 1.0}},
            'stockIds': {s: True for s, m in stock_meta.items() if m['asset'] in onsite},
            'flowIds': {f: True for f, m in flow_meta.items() if m['source'] in onsite or m['target'] in onsite}}
order = [PFX + 'platforms'] + sorted(c for c in twins if c in onsite and c != PFX + 'platforms') + sorted(c for c in twins if c not in onsite)
json.dump({'digitalTwinsFileInfo': {'fileVersion': '1.0.0'}, 'digitalTwinsModels': MODELS,
           'digitalTwinsGraph': {'digitalTwins': [boundary] + [twins[c] for c in order], 'relationships': rels}}, open(os.path.join(HERE, 'graph.json'), 'w'), indent=1)

# ---------------- combined results ----------------
E = R['energy']; ed = E['design']; mp = R['materials']['params']; wk = R['water']['design']['kpi']; sk = R['waste']['design']['kpi']
imp = eg['fc2e-f-el-import']['value']
cons_old = mp['energy_consumption']
cons_new = cons_old - old_water_allowance + water_el + se['used'] + fd['electricity']['total'] + reef
net_el = export - imp
spare_poor = E['stress']['net'] - (R['water']['stress']['electricity']['total'] - old_water_allowance) - liquor * 0.86 / 1000.0 + R['waste']['stress']['electricity']['net'] - fd['electricity']['total']
mat_resid = ma['repair_residual'] + ma['bank_residual']
mat_resid_hard = R['materials']['hard']['annual']['repair_residual'] + R['materials']['hard']['annual']['bank_residual']
waste_net = sa['external'] - sa['residual_shipped'] - mat_resid
waste_hard = R['waste']['stress']['kpi']['net_positive_t'] - mat_resid_hard
scan3750 = next(x for x in R['waste']['scan'] if x['sortline'] and x['external_t'] == 3750)
blend = outfall_s / outfall_w * 1000.0
loads = dict(waste=sa['loads'], food_bought=fd['annual']['import_t'] / 5.0,
             goods_and_building_materials_in=(ma['new_goods'] + ma['bought_primary'] + ma['bought_secondary']) / 10.0,
             materials_out=(ma['repair_recycled'] + ma['repair_residual'] + ma['bank_recycled'] + ma['bank_residual']) / 10.0)
loads['total'] = sum(loads.values()); loads['per_day'] = loads['total'] / 365.0
wsp = R['water']['space']; ssp = R['waste']['design']['space']
hull = dict(water=wsp['hull_total_m2'], waste=ssp['total_m2'], vertical_farm=fd['kpi']['vf_floor_m2'], hot_and_chilled_tanks=5000.0 / 3.0)
hull['total'] = sum(hull.values()); hull['share_pct'] = 100 * hull['total'] / 63000.0
roof_pv = E['solar']['roof_area_m2']
space = dict(hull_m2=hull, roofs_m2=dict(total=31500.0, solar=roof_pv, greenhouses=fd['gh_m2'], used_pct=100 * (roof_pv + fd['gh_m2']) / 31500.0),
             deck_m2=dict(canopies=7000.0, rain_gardens=6300.0, paved=18200.0, total=31500.0),
             outside_ha=dict(floating_solar=ed['fpv_water_ha'], reef_mesh=R['materials']['design']['kpi']['mesh_m2'] / 1e4, sea_farm=fd['sea_ha'], platforms=6.3))
combined = dict(
    electricity=dict(export=export, imported=imp, net=net_el, net_pct_of_consumption=100 * net_el / cons_new, consumption=cons_new,
                     energy_design_alone=dict(net=ed['net'], net_pct=ed['net_pct'], consumption=cons_old),
                     loads_added=dict(water=water_el, water_allowance_removed=old_water_allowance, waste=se['used'], food=fd['electricity']['total'], reef=reef),
                     biogas_generation=se['generated'], spare_in_poor_year_before_reef=spare_poor),
    water=dict(net_m3=wk['net_mainland'], net_pct=wk['net_pct'], electricity=water_el, surplus_to_outfall=surplus, outfall_salinity=blend, outfall_salinity_alone=wk['outfall_salinity'],
               reclamation_peak_m3d=wk['max_mbr_day'] + R['waste']['design']['kpi']['peak_liquor_m3d'], reclamation_capacity_m3d=R['water']['design']['sizing']['mbr_m3d']),
    waste=dict(net_t=waste_net, net_pct=100 * waste_net / sk['city_waste'], alone_net_t=sk['net_positive_t'], residual_from_materials=mat_resid,
               hard_net_t=waste_hard, hard_alone=R['waste']['stress']['kpi']['net_positive_t'], hard_residual_from_materials=mat_resid_hard,
               hard_net_if_3750_t_outside=scan3750['stress_net_t'] - mat_resid_hard),
    food=dict(net_gcal=fd['kpi']['net_gcal'], net_pct=fd['kpi']['net_pct'], hard_net_gcal=R['food']['hard']['kpi']['net_gcal']),
    materials=dict(net_t=R['materials']['design']['kpi']['net_t'], net_pct=R['materials']['design']['kpi']['net_pct'], hard_net_t=R['materials']['hard']['kpi']['net_t']),
    heat=dict(engine_spare=sh['surplus'], greenhouses=fd['heat'], left=heat_surplus),
    bridge_loads=loads, space=space,
    draft_m=R['materials']['design']['kpi']['draft_m'])
json.dump(combined, open(os.path.join(HERE, 'results.json'), 'w'), indent=1)

c = combined
unresolved = []
for name, letter, pfx in SYS:
    for u in L[name]['unresolved']:
        key = u['asset'][len(pfx):]
        if (name, key) in DROP_TWINS: continue
        unresolved.append(dict(u, asset=PFX + key, design=name))
RESOLVED = {'fc2w-u-switchgear-supply', 'fc2s-u-water-plant-balance', 'fc2m-u-switchgear-supply', 'fc2m-u-waste-plant-balance'}
unresolved = [u for u in unresolved if u['id'] not in RESOLVED]
unresolved += [
    dict(id='fc2i-u-hourly-dispatch', asset=PFX + 'switchgear', direction='outflow', system='electricity', quantity='hour-by-hour import, export and battery use with the added loads and the biogas engine', unit='MWh/year', design='integrated',
         reason='the energy design\'s hourly run was not repeated; the yearly change is put on export, battery flows and distribution loss are kept, and the reef is assumed to run only in surplus hours'),
    dict(id='fc2i-u-sludge-solids', asset=PFX + 'reclamation-plant', direction='inflow', system='material', quantity='dry solids arriving in wastewater that leave in the sludge cake', unit='t/year', design='integrated',
         reason='wastewater is recorded as water only; the cake holds %.3f t of solids beyond its %.3f m3 of water, so the plant balance is checked on water and liquor only' % (sa['sludge'] - wa['sludge_water'], wa['sludge_water'])),
    dict(id='fc2i-u-liquor-ammonia', asset=PFX + 'reclamation-plant', direction='inflow', system='nitrogen', quantity='ammonia load of the press liquor on the reclamation plant', unit='t/year', design='integrated', reason='only its volume is carried'),
    dict(id='fc2i-u-nutrient-loop', asset=PFX + 'compost-hall', direction='outflow', system='nutrients', quantity='nitrogen and phosphorus in compost and liquor that could feed the greenhouses and the sea farm', unit='t/year', design='integrated', reason='no design models nutrients'),
    dict(id='fc2i-u-spare-heat', asset=PFX + 'hot-tanks', direction='inflow', system='heat', quantity='spare engine heat the district hot water tanks could take', unit='MWh/year', design='integrated',
         reason='%.0f MWh is still rejected; using it would cut heat pump electricity but needs the hourly energy run' % heat_surplus),
    dict(id='fc2i-u-unsized-floors', asset=PFX + 'market-hall', direction='inflow', system='space', quantity='floor area of the market hall, repair centre, materials bank and battery room', unit='m2', design='integrated', reason='not sized in any design, so the hull area total is a lower bound')]

ledger = {
    'title': 'Floating city run 2: integrated ledger',
    'brief': 'Integrate the energy, water, waste, food and materials systems for the floating city (6.3 hectares, 12,000 people).',
    'idPrefix': PFX, 'period': PERIOD,
    'setting': 'ASSUMPTION shared by all five designs: moored in Busan North Port, Korea, bridged to shore.',
    'sourceDesigns': {n: dict(folder='../' + n, twinPrefix=p, title=L[n]['title']) for n, _, p in SYS},
    'systemUnits': {'electricity': {'flow': 'MWh/year', 'stock': 'MWh'}, 'heat': {'flow': 'MWh/year', 'stock': 'MWh'}, 'cooling': {'flow': 'MWh/year', 'stock': 'MWh'},
                    'solar radiation': {'flow': 'MWh/year', 'stock': 'MWh'}, 'fuel energy': {'flow': 'MWh/year', 'stock': 'MWh'},
                    'water': {'flow': 'm3/year', 'stock': 'm3'}, 'salt': {'flow': 't/year', 'stock': 't'},
                    'material': {'flow': 't/year', 'stock': 't', 'note': 'waste, goods, building materials, mineral'}, 'food': {'flow': 't/year', 'stock': 't', 'note': 'fresh mass'},
                    'food energy': {'flow': 'Gcal/year', 'stock': 'Gcal'}},
    'conversions': [
        'Flow, stock and exchange IDs keep their single-design IDs (fc2e-, fc2w-, fc2s-, fc2f-, fc2m-). A value that changed in the merge gets a new fc2i- ID and is listed under changedFromSingleDesigns.',
        'Buildings: food and material are both tonnes and are balanced together, because food arrives as food and leaves partly as waste.',
        'Water reclamation plant: water (m3) and material (t) are balanced together at 1 t = 1 m3, because sludge and press liquor cross between the two.',
        'Switchgear: generation + import + battery discharge + biogas electricity = every load + export + battery charge + distribution loss.'],
    'mergedAssets': {PFX + k: v for k, v in sorted(MERGED.items()) if len(v) > 1},
    'droppedPlaceholders': [dict(design=d, twin=k, reason=why) for (d, k), why in DROP_TWINS.items()],
    'droppedDoubleCounts': [dict(relationship=k, reason=v) for k, v in DROP_RELS.items()],
    'changedFromSingleDesigns': changed,
    'goalsAndKpis': [
        dict(id='I1', goal='net-positive energy with every design connected', definition='electricity exported to shore minus imported, with the water, waste, food and reef loads and the biogas engine on the switchgear',
             target='> 0; >= +10 % of consumption', value=r3(net_el), unit='MWh/year', percentOfConsumption=r3(c['electricity']['net_pct_of_consumption']), status='pass',
             note='the energy design alone gave %+.0f MWh (%.1f %%). The reef frames take %.0f MWh of the difference' % (ed['net'], ed['net_pct'], reef)),
        dict(id='I2', goal='net-positive water', definition='as in the water design; unchanged by the merge', value=r3(wk['net_mainland']), unit='m3/year', percentOfDelivered=r3(wk['net_pct']), status='pass',
             dependsOn='a shore user taking 240 m3/day of reclaimed water'),
        dict(id='I3', goal='net-positive waste with every design connected', definition='outside waste recovered minus all residual sent to disposal, now including %.0f t/year from the repair centre and materials bank' % mat_resid,
             target='> 0; >= +10 % of city waste', value=r3(waste_net), unit='t/year', percentOfCityWaste=r3(c['waste']['net_pct']), status='pass',
             note='the waste design alone gave %+.0f t' % sk['net_positive_t'], dependsOn='3,250 t/year of food waste from the North Port district'),
        dict(id='I4', goal='net-positive food', definition='as in the food design; unchanged by the merge', value=r3(fd['kpi']['net_gcal']), unit='Gcal/year', percentOfSupply=r3(fd['kpi']['net_pct']), status='pass',
             dependsOn='a 1,225 ha leased sea farm and buyers for its harvest'),
        dict(id='I5', goal='net-positive materials', definition='as in the materials design; unchanged by the merge', value=r3(c['materials']['net_t']), unit='t/year', percentOfPrimaryDrawn=r3(c['materials']['net_pct']), status='pass',
             dependsOn='1,700 MWh/year of spare electricity for reef frames and reprocessors using all they receive'),
        dict(id='I6', goal='all five net-positive in a hard year at once', definition='each design\'s hard year with the others connected', target='all > 0', status='fail',
             detail=dict(energy='%.0f MWh spare before the reef; positive only if the reef is throttled' % spare_poor, water='%+.0f m3' % R['water']['stress']['kpi']['net_mainland'],
                         waste='%+.0f t (the waste design alone gave %+.0f t; the materials residual of %.0f t tips it)' % (waste_hard, R['waste']['stress']['kpi']['net_positive_t'], mat_resid_hard),
                         food='%+.0f Gcal' % R['food']['hard']['kpi']['net_gcal'], materials='%+.0f t' % R['materials']['hard']['kpi']['net_t']),
             note='raising the outside food waste intake from 3,250 to 3,750 t/year would bring hard-year waste to about %+.0f t (from the waste design\'s scan); not applied here, because the saved designs are not to be changed' % c['waste']['hard_net_if_3750_t_outside']),
        dict(id='I7', goal='net-positive inside the 6.3 ha', definition='every design relies on something outside the platforms or on an assumed partner', status='fail',
             detail=dict(energy='floating solar and a wind turbine', water='a shore user of reclaimed water', waste='outside food waste', food='a sea farm 194 times the platform area', materials='reef frames on the harbour bed')),
        dict(id='I8', goal='the designs fit together physically', definition='roof, deck and hull areas, water plant capacity, spare heat, draft', status='pass',
             detail=dict(roofs='%.0f %% used: %.0f m2 solar + %.0f m2 greenhouses of 31,500 m2' % (space['roofs_m2']['used_pct'], roof_pv, fd['gh_m2']),
                         hull='at least %.0f m2 (%.1f %%) for water, waste, vertical farm and thermal tanks; market hall, repair centre, materials bank and battery room unsized' % (hull['total'], hull['share_pct']),
                         reclamationPlant='peak %.0f of %.0f m3/day with press liquor' % (c['water']['reclamation_peak_m3d'], c['water']['reclamation_capacity_m3d']),
                         heat='greenhouses take %.0f of %.0f MWh spare' % (fd['heat'], sh['surplus']), draft='%.2f m against an assumed 6.0 m' % c['draft_m'])),
        dict(id='I9', goal='bridge traffic (reported)', definition='truck loads a day over the bridge from all designs, at 5 t for food, 10 t for goods and materials', value=r3(loads['per_day']), unit='loads/day', status='reported',
             note='the waste design set itself a limit of 4 for its own %.1f; no limit was set for the city' % (sa['loads'] / 365)),
        dict(id='I10', goal='people, partners and place (qualitative)', criterion='the five outside dependencies are each plausible and acceptable to those affected', evidence='none gathered in any design', status='untested')],
    'tradeOffs': [
        'Electricity: the reef frames (materials) take %.0f MWh, cutting the city\'s margin from %.1f %% to %.1f %%. In a poor energy year only %.0f MWh is spare, so the reef must slow down and materials turns net-negative.' % (reef, 100 * (net_el + reef) / (cons_new - reef), c['electricity']['net_pct_of_consumption'], spare_poor),
        'Disposal: the materials design adds %.0f t/year of residual. Waste stays net-positive in a typical year (%+.0f t) but not in a hard year (%+.0f t).' % (mat_resid, waste_net, waste_hard),
        'Roofs: solar and greenhouses together use %.0f %% of the roofs; neither can grow without the other shrinking.' % space['roofs_m2']['used_pct'],
        'Reclaimed water: irrigation takes %.0f m3 and press liquor adds %.0f m3, leaving %.0f m3 to dilute the brine; outfall salt moves from %.1f to %.1f kg/m3.' % (food_water, liquor, surplus, wk['outfall_salinity'], blend),
        'Spare engine heat: greenhouses take %.0f MWh; %.0f MWh is still rejected.' % (fd['heat'], heat_surplus),
        'Outside area: %.1f ha floating solar, %.2f ha reef mesh and %.0f ha sea farm against 6.3 ha of platforms.' % (ed['fpv_water_ha'], space['outside_ha']['reef_mesh'], fd['sea_ha'])],
    'combined': combined,
    'stocks': stock_meta, 'flows': flow_meta, 'boundaryExchanges': exch_meta,
    'offsiteRecords': [dict(o, design=n) for n, _, _ in SYS for o in L[n].get('offsiteRecords', [])],
    'unresolved': unresolved,
    'resolvedByMerging': sorted(RESOLVED),
    'schemaLimitations': [
        'A twin has one model, so an asset that is a source in one design and a user in another is typed ProcessTwin.',
        'A twin has one system label; buildings and platforms are labelled city.',
        'A relationship carries one system, so parallel links join the same two assets wherever several resources move between them.',
        'The city-plant twin holds the equipment mass of assets that also appear as their own twins; it is a mass stock only and no flow is counted twice.',
        'Capacities, areas, lifetimes and peaks have no field in the model; see each source design\'s ledger.',
        'boundaryExchange can only point at an on-site asset; what off-site assets take from sun, wind and sea is in offsiteRecords and unresolved.'],
    'assumptions': [dict(item='all single-design assumptions', value='see ' + ', '.join('../%s/ledger.json' % n for n, _, _ in SYS), type='reference'),
                    dict(item='press liquor', value='1 t = 1 m3 of water; treated at 0.86 kWh/m3; all of it becomes reclaimed water', type='assumption'),
                    dict(item='electricity redistribution', value='yearly net change put on export; import, battery flows and distribution loss unchanged', type='assumption'),
                    dict(item='truck loads', value='5 t for food, 10 t for goods and materials, waste as in the waste design', type='assumption')],
    'validation': {
        'physical': 'check.py recomputes every asset-and-system balance from the merged graph; see checks.txt. Balances that cannot close are listed with the reason.',
        'crossChecks': 'the same quantity in two designs is compared: food waste, packaging, sludge, bales, reclaimed water, spare heat and spare electricity',
        'notRedone': 'no single-design simulation was re-run; hard years are combined by adding the designs\' own hard-year results, which assumes the bad conditions coincide',
        'notDone': ['official DTDL parser validation', 'Azure Digital Twins import', 'hourly energy dispatch with the added loads', 'nutrient, carbon and cost accounts across systems', 'any study of the five outside dependencies']}}
json.dump(ledger, open(os.path.join(HERE, 'ledger.json'), 'w'), indent=1)
print('graph: %d twins, %d relationships; ledger: %d stocks, %d flows, %d exchanges; %d merged assets, %d changed values' % (
    len(twins) + 1, len(rels), len(stock_meta), len(flow_meta), len(exch_meta), len(ledger['mergedAssets']), len(changed)))
print(json.dumps({k: v for k, v in combined.items() if k not in ('space',)}, indent=1)[:3000]); print(space)
