"""Build model.json, graph.json, ledger.json from results.json (selected variant)."""
import json, shutil, sys

res = json.load(open('results.json'))
R = res['R_selected']; a = R['annual']; p = R['params']; d = R['demand']; pk = R['peak']; q = R['kpi']
MODEL_SRC = sys.argv[1]
model = json.load(open(MODEL_SRC))
shutil.copy(MODEL_SRC, 'out/model.json')
r1 = lambda x: round(float(x), 1)
P = 'FCE-'
T = 'dtmi:environmental:%sTwin;3'
YR = 'MWh/yr'; YT = 'MWh_th/yr'

twins = []; rels = []; led_stock = []; led_flow = []


def twin(i, role, name, system, stock=None):
    t = {'$dtId': P + i, '$metadata': {'$model': T % role}, 'name': name, 'system': system}
    if stock:
        t['stock'] = {k: {'value': r1(v), 'unit': u} for k, (v, u, when, note) in stock.items()}
        for k, (v, u, when, note) in stock.items():
            led_stock.append({'twin': P + i, 'stockKey': k, 'value': r1(v), 'unit': u, 'referenceTime': when, 'basis': note})
    twins.append(t)


def flow(src, dst, name, system, fl, basis):
    rid = f'{P}rel-{src}-{dst}-{name}'
    rels.append({'$relationshipId': rid, '$sourceId': P + src, '$targetId': P + dst, '$relationshipName': 'flowsTo',
                 'name': name, 'system': system, 'flow': {k: {'value': r1(v), 'unit': u} for k, (v, u) in fl.items()}})
    for k, (v, u) in fl.items():
        led_flow.append({'relationship': rid, 'source': P + src, 'target': P + dst, 'flowKey': k, 'value': r1(v), 'unit': u,
                         'timeBasis': 'maximum hourly mean within design year' if u == 'MW' else 'total over design year (8,760 h)',
                         'basis': basis})


def contains(src, dst):
    rels.append({'$relationshipId': f'{P}rel-{src}-contains-{dst}', '$sourceId': P + src, '$targetId': P + dst,
                 '$relationshipName': 'contains'})


T0 = 'design year hour 0 (1 Jan 00:00)'; T1 = 'design year hour 8760 (31 Dec 24:00)'
E = 'Electricity'; TH = 'Thermal'
twin('FloatingCityPlatforms', 'Process', 'Floating city platforms (6.3 ha, 12,000 people)', 'Energy')
twin('PlatformPV', 'Input', 'Rooftop and canopy PV arrays on the platforms (5.29 MWp)', E)
twin('FloatingPVArray', 'Input', 'Floating PV outpost array beside the platforms (10 MWp, ~10 ha water)', E)
twin('OffshoreWindTurbine', 'Input', 'Dedicated offshore wind turbine with export cable (8 MW, off-site)', E)
twin('HarborWaterBody', 'Input', 'Harbor seawater body (heat source and sink)', TH)
twin('Microgrid', 'Process', 'Platform microgrid: main switchgear, feeders, energy management system', E)
twin('BatteryStorage', 'Process', 'LFP battery energy storage (40 MWh / 10 MW)', E, {
    'storedElectricity_start': (a['soc0'], 'MWh', T0, 'assumed 50 % state of charge'),
    'storedElectricity_end': (a['soc1'], 'MWh', T1, 'hourly simulation result')})
twin('SeawaterHeatPumpStation', 'Process', 'Seawater-source heat pump and chiller energy centre (8 MW_th heat / 7 MW_th cooling)', TH)
twin('HotWaterStorageTank', 'Process', 'Hot-water thermal storage tank in hull void (2,000 m3, 60 C)', TH, {
    'storedHeat_start': (a['hot0'], 'MWh_th', T0, 'assumed 50 % charged'),
    'storedHeat_end': (a['hot1'], 'MWh_th', T1, 'hourly simulation result'),
    'storedWater': (2000.0, 'm3', 'constant through design year', 'tank fill volume; capacity = 2,000 m3 x 1.163 kWh/m3K x 30 K')})
twin('ChilledWaterStorageTank', 'Process', 'Chilled-water thermal storage tank in hull void (3,000 m3)', TH, {
    'storedCoolingEnergy_start': (a['cold0'], 'MWh_th', T0, 'assumed 50 % charged'),
    'storedCoolingEnergy_end': (a['cold1'], 'MWh_th', T1, 'hourly simulation result'),
    'storedWater': (3000.0, 'm3', 'constant through design year', 'tank fill volume; capacity = 3,000 m3 x 1.163 kWh/m3K x 8 K')})
twin('BuildingStock', 'Output', 'All-electric building stock (189,000 m2 GFA)', 'Energy')
twin('WaterWorks', 'Output', 'Water works: desalination, purification, reclamation and wastewater plants', E)
twin('MobilityChargingDepot', 'Output', 'Electric ferry, shuttle and micromobility charging depot', E)
twin('PlatformMarineSystems', 'Output', 'Platform marine and public-realm systems (ballast pumps, lighting, comms)', E)
twin('MainlandGrid', 'Output', 'Mainland utility grid via link-span cable (off-site, 12 MW interconnection)', E)

for c in ['PlatformPV', 'Microgrid', 'BatteryStorage', 'SeawaterHeatPumpStation', 'BuildingStock', 'WaterWorks',
          'MobilityChargingDepot', 'PlatformMarineSystems']:
    contains('FloatingCityPlatforms', c)
contains('SeawaterHeatPumpStation', 'HotWaterStorageTank'); contains('SeawaterHeatPumpStation', 'ChilledWaterStorageTank')

SIM = 'hourly simulation, synthetic design year'
fpv_net = a['fpv_gross'] - a['fpv_loss'] - a['curt']; wind_net = a['wind_gross'] - a['wind_loss']
flow('PlatformPV', 'Microgrid', 'pvSupply', E, {'electricity': (a['pv_plat'], YR)}, SIM)
flow('FloatingPVArray', 'Microgrid', 'floatingPvSupply', E, {'electricity': (fpv_net, YR)}, SIM + '; net of 1 % cable loss and curtailment')
flow('OffshoreWindTurbine', 'Microgrid', 'windSupply', E, {'electricity': (wind_net, YR)}, SIM + '; net of 3 % export-cable loss')
flow('MainlandGrid', 'Microgrid', 'gridImport', E, {'electricity': (a['imp'], YR), 'peakPower': (pk['imp'], 'MW')}, SIM)
flow('Microgrid', 'MainlandGrid', 'gridExport', E, {'electricity': (a['exp'], YR), 'peakPower': (pk['exp'], 'MW')}, SIM + '; capped at 12 MW link')
flow('Microgrid', 'BatteryStorage', 'batteryCharge', E, {'electricity': (a['bess_ch'], YR)}, SIM)
flow('BatteryStorage', 'Microgrid', 'batteryDischarge', E, {'electricity': (a['bess_dis'], YR)}, SIM)
flow('Microgrid', 'BuildingStock', 'buildingSupply', E, {'electricity': (a['plug'], YR)}, 'demand assumption: lighting, appliances, cooking, ventilation')
flow('Microgrid', 'WaterWorks', 'waterWorksSupply', E, {'electricity': (a['water'], YR)}, 'from the coupled water model (ledger-water.json, electricityByPlant)')
flow('Microgrid', 'MobilityChargingDepot', 'chargingSupply', E, {'electricity': (a['mob'], YR)}, 'demand assumption: 250 kWh/person/yr')
flow('Microgrid', 'PlatformMarineSystems', 'platformSupply', E, {'electricity': (a['plat'], YR)}, 'demand assumption')
flow('Microgrid', 'SeawaterHeatPumpStation', 'heatPumpSupply', E, {'electricityForHeating': (a['hp_hot_e'], YR),
     'electricityForCooling': (a['hp_cold_e'], YR)}, SIM + '; COP 3.3 heating/DHW, COP 6.0 cooling (assumed)')
flow('BiogasCHPUnit', 'Microgrid', 'chpSupply', E, {'electricity': (a['chp_e'], YR)}, 'from the coupled waste model (ledger-waste.json); part of the feedstock is imported mainland organic waste')
flow('BiogasCHPUnit', 'HotWaterStorageTank', 'chpHeat', TH, {'heat': (a['chp_heat'], YT)}, 'CHP heat left after digester heating, as accepted by the tank in the hourly simulation')
flow('Microgrid', 'ResourceRecoveryCentre', 'resourceCentreSupply', E, {'electricity': (a['waste'], YR)}, 'from the coupled waste model: collection, sorting, digestion, composting')
flow('HarborWaterBody', 'SeawaterHeatPumpStation', 'seawaterHeatExtraction', TH, {'ambientHeat': (a['q_hot_made'] - a['hp_hot_e'], YT)}, 'heat made minus compressor electricity')
flow('SeawaterHeatPumpStation', 'HotWaterStorageTank', 'heatProduction', TH, {'heat': (a['q_hot_made'], YT)}, SIM)
hs = a['q_hot_deliv'] / (d['heat_th'] + d['dhw_th'] + d['gh_heat'])
flow('HotWaterStorageTank', 'BuildingStock', 'heatDelivery', TH, {'spaceHeating': (d['heat_th'] * hs, YT), 'domesticHotWater': (d['dhw_th'] * hs, YT)}, 'demand assumption; delivered after 5 % network loss')
flow('HotWaterStorageTank', 'FloatingGreenhouses', 'greenhouseHeating', TH, {'heat': (d['gh_heat'] * hs, YT)}, 'from the coupled food model: 50 kWh_th/m2/yr, winter-shaped (assumed)')
flow('Microgrid', 'FloatingGreenhouses', 'greenhouseSupply', E, {'electricity': (a['gh_e'], YR)}, 'from the coupled food model: 20 kWh/m2/yr (assumed)')
flow('Microgrid', 'FoodHub', 'foodHubSupply', E, {'electricity': (a['hub_e'], YR)}, 'from the coupled food model: cold chain, kitchens, workboat charging (assumed)')
ME = json.load(open('materials_results.json'))['M_selected']['electricity']
flow('Microgrid', 'ReuseAndFabricationWorkshop', 'workshopSupply', E, {'electricity': (ME['workshop'], YR)}, 'from the coupled materials model (assumed)')
flow('Microgrid', 'ShellAndMineralWorks', 'mineralWorksSupply', E, {'electricity': (ME['works'], YR)}, 'from the coupled materials model (assumed)')
flow('Microgrid', 'MineralAccretionFrames', 'accretionSupply', E, {'electricity': (ME['accretion'], YR)}, 'from the coupled materials model: 1 kg accreted per kWh')
flow('BuildingStock', 'ChilledWaterStorageTank', 'coolingReturn', TH, {'heatRemovedFromBuildings': (a['q_cold_deliv'], YT)}, 'cooling demand assumption; heat physically flows from buildings to the chilled loop')
flow('ChilledWaterStorageTank', 'SeawaterHeatPumpStation', 'chillerLoad', TH, {'heat': (a['q_cold_made'], YT)}, SIM)
flow('SeawaterHeatPumpStation', 'HarborWaterBody', 'heatRejection', TH, {'rejectedHeat': (a['q_cold_made'] + a['hp_cold_e'], YT)}, 'chiller load plus compressor electricity')

losses = [
    {'twin': P + 'Microgrid', 'key': 'distributionAndConversionLoss', 'value': r1(a['dist_loss']), 'unit': YR, 'destination': 'ambient air (no receiving asset twin)', 'basis': 'assumed 3 % of delivered electricity'},
    {'twin': P + 'BatteryStorage', 'key': 'roundTripLoss', 'value': r1(a['bess_loss']), 'unit': YR, 'destination': 'ambient air (no receiving asset twin)', 'basis': 'assumed 95 % one-way efficiency'},
    {'twin': P + 'FloatingPVArray', 'key': 'cableLoss', 'value': r1(a['fpv_loss']), 'unit': YR, 'destination': 'seawater/ambient', 'basis': 'assumed 1 %'},
    {'twin': P + 'FloatingPVArray', 'key': 'curtailedGeneration', 'value': r1(a['curt']), 'unit': YR, 'destination': 'not generated', 'basis': SIM + '; export above 12 MW link'},
    {'twin': P + 'OffshoreWindTurbine', 'key': 'exportCableLoss', 'value': r1(a['wind_loss']), 'unit': YR, 'destination': 'seawater/ambient', 'basis': 'assumed 3 %'},
    {'twin': P + 'HotWaterStorageTank', 'key': 'networkHeatLoss', 'value': r1(a['q_hot_netloss']), 'unit': YT, 'destination': 'ambient', 'basis': 'assumed 5 % of tank discharge'},
    {'twin': P + 'HotWaterStorageTank', 'key': 'tankStandingLoss', 'value': r1(a['q_hot_tankloss']), 'unit': YT, 'destination': 'ambient', 'basis': 'assumed 0.02 %/h of stored heat'},
    {'twin': P + 'BiogasCHPUnit', 'key': 'chpHeatNotAccepted', 'value': r1(a['chp_heat_dump']), 'unit': YT, 'destination': 'ambient (tank full)', 'basis': SIM},
    {'twin': P + 'ChilledWaterStorageTank', 'key': 'networkHeatGain', 'value': r1(a['q_cold_netgain']), 'unit': YT, 'destination': 'from ambient into chilled loop', 'basis': 'assumed 5 % of tank discharge'},
    {'twin': P + 'ChilledWaterStorageTank', 'key': 'tankStandingGain', 'value': r1(a['q_cold_tankgain']), 'unit': YT, 'destination': 'from ambient into tank', 'basis': 'assumed 0.02 %/h of stored cooling energy'},
]
gross = [
    {'twin': P + 'PlatformPV', 'key': 'grossGeneration', 'value': r1(a['pv_plat']), 'unit': YR},
    {'twin': P + 'FloatingPVArray', 'key': 'grossGeneration', 'value': r1(a['fpv_gross']), 'unit': YR},
    {'twin': P + 'OffshoreWindTurbine', 'key': 'grossGeneration', 'value': r1(a['wind_gross']), 'unit': YR},
    {'twin': P + 'BiogasCHPUnit', 'key': 'grossGeneration', 'value': r1(a['chp_e']), 'unit': YR},
]
roof = 63000 * 0.5
capacities = [
    {'twin': P + 'PlatformPV', 'capacity': 5.29, 'unit': 'MWp', 'basis': f'roofs {roof:.0f} m2 x 65 % usable + canopies over 15 % of open deck = 25,200 m2 x 0.21 kWp/m2'},
    {'twin': P + 'FloatingPVArray', 'capacity': 10.0, 'unit': 'MWp', 'basis': 'about 10 ha of water at an assumed 1 MWp/ha'},
    {'twin': P + 'OffshoreWindTurbine', 'capacity': 8.0, 'unit': 'MW', 'basis': 'one turbine; capacity factor 0.30 assumed, no site data'},
    {'twin': P + 'BatteryStorage', 'capacity': 40.0, 'unit': 'MWh', 'power': 10.0, 'powerUnit': 'MW', 'basis': 'usable 10-100 % state of charge'},
    {'twin': P + 'HotWaterStorageTank', 'capacity': 69.8, 'unit': 'MWh_th', 'basis': '2,000 m3, 30 K usable'},
    {'twin': P + 'ChilledWaterStorageTank', 'capacity': 27.9, 'unit': 'MWh_th', 'basis': '3,000 m3, 8 K usable'},
    {'twin': P + 'SeawaterHeatPumpStation', 'capacity': 8.0, 'unit': 'MW_th heating', 'coolingCapacity': 7.0, 'coolingUnit': 'MW_th', 'basis': f"simulated peaks {pk['hp_hot']:.1f} / {pk['hp_cold']:.1f} MW_th; sized for stress case"},
    {'twin': P + 'MainlandGrid', 'capacity': 12.0, 'unit': 'MW interconnection', 'basis': 'assumed link rating'},
]


def vrow(k):
    r = res[k]; x = r['annual']; kk = r['kpi']
    return {'variant': k, 'windMW': r['params']['wind_mw'], 'floatingPvMWp': r['params']['fpv_mwp'], 'batteryMWh': r['params']['bess_mwh'],
            'consumptionMWh': r1(kk['consumption_end_use']), 'grossGenerationMWh': r1(kk['generation_gross']),
            'importMWh': r1(x['imp']), 'exportMWh': r1(x['exp']), 'curtailedMWh': r1(x['curt']), 'netExportMWh': r1(kk['net_export']),
            'selfSufficiency': round(kk['self_sufficiency'], 3), 'batteryEquivalentCycles': round(kk['bess_cycles']),
            'unmetThermalMWh_th': r1(x['unmet_hot'] + x['unmet_cold'])}


ledger = {
    'design': 'Net-positive energy system for a 6.3 ha floating city of 12,000 people', 'idPrefix': P,
    'goal': {'resource': 'electricity (all-electric city; site energy)',
             'criterion': 'annual electricity exported across the boundary exceeds annual electricity imported, in a typical year and in the stress year',
             'accountingPeriod': 'one design year, 8,760 hourly steps (synthetic weather and load shapes)',
             'boundary': 'the 6.3 ha platforms plus two dedicated generation assets outside the platforms (floating PV array, offshore wind turbine). Mainland grid and harbor water body are outside the boundary; exchanges with them are recorded as flows.',
             'scope': 'operational energy only; embodied energy, food production and construction are excluded'},
    'boundaryStatus': {P + 'FloatingPVArray': 'outside the 6.3 ha, inside the accounting boundary', P + 'OffshoreWindTurbine': 'off-site, inside the accounting boundary',
                       P + 'MainlandGrid': 'outside the boundary (role recorded as Output; also supplies imports)', P + 'HarborWaterBody': 'outside the boundary (environmental heat source and sink)'},
    'assumptions': [
        {'item': 'Setting', 'value': 'Busan North Port, Korea (35.1 N)', 'status': 'assumption', 'basis': 'brief gives no location; 6.3 ha / 12,000 people matches the published OCEANIX Busan prototype'},
        {'item': 'PV specific yield', 'value': 1200, 'unit': 'kWh/kWp/yr', 'status': 'evidence', 'basis': 'Kim, Shin & Yoon (2014): 1,193.5 kWh/kWp/yr for Busan on a horizontal plane'},
        {'item': 'PV seasonal shape', 'value': 'spring 5.33, summer 5.29, autumn 3.67, winter 3.25 kWh/kW/day (ratios only)', 'status': 'evidence', 'basis': 'profilesolar.com Busan page (NASA POWER)'},
        {'item': 'Wind capacity factor', 'value': 0.30, 'status': 'assumption', 'basis': 'no measured value found for the Busan coast; stress case uses 0.25'},
        {'item': 'Gross floor area', 'value': 189000, 'unit': 'm2', 'status': 'assumption', 'basis': 'FAR 3.0 = 50 % coverage x 6 levels; published concept is low-rise'},
        {'item': 'Lighting, appliances, cooking', 'value': '950 kWh/person/yr residential + 60 kWh/m2/yr on 30 % non-residential GFA', 'status': 'assumption', 'basis': 'benchmark: Korean household electricity 1,354 kWh/person in 2016 (Statista)'},
        {'item': 'Cooling demand', 'value': 35, 'unit': 'kWh_th/m2/yr', 'status': 'assumption', 'basis': 'cross-check: KEPCO per-capita cooling electricity 191.5 kWh (Korea Herald, 2026)'},
        {'item': 'Space heating demand', 'value': 25, 'unit': 'kWh_th/m2/yr', 'status': 'assumption', 'basis': 'high-performance envelope'},
        {'item': 'Domestic hot water', 'value': '40 L/person/day heated by 40 K', 'status': 'assumption'},
        {'item': 'Water works electricity', 'value': 'taken from the coupled water model (ledger-water.json)', 'status': 'calculation', 'basis': 'replaces the earlier 150 L/person/day x 4.5 kWh/m3 placeholder (2,957 MWh/yr)'},
        {'item': 'Mobility charging', 'value': 250, 'unit': 'kWh/person/yr', 'status': 'assumption'},
        {'item': 'Platform marine systems', 'value': 1000, 'unit': 'MWh/yr', 'status': 'assumption'},
        {'item': 'Heat pump COP', 'value': 'heating and hot water 3.3; cooling 6.0', 'status': 'assumption'},
        {'item': 'Losses', 'value': 'distribution 3 %; battery 95 % one-way; thermal network 5 %; tank 0.02 %/h; floating PV cable 1 %; wind cable 3 %', 'status': 'assumption'},
        {'item': 'Floating PV density', 'value': 1.0, 'unit': 'MWp/ha', 'status': 'assumption'},
        {'item': 'Weather and load time series', 'value': 'synthetic hourly shapes scaled to the annual totals above', 'status': 'assumption', 'basis': 'not measured data; see simulate.py'},
    ],
    'capacities': capacities, 'stocks': led_stock, 'flows': led_flow, 'grossGeneration': gross, 'lossesAndGains': losses,
    'demandTotals': {'electricityEndUse_MWh': r1(q['consumption_end_use']), 'perCapita_kWh': round(q['kwh_per_capita']),
                     'coolingDemand_MWh_th': r1(d['cool_th']), 'spaceHeatingDemand_MWh_th': r1(d['heat_th']), 'hotWaterDemand_MWh_th': r1(d['dhw_th']),
                     'waterVolume_m3': r1(d['water_m3'])},
    'kpi': {'netExport_MWh': r1(q['net_export']), 'exportToImportRatio': round(q['net_positive_ratio'], 2),
            'netSurplusShareOfConsumption': round(q['net_surplus_share_of_consumption'], 3), 'selfSufficiency': round(q['self_sufficiency'], 3),
            'onPlatformPvShareOfConsumption': round(a['pv_plat'] / q['consumption_end_use'], 3),
            'peakLoad_MW': round(pk['load'], 2), 'peakImport_MW': round(pk['imp'], 2), 'peakExport_MW': round(pk['exp'], 2)},
    'spatial': {'platformArea_m2': 63000, 'peoplePerHectare': round(12000 / 6.3), 'grossFloorAreaPerPerson_m2': 15.75,
                'platformPvArea_m2': 25200, 'platformPvShareOfPlatformArea': 0.40,
                'floatingPvWaterArea_ha': 10.0, 'floatingPvAreaRelativeToPlatforms': round(10 / 6.3, 2),
                'thermalStorageWaterMass_t': 5000},
    'variants': [vrow(k) for k in res],
    'unresolved': [
        {'item': 'Wind resource at the turbine site', 'affects': 'net-positive margin; wind supplies about half of generation', 'status': 'unresolved: needs measured or reanalysis wind data'},
        {'item': 'Turbine location, consenting and cable route', 'affects': 'feasibility of the off-site asset', 'status': 'unresolved'},
        {'item': 'Floating PV survivability under typhoon waves and port navigation limits', 'affects': '10 ha floating array', 'status': 'untested'},
        {'item': 'Hull buoyancy and stability with 5,000 t of thermal-storage water and battery mass', 'affects': 'storage placement', 'status': 'untested'},
        {'item': 'Capital cost, levelised cost and tariff/export rules', 'affects': 'economic check', 'status': 'not estimated; no defensible cost data gathered'},
        {'item': 'Embodied energy and carbon of platforms and equipment', 'affects': 'life-cycle net-positive claim', 'status': 'not assessed (operational scope only)'},
        {'item': 'Electrical losses to ambient air', 'affects': 'graph completeness', 'status': 'schema limitation: losses have no receiving asset twin, so they are held in lossesAndGains linked by twin ID; a Twin-level loss map would be the needed extension'},
        {'item': 'Stock reference times and flow time bases', 'affects': 'graph interpretation', 'status': 'schema limitation: quantity objects carry only value and unit, so times are held in this ledger'},
    ],
}
graph = {'digitalTwinsFileInfo': {'fileVersion': '1.0.0'}, 'digitalTwinsModels': model,
         'digitalTwinsGraph': {'digitalTwins': twins, 'relationships': rels}}
json.dump(graph, open('out/graph.json', 'w'), indent=2)
json.dump(ledger, open('out/ledger.json', 'w'), indent=2)
print(len(twins), 'twins', len(rels), 'relationships')
