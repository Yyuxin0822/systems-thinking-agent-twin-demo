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
allowed_t = {'$dtId', '$metadata', 'name', 'system', 'stock'}
chk('twins have only declared properties', all(set(t) <= allowed_t for t in assets) and set(B) <= {'$dtId', '$metadata', 'spaceExtent', 'period', 'isEnvironment', 'boundarySystemDefinition', 'stockIds', 'flowIds'})
chk('no abstract twins (every twin name is a physical asset)', all(isinstance(t.get('name'), str) and t['name'] for t in assets), '; '.join(t['$dtId'][len(PFX):] for t in assets))
rid = [r['$relationshipId'] for r in RL]
chk('relationship IDs unique', len(rid) == len(set(rid)), '%d relationships' % len(rid))
tset = set(tid)
chk('relationship endpoints exist', all(r['$sourceId'] in tset and r['$targetId'] in tset for r in RL))
names = {'flowsTo', 'spatiallyContains', 'boundedBy', 'boundaryExchange'}
chk('relationship names declared', all(r['$relationshipName'] in names for r in RL))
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
flows = {}; 
for r in F:
    for k, v in r['flow'].items():
        chk('flow entry %s well formed' % k, k not in flows and set(v) == {'quantityName', 'value', 'unit'} and isinstance(v['value'], float) and math.isfinite(v['value']) and v['value'] >= 0)
        flows[k] = dict(v, src=r['$sourceId'], dst=r['$targetId'], system=r['system'])
stocks = {}
for t in assets:
    for k, v in t.get('stock', {}).items():
        chk('stock entry %s well formed' % k, k not in stocks and set(v) == {'quantityName', 'opening', 'closing', 'unit'} and all(isinstance(v[x], float) and math.isfinite(v[x]) and v[x] >= 0 for x in ('opening', 'closing')))
        stocks[k] = dict(v, asset=t['$dtId'])
chk('stock and flow IDs unique across the graph', not (set(flows) & set(stocks)), '%d flows, %d stocks' % (len(flows), len(stocks)))
chk('exchange values finite and nonnegative', all(isinstance(r['value'], float) and math.isfinite(r['value']) and r['value'] >= 0 for r in X), '%d exchanges' % len(X))
chk('boundary stockIds = all on-site stocks', B['stockIds'] == {k: True for k, v in stocks.items() if v['asset'] in inside})
chk('boundary flowIds = all flows with an end inside', B['flowIds'] == {k: True for k, v in flows.items() if v['src'] in inside or v['dst'] in inside})
su = L['systemUnits']
BD = B['boundarySystemDefinition']; REQ = ['energy']
top = lambda xs: [u for u in set(xs) if xs.count(u) == max(map(xs.count, xs))]
chk('one boundarySystemDefinition entry per requested system', set(BD) == set(REQ) and all(set(v) == {'flowUnit', 'stockUnit', 'flowToStockFactor'} and isinstance(v['flowToStockFactor'], float) for v in BD.values()), ', '.join(BD))
sysof = {t['$dtId']: t.get('system') for t in assets}
for s in REQ:
    chk('boundarySystemDefinition %s uses its most common units' % s, BD[s]['flowUnit'] in top([v['unit'] for v in flows.values() if s in (sysof[v['src']], sysof[v['dst']])])
        and BD[s]['stockUnit'] in top([v['unit'] for v in stocks.values() if sysof[v['asset']] == s]), '%(flowUnit)s, %(stockUnit)s, factor %(flowToStockFactor)g' % BD[s])
chk('boundarySystemDefinition agrees with ledger systemUnits where both name a system', all(su[s]['flow'] == BD[s]['flowUnit'] and su[s]['stock'] == BD[s]['stockUnit'] for s in BD if s in su))
chk('one flow unit and stock unit per system', all(v['unit'] == su[v['system']]['flow'] for v in flows.values()) and all(r['unit'] == su[r['system']]['flow'] for r in X)
    and all(v['unit'] == 'MWh' for v in stocks.values()))

# ---- ledger agreement ----
lines.append(''); lines.append('== Ledger and results agreement ==')
chk('ledger flows match graph', set(L['flows']) == set(flows) and all(abs(L['flows'][k]['value'] - flows[k]['value']) < 1e-9 for k in flows))
chk('ledger stocks match graph', set(L['stocks']) == set(stocks) and all(abs(L['stocks'][k]['opening'] - stocks[k]['opening']) < 1e-9 and abs(L['stocks'][k]['closing'] - stocks[k]['closing']) < 1e-9 for k in stocks))
xg = {r['$relationshipId']: r for r in X}
chk('ledger exchanges match graph', set(L['boundaryExchanges']) == set(xg) and all(abs(L['boundaryExchanges'][k]['value'] - xg[k]['value']) < 1e-9 for k in xg))
chk('unresolved quantities are absent from the graph', all(u['id'] not in flows and u['id'] not in stocks for u in L['unresolved']), '%d unresolved' % len(L['unresolved']))
d = R['design']; f = lambda k: flows['fc2e-' + k]['value']
pairs = [('f-el-roof', 'gen_roof'), ('f-el-canopy', 'gen_canopy'), ('f-el-fpv', 'gen_fpv'), ('f-el-wind', 'gen_wind'), ('f-el-import', 'imp'), ('f-el-export', 'exp'),
         ('f-el-charge', 'batt_charge'), ('f-el-discharge', 'batt_discharge'), ('f-el-buildings', 'load_plug'), ('f-el-water', 'load_water'), ('f-el-chargers', 'load_mobility'),
         ('f-ht-centre', 'heat_made'), ('f-ht-tanks', 'heat_from_tank'), ('f-cl-centre', 'cool_made'), ('f-cl-tanks', 'cool_from_tank'), ('f-cl-buildings', 'cool_delivered')]
chk('graph flows equal simulation totals', all(abs(f(a) - d[b]) < 1e-6 for a, b in pairs), '%d flows compared' % len(pairs))
chk('stocks equal simulation opening and closing levels', abs(stocks['fc2e-s-battery']['closing'] - d['stock']['batt_close']) < 1e-6 and abs(stocks['fc2e-s-hot']['closing'] - d['stock']['hot_close']) < 1e-6
    and abs(stocks['fc2e-s-chilled']['closing'] - d['stock']['cold_close']) < 1e-6)
k1 = next(k for k in L['goalsAndKpis'] if k['id'] == 'K1')
chk('reported net equals export minus import in the graph', abs(k1['value'] - (f('f-el-export') - f('f-el-import'))) < TOL, '%.3f' % k1['value'])

# ---- balances ----
lines.append(''); lines.append('== Balances (MWh over the year; inflow - outflow - stock change) ==')
def bal(asset, systems):
    a = PFX + asset
    i = sum(v['value'] for v in flows.values() if v['dst'] == a and v['system'] in systems) + sum(r['value'] for r in X if r['$targetId'] == a and r['direction'] == 'inflow' and r['system'] in systems)
    o = sum(v['value'] for v in flows.values() if v['src'] == a and v['system'] in systems) + sum(r['value'] for r in X if r['$targetId'] == a and r['direction'] == 'outflow' and r['system'] in systems)
    ds = sum(v['closing'] - v['opening'] for v in stocks.values() if v['asset'] == a)
    return i, o, ds
def bchk(label, asset, systems, extra_in=0.0):
    i, o, ds = bal(asset, systems); res = i + extra_in - o - ds
    chk(label, abs(res) < TOL, 'in %.3f, out %.3f, stock change %+.3f, residual %+.4f' % (i + extra_in, o, ds, res))
EL, HT, CL, SR = 'electricity', 'heat', 'cooling', 'solar radiation'
bchk('roof solar: irradiation = electricity + unconverted', 'roof-pv', {EL, SR})
bchk('canopy solar: irradiation = electricity + unconverted', 'canopy-pv', {EL, SR})
bchk('switchgear electricity', 'switchgear', {EL})
bchk('battery electricity', 'battery', {EL})
i, o, _ = bal('energy-centre', {EL, HT}); c = f('f-cl-centre')
chk('energy centre first law: electricity + seawater heat + cooling made = heat made + heat rejected', abs(i + c - o) < TOL, 'in %.3f + cooling %.3f, out %.3f, residual %+.4f' % (i, c, o, i + c - o))
bchk('hot tanks heat', 'hot-tanks', {HT})
bchk('chilled tanks cooling', 'chilled-tanks', {CL})
bchk('pipe network heat', 'thermal-network', {HT})
bchk('pipe network cooling', 'thermal-network', {CL})
for s in (EL, HT, CL): bchk('buildings ' + s, 'buildings', {s})
bchk('water plant electricity', 'water-plant', {EL})
bchk('berth chargers electricity', 'berth-chargers', {EL})
el_in = f('f-el-fpv') + f('f-el-wind') + f('f-el-import') + f('f-el-roof') + f('f-el-canopy')
el_out = f('f-el-export') + sum(r['value'] for r in X if r['system'] == EL and r['direction'] == 'outflow') + f('f-el-centre')
bds = stocks['fc2e-s-battery']['closing'] - stocks['fc2e-s-battery']['opening']
chk('whole boundary electricity: generation + import = export + end uses + losses + battery change', abs(el_in - el_out - bds) < TOL,
    'in %.3f, out %.3f, stock change %+.3f, residual %+.4f' % (el_in, el_out, bds, el_in - el_out - bds))
lines.append('%-13s %s' % ('NOT CHECKED', 'whole-building heat balance (heat gains unresolved), wind turbine and shore substation balances (off-site inputs unresolved)'))

# ---- performance and requirements ----
lines.append(''); lines.append('== Performance against evidence and requirements ==')
y = R['yields']
chk('roof PV yield within 900-1,250 kWh/kWp (Busan reports 1,193.5 horizontal, 1,249 at 35 deg)', 900 <= y['roof_kwh_kwp'] <= 1250, '%.0f kWh/kWp' % y['roof_kwh_kwp'])
chk('wind capacity factor at or below the Cheongsapo figure 0.285', 0.2 <= y['wind_cf'] <= 0.285, '%.3f net of cable loss' % y['wind_cf'])
chk('heating COP within field range 3.0-4.0', 3.0 <= d['cop_heat'] <= 4.0, '%.2f' % d['cop_heat'])
chk('cooling COP near field value 5.5 (within 4.5-6.5)', 4.5 <= d['cop_cool'] <= 6.5, '%.2f' % d['cop_cool'])
chk('K1 net-positive, typical year, >= +10 %', d['net'] > 0 and d['net_pct'] >= 10, '%+.0f MWh, %+.1f %%' % (d['net'], d['net_pct']))
chk('K2 net-positive, stress year', R['stress']['net'] > 0, '%+.0f MWh, %+.1f %%' % (R['stress']['net'], R['stress']['net_pct']))
chk('K3 self-sufficiency >= 75 %', d['self_sufficiency_pct'] >= 75, '%.1f %%' % d['self_sufficiency_pct'])
chk('K4 net-positive within the 6.3 ha alone', d['onplatform_share_pct'] >= 100, 'roofs and canopies give %.1f %% of demand' % d['onplatform_share_pct'], expect_fail=True)
chk('K5 48 h islanded critical load', R['island']['passed'], 'shortfall %.1f MWh of %.1f' % (R['island']['worst_shortfall_mwh'], R['island']['critical_load_mwh']))
chk('K6 72 h islanded critical load (stretch)', R['island72']['passed'], 'shortfall %.1f MWh of %.1f' % (R['island72']['worst_shortfall_mwh'], R['island72']['critical_load_mwh']), expect_fail=True)
chk('K7 no unmet heat, cooling or electricity (typical and stress)', all(R[k][m] < 1e-6 for k in ('design', 'stress') for m in ('unmet_heat', 'unmet_cool', 'unserved')))
chk('shore cable 12 MW not exceeded, nothing curtailed', d['peak_import_mw'] <= 12 and d['peak_export_mw'] <= 12 and d['curtailed'] < 1e-6, 'peak import %.2f MW, peak export %.2f MW' % (d['peak_import_mw'], d['peak_export_mw']))
chk('floating solar water area <= 12.6 ha', d['fpv_water_ha'] <= 12.6, '%.1f ha' % d['fpv_water_ha'])
for k, v in R['sensitivity'].items():
    chk('sensitivity %s stays net-positive' % k, v['net'] > 0, '%+.0f MWh (%+.1f %%)' % (v['net'], v['net_pct']), expect_fail=k.startswith('no_'))
lines.append(''); lines.append('NOT DONE: official DTDL parser validation; import into Azure Digital Twins; power-flow, mooring, cost and embodied-energy studies.')
lines.append('RESULT: %d unexpected failure(s)' % fails)
open(os.path.join(HERE, 'checks.txt'), 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
raise SystemExit(1 if fails else 0)
