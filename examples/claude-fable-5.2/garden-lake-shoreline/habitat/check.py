#!/usr/bin/env python3
"""Independent check of the exported files.  Reads graph.json, ledger.json and results.json only
(does not import the model) and writes validation.json and checks.txt.

These are local checks.  They are not the official DTDL parser and not an Azure Digital Twins import."""
import json, math, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
L = lambda n: json.load(open(os.path.join(HERE, n)))
graph, ledger, results, model = L('graph.json'), L('ledger.json'), L('results.json'), L('model.json')
out = []
def chk(cid, name, ok, detail=''):
    out.append(dict(id=cid, name=name, passed=bool(ok), detail=detail))

twins = graph['digitalTwinsGraph']['digitalTwins']; rels = graph['digitalTwinsGraph']['relationships']
ids = [t['$dtId'] for t in twins]; tw = {t['$dtId']: t for t in twins}
model_ids = {m['@id'] for m in model}
bnd = [t for t in twins if t['$metadata']['$model'].endswith('SpatiotemporalBoundary;2')]
chk('S-01', 'Explorer envelope and file version', graph['digitalTwinsFileInfo'] == {'fileVersion': '1.0.0'} and graph['digitalTwinsModels'] == model)
chk('S-02', 'Twin IDs unique and share the design prefix', len(ids) == len(set(ids)) and all(i.startswith('gls-hab-') for i in ids), '%d twins' % len(ids))
chk('S-03', 'Every twin references a model in model.json', all(t['$metadata']['$model'] in model_ids for t in twins))
chk('S-04', 'Exactly one boundary, isEnvironment true, with period and extent', len(bnd) == 1 and bnd[0]['isEnvironment'] is True and bnd[0]['period'] and bnd[0]['spaceExtent'])
B = bnd[0]
allowed_twin = {'$dtId', '$metadata', 'name', 'displayName', 'system', 'stock'}
assets = [t for t in twins if t is not B]
chk('S-05', 'Twins use only declared properties', all(set(t) <= allowed_twin for t in assets) and set(B) <= {'$dtId', '$metadata', 'spaceExtent', 'period', 'isEnvironment', 'stockIds', 'flowIds', 'boundarySystemDefinition'})
chk('S-06', 'Display names are 30 characters or fewer', all(len(t['displayName']) <= 30 for t in assets)
    and all(len(s['displayName']) <= 30 for t in assets for s in t.get('stock', {}).values())
    and all(len(f['displayName']) <= 30 for r in rels for f in r.get('flow', {}).values())
    and all(len(r['displayName']) <= 30 for r in rels if r['$relationshipName'] == 'boundaryExchange'))
rid = [r['$relationshipId'] for r in rels]
chk('S-07', 'Relationship IDs unique', len(rid) == len(set(rid)), '%d relationships' % len(rid))
names = {'flowsTo', 'spatiallyContains', 'boundedBy', 'boundaryExchange'}
ok = all(r['$relationshipName'] in names and r['$sourceId'] in tw and r['$targetId'] in tw for r in rels)
ok &= all((r['$sourceId'] == B['$dtId']) == (r['$relationshipName'] == 'boundaryExchange') for r in rels)
ok &= all(r['$targetId'] == B['$dtId'] for r in rels if r['$relationshipName'] == 'boundedBy')
ok &= all(r['$targetId'] != B['$dtId'] for r in rels if r['$relationshipName'] != 'boundedBy')
chk('S-08', 'Relationship names and endpoints valid', ok)
stock = {}; flow = {}; num_ok = True; struct_ok = True
for t in assets:
    for sid, s in t.get('stock', {}).items():
        struct_ok &= set(s) == {'quantityName', 'displayName', 'opening', 'closing', 'unit'} and sid not in stock
        num_ok &= all(isinstance(s[k], float) and math.isfinite(s[k]) for k in ('opening', 'closing'))
        stock[sid] = dict(s, twin=t['$dtId'])
for r in rels:
    if r['$relationshipName'] == 'flowsTo':
        struct_ok &= set(r) == {'$relationshipId', '$sourceId', '$targetId', '$relationshipName', 'name', 'system', 'flow'}
        for fid, f in r['flow'].items():
            struct_ok &= set(f) == {'quantityName', 'displayName', 'value', 'unit'} and fid not in flow and fid not in stock
            num_ok &= isinstance(f['value'], float) and math.isfinite(f['value']) and f['value'] >= 0
            flow[fid] = dict(f, source=r['$sourceId'], target=r['$targetId'], system=r['system'])
    elif r['$relationshipName'] == 'boundaryExchange':
        struct_ok &= set(r) == {'$relationshipId', '$sourceId', '$targetId', '$relationshipName', 'direction', 'system', 'quantityName', 'displayName', 'value', 'unit'}
        struct_ok &= r['direction'] in ('inflow', 'outflow')
        num_ok &= isinstance(r['value'], float) and math.isfinite(r['value']) and r['value'] >= 0
    else:
        struct_ok &= set(r) == {'$relationshipId', '$sourceId', '$targetId', '$relationshipName'}
chk('S-09', 'Stock, flow and exchange records have the declared structure; IDs unique across the graph', struct_ok, '%d stocks, %d flows' % (len(stock), len(flow)))
chk('S-10', 'All numeric values finite, flows and exchanges non-negative', num_ok)
chk('S-11', 'No empty stock or flow maps (every definition is populated)', all(t.get('stock', {'x': 1}) for t in assets) and all(r['flow'] for r in rels if r['$relationshipName'] == 'flowsTo'))
# containment
parent = {r['$targetId']: r['$sourceId'] for r in rels if r['$relationshipName'] == 'spatiallyContains'}
def root(t, seen=()):
    return None if t in seen else (root(parent[t], seen + (t,)) if t in parent else t)
site = [r['$sourceId'] for r in rels if r['$relationshipName'] == 'boundedBy']
inside = {t for t in tw if t != B['$dtId'] and root(t) == site[0]}
chk('S-12', 'Containment is acyclic and one site twin is bounded by the boundary', len(site) == 1 and all(root(t) for t in parent))
chk('S-13', 'No stocks or flows attached to container twins', all('stock' not in tw[c] for c in set(parent.values())) and all(f['source'] not in set(parent.values()) and f['target'] not in set(parent.values()) for f in flow.values()))
chk('S-14', 'Boundary stockIds = stocks of twins inside the boundary', set(B['stockIds']) == {s for s, v in stock.items() if v['twin'] in inside} and all(v is True for v in B['stockIds'].values()), '%d stock IDs' % len(B['stockIds']))
chk('S-15', 'Boundary flowIds = flows with at least one end inside', set(B['flowIds']) == {f for f, v in flow.items() if v['source'] in inside or v['target'] in inside}, '%d flow IDs' % len(B['flowIds']))
bsd = B['boundarySystemDefinition']
chk('S-16', 'One boundarySystemDefinition entry, for the requested system', list(bsd) == ['habitat'] and bsd['habitat'] == {'flowUnit': 'ha/year', 'stockUnit': 'ha', 'flowToStockFactor': 10.0})
units = dict(ledger['systemUnits'], **ledger['requestedSystem'])
uok = all(f['unit'] == units[f['system']]['flowUnit'] for f in flow.values())
uok &= all(r['unit'] == units[r['system']]['flowUnit'] for r in rels if r['$relationshipName'] == 'boundaryExchange')
uok &= all(stock[s]['unit'] == units[ledger['stocks'][s]['system']]['stockUnit'] for s in stock)
chk('S-17', 'One flow unit and one stock unit per system', uok, ', '.join(sorted(units)))

# ---- ledger agreement
close = lambda a, b: abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))
ok = set(ledger['stocks']) == set(stock) and all(close(ledger['stocks'][s]['opening'], stock[s]['opening']) and close(ledger['stocks'][s]['closing'], stock[s]['closing']) for s in stock)
chk('A-01', 'Ledger stocks agree with graph stocks', ok)
ok = set(ledger['flows']) == set(flow) and all(close(ledger['flows'][f]['meanAnnual'], flow[f]['value']) and close(sum(ledger['flows'][f]['annual']), ledger['flows'][f]['periodTotal']) and close(ledger['flows'][f]['periodTotal'], 10 * flow[f]['value']) for f in flow)
chk('A-02', 'Ledger flows agree with graph flows; annual series sum to period totals', ok)
ex = {r['$relationshipId']: r for r in rels if r['$relationshipName'] == 'boundaryExchange'}
ok = set(ledger['exchanges']) == set(ex) and all(close(ledger['exchanges'][x]['meanAnnual'], ex[x]['value']) and close(sum(ledger['exchanges'][x]['annual']), 10 * ex[x]['value']) for x in ex)
chk('A-03', 'Ledger exchanges agree with graph exchanges', ok)
k = results['kpi']
fy = lambda ids: sum(ledger['flows'][i]['finalYear'] for i in ids)
ero = fy([f for f in flow if f.startswith('F-soil-') and f.endswith('-erosion')])
chk('A-04', 'Reported 2036 bank erosion equals the sum of exported erosion flows', close(ero, k['erosion_t'][-1]) and close(ero, ledger['finalYear2036']['bankErosion_t_per_year']), '%.1f t/year' % ero)
p_in = fy([f for f in flow if f.startswith('F-p-') and flow[f]['target'] == 'gls-hab-lake']) + ledger['exchanges']['gls-hab-X-p-lake-atm']['finalYear']
chk('A-05', 'Reported 2036 external P load equals the sum of exported P flows into the lake', close(p_in, k['ext_tp_kg'][-1]), '%.1f kg/year' % p_in)
nat = sum(stock[s]['closing'] for s in ('S-hab-buffer', 'S-hab-slope', 'S-hab-shelf', 'S-hab-sav', 'S-hab-pocket', 'S-hab-bankB'))
chk('A-06', 'Reported native habitat equals the sum of exported habitat stocks', close(nat, k['native_ha']), '%.2f ha' % nat)
hab = [s for s in stock if s.startswith('S-hab-')]
chk('A-07', 'Total plan area is conserved (habitat stocks)', close(sum(stock[s]['opening'] for s in hab), sum(stock[s]['closing'] for s in hab)), '%.3f ha' % sum(stock[s]['closing'] for s in hab))
vol = stock['S-w-lake']
chk('A-08', 'Reported lake volume loss agrees with the exported lake water stock', close(1 - vol['closing'] / vol['opening'], k['vol_loss']))
chk('A-09', 'Every unresolved quantity has ID, asset, direction, system, quantity, unit and reason', all(all(u.get(f) for f in ('id', 'asset', 'direction', 'system', 'quantity', 'unit', 'reason')) for u in ledger['unresolved']), '%d unresolved' % len(ledger['unresolved']))

# ---- balances recomputed from graph.json alone
F = 10.0; bal = []
systems = sorted({f['system'] for f in flow.values()})
for sysn in systems:
    tot = 0.0
    for t in sorted(inside):
        d = sum(s['closing'] - s['opening'] for sid, s in stock.items() if s['twin'] == t and ledger['stocks'][sid]['system'] == sysn)
        i = F * (sum(f['value'] for f in flow.values() if f['target'] == t and f['system'] == sysn) + sum(x['value'] for x in ex.values() if x['$targetId'] == t and x['system'] == sysn and x['direction'] == 'inflow'))
        o = F * (sum(f['value'] for f in flow.values() if f['source'] == t and f['system'] == sysn) + sum(x['value'] for x in ex.values() if x['$targetId'] == t and x['system'] == sysn and x['direction'] == 'outflow'))
        if d == i == o == 0: continue
        r = d - (i - o); ref = max(abs(d), abs(i), abs(o))
        bal.append(dict(scope=t, system=sysn, unit=units[sysn]['stockUnit'], stockChange=d, inflow=i, outflow=o, residual=r, passed=abs(r) <= 1e-7 * ref + 1e-9))
        tot += d
    i = F * (sum(f['value'] for f in flow.values() if f['system'] == sysn and f['target'] in inside and f['source'] not in inside) + sum(x['value'] for x in ex.values() if x['system'] == sysn and x['direction'] == 'inflow'))
    o = F * (sum(f['value'] for f in flow.values() if f['system'] == sysn and f['source'] in inside and f['target'] not in inside) + sum(x['value'] for x in ex.values() if x['system'] == sysn and x['direction'] == 'outflow'))
    r = tot - (i - o); ref = max(abs(tot), abs(i), abs(o))
    bal.append(dict(scope='boundary', system=sysn, unit=units[sysn]['stockUnit'], stockChange=tot, inflow=i, outflow=o, residual=r, passed=abs(r) <= 1e-7 * ref + 1e-9))
chk('B-01', 'Every in-boundary asset balances in every system (stock change = in - out over 2027-2036)', all(b['passed'] for b in bal if b['scope'] != 'boundary'), '%d asset-system balances' % sum(b['scope'] != 'boundary' for b in bal))
chk('B-02', 'The boundary balances in every system', all(b['passed'] for b in bal if b['scope'] == 'boundary'), '%d systems' % len(systems))

perf = results['checks']
validation = dict(
    summary=dict(structureAndAgreement='%d of %d passed' % (sum(c['passed'] for c in out), len(out)),
                 performance='%d of %d passed, %d reported without a target' % (sum(c['passed'] is True for c in perf), sum(c['passed'] is not None for c in perf), sum(c['passed'] is None for c in perf))),
    structureAndAgreement=out, balances=bal, performanceAndPhysics=perf,
    sensitivity=results['sensitivity'], options=results['options'],
    incomplete=ledger['incompleteBalances'],
    notTested=['Import into an Azure Digital Twins instance (no instance available in this run).',
               'Validation with the official DTDL parser.',
               'Any field measurement: every site quantity other than lake area, shoreline length and the bank description is an assumption.',
               'Slope stability, ice loading and settlement of the shelf fill (need geotechnical data).',
               'Hydraulic performance of the pockets in individual storms; only annual volumes are modelled.',
               'Plant establishment and wildlife response; these are monitoring criteria, not model results.',
               'Cost.'])
json.dump(validation, open(os.path.join(HERE, 'validation.json'), 'w'), indent=1)
lines = ['Local checks of the exported files (not a DTDL-parser run, not an Azure import)', '']
for c in out: lines.append('%-5s %-4s %s%s' % (c['id'], 'PASS' if c['passed'] else 'FAIL', c['name'], '  [' + c['detail'] + ']' if c['detail'] else ''))
lines += ['', 'Balances (period totals 2027-2036)']
for b in bal: lines.append('%-4s %-18s %-11s change %14.3f  in %14.3f  out %14.3f  residual %10.2e %s' % ('PASS' if b['passed'] else 'FAIL', b['scope'].replace('gls-hab-', ''), b['system'], b['stockChange'], b['inflow'], b['outflow'], b['residual'], b['unit']))
lines += ['', 'Performance and physical checks']
for c in perf: lines.append('%-5s %-4s %s: %.4g %s (target %s)' % (c['id'], {True: 'PASS', False: 'FAIL', None: 'INFO'}[c['passed']], c['name'], c['value'], c['unit'], c['target']))
open(os.path.join(HERE, 'checks.txt'), 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines[:34])); print('...'); print(validation['summary'])
assert all(c['passed'] for c in out), [c for c in out if not c['passed']]
