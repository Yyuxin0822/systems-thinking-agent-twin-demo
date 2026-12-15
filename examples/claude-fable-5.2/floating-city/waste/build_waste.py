"""Append the waste system to out/graph.json and write out/ledger-waste.json."""
import json
W = json.load(open('waste_results.json')); S = W['W_selected']; a = S['annual']; p = S['params']; q = S['kpi']
EN = json.load(open('results.json')); WA = json.load(open('water_results.json'))
g = json.load(open('out/graph.json')); tw = g['digitalTwinsGraph']['digitalTwins']; rels = g['digitalTwinsGraph']['relationships']
P = 'FCE-'; T = 'dtmi:environmental:%sTwin;3'; U = 't/yr'; r1 = lambda x: round(float(x), 1)
led_stock = []; led_flow = []
T0 = 'design year day 0 (1 Jan 00:00), after one warm-up year'; T1 = 'design year day 365 (31 Dec 24:00)'; SIM = 'daily simulation, synthetic design year'


def twin(i, role, name, stock=None):
    t = {'$dtId': P + i, '$metadata': {'$model': T % role}, 'name': name, 'system': 'Waste'}
    if stock:
        t['stock'] = {k: {'value': r1(v), 'unit': u} for k, (v, u, when) in stock.items()}
        led_stock.extend({'twin': P + i, 'stockKey': k, 'value': r1(v), 'unit': u, 'referenceTime': when, 'basis': SIM} for k, (v, u, when) in stock.items())
    tw.append(t)


def flow(src, dst, name, fl, basis=SIM):
    rid = f'{P}rel-{src}-{dst}-{name}'
    rels.append({'$relationshipId': rid, '$sourceId': P + src, '$targetId': P + dst, '$relationshipName': 'flowsTo', 'name': name, 'system': 'Waste',
                 'flow': {k: {'value': r1(v), 'unit': u} for k, (v, u) in fl.items()}})
    led_flow.extend({'relationship': rid, 'source': P + src, 'target': P + dst, 'flowKey': k, 'value': r1(v), 'unit': u,
                     'timeBasis': 'total over design year (365 days)', 'basis': basis} for k, (v, u) in fl.items())


def addkey(name, key, v, basis):   # one relationship per physical stream: add the mass key to the stream the water system already holds
    r = next(x for x in rels if x.get('name') == name); r['flow'][key] = {'value': r1(v), 'unit': U}; r['system'] = 'Water; Waste'
    led_flow.append({'relationship': r['$relationshipId'], 'source': r['$sourceId'], 'target': r['$targetId'], 'flowKey': key, 'value': r1(v), 'unit': U, 'timeBasis': 'total over design year (365 days)', 'basis': basis})


def contains(src, dst):
    rels.append({'$relationshipId': f'{P}rel-{src}-contains-{dst}', '$sourceId': P + src, '$targetId': P + dst, '$relationshipName': 'contains'})


for t in tw:
    if t['$dtId'] in (P + 'BuildingStock', P + 'FloatingCityPlatforms'): t['system'] = 'Energy; Water; Waste'
    if t['$dtId'] in (P + 'PlatformGreenspace', P + 'WastewaterResourceRecoveryPlant'): t['system'] = 'Water; Waste'

twin('ResourceRecoveryCentre', 'Process', 'Resource recovery centre: collection dock, sorting, digestion, CHP and composting')
twin('MaterialsRecoveryFacility', 'Process', 'Materials recovery facility with residual sorting line (20 t/day)', {
    'baledRecyclables_start': (a['bales0'], 't', T0), 'baledRecyclables_end': (a['bales1'], 't', T1)})
twin('AnaerobicDigester', 'Process', 'Anaerobic co-digester (1,000 m3, 25-day retention)', {
    'digesterContents_start': (a['dig0'], 't', T0), 'digesterContents_end': (a['dig1'], 't', T1)})
twin('BiogasCHPUnit', 'Process', 'Biogas holder (1,500 m3) and CHP unit (158 kW electric)', {
    'storedBiogas_start': (a['hold0'], 'm3', T0), 'storedBiogas_end': (a['hold1'], 'm3', T1)})
twin('DigestateCompostingHall', 'Process', 'Digestate dewatering and composting hall (60-day maturation)', {
    'maturingCompost_start': (a['comp0'], 't', T0), 'maturingCompost_end': (a['comp1'], 't', T1)})
twin('HarborDebrisCollectors', 'Input', 'Harbor debris skimmers and sea-bins around the platforms')
twin('MainlandOrganicsDepot', 'Input', 'Mainland port and fish-market organic waste depot (off-site)')
twin('MainlandRecyclingMarkets', 'Output', 'Mainland recycling and compost markets (off-site)')
twin('MainlandDisposalFacility', 'Output', 'Mainland waste incinerator and landfill (off-site)')
contains('FloatingCityPlatforms', 'ResourceRecoveryCentre')
for c in ['MaterialsRecoveryFacility', 'AnaerobicDigester', 'BiogasCHPUnit', 'DigestateCompostingHall']: contains('ResourceRecoveryCentre', c)

flow('BuildingStock', 'AnaerobicDigester', 'foodWasteCollection', {'foodWaste': (a['food_cap'], U)}, '27 % of waste, 90 % captured (assumed capture)')
flow('BuildingStock', 'ShellAndMineralWorks', 'shellCollection', {'shells': (a['shells'], U)}, 'from the coupled materials model: 60 % of shells from shellfish eaten in the city (assumed)')
flow('BuildingStock', 'MaterialsRecoveryFacility', 'dryWasteCollection', {'sourceSeparatedRecyclables': (a['rec_cap'], U), 'mixedResidualWaste': (a['mixed'], U)}, 'recyclables 40 % of waste, 85 % captured; remainder mixed (assumed)')
flow('HarborDebrisCollectors', 'MaterialsRecoveryFacility', 'debrisLanding', {'marineDebris': (a['marine'], U)}, 'assumed 100 t/yr; no local data')
flow('MaterialsRecoveryFacility', 'MainlandRecyclingMarkets', 'recyclablesShipment', {'baledRecyclables': (a['recyclables_out'], U)}, SIM + '; weekly shipments')
flow('MaterialsRecoveryFacility', 'AnaerobicDigester', 'organicFines', {'organicFines': (a['fines'], U)}, '20 % of mixed residual (assumed)')
flow('MaterialsRecoveryFacility', 'MainlandDisposalFacility', 'residualShipment', {'residualWaste': (a['disposal'], U)})
flow('MainlandOrganicsDepot', 'AnaerobicDigester', 'organicsIntake', {'externalOrganicWaste': (a['ext_org'], U)}, 'design choice: 2,600 t/yr, sized to exceed stress-year disposal')
addkey('sludgeWater', 'thickenedSludge', a['sludge'], 'mass of the sludge stream; 4.4 % solids assumed; volume key waterInSludge is held by the water ledger')
flow('FloatingGreenhouses', 'AnaerobicDigester', 'cropResidues', {'cropResidues': (a['gh_res'], U)}, 'from the coupled food model: 20 % of greenhouse yield (assumed)')
flow('FoodHub', 'AnaerobicDigester', 'spoiledProduce', {'spoiledProduce': (a['hub_spoil'], U)}, 'from the coupled food model: 3 % of local vegetables (assumed)')
flow('AnaerobicDigester', 'BiogasCHPUnit', 'biogasSupply', {'biogas': (a['gas_t'], U), 'biogasVolume': (a['gas_m3'], 'm3/yr'), 'biogasEnergy': (a['gas_m3'] * p['kwh_m3'] / 1000, 'MWh_fuel/yr')}, 'yield per tonne volatile solids; 1.2 kg/m3 and 6.18 kWh/m3 at 62 % methane')
flow('AnaerobicDigester', 'DigestateCompostingHall', 'digestate', {'digestate': (a['digestate'], U)})
flow('BiogasCHPUnit', 'AnaerobicDigester', 'digesterHeating', {'heat': (a['dig_heat'], 'MWh_th/yr')}, '35 kWh_th per tonne of feed (heating 15 to 38 C plus 30 % losses)')
flow('PlatformGreenspace', 'DigestateCompostingHall', 'gardenWaste', {'gardenWaste': (a['garden'], U)}, 'assumed 1.5 kg/m2/yr')
addkey('centrateReturn', 'centrateMass', a['centrate'], 'mass of the dewatering liquor; volume key centrate is held by the water ledger')
flow('DigestateCompostingHall', 'PlatformGreenspace', 'compostUse', {'compost': (a['compost_local'], U)}, 'assumed 5 kg/m2/yr on 9,450 m2')
flow('DigestateCompostingHall', 'MainlandRecyclingMarkets', 'compostShipment', {'compost': (a['compost_export'], U)})

L = lambda t, k, v, u, note: {'twin': P + t, 'key': k, 'value': r1(v), 'unit': u, 'note': note}
other = [
    L('BuildingStock', 'wasteGenerated', a['generated'], U, 'gain: 1.17 kg/person/day'),
    L('DigestateCompostingHall', 'compostingMassLoss', a['compost_loss'], U, 'loss to atmosphere: water vapour and CO2, assumed 40 % of input'),
    L('BiogasCHPUnit', 'biogasBurned', a['burn_m3'], 'm3/yr', 'leaves as exhaust gas'),
    L('BiogasCHPUnit', 'biogasFlared', a['flare_m3'], 'm3/yr', 'holder full'),
    L('BiogasCHPUnit', 'fuelEnergyBurned', a['chp_fuel'], 'MWh_fuel/yr', 'biogas energy converted'),
    L('BiogasCHPUnit', 'electricityGenerated', a['chp_e'], 'MWh/yr', '35 % of fuel; recorded as chpSupply in the energy system'),
    L('BiogasCHPUnit', 'heatRecovered', a['chp_h'], 'MWh_th/yr', '50 % of fuel'),
    L('BiogasCHPUnit', 'heatAvailableForDistrictTank', a['heat_export'], 'MWh_th/yr', 'heat recovered minus digester heating; energy ledger records what the tank accepted'),
    L('BiogasCHPUnit', 'conversionLoss', a['chp_loss'], 'MWh_fuel/yr', '15 % of fuel'),
]


def vrow(k):
    r = W[k]; x = r['annual']; kk = r['kpi']
    return {'variant': k, 'generated_t': r1(x['generated']), 'disposal_t': r1(x['disposal']), 'recyclables_t': r1(x['recyclables_out']), 'compost_t': r1(x['compost_export'] + x['compost_local']),
            'externalIntake_t': r1(kk['external_intake_t']), 'netDisposalBurdenRemoved_t': r1(kk['net_disposal_burden_removed_t']), 'strictNet_t': r1(kk['strict_net_t']),
            'diversionOfCityWaste': round(kk['diversion_of_city_waste'], 3), 'chpElectricity_MWh': r1(x['chp_e']), 'centreElectricity_MWh': r1(kk['electricity_MWh']), 'biogasFlared_m3': r1(x['flare_m3'])}


er = EN['R_selected']; es = EN['R_stress']; ws = WA['S_selected']
ledger = {
    'design': 'Net-positive waste system for a 6.3 ha floating city of 12,000 people', 'idPrefix': P, 'system': 'Waste',
    'goal': {'resource': 'municipal solid waste and sewage sludge, in wet tonnes',
             'criterion': {'A_resourcePositive': 'tonnes recovered for use (recyclables + compost) exceed tonnes sent to disposal',
                           'B_netDisposalBurden': 'tonnes of outside waste taken in and recovered (mainland organics + harbor debris) exceed tonnes the city sends to mainland disposal, in a typical and a stress year',
                           'C_strict': 'as B but counting only harbor debris, because Korean food waste is already recycled rather than landfilled',
                           'D_energy': 'biogas CHP electricity exceeds the electricity used by collection and treatment'},
             'note': 'the brief does not define net-positive for waste; A, B and D are met, C is not',
             'accountingPeriod': 'one design year, 365 daily steps after a warm-up year',
             'boundary': 'the platforms. Mainland depot, markets and disposal facility are outside; harbor debris is collected from outside.',
             'scope': 'municipal waste and sewage sludge; bulky, construction and hazardous waste, and nutrient and contaminant loads, are excluded'},
    'assumptions': [
        {'item': 'Waste generation', 'value': 1.17, 'unit': 'kg/person/day', 'status': 'evidence', 'basis': 'Korean average for 2023, National Institute of Environmental Research (Korea Herald, 2026); Busan is reported below the national average'},
        {'item': 'Food waste share', 'value': 0.27, 'status': 'evidence', 'basis': 'about 27 % of municipal waste (Korean Ministry of Environment figure via Wikipedia)'},
        {'item': 'Recyclables share and capture rates', 'value': 'recyclables 40 %; capture 90 % food, 85 % recyclables; sorting recovers 88 %', 'status': 'assumption', 'basis': 'context: Korea recycles about 59 % of household waste'},
        {'item': 'Residual sorting', 'value': '20 % to digester as organic fines, 10 % as recyclables', 'status': 'assumption'},
        {'item': 'Food waste biogas yield', 'value': '642 m3 per tonne volatile solids x 0.85, 62 % methane', 'status': 'evidence', 'basis': 'Banks et al., source-segregated food waste digester; 0.85 derating assumed'},
        {'item': 'Sludge and fines biogas yield', 'value': '405 and 300 m3 per tonne volatile solids', 'status': 'assumption'},
        {'item': 'CHP efficiency', 'value': '35 % electric, 50 % heat', 'status': 'evidence', 'basis': 'supplier figures (ENER-G leaflet)'},
        {'item': 'Collection electricity', 'value': 10, 'unit': 'kWh/t', 'status': 'assumption', 'basis': 'electric carts; pneumatic variant assumed 80 kWh/t. A life-cycle study found pneumatic collection needs about 5x the energy of door-to-door'},
        {'item': 'Treatment electricity', 'value': 'sorting 30, digestion and dewatering 20, composting 15 kWh/t', 'status': 'assumption'},
        {'item': 'Harbor debris', 'value': 100, 'unit': 't/yr', 'status': 'assumption', 'basis': 'no local data found'},
        {'item': 'Solids contents', 'value': 'food 24 %, fines 40 %, sludge 4.4 %, dewatered cake 25 %', 'status': 'assumption'},
        {'item': 'Mass mapping', 'value': '1 m3 of sludge or centrate = 1 t', 'status': 'assumption'},
    ],
    'capacities': [
        {'twin': P + 'AnaerobicDigester', 'capacity': 1000, 'unit': 'm3', 'basis': f"contents about {a['dig1']:.0f} t at 25-day retention"},
        {'twin': P + 'BiogasCHPUnit', 'capacity': 0.45, 'unit': 'MW fuel input', 'electric': 158, 'electricUnit': 'kW', 'holder': 1500, 'holderUnit': 'm3'},
        {'twin': P + 'MaterialsRecoveryFacility', 'capacity': 20, 'unit': 't/day'}, {'twin': P + 'DigestateCompostingHall', 'capacity': 10, 'unit': 't/day cake'},
    ],
    'stocks': led_stock, 'flows': led_flow, 'otherQuantities': other,
    'electricityByStep_MWh_per_yr': {'collection': r1(a['e_collect']), 'sorting': r1(a['e_mrf']), 'digestionAndDewatering': r1(a['e_dig']), 'composting': r1(a['e_compost'])},
    'kpi': {'generated_t': r1(a['generated']), 'recovered_t': r1(q['recovered_t']), 'disposal_t': r1(q['disposal_t']), 'externalIntake_t': r1(q['external_intake_t']),
            'netDisposalBurdenRemoved_t': r1(q['net_disposal_burden_removed_t']), 'strictNet_t': r1(q['strict_net_t']), 'diversionOfCityWaste': round(q['diversion_of_city_waste'], 3),
            'centreElectricity_MWh': r1(q['electricity_MWh']), 'chpElectricity_MWh': r1(a['chp_e']), 'chpMinusCentre_MWh': r1(q['chp_minus_centre_MWh'])},
    'coupling': {
        'energy': {'chpElectricityToMicrogrid_MWh': r1(er['annual']['chp_e']), 'chpHeatAcceptedByTank_MWh_th': r1(er['annual']['chp_heat']), 'chpHeatNotAccepted_MWh_th': r1(er['annual']['chp_heat_dump']),
                   'resourceCentreElectricity_MWh': r1(er['annual']['waste']), 'energyNetExport_MWh': {'beforeWaste': 11844.8, 'afterWasteOnly': 12921.6, 'withAllFourSystems': r1(er['kpi']['net_export']), 'stressWithAllFourSystems': r1(es['kpi']['net_export'])},
                   'note': 'about 60 % of the biogas comes from imported mainland organics, so that share of CHP output is imported energy in feedstock form'},
        'water': {'sludgeToDigester_m3': r1(ws['annual']['biosolids_water']), 'centrateReturned_m3': r1(ws['annual']['centrate']),
                  'waterNetExport_m3': {'beforeWaste': 84434.7, 'afterWaste': r1(ws['kpi']['net_export'])}, 'waterElectricity_MWh': {'beforeWaste': 1483.1, 'afterWaste': r1(ws['kpi']['electricity_MWh'])}},
        'sharedAssets': [P + 'BuildingStock', P + 'WastewaterResourceRecoveryPlant', P + 'PlatformGreenspace', P + 'Microgrid', P + 'HotWaterStorageTank', P + 'FloatingCityPlatforms'],
    },
    'variants': [vrow(k) for k in W],
    'unresolved': [
        {'item': 'Whether mainland organics intake displaces disposal', 'affects': 'criterion B; food waste landfilling is banned in Korea and most is already recycled', 'status': 'unresolved: criterion C fails without it'},
        {'item': 'Harbor debris quantity', 'affects': 'criteria B and C', 'status': 'unresolved: 100 t/yr is a placeholder'},
        {'item': 'Compost quality and legal use when sewage sludge is co-digested', 'affects': '1,560 t/yr compost export; separate digesters may be required', 'status': 'unresolved'},
        {'item': 'Nutrient (N, P) and contaminant balances; ammonia load of centrate on the wastewater plant', 'affects': 'water treatment sizing', 'status': 'not modeled'},
        {'item': 'Greenspace mass balance', 'affects': 'compost in, garden waste out', 'status': 'not balanced: plant growth and soil stock not modeled; living biomass stock not quantified'},
        {'item': 'Odour, gas safety and space for a digester and gas holder on a dense platform', 'affects': 'siting; a floating outpost may be needed', 'status': 'untested'},
        {'item': 'Barge or truck logistics for about 16 t/day in and out', 'affects': 'mobility and energy systems', 'status': 'not modeled'},
        {'item': 'Cost and market prices for recyclables and compost', 'affects': 'economic check', 'status': 'not estimated'},
        {'item': 'Bulky, construction, hazardous and e-waste', 'affects': 'scope', 'status': 'excluded'},
        {'item': 'Exhaust and atmospheric losses', 'affects': 'graph completeness', 'status': 'schema limitation: no receiving asset twin, held in otherQuantities'},
    ],
}
json.dump(g, open('out/graph.json', 'w'), indent=2); json.dump(ledger, open('out/ledger-waste.json', 'w'), indent=2)
print(len(tw), 'twins', len(rels), 'relationships')
