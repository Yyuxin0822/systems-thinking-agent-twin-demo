"""Water checks on the exported files only (graph.json + ledger-water.json)."""
import json
g = json.load(open('out/graph.json')); L = json.load(open('out/ledger-water.json')); LE = json.load(open('out/ledger.json'))
tw = {t['$dtId']: t for t in g['digitalTwinsGraph']['digitalTwins']}; rels = [r for r in g['digitalTwinsGraph']['relationships'] if 'Water' in r.get('system', '').split('; ')]
P = L['idPrefix']; U = 'm3/yr'; ok = True
def chk(n, c, d=''):
    global ok; ok &= bool(c); print(('PASS ' if c else 'FAIL ') + n + (' | ' + d if d else ''))
gf = {(r['$relationshipId'], k): v['value'] for r in rels for k, v in r['flow'].items() if v['unit'] == U}
chk('ledger flows == graph flows', {(f['relationship'], f['flowKey']): f['value'] for f in L['flows']} == gf, f'{len(gf)} flow quantities')
gs = {(i, k): v['value'] for i, t in tw.items() if t['system'].split('; ')[0] == 'Water' for k, v in t.get('stock', {}).items() if not k.startswith('material')}
chk('ledger stocks == graph stocks', {(s['twin'], s['stockKey']): s['value'] for s in L['stocks']} == gs, f'{len(gs)} stock quantities')
chk('all water-ledger flows in m3/yr', all(f['unit'] == U for f in L['flows']))
def into(n): return sum(v['value'] for r in rels if r['$targetId'] == P + n for v in r['flow'].values() if v['unit'] == U)
def out(n): return sum(v['value'] for r in rels if r['$sourceId'] == P + n for v in r['flow'].values() if v['unit'] == U)
def lg(n): return sum(x['value'] * (1 if x['sign'] == 'gain' else -1) for x in L['lossesAndGains'] if x['twin'] == P + n)
def ds(n, k): return tw[P + n]['stock'][k + '_end']['value'] - tw[P + n]['stock'][k + '_start']['value']
def F(name): return next(v['value'] for r in rels if r['name'] == name for v in r['flow'].values() if v['unit'] == U)
for n, d in [('RainCatchmentSurfaces', 0), ('RainwaterCisterns', ds('RainwaterCisterns', 'storedRainwater')), ('SeawaterDesalinationPlant', 0),
             ('PotableWaterWorks', ds('PotableWaterWorks', 'storedPotableWater')), ('GreywaterReclamationPlant', 0), ('AdvancedWaterPurificationPlant', 0),
             ('WastewaterResourceRecoveryPlant', 0), ('FloatingTreatmentWetlands', 0), ('ReclaimedWaterReservoir', ds('ReclaimedWaterReservoir', 'storedReclaimedWater')),
             ('PlatformGreenspace', 0)]:
    res = into(n) + lg(n) - out(n) - d
    chk(f'balance: {n}', abs(res) <= 1.0, f'residual {res:+.2f} m3/yr')
# BuildingStock: water only (its energy relationships are excluded by the system filter)
res = into('BuildingStock') + lg('BuildingStock') - out('BuildingStock'); chk('balance: BuildingStock (water)', abs(res) <= 1.0, f'residual {res:+.2f} m3/yr')
# whole boundary: rain + seawater + import = export + returns to harbor + atmospheric/other losses + stock change
gains = sum(x['value'] for x in L['lossesAndGains'] if x['sign'] == 'gain'); loss = sum(x['value'] for x in L['lossesAndGains'] if x['sign'] == 'loss')
harbor_in = into('HarborWaterBody'); dstock = sum(d for d in (ds('RainwaterCisterns', 'storedRainwater'), ds('PotableWaterWorks', 'storedPotableWater'), ds('ReclaimedWaterReservoir', 'storedReclaimedWater')))
res = gains + F('seawaterIntake') + F('potableImport') + F('centrateReturn') - F('sludgeWater') - F('reclaimedExport') - harbor_in - loss - dstock
chk('balance: whole boundary (water)', abs(res) <= 2.0, f'residual {res:+.2f} m3/yr')
print(f"  rain {gains:.0f} + seawater {F('seawaterIntake'):.0f} + import {F('potableImport'):.0f} + centrate {F('centrateReturn'):.0f} = sludge to digester {F('sludgeWater'):.0f} + export {F('reclaimedExport'):.0f} + to harbor {harbor_in:.0f} + losses {loss:.0f} + stock change {dstock:+.0f}")
chk('net-positive, typical year', F('reclaimedExport') > F('potableImport'), f"export {F('reclaimedExport'):.0f} - import {F('potableImport'):.0f} m3/yr")
chk('ledger KPI agrees with graph', abs(L['kpi']['netExport_m3'] - (F('reclaimedExport') - F('potableImport'))) <= 0.2)
v = {x['variant']: x for x in L['variants']}
chk('net-positive, dry stress year', v['S_dry_stress']['netExport_m3'] > 0, f"{v['S_dry_stress']['netExport_m3']:+.0f} m3/yr")
chk('net-positive with 30-day desalination outage', v['S_desal_outage_30d']['netExport_m3'] > 0, f"{v['S_desal_outage_30d']['netExport_m3']:+.0f} m3/yr, import {v['S_desal_outage_30d']['import_m3']:.0f}")
chk('net-positive with 30-day purification outage in dry year', v['S_purification_outage_30d_dry']['netExport_m3'] > 0, f"import {v['S_purification_outage_30d_dry']['import_m3']:.0f} m3")
chk('no unmet non-potable demand (all S variants)', all(x['unmetNonPotable_m3'] == 0 for k, x in v.items() if k.startswith('S_')))
chk('desalination peak within 700 m3/day (typical, dry)', v['S_selected']['peakDesalination_m3_day'] <= 700 and v['S_dry_stress']['peakDesalination_m3_day'] <= 700)
chk('rain alone meets demand on the 6.3 ha', L['kpi']['rainHarvestShareOfTotalDemand'] >= 1, f"harvested rain covers {L['kpi']['rainHarvestShareOfTotalDemand']:.0%} of demand")
chk('zero imports without desalination (outage case)', v['S_desal_outage_30d']['import_m3'] == 0, f"{v['S_desal_outage_30d']['import_m3']:.0f} m3 imported")
# coupling: water electricity in the energy graph equals the water ledger
ew = next(v2['value'] for r in g['digitalTwinsGraph']['relationships'] if r.get('name') == 'waterWorksSupply' for v2 in r['flow'].values())
chk('coupling: energy graph water-works electricity == water ledger', abs(ew - L['kpi']['electricity_MWh']) <= 0.2, f'{ew} MWh/yr')
ve = {x['variant']: x for x in LE['variants']}
chk('coupling: energy still net-positive (typical, stress)', ve['R_selected']['netExportMWh'] > 0 and ve['R_stress']['netExportMWh'] > 0, f"{ve['R_selected']['netExportMWh']:+.0f} / {ve['R_stress']['netExportMWh']:+.0f} MWh/yr")
print('ALL WATER CHECKS PASSED' if ok else 'SOME CHECKS FAILED (see above)')
