#!/usr/bin/env python3
"""Local checks of graph.json, ledger.json and results.json. Writes checks.txt.

These are structure, ledger-agreement and balance checks run on this machine. They are not the
official DTDL parser and not an Azure Digital Twins import.
"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(os.path.join(HERE, 'graph.json')))
L = json.load(open(os.path.join(HERE, 'ledger.json')))
R = json.load(open(os.path.join(HERE, 'results.json')))
M = json.load(open(os.path.join(HERE, 'model.json')))
TW = G['digitalTwinsGraph']['digitalTwins']; RL = G['digitalTwinsGraph']['relationships']
PFX = L['idPrefix']; TOL = 0.01
MT, FE, W, EL, HT = 'food', 'food energy', 'water', 'electricity', 'heat'
lines = []; fails = 0
def chk(name, ok, detail='', expect_fail=False):
    global fails
    tag = 'PASS' if ok else ('EXPECTED FAIL' if expect_fail else 'FAIL')
    if not ok and not expect_fail: fails += 1
    lines.append('%-13s %s%s' % (tag, name, (' | ' + detail) if detail else ''))

# ---- structure ----
lines.append('== Structure and model references ==')
ids = {m['@id'] for m in M}
chk('graph carries the agreed model definitions unchanged', G['digitalTwinsModels'] == M)
chk('file envelope version 1.0.0', G['digitalTwinsFileInfo'] == {'fileVersion': '1.0.0'})
tid = [t['$dtId'] for t in TW]
chk('twin IDs unique and prefixed', len(tid) == len(set(tid)) and all(i.startswith(PFX) for i in tid), '%d twins' % len(tid))
chk('every twin uses an exact model ID', all(t['$metadata']['$model'] in ids for t in TW))
bnd = [t for t in TW if t['$metadata']['$model'].endswith('SpatiotemporalBoundary;2')]
chk('exactly one boundary, isEnvironment true', len(bnd) == 1 and bnd[0]['isEnvironment'] is True)
B = bnd[0]; assets = [t for t in TW if t is not B]
chk('twins have only declared properties', all(set(t) <= {'$dtId', '$metadata', 'name', 'system', 'stock'} for t in assets)
    and set(B) <= {'$dtId', '$metadata', 'spaceExtent', 'period', 'isEnvironment', 'boundarySystemDefinition', 'stockIds', 'flowIds'})
chk('every twin is a named physical asset', all(isinstance(t.get('name'), str) and t['name'] for t in assets), '; '.join(t['$dtId'][len(PFX):] for t in assets))
rid = [r['$relationshipId'] for r in RL]
chk('relationship IDs unique', len(rid) == len(set(rid)), '%d relationships' % len(rid))
tset = set(tid)
chk('relationship endpoints exist', all(r['$sourceId'] in tset and r['$targetId'] in tset for r in RL))
chk('relationship names declared', all(r['$relationshipName'] in {'flowsTo', 'spatiallyContains', 'boundedBy', 'boundaryExchange'} for r in RL))
F = [r for r in RL if r['$relationshipName'] == 'flowsTo']; X = [r for r in RL if r['$relationshipName'] == 'boundaryExchange']
C = [r for r in RL if r['$relationshipName'] == 'spatiallyContains']; BB = [r for r in RL if r['$relationshipName'] == 'boundedBy']
base = {'$relationshipId', '$sourceId', '$targetId', '$relationshipName'}
chk('flowsTo properties as declared', all(set(r) == base | {'name', 'system', 'flow'} for r in F))
chk('boundaryExchange properties as declared', all(set(r) == base | {'direction', 'system', 'quantityName', 'value', 'unit'} and r['direction'] in ('inflow', 'outflow') for r in X))
chk('containment and boundedBy carry no custom properties', all(set(r) == base for r in C + BB))
site = PFX + 'platforms'; inside = {r['$targetId'] for r in C}
chk('site twin bounded by the boundary; containment is one level, no cycles', len(BB) == 1 and BB[0]['$sourceId'] == site and BB[0]['$targetId'] == B['$dtId']
    and all(r['$sourceId'] == site for r in C) and site not in inside)
chk('boundary exchanges run from the boundary to on-site assets', all(r['$sourceId'] == B['$dtId'] and r['$targetId'] in inside for r in X))
chk('site twin holds no stocks or flows', 'stock' not in next(t for t in assets if t['$dtId'] == site) and all(site not in (r['$sourceId'], r['$targetId']) for r in F + X))
flows = {}; bad = []
for r in F:
    for k, v in r['flow'].items():
        if not (k not in flows and set(v) == {'quantityName', 'value', 'unit'} and isinstance(v['value'], float) and math.isfinite(v['value']) and v['value'] > 0 and v['quantityName']):
            bad.append(k)
        flows[k] = dict(v, src=r['$sourceId'], dst=r['$targetId'], system=r['system'])
chk('flow entries well formed: name, positive finite value, unit', not bad, '%d flows%s' % (len(flows), (' bad: ' + ', '.join(bad)) if bad else ''))
stocks = {}; bad = []
for t in assets:
    for k, v in t.get('stock', {}).items():
        if not (k not in stocks and set(v) == {'quantityName', 'opening', 'closing', 'unit'} and all(isinstance(v[x], float) and math.isfinite(v[x]) and v[x] >= 0 for x in ('opening', 'closing'))):
            bad.append(k)
        stocks[k] = dict(v, asset=t['$dtId'])
chk('stock entries well formed: name, opening, closing, unit', not bad, '%d stocks' % len(stocks))
chk('stock and flow IDs unique across the graph', not (set(flows) & set(stocks)))
chk('exchange values finite and positive', all(isinstance(r['value'], float) and math.isfinite(r['value']) and r['value'] > 0 for r in X), '%d exchanges' % len(X))
chk('boundary stockIds = all on-site stocks', B['stockIds'] == {k: True for k, v in stocks.items() if v['asset'] in inside})
chk('boundary flowIds = all flows with an end inside', B['flowIds'] == {k: True for k, v in flows.items() if v['src'] in inside or v['dst'] in inside})
su = L['systemUnits']
BD = B['boundarySystemDefinition']; REQ = ['food']
top = lambda xs: [u for u in set(xs) if xs.count(u) == max(map(xs.count, xs))]
chk('one boundarySystemDefinition entry per requested system', set(BD) == set(REQ) and all(set(v) == {'flowUnit', 'stockUnit', 'flowToStockFactor'} and isinstance(v['flowToStockFactor'], float) for v in BD.values()), ', '.join(BD))
sysof = {t['$dtId']: t.get('system') for t in assets}
for s in REQ:
    chk('boundarySystemDefinition %s uses its most common units' % s, BD[s]['flowUnit'] in top([v['unit'] for v in flows.values() if s in (sysof[v['src']], sysof[v['dst']])])
        and BD[s]['stockUnit'] in top([v['unit'] for v in stocks.values() if sysof[v['asset']] == s]), '%(flowUnit)s, %(stockUnit)s, factor %(flowToStockFactor)g' % BD[s])
chk('boundarySystemDefinition agrees with ledger systemUnits where both name a system', all(su[s]['flow'] == BD[s]['flowUnit'] and su[s]['stock'] == BD[s]['stockUnit'] for s in BD if s in su))
chk('one flow unit and stock unit per system', all(v['unit'] == su[v['system']]['flow'] for v in flows.values()) and all(r['unit'] == su[r['system']]['flow'] for r in X)
    and all(v['unit'] == su[MT]['stock'] for v in stocks.values()))
chk('stocks sit on assets, not on the site twin or off-site twins', all(v['asset'] in inside for v in stocks.values()))

# ---- ledger agreement ----
lines.append(''); lines.append('== Ledger and results agreement ==')
chk('ledger flows match graph', set(L['flows']) == set(flows) and all(abs(L['flows'][k]['value'] - flows[k]['value']) < 1e-9 and L['flows'][k]['source'] == flows[k]['src']
                                                                     and L['flows'][k]['target'] == flows[k]['dst'] for k in flows))
chk('ledger stocks match graph', set(L['stocks']) == set(stocks) and all(abs(L['stocks'][k]['opening'] - stocks[k]['opening']) < 1e-9 and abs(L['stocks'][k]['closing'] - stocks[k]['closing']) < 1e-9 for k in stocks))
xg = {r['$relationshipId']: r for r in X}
chk('ledger exchanges match graph', set(L['boundaryExchanges']) == set(xg) and all(abs(L['boundaryExchanges'][k]['value'] - xg[k]['value']) < 1e-9 and L['boundaryExchanges'][k]['direction'] == xg[k]['direction'] for k in xg))
chk('every stock has opening and closing times and a capacity in the ledger', all(all(x in v for x in ('openingAt', 'closingAt', 'capacity')) for v in L['stocks'].values()))
chk('stock levels within capacity', all(max(v['opening'], v['closing']) <= float(v['capacity'].split()[0]) + 1e-6 for v in L['stocks'].values()))
chk('unresolved records carry id, asset, direction, system, quantity, unit and reason', all(all(x in u for x in ('id', 'asset', 'direction', 'system', 'quantity', 'unit', 'reason')) for u in L['unresolved']), '%d records' % len(L['unresolved']))
f = lambda k: flows['fc2f-' + k]['value']
x = lambda k: xg[PFX + 'x-' + k]['value']
D = R['design']; a = D['annual']; kp = D['kpi']; H = R['hard']; HK = H['kpi']; P = R['params']; sens = R['sensitivity']
pairs = [('f-greenhouse', a['gh_t']), ('f-vertical-farm', a['vf_t']), ('f-sea-city', a['sea_city_t']), ('f-sea-export', a['sea_export_t']), ('f-imports', a['import_t']),
         ('f-supply', a['supply_t']), ('f-waste', a['waste_t']), ('fe-sea-export', a['sea_export_gcal']), ('fe-imports', a['import_gcal']), ('fe-supply', a['supply_gcal'])]
chk('graph flows equal simulation results', all(abs(f(k) - v) < 1e-3 for k, v in pairs), '%d flows compared' % len(pairs))
k1 = f('fe-sea-export') - f('fe-imports')
chk('ledger K1 equals food energy exported minus imported in the graph', abs(L['goalsAndKpis'][0]['value'] - k1) < TOL, '%.3f Gcal' % k1)

# ---- balances ----
lines.append(''); lines.append('== Balances (total over the year; inflow - outflow = closing stock - opening stock) ==')
def bal(key, system):
    t = PFX + key
    i = sum(v['value'] for v in flows.values() if v['dst'] == t and v['system'] == system) + sum(r['value'] for r in X if r['$targetId'] == t and r['system'] == system and r['direction'] == 'inflow')
    o = sum(v['value'] for v in flows.values() if v['src'] == t and v['system'] == system) + sum(r['value'] for r in X if r['$targetId'] == t and r['system'] == system and r['direction'] == 'outflow')
    ds = sum(v['closing'] - v['opening'] for v in stocks.values() if v['asset'] == t) if system == MT else 0.0
    return i, o, ds
def bchk(name, key, system, unit):
    i, o, ds = bal(key, system)
    chk(name, abs(i - o - ds) < TOL and i > 0, 'in %.3f, out %.3f, stock change %+.3f, residual %+.4f %s' % (i, o, ds, i - o - ds, unit))
bchk('fresh mass: market hall', 'market-hall', MT, 't')
bchk('fresh mass: buildings (supplied = eaten + wasted)', 'buildings', MT, 't')
bchk('food energy: market hall', 'market-hall', FE, 'Gcal')
bchk('food energy: buildings', 'buildings', FE, 'Gcal')
for key in ('greenhouses', 'vertical-farm'):
    bchk('water: ' + key.replace('-', ' '), key, W, 'm3')
    bchk('electricity: ' + key.replace('-', ' '), key, EL, 'MWh')
bchk('heat: greenhouses', 'greenhouses', HT, 'MWh')
b_in = f('f-imports') + f('f-sea-city') + f('f-greenhouse') + f('f-vertical-farm')
b_out = f('f-waste') + x('f-eaten')
ds = sum(v['closing'] - v['opening'] for v in stocks.values())
chk('whole city food: bought + sea farm share + grown on the platforms = eaten + wasted + stock change', abs(b_in - b_out - ds) < TOL,
    'in %.3f, out %.3f, stock change %+.3f, residual %+.4f t' % (b_in, b_out, ds, b_in - b_out - ds))
chk('sea farm harvest = area x 26.9 t/ha', abs(f('f-sea-city') + f('f-sea-export') - D['sea_ha'] * P['sea_yield_t_ha']) < TOL, '%.3f t' % (f('f-sea-city') + f('f-sea-export')))
chk('food eaten = 12,000 people x 2,000 kcal x 365 days', abs(x('fe-eaten') - 8760.0) < TOL, '%.1f Gcal' % x('fe-eaten'))
chk('food waste equals the waste design figure', abs(f('f-waste') - 1253.4) < 0.05, '%.1f t' % f('f-waste'))
chk('monthly table sums to the yearly flows', abs(sum(m['imports_t'] for m in D['months']) - f('f-imports')) < 0.01 and abs(sum(m['sea_export_t'] for m in D['months']) - f('f-sea-export')) < 0.01)
lines.append('%-13s %s' % ('NOT CHECKED', 'fresh mass on the greenhouses and vertical farm (produce is made from water and air); the sea farm (uptake unresolved); '
                           'balances of repeated assets from the other designs and of the off-site twins'))

# ---- performance and requirements ----
lines.append(''); lines.append('== Performance against evidence and requirements ==')
chk('food supplied per person within 2,000-2,600 kcal and 1.2-1.6 kg a day', 2000 <= kp['supply_kcal_per_person_day'] <= 2600 and 1.2 <= kp['supply_kg_per_person_day'] <= 1.6,
    '%.0f kcal, %.2f kg' % (kp['supply_kcal_per_person_day'], kp['supply_kg_per_person_day']))
chk('K1 net-positive food energy, typical year, >= +10 %', kp['net_gcal'] > 0 and kp['net_pct'] >= 10, '%+.0f Gcal, %+.1f %% of supply' % (kp['net_gcal'], kp['net_pct']))
chk('K2 net-positive, hard year', HK['net_gcal'] > 0, '%+.0f Gcal, %+.1f %%' % (HK['net_gcal'], HK['net_pct']))
chk('K3 net-positive on the platforms alone', kp['platform_energy_share_pct'] >= 100, 'the platforms grow %.2f %% of the city\'s food energy' % kp['platform_energy_share_pct'], expect_fail=True)
chk('K4 sea farm within 12.6 ha', D['sea_ha'] <= P['sea_limit_ha'], '%.0f ha, %.0f times the platforms' % (D['sea_ha'], kp['sea_times_platform']), expect_fail=True)
chk('K5 at least 20 % of vegetables grown on the platforms, typical year', kp['platform_veg_share_pct'] >= 20, '%.1f %%' % kp['platform_veg_share_pct'])
chk('K5 at least 20 % of vegetables grown on the platforms, hard year', HK['platform_veg_share_pct'] >= 20, '%.1f %%' % HK['platform_veg_share_pct'], expect_fail=True)
e = sum(v['value'] for v in flows.values() if v['system'] == EL)
chk('K6 growing electricity within the waste engine surplus, typical and hard year', e <= P['el_cap_hard'], '%.1f of %.1f MWh' % (e, P['el_cap_hard']))
chk('K7 greenhouse heat within the spare engine heat', f('f-ht-greenhouses') <= P['heat_cap'], '%.0f of %.0f MWh' % (f('f-ht-greenhouses'), P['heat_cap']))
w = sum(v['value'] for v in flows.values() if v['system'] == W)
chk('K8 irrigation within the reclaimed water surplus', w <= P['water_cap'], '%.0f of %.0f m3' % (w, P['water_cap']))
chk('K9 greenhouses within 75 % of the roof free of solar panels', D['gh_m2'] <= 0.75 * P['spare_roof_m2'], '%.0f of %.0f m2' % (D['gh_m2'], 0.75 * P['spare_roof_m2']))
lines.append('%-13s %s' % ('UNTESTED', 'K10 diet, sea-use rights, seaweed market, food safety of reclaimed-water irrigation'))
for k, v in sens.items():
    chk('sensitivity %s stays net-positive' % k, v['net_gcal'] > 0, '%+.0f Gcal (%+.1f %%)' % (v['net_gcal'], v['net_pct']),
        expect_fail=k in ('no_sea_farm', 'sea_farm_within_12.6_ha', 'sea_yield_minus_50pct'))
lines.append(''); lines.append('NOT DONE: official DTDL parser validation; import into Azure Digital Twins; crop, seaweed and nutrient models; diet adequacy; cost; roof structure.')
lines.append('RESULT: %d unexpected failure(s)' % fails)
open(os.path.join(HERE, 'checks.txt'), 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
raise SystemExit(1 if fails else 0)
