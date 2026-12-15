"""Food checks on the exported files only (graph.json + ledger-food.json, plus the other ledgers for coupling)."""
import json
g = json.load(open('out/graph.json')); L = json.load(open('out/ledger-food.json')); LE = json.load(open('out/ledger.json')); LW = json.load(open('out/ledger-water.json')); LS = json.load(open('out/ledger-waste.json'))
tw = {t['$dtId']: t for t in g['digitalTwinsGraph']['digitalTwins']}; allr = g['digitalTwinsGraph']['relationships']; rels = [r for r in allr if r.get('system') == 'Food']
P = L['idPrefix']; ok = True; U = 't/yr'
def chk(n, c, d=''):
    global ok; ok &= bool(c); print(('PASS ' if c else 'FAIL ') + n + (' | ' + d if d else ''))
gf = {(r['$relationshipId'], k): v['value'] for r in rels for k, v in r['flow'].items()}
chk('ledger flows == graph flows', {(f['relationship'], f['flowKey']): f['value'] for f in L['flows']} == gf, f'{len(gf)} flow quantities')
gs = {(i, k): v['value'] for i, t in tw.items() if t['system'] == 'Food' for k, v in t.get('stock', {}).items() if not k.startswith('material')}
chk('ledger stocks == graph stocks', {(s['twin'], s['stockKey']): s['value'] for s in L['stocks']} == gs, f'{len(gs)} stock quantities')
chk('all endpoints exist, ids unique', all(r['$sourceId'] in tw and r['$targetId'] in tw for r in allr) and len({r['$relationshipId'] for r in allr}) == len(allr) and len(tw) == len(g['digitalTwinsGraph']['digitalTwins']))
def m(r): return sum(v['value'] for v in r['flow'].values() if v['unit'] == U)
def into(n): return sum(m(r) for r in rels if r['$targetId'] == P + n)
def out(n): return sum(m(r) for r in rels if r['$sourceId'] == P + n)
def O(n, k): return next(x['value'] for x in L['otherQuantities'] if x['twin'] == P + n and x['key'] == k)
def F(name, key): return next(r['flow'][key]['value'] for r in allr if r.get('name') == name)
def ds(n, keys): return sum(tw[P + n]['stock'][k + '_end']['value'] - tw[P + n]['stock'][k + '_start']['value'] for k in keys)
def bal(n, res, tol=1.0, u='t/yr'): chk(f'balance: {n}', abs(res) <= tol, f'residual {res:+.2f} {u}')
bal('FloatingGreenhouses', O('FloatingGreenhouses', 'grossYield') - out('FloatingGreenhouses') - F('cropResidues', 'cropResidues'))
bal('OceanFarmLonglines', O('OceanFarmLonglines', 'musselGrowth') + O('OceanFarmLonglines', 'kelpGrowth') - out('OceanFarmLonglines') - ds('OceanFarmLonglines', ['standingMussels', 'standingKelp']))
bal('FoodHub', into('FoodHub') - out('FoodHub') - F('spoiledProduce', 'spoiledProduce') - ds('FoodHub', ['vegetableInventory', 'seaweedInventory', 'shellfishInventory']))
bal('BuildingStock (food)', into('BuildingStock') - O('BuildingStock', 'foodEaten') - O('BuildingStock', 'foodWasteGenerated'))
e = lambda n: F(n, 'foodEnergy'); pr = lambda n: F(n, 'protein')
bal('FoodHub (food energy; stock change not tracked in Gcal)', e('greenhouseHarvest') + e('gardenHarvest') + e('oceanHarvest') + e('foodImport') - e('foodExport') - e('foodSupply'), tol=0.02 * e('foodSupply'), u='Gcal/yr')
k = L['kpi']
chk('greenhouse water covered by its own roof rain', O('FloatingGreenhouses', 'roofRainAvailable') > O('FloatingGreenhouses', 'irrigationWaterUse'), f"{O('FloatingGreenhouses', 'irrigationWaterUse'):.0f} of {O('FloatingGreenhouses', 'roofRainAvailable'):.0f} m3/yr")
chk('net-positive: seaweed', k['categoryNetExport_t']['seaweed'] > 0, f"{k['categoryNetExport_t']['seaweed']:+.0f} t/yr")
chk('net-positive: shellfish', k['categoryNetExport_t']['shellfish'] > 0, f"{k['categoryNetExport_t']['shellfish']:+.0f} t/yr")
v = {x['variant']: x for x in L['variants']}
chk('seaweed and shellfish still net-positive in a poor harvest (-30 %)', v['F_poor_harvest']['netExport_t']['seaweed'] > 0 and v['F_poor_harvest']['netExport_t']['shellfish'] > 0, f"{v['F_poor_harvest']['netExport_t']}")
chk('net-positive: vegetables', k['categoryNetExport_t']['veg'] > 0, f"{k['categoryNetExport_t']['veg']:+.0f} t/yr")
chk('net-positive: food energy', e('foodExport') > e('foodImport'), f"export {e('foodExport'):.0f} vs import {e('foodImport'):.0f} Gcal/yr; city produces {k['producedShare']['foodEnergy']:.1%}")
chk('net-positive: protein', pr('foodExport') > pr('foodImport'), f"export {pr('foodExport'):.0f} vs import {pr('foodImport'):.0f} t/yr; city produces {k['producedShare']['protein']:.1%}")
chk('net-positive: mass', k['export']['mass_t'] > k['import']['mass_t'], f"export {k['export']['mass_t']:.0f} vs import {k['import']['mass_t']:.0f} t/yr; city produces {k['producedShare']['mass']:.1%}")
# coupling
ws = next(x['value'] for x in LS['otherQuantities'] if x['key'] == 'wasteGenerated')
chk('coupling: food waste equals 27 % of waste generated', abs(O('BuildingStock', 'foodWasteGenerated') - 0.27 * ws) <= 1.0, f"{O('BuildingStock', 'foodWasteGenerated'):.0f} t/yr")
chk('coupling: greenhouse and hub electricity in energy graph', abs(F('greenhouseSupply', 'electricity') + F('foodHubSupply', 'electricity') - k['electricity_MWh']) <= 0.2, f"{k['electricity_MWh']:.0f} MWh/yr")
ve = {x['variant']: x for x in LE['variants']}
chk('coupling: energy still net-positive (typical, stress)', ve['R_selected']['netExportMWh'] > 0 and ve['R_stress']['netExportMWh'] > 0, f"{ve['R_selected']['netExportMWh']:+.0f} / {ve['R_stress']['netExportMWh']:+.0f} MWh/yr")
chk('coupling: no unmet heat with greenhouses added (typical, stress)', ve['R_selected']['unmetThermalMWh_th'] == 0 and ve['R_stress']['unmetThermalMWh_th'] == 0)
vw = {x['variant']: x for x in LW['variants']}
chk('coupling: water still net-positive', vw['S_selected']['netExport_m3'] > 0 and vw['S_dry_stress']['netExport_m3'] > 0)
chk('coupling: waste reading B still positive (typical, stress)', LS['kpi']['netDisposalBurdenRemoved_t'] > 0 and {x['variant']: x for x in LS['variants']}['W_stress']['netDisposalBurdenRemoved_t'] > 0)
chk('vertical farm for all vegetables fits inside the energy surplus', k['whatNetPositiveWouldTake']['verticalFarmForAllVegetables_MWh'] < ve['R_selected']['netExportMWh'], f"{k['whatNetPositiveWouldTake']['verticalFarmForAllVegetables_MWh']:.0f} vs {ve['R_selected']['netExportMWh']:.0f} MWh/yr")
print('ALL FOOD CHECKS PASSED' if ok else 'SOME CHECKS FAILED (see above)')
