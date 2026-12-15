"""Append the food system to out/graph.json and write out/ledger-food.json."""
import json
FR = json.load(open('food_results.json')); S = FR['F_selected']; a = S['annual']; p = S['params']; q = S['kpi']
EN = json.load(open('results.json')); WA = json.load(open('water_results.json')); WS = json.load(open('waste_results.json'))
g = json.load(open('out/graph.json')); tw = g['digitalTwinsGraph']['digitalTwins']; rels = g['digitalTwinsGraph']['relationships']
P = 'FCE-'; T = 'dtmi:environmental:%sTwin;3'; U = 't/yr'; r1 = lambda x: round(float(x), 1)
led_stock = []; led_flow = []
T0 = 'design year day 0 (1 Jan 00:00), after one warm-up year'; T1 = 'design year day 365 (31 Dec 24:00)'; SIM = 'daily simulation, synthetic design year'
K = p['kcal']; PR = p['prot']


def twin(i, role, name, stock=None):
    t = {'$dtId': P + i, '$metadata': {'$model': T % role}, 'name': name, 'system': 'Food'}
    if stock:
        t['stock'] = {k: {'value': r1(v), 'unit': 't'} for k, (v, when) in stock.items()}
        led_stock.extend({'twin': P + i, 'stockKey': k, 'value': r1(v), 'unit': 't', 'referenceTime': when, 'basis': SIM} for k, (v, when) in stock.items())
    tw.append(t)


def flow(src, dst, name, fl, basis=SIM):
    rid = f'{P}rel-{src}-{dst}-{name}'
    rels.append({'$relationshipId': rid, '$sourceId': P + src, '$targetId': P + dst, '$relationshipName': 'flowsTo', 'name': name, 'system': 'Food',
                 'flow': {k: {'value': r1(v), 'unit': u} for k, (v, u) in fl.items()}})
    led_flow.extend({'relationship': rid, 'source': P + src, 'target': P + dst, 'flowKey': k, 'value': r1(v), 'unit': u,
                     'timeBasis': 'total over design year (365 days)', 'basis': basis} for k, (v, u) in fl.items())


def nut(d):   # add food energy and protein keys from category masses
    out = {k: (v, U) for k, v in d.items()}
    out['foodEnergy'] = (sum(v * K[k] for k, v in d.items() if k in K) / 1000, 'Gcal/yr'); out['protein'] = (sum(v * PR[k] for k, v in d.items() if k in PR), 't_protein/yr')
    return out


for t in tw:
    if t['$dtId'] in (P + 'BuildingStock', P + 'FloatingCityPlatforms'): t['system'] = 'Energy; Water; Waste; Food'
    if t['$dtId'] == P + 'PlatformGreenspace': t['system'] = 'Water; Waste; Food'
    if t['$dtId'] == P + 'AnaerobicDigester': t['system'] = 'Waste; Food'

twin('FloatingGreenhouses', 'Input', 'Floating hydroponic greenhouse outposts (2 ha, beside the platforms)')
twin('OceanFarmLonglines', 'Input', 'Mussel and kelp longline farm (20 ha of sea, beside the platforms)', {
    'standingMussels_start': (a['mus0'], T0), 'standingMussels_end': (a['mus1'], T1), 'standingKelp_start': (a['kelp0'], T0), 'standingKelp_end': (a['kelp1'], T1)})
twin('FoodHub', 'Process', 'Food hub: market hall, cold and dry stores, processing kitchens, workboat dock', {
    **{f'{n}Inventory_start': (a[f'inv0_{c}'], T0) for c, n in (('veg', 'vegetable'), ('seaweed', 'seaweed'), ('shellfish', 'shellfish'))},
    **{f'{n}Inventory_end': (a[f'inv1_{c}'], T1) for c, n in (('veg', 'vegetable'), ('seaweed', 'seaweed'), ('shellfish', 'shellfish'))}})
twin('MainlandFoodNetwork', 'Input', 'Mainland food supply chain and markets (off-site)')
tw_ids = {t['$dtId'] for t in tw}
rels.append({'$relationshipId': f'{P}rel-FloatingCityPlatforms-contains-FoodHub', '$sourceId': P + 'FloatingCityPlatforms', '$targetId': P + 'FoodHub', '$relationshipName': 'contains'})

veg_local = a['gh_market'] + a['beds']
flow('FloatingGreenhouses', 'FoodHub', 'greenhouseHarvest', nut({'veg': a['gh_market']}), '35 kg/m2/yr on 16,000 m2 growing area, 20 % residue (assumed)')
flow('PlatformGreenspace', 'FoodHub', 'gardenHarvest', nut({'veg': a['beds']}), '3 kg/m2/yr on 4,000 m2 of beds (assumed)')
flow('OceanFarmLonglines', 'FoodHub', 'oceanHarvest', nut({'shellfish': a['mussel_harvest'], 'seaweed': a['kelp_harvest']}), '40 t/ha mussels (shell-on), 50 t/ha kelp (fresh), 10 ha each (assumed)')
imp = {'veg': a['imp_veg'], 'seaweed': a['imp_seaweed'], 'shellfish': a['imp_shellfish']}
fl = nut(imp); fl['otherFood'] = (a['other_import'], U); fl['foodEnergy'] = (q['kcal_import_Gcal'], 'Gcal/yr'); fl['protein'] = (q['protein_import_t'], 't_protein/yr')
flow('MainlandFoodNetwork', 'FoodHub', 'foodImport', fl, SIM + '; all grains, meat, dairy, fruit and other food, plus category shortfalls')
flow('FoodHub', 'MainlandFoodNetwork', 'foodExport', nut({'veg': a['exp_veg'], 'seaweed': a['exp_seaweed'], 'shellfish': a['exp_shellfish']}), SIM + '; surplus above storage')
fl = nut({'veg': a['dem_veg'], 'seaweed': a['dem_seaweed'], 'shellfish': a['dem_shellfish']}); fl['otherFood'] = (a['other_import'], U)
fl['foodEnergy'] = (q['kcal_total_Gcal'], 'Gcal/yr'); fl['protein'] = (q['protein_total_t'], 't_protein/yr')
flow('FoodHub', 'BuildingStock', 'foodSupply', fl, 'demand: 1.28 kg eaten + 0.316 kg food waste per person per day')

L = lambda t, k, v, u, note: {'twin': P + t, 'key': k, 'value': r1(v), 'unit': u, 'note': note}
other = [
    L('FloatingGreenhouses', 'grossYield', a['gh_gross'], U, 'gain: plant growth'),
    L('FloatingGreenhouses', 'irrigationWaterUse', S['water']['greenhouse_use_m3'], 'm3/yr', '20 L/kg (assumed); supplied from the greenhouses own roof rain'),
    L('FloatingGreenhouses', 'roofRainAvailable', S['water']['greenhouse_roof_rain_m3'], 'm3/yr', '1,519.1 mm on 2 ha at 0.9 runoff'),
    L('OceanFarmLonglines', 'musselGrowth', a['mussel_growth'], U, 'gain: living biomass growth'),
    L('OceanFarmLonglines', 'kelpGrowth', a['kelp_growth'], U, 'gain: living biomass growth'),
    L('BuildingStock', 'foodEaten', a['eaten'], U, 'loss from the food system: ingested'),
    L('BuildingStock', 'foodWasteGenerated', a['food_waste'], U, 'leaves as food waste; same stream as 27 % of wasteGenerated in the waste ledger'),
]


def vrow(k):
    r = FR[k]; kk = r['kpi']
    return {'variant': k, 'caloriesProducedShare': round(kk['kcal_share'], 3), 'proteinProducedShare': round(kk['protein_share'], 3), 'massProducedShare': round(kk['mass_share'], 3),
            'netExport_t': {c: r1(v) for c, v in kk['net'].items()}, 'massImport_t': r1(kk['mass_import_t']), 'massExport_t': r1(kk['mass_export_t']),
            'calorieImport_Gcal': r1(kk['kcal_import_Gcal']), 'calorieExport_Gcal': r1(kk['kcal_export_Gcal']), 'electricity_MWh': r1(kk['electricity_MWh']), 'heat_MWh_th': r1(kk['heat_MWh_th'])}


er = EN['R_selected']; es = EN['R_stress']
ledger = {
    'design': 'Food system for a 6.3 ha floating city of 12,000 people (net-positive in seaweed and shellfish only)', 'idPrefix': P, 'system': 'Food',
    'goal': {'resource': 'food as purchased: tonnes, food energy (Gcal) and protein (t)',
             'criterion': 'food exported to the mainland exceeds food imported, tested by food energy, protein, mass and by category',
             'result': 'not met by energy, protein or mass; met for seaweed and shellfish',
             'accountingPeriod': 'one design year, 365 daily steps after a warm-up year',
             'boundary': 'the platforms plus 2 ha of floating greenhouses and a 20 ha longline farm beside them; the mainland food network is outside',
             'scope': 'food mass, energy and protein; micronutrients, feed, seed and spat, fertiliser nutrients and packaging are excluded'},
    'boundaryStatus': {P + 'FloatingGreenhouses': 'outside the 6.3 ha, inside the accounting boundary', P + 'OceanFarmLonglines': 'outside the 6.3 ha, inside the accounting boundary',
                       P + 'MainlandFoodNetwork': 'outside the boundary (role Input; also receives exports)'},
    'assumptions': [
        {'item': 'Energy intake', 'value': 1859, 'unit': 'kcal/person/day', 'status': 'evidence', 'basis': '2021 Korea National Health and Nutrition Examination Survey (Asia Economy, 2022)'},
        {'item': 'Protein', 'value': '16 % of energy intake', 'status': 'evidence', 'basis': 'same survey: 15.5-16.4 % of energy'},
        {'item': 'Food eaten', 'value': 1.28, 'unit': 'kg/person/day', 'status': 'assumption', 'basis': 'built from cited grain 266 g and meat 124 g plus assumed vegetables, seafood, fruit, dairy and other'},
        {'item': 'Food waste', 'value': 0.316, 'unit': 'kg/person/day', 'status': 'calculation', 'basis': 'from the waste model (27 % of 1.17 kg); assumed to carry half the energy density of eaten food'},
        {'item': 'Category demand as purchased', 'value': 'vegetables 360 g, seaweed 25 g fresh, shellfish 55 g shell-on per person per day', 'status': 'assumption'},
        {'item': 'Greenhouse yield', 'value': 35, 'unit': 'kg/m2/yr', 'status': 'assumption', 'basis': 'below the 60-105 kg/m2/yr per layer reported for lettuce in vertical farms (Pennisi et al. 2025)'},
        {'item': 'Mussel and kelp yields', 'value': '40 t/ha shell-on; 50 t/ha fresh', 'status': 'assumption', 'basis': 'no per-hectare figure found; mussel meat yield 25 % assumed (reported 20-30 % steamed)'},
        {'item': 'Food composition as purchased', 'value': 'vegetables 250 kcal/kg, 1.2 % protein; kelp 430 kcal/kg, 1.7 %; mussel meat 860 kcal/kg, 11.9 %', 'status': 'assumption', 'basis': 'approximate food-composition values'},
        {'item': 'Harvest calendar and storage', 'value': 'mussels Oct-Mar, kelp Apr-Jun; storage 3 days vegetables, 60 days shellfish (frozen), 180 days seaweed (dried, counted as fresh weight)', 'status': 'assumption'},
        {'item': 'Greenhouse energy and water', 'value': '20 kWh/m2/yr electricity, 50 kWh_th/m2/yr heat, 20 L/kg water', 'status': 'assumption'},
        {'item': 'Vertical farm alternative', 'value': '10 kWh/kg, 80 kg/m2/yr per layer', 'status': 'evidence', 'basis': 'reported 0.08-0.13 kg/kWh and 60-105 kg/m2/yr (Pennisi et al. 2025); a life-cycle review reports a median of 18 kWh/kg'},
    ],
    'capacities': [
        {'twin': P + 'FloatingGreenhouses', 'capacity': 2.0, 'unit': 'ha footprint', 'growingArea': 16000, 'growingAreaUnit': 'm2'},
        {'twin': P + 'OceanFarmLonglines', 'capacity': 20.0, 'unit': 'ha', 'basis': '10 ha mussels, 10 ha kelp'},
        {'twin': P + 'FoodHub', 'capacity': 'vegetables 3 days, shellfish 60 days, seaweed 180 days of city demand', 'unit': 'storage'},
    ],
    'stocks': led_stock, 'flows': led_flow, 'otherQuantities': other,
    'kpi': {'foodPurchased_t': r1(q['purchased_t']), 'foodEnergyPurchased_Gcal': r1(q['kcal_total_Gcal']), 'proteinPurchased_t': r1(q['protein_total_t']),
            'producedShare': {'foodEnergy': round(q['kcal_share'], 3), 'protein': round(q['protein_share'], 3), 'mass': round(q['mass_share'], 3)},
            'import': {'mass_t': r1(q['mass_import_t']), 'foodEnergy_Gcal': r1(q['kcal_import_Gcal']), 'protein_t': r1(q['protein_import_t'])},
            'export': {'mass_t': r1(q['mass_export_t']), 'foodEnergy_Gcal': r1(q['kcal_export_Gcal']), 'protein_t': r1(q['protein_export_t'])},
            'categoryNetExport_t': {c: r1(v) for c, v in q['net'].items()},
            'whatNetPositiveWouldTake': {'musselFarm_ha_forProtein': round(q['mussel_ha_for_protein_net_positive']), 'greenhouse_ha_forVegetableSelfSupply': round(q['greenhouse_ha_for_vegetable_self_supply'], 1),
                                         'verticalFarmForAllVegetables_MWh': r1(q['vertical_farm_all_vegetables_MWh']), 'verticalFarmGrowingArea_m2': round(q['vertical_farm_growing_area_m2'])},
            'electricity_MWh': r1(q['electricity_MWh']), 'heat_MWh_th': r1(q['heat_MWh_th'])},
    'coupling': {
        'energy': {'greenhouseElectricity_MWh': r1(er['annual']['gh_e']), 'foodHubElectricity_MWh': r1(er['annual']['hub_e']), 'greenhouseHeatDemand_MWh_th': r1(er['demand']['gh_heat']),
                   'energyNetExport_MWh': {'beforeFood': 12921.6, 'afterFood': r1(er['kpi']['net_export']), 'stressAfterFood': r1(es['kpi']['net_export'])},
                   'verticalFarmAlternative': 'growing all vegetables under lights would use more electricity than the whole energy surplus'},
        'waste': {'cropResiduesToDigester_t': r1(WS['W_selected']['annual']['gh_res']), 'spoiledProduceToDigester_t': r1(WS['W_selected']['annual']['hub_spoil']), 'foodWasteGenerated_t': r1(a['food_waste'])},
        'water': {'greenhouseWater_m3': r1(S['water']['greenhouse_use_m3']), 'source': 'greenhouse roof rain; not drawn from the city water system', 'waterNetExport_m3': r1(WA['S_selected']['kpi']['net_export'])},
        'floatingAreaOutsidePlatforms_ha': {'floatingPV': 10.0, 'treatmentWetlands': 0.6, 'greenhouses': 2.0, 'oceanFarm': 20.0, 'total': 32.6, 'relativeToPlatforms': round(32.6 / 6.3, 1)},
        'sharedAssets': [P + 'BuildingStock', P + 'PlatformGreenspace', P + 'AnaerobicDigester', P + 'Microgrid', P + 'HotWaterStorageTank', P + 'FloatingCityPlatforms'],
    },
    'variants': [vrow(k) for k in FR],
    'unresolved': [
        {'item': 'Water quality for shellfish and seaweed grown in a working port', 'affects': 'whether ocean-farm harvest is fit to eat; the farm may need to sit outside the port', 'status': 'unresolved'},
        {'item': 'Mussel and kelp yields at this site', 'affects': 'both category results', 'status': 'unresolved: assumed, no local data'},
        {'item': 'Navigation, typhoon exposure and 32.6 ha of floating structures around a 6.3 ha city', 'affects': 'all outposts', 'status': 'untested'},
        {'item': 'Nitrogen and phosphorus removed from the harbor by mussels and kelp', 'affects': 'possible offset of effluent nutrient load', 'status': 'not quantified'},
        {'item': 'Greenhouse standing crop, fertiliser nutrients, seed and spat supply', 'affects': 'input dependencies', 'status': 'not modeled'},
        {'item': 'Micronutrients and diet quality', 'affects': 'nutrition adequacy', 'status': 'not assessed'},
        {'item': 'Cost and labour', 'affects': 'economic check', 'status': 'not estimated'},
        {'item': 'Food eaten and plant growth', 'affects': 'graph completeness', 'status': 'schema limitation: no receiving or source asset twin, held in otherQuantities'},
    ],
}
json.dump(g, open('out/graph.json', 'w'), indent=2); json.dump(ledger, open('out/ledger-food.json', 'w'), indent=2)
print(len(tw), 'twins', len(rels), 'relationships')
