"""Append the materials system to out/graph.json and write out/ledger-materials.json."""
import json
MR = json.load(open('materials_results.json')); S = MR['M_selected']; a = S['annual']; p = S['params']; q = S['kpi']; st = S['stocks']
EN = json.load(open('results.json')); WS = json.load(open('waste_results.json'))['W_selected']
g = json.load(open('out/graph.json')); tw = g['digitalTwinsGraph']['digitalTwins']; rels = g['digitalTwinsGraph']['relationships']; byid = {t['$dtId']: t for t in tw}
P = 'FCE-'; T = 'dtmi:environmental:%sTwin;3'; U = 't/yr'; r1 = lambda x: round(float(x), 1)
led_stock = []; led_flow = []
T0 = 'design year start'; T1 = 'design year end (steady state: replacement in equals take-out)'


def stock(i, key, v, note):
    t = byid[P + i]
    for suffix, when in (('_start', T0), ('_end', T1)):
        t.setdefault('stock', {})[key + suffix] = {'value': r1(v), 'unit': 't'}
        led_stock.append({'twin': P + i, 'stockKey': key + suffix, 'value': r1(v), 'unit': 't', 'referenceTime': when, 'basis': note})


def twin(i, role, name):
    t = {'$dtId': P + i, '$metadata': {'$model': T % role}, 'name': name, 'system': 'Materials'}; tw.append(t); byid[P + i] = t


def flow(src, dst, name, fl, basis='annual steady-state calculation'):
    rid = f'{P}rel-{src}-{dst}-{name}'
    rels.append({'$relationshipId': rid, '$sourceId': P + src, '$targetId': P + dst, '$relationshipName': 'flowsTo', 'name': name, 'system': 'Materials',
                 'flow': {k: {'value': r1(v), 'unit': U} for k, v in fl.items()}})
    led_flow.extend({'relationship': rid, 'source': P + src, 'target': P + dst, 'flowKey': k, 'value': r1(v), 'unit': U, 'timeBasis': 'total over design year', 'basis': basis} for k, v in fl.items())


for i in ('BuildingStock', 'FloatingCityPlatforms'): byid[P + i]['system'] = 'Energy; Water; Waste; Food; Materials'
twin('ReuseAndFabricationWorkshop', 'Process', 'Reuse, repair and fabrication workshop with component store and materials-passport register')
twin('ShellAndMineralWorks', 'Process', 'Shell and mineral aggregate works')
twin('MineralAccretionFrames', 'Input', 'Electro-accretion frames hung under the outposts (5,000 m2 of mesh)')
twin('MainlandMaterialsSuppliers', 'Input', 'Mainland goods and building-material suppliers (off-site)')
for c in ('ReuseAndFabricationWorkshop', 'ShellAndMineralWorks'):
    rels.append({'$relationshipId': f'{P}rel-FloatingCityPlatforms-contains-{c}', '$sourceId': P + 'FloatingCityPlatforms', '$targetId': P + c, '$relationshipName': 'contains'})

stock('FloatingCityPlatforms', 'materialHullConcrete', st['hull'], '2.1 t per m2 of platform, 7.5 m deep hull (assumed)')
stock('BuildingStock', 'materialBuildingFabric', st['buildings'], '0.70 t per m2 GFA, timber-hybrid (about half the 1.36-1.54 t/m2 cited for mineral multi-storey housing)')
stock('PlatformPV', 'materialModulesAndMounting', st['pv'], '65 t/MWp (assumed)')
stock('FloatingPVArray', 'materialModulesAndFloats', st['fpv'], '145 t/MWp including floats (assumed)')
stock('BatteryStorage', 'materialBatteryContainers', st['bess'], '10 t/MWh (assumed)')
stock('OffshoreWindTurbine', 'materialTurbineAndFoundation', st['wind'], '2,500 t (assumed)')
stock('MineralAccretionFrames', 'materialAccretedMineral', st['accreted'], 'mean standing deposit, half a year of growth')
stock('ReuseAndFabricationWorkshop', 'materialComponentInventory', st['workshop'], '60 days of throughput (assumed)')

flow('MainlandMaterialsSuppliers', 'BuildingStock', 'goodsAndMaterialsImport', {'consumerGoodsAndPackaging': a['consumables'], 'durableGoods': a['durables_import'], 'maintenanceMaterials': a['maintenance_import']},
     'consumer goods = non-food municipal waste from the waste model; durables 30 kg/person/yr; maintenance 2 %/yr of the replaceable 40 % of building fabric (assumed)')
flow('MainlandMaterialsSuppliers', 'ReuseAndFabricationWorkshop', 'equipmentReplacement', {'replacementEquipment': a['equipment']}, 'PV over 25 years, batteries over 15 years (assumed)')
flow('BuildingStock', 'ReuseAndFabricationWorkshop', 'takeOut', {'durableGoods': a['durables_out'], 'constructionTakeOut': a['construction_out']})
flow('ReuseAndFabricationWorkshop', 'BuildingStock', 'reuseReturn', {'repairedGoods': a['reuse_durables'], 'reclaimedComponents': a['reuse_construction']}, '40 % of durables and 30 % of construction take-out reused (assumed)')
flow('ReuseAndFabricationWorkshop', 'MainlandRecyclingMarkets', 'secondaryMaterials', {'durables': a['recycle_durables'], 'constructionMaterials': a['recycle_construction'], 'endOfLifeEquipment': a['recycle_equipment']}, '45 %, 55 % and 90 % recycled (assumed)')
flow('ReuseAndFabricationWorkshop', 'MainlandDisposalFacility', 'workshopResidual', {'residual': a['workshop_residual']})
flow('MineralAccretionFrames', 'ShellAndMineralWorks', 'mineralHarvest', {'accretedMineral': a['accretion']}, '20 kg/m2/yr on 5,000 m2 (1 cm/yr assumed; up to 5 cm/yr reported)')
flow('ShellAndMineralWorks', 'BuildingStock', 'aggregateSupply', {'shellAndMineralAggregate': a['aggregate_used']}, 'used in maintenance in place of imported aggregate')
flow('ShellAndMineralWorks', 'MainlandRecyclingMarkets', 'aggregateExport', {'shellAndMineralAggregate': a['aggregate_export']})

L = lambda t, k, v, u, note: {'twin': P + t, 'key': k, 'value': r1(v), 'unit': u, 'note': note}
other = [
    L('BuildingStock', 'goodsLeavingAsMunicipalWaste', a['consumables'], U, 'leaves through the waste system (non-food part of wasteGenerated)'),
    L('MineralAccretionFrames', 'mineralAccretedFromSeawater', a['accretion'], U, 'gain: dissolved minerals deposited from seawater'),
    L('ShellAndMineralWorks', 'processingLoss', a['works_loss'], U, 'dust and wash water, assumed 5 %'),
    L('ShellAndMineralWorks', 'shellsReceived', a['shells'], U, 'recorded as shellCollection in the waste system'),
    L('MainlandRecyclingMarkets', 'municipalRecyclablesFromWasteSystem', WS['annual']['recyclables_out'], U, 'recorded as recyclablesShipment in the waste system'),
    L('MainlandDisposalFacility', 'municipalResidualFromWasteSystem', WS['annual']['disposal'], U, 'recorded as residualShipment in the waste system'),
]
loads = [{'item': k, 'mass_t': r1(v)} for k, v in S['loads'].items()]


def vrow(k):
    r = MR[k]; kk = r['kpi']
    return {'variant': k, 'virginImport_t': r1(kk['virgin_import_t']), 'secondaryExport_t': r1(kk['secondary_export_t']), 'disposal_t': r1(kk['disposal_t']), 'reuse_t': r1(kk['reuse_t']),
            'localGeneration_t': r1(kk['local_generation_t']), 'circularInputRate': round(kk['circular_input_rate'], 3), 'netA_t': r1(kk['net_A_t']), 'netE_t': r1(kk['net_E_t']),
            'electricity_MWh': r1(kk['electricity_MWh']), 'draft_m': round(kk['draft_m'], 2), 'freeboard_m': round(kk['freeboard_m'], 2)}


er = EN['R_selected']; es = EN['R_stress']
ledger = {
    'design': 'Materials system for a 6.3 ha floating city of 12,000 people (not net-positive by mass)', 'idPrefix': P, 'system': 'Materials',
    'goal': {'resource': 'solid materials in tonnes: goods and packaging, durables, building fabric, energy equipment',
             'criterion': {'A_exportExceedsImport': 'secondary materials shipped to mainland markets exceed virgin materials imported',
                           'D_recoveredExceedsDisposed': 'materials recovered (reused on site + shipped as secondary) exceed materials sent to disposal',
                           'E_localGenerationCoversLosses': 'materials generated on site from the sea (accreted mineral, shells, recovered harbor debris) exceed materials lost to disposal',
                           'buoyancy': 'the material stock and loads float with at least 2.0 m freeboard'},
             'result': 'D and buoyancy are met; A and E are not',
             'accountingPeriod': 'one design year at steady state (stocks constant; replacement equals take-out)',
             'boundary': 'the platforms and the accretion frames under the outposts; mainland suppliers, markets and disposal are outside',
             'scope': 'operation phase. Initial construction, embodied carbon, hull maintenance and the outposts own structures are excluded'},
    'assumptions': [
        {'item': 'Building material intensity', 'value': 0.70, 'unit': 't/m2 GFA', 'status': 'evidence-based assumption', 'basis': 'multi-storey mineral housing 1.36-1.54 t/m2 and wood buildings about half (Krause & Hafner 2022)'},
        {'item': 'Hull', 'value': '2.1 t per m2 of platform, 7.5 m deep', 'status': 'assumption', 'basis': 'revised from 2.0 t/m2 and 7.0 m after the first buoyancy check'},
        {'item': 'Consumer goods and packaging', 'value': r1(a['consumables']), 'unit': 't/yr', 'status': 'calculation', 'basis': 'non-food municipal waste from the waste model'},
        {'item': 'Durable goods', 'value': 30, 'unit': 'kg/person/yr', 'status': 'assumption'},
        {'item': 'Building maintenance', 'value': '2 %/yr of the replaceable 40 % of fabric', 'status': 'assumption'},
        {'item': 'Reuse and recycling shares', 'value': 'durables 40 % reuse / 45 % recycle; construction 30 % / 55 %; equipment 90 % recycle', 'status': 'assumption', 'basis': 'relies on design for disassembly and a materials-passport register'},
        {'item': 'Mineral accretion', 'value': '1 kg per kWh; 20 kg/m2/yr', 'status': 'evidence and assumption', 'basis': 'reported 0.4-1.5 kg per kWh and up to 5 cm/yr (Biorock, Wikipedia); 1 cm/yr at 2 t/m3 assumed'},
        {'item': 'Shells', 'value': '60 % of shell-on weight, 60 % captured', 'status': 'assumption'},
        {'item': 'Equipment mass', 'value': 'PV 65 t/MWp, floating PV 145 t/MWp, batteries 10 t/MWh, turbine 2,500 t', 'status': 'assumption'},
        {'item': 'Loads for buoyancy', 'value': 'live load 0.15 t/m2 GFA and 0.20 t/m2 deck; soil 0.64 t/m2 on 9,450 m2; plant 3,000 t; stored water 15,000 t', 'status': 'assumption'},
    ],
    'stocks': led_stock, 'flows': led_flow, 'otherQuantities': other,
    'buoyancy': {'method': 'Archimedes on a box hull of 63,000 m2 in seawater at 1.025 t/m3; no stability, trim or wave analysis', 'loads': loads,
                 'displacement_t': r1(q['displacement_t']), 'draft_m': round(q['draft_m'], 2), 'hullDepth_m': p['hull_depth_m'], 'freeboard_m': round(q['freeboard_m'], 2), 'minimumFreeboard_m': p['min_freeboard_m']},
    'electricity_MWh_per_yr': {k: r1(v) for k, v in S['electricity'].items()},
    'kpi': {'virginImport_t': r1(q['virgin_import_t']), 'secondaryExport_t': r1(q['secondary_export_t']), 'reusedOnSite_t': r1(q['reuse_t']), 'disposal_t': r1(q['disposal_t']),
            'localGeneration_t': r1(q['local_generation_t']), 'recovered_t': r1(q['recovered_t']), 'circularInputRate': round(q['circular_input_rate'], 3),
            'netA_t': r1(q['net_A_t']), 'netE_t': r1(q['net_E_t']), 'materialStock_t': r1(q['stock_total_t']), 'electricity_MWh': r1(q['electricity_MWh']),
            'whatReadingEWouldTake': {'accretionMesh_m2': round(q['accretion_m2_for_E']), 'accretionElectricity_MWh': r1(q['accretion_MWh_for_E'])}},
    'coupling': {
        'energy': {'materialsElectricity_MWh': r1(er['annual']['mat_e']), 'energyNetExport_MWh': {'beforeMaterials': 11958.7, 'afterMaterials': r1(er['kpi']['net_export']), 'stressAfterMaterials': r1(es['kpi']['net_export'])}},
        'waste': {'shellsDivertedFromDigester_t': r1(a['shells']), 'municipalRecyclables_t': r1(WS['annual']['recyclables_out']), 'municipalDisposal_t': r1(WS['annual']['disposal'])},
        'food': 'shells come from shellfish eaten in the city; the food balance is unchanged',
        'water': 'stored water (15,000 t) is a buoyancy load; no change to the water balance',
        'sharedAssets': [P + 'BuildingStock', P + 'FloatingCityPlatforms', P + 'MainlandRecyclingMarkets', P + 'MainlandDisposalFacility', P + 'Microgrid'],
    },
    'variants': [vrow(k) for k in MR],
    'unresolved': [
        {'item': 'Stability, trim, wave response and structural design of the hull', 'affects': 'buoyancy result is first-order only', 'status': 'untested'},
        {'item': 'Hull mass per m2', 'affects': 'draft; the first assumption left 1.98 m freeboard', 'status': 'unresolved: needs naval-architecture input'},
        {'item': 'Accretion rate, strength and usability of accreted mineral as aggregate at this site', 'affects': 'local generation', 'status': 'unresolved'},
        {'item': 'Carbon balance of mineral accretion and of the material stock', 'affects': 'climate claim; limestone deposition is reported to release CO2', 'status': 'not assessed'},
        {'item': 'Consumer goods demand', 'affects': '80 % of virgin imports', 'status': 'taken as given from the waste model; no reduction measures modeled'},
        {'item': 'Initial construction materials and end-of-life of the platforms', 'affects': 'life-cycle material balance', 'status': 'excluded'},
        {'item': 'Reuse shares', 'affects': 'reading D margin', 'status': 'assumed; depend on design for disassembly being built in from the start'},
        {'item': 'Cost', 'affects': 'economic check', 'status': 'not estimated'},
        {'item': 'Material stocks on shared twins', 'affects': 'graph interpretation', 'status': 'schema limitation: stock map has no category field, so material stocks use keys starting with material'},
    ],
}
json.dump(g, open('out/graph.json', 'w'), indent=2); json.dump(ledger, open('out/ledger-materials.json', 'w'), indent=2)
print(len(tw), 'twins', len(rels), 'relationships')
