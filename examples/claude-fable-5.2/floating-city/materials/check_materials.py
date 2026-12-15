"""Materials checks on the exported files only (graph.json + ledger-materials.json, plus other ledgers for coupling)."""
import json, math
g = json.load(open('out/graph.json')); L = json.load(open('out/ledger-materials.json')); LE = json.load(open('out/ledger.json')); LS = json.load(open('out/ledger-waste.json'))
tws = g['digitalTwinsGraph']['digitalTwins']; tw = {t['$dtId']: t for t in tws}; allr = g['digitalTwinsGraph']['relationships']; rels = [r for r in allr if r.get('system') == 'Materials']
models = {m['@id'] for m in g['digitalTwinsModels']}; P = L['idPrefix']; ok = True; U = 't/yr'
def chk(n, c, d=''):
    global ok; ok &= bool(c); print(('PASS ' if c else 'FAIL ') + n + (' | ' + d if d else ''))
qm = lambda m: all(set(v) == {'value', 'unit'} and isinstance(v['value'], float) and math.isfinite(v['value']) for v in m.values())
chk('whole graph: unique ids, endpoints, model references, quantity maps', len(tw) == len(tws) and len({r['$relationshipId'] for r in allr}) == len(allr) and all(r['$sourceId'] in tw and r['$targetId'] in tw for r in allr)
    and all(t['$metadata']['$model'] in models for t in tws) and all(qm(t.get('stock', {})) for t in tws) and all(qm(r['flow']) for r in allr if 'flow' in r)
    and all(set(t) <= {'$dtId', '$metadata', 'name', 'system', 'stock'} for t in tws), f'{len(tws)} twins, {len(allr)} relationships')
gf = {(r['$relationshipId'], k): v['value'] for r in rels for k, v in r['flow'].items()}
chk('ledger flows == graph flows', {(f['relationship'], f['flowKey']): f['value'] for f in L['flows']} == gf, f'{len(gf)} flow quantities')
gs = {(i, k): v['value'] for i, t in tw.items() for k, v in t.get('stock', {}).items() if k.startswith('material')}
chk('ledger stocks == graph stocks', {(s['twin'], s['stockKey']): s['value'] for s in L['stocks']} == gs, f'{len(gs)} stock quantities')
def m(r): return sum(v['value'] for v in r['flow'].values() if v['unit'] == U)
def into(n): return sum(m(r) for r in rels if r['$targetId'] == P + n)
def out(n): return sum(m(r) for r in rels if r['$sourceId'] == P + n)
def O(n, k): return next(x['value'] for x in L['otherQuantities'] if x['twin'] == P + n and x['key'] == k)
def F(name, key): return next(r['flow'][key]['value'] for r in allr if r.get('name') == name)
def ds(n, k): return tw[P + n]['stock'][k + '_end']['value'] - tw[P + n]['stock'][k + '_start']['value']
def bal(n, res, tol=1.0): chk(f'balance: {n}', abs(res) <= tol, f'residual {res:+.2f} t/yr')
bal('BuildingStock (materials)', into('BuildingStock') - out('BuildingStock') - O('BuildingStock', 'goodsLeavingAsMunicipalWaste') - ds('BuildingStock', 'materialBuildingFabric'))
bal('ReuseAndFabricationWorkshop', into('ReuseAndFabricationWorkshop') - out('ReuseAndFabricationWorkshop') - ds('ReuseAndFabricationWorkshop', 'materialComponentInventory'))
bal('MineralAccretionFrames', O('MineralAccretionFrames', 'mineralAccretedFromSeawater') - out('MineralAccretionFrames') - ds('MineralAccretionFrames', 'materialAccretedMineral'))
bal('ShellAndMineralWorks', into('ShellAndMineralWorks') + F('shellCollection', 'shells') - out('ShellAndMineralWorks') - O('ShellAndMineralWorks', 'processingLoss'))
k = L['kpi']
imp = out('MainlandMaterialsSuppliers'); sec = F('secondaryMaterials', 'durables') + F('secondaryMaterials', 'constructionMaterials') + F('secondaryMaterials', 'endOfLifeEquipment') + F('aggregateExport', 'shellAndMineralAggregate') + F('recyclablesShipment', 'baledRecyclables')
disp = F('workshopResidual', 'residual') + F('residualShipment', 'residualWaste')
bal('whole boundary (materials)', imp + O('MineralAccretionFrames', 'mineralAccretedFromSeawater') + F('shellCollection', 'shells') - O('BuildingStock', 'goodsLeavingAsMunicipalWaste')
    - (sec - F('recyclablesShipment', 'baledRecyclables')) - F('workshopResidual', 'residual') - O('ShellAndMineralWorks', 'processingLoss'))
chk('ledger KPIs agree with graph', abs(imp - k['virginImport_t']) <= 0.5 and abs(sec - k['secondaryExport_t']) <= 0.5 and abs(disp - k['disposal_t']) <= 0.5)
b = L['buoyancy']; tot = sum(x['mass_t'] for x in b['loads']); draft = tot / (1.025 * 63000)
chk('buoyancy: ledger draft recomputed from loads', abs(draft - b['draft_m']) <= 0.01 and abs(tot - b['displacement_t']) <= 1, f'{tot:.0f} t -> draft {draft:.2f} m')
hull = tw[P + 'FloatingCityPlatforms']['stock']['materialHullConcrete_end']['value']; bld = tw[P + 'BuildingStock']['stock']['materialBuildingFabric_end']['value']
chk('buoyancy: hull and building loads equal graph stocks', abs(hull - next(x['mass_t'] for x in b['loads'] if x['item'] == 'hull')) <= 0.1 and abs(bld - next(x['mass_t'] for x in b['loads'] if x['item'] == 'buildings')) <= 0.1)
chk('buoyancy: freeboard at least 2.0 m', b['freeboard_m'] >= b['minimumFreeboard_m'], f"freeboard {b['freeboard_m']:.2f} m on a {b['hullDepth_m']} m hull")
v = {x['variant']: x for x in L['variants']}
chk('buoyancy with conventional concrete-and-masonry buildings', v['M_mineral_buildings']['freeboard_m'] >= 2.0, f"freeboard {v['M_mineral_buildings']['freeboard_m']:.2f} m")
chk('D recovered > disposed', k['recovered_t'] > k['disposal_t'], f"{k['recovered_t']:.0f} vs {k['disposal_t']:.0f} t/yr")
chk('A secondary export > virgin import', sec > imp, f"{sec:.0f} vs {imp:.0f} t/yr")
chk('E local generation > disposal', k['localGeneration_t'] > k['disposal_t'], f"{k['localGeneration_t']:.0f} vs {k['disposal_t']:.0f} t/yr; circular input rate {k['circularInputRate']:.1%}")
chk('coupling: shells equal waste graph', abs(O('ShellAndMineralWorks', 'shellsReceived') - F('shellCollection', 'shells')) <= 0.1, f"{F('shellCollection', 'shells'):.0f} t/yr")
chk('coupling: materials electricity in energy graph', abs(F('workshopSupply', 'electricity') + F('mineralWorksSupply', 'electricity') + F('accretionSupply', 'electricity') - k['electricity_MWh']) <= 0.2, f"{k['electricity_MWh']:.0f} MWh/yr")
ve = {x['variant']: x for x in LE['variants']}
chk('coupling: energy still net-positive (typical, stress)', ve['R_selected']['netExportMWh'] > 0 and ve['R_stress']['netExportMWh'] > 0, f"{ve['R_selected']['netExportMWh']:+.0f} / {ve['R_stress']['netExportMWh']:+.0f} MWh/yr")
chk('coupling: waste reading B still positive (typical, stress)', LS['kpi']['netDisposalBurdenRemoved_t'] > 0 and {x['variant']: x for x in LS['variants']}['W_stress']['netDisposalBurdenRemoved_t'] > 0)
print('ALL MATERIALS CHECKS PASSED' if ok else 'SOME CHECKS FAILED (see above)')
