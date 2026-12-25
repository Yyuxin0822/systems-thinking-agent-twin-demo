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
MT, FU, EL, HT = 'material', 'fuel energy', 'electricity', 'heat'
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
BD = B['boundarySystemDefinition']; REQ = ['waste']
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
f = lambda k: flows['fc2s-' + k]['value']
x = lambda k: xg[PFX + 'x-' + k]['value']
D = R['design']; a = D['annual']; el = D['electricity']; ht = D['heat']; kp = D['kpi']; S = R['stress']; SK = S['kpi']; P = R['params']
pairs = [('f-m-food', a['food']), ('f-m-recyclables', a['recyclables']), ('f-m-general', a['general']), ('f-m-outside-food', a['external']), ('f-m-sludge', a['sludge']),
         ('f-m-biogas', a['biogas_t']), ('f-m-digestate', a['digestate']), ('f-m-liquor', a['liquor']), ('f-m-bales', a['bales_shipped']), ('f-m-residual', a['residual_shipped']),
         ('f-fu-biogas', a['fuel_mwh']), ('f-el-engine', el['generated'])]
chk('graph flows equal simulation results', all(abs(f(k) - v) < 1e-3 for k, v in pairs), '%d flows compared' % len(pairs))
k1 = f('f-m-outside-food') - f('f-m-residual')
chk('ledger K1 equals outside waste minus residual in the graph', abs(L['goalsAndKpis'][0]['value'] - k1) < TOL, '%.3f t' % k1)

# ---- balances ----
lines.append(''); lines.append('== Balances (total over the year; inflow - outflow = closing stock - opening stock) ==')
def bal(key, systems):
    t = PFX + key
    i = sum(v['value'] for v in flows.values() if v['dst'] == t and v['system'] in systems) + sum(r['value'] for r in X if r['$targetId'] == t and r['system'] in systems and r['direction'] == 'inflow')
    o = sum(v['value'] for v in flows.values() if v['src'] == t and v['system'] in systems) + sum(r['value'] for r in X if r['$targetId'] == t and r['system'] in systems and r['direction'] == 'outflow')
    ds = sum(v['closing'] - v['opening'] for v in stocks.values() if v['asset'] == t) if MT in systems else 0.0
    return i, o, ds
def bchk(name, key, systems, unit):
    i, o, ds = bal(key, systems)
    chk(name, abs(i - o - ds) < TOL and i > 0, 'in %.3f, out %.3f, stock change %+.3f, residual %+.4f %s' % (i, o, ds, i - o - ds, unit))
for key, nm in (('buildings', 'buildings'), ('digester', 'digester: feed = biogas + digestate + screenings'), ('biogas-engine', 'engine: biogas = flue gas'),
                ('compost-hall', 'press and composting hall'), ('recovery-hall', 'recovery hall'), ('transfer-station', 'transfer station')):
    bchk('wet mass: ' + nm, key, {MT}, 't')
bchk('engine first law: fuel energy = electricity + heat + loss', 'biogas-engine', {FU, EL, HT}, 'MWh')
bchk('heat: digester', 'digester', {HT}, 'MWh')
bchk('electricity: switchgear', 'switchgear', {EL}, 'MWh')
for key in ('digester', 'compost-hall', 'recovery-hall', 'transfer-station'):
    bchk('electricity: ' + key.replace('-', ' '), key, {EL}, 'MWh')
m_in = sum(r['value'] for r in X if r['system'] == MT and r['direction'] == 'inflow') + f('f-m-outside-food') + f('f-m-sludge')
m_out = (sum(r['value'] for r in X if r['system'] == MT and r['direction'] == 'outflow') + f('f-m-bales') + f('f-m-residual') + f('f-m-compost-export')
         + f('f-m-liquor') + f('f-m-compost-gardens'))
ds = sum(v['closing'] - v['opening'] for v in stocks.values())
chk('whole waste system: city waste + outside food waste + sludge = bales + compost + liquor + residual + gas + composting loss + stock change',
    abs(m_in - m_out - ds) < TOL, 'in %.3f, out %.3f, stock change %+.3f, residual %+.4f t' % (m_in, m_out, ds, m_in - m_out - ds))
chk('city waste = 12,000 people x national kg/person/day x 365', abs(x('m-goods-in') - 12000 * 365 * sum(R['per_person_kg_day'].values()) / 1000) < TOL, '%.3f t' % x('m-goods-in'))
chk('digestate cake + liquor = digestate', abs(a['cake'] + a['liquor'] - f('f-m-digestate')) < 1e-3)
lines.append('%-13s %s' % ('NOT CHECKED', 'mass on the water reclamation plant and rain gardens (closed in the water design, uptake unresolved); fuel energy on the digester '
                           '(energy in the feed unresolved); combustion air; balances of the four off-site twins'))

# ---- performance and requirements ----
lines.append(''); lines.append('== Performance against evidence and requirements ==')
sens = R['sensitivity']
chk('city waste per person within 0.8-1.2 kg/day', 0.8 <= kp['city_kg_per_person_day'] <= 1.2, '%.3f kg' % kp['city_kg_per_person_day'])
chk('biogas mass below the volatile solids fed', f('f-m-biogas') < (a['food'] + a['external'] - a['food_rejects']) * P['food_ts'] * P['food_vs_ts'] + a['sludge'] * P['sludge_ts'] * P['sludge_vs_ts'],
    '%.0f t gas' % f('f-m-biogas'))
chk('methane energy per m3 of biogas = 62 % x 9.97 kWh', abs(f('f-fu-biogas') * 1000 / a['biogas_m3'] - 0.62 * 9.97) < 1e-5, '%.2f kWh/m3' % (f('f-fu-biogas') * 1000 / a['biogas_m3']))
chk('K1 net-positive, typical year, >= +10 %', kp['net_positive_t'] > 0 and kp['net_pct'] >= 10, '%+.0f t, %+.1f %% of city waste' % (kp['net_positive_t'], kp['net_pct']))
chk('K2 net-positive, hard year', SK['net_positive_t'] > 0, '%+.0f t, %+.1f %%' % (SK['net_positive_t'], SK['net_pct']))
chk('K3 at least 60 % of own waste kept out of disposal, typical year', kp['diversion_pct'] >= 60, '%.1f %%' % kp['diversion_pct'])
chk('K3 at least 60 % of own waste kept out of disposal, hard year', SK['diversion_pct'] >= 60, '%.1f %%' % SK['diversion_pct'], expect_fail=True)
chk('K4 waste plant makes at least the electricity it uses (typical and hard year)', x('el-surplus') >= 0 and S['electricity']['net'] >= 0, '%+.0f and %+.0f MWh' % (x('el-surplus'), S['electricity']['net']))
chk('K5 at most 4 truck loads a day over the bridge', kp['loads_per_day'] <= 4, '%.2f' % kp['loads_per_day'])
chk('K6 press liquor within the water plant spare capacity', kp['peak_liquor_m3d'] <= P['water_plant_headroom_m3d'], 'peak %.1f of %.0f t/day' % (kp['peak_liquor_m3d'], P['water_plant_headroom_m3d']))
chk('K7 digester loading <= 3.5 kg/m3/day and retention >= 30 days', kp['olr'] <= 3.5 and kp['hrt'] >= 30, '%.2f kg/m3/day, %.1f days' % (kp['olr'], kp['hrt']))
chk('engine heat covers digester heating', ht['surplus'] >= 0, '%.0f MWh spare' % ht['surplus'])
chk('waste plant takes under 5 % of the hull area', D['space']['hull_share_pct'] < 5, '%.0f m2, %.1f %%' % (D['space']['total_m2'], D['space']['hull_share_pct']))
lines.append('%-13s %s' % ('UNTESTED', 'K8 odour, safety and neighbours; K9 reprocessing yield and compost quality; whether the outside food waste is displaced from recycling rather than disposal'))
for k, v in sens.items():
    chk('sensitivity %s stays net-positive' % k, v['net_t'] > 0, '%+.0f t (%+.1f %%), disposal %.0f t' % (v['net_t'], v['net_pct'], v['disposal_t']), expect_fail=(k == 'no_outside_food_waste'))
lines.append(''); lines.append('NOT DONE: official DTDL parser validation; import into Azure Digital Twins; process, odour, safety and greenhouse gas studies; cost; hull structure and buoyancy.')
lines.append('RESULT: %d unexpected failure(s)' % fails)
open(os.path.join(HERE, 'checks.txt'), 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
raise SystemExit(1 if fails else 0)
