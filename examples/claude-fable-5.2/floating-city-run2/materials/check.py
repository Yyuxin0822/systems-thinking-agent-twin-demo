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
MT, EL = 'material', 'electricity'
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
BD = B['boundarySystemDefinition']; REQ = ['materials']
top = lambda xs: [u for u in set(xs) if xs.count(u) == max(map(xs.count, xs))]
chk('one boundarySystemDefinition entry per requested system', set(BD) == set(REQ) and all(set(v) == {'flowUnit', 'stockUnit', 'flowToStockFactor'} and isinstance(v['flowToStockFactor'], float) for v in BD.values()), ', '.join(BD))
sysof = {t['$dtId']: t.get('system') for t in assets}
for s in REQ:
    chk('boundarySystemDefinition %s uses its most common units' % s, BD[s]['flowUnit'] in top([v['unit'] for v in flows.values() if s in (sysof[v['src']], sysof[v['dst']])])
        and BD[s]['stockUnit'] in top([v['unit'] for v in stocks.values() if sysof[v['asset']] == s]), '%(flowUnit)s, %(stockUnit)s, factor %(flowToStockFactor)g' % BD[s])
chk('boundarySystemDefinition agrees with ledger systemUnits where both name a system', all(su[s]['flow'] == BD[s]['flowUnit'] and su[s]['stock'] == BD[s]['stockUnit'] for s in BD if s in su))
chk('one flow unit and stock unit per system', all(v['unit'] == su[v['system']]['flow'] for v in flows.values()) and all(r['unit'] == su[r['system']]['flow'] for r in X)
    and all(v['unit'] == su[MT]['stock'] for v in stocks.values()))
chk('stocks sit on assets, not on the site twin; the one off-site stock is the reef', all(v['asset'] in inside or v['asset'] == PFX + 'reef-frames' for v in stocks.values()))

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
f = lambda k: flows['fc2m-' + k]['value']
D = R['design']; a = D['annual']; kp = D['kpi']; H = R['hard']; HK = H['kpi']; P = R['params']; sens = R['sensitivity']; E = R['electricity']
pairs = [('f-goods-primary', a['goods_primary']), ('f-goods-recycled', a['goods_recycled']), ('f-packaging', a['packaging']), ('f-bales', a['bales']), ('f-discards', a['durable_discards']),
         ('f-reused', a['reused']), ('f-bought-primary', a['bought_primary']), ('f-bought-secondary', a['bought_secondary']), ('f-bank-recycled', a['bank_recycled']),
         ('f-bank-residual', a['bank_residual']), ('f-el-accretion', a['accretion_mwh'])]
chk('graph flows equal simulation results', all(abs(f(k) - v) < 1e-3 for k, v in pairs), '%d flows compared' % len(pairs))
reef = stocks['fc2m-s-reef']['closing'] - stocks['fc2m-s-reef']['opening']
k1 = f('f-bales') + f('f-repair-recycled') + f('f-bank-recycled') + reef - f('f-goods-primary') - f('f-bought-primary')
chk('ledger K1 equals secondary returned + mineral grown - primary drawn in the graph', abs(L['goalsAndKpis'][0]['value'] - k1) < TOL, '%.3f t' % k1)
chk('off-site records carry values and units', all(isinstance(o['value'], float) and o['unit'] for o in L['offsiteRecords']), '%d records' % len(L['offsiteRecords']))

# ---- balances ----
lines.append(''); lines.append('== Balances (total over the year; inflow - outflow = closing stock - opening stock) ==')
def bal(key, system):
    t = PFX + key
    i = sum(v['value'] for v in flows.values() if v['dst'] == t and v['system'] == system)
    o = sum(v['value'] for v in flows.values() if v['src'] == t and v['system'] == system)
    ds = sum(v['closing'] - v['opening'] for v in stocks.values() if v['asset'] == t) if system == MT else 0.0
    return i, o, ds
def bchk(name, key):
    i, o, ds = bal(key, MT)
    chk(name, abs(i - o - ds) < TOL and i > 0, 'in %.3f, out %.3f, stock change %+.3f, residual %+.4f t' % (i, o, ds, i - o - ds))
bchk('mass: hulls', 'hulls'); bchk('mass: buildings and their contents', 'buildings'); bchk('mass: city plant', 'city-plant')
bchk('mass: repair centre', 'repair-centre'); bchk('mass: materials bank', 'materials-bank')
c_in = f('f-goods-primary') + f('f-goods-recycled') + f('f-bought-primary') + f('f-bought-secondary')
c_out = f('f-packaging') + f('f-repair-recycled') + f('f-repair-residual') + f('f-bank-recycled') + f('f-bank-residual')
ds = sum(v['closing'] - v['opening'] for v in stocks.values() if v['asset'] in inside)
chk('whole city: goods and building materials bought = packaging to the waste plant + material sent for recycling + residual + stock change', abs(c_in - c_out - ds) < TOL,
    'in %.3f, out %.3f, stock change %+.3f, residual %+.4f t' % (c_in, c_out, ds, c_in - c_out - ds))
chk('reef stock growth = electricity x 0.45 kg/kWh, and equals the off-site seawater record', abs(reef - f('f-el-accretion') * P['accretion_kg_kwh']) < TOL
    and abs(reef - L['offsiteRecords'][0]['value']) < TOL, '%.1f t from %.0f MWh' % (reef, f('f-el-accretion')))
chk('material installed in maintenance = material removed', all(abs(f('f-install-' + t) - f('f-remove-' + t)) < 1e-9 for t in ('hulls', 'buildings', 'city-plant')))
built = sum(stocks[s]['closing'] for s in ('fc2m-s-hull', 'fc2m-s-structure', 'fc2m-s-fitout', 'fc2m-s-goods', 'fc2m-s-plant'))
nm = L['design']['nonMaterialLoadsForFloatingCheck']
draft = (built + nm['storedWaterTonnes'] + nm['peopleTonnes']) / (P['platform_m2'] * P['seawater_t_m3'])
chk('floating check recomputed from exported stocks', abs(draft - kp['draft_m']) < 1e-4, '%.2f m' % draft)
lines.append('%-13s %s' % ('NOT CHECKED', 'mass on the waste plant (closed in the waste design); electricity on the switchgear (closed in the energy design); '
                           'balances of the suppliers, reprocessors and disposal sites; material type by type'))

# ---- performance and requirements ----
lines.append(''); lines.append('== Performance against evidence and requirements ==')
chk('built stock per person within 10-60 t', 10 <= kp['stock_per_person'] <= 60, '%.1f t' % kp['stock_per_person'])
chk('K1 net-positive, ordinary year, >= +10 %', kp['net_t'] > 0 and kp['net_pct'] >= 10, '%+.0f t, %+.1f %% of primary material drawn' % (kp['net_t'], kp['net_pct']))
chk('K2 net-positive, hard year', HK['net_t'] > 0, '%+.0f t, %+.1f %%' % (HK['net_t'], HK['net_pct']), expect_fail=True)
chk('K3 net-positive without growing mineral', kp['net_without_accretion'] > 0, '%+.0f t' % kp['net_without_accretion'], expect_fail=True)
chk('K4 energy margin of all five designs stays >= +10 % in an ordinary year', kp['energy_margin_left_pct'] >= 10 and f('f-el-accretion') <= E['cap_typical'],
    '%.0f of %.0f MWh spare used, %.1f %% left' % (f('f-el-accretion'), E['spare_typical'], kp['energy_margin_left_pct']))
chk('K5 reef mesh no larger than the platforms', kp['mesh_m2'] <= P['mesh_limit_m2'], '%.0f of %.0f m2' % (kp['mesh_m2'], P['mesh_limit_m2']))
chk('K6 at least 70 % of discarded durables and removed material kept from disposal', kp['kept_from_disposal_pct'] >= 70, '%.1f %%' % kp['kept_from_disposal_pct'])
chk('K8 draft within the assumed hull', draft <= kp['draft_limit_m'], '%.2f of %.1f m' % (draft, kp['draft_limit_m']))
lines.append('%-13s %s' % ('UNTESTED', 'K9 harbour use, ecology and supply of salvaged material; what reprocessors actually recycle; strength and value of the grown mineral'))
for k, v in sens.items():
    chk('sensitivity %s stays net-positive' % k, v['net_t'] > 0, '%+.0f t (%+.1f %%)' % (v['net_t'], v['net_pct']),
        expect_fail=k in ('no_accretion', 'secondary_share_40pct', 'goods_plus_15pct', 'goods_recycled_content_0', 'reprocessors_recycle_85pct_of_what_they_get'))
lines.append(''); lines.append('NOT DONE: official DTDL parser validation; import into Azure Digital Twins; structural design; embodied carbon; construction phase; cost; harbour and ecology studies.')
lines.append('RESULT: %d unexpected failure(s)' % fails)
open(os.path.join(HERE, 'checks.txt'), 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
raise SystemExit(1 if fails else 0)
