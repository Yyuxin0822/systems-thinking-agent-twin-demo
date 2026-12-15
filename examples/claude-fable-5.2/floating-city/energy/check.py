"""Checks on the exported files only (graph.json + ledger.json): structure, then balances. Local checks, not an Azure import."""
import json, math
g = json.load(open('out/graph.json')); L = json.load(open('out/ledger.json'))
tw = {t['$dtId']: t for t in g['digitalTwinsGraph']['digitalTwins']}; rels = g['digitalTwinsGraph']['relationships']
models = {m['@id'] for m in g['digitalTwinsModels']}
ok = True


def chk(name, cond, detail=''):
    global ok
    ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + name + (' | ' + detail if detail else ''))


def qmap(m):
    return all(set(v) == {'value', 'unit'} and isinstance(v['value'], float) and math.isfinite(v['value']) and isinstance(v['unit'], str) for v in m.values())


chk('unique twin ids', len(tw) == len(g['digitalTwinsGraph']['digitalTwins']))
chk('unique relationship ids', len({r['$relationshipId'] for r in rels}) == len(rels))
chk('model references exist', all(t['$metadata']['$model'] in models for t in tw.values()))
chk('twin properties declared', all(set(t) <= {'$dtId', '$metadata', 'name', 'system', 'stock'} for t in tw.values()))
chk('relationship names/endpoints', all(r['$relationshipName'] in ('flowsTo', 'contains') and r['$sourceId'] in tw and r['$targetId'] in tw for r in rels))
chk('contains has no custom properties', all(set(r) == {'$relationshipId', '$sourceId', '$targetId', '$relationshipName'} for r in rels if r['$relationshipName'] == 'contains'))
chk('flowsTo properties declared and populated', all(set(r) == {'$relationshipId', '$sourceId', '$targetId', '$relationshipName', 'name', 'system', 'flow'} and r['flow'] for r in rels if r['$relationshipName'] == 'flowsTo'))
chk('quantity map structure', all(qmap(t.get('stock', {})) for t in tw.values()) and all(qmap(r['flow']) for r in rels if 'flow' in r))
par = {}
for r in rels:
    if r['$relationshipName'] == 'contains': par.setdefault(r['$targetId'], []).append(r['$sourceId'])
def cyc(n, seen=()):
    return n in seen or any(cyc(p, seen + (n,)) for p in par.get(n, []))
chk('containment acyclic, single parent', not any(cyc(n) for n in tw) and all(len(v) == 1 for v in par.values()))
# ledger agreement
lf = {(f['relationship'], f['flowKey']): f['value'] for f in L['flows']}
gf = {(r['$relationshipId'], k): v['value'] for r in rels if 'flow' in r and r['system'] in ('Electricity', 'Thermal', 'Energy') for k, v in r['flow'].items()}
chk('energy ledger flows == graph energy flows', lf == gf, f'{len(gf)} flow quantities')
ls = {(s['twin'], s['stockKey']): s['value'] for s in L['stocks']}
gs = {(i, k): v['value'] for i, t in tw.items() if t['system'] in ('Electricity', 'Thermal', 'Energy') for k, v in t.get('stock', {}).items() if not k.startswith('material')}
chk('energy ledger stocks == graph energy stocks', ls == gs, f'{len(gs)} stock quantities')

P = L['idPrefix']
def F(src, dst, key, unit):
    return sum(v['value'] for r in rels if 'flow' in r and r['$sourceId'] == P + src and r['$targetId'] == P + dst for k, v in r['flow'].items() if k == key and v['unit'] == unit)
def into(n, unit, keys=None):
    return sum(v['value'] for r in rels if 'flow' in r and r['$targetId'] == P + n for k, v in r['flow'].items() if v['unit'] == unit and (keys is None or k in keys))
def outof(n, unit, keys=None):
    return sum(v['value'] for r in rels if 'flow' in r and r['$sourceId'] == P + n for k, v in r['flow'].items() if v['unit'] == unit and (keys is None or k in keys))
def loss(n, key):
    return next(x['value'] for x in L['lossesAndGains'] if x['twin'] == P + n and x['key'] == key)
def gross(n):
    return next(x['value'] for x in L['grossGeneration'] if x['twin'] == P + n)
def st(n, k):
    return tw[P + n]['stock'][k]['value']
E = 'MWh/yr'; T = 'MWh_th/yr'; TOL = 1.0
def bal(name, resid):
    chk(f'balance: {name}', abs(resid) <= TOL, f'residual {resid:+.2f}')

bal('Microgrid (electricity)', into('Microgrid', E) - outof('Microgrid', E) - loss('Microgrid', 'distributionAndConversionLoss'))
bal('BatteryStorage', into('BatteryStorage', E) - outof('BatteryStorage', E) - loss('BatteryStorage', 'roundTripLoss') - (st('BatteryStorage', 'storedElectricity_end') - st('BatteryStorage', 'storedElectricity_start')))
bal('FloatingPVArray', gross('FloatingPVArray') - loss('FloatingPVArray', 'cableLoss') - loss('FloatingPVArray', 'curtailedGeneration') - outof('FloatingPVArray', E))
bal('OffshoreWindTurbine', gross('OffshoreWindTurbine') - loss('OffshoreWindTurbine', 'exportCableLoss') - outof('OffshoreWindTurbine', E))
bal('PlatformPV', gross('PlatformPV') - outof('PlatformPV', E))
# heat pump station: electricity in (MWh == MWh_th, 1:1) + heat in = heat out
bal('SeawaterHeatPumpStation (energy)', into('SeawaterHeatPumpStation', E) + into('SeawaterHeatPumpStation', T) - outof('SeawaterHeatPumpStation', T))
bal('HotWaterStorageTank', into('HotWaterStorageTank', T) - outof('HotWaterStorageTank', T) - loss('HotWaterStorageTank', 'networkHeatLoss') - loss('HotWaterStorageTank', 'tankStandingLoss') - (st('HotWaterStorageTank', 'storedHeat_end') - st('HotWaterStorageTank', 'storedHeat_start')))
# chilled tank: stored cooling energy rises with heat sent to chillers, falls with heat absorbed
bal('ChilledWaterStorageTank', outof('ChilledWaterStorageTank', T) - into('ChilledWaterStorageTank', T) - loss('ChilledWaterStorageTank', 'networkHeatGain') - loss('ChilledWaterStorageTank', 'tankStandingGain') - (st('ChilledWaterStorageTank', 'storedCoolingEnergy_end') - st('ChilledWaterStorageTank', 'storedCoolingEnergy_start')))
imp = F('MainlandGrid', 'Microgrid', 'electricity', E); exp = F('Microgrid', 'MainlandGrid', 'electricity', E)
enduse = sum(F('Microgrid', n, k, E) for n, k in [('BuildingStock', 'electricity'), ('WaterWorks', 'electricity'), ('MobilityChargingDepot', 'electricity'), ('PlatformMarineSystems', 'electricity'), ('ResourceRecoveryCentre', 'electricity'), ('FloatingGreenhouses', 'electricity'), ('FoodHub', 'electricity'), ('ReuseAndFabricationWorkshop', 'electricity'), ('ShellAndMineralWorks', 'electricity'), ('MineralAccretionFrames', 'electricity'), ('SeawaterHeatPumpStation', 'electricityForHeating'), ('SeawaterHeatPumpStation', 'electricityForCooling')])
gen = sum(gross(n) for n in ('PlatformPV', 'FloatingPVArray', 'OffshoreWindTurbine', 'BiogasCHPUnit'))
el_loss = loss('Microgrid', 'distributionAndConversionLoss') + loss('BatteryStorage', 'roundTripLoss') + loss('FloatingPVArray', 'cableLoss') + loss('FloatingPVArray', 'curtailedGeneration') + loss('OffshoreWindTurbine', 'exportCableLoss')
dsoc = st('BatteryStorage', 'storedElectricity_end') - st('BatteryStorage', 'storedElectricity_start')
bal('whole boundary (electricity)', gen + imp - enduse - exp - el_loss - dsoc)
print(f'  generation {gen:.1f} + import {imp:.1f} = end use {enduse:.1f} + export {exp:.1f} + losses/curtailment {el_loss:.1f} + battery stock change {dsoc:+.1f}')
chk('net-positive, typical year', exp > imp, f'export {exp:.1f} - import {imp:.1f} = {exp - imp:+.1f} MWh/yr')
chk('ledger KPI agrees with graph', abs(L['kpi']['netExport_MWh'] - (exp - imp)) <= 0.2)
v = {x['variant']: x for x in L['variants']}
chk('net-positive, stress year', v['R_stress']['netExportMWh'] > 0, f"{v['R_stress']['netExportMWh']:+.1f} MWh/yr")
chk('no unmet thermal demand (typical, stress)', v['R_selected']['unmetThermalMWh_th'] == 0 and v['R_stress']['unmetThermalMWh_th'] == 0)
chk('peak import and export within 12 MW link', L['kpi']['peakImport_MW'] <= 12 and L['kpi']['peakExport_MW'] <= 12)
chk('net-positive within the 6.3 ha alone', L['kpi']['onPlatformPvShareOfConsumption'] >= 1, f"on-platform PV covers {L['kpi']['onPlatformPvShareOfConsumption']:.0%} of consumption")
chk('net-positive in a year without the wind turbine', v['R_wind_outage_year']['netExportMWh'] > 0, f"{v['R_wind_outage_year']['netExportMWh']:+.1f} MWh/yr")
print('ALL STRUCTURAL/BALANCE CHECKS PASSED' if ok else 'SOME CHECKS FAILED (see above)')
