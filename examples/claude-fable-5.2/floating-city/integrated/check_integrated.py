"""Integrated checks on the exported files only: graph.json and the six ledgers."""
import json, math
g = json.load(open('out/graph.json')); tws = g['digitalTwinsGraph']['digitalTwins']; rels = g['digitalTwinsGraph']['relationships']; tw = {t['$dtId']: t for t in tws}
LI = json.load(open('out/ledger-integrated.json')); LED = {n: json.load(open(f'out/{fn}')) for n, fn in (('energy', 'ledger.json'), ('water', 'ledger-water.json'), ('waste', 'ledger-waste.json'), ('food', 'ledger-food.json'), ('materials', 'ledger-materials.json'))}
models = {m['@id'] for m in g['digitalTwinsModels']}; P = 'FCE-'; ok = True
def chk(n, c, d=''):
    global ok; ok &= bool(c); print(('PASS ' if c else 'FAIL ') + n + (' | ' + d if d else ''))
qm = lambda m: all(set(v) == {'value', 'unit'} and isinstance(v['value'], float) and math.isfinite(v['value']) and isinstance(v['unit'], str) for v in m.values())
fl = [r for r in rels if r['$relationshipName'] == 'flowsTo']; co = [r for r in rels if r['$relationshipName'] == 'contains']
chk('unique twin and relationship ids, all with the design prefix', len(tw) == len(tws) and len({r['$relationshipId'] for r in rels}) == len(rels) and all(i.startswith(P) for i in tw), f'{len(tws)} twins, {len(fl)} flows, {len(co)} containments')
chk('model references, declared properties, endpoints', all(t['$metadata']['$model'] in models for t in tws) and all(set(t) <= {'$dtId', '$metadata', 'name', 'system', 'stock'} for t in tws)
    and all(r['$sourceId'] in tw and r['$targetId'] in tw for r in rels) and all(set(r) == {'$relationshipId', '$sourceId', '$targetId', '$relationshipName'} for r in co)
    and all(set(r) == {'$relationshipId', '$sourceId', '$targetId', '$relationshipName', 'name', 'system', 'flow'} for r in fl))
chk('every twin has an input, process or output role', all(t['$metadata']['$model'] in ('dtmi:environmental:InputTwin;3', 'dtmi:environmental:ProcessTwin;3', 'dtmi:environmental:OutputTwin;3') for t in tws))
chk('every flow relationship is populated; all quantity maps well-formed', all(r['flow'] for r in fl) and all(qm(r['flow']) for r in fl) and all(qm(t.get('stock', {})) for t in tws))
par = {}
for r in co: par.setdefault(r['$targetId'], []).append(r['$sourceId'])
def cyc(n, seen=()): return n in seen or any(cyc(x, seen + (n,)) for x in par.get(n, []))
chk('containment: acyclic, one parent each', not any(cyc(n) for n in tw) and all(len(v) == 1 for v in par.values()))
linked = {r['$sourceId'] for r in rels} | {r['$targetId'] for r in rels}
chk('no orphan twins', all(i in linked for i in tw))
one = {}
for r in fl: one.setdefault((r['$sourceId'], r['$targetId'], tuple(sorted(r['flow']))), []).append(r['$relationshipId'])
chk('no physical stream recorded twice (same endpoints and keys)', all(len(v) == 1 for v in one.values()))
# every graph quantity is in exactly one ledger
gq = {(r['$relationshipId'], k): v['value'] for r in fl for k, v in r['flow'].items()}; lq = {}
for n, L in LED.items():
    for f in L['flows']: lq.setdefault((f['relationship'], f['flowKey']), []).append((n, f['value']))
chk('every flow quantity in the graph is in exactly one system ledger, with the same value', set(gq) == set(lq) and all(len(v) == 1 and v[0][1] == gq[k] for k, v in lq.items()), f'{len(gq)} flow quantities')
gs = {(i, k): v['value'] for i, t in tw.items() for k, v in t.get('stock', {}).items()}; ls = {}
for n, L in LED.items():
    for s in L['stocks']: ls.setdefault((s['twin'], s['stockKey']), []).append((n, s['value']))
chk('every stock quantity in the graph is in exactly one system ledger, with the same value', set(gs) == set(ls) and all(len(v) == 1 and v[0][1] == gs[k] for k, v in ls.items()), f'{len(gs)} stock quantities')
chk('every exchange in the integrated ledger matches the graph', all(tw.get(x['source']) and gq.get((x['relationship'], k)) == v['value'] for x in LI['exchanges'] for k, v in x['quantities'].items()), f"{len(LI['exchanges'])} exchanges")
# city electricity: microgrid deliveries by system add up
E = 'MWh/yr'
mg_out = {r['name']: sum(v['value'] for v in r['flow'].values() if v['unit'] == E) for r in fl if r['$sourceId'] == P + 'Microgrid'}
b = LI['electricityBudget_MWh_per_yr']; loads = sum(v for k, v in mg_out.items() if k not in ('gridExport', 'batteryCharge'))
chk('electricity budget by system equals microgrid deliveries in the graph', abs(loads - b['endUseTotal']) <= 1.0, f"{loads:.0f} MWh/yr; water, waste, food and materials take {b['supportSystemsShare']:.1%}")
s = LI['sharedAssetsAndCompetingDemands']; ps = s['platformSurface_m2']
chk('platform surface allocation sums to 6.3 ha', sum(v for k, v in ps.items() if k not in ('total', 'note')) == 63000 == ps['total'])
h = s['hull']; tot = sum(x['mass_t'] for x in h['loads'])
chk('hull carries all five systems with at least 2.0 m freeboard', abs(tot / (1.025 * 63000) - h['draft_m']) <= 0.01 and h['freeboard_m'] >= 2.0, f"{tot:.0f} t, draft {h['draft_m']} m, freeboard {h['freeboard_m']} m")
ve = {x['variant']: x for x in LED['energy']['variants']}
chk('integration controls do not worsen the energy balance', ve['R_selected']['netExportMWh'] >= ve['R_without_integrated_controls']['netExportMWh'] and ve['R_selected']['importMWh'] <= ve['R_without_integrated_controls']['importMWh'],
    f"net export {ve['R_without_integrated_controls']['netExportMWh']:.0f} -> {ve['R_selected']['netExportMWh']:.0f} MWh/yr; import {ve['R_without_integrated_controls']['importMWh']:.0f} -> {ve['R_selected']['importMWh']:.0f}")
chk('no unmet heating or cooling with every system load (typical, stress)', ve['R_selected']['unmetThermalMWh_th'] == 0 and ve['R_stress']['unmetThermalMWh_th'] == 0)
adj = LI['doubleCountingAudit'][0]['adjusted']['energyNetExportExcludingIt_MWh']
chk('energy net-positive even excluding CHP power from imported organics', adj > 0, f'{adj:+.0f} MWh/yr')
chk('energy net-positive (typical, stress)', ve['R_selected']['netExportMWh'] > 0 and ve['R_stress']['netExportMWh'] > 0, f"{ve['R_selected']['netExportMWh']:+.0f} / {ve['R_stress']['netExportMWh']:+.0f} MWh/yr")
vw = {x['variant']: x for x in LED['water']['variants']}
chk('water net-positive (typical, dry)', vw['S_selected']['netExport_m3'] > 0 and vw['S_dry_stress']['netExport_m3'] > 0, f"{vw['S_selected']['netExport_m3']:+.0f} / {vw['S_dry_stress']['netExport_m3']:+.0f} m3/yr")
kw = LED['waste']['kpi']
chk('waste net-positive counting imported organics (reading B)', kw['netDisposalBurdenRemoved_t'] > 0, f"{kw['netDisposalBurdenRemoved_t']:+.0f} t/yr")
chk('waste net-positive, strict reading', kw['strictNet_t'] > 0, f"{kw['strictNet_t']:+.0f} t/yr")
kf = LED['food']['kpi']
chk('food net-positive by food energy', kf['export']['foodEnergy_Gcal'] > kf['import']['foodEnergy_Gcal'], f"city grows {kf['producedShare']['foodEnergy']:.1%} of its food energy")
km = LED['materials']['kpi']
chk('materials net-positive by mass', km['netA_t'] > 0, f"{km['netA_t']:+.0f} t/yr")
chk('energy net-positive in a year without the single wind turbine', ve['R_wind_outage_year']['netExportMWh'] > 0, f"{ve['R_wind_outage_year']['netExportMWh']:+.0f} MWh/yr")
print('ALL INTEGRATED CHECKS PASSED' if ok else 'SOME CHECKS FAILED (see above)')
