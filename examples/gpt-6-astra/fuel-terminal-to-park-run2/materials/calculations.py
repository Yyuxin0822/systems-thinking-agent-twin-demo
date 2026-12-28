"""Reproduce the fixed planning scenario using the prompt and bundled model only.

Run in a COPY of this immutable delivered run: python calculations.py
No network access, third-party packages, other cases or environmental datasets.
All values other than site area and demolition rubble are design assumptions.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PERIOD = 'Construction C0-C1: after demolition, before sorting to installed-material handover; dates unspecified'
PREFIX = 'ftp2_'


def write_json(name, obj):
    (ROOT / name).write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')


def calculate():
    site_area = 26000.0
    rubble = 1450.0
    accepted_fraction = 0.70
    takeoff = [
        dict(id='subbase', name='Path and terrace subbase', area_m2=4000.0, depth_m=0.15, density_t_m3=1.8,
             source='Qualified onsite rubble plus imported secondary aggregate', evidenceIds=['A02', 'A03', 'A04']),
        dict(id='bedding', name='Paver bedding', area_m2=4000.0, depth_m=0.03, density_t_m3=1.6,
             source='Imported secondary fine aggregate', evidenceIds=['A02', 'A05']),
        dict(id='pavers', name='Dry-laid reclaimed paving', area_m2=4000.0, depth_m=0.06, density_t_m3=2.3,
             source='Imported reclaimed pavers', evidenceIds=['A02', 'A06']),
        dict(id='planting', name='Raised planting medium', area_m2=14000.0, depth_m=0.30, density_t_m3=1.3,
             source='Imported recovered mineral and compost blend', evidenceIds=['A02', 'A07']),
    ]
    for row in takeoff:
        row['volume_m3'] = round(row['area_m2'] * row['depth_m'], 6)
        row['mass_t'] = round(row['volume_m3'] * row['density_t_m3'], 6)
    mass = {r['id']: r['mass_t'] for r in takeoff}
    used = min(round(rubble * accepted_fraction, 6), mass['subbase'])
    imported_subbase = mass['subbase'] - used
    total = sum(mass.values())
    imports = total - used
    excluded = rubble - used
    sensitivity = []
    for y in (0.0, 0.55, 0.70, 0.85):
        qualified = round(rubble * y, 6)
        use = min(qualified, mass['subbase'])
        surplus = max(0.0, qualified - use)
        rejected = rubble - qualified
        extra = mass['subbase'] - use
        sensitivity.append(dict(qualified_product_fraction=y, qualified_t=qualified, installed_onsite_t=use,
                                rejected_t=rejected, qualified_surplus_t=surplus,
                                exported_t=rejected + surplus, imported_subbase_t=extra,
                                total_imports_t=total - use, installed_package_t=total,
                                rubble_reuse_percent=100 * use / rubble,
                                onsite_share_percent=100 * use / total,
                                residual_t=round(rubble + total - use - total - rejected - surplus, 9)))
    results = dict(
        period=PERIOD, mass_basis='Dry-equivalent design tonnes; moisture not characterized; field weights need correction',
        site_area_m2=site_area,
        final_surface_allocation_m2={'paths_and_public_terraces':4000, 'planted_terraces':14000, 'restricted_rock_shore_buffer':8000},
        takeoff=takeoff, rubble_t=rubble, qualified_product_fraction=accepted_fraction,
        onsite_reuse_t=used, rejected_export_t=excluded, imported_subbase_t=imported_subbase,
        imports_t=imports, installed_package_t=total,
        boundary=dict(opening_t=rubble, imports_t=imports, exports_t=excluded, closing_t=total,
                      stock_change_t=total-rubble, residual_t=round(rubble+imports-excluded-total, 9)),
        kpis=dict(rubble_reuse_percent=100*used/rubble, onsite_supply_percent=100*used/total,
                  recycled_reused_quantified_package_percent=100.0,
                  modeled_virgin_quantified_package_t=0.0,
                  whole_park_recycled_target_percent=95.0, whole_park_recycled_actual_percent=None,
                  whole_park_target_status='unresolved', contaminated_soil_reuse_t=0.0,
                  carbon_saving_tCO2e=None, offsite_diversion_credit_t=0.0),
        secondary_scope='7284 t quantified subbase, bedding, pavers and growing medium only; secondary provenance assumed, not certified',
        rubble_volume_m3=used/1.8, rubble_equivalent_site_depth_mm=1000*used/1.8/site_area,
        sensitivity=sensitivity,
        staging=dict(temporary_pad_m2=1000.0, batch_t=250.0, throughput_t_active_day=50.0,
                     active_processing_days=rubble/50.0, loose_density_t_m3=1.5, pile_height_m=2.0,
                     net_bay_area_m2=250.0/1.5/2.0, bays=3,
                     net_three_bays_m2=3*250.0/1.5/2.0, plant_circulation_separation_m2=750.0,
                     pad_final_surface_overlap_m2=1000.0),
        dimensional_sensitivity=dict(
            subbase_density_only_t={'low':4000*.15*1.6,'central':1080.0,'high':4000*.15*2.0},
            subbase_depth_only_t={'low':4000*.12*1.8,'central':1080.0,'high':4000*.20*1.8},
            planting_depth_only_t={'low':14000*.20*1.3,'central':5460.0,'high':14000*.45*1.3},
            note='Independent takeoff scenarios, not confidence intervals; cap requirements can exceed these ranges.'),
    )
    assert abs(sum(results['final_surface_allocation_m2'].values())-site_area)<1e-9
    assert results['boundary']['residual_t']==0
    return results


def build(c):
    models = json.loads((ROOT/'model.json').read_text(encoding='utf-8'))
    twins, rels, assets, stocks, flows = [], [], {}, {}, {}
    def asset(key, name, label, role, location, note):
        tid=PREFIX+key
        twins.append({'$dtId':tid,'$metadata':{'$model':f'dtmi:com:example:{role}Twin;2'},
                      'name':name,'displayName':label,'system':'materials','stock':{}})
        assets[tid]=dict(name=name,displayName=label,role=role,location=location,scopeNote=note)
        return tid
    site=asset('site','Fuel terminal to public park site assembly','Terrace park','Process','inside',
               '26,000 m2 scope container; no material stocks assigned from contained assets.')
    rubble=asset('rubble','Demolition rubble on existing tank terraces','Demolition rubble','Input','inside',
                 'Distributed demolition inventory at C0, not a single 1,450 t processing-pad pile; includes no original contaminated soil.')
    pad=asset('pad','Covered sorting and crushing pad assembly','Sorting and crushing pad','Process','inside',
              'Temporary 1,000 m2 plant with segregated quarantine, accepted-product and reject bays; 250 t lot assumption.')
    subbase=asset('subbase','Path and public terrace subbase assembly','Recycled subbase','Output','inside','New installed dry aggregate package only.')
    bedding=asset('bedding','Reclaimed-paver bedding assembly','Secondary bedding','Output','inside','New installed secondary fine-aggregate package only.')
    pavers=asset('pavers','Dry-laid reclaimed paver surface assembly','Reclaimed paving','Output','inside','New installed salvaged units; removable for future reuse.')
    planting=asset('planting','Raised planting terrace growing-medium assembly','Planting medium','Output','inside','At-handover secondary substrate stock; long-term compost decomposition excluded and not assumed zero.')
    ground=asset('ground','Existing contaminated ground formation','Contaminated ground','Process','inside','Retain isolated pending remediation design; no soil reuse or invented stock quantity.')
    isolation=asset('isolation','Proposed isolation and controlled drainage assembly','Isolation and drainage','Process','inside','Required dependency; materials, hydraulic capacity and approved barrier design unresolved.')
    agg=asset('aggregate_supplier','Offsite secondary aggregate plant dispatch lots','Secondary aggregate plant','Input','outside','Project-allocated lots only, not the whole facility inventory. Source and certification unconfirmed.')
    salvage=asset('paver_supplier','Offsite reclaimed paving yard dispatch lot','Reclaimed paving yard','Input','outside','Project-allocated paver lot; source and suitability unconfirmed.')
    medium=asset('medium_supplier','Offsite recovered growing-medium blending plant dispatch lot','Recovered medium plant','Input','outside','Project-allocated substrate lot; ingredient proportions and all-secondary provenance unconfirmed.')
    receiver=asset('receiver','Offsite waste assessment and receiving facility project lot','Assessment receiving site','Output','outside','Quantified receipt only; classification and final treatment/disposal unresolved. No recycling credit.')
    def stock(num, tid, name, label, opening, closing, evidence, note=''):
        sid=PREFIX+'s'+str(num).zfill(2)
        rec=dict(quantityName=name,displayName=label,opening=float(opening),closing=float(closing),unit='t')
        next(t for t in twins if t['$dtId']==tid)['stock'][sid]=rec
        stocks[sid]=dict(asset=tid,**rec,system='materials',period=PERIOD,evidenceIds=evidence,
                         basis='dry-equivalent design mass',scopeNote=note)
        return sid
    stock(1,rubble,'Demolition rubble awaiting qualification','Unsorted rubble',1450,0,['P03','A01'], 'Opening prompt estimate; planned full processing by C1.')
    stock(2,pad,'Tracked solids held on the processing pad','Pad solids',0,0,['A01','A03'], 'Empty before mobilization and after planned lot clearance; temporary peak capacity is not closing stock. Unmeasured losses remain unresolved.')
    stock(3,subbase,'Qualified installed subbase aggregate','Subbase aggregate',0,1080,['A04'])
    stock(4,bedding,'Installed secondary bedding aggregate','Bedding aggregate',0,192,['A05'])
    stock(5,pavers,'Installed reclaimed paving units','Paving units',0,552,['A06'])
    stock(6,planting,'Installed recovered growing-medium blend','Recovered growing medium',0,5460,['A07'], 'Construction period only; not a permanent carbon stock.')
    stock(7,agg,'Project-allocated secondary subbase lot','Subbase dispatch lot',65,0,['A03','A04','A08'])
    stock(8,agg,'Project-allocated secondary bedding lot','Bedding dispatch lot',192,0,['A05','A08'])
    stock(9,salvage,'Project-allocated reclaimed paver lot','Paver dispatch lot',552,0,['A06','A08'])
    stock(10,medium,'Project-allocated recovered substrate lot','Medium dispatch lot',5460,0,['A07','A08'])
    stock(11,receiver,'Project rubble received pending destination','Received excluded rubble',0,435,['A03','A09'], 'Receipt-account inventory at C1; onward movement and disposal are unmodeled, not verified absent.')
    def flow(num, source, target, name, label, value, evidence, note=''):
        fid=PREFIX+'f'+str(num).zfill(2)
        rid=PREFIX+'r_'+fid[len(PREFIX):]
        rec=dict(quantityName=name,displayName=label,value=float(value),unit='t')
        rels.append({'$relationshipId':rid,'$sourceId':source,'$targetId':target,'$relationshipName':'flowsTo',
                     'name':name,'system':'materials','flow':{fid:rec}})
        flows[fid]=dict(source=source,target=target,relationshipId=rid,**rec,system='materials',period=PERIOD,
                       evidenceIds=evidence,boundaryStatus='internal' if assets[source]['location']==assets[target]['location'] else
                       ('import' if assets[source]['location']=='outside' else 'export'),scopeNote=note)
    flow(1,rubble,pad,'Demolition rubble sent for sorting and qualification','Rubble for qualification',1450,['P03','A03'])
    flow(2,pad,subbase,'Qualified recovered rubble installed as subbase','Onsite recovered aggregate',1015,['A03','A04'])
    flow(3,pad,receiver,'Excluded rubble transferred for assessment and controlled destination','Excluded rubble',435,['A03','A09'], 'Includes all assumed disqualifications and processing residues. Destination not classified as recycling or landfill.')
    flow(4,agg,subbase,'Imported qualified secondary subbase aggregate','Imported subbase',65,['A04','A08'])
    flow(5,agg,bedding,'Imported qualified secondary bedding aggregate','Imported bedding',192,['A05','A08'])
    flow(6,salvage,pavers,'Imported reclaimed paving units','Reclaimed paving units',552,['A06','A08'])
    flow(7,medium,planting,'Imported recovered mineral and compost growing-medium blend','Recovered planting medium',5460,['A07','A08'])
    inside={k for k,v in assets.items() if v['location']=='inside'}
    for tid in sorted(inside-{site}):
        rels.append({'$relationshipId':PREFIX+'contains_'+tid[len(PREFIX):], '$sourceId':site,'$targetId':tid,'$relationshipName':'spatiallyContains'})
    bid=PREFIX+'boundary'
    rels.append({'$relationshipId':PREFIX+'site_boundary','$sourceId':site,'$targetId':bid,'$relationshipName':'boundedBy'})
    extent='2.6 ha former fuel terminal, rocky waterfront, existing stepped tank terraces; project geolocation and survey unspecified'
    boundary={'$dtId':bid,'$metadata':{'$model':'dtmi:com:example:SpatiotemporalBoundary;2'},
              'spaceExtent':extent,'period':PERIOD,'isEnvironment':True,
              'stockIds':{k:True for k,v in stocks.items() if v['asset'] in inside},
              'flowIds':{k:True for k,v in flows.items() if v['source'] in inside or v['target'] in inside},
              'boundarySystemDefinition':{'materials':{'flowUnit':'t','stockUnit':'t','flowToStockFactor':1.0}}}
    twins.append(boundary)
    evidence=[
        dict(id='P01',type='user_prompt',statement='Site area is 2.6 hectares; prior fuel terminal on rocky waterfront; humid subtropical climate.'),
        dict(id='P02',type='user_prompt',statement='Ground cut into flat steps for storage tanks; original contaminated soil cannot be backfill.'),
        dict(id='P03',type='user_prompt',statement='Demolition will leave approximately 1,450 t of rubble; composition and moisture not supplied.'),
        dict(id='A01',type='design_assumption',statement='Construction period C0-C1 starts after rubble production; tracked installations start empty; processing ends clear. Dates unspecified.'),
        dict(id='A02',type='design_assumption',statement='Allocate 4,000 m2 paths/plazas, 14,000 m2 planted terraces and 8,000 m2 restricted rock/shore buffer. No survey supplied.'),
        dict(id='A03',type='design_assumption',statement='70% final qualified-product yield on total rubble; 30% excluded including processing residues. Not a test result or probability. Actual usable yield may be zero.'),
        dict(id='A04',type='design_assumption',statement='Subbase 4,000 m2 x 0.15 m x 1.8 t/m3; density dry equivalent; section not engineered or a contaminant cap.'),
        dict(id='A05',type='design_assumption',statement='Bedding 4,000 m2 x 0.03 m x 1.6 t/m3; all qualified secondary aggregate, not certified.'),
        dict(id='A06',type='design_assumption',statement='Reclaimed pavers 4,000 m2 x 0.06 m x 2.3 t/m3 equivalent volume; geometry, joints and suitability provisional.'),
        dict(id='A07',type='design_assumption',statement='Growing medium 14,000 m2 x 0.30 m x 1.3 t/m3; all recovered mineral/compost ingredients assumed; blend recipe and performance unresolved.'),
        dict(id='A08',type='design_assumption',statement='Imported lots are allocated to this project, qualified for use, all secondary/reused, and fully installed at C1. Sources and chain of custody unverified.'),
        dict(id='A09',type='design_assumption',statement='Excluded rubble is received offsite in a project receipt account by C1; final route and cost unconfirmed; no offsite diversion credited.'),
        dict(id='A10',type='design_assumption',statement='All t quantities use a common dry-equivalent design basis. Prompt tonnage treated as this basis for arithmetic; actual moisture is unknown.'),
        dict(id='A11',type='design_assumption',statement='Temporary pad 1,000 m2 overlaps future paving; three 250 t bays at 2 m pile height and 1.5 t/m3 loose density; 50 t/active-day processing.'),
        dict(id='A12',type='design_judgment',statement='Retain terrace levels, minimize excavation, use demountable paving; all public areas require approved isolation and controlled drainage before opening.'),
        dict(id='A13',type='design_target',statement='At least 95% of all new installed park material by mass to be secondary/reused; whole-project denominator incomplete, so target unresolved.'),
    ]
    unresolved=[]
    def unknown(key, asset_id, direction, system, quantity, unit, reason, affected, kind='quantity'):
        unresolved.append(dict(id=PREFIX+'u_'+key,asset=asset_id,direction=direction,system=system,
                               quantity=quantity,unit=unit,value=None,period=PERIOD,reason=reason,
                               affectedChecks=affected,kind=kind,status='unresolved'))
    unknown('ground_stock',ground,'stock','materials','Existing contaminated soil opening and closing mass','t',
            'No depth, extent, density or remediation decision; original soil is excluded from backfill by design. Missing stock is not zero.', ['whole_site_material_balance','public_access_safety'])
    unknown('ground_removal',ground,'outflow','materials','Contaminated soil or hotspots requiring removal','t',
            'Potential excavation and licensed destination depend on investigation; no removal quantity is assumed.', ['whole_site_material_balance','waste_destination'])
    unknown('barrier_material',isolation,'inflow','materials','Barrier, drainage, edge and ancillary construction materials','t',
            'Isolation specification, drainage routes, geotechnical works and material schedules absent. Safety may require virgin products.', ['whole_park_recycled_content','whole_site_material_balance','remediation_safety'])
    unknown('buffer_cover',ground,'inflow','materials','Additional cover for restricted rock and shore buffer','t',
            '8,000 m2 is a reserved design zone, not proven bare rock or safe ground. Required cover could change material quantities.', ['whole_park_recycled_content','spatial_feasibility'])
    unknown('dust',pad,'outflow','materials','Uncaptured dry particulate loss','t',
            'No emission measurements. Model routes tracked rejects to receiver but cannot prove all solids are captured.', ['pad_physical_balance','whole_site_material_balance'])
    unknown('wash_water',pad,'inflow','water','Dust suppression and cleaning water','m3',
            'Technology and demand unselected; supporting dependency not included in materials calculations.', ['supporting_water_balance'])
    unknown('runoff',pad,'outflow','water','Potentially contaminated contact water','m3',
            'Rainfall, pad drainage and treatment data absent. Collect separately; no uncontrolled waterfront discharge assumed.', ['supporting_water_balance','water_quality'])
    unknown('plant_energy',pad,'inflow','energy','Processing and handling energy','kWh',
            'Plant type, power source and duty cycle unspecified; no carbon savings claimed.', ['energy_dependency','carbon_benefit'])
    unknown('transport',site,'inflow','energy','Transport and offsite processing energy','kWh',
            'Supplier distances and transport modes unknown.', ['carbon_benefit','cost'])
    unknown('site_existing_stock',site,'stock','materials','Existing retained bedrock, terraces and infrastructure mass','t',
            'No geological or structural survey; whole-site stock not represented by new works package.', ['whole_site_material_balance'])
    unknown('pad_works',pad,'inflow','materials','Temporary pad protection and plant consumables','t',
            'Temporary works bill and reuse history absent; not silently included as recycled bulk construction.', ['whole_site_material_balance','construction_waste'])
    unknown('amenities',site,'inflow','materials','Furniture, rails, utilities, plants and ancillary construction','t',
            'No detailed brief or geometry supplied; these require separate takeoff and provenance.', ['whole_park_recycled_content','whole_site_material_balance'])
    # Supporting units are declared only here; requested boundary system remains materials alone.
    ledger=dict(schemaVersion='1.0.0',runId='fuel-terminal-to-park-run2/materials',status='fixed_planning_scenario',
                boundary=dict(id=bid,spaceExtent=extent,period=PERIOD,system='materials',flowUnit='t',stockUnit='t',
                              flowToStockFactor=1.0,balanceScope='Quantified new construction materials and demolition rubble only; whole-site closure incomplete.'),
                massBasis=c['mass_basis'],systemUnits={'materials':{'flowUnit':'t','stockUnit':'t','flowToStockFactor':1.0},
                'water':{'flowUnit':'m3','stockUnit':'m3','flowToStockFactor':1.0},
                'energy':{'flowUnit':'kWh','stockUnit':'kWh','flowToStockFactor':1.0}},
                assets=assets,stocks=stocks,flows=flows,boundaryExchanges={},evidence=evidence,unresolved=unresolved,
                assumptions={'provenance':'Only user prompt and invoked environmental-metabolism-modeling skill supplied design inputs.',
                'allUnprovidedNumericalValues':'Generated design assumptions; no external site datasets, vendor evidence or precedent cases used.',
                'zeros':'Zero newly installed opening stock, cleared closing staging stock and prohibited soil reuse are scenario definitions, not missing-data substitutions.',
                'unmodeledLosses':'Tracked solids residual zero is bookkeeping, not confirmation of no dust/moisture losses.'},
                takeoff=c['takeoff'],capacities={pad:c['staging']},
                goals=[dict(id='G1',goal='Replace virgin fill and construction material with secondary or reused material',
                       target='>=95% of all newly installed park material mass; 100% in quantified bulk and surfacing package',
                       status='whole_park_unresolved',modeledPackageResultPercent=100.0,wholeParkResultPercent=None,
                       denominator='All newly installed material for whole-park target; 7,284 t only for quantified-package metric',
                       evidenceIds=['A04','A05','A06','A07','A08','A13']),
                       dict(id='G2',goal='Recover onsite rubble while minimizing new earthworks',target='>=70% of prompt rubble installed onsite',
                            status='conditionally_met_in_base_scenario',resultPercent=70.0,evidenceIds=['P03','A03','A04']),
                       dict(id='G3',goal='Exclude contaminated original soil from backfill',target='No original soil reused',
                            status='satisfied_by_design_rule_not_field_verified',result_t=0.0,evidenceIds=['P02','A12'])],
                checks={'trackedPackageMassBalance':'closed numerically; see calculations.json and validation.json',
                'wholeSiteMassBalance':'incomplete: unresolved existing stocks, remediation, ancillary construction, dust and supporting systems',
                'siteSafety':'untested', 'sourceQualification':'untested','geotechnical':'untested','hydraulic':'untested',
                'coastalDurability':'untested','accessibility':'untested','costAndCarbon':'untested',
                'officialDtdlParser':'not_run','azureImport':'not_performed'},
                schemaLimitations=[
                'DTDL quantity records cannot carry per-quantity period, provenance, material grade, moisture, capacity or unknown values; join this ledger by stock/flow/exchange ID.',
                'Missing quantities omitted from graph maps and explicitly listed under unresolved; do not treat empty maps as zero inventories.',
                'All quantified materials are aggregated by dry-equivalent mass in one requested system; bulk conservation does not prove chemical suitability or mix performance.'],
                decisionGates=[
                'Survey terraces, utilities, slopes, flood/erosion exposure, ground and remaining structures before grading.',
                'Investigate ground and rubble by segregated lots; characterize fuel-related and demolition contaminants; agree lawful intended-use criteria.',
                'Approve isolation/remediation and controlled drainage; do not assume planting depth or pavers provide a contamination cap.',
                'Qualify recycled aggregate grading/strength, paver condition and substrate chemistry/agronomy; confirm suppliers and documented secondary content.',
                'Verify bearing, settlement, retaining elements, accessibility and coastal durability; avoid loading existing steps until checked.',
                'Reconcile moisture-corrected weigh tickets, installation records and waste receipts; reopen quantities only in a new run.',
                'Authorize public access only after remediation, drainage, structural and access sign-off; restricted zone remains closed pending its own clearance.'])
    graph={'digitalTwinsFileInfo':{'fileVersion':'1.0.0'},'digitalTwinsModels':models,
           'digitalTwinsGraph':{'digitalTwins':twins,'relationships':rels}}
    for t in twins:
        if 'displayName' in t: assert 1<=len(t['displayName'])<=30
        for s in t.get('stock',{}).values(): assert 1<=len(s['displayName'])<=30
    for f in flows.values(): assert 1<=len(f['displayName'])<=30
    write_json('graph.json',graph)
    write_json('ledger.json',ledger)


if __name__=='__main__':
    c=calculate()
    build(c)
    write_json('calculations.json',c)
    with (ROOT/'material-takeoff.csv').open('w',newline='',encoding='utf-8') as f:
        keys=['id','name','area_m2','depth_m','density_t_m3','volume_m3','mass_t','source']
        w=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore');w.writeheader();w.writerows(c['takeoff'])
    print(json.dumps({'installed_t':c['installed_package_t'],'imports_t':c['imports_t'],
                      'onsite_reuse_t':c['onsite_reuse_t'],'boundary':c['boundary']},indent=2))
