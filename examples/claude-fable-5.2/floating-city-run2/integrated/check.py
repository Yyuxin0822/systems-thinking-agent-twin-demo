#!/usr/bin/env python3
"""Local checks of the integrated graph.json, ledger.json and results.json. Writes checks.txt.

Reads the five single-system folders next to this one, and never writes to them.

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
chk('twins have only declared properties', all(set(t) <= {'$dtId', '$metadata', 'name', 'system', 'stock'} for t in assets)
    and set(B) <= {'$dtId', '$metadata', 'spaceExtent', 'period', 'isEnvironment', 'boundarySystemDefinition', 'stockIds', 'flowIds'})
chk('every twin is a named physical asset', all(isinstance(t.get('name'), str) and t['name'] for t in assets), '%d assets' % len(assets))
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
BD = B['boundarySystemDefinition']; REQ = ['energy', 'water', 'waste', 'food', 'materials']
top = lambda xs: [u for u in set(xs) if xs.count(u) == max(map(xs.count, xs))]
chk('one boundarySystemDefinition entry per requested system', set(BD) == set(REQ) and all(set(v) == {'flowUnit', 'stockUnit', 'flowToStockFactor'} and isinstance(v['flowToStockFactor'], float) for v in BD.values()), ', '.join(BD))
sysof = {t['$dtId']: t.get('system') for t in assets}
for s in REQ:
    chk('boundarySystemDefinition %s uses its most common units' % s, BD[s]['flowUnit'] in top([v['unit'] for v in flows.values() if s in (sysof[v['src']], sysof[v['dst']])])
        and BD[s]['stockUnit'] in top([v['unit'] for v in stocks.values() if sysof[v['asset']] == s]), '%(flowUnit)s, %(stockUnit)s, factor %(flowToStockFactor)g' % BD[s])
chk('boundarySystemDefinition agrees with ledger systemUnits where both name a system', all(su[s]['flow'] == BD[s]['flowUnit'] and su[s]['stock'] == BD[s]['stockUnit'] for s in BD if s in su))
chk('one flow unit and stock unit per system', all(v['unit'] == su[v['system']]['flow'] for v in flows.values()) and all(r['unit'] == su[r['system']]['flow'] for r in X)
    and all(v['unit'] == su[L['stocks'][k]['system']]['stock'] for k, v in stocks.items()))
off = sorted(k for k, v in stocks.items() if v['asset'] not in inside)
chk('stocks sit on assets, not on the site twin; the only off-site stock is the reef deposit, kept out of the boundary', all(v['asset'] != site for v in stocks.values()) and off == ['fc2m-s-reef'])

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

# ---- merge checks ----
lines.append(''); lines.append('== Merge: shared assets and double counting ==')
UP = os.path.dirname(HERE)
SRC = {n: json.load(open(os.path.join(UP, n, 'graph.json')))['digitalTwinsGraph'] for n in L['sourceDesigns']}
SRES = {n: json.load(open(os.path.join(UP, n, 'results.json'))) for n in L['sourceDesigns']}
sflow = {k: v['value'] for g in SRC.values() for r in g['relationships'] if r['$relationshipName'] == 'flowsTo' for k, v in r['flow'].items()}
sx = {r['$relationshipId']: r['value'] for g in SRC.values() for r in g['relationships'] if r['$relationshipName'] == 'boundaryExchange'}
src_twins = {t['$dtId'] for g in SRC.values() for t in g['digitalTwins'] if not t['$dtId'].endswith('-boundary')}
placeholders = {{'energy': 'FC2E-', 'water': 'FC2W-', 'waste': 'FC2S-', 'food': 'FC2F-', 'materials': 'FC2M-'}[d['design']] + d['twin'] for d in L['droppedPlaceholders']}
kept = {PFX + t.split('-', 1)[1] for t in src_twins - placeholders}
chk('every single-design asset is in the merged graph once; placeholders are gone', kept == {t['$dtId'] for t in assets},
    '%d single-design twins -> %d assets; %d merged, %d placeholders dropped' % (len(src_twins), len(assets), len(L['mergedAssets']), len(placeholders)))
dropped = {d['relationship'] for d in L['droppedDoubleCounts']}; changed = {c['was']: c for c in L['changedFromSingleDesigns']}
keep_ok = all(abs(flows[k]['value'] - v) < 1e-9 for k, v in sflow.items() if k in flows)
n_src = sum(1 for g in SRC.values() for r in g['relationships'] if r['$relationshipName'] in ('flowsTo', 'boundaryExchange'))
chk('every single-design transfer is kept unchanged, changed with a reason, or dropped with a reason', keep_ok and n_src - len(dropped) + 1 == len(F) + len(X),
    '%d transfers in five designs; %d dropped, %d changed, 1 added; %d in the merged graph' % (n_src, len(dropped), len(changed), len(F) + len(X)))
chk('double count: food waste (food design) = food waste collected (waste design)', abs(sflow['fc2f-f-waste'] - SRES['waste']['design']['kpi']['city_waste'] + sflow['fc2m-f-packaging']) < 0.05,
    'food %.3f t; waste design city waste %.3f t less packaging and goods %.3f t' % (sflow['fc2f-f-waste'], SRES['waste']['design']['kpi']['city_waste'], sflow['fc2m-f-packaging']))
chk('double count: bales (materials design) = bales (waste design)', abs(sflow['fc2m-f-bales'] - sflow['fc2s-f-m-bales']) < TOL, '%.1f t' % sflow['fc2s-f-m-bales'])
chk('double count: sludge cake (waste design) holds the sludge water the water design sent out', sflow['fc2s-f-m-sludge'] > sx['FC2W-x-w-sludge-water'] > 0,
    'cake %.3f t, of which water %.3f m3' % (sflow['fc2s-f-m-sludge'], sx['FC2W-x-w-sludge-water']))
C_ = L['combined']; ce = C_['electricity']
w_el = sum(v['value'] for k, v in flows.items() if v['src'] == PFX + 'switchgear' and v['system'] == 'electricity' and (k.startswith('fc2w-') or k == 'fc2i-f-e-reclamation-plant'))
chk('water plant electricity fits inside the allowance the energy design gave it', w_el <= sx['FC2E-x-el-water-use'], '%.1f of %.1f MWh' % (w_el, sx['FC2E-x-el-water-use']))
chk('spare electricity the waste design passed out now arrives at the switchgear as engine output less waste plant loads',
    abs(ce['biogas_generation'] - ce['loads_added']['waste'] - sx['FC2S-x-el-surplus']) < TOL, '%.3f MWh' % sx['FC2S-x-el-surplus'])
mp = SRES['materials']['params']; spare_assumed = mp['energy_net'] + mp['water_under_budget'] + mp['waste_surplus'] - mp['food_use']
chk('spare electricity assumed by the materials design is still there', abs(spare_assumed - (ce['net'] + ce['loads_added']['reef'])) < 3.0,
    'assumed %.1f, found %.1f MWh (the difference is treating the press liquor)' % (spare_assumed, ce['net'] + ce['loads_added']['reef']))

# ---- balances ----
lines.append(''); lines.append('== Balances for every on-site asset (total over the year; inflow - outflow = closing stock - opening stock) ==')
def tot(t, systems):
    i = sum(v['value'] for v in flows.values() if v['dst'] == t and v['system'] in systems) + sum(r['value'] for r in X if r['$targetId'] == t and r['system'] in systems and r['direction'] == 'inflow')
    o = sum(v['value'] for v in flows.values() if v['src'] == t and v['system'] in systems) + sum(r['value'] for r in X if r['$targetId'] == t and r['system'] in systems and r['direction'] == 'outflow')
    ds = sum(v['closing'] - v['opening'] for k, v in stocks.items() if v['asset'] == t and L['stocks'][k]['system'] in systems)
    return i, o, ds
EN = ('electricity', 'heat', 'cooling', 'solar radiation', 'fuel energy')
cake_water = sx['FC2W-x-w-sludge-water']; solids = sflow['fc2s-f-m-sludge'] - cake_water
JOINT = {  # asset -> (systems balanced together, expected residual, tolerance, note)
    'buildings|mass': ('buildings', ('food', 'material'), 0.0, 0.05, 'food and material together; 0.03 t rounding between the food and waste designs'),
    'reclamation-plant|mass': ('reclamation-plant', ('water', 'material'), -solids, TOL, 'water and press liquor in, reclaimed water and sludge cake out; residual is the %.3f t of sewage solids not recorded on the way in' % solids),
    'biogas-engine|energy': ('biogas-engine', EN, 0.0, TOL, 'biogas energy in, electricity and heat out'),
    'roof-pv|energy': ('roof-pv', EN, 0.0, TOL, 'sunlight in, electricity and unconverted sunlight out'),
    'canopy-pv|energy': ('canopy-pv', EN, 0.0, TOL, 'sunlight in, electricity and unconverted sunlight out'),
}
OPEN = {  # (asset, system) -> why it cannot close
    ('digester', 'fuel energy'): 'biogas energy appears here; chemical energy in the waste fed is unresolved (fc2s-u-waste-energy)',
    ('greenhouses', 'food'): 'crops grow from water, air and light; carbon fixed is unresolved (fc2f-u-carbon)', ('greenhouses', 'food energy'): 'made from sunlight; not tracked',
    ('vertical-farm', 'food'): 'crops grow from water, air and light (fc2f-u-carbon)', ('vertical-farm', 'food energy'): 'made from lamp light; not tracked',
    ('potable-works', 'salt'): 'salt is not followed past the drinking water works (fc2w-u-salt-downstream)', ('reclaimed-tanks', 'salt'): 'salt is not followed past the drinking water works (fc2w-u-salt-downstream)',
    ('rain-gardens', 'material'): 'compost spread; decay and soil building unresolved (fc2s-u-garden-uptake)'}
done = set(); npairs = 0
for key, (a, systems, exp, tol, note) in JOINT.items():
    i, o, ds = tot(PFX + a, systems); res = i - o - ds
    chk('%s: %s' % (a, ' + '.join(systems) if len(systems) < 3 else 'energy'), abs(res - exp) < tol and i > 0, 'in %.3f, out %.3f, stock change %+.3f, residual %+.3f | %s' % (i, o, ds, res, note))
    done |= {(a, s) for s in systems}
i, o, ds = tot(PFX + 'energy-centre', ('electricity', 'heat')); cool = tot(PFX + 'energy-centre', ('cooling',))[1]
chk('energy-centre: electricity + heat taken from seawater and from the chilled loop = heat delivered and rejected', abs(i + cool - o) < 0.1, 'in %.3f + %.3f, out %.3f, residual %+.3f MWh' % (i, cool, o, i + cool - o))
done |= {('energy-centre', s) for s in EN}
opens = []
for t in sorted(inside):
    a = t[len(PFX):]
    for s in sorted(su):
        if (a, s) in done: continue
        i, o, ds = tot(t, (s,))
        if i == 0 and o == 0 and ds == 0: continue
        res = i - o - ds
        if (a, s) in OPEN:
            opens.append('%-13s %s: %s | in %.3f, out %.3f, residual %+.3f | %s' % ('OPEN', a, s, i, o, res, OPEN[(a, s)])); continue
        npairs += 1
        chk('%s: %s' % (a, s), abs(res) < TOL, 'in %.3f, out %.3f, stock change %+.3f, residual %+.4f %s' % (i, o, ds, res, su[s]['stock']))
lines.extend(opens)
lines.append(''); lines.append('== Whole boundary (everything crossing the platform edge) ==')
def edge(systems):
    i = sum(r['value'] for r in X if r['system'] in systems and r['direction'] == 'inflow') + sum(v['value'] for v in flows.values() if v['system'] in systems and v['src'] not in inside and v['dst'] in inside)
    o = sum(r['value'] for r in X if r['system'] in systems and r['direction'] == 'outflow') + sum(v['value'] for v in flows.values() if v['system'] in systems and v['src'] in inside and v['dst'] not in inside)
    ds = sum(v['closing'] - v['opening'] for k, v in stocks.items() if L['stocks'][k]['system'] in systems and v['asset'] in inside)
    return i, o, ds
def echk(name, systems, exp, tol, unit, note):
    i, o, ds = edge(systems)
    chk(name, abs(i - o - ds - exp) < tol, 'in %.3f, out %.3f, stock change %+.3f, residual %+.3f %s | %s' % (i, o, ds, i - o - ds, unit, note))
grown = sum(v['value'] for v in flows.values() if v['system'] == 'food' and v['src'] in (PFX + 'greenhouses', PFX + 'vertical-farm'))
compost_in = sum(v['value'] for v in flows.values() if v['system'] == 'material' and v['dst'] == PFX + 'rain-gardens')
ei, eo, eds = edge(('electricity', 'heat', 'solar radiation', 'fuel energy')); ci, co, cds = edge(('cooling',))
eres = ei + co + cds - eo - eds; biogas = tot(PFX + 'digester', ('fuel energy',))[1]
chk('energy: electricity, heat, sunlight and biogas, with cooling delivered counted as heat taken in', abs(eres + biogas) < 0.2 and ci == 0,
    'in %.3f + %.3f removed by cooling, out %.3f, stock change %+.3f, residual %+.3f MWh | residual equals the biogas energy made from waste, whose own energy content is unresolved' % (ei, co + cds, eo, eds, eres))
echk('water, material and food together (1 m3 = 1 t)', ('water', 'material', 'food'), compost_in - grown - solids, 0.1, 't',
     'residual equals three named gaps: +%.1f t compost into soil, -%.3f t crops grown, -%.3f t sewage solids' % (compost_in, grown, solids))
echk('salt', ('salt',), tot(PFX + 'potable-works', ('salt',))[0] - tot(PFX + 'reclaimed-tanks', ('salt',))[1], TOL, 't', 'residual equals salt not followed through the buildings')
i, o, ds = tot(PFX + 'switchgear', ('electricity',))
lines.append('%-13s %s' % ('INCOMPLETE', 'off-site assets (floating solar, wind turbine, sea farm, reef frames, mainland partners) are not balanced: what they take from sun, wind, sea and their own suppliers is unresolved'))

# ---- combined performance ----
lines.append(''); lines.append('== Combined performance ==')
K = {k['id']: k for k in L['goalsAndKpis']}
exp_ = flows['fc2i-f-el-export']['value']; imp = flows['fc2e-f-el-import']['value']
chk('I1 value equals export minus import in the graph', abs(K['I1']['value'] - (exp_ - imp)) < TOL)
chk('I1 net-positive energy with every design connected, >= +10 % of consumption', exp_ - imp > 0 and ce['net_pct_of_consumption'] >= 10, '%+.1f MWh, %+.2f %% (energy design alone %+.1f MWh, %+.2f %%)' % (exp_ - imp, ce['net_pct_of_consumption'], ce['energy_design_alone']['net'], ce['energy_design_alone']['net_pct']))
chk('I2 net-positive water', flows['fc2w-f-w-export']['value'] - flows['fc2w-f-w-mains']['value'] > 0, '%+.0f m3' % (flows['fc2w-f-w-export']['value'] - flows['fc2w-f-w-mains']['value']))
disposal = sum(v['value'] for v in flows.values() if v['system'] == 'material' and v['dst'] in (PFX + 'incinerator', PFX + 'disposal-sites'))
outside = sum(v['value'] for v in flows.values() if v['src'] == PFX + 'district-kitchens')
chk('I3 value equals outside waste minus all disposal in the graph', abs(K['I3']['value'] - (outside - disposal)) < TOL, 'outside %.0f t, disposal %.1f t' % (outside, disposal))
chk('I3 net-positive waste with the materials residual included, >= +10 % of city waste', outside - disposal > 0 and C_['waste']['net_pct'] >= 10, '%+.1f t, %+.1f %%' % (outside - disposal, C_['waste']['net_pct']))
fe_out = sum(v['value'] for v in flows.values() if v['system'] == 'food energy' and v['dst'] == PFX + 'seaweed-buyers'); fe_in = sum(v['value'] for v in flows.values() if v['system'] == 'food energy' and v['src'] == PFX + 'wholesale-markets')
chk('I4 net-positive food', abs(K['I4']['value'] - (fe_out - fe_in)) < TOL and fe_out > fe_in, '%+.0f Gcal' % (fe_out - fe_in))
chk('I5 net-positive materials', K['I5']['value'] > 0 and abs(K['I5']['value'] - SRES['materials']['design']['kpi']['net_t']) < TOL, '%+.1f t' % K['I5']['value'])
h = C_['waste']; m = C_['materials']
chk('I6 hard year: spare electricity before the reef stays positive', ce['spare_in_poor_year_before_reef'] > 0, '%.0f MWh' % ce['spare_in_poor_year_before_reef'])
chk('I6 hard year: the reef can run at full rate', ce['spare_in_poor_year_before_reef'] >= ce['loads_added']['reef'], '%.0f MWh spare against %.0f MWh' % (ce['spare_in_poor_year_before_reef'], ce['loads_added']['reef']), expect_fail=True)
chk('I6 hard year: water', SRES['water']['stress']['kpi']['net_mainland'] > 0, '%+.0f m3' % SRES['water']['stress']['kpi']['net_mainland'])
chk('I6 hard year: waste with the materials residual', h['hard_net_t'] > 0, '%+.0f t (waste design alone %+.0f t)' % (h['hard_net_t'], h['hard_alone']), expect_fail=True)
chk('I6 hard year: food', C_['food']['hard_net_gcal'] > 0, '%+.0f Gcal' % C_['food']['hard_net_gcal'])
chk('I6 hard year: materials', m['hard_net_t'] > 0, '%+.0f t' % m['hard_net_t'], expect_fail=True)
chk('I7 net-positive inside the 6.3 ha', False, 'every design relies on an asset or partner outside the platforms', expect_fail=True)
sp = C_['space']; w = C_['water']
chk('I8 roofs: solar and greenhouses fit', sp['roofs_m2']['solar'] + sp['roofs_m2']['greenhouses'] <= sp['roofs_m2']['total'], '%.0f + %.0f of %.0f m2 (%.0f %%)' % (sp['roofs_m2']['solar'], sp['roofs_m2']['greenhouses'], sp['roofs_m2']['total'], sp['roofs_m2']['used_pct']))
chk('I8 deck: canopies, rain gardens and paving add up to the open deck', abs(sum(sp['deck_m2'][k] for k in ('canopies', 'rain_gardens', 'paved')) - sp['deck_m2']['total']) < 1 and sp['deck_m2']['total'] + sp['roofs_m2']['total'] == 63000)
chk('I8 hull floor: sized plant takes under 15 %', sp['hull_m2']['share_pct'] < 15, '%.0f m2, %.1f %%; market hall, repair centre, materials bank and battery room are not sized' % (sp['hull_m2']['total'], sp['hull_m2']['share_pct']))
chk('I8 reclamation plant carries its peak day plus press liquor', w['reclamation_peak_m3d'] <= w['reclamation_capacity_m3d'], '%.0f of %.0f m3/day' % (w['reclamation_peak_m3d'], w['reclamation_capacity_m3d']))
irrig = sum(v['value'] for v in flows.values() if v['system'] == 'water' and v['dst'] in (PFX + 'greenhouses', PFX + 'vertical-farm'))
chk('I8 reclaimed water: irrigation is met from the surplus', irrig < SRES['water']['design']['annual']['surplus'] and flows['fc2i-f-w-surplus']['value'] > 0, '%.0f m3 taken, %.0f m3 still to the outfall' % (irrig, flows['fc2i-f-w-surplus']['value']))
chk('I8 engine heat: greenhouse heat is met from spare heat', C_['heat']['left'] >= 0, '%.0f of %.0f MWh' % (C_['heat']['greenhouses'], C_['heat']['engine_spare']))
chk('I8 draft within the assumed 6.0 m', C_['draft_m'] <= 6.0, '%.2f m' % C_['draft_m'])
lines.append('%-13s %s' % ('REPORTED', 'I9 bridge traffic: %.1f truck loads a day from all designs; no city limit was set' % C_['bridge_loads']['per_day']))
lines.append('%-13s %s' % ('UNTESTED', 'I10 the five outside dependencies (shore water user, outside food waste, sea lease and seaweed buyers, reef permits, reprocessors) and acceptance by residents and harbour users'))
lines.append('%-13s %s' % ('UNTESTED', 'hourly electricity dispatch with the added loads; nutrient, carbon and cost accounts; harbour mixing of the outfall; coincidence of the hard years'))
lines.append(''); lines.append('NOT DONE: official DTDL parser validation; import into Azure Digital Twins; any re-run of the five single-system simulations.')
lines.append('RESULT: %d unexpected failure(s)' % fails)
open(os.path.join(HERE, 'checks.txt'), 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
raise SystemExit(1 if fails else 0)
