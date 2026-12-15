"""Integration step: add the outposts assembly to out/graph.json and write out/ledger-integrated.json from the five coupled models."""
import json
g = json.load(open('out/graph.json')); tw = g['digitalTwinsGraph']['digitalTwins']; rels = g['digitalTwinsGraph']['relationships']
EN = json.load(open('results.json')); WA = json.load(open('water_results.json')); WS = json.load(open('waste_results.json')); FO = json.load(open('food_results.json')); MA = json.load(open('materials_results.json'))
e = EN['R_selected']; ea = e['annual']; es = EN['R_stress']; w = WA['S_selected']; ws = WS['W_selected']; f = FO['F_selected']; m = MA['M_selected']
P = 'FCE-'; r1 = lambda x: round(float(x), 1)
tw.append({'$dtId': P + 'FloatingOutposts', '$metadata': {'$model': 'dtmi:environmental:ProcessTwin;3'}, 'name': 'Floating outpost cluster around the platforms (32.6 ha of water)', 'system': 'Energy; Water; Food; Materials'})
for c in ('FloatingPVArray', 'FloatingTreatmentWetlands', 'FloatingGreenhouses', 'OceanFarmLonglines', 'MineralAccretionFrames'):
    rels.append({'$relationshipId': f'{P}rel-FloatingOutposts-contains-{c}', '$sourceId': P + 'FloatingOutposts', '$targetId': P + c, '$relationshipName': 'contains'})
byname = {r['name']: r for r in rels if 'name' in r}


def ex(name, frm, to, what):
    r = byname[name]
    return {'from': frm, 'to': to, 'stream': what, 'relationship': r['$relationshipId'], 'source': r['$sourceId'], 'target': r['$targetId'],
            'quantities': {k: v for k, v in r['flow'].items()}}


exchanges = [
    ex('waterWorksSupply', 'Energy', 'Water', 'electricity for treatment and pumping'),
    ex('resourceCentreSupply', 'Energy', 'Waste', 'electricity for collection, sorting, digestion, composting'),
    ex('greenhouseSupply', 'Energy', 'Food', 'electricity for greenhouses'), ex('foodHubSupply', 'Energy', 'Food', 'electricity for cold chain, kitchens, workboats'),
    ex('greenhouseHeating', 'Energy', 'Food', 'winter heat from the district hot-water tank'),
    ex('workshopSupply', 'Energy', 'Materials', 'electricity for the workshop'), ex('mineralWorksSupply', 'Energy', 'Materials', 'electricity for the mineral works'),
    ex('accretionSupply', 'Energy', 'Materials', 'electricity for mineral accretion'),
    ex('chpSupply', 'Waste', 'Energy', 'biogas CHP electricity'), ex('chpHeat', 'Waste', 'Energy', 'biogas CHP heat into the district tank'),
    ex('sludgeWater', 'Water', 'Waste', 'sewage sludge to the digester (one stream, volume and mass keys)'),
    ex('centrateReturn', 'Waste', 'Water', 'dewatering liquor back to wastewater treatment (one stream, volume and mass keys)'),
    ex('irrigation', 'Water', 'Food', 'reclaimed water to gardens and farm beds'),
    ex('foodSupply', 'Food', 'Waste', 'food to buildings; 1,384 t/yr of it becomes food waste'),
    ex('cropResidues', 'Food', 'Waste', 'greenhouse residues to the digester'), ex('spoiledProduce', 'Food', 'Waste', 'spoiled produce to the digester'),
    ex('compostUse', 'Waste', 'Food', 'compost to gardens and farm beds'), ex('gardenHarvest', 'Water', 'Food', 'vegetables from irrigated beds'),
    ex('shellCollection', 'Waste', 'Materials', 'shells diverted from food waste to the mineral works'),
    ex('recyclablesShipment', 'Waste', 'Materials', 'municipal recyclables: counted once, in both the waste and materials scorecards'),
    ex('goodsAndMaterialsImport', 'Materials', 'Waste', 'consumer goods and packaging; 3,741 t/yr leave as municipal waste'),
]
p = ws['params']; a = ws['annual']
ext_gas = a['ext_org'] * p['ts_food'] * p['vs_food'] * p['y_food']; ext_share = ext_gas / a['gas_m3']
chp_from_import = ea['chp_e'] * ext_share
elec = {'buildingsLightingAppliances': ea['plug'], 'heatingAndCooling': ea['hp_hot_e'] + ea['hp_cold_e'], 'mobilityCharging': ea['mob'], 'platformMarineSystems': ea['plat'],
        'water': ea['water'], 'waste': ea['waste'], 'food': ea['gh_e'] + ea['hub_e'], 'materials': ea['mat_e']}
gen = {'platformPV': ea['pv_plat'], 'floatingPV': ea['fpv_gross'], 'offshoreWind': ea['wind_gross'], 'biogasCHP': ea['chp_e']}
fk = f['kpi']; mk = m['kpi']; wk = ws['kpi']
log_in = {'food': fk['mass_import_t'], 'mainlandOrganics': a['ext_org'], 'goodsAndMaterials': mk['virgin_import_t']}
log_out = {'secondaryMaterials': mk['secondary_export_t'], 'compost': a['compost_export'], 'food': fk['mass_export_t'], 'disposal': mk['disposal_t']}
noc = EN['R_without_integrated_controls']
ledger = {
    'design': 'Integrated energy, water, waste, food and materials systems for a 6.3 ha floating city of 12,000 people', 'idPrefix': P,
    'method': 'five coupled models run to a consistent state (water and waste iterate on sludge and return liquor; energy takes every other system load and the CHP output), then one graph and five system ledgers are rebuilt; this ledger holds only cross-system records',
    'scorecard': [
        {'system': 'Energy', 'netPositive': True, 'typical': f"{e['kpi']['net_export']:+.0f} MWh/yr", 'stress': f"{es['kpi']['net_export']:+.0f} MWh/yr", 'condition': 'needs 10 MWp floating PV and one 8 MW offshore turbine outside the platforms'},
        {'system': 'Water', 'netPositive': True, 'typical': f"{w['kpi']['net_export']:+.0f} m3/yr", 'stress': f"{WA['S_dry_stress']['kpi']['net_export']:+.0f} m3/yr", 'condition': 'needs desalination, potable reuse of greywater, and a mainland user for the reclaimed water'},
        {'system': 'Waste', 'netPositive': 'only if imported mainland organics count', 'typical': f"{wk['net_disposal_burden_removed_t']:+.0f} t/yr", 'stress': f"{WS['W_stress']['kpi']['net_disposal_burden_removed_t']:+.0f} t/yr", 'condition': f"strict reading {wk['strict_net_t']:+.0f} t/yr; {a['disposal']:.0f} t/yr still disposed"},
        {'system': 'Food', 'netPositive': False, 'typical': f"{fk['kcal_share']:.1%} of food energy, {fk['protein_share']:.1%} of protein, {fk['mass_share']:.1%} of mass grown", 'stress': f"{FO['F_poor_harvest']['kpi']['kcal_share']:.1%} of food energy in a poor harvest", 'condition': 'net exporter of seaweed and shellfish only'},
        {'system': 'Materials', 'netPositive': False, 'typical': f"{mk['net_A_t']:+.0f} t/yr (secondary export minus virgin import)", 'stress': 'not run', 'condition': f"recovers {mk['recovered_t']:.0f} t against {mk['disposal_t']:.0f} t disposed; circular input rate {mk['circular_input_rate']:.1%}"},
    ],
    'exchanges': exchanges,
    'electricityBudget_MWh_per_yr': {'generation': {k: r1(v) for k, v in gen.items()}, 'endUseBySystem': {k: r1(v) for k, v in elec.items()}, 'endUseTotal': r1(sum(elec.values())),
                                     'supportSystemsShare': round((elec['water'] + elec['waste'] + elec['food'] + elec['materials']) / sum(elec.values()), 3),
                                     'gridImport': r1(ea['imp']), 'gridExport': r1(ea['exp']), 'netExport': r1(e['kpi']['net_export'])},
    'heatBudget_MWh_th_per_yr': {'toBuildings': r1(e['demand']['heat_th'] + e['demand']['dhw_th']), 'toGreenhouses': r1(e['demand']['gh_heat']), 'fromHeatPumps': r1(ea['q_hot_made']),
                                 'fromBiogasCHP': r1(ea['chp_heat']), 'chpHeatRejected': r1(ea['chp_heat_dump'])},
    'integrationRevisions': [
        {'revision': 'CHP heat given priority in the district hot-water tank (one day of headroom kept)', 'effect': {'chpHeatRejected_MWh_th': {'before': r1(noc['annual']['chp_heat_dump']), 'after': r1(ea['chp_heat_dump'])},
                                                                                                      'heatPumpElectricity_MWh': {'before': r1(noc['annual']['hp_hot_e']), 'after': r1(ea['hp_hot_e'])}}},
        {'revision': 'desalination, purification and mineral accretion run in surplus hours (storage already exists: 3 days of potable water)', 'effect': {'gridImport_MWh': {'before': r1(noc['annual']['imp']), 'after': r1(ea['imp'])},
                                                                                                                                         'peakImport_MW': {'before': round(noc['peak']['imp'], 2), 'after': round(e['peak']['imp'], 2)}}},
        {'revision': 'both controls together', 'effect': {'energyNetExport_MWh': {'before': r1(noc['kpi']['net_export']), 'after': r1(e['kpi']['net_export'])}}},
        {'revision': 'sludge and return liquor each held as one relationship with a volume key (water ledger) and a mass key (waste ledger)', 'effect': 'removes two duplicate relationships from the graph'},
        {'revision': 'outposts grouped under one assembly twin', 'effect': 'containment now covers every asset beside the platforms'},
        {'revision': 'hull deepened to 7.5 m (made in the materials step)', 'effect': 'freeboard 2.38 m with all five systems aboard'},
    ],
    'doubleCountingAudit': [
        {'item': 'Biogas CHP electricity counted as local generation', 'finding': f"{ext_share:.0%} of the biogas comes from imported mainland organics", 'adjusted': {'chpFromImportedFeedstock_MWh': r1(chp_from_import), 'energyNetExportExcludingIt_MWh': r1(e['kpi']['net_export'] - chp_from_import)}},
        {'item': 'Municipal recyclables', 'finding': 'the same 1,777 t/yr appears in the waste scorecard (recovered) and the materials scorecard (secondary export); it is one graph relationship and must not be added across systems'},
        {'item': 'Municipal residual', 'finding': 'the same 1,775 t/yr is in waste disposal and inside materials disposal (1,998 t/yr)'},
        {'item': 'Harbor debris', 'finding': '100 t/yr counts toward waste reading B; its recovered 30 t also counts toward materials reading E'},
        {'item': 'Food waste', 'finding': '1,384 t/yr is a food-system output and a waste-system input: one stream, recorded as a waste relationship and as a food ledger quantity'},
        {'item': 'Compost', 'finding': 'counted as waste recovery only; not counted as food or materials output'},
        {'item': 'Reclaimed water', 'finding': 'irrigation (to gardens) and export are separate relationships from the same reservoir; greenhouses use their own roof rain and draw nothing'},
        {'item': 'Stored water', 'finding': 'counted as water stocks and, once, as a 15,000 t buoyancy load (design capacity, not the simulated fill)'},
        {'item': 'Sea area', 'finding': 'accretion frames hang under existing outposts and add no area'},
    ],
    'sharedAssetsAndCompetingDemands': {
        'platformSurface_m2': {'roofsWithPV': 20475, 'roofsOther': 11025, 'gardensAndFarmBeds': 9450, 'pavedDeckUnderPVCanopies': 4725, 'pavedDeckOpen': 17325, 'total': 63000,
                               'note': 'roofs and paved deck also serve as rain catchment; PV and rain harvesting share roofs without conflict; gardens compete with PV canopies for open deck'},
        'plantFloorArea_m2': {'energyCentreAndBattery': 2500, 'waterWorks': 3000, 'resourceRecoveryCentre': 4000, 'foodHub': 3000, 'workshopAndMineralWorks': 2500, 'total': 15000,
                              'status': 'assumption; not allocated in the 189,000 m2 floor area. If taken from it, floor area per person falls from 15.75 to 14.5 m2; otherwise it must fit in the hull'},
        'floatingAreaOutsidePlatforms_ha': {'floatingPV': 10.0, 'treatmentWetlands': 0.6, 'greenhouses': 2.0, 'oceanFarm': 20.0, 'total': 32.6, 'ratioToPlatforms': 5.2},
        'hull': {'loads': [{'item': k, 'mass_t': r1(v)} for k, v in m['loads'].items()], 'draft_m': round(mk['draft_m'], 2), 'freeboard_m': round(mk['freeboard_m'], 2)},
        'districtHotWaterTank': 'serves buildings and greenhouses; receives heat-pump and CHP heat',
        'anaerobicDigester': 'serves food waste, sewage sludge, crop residues and imported organics; the sludge share may restrict compost use',
        'harbor': {'receives_m3_per_yr': {'brine': r1(w['annual']['brine']), 'purificationConcentrate': r1(w['annual']['awp_conc']), 'polishedOverflow': r1(w['annual']['res_overflow'])},
                   'supplies': 'seawater for desalination, heat for heat pumps, minerals for accretion, and growing water for mussels and kelp', 'conflict': 'brine and concentrate are returned to the same water the ocean farm grows food in; not modeled'},
    },
    'mainlandDependencies': {
        'links': ['12 MW grid link', 'potable backup main and reclaimed-water main', 'organics depot', 'recycling and compost markets', 'disposal facility', 'food supply chain', 'goods and building-material suppliers'],
        'freight_t_per_yr': {'in': {k: r1(v) for k, v in log_in.items()}, 'out': {k: r1(v) for k, v in log_out.items()}, 'inTotal': r1(sum(log_in.values())), 'outTotal': r1(sum(log_out.values())),
                             'tonnesPerDayBothWays': round((sum(log_in.values()) + sum(log_out.values())) / 365, 1)},
        'note': 'freight energy and berth capacity are not modeled; mobility charging (3,000 MWh/yr) was sized for people, not freight'},
    'combinedStress': {'energy': f"{es['kpi']['net_export']:+.0f} MWh/yr with solar -10 %, wind capacity factor 0.25, demand +15 % and dry-year water electricity",
                       'water': f"{WA['S_dry_stress']['kpi']['net_export']:+.0f} m3/yr", 'waste': f"{WS['W_stress']['kpi']['net_disposal_burden_removed_t']:+.0f} t/yr (reading B)",
                       'food': f"{FO['F_poor_harvest']['kpi']['kcal_share']:.1%} of food energy; shellfish surplus {FO['F_poor_harvest']['kpi']['net']['shellfish']:+.0f} t/yr",
                       'singleTurbineOutageYear': f"{EN['R_wind_outage_year']['kpi']['net_export']:+.0f} MWh/yr",
                       'limit': 'stress cases were run per system with shared loads passed through; a single correlated event (for example a typhoon hitting PV, turbine, greenhouses and ocean farm together) was not simulated'},
    'unresolvedAcrossSystems': [
        'Wind resource and the single-turbine dependency: wind supplies about half of generation and one outage year turns the energy balance negative',
        '32.6 ha of floating structures in a working port: navigation, typhoon survivability and consent are untested for every outpost',
        'Harbor water quality: brine, concentrate and effluent nutrients are returned to the water that supplies desalination and grows shellfish and kelp; no salt, nutrient or pathogen balance exists',
        'Hull design: first-order buoyancy only; stability, trim and plant space inside the hull are untested',
        'Mainland counterparts: users for 92,000 m3/yr of reclaimed water and 1,580 t/yr of compost, and a source of 2,600 t/yr of organics, are assumed',
        'Potable reuse and sludge co-digestion: regulatory acceptance is assumed',
        'Cost, labour and embodied carbon: not estimated in any system',
        'Carbon and nutrients are not modeled as resources; a sixth ledger would be needed to claim climate or nutrient neutrality',
    ],
}
json.dump(g, open('out/graph.json', 'w'), indent=2); json.dump(ledger, open('out/ledger-integrated.json', 'w'), indent=2)
print(len(tw), 'twins', len(rels), 'relationships;', len(exchanges), 'exchanges')
