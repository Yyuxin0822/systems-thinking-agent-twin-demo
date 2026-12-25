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
W, SA, EL = 'water', 'salt', 'electricity'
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
BD = B['boundarySystemDefinition']; REQ = ['water']
top = lambda xs: [u for u in set(xs) if xs.count(u) == max(map(xs.count, xs))]
chk('one boundarySystemDefinition entry per requested system', set(BD) == set(REQ) and all(set(v) == {'flowUnit', 'stockUnit', 'flowToStockFactor'} and isinstance(v['flowToStockFactor'], float) for v in BD.values()), ', '.join(BD))
sysof = {t['$dtId']: t.get('system') for t in assets}
for s in REQ:
    chk('boundarySystemDefinition %s uses its most common units' % s, BD[s]['flowUnit'] in top([v['unit'] for v in flows.values() if s in (sysof[v['src']], sysof[v['dst']])])
        and BD[s]['stockUnit'] in top([v['unit'] for v in stocks.values() if sysof[v['asset']] == s]), '%(flowUnit)s, %(stockUnit)s, factor %(flowToStockFactor)g' % BD[s])
chk('boundarySystemDefinition agrees with ledger systemUnits where both name a system', all(su[s]['flow'] == BD[s]['flowUnit'] and su[s]['stock'] == BD[s]['stockUnit'] for s in BD if s in su))
chk('one flow unit and stock unit per system', all(v['unit'] == su[v['system']]['flow'] for v in flows.values()) and all(r['unit'] == su[r['system']]['flow'] for r in X)
    and all(v['unit'] == su[W]['stock'] for v in stocks.values()))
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
f = lambda k: flows['fc2w-' + k]['value']
x = lambda k: xg[PFX + 'x-' + k]['value']
D = R['design']; a = D['annual']; el = D['electricity']; kp = D['kpi']
pairs = [('f-w-roof-runoff', a['roof_runoff']), ('f-w-rain-draw', a['rain_draw']), ('f-w-sea-feed', a['sea_feed']), ('f-w-permeate', a['swro']), ('f-w-brine', a['brine']),
         ('f-w-mains', a['mains']), ('f-w-pot-bld', a['pot_to_bld']), ('f-w-rec-bld', a['rec_to_bld']), ('f-w-wastewater', a['wastewater']), ('f-w-export', a['export']),
         ('f-w-surplus', a['surplus']), ('f-s-brine', D['salt']['brine']), ('f-e-swro-plant', el['swro']), ('f-e-reclamation-plant', el['reclamation'])]
chk('graph flows equal simulation results', all(abs(f(k) - v) < 1e-3 for k, v in pairs), '%d flows compared' % len(pairs))
k1 = f('f-w-export') - f('f-w-mains')
chk('ledger K1 equals export minus mains in the graph', abs(L['goalsAndKpis'][0]['value'] - k1) < TOL, '%.3f m3' % k1)

# ---- balances ----
lines.append(''); lines.append('== Balances (total over the year; inflow - outflow = closing stock - opening stock) ==')
def bal(key, system):
    t = PFX + key
    i = sum(v['value'] for v in flows.values() if v['dst'] == t and v['system'] == system) + sum(r['value'] for r in X if r['$targetId'] == t and r['system'] == system and r['direction'] == 'inflow')
    o = sum(v['value'] for v in flows.values() if v['src'] == t and v['system'] == system) + sum(r['value'] for r in X if r['$targetId'] == t and r['system'] == system and r['direction'] == 'outflow')
    ds = sum(v['closing'] - v['opening'] for v in stocks.values() if v['asset'] == t) if system == W else 0.0
    return i, o, ds
def bchk(name, key, system, unit):
    i, o, ds = bal(key, system)
    chk(name, abs(i - o - ds) < TOL and i > 0, 'in %.3f, out %.3f, stock change %+.3f, residual %+.4f %s' % (i, o, ds, i - o - ds, unit))
for key, nm in (('roof-catchment', 'roofs and canopies'), ('rain-cistern', 'rain cistern'), ('seawater-intake', 'seawater intake'), ('swro-plant', 'reverse osmosis plant'),
                ('potable-works', 'drinking water works'), ('potable-reservoirs', 'drinking water reservoirs'), ('pipe-network', 'pipe network'), ('buildings', 'buildings'),
                ('reclamation-plant', 'reclamation plant'), ('reclaimed-tanks', 'reclaimed water tanks'), ('rain-gardens', 'rain gardens and deck'), ('outfall', 'outfall')):
    bchk('water: ' + nm, key, W, 'm3')
for key, nm in (('seawater-intake', 'seawater intake'), ('swro-plant', 'reverse osmosis plant'), ('outfall', 'outfall')):
    bchk('salt: ' + nm, key, SA, 't')
for key, nm in (('swro-plant', 'reverse osmosis plant'), ('potable-works', 'drinking water works'), ('reclamation-plant', 'reclamation plant'), ('reclaimed-tanks', 'reclaimed water station')):
    bchk('electricity: ' + nm, key, EL, 'MWh')
w_in = sum(r['value'] for r in X if r['system'] == W and r['direction'] == 'inflow') + f('f-w-mains')
w_out = sum(r['value'] for r in X if r['system'] == W and r['direction'] == 'outflow') + f('f-w-export')
ds = sum(v['closing'] - v['opening'] for v in stocks.values())
chk('whole boundary water: rain + seawater + mains = evaporation + drainage + leakage + sludge + outfall + export + stock change', abs(w_in - w_out - ds) < TOL,
    'in %.3f, out %.3f, stock change %+.3f, residual %+.4f m3' % (w_in, w_out, ds, w_in - w_out - ds))
rain_all = x('w-rain-roofs') + x('w-rain-deck')
chk('rain on roofs, canopies, gardens and deck = rain depth x 63,000 m2', abs(rain_all - kp['rain_mm'] / 1000 * R['params']['platform_m2']) < TOL and abs(R['areas']['total_m2'] - R['params']['platform_m2']) < 1e-6,
    '%.3f m3' % rain_all)
chk('reverse osmosis recovery 45 %', abs(f('f-w-permeate') / f('f-w-sea-feed') - 0.45) < 1e-5, '%.4f' % (f('f-w-permeate') / f('f-w-sea-feed')))
chk('wastewater = 90 % of water delivered to buildings', abs(f('f-w-wastewater') / (f('f-w-pot-bld') + f('f-w-rec-bld')) - 0.9) < 1e-5)
chk('water delivered to buildings = 12,000 people x 100 L x 365 days', abs(f('f-w-pot-bld') + f('f-w-rec-bld') - 438000) < TOL, '%.3f m3' % (f('f-w-pot-bld') + f('f-w-rec-bld')))
lines.append('%-13s %s' % ('NOT CHECKED', 'salt on the drinking water works, reservoirs, buildings, reclamation plant and reclaimed tanks (downstream salt unresolved); '
                           'electricity on the switchgear (closed in the energy design); balances of the two off-site twins'))

# ---- performance and requirements ----
lines.append(''); lines.append('== Performance against evidence and requirements ==')
S = R['stress']; SK = S['kpi']; budget = R['energy_budget_mwh']; sz = D['sizing']; sens = R['sensitivity']
chk('realised roof runoff coefficient within 0.80-0.90', 0.80 <= kp['roof_runoff_coef'] <= 0.90, '%.3f' % kp['roof_runoff_coef'])
chk('brine salinity as expected for 45 % recovery of 34 kg/m3 seawater (60-63 kg/m3)', 60 <= f('f-s-brine') / f('f-w-brine') * 1000 <= 63, '%.1f kg/m3' % (f('f-s-brine') / f('f-w-brine') * 1000))
chk('garden evapotranspiration below the reference', kp['garden_et_mm'] <= kp['et0_mm'], '%.0f of %.0f mm' % (kp['garden_et_mm'], kp['et0_mm']))
chk('peak simulated day within firm reverse osmosis capacity (one train out)', kp['max_swro_day'] <= sz['swro_firm_m3d'] + 1e-6, '%.0f of %.0f m3/day' % (kp['max_swro_day'], sz['swro_firm_m3d']))
chk('peak simulated day within reclamation plant capacity', kp['max_mbr_day'] <= sz['mbr_m3d'], '%.0f of %.0f m3/day' % (kp['max_mbr_day'], sz['mbr_m3d']))
chk('K1 net-positive, typical year, >= +10 %', kp['net_mainland'] > 0 and kp['net_pct'] >= 10, '%+.0f m3, %+.1f %% of delivered water' % (kp['net_mainland'], kp['net_pct']))
chk('K2 net-positive, hard year', SK['net_mainland'] > 0, '%+.0f m3, %+.1f %%' % (SK['net_mainland'], SK['net_pct']))
chk('K3 self-supply >= 99 %, typical year', kp['self_supply_pct'] >= 99, '%.2f %%' % kp['self_supply_pct'])
chk('K3 self-supply >= 99 %, hard year', SK['self_supply_pct'] >= 99, '%.2f %%' % SK['self_supply_pct'], expect_fail=True)
chk('K4 no unmet drinking or reclaimed water, export delivered every day (typical and hard year)',
    all(r['annual'][m] < 1e-6 for r in (D, S) for m in ('unmet_potable', 'unmet_reclaimed', 'export_short')))
chk('K5 72 h cut-off, typical year', R['cutoff_72h']['pass'], 'margin %.0f m3 of %.0f needed' % (R['cutoff_72h']['margin_m3'], R['cutoff_72h']['need_m3']))
chk('K5 72 h cut-off, hard year', R['cutoff_72h_stress_year']['pass'], 'margin %.0f m3 of %.0f needed' % (R['cutoff_72h_stress_year']['margin_m3'], R['cutoff_72h_stress_year']['need_m3']))
e_graph = sum(v['value'] for v in flows.values() if v['system'] == EL)
chk('K6 electricity within the energy design budget, typical year', e_graph <= budget, '%.1f of %.1f MWh' % (e_graph, budget))
chk('K6 electricity within the energy design budget, hard year', S['electricity']['total'] <= budget, '%.1f of %.1f MWh' % (S['electricity']['total'], budget), expect_fail=True)
used = (f('f-w-rec-net') + f('f-w-export')) / f('f-w-mbr-permeate') * 100
chk('K7 at least half of reclaimed water is reused', used >= 50, '%.1f %%' % used)
chk('K8 at least 70 % of roof runoff becomes drinking water', f('f-w-rain-draw') / f('f-w-roof-runoff') >= 0.70, '%.1f %%' % (100 * f('f-w-rain-draw') / f('f-w-roof-runoff')))
chk('K8 at least 90 % of deck runoff filtered (daily totals only)', kp['deck_runoff_filtered_pct'] >= 90, '%.0f %%' % kp['deck_runoff_filtered_pct'])
blend = x('s-outfall') / x('w-outfall') * 1000
lines.append('%-13s %s' % ('UNTESTED', 'K9 harbour salinity: outfall leaves at %.1f kg/m3 against 34 in the harbour; mixing in the harbour is not modelled' % blend))
lines.append('%-13s %s' % ('UNTESTED', 'K10 acceptance of reclaimed water for laundry; K11 nutrient and pathogen loads'))
chk('no drinking water made from wastewater in the chosen design', D['reuse_frac'] == 0)
chk('water plant and tanks take under 10 % of the hull area', R['space']['hull_share_pct'] < 10, '%.0f m2, %.1f %%' % (R['space']['hull_total_m2'], R['space']['hull_share_pct']))
for k, v in sens.items():
    chk('sensitivity %s stays net-positive' % k, v['net_m3'] > 0, '%+.0f m3 (%+.1f %%), mains %.0f m3' % (v['net_m3'], v['net_pct'], v['mains_m3']), expect_fail=(k == 'no_shore_offtake'))
for k, v in sens.items():
    chk('sensitivity %s stays within the electricity budget' % k, v['over_energy_budget_mwh'] <= 0, '%+.1f MWh against budget' % v['over_energy_budget_mwh'],
        expect_fail=k in ('demand_plus_25pct', 'demand_at_korean_metered_166_L', 'network_leakage_10pct', 'desalination_at_4.5_kWh_m3', 'no_cistern', 'laundry_on_drinking_water'))
lines.append(''); lines.append('NOT DONE: official DTDL parser validation; import into Azure Digital Twins; hydraulic, treatment-process, outfall-mixing and sub-daily storm models; cost; hull structure and buoyancy.')
lines.append('RESULT: %d unexpected failure(s)' % fails)
open(os.path.join(HERE, 'checks.txt'), 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
raise SystemExit(1 if fails else 0)
