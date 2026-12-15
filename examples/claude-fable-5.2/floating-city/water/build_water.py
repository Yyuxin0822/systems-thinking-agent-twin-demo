"""Append the water system to out/graph.json and write out/ledger-water.json (selected variant of water_results.json)."""
import json
W = json.load(open('water_results.json')); S = W['S_selected']; a = S['annual']; p = S['params']; q = S['kpi']; en = S['energy']
EN = json.load(open('results.json'))
g = json.load(open('out/graph.json')); tw = g['digitalTwinsGraph']['digitalTwins']; rels = g['digitalTwinsGraph']['relationships']
P = 'FCE-'; T = 'dtmi:environmental:%sTwin;3'; U = 'm3/yr'; r1 = lambda x: round(float(x), 1)
led_stock = []; led_flow = []
T0 = 'design year day 0 (1 Jan 00:00)'; T1 = 'design year day 365 (31 Dec 24:00)'; SIM = 'daily simulation, synthetic design year'


def twin(i, role, name, stock=None):
    t = {'$dtId': P + i, '$metadata': {'$model': T % role}, 'name': name, 'system': 'Water'}
    if stock:
        t['stock'] = {k: {'value': r1(v), 'unit': 'm3'} for k, (v, when, note) in stock.items()}
        led_stock.extend([{'twin': P + i, 'stockKey': k, 'value': r1(v), 'unit': 'm3', 'referenceTime': when, 'basis': note} for k, (v, when, note) in stock.items()])
    tw.append(t)


def flow(src, dst, name, key, v, basis=SIM):
    rid = f'{P}rel-{src}-{dst}-{name}'
    rels.append({'$relationshipId': rid, '$sourceId': P + src, '$targetId': P + dst, '$relationshipName': 'flowsTo', 'name': name,
                 'system': 'Water', 'flow': {key: {'value': r1(v), 'unit': U}}})
    led_flow.append({'relationship': rid, 'source': P + src, 'target': P + dst, 'flowKey': key, 'value': r1(v), 'unit': U,
                     'timeBasis': 'total over design year (365 days)', 'basis': basis})


def contains(src, dst):
    rels.append({'$relationshipId': f'{P}rel-{src}-contains-{dst}', '$sourceId': P + src, '$targetId': P + dst, '$relationshipName': 'contains'})


for t in tw:   # shared twins now serve both systems
    if t['$dtId'] in (P + 'BuildingStock', P + 'WaterWorks', P + 'FloatingCityPlatforms'): t['system'] = 'Energy; Water'
    if t['$dtId'] == P + 'HarborWaterBody': t['system'] = 'Thermal; Water'

twin('RainCatchmentSurfaces', 'Input', 'Roofs, PV canopies and decks as rain catchment (6.3 ha)')
twin('RainwaterCisterns', 'Process', 'Rainwater cisterns in hull voids (5,000 m3)', {
    'storedRainwater_start': (a['cis0'], T0, 'assumed half full'), 'storedRainwater_end': (a['cis1'], T1, SIM)})
twin('SeawaterDesalinationPlant', 'Process', 'Seawater reverse-osmosis desalination plant (700 m3/day)')
twin('PotableWaterWorks', 'Process', 'Potable treatment works and reservoir (3,000 m3)', {
    'storedPotableWater_start': (a['pot0'], T0, 'assumed full'), 'storedPotableWater_end': (a['pot1'], T1, SIM)})
twin('GreywaterReclamationPlant', 'Process', 'Greywater membrane-bioreactor reclamation plant (720 m3/day)')
twin('AdvancedWaterPurificationPlant', 'Process', 'Advanced purification plant for potable reuse (600 m3/day feed)')
twin('WastewaterResourceRecoveryPlant', 'Process', 'Blackwater treatment and resource recovery plant (760 m3/day)')
twin('FloatingTreatmentWetlands', 'Process', 'Floating treatment wetlands beside the platforms (0.6 ha)', {
    'retainedWater': (3000.0, 'constant through design year', 'assumed 0.5 m mean depth over 6,000 m2')})
twin('ReclaimedWaterReservoir', 'Process', 'Reclaimed-water reservoir in hull voids (2,000 m3)', {
    'storedReclaimedWater_start': (a['rec0'], T0, 'assumed half full'), 'storedReclaimedWater_end': (a['rec1'], T1, SIM)})
twin('PlatformGreenspace', 'Output', 'Platform gardens, green decks and urban farm beds (0.95 ha)')
twin('MainlandWaterNetwork', 'Output', 'Mainland water network: reclaimed-water main and potable backup main (off-site)')

for c in ['RainCatchmentSurfaces', 'RainwaterCisterns', 'ReclaimedWaterReservoir', 'PlatformGreenspace']: contains('FloatingCityPlatforms', c)
for c in ['SeawaterDesalinationPlant', 'PotableWaterWorks', 'GreywaterReclamationPlant', 'AdvancedWaterPurificationPlant', 'WastewaterResourceRecoveryPlant']: contains('WaterWorks', c)

flow('RainCatchmentSurfaces', 'RainwaterCisterns', 'rainHarvest', 'rainwater', a['harvest'], SIM + '; rainfall x effective catchment 47,250 m2')
flow('RainwaterCisterns', 'PotableWaterWorks', 'rainSupply', 'rainwater', a['rain_to_works'])
flow('RainwaterCisterns', 'HarborWaterBody', 'cisternOverflow', 'rainwater', a['cis_overflow'], SIM + '; simulated result, zero in the typical year')
flow('HarborWaterBody', 'SeawaterDesalinationPlant', 'seawaterIntake', 'seawater', a['desal_intake'], 'product / 45 % recovery (assumed)')
flow('SeawaterDesalinationPlant', 'PotableWaterWorks', 'desalinatedSupply', 'desalinatedWater', a['desal_prod'])
flow('SeawaterDesalinationPlant', 'HarborWaterBody', 'brineReturn', 'brine', a['brine'])
flow('AdvancedWaterPurificationPlant', 'PotableWaterWorks', 'purifiedSupply', 'purifiedWater', a['awp_prod'])
flow('AdvancedWaterPurificationPlant', 'HarborWaterBody', 'concentrateReturn', 'concentrate', a['awp_conc'], '20 % of feed (assumed)')
flow('MainlandWaterNetwork', 'PotableWaterWorks', 'potableImport', 'potableWater', a['imp'], SIM + '; simulated result, zero in the typical year')
flow('PotableWaterWorks', 'BuildingStock', 'potableSupply', 'potableWater', a['potable'], 'demand assumption: 80 L/person/day')
flow('PotableWaterWorks', 'WastewaterResourceRecoveryPlant', 'filterBackwash', 'backwash', a['backwash'], '2 % of rainwater treated (assumed)')
flow('BuildingStock', 'GreywaterReclamationPlant', 'greywaterCollection', 'greywater', a['grey'], '65 % of potable use (assumed)')
flow('BuildingStock', 'WastewaterResourceRecoveryPlant', 'blackwaterCollection', 'blackwater', a['black'], '27 % of potable use + 95 % of non-potable use (assumed)')
flow('GreywaterReclamationPlant', 'AdvancedWaterPurificationPlant', 'purificationFeed', 'reclaimedGreywater', a['gw_to_awp'])
flow('GreywaterReclamationPlant', 'ReclaimedWaterReservoir', 'greywaterSurplus', 'reclaimedGreywater', a['gw_to_res'])
flow('GreywaterReclamationPlant', 'WastewaterResourceRecoveryPlant', 'membraneReject', 'reject', a['gw_reject'], '5 % of greywater (assumed)')
flow('WastewaterResourceRecoveryPlant', 'AnaerobicDigester', 'sludgeWater', 'waterInSludge', a['biosolids_water'], 'thickened sludge, 3 % of plant inflow (assumed); same stream as sewageSludge in the waste system, 1 m3 taken as 1 t')
flow('DigestateCompostingHall', 'WastewaterResourceRecoveryPlant', 'centrateReturn', 'centrate', a['centrate'], 'digestate dewatering liquor from the coupled waste model (ledger-waste.json)')
flow('WastewaterResourceRecoveryPlant', 'FloatingTreatmentWetlands', 'effluentPolishing', 'treatedEffluent', a['effluent'], '97 % of inflow (assumed)')
flow('FloatingTreatmentWetlands', 'ReclaimedWaterReservoir', 'polishedSupply', 'polishedWater', a['polished'])
flow('ReclaimedWaterReservoir', 'BuildingStock', 'nonPotableSupply', 'nonPotableWater', a['np_build'], 'demand assumption: 30 L/person/day for flushing and cleaning')
flow('ReclaimedWaterReservoir', 'PlatformGreenspace', 'irrigation', 'nonPotableWater', a['irrigation'], 'demand assumption: 10 L/person/day mean, seasonal, none on rain days')
flow('ReclaimedWaterReservoir', 'MainlandWaterNetwork', 'reclaimedExport', 'reclaimedWater', a['export'], SIM + '; surplus, capped at 800 m3/day')
flow('ReclaimedWaterReservoir', 'HarborWaterBody', 'reservoirOverflow', 'polishedWater', a['res_overflow'], SIM + '; surplus above export pipe capacity')

lg = lambda t, k, v, sign, note: {'twin': P + t, 'key': k, 'value': r1(v), 'unit': U, 'sign': sign, 'counterpart': note}
losses = [
    lg('RainCatchmentSurfaces', 'grossRainfall', a['rain_gross'], 'gain', 'atmosphere; 1,519.1 mm on 63,000 m2'),
    lg('RainCatchmentSurfaces', 'rainNotHarvested', a['not_harvested'], 'loss', 'evaporation, soil retention and first-flush; runoff coefficients assumed'),
    lg('PotableWaterWorks', 'distributionLeakage', a['leak'], 'loss', 'harbor; assumed 2 % of potable supply'),
    lg('BuildingStock', 'consumedPotableWater', a['consumed'], 'loss', 'drinking, cooking, evaporation; assumed 8 %'),
    lg('BuildingStock', 'evaporatedNonPotableWater', a['np_evap'], 'loss', 'cleaning evaporation; assumed 5 %'),
    lg('FloatingTreatmentWetlands', 'directRainfall', a['wet_rain'], 'gain', 'atmosphere'),
    lg('FloatingTreatmentWetlands', 'evapotranspiration', a['wet_et'], 'loss', 'atmosphere; assumed 1,000 mm/yr'),
    lg('PlatformGreenspace', 'evapotranspirationOfIrrigation', a['irrigation'], 'loss', 'atmosphere; all irrigation assumed taken up or evaporated'),
]


def vrow(k):
    r = W[k]; x = r['annual']; kk = r['kpi']
    return {'variant': k, 'demand_m3': r1(kk['total_demand']), 'rainUsed_m3': r1(x['rain_to_works']), 'purified_m3': r1(x['awp_prod']), 'desalinated_m3': r1(x['desal_prod']),
            'import_m3': r1(x['imp']), 'export_m3': r1(x['export']), 'netExport_m3': r1(kk['net_export']), 'dischargedToHarbor_m3': r1(x['res_overflow'] + x['cis_overflow']),
            'brineAndConcentrate_m3': r1(x['brine'] + x['awp_conc']), 'electricity_MWh': r1(kk['electricity_MWh']), 'kWhPerM3Demand': round(kk['kwh_per_m3_demand'], 2),
            'peakDesalination_m3_day': round(r['peak']['desal']), 'unmetNonPotable_m3': r1(x['np_short'])}


er = EN['R_selected']; es = EN['R_stress']
ledger = {
    'design': 'Net-positive water system for a 6.3 ha floating city of 12,000 people', 'idPrefix': P, 'system': 'Water',
    'goal': {'resource': 'fresh water (potable and reclaimed); seawater and brine are tracked separately and do not count',
             'criterion': 'annual fresh water delivered to the mainland network exceeds fresh water drawn from it, in a typical year, a dry stress year and with a 30-day plant outage',
             'accountingPeriod': 'one design year, 365 daily steps (synthetic rainfall)',
             'boundary': 'the 6.3 ha platforms plus the floating treatment wetlands beside them. Mainland water network and harbor water body are outside; exchanges are recorded as flows.',
             'scope': 'water volumes only; salt, nutrient and pathogen loads are not modeled'},
    'boundaryStatus': {P + 'FloatingTreatmentWetlands': 'outside the 6.3 ha, inside the accounting boundary', P + 'MainlandWaterNetwork': 'outside the boundary (role Output; also the backup potable source)',
                       P + 'HarborWaterBody': 'outside the boundary (seawater source; receives brine, concentrate and overflow)',
                       P + 'WaterWorks': 'assembly shared with the energy system, where its role is Output; the schema allows one role per twin'},
    'assumptions': [
        {'item': 'Annual rainfall', 'value': 1519.1, 'unit': 'mm', 'status': 'evidence', 'basis': 'WMO/NOAA 1981-2010 normals for Busan (station 47159)'},
        {'item': 'Monthly rainfall shape and wet days', 'value': 'Jan 34.5, Feb 49.6, Mar 89.7 mm cited; Apr-Dec approximate; 75 wet days', 'status': 'partly evidence, partly assumption', 'basis': 'KMA 1991-2020 normals (Jan-Mar), 75.2 days >= 1 mm (NOAA); daily series synthetic'},
        {'item': 'Demand', 'value': '80 L/person/day potable + 30 non-potable in buildings + 10 irrigation = 120', 'status': 'assumption', 'basis': 'efficient fixtures; replaces the 150 L/person/day placeholder in the first energy model'},
        {'item': 'Effective catchment', 'value': 47250, 'unit': 'm2', 'status': 'assumption', 'basis': 'roofs 31,500 x 0.9 + paved deck 22,050 x 0.75 + greenspace 9,450 x 0.25'},
        {'item': 'Building water split', 'value': 'potable: 8 % consumed, 65 % greywater, 27 % blackwater; non-potable: 5 % evaporated', 'status': 'assumption'},
        {'item': 'Recoveries', 'value': 'greywater plant 95 %, purification 80 %, wastewater plant 97 %, desalination 45 %, rain treatment 98 %', 'status': 'assumption'},
        {'item': 'Desalination electricity', 'value': 4.0, 'unit': 'kWh/m3', 'status': 'evidence', 'basis': 'reported range 3.5-4.5 kWh/m3 for seawater reverse osmosis (Frontiers in Sustainable Cities, 2020)'},
        {'item': 'Purification electricity', 'value': 1.75, 'unit': 'kWh/m3', 'status': 'evidence', 'basis': 'reported range 1.5-2.0 kWh/m3 for indirect potable reuse (same source)'},
        {'item': 'Rain treatment electricity', 'value': 0.3, 'unit': 'kWh/m3', 'status': 'evidence', 'basis': 'reported range 0.2-0.4 kWh/m3 for conventional surface water treatment (same source)'},
        {'item': 'Other electricity', 'value': 'greywater plant 0.8, wastewater plant 1.0, distribution 0.4, wetlands 0.05 kWh/m3', 'status': 'assumption'},
        {'item': 'Wetland sizing', 'value': '6,000 m2 at about 0.1 m/day hydraulic loading', 'status': 'assumption'},
    ],
    'capacities': [
        {'twin': P + 'RainwaterCisterns', 'capacity': 5000, 'unit': 'm3'}, {'twin': P + 'PotableWaterWorks', 'capacity': 3000, 'unit': 'm3 reservoir', 'treatment': 800, 'treatmentUnit': 'm3/day rainwater'},
        {'twin': P + 'ReclaimedWaterReservoir', 'capacity': 2000, 'unit': 'm3'}, {'twin': P + 'SeawaterDesalinationPlant', 'capacity': 700, 'unit': 'm3/day', 'basis': f"simulated peak {S['peak']['desal']:.0f} typical, {W['S_dry_stress']['peak']['desal']:.0f} dry stress"},
        {'twin': P + 'AdvancedWaterPurificationPlant', 'capacity': 600, 'unit': 'm3/day feed'}, {'twin': P + 'GreywaterReclamationPlant', 'capacity': 720, 'unit': 'm3/day', 'basis': 'stress-year greywater flow'},
        {'twin': P + 'WastewaterResourceRecoveryPlant', 'capacity': 760, 'unit': 'm3/day', 'basis': 'stress-year inflow'}, {'twin': P + 'FloatingTreatmentWetlands', 'capacity': 6000, 'unit': 'm2'},
        {'twin': P + 'MainlandWaterNetwork', 'capacity': 800, 'unit': 'm3/day export pipe'},
    ],
    'stocks': led_stock, 'flows': led_flow, 'lossesAndGains': losses,
    'electricityByPlant_MWh_per_yr': {k: r1(v) for k, v in en.items()},
    'kpi': {'netExport_m3': r1(q['net_export']), 'demand_m3': r1(q['total_demand']), 'electricity_MWh': r1(q['electricity_MWh']), 'kWhPerM3Demand': round(q['kwh_per_m3_demand'], 2),
            'potableSourceShare': {'rain': round(q['rain_share_potable'], 3), 'purifiedGreywater': round(q['reuse_share_potable'], 3), 'desalination': round(q['desal_share_potable'], 3)},
            'rainHarvestShareOfTotalDemand': round(a['rain_to_works'] / q['total_demand'], 3)},
    'coupling': {
        'waterWorksElectricity_MWh': {'firstEnergyModelPlaceholder': 2956.5, 'coupledValue': r1(q['electricity_MWh']), 'dryStressValue': r1(W['S_dry_stress']['kpi']['electricity_MWh'])},
        'energyNetExport_MWh': {'beforeCoupling': 10319.2, 'afterCoupling': r1(er['kpi']['net_export']), 'stressAfterCoupling': r1(es['kpi']['net_export'])},
        'sharedAssets': [P + 'WaterWorks', P + 'BuildingStock', P + 'HarborWaterBody', P + 'FloatingCityPlatforms', P + 'Microgrid'],
        'hullStoredWater_t': {'cisterns': 5000, 'potableReservoir': 3000, 'reclaimedReservoir': 2000, 'thermalTanks': 5000, 'total': 15000},
        'floatingAreaOutsidePlatforms_ha': {'floatingPV': 10.0, 'treatmentWetlands': 0.6},
        'harborReturns_m3_per_yr': {'brine': r1(a['brine']), 'purificationConcentrate': r1(a['awp_conc']), 'polishedOverflow': r1(a['res_overflow']), 'leakage': r1(a['leak'])},
    },
    'variants': [vrow(k) for k in W],
    'unresolved': [
        {'item': 'Mainland demand for about 92,000 m3/yr of reclaimed water and a pipe to deliver it', 'affects': 'the net-positive claim depends on someone using the export', 'status': 'unresolved'},
        {'item': 'Regulatory and public acceptance of potable reuse of purified greywater', 'affects': 'selected design; fallback variant N needs 2.2x the desalination', 'status': 'unresolved'},
        {'item': 'Salt, nutrient and pathogen balances; brine and concentrate dilution in an enclosed port', 'affects': 'harbor water quality', 'status': 'not modeled'},
        {'item': 'Wetland treatment performance, winter dormancy and living biomass stock', 'affects': 'polished-water quality; biomass stock not quantified', 'status': 'not modeled'},
        {'item': 'Hull buoyancy and stability with 15,000 t of stored water', 'affects': 'storage placement', 'status': 'untested'},
        {'item': 'Extreme-rain drainage and multi-year drought', 'affects': 'cistern overflow and desalination sizing', 'status': 'one synthetic year and one dry year tested only'},
        {'item': 'Cost', 'affects': 'economic check', 'status': 'not estimated'},
        {'item': 'Losses and gains to the atmosphere', 'affects': 'graph completeness', 'status': 'schema limitation: no receiving asset twin, held in lossesAndGains'},
        {'item': 'One role per twin', 'affects': 'shared twins (WaterWorks, BuildingStock, HarborWaterBody)', 'status': 'schema limitation: role differs between the energy and water systems; a per-system role property would be the needed extension'},
    ],
}
json.dump(g, open('out/graph.json', 'w'), indent=2); json.dump(ledger, open('out/ledger-water.json', 'w'), indent=2)
print(len(tw), 'twins', len(rels), 'relationships')
