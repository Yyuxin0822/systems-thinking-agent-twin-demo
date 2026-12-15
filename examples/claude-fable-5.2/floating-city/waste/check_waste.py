"""Waste checks on the exported files only (graph.json + ledger-waste.json, plus the energy and water ledgers for coupling)."""
import json
g = json.load(open('out/graph.json')); L = json.load(open('out/ledger-waste.json')); LE = json.load(open('out/ledger.json')); LW = json.load(open('out/ledger-water.json'))
tw = {t['$dtId']: t for t in g['digitalTwinsGraph']['digitalTwins']}; allr = g['digitalTwinsGraph']['relationships']; rels = [r for r in allr if 'Waste' in r.get('system', '').split('; ')]
P = L['idPrefix']; ok = True
def chk(n, c, d=''):
    global ok; ok &= bool(c); print(('PASS ' if c else 'FAIL ') + n + (' | ' + d if d else ''))
gf = {(r['$relationshipId'], k): v['value'] for r in rels for k, v in r['flow'].items() if not (v['unit'] == 'm3/yr' and 'Water' in r['system'])}
chk('ledger flows == graph flows', {(f['relationship'], f['flowKey']): f['value'] for f in L['flows']} == gf, f'{len(gf)} flow quantities')
gs = {(i, k): v['value'] for i, t in tw.items() if t['system'].split('; ')[0] == 'Waste' for k, v in t.get('stock', {}).items() if not k.startswith('material')}
chk('ledger stocks == graph stocks', {(s['twin'], s['stockKey']): s['value'] for s in L['stocks']} == gs, f'{len(gs)} stock quantities')
chk('all endpoints exist', all(r['$sourceId'] in tw and r['$targetId'] in tw for r in allr))
def into(n, u='t/yr'): return sum(v['value'] for r in rels if r['$targetId'] == P + n for v in r['flow'].values() if v['unit'] == u)
def out(n, u='t/yr'): return sum(v['value'] for r in rels if r['$sourceId'] == P + n for v in r['flow'].values() if v['unit'] == u)
def O(n, k): return next(x['value'] for x in L['otherQuantities'] if x['twin'] == P + n and x['key'] == k)
def ds(n, k): return tw[P + n]['stock'][k + '_end']['value'] - tw[P + n]['stock'][k + '_start']['value']
def F(name, key): return next(r['flow'][key]['value'] for r in allr if r.get('name') == name)
def bal(n, res, u='t/yr', tol=1.0): chk(f'balance: {n}', abs(res) <= tol, f'residual {res:+.2f} {u}')
bal('BuildingStock (waste)', O('BuildingStock', 'wasteGenerated') - out('BuildingStock'))
bal('MaterialsRecoveryFacility', into('MaterialsRecoveryFacility') - out('MaterialsRecoveryFacility') - ds('MaterialsRecoveryFacility', 'baledRecyclables'))
bal('AnaerobicDigester (mass)', into('AnaerobicDigester') - out('AnaerobicDigester') - ds('AnaerobicDigester', 'digesterContents'))
bal('DigestateCompostingHall', into('DigestateCompostingHall') - out('DigestateCompostingHall') - O('DigestateCompostingHall', 'compostingMassLoss') - ds('DigestateCompostingHall', 'maturingCompost'))
bal('BiogasCHPUnit (gas volume)', into('BiogasCHPUnit', 'm3/yr') - O('BiogasCHPUnit', 'biogasBurned') - O('BiogasCHPUnit', 'biogasFlared') - ds('BiogasCHPUnit', 'storedBiogas'), 'm3/yr', 5.0)
bal('BiogasCHPUnit (energy)', O('BiogasCHPUnit', 'fuelEnergyBurned') - O('BiogasCHPUnit', 'electricityGenerated') - O('BiogasCHPUnit', 'heatRecovered') - O('BiogasCHPUnit', 'conversionLoss'), 'MWh/yr', 0.3)
bal('BiogasCHPUnit (heat)', O('BiogasCHPUnit', 'heatRecovered') - F('digesterHeating', 'heat') - O('BiogasCHPUnit', 'heatAvailableForDistrictTank'), 'MWh_th/yr', 0.3)
stock = ds('MaterialsRecoveryFacility', 'baledRecyclables') + ds('AnaerobicDigester', 'digesterContents') + ds('DigestateCompostingHall', 'maturingCompost')
inp = O('BuildingStock', 'wasteGenerated') + F('debrisLanding', 'marineDebris') + F('organicsIntake', 'externalOrganicWaste') + F('sludgeWater', 'thickenedSludge') + F('gardenWaste', 'gardenWaste') + F('cropResidues', 'cropResidues') + F('spoiledProduce', 'spoiledProduce')
outp = F('shellCollection', 'shells') + F('recyclablesShipment', 'baledRecyclables') + F('residualShipment', 'residualWaste') + F('biogasSupply', 'biogas') + F('centrateReturn', 'centrateMass') + F('compostUse', 'compost') + F('compostShipment', 'compost') + O('DigestateCompostingHall', 'compostingMassLoss')
bal('whole boundary (mass)', inp - outp - stock, tol=2.0)
print(f'  in {inp:.0f} = out {outp:.0f} + stock change {stock:+.0f} t/yr')
k = L['kpi']; v = {x['variant']: x for x in L['variants']}
chk('A resource-positive: recovered > disposal', k['recovered_t'] > k['disposal_t'], f"{k['recovered_t']:.0f} vs {k['disposal_t']:.0f} t/yr")
chk('B outside waste taken in > disposal, typical year', k['netDisposalBurdenRemoved_t'] > 0, f"{k['externalIntake_t']:.0f} - {k['disposal_t']:.0f} = {k['netDisposalBurdenRemoved_t']:+.0f} t/yr")
chk('B outside waste taken in > disposal, stress year', v['W_stress']['netDisposalBurdenRemoved_t'] > 0, f"{v['W_stress']['netDisposalBurdenRemoved_t']:+.0f} t/yr")
chk('D CHP electricity > centre electricity', k['chpMinusCentre_MWh'] > 0, f"{k['chpElectricity_MWh']:.0f} vs {k['centreElectricity_MWh']:.0f} MWh/yr")
chk('C strict: harbor debris alone > disposal', k['strictNet_t'] > 0, f"{k['strictNet_t']:+.0f} t/yr")
chk('zero waste to disposal', k['disposal_t'] == 0, f"{k['disposal_t']:.0f} t/yr; {k['diversionOfCityWaste']:.0%} of city waste diverted")
# coupling
chk('coupling: CHP electricity equals energy graph', abs(O('BiogasCHPUnit', 'electricityGenerated') - F('chpSupply', 'electricity')) <= 0.2)
chk('coupling: centre electricity equals energy graph', abs(k['centreElectricity_MWh'] - F('resourceCentreSupply', 'electricity')) <= 0.2)
dump = next(x['value'] for x in LE['lossesAndGains'] if x['key'] == 'chpHeatNotAccepted')
chk('coupling: CHP heat = tank accepted + not accepted', abs(O('BiogasCHPUnit', 'heatAvailableForDistrictTank') - F('chpHeat', 'heat') - dump) <= 0.3, f"accepted {F('chpHeat', 'heat'):.0f}, not accepted {dump:.0f} MWh_th/yr")
chk('coupling: sludge equals water graph', abs(F('sludgeWater', 'thickenedSludge') - F('sludgeWater', 'waterInSludge')) <= 1.0, f"{F('sludgeWater', 'thickenedSludge'):.0f} t vs {F('sludgeWater', 'waterInSludge'):.0f} m3")
chk('coupling: centrate equals water graph', abs(F('centrateReturn', 'centrateMass') - F('centrateReturn', 'centrate')) <= 1.0)
ve = {x['variant']: x for x in LE['variants']}
chk('coupling: energy still net-positive (typical, stress)', ve['R_selected']['netExportMWh'] > 0 and ve['R_stress']['netExportMWh'] > 0, f"{ve['R_selected']['netExportMWh']:+.0f} / {ve['R_stress']['netExportMWh']:+.0f} MWh/yr")
vw = {x['variant']: x for x in LW['variants']}
chk('coupling: water still net-positive (typical, dry)', vw['S_selected']['netExport_m3'] > 0 and vw['S_dry_stress']['netExport_m3'] > 0, f"{vw['S_selected']['netExport_m3']:+.0f} / {vw['S_dry_stress']['netExport_m3']:+.0f} m3/yr")
print('ALL WASTE CHECKS PASSED' if ok else 'SOME CHECKS FAILED (see above)')
