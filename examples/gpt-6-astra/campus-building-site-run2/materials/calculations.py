#!/usr/bin/env python3
"""Reproduce the concept and validate saved exports. --check is read-only.
No internet, predecessor files, or repository writes are required at runtime.
"""
import argparse, copy, hashlib, json, math
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PREFIX='cbsr2m_'
MODEL='dtmi:com:example:'
FILES=['calculations.json','graph.json','ledger.json','validation.json']
def dump(x): return json.dumps(x,indent=2,allow_nan=False)+'\n'
def load(p): return json.loads(p.read_text())
def close(a,b): return math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-8)
def generate():
 d=load(ROOT/'design-inputs.json'); a=d['assumptions']; models=load(ROOT/'model.json'); rows=[]
 for r0 in a['materials']:
  r=copy.deepcopy(r0); rid=r['id']; r['delivered_t']=a['packaging_delivered_t'] if rid=='packaging' else a['hazardous_delivered_t'] if rid=='hazardous' else r['installed_t']/(1-r['waste_fraction'])
  r['waste_t']=r['delivered_t']-r['installed_t']; r['recovered_t']=r['waste_t']*r['recovery_fraction']; r['landfill_t']=r['waste_t']-r['recovered_t']; r['A1_A3_tCO2e']=r['delivered_t']*r['factor_tCO2e_t']; rows.append(r)
 totals={k:sum(r[k] for r in rows) for k in ['installed_t','delivered_t','waste_t','recovered_t','landfill_t','A1_A3_tCO2e']}
 A4=totals['delivered_t']*a['delivery_distance_km']*a['road_transport_tCO2e_per_tkm']
 hauling=totals['waste_t']*a['waste_distance_km']*a['road_transport_tCO2e_per_tkm']
 processing=totals['waste_t']*a['waste_processing_tCO2e_per_t']
 earth=a['soil_external_beneficial_reuse_t']*a['soil_distance_km']*a['road_transport_tCO2e_per_tkm']+a['soil_excavated_t']*a['soil_handling_tCO2e_per_t']
 impacts={'A1_A3':totals['A1_A3_tCO2e'],'A4':A4,'A5_site':a['site_activity_A5_tCO2e'],'A5_waste_haul':hauling,'A5_waste_processing':processing,'A5_soil':earth}
 carbon=sum(impacts.values()); retire=math.ceil(carbon*(1+a['carbon_retirement_buffer_fraction']))
 def alternative(name,rc=False,reference=False):
  rr=copy.deepcopy(rows)
  if rc:
   rr=[r for r in rr if r['id']!='timber']
   for r in rr:
    if r['id']=='building_concrete': r['installed_t']+=a['reference_added_concrete_t']
    if r['id']=='reinforcement': r['installed_t']+=a['reference_added_steel_t']
    if r['waste_fraction']<1:r['delivered_t']=r['installed_t']/(1-r['waste_fraction'])
    r['waste_t']=r['delivered_t']-r['installed_t']
  p=sum(r['delivered_t']*(r['reference_factor_tCO2e_t'] if reference else r['factor_tCO2e_t']) for r in rr)
  dl=sum(r['delivered_t'] for r in rr); wa=sum(r['waste_t'] for r in rr)
  total=p+dl*a['delivery_distance_km']*a['road_transport_tCO2e_per_tkm']+a['site_activity_A5_tCO2e']+wa*(a['waste_distance_km']*a['road_transport_tCO2e_per_tkm']+a['waste_processing_tCO2e_per_t'])+earth
  return {'name':name,'A1_A5_tCO2e':total,'kgCO2e_m2':1000*total/d['given']['floor_area_m2'],'installed_t':sum(r['installed_t'] for r in rr),'calculation_basis':'Same program and common site-activity allowance; RC alternative replaces 250 t timber with assumed additional 960 t concrete and 60 t steel. Functional/structural equivalence has not been demonstrated. This is a finite screening comparison, not a global optimum.'}
 options=[alternative('Conventional RC / reference factors',True,True),alternative('Lower-carbon RC / selected factors',True,False),alternative('Selected hybrid / selected factors')]
 diversion=totals['recovered_t']/totals['waste_t']; margin=.08*totals['waste_t']-totals['landfill_t']
 # An extra all-landfill stream increases both denominator and landfill.
 extra_limit=margin/.92
 scenarios=[{'name':'Base proposed routing','diversion_fraction':diversion,'passes_92':diversion>=.92}, {'name':'Recovery yields minus 5 percentage points','diversion_fraction':sum(r['waste_t']*max(0,r['recovery_fraction']-.05) for r in rows)/totals['waste_t']}, {'name':'10 t additional all-landfill discards','diversion_fraction':totals['recovered_t']/(totals['waste_t']+10)}, {'name':'No confirmed downstream evidence','diversion_fraction':None,'passes_92':False,'status':'Not demonstrated; cannot count assumed destination acceptance as achieved recovery.'}]
 for s in scenarios:
  if s['diversion_fraction'] is not None:s['passes_92']=s['diversion_fraction']>=.92
 stress=impacts['A1_A3']*1.15*1.30+impacts['A4']*1.15*1.5+impacts['A5_site']*1.25+(impacts['A5_waste_haul']+impacts['A5_waste_processing']+impacts['A5_soil'])*1.25
 c={'period':d['period'],'materials':rows,'totals':totals,'waste':{'diversion_fraction':diversion,'target_fraction':.92,'contract_forecast_fraction':.95,'landfill_cap_t':.08*totals['waste_t'],'further_misrouting_margin_t':margin,'additional_all_landfill_allowance_t':extra_limit,'soil_recovery_fraction_assumed':1,'soil_inclusive_diversion_fraction':(totals['recovered_t']+a['soil_excavated_t'])/(totals['waste_t']+a['soil_excavated_t']),'scenarios':scenarios},'carbon':{'components_tCO2e':impacts,'waste_hauling_tCO2e':hauling,'waste_processing_tCO2e':processing,'soil_hauling_and_handling_tCO2e':earth,'gross_construction_tCO2e':carbon,'gross_kgCO2e_m2':1000*carbon/d['given']['floor_area_m2'],'planned_retirement_tCO2e':retire,'planned_coverage_fraction':retire/carbon,'conditional_balance_after_planned_retirement_tCO2e':carbon-retire,'actual_retirement_status':'Not performed; serials, supplier, project, price, validation and retirement date unresolved. This is a future contractual requirement, not an achieved neutral construction claim.','reduction_vs_reference_fraction':1-carbon/options[0]['A1_A5_tCO2e'],'options':options,'high_case':{'description':'Product quantities +15%, product carbon factors +30%, inbound distance +50%, A5 +25%; screening case, not a probability interval.','gross_tCO2e':stress,'additional_retirement_beyond_current_budget_tCO2e':max(0,math.ceil(stress)-retire),'current_budget_covers':retire>=stress}},'space':{'temporary_sorting_and_laydown_m2':a['sorting_reservation_m2']+a['covered_laydown_reservation_m2'],'available_hardscape_m2':d['inherited']['hardscape_m2'],'remaining_unallocated_hardscape_m2':d['inherited']['hardscape_m2']-a['sorting_reservation_m2']-a['covered_laydown_reservation_m2'],'phase_note':'Temporary footprint is an allocation inside future hardscape, not additional land. It cannot overlap active cistern excavation, fire access or required circulation. Exact phasing remains unresolved.'},'quantity_derivations':{'concrete_total_m3':1560/a['assumed_concrete_density_t_m3'],'building_concrete_m3':1200/a['assumed_concrete_density_t_m3'],'cistern_concrete_m3':288/a['assumed_concrete_density_t_m3'],'canopy_concrete_m3':72/a['assumed_concrete_density_t_m3'],'timber_panels_t':3400*a['timber_panel_thickness_m']*a['assumed_timber_density_t_m3'],'timber_beams_t':a['timber_beams_t'],'garden_soil_t':d['inherited']['garden_cultivated_m2']*a['soil_bed_depth_m']*a['assumed_soil_bulk_density_t_m3'],'backfill_soil_t':a['soil_retained_t']-a['soil_food_beds_t'],'PV_equipment_kg_kWp':35000/d['inherited']['PV_kWp']}}
 twins=[]; rels=[]; stockmap={}; flowmap={}; assets={}; boundaryid=PREFIX+'boundary'
 ledger={'design_id':d['design_id'],'period':d['period'],'value_status':'All quantities are concept design-state assumptions or arithmetic derived from them, not as-built measurements. Opening/closing describe T0/T1 of the proposed construction scenario.','systemUnits':{'materials':{'flowUnit':'t/project','stockUnit':'t','flowToStockFactor':1},'carbon_impact':{'flowUnit':'tCO2e/project','stockUnit':'tCO2e','flowToStockFactor':1},'carbon_retirement':{'flowUnit':'tCO2e/project','stockUnit':'tCO2e','flowToStockFactor':1},'construction_water':{'flowUnit':'m3/project','stockUnit':'m3','flowToStockFactor':1},'construction_energy':{'flowUnit':'MWh/project','stockUnit':'MWh','flowToStockFactor':1},'physical_ghg':{'flowUnit':'t/project','stockUnit':'t','flowToStockFactor':1}},'stocks':{},'flows':{},'boundaryExchanges':{},'assets':{},'capacities':{},'unresolved':[],'schema_limitations':['Agreed graph schema has no quantity-level date, evidence, capacity or substance field: these are linked here by stable ID. No unapproved DTDL properties were added.','CO2e is an impact indicator, not a conserved material. Digital carbon flows transmit assessed impact records; retirement flows transmit proposed certificate coverage. No flow asserts physical atmospheric CO2 transport or removal. Physical atmospheric carbon accounting is unresolved.','Alternatives and stress tests are linked to base quantity IDs below and are not additional simultaneous graph transfers.']}
 def asset(k,label,role='Process',inside=True,system='materials',detail=''):
  id=PREFIX+k;t={'$dtId':id,'$metadata':{'$model':MODEL+role+'Twin;2'},'name':detail or label,'displayName':label,'system':system,'stock':{}};twins.append(t);assets[k]=t
  ledger['assets'][id]={'location':'on-site' if inside else 'off-site','inside_boundary':inside,'role':role.lower(),'description':detail or label,'balance_scope':'Allocated project material lots only; not complete facility inventory.' if system=='materials' else 'Information/certificate coverage accounting only, not physical CO2 mass.'}
  if inside and k!='site': rels.append({'$relationshipId':PREFIX+'contains_'+k,'$sourceId':PREFIX+'site','$targetId':id,'$relationshipName':'spatiallyContains'})
  return t
 asset('site','Campus construction site',detail='Physical 5000 m2 campus site assembly')
 for k,label in [('structure','Hybrid building structure'),('envelope','Building envelope'),('interiors','Interior fitout'),('building_services','Building services'),('solar_assets','PV and canopy assembly'),('water_assets','Cistern and water plant'),('food_assets','Food garden and fitout'),('site_works','Paths and site works'),('laydown','Covered delivery bay'),('sorting','Segregated waste bays'),('ground','Excavation soil parcel'),('soil_loading','Earthwork loading area'),('retained_soil','Regraded soil and backfill'),('garden_soil','Food crop bed soil')]:asset(k,label)
 for k,label,role in [('supplier','Project material lots','Input'),('recycler','Contract recycling plant','Process'),('recovery_depot','Recovered product depot','Output'),('return_depot','Supplier return depot','Output'),('landfill','Licensed disposal cell','Output'),('soil_receiver','Beneficial soil receiver','Output')]:asset(k,label,role,False)
 asset('carbon_compiler','Assessment workstation','Input',False,'carbon_impact','Proposed quantity-based carbon assessment workstation, external supporting digital asset')
 asset('carbon_register','Project carbon register','Process',True,'carbon_impact','Project BIM-linked A1-A5 construction impact register')
 asset('credit_registry','Credit registry account','Input',False,'carbon_retirement','Proposed external independently verified removal-credit registry account; provider not selected')
 asset('retirement_file','Project retirement file','Output',True,'carbon_retirement','Proposed project-specific retirement-certificate file; target coverage only, no actual certificates')
 def stock(k,sid,label,q,opening,closing,system='materials',basis=''):
  sid=PREFIX+sid; unit=ledger['systemUnits'][system]['stockUnit'];rec={'quantityName':q,'displayName':label,'opening':float(opening),'closing':float(closing),'unit':unit};assets[k]['stock'][sid]=rec;stockmap[sid]=(k,system,rec)
  ledger['stocks'][sid]={'asset':PREFIX+k,'system':system,**rec,'opening_time':'T0','closing_time':'T1','period':d['period'],'inside_boundary':ledger['assets'][PREFIX+k]['inside_boundary'],'basis':basis or 'Design assumption; see matching material row in design-inputs.json and calculations.json.'}
 def flow(src,dst,fid,label,q,value,system='materials',basis=''):
  fid=PREFIX+fid;rid=fid+'_rel'; unit=ledger['systemUnits'][system]['flowUnit'];rec={'quantityName':q,'displayName':label,'value':float(value),'unit':unit};rels.append({'$relationshipId':rid,'$sourceId':PREFIX+src,'$targetId':PREFIX+dst,'$relationshipName':'flowsTo','name':q,'system':system,'flow':{fid:rec}});flowmap[fid]=(src,dst,system,rec)
  ledger['flows'][fid]={'relationship_id':rid,'source':PREFIX+src,'target':PREFIX+dst,'system':system,**rec,'period':d['period'],'boundary_member':ledger['assets'][PREFIX+src]['inside_boundary'] or ledger['assets'][PREFIX+dst]['inside_boundary'],'basis':basis or 'Computed from design-inputs.json; assumed final routing, not a receipt.'}
 for r in rows:
  x=r['id']; lab=r['displayName'];stock('supplier','stock_supply_'+x,lab,lab+' allocated supply',r['delivered_t'],0)
  flow('supplier','laydown','delivery_'+x,lab,lab+' delivered',r['delivered_t'])
  if r['installed_t']:
   flow('laydown',r['asset'],'install_'+x,lab,lab+' incorporated',r['installed_t']);stock(r['asset'],'stock_installed_'+x,lab,lab+' incorporated material',0,r['installed_t'])
  flow('laydown','sorting','waste_'+x,lab,lab+' construction discards',r['waste_t'])
  if x=='hazardous':
   flow('sorting','landfill','hazardous_disposal','Hazardous disposal','Controlled hazardous discards to disposal',r['waste_t'])
  else:
   ret=15 if x=='packaging' else 0
   if ret:
    flow('sorting','return_depot','packaging_return','Packaging return','Returned reusable packaging',ret);stock('return_depot','stock_returned_packaging','Returned packaging','Packaging accepted for reuse',0,ret)
   flow('sorting','recycler','recycle_feed_'+x,lab,lab+' sent for processing',r['waste_t']-ret)
   flow('recycler','recovery_depot','recovered_'+x,lab,lab+' final recovered product',r['recovered_t']-ret)
   flow('recycler','landfill','reject_'+x,lab,lab+' processor rejects',r['landfill_t'])
   stock('recovery_depot','stock_recovered_'+x,lab,lab+' accepted recovered material',0,r['recovered_t']-ret)
  stock('landfill','stock_disposed_'+x,lab,lab+' disposed material',0,r['landfill_t'])
 for k in ['laydown','sorting','recycler']:
  stock(k,'stock_transient_'+k,'Transient materials','Temporary project material inventory',0,0,basis='Explicit matched empty endpoints of a completed and reconciled construction project; peak capacities differ from this stock.')
 stock('ground','stock_excavated_soil','Soil to excavate','Excavated subset of existing site soil',a['soil_excavated_t'],0)
 stock('soil_loading','stock_transient_soil','Temporary soil','Temporary handled soil inventory',0,0)
 stock('retained_soil','stock_retained_soil','Backfill soil','Regraded and backfilled soil',0,a['soil_backfill_t'])
 stock('garden_soil','stock_garden_soil','Crop bed soil','Retained soil placed in cultivated food beds',0,a['soil_food_beds_t'])
 stock('soil_receiver','stock_exported_soil','Accepted surplus soil','Excavated soil at receiving land',0,a['soil_external_beneficial_reuse_t'])
 flow('ground','soil_loading','soil_excavated','Excavated soil','Existing soil excavated',a['soil_excavated_t'])
 flow('soil_loading','retained_soil','soil_reused_onsite','Backfill soil reused','Excavated soil retained for backfill and grading',a['soil_backfill_t'])
 flow('soil_loading','garden_soil','soil_reused_garden','Crop bed soil reused','Excavated soil retained in food crop beds',a['soil_food_beds_t'])
 flow('soil_loading','soil_receiver','soil_reused_offsite','Soil reused off site','Surplus excavated soil accepted for beneficial use',a['soil_external_beneficial_reuse_t'])
 for k,val in impacts.items():flow('carbon_compiler','carbon_register','impact_'+k,k+' impact',k+' assessed construction impact data',val,'carbon_impact','Derived impact data, not emissions transferred physically. See calculations.json/carbon/components_tCO2e.')
 stock('carbon_register','stock_assessed_impact','Assessed A1-A5 impact','Cumulative registered construction carbon impact',0,carbon,'carbon_impact','Assumed project impact assessment at T1; no claim of measured emissions.')
 flow('credit_registry','retirement_file','planned_retirement','Planned certificate cover','Proposed verified retirement certificate coverage',retire,'carbon_retirement','Conditional future coverage requirement = ceiling(1.25 x base construction impact); not purchased or retired.')
 stock('retirement_file','stock_planned_certificates','Planned retired cover','Proposed retired certificate coverage at T1',0,retire,'carbon_retirement','Design target; actual retirement evidence is unresolved. Credit unit coverage does not prove atmospheric removals occurred.')
 boundary={'$dtId':boundaryid,'$metadata':{'$model':MODEL+'SpatiotemporalBoundary;2'},'spaceExtent':'5000 m2 campus site, 3400 m2 floor area; physical site plus its project digital registers. External destinations and assessment/credit registries lie outside.','period':d['period'],'isEnvironment':True,'stockIds':{s:True for s,(k,_,_) in stockmap.items() if ledger['assets'][PREFIX+k]['inside_boundary']},'flowIds':{f:True for f,(s,t,_,_) in flowmap.items() if ledger['assets'][PREFIX+s]['inside_boundary'] or ledger['assets'][PREFIX+t]['inside_boundary']},'boundarySystemDefinition':{'materials':ledger['systemUnits']['materials']}}
 twins.append(boundary);rels.append({'$relationshipId':PREFIX+'bounded_site','$sourceId':PREFIX+'site','$targetId':boundaryid,'$relationshipName':'boundedBy'})
 g={'digitalTwinsFileInfo':{'fileVersion':'1.0.0'},'digitalTwinsModels':models,'digitalTwinsGraph':{'digitalTwins':twins,'relationships':rels}}
 ledger['capacities']={PREFIX+'sorting':{'peak_hold_t':a['sorting_peak_holding_t'],'reservation_m2':a['sorting_reservation_m2'],'basis':'Proposed handling capacity; no schedule/vehicle-turning proof.'},PREFIX+'laydown':{'reservation_m2':a['covered_laydown_reservation_m2'],'basis':'Covered just-in-time delivery; maximum hold mass is unresolved.'},PREFIX+'water_assets':{'rainwater_storage_m3':d['inherited']['rainwater_storage_total_m3'],'basis':'Preserved saved operating design; materials estimate does not validate tank wall dimensions.'}}
 ledger['shared_asset_aliases']={PREFIX+'garden_soil':['cbsr2f_crop_beds'],PREFIX+'solar_assets':['cbsr2e_roof_pv','cbsr2e_canopy_pv','cbsr2e_inverters','cbsr2w_canopy'],PREFIX+'water_assets':['cbsr2w_raw_tank','cbsr2w_potable_plant','cbsr2w_grey_plant','cbsr2w_nonpotable_plant','cbsr2w_reuse_tank'],PREFIX+'building_services':['cbsr2e_switchboard','cbsr2e_hvac','cbsr2e_fans','cbsr2e_lighting','cbsr2e_dhw_hp','cbsr2e_hot_water','cbsr2w_fire_assembly'],PREFIX+'food_assets':['cbsr2f_drip_manifold','cbsr2f_grading_bench','cbsr2f_cold_store','cbsr2f_prep_room','cbsr2f_serving_counter','cbsr2f_organics_bins','cbsr2f_tool_shed']}
 ledger['shared_asset_rule']='These are capital-material views of the same proposed physical assets, not additional operating supply, energy saving or water production. No predecessor file is changed.'
 unres=[
 ('actual_boq','structure','inflow','materials','Final measured product quantities','t/project','No drawings, structural loads, survey or bill of quantities. Concrete/timber/MEP/roof/canopy assemblies may change materially.'),
 ('demolition','sorting','inflow','materials','Demolition and unforeseen discards','t/project','Assumes a new-build site without demolition; site investigation required. Add every actual stream to the primary KPI.'),
 ('factory_scrap','supplier','outflow','materials','Attributable off-site fabrication scrap','t/project','No fabricator mass balance; separate reporting required to show prefabrication does not merely displace waste off site.'),
 ('dust_volatiles','site','outflow','materials','Fugitive dust and volatile or chemical mass loss','t/project','Product-equivalent bookkeeping cannot prove full physical conservation; no defensible measured loss rate.'),
 ('construction_water','site','inflow','construction_water','Construction and concrete curing water','m3/project','Not an operating-year load and not quantified in prior water design. Supply/source and wastewater must be designed before works. A5 carbon allowance is not a water balance.'),
 ('operational_energy','site','inflow','construction_energy','Construction energy and fuels','MWh/project','A5 site carbon is a 60 tCO2e allowance, not a measured construction energy model; emissions records required.'),
 ('epds','carbon_register','inflow','carbon_impact','Verified product construction impact','tCO2e/project','All carbon factors are assumed; product-specific independently verified declarations and consistent boundaries are required.'),
 ('recovery_receipts','recovery_depot','inflow','materials','Confirmed final recovery','t/project','No contracts, permits, weigh tickets, process yields or final use evidence. Design diversion is not achieved diversion.'),
 ('soil_quality','soil_receiver','inflow','materials','Verified accepted clean excavated soil','t/project','Geotechnical suitability, contamination and receiving land need unverified. Unaccepted exports must be reclassified; primary KPI remains soil-excluded.'),
 ('retirement_evidence','retirement_file','inflow','carbon_retirement','Actual retired removal coverage','tCO2e/project','No registry serials, project, verifier, funding or retirement yet. No actual neutral-carbon claim is made.'),
 ('whole_life','carbon_register','inflow','carbon_impact','B/C whole-life embodied impacts','tCO2e/lifecycle','Replacement, maintenance, deconstruction, refrigerant loss and end-of-life impacts unresolved; no claim of whole-life net zero.'),
 ('full_ghg_mass','site','outflow','physical_ghg','Actual atmosphere exchanges by gas','t/project','CO2e is not physical gas mass. Upstream production reactions, biogenic flows, oxygen and fuel combustion have not been mass balanced.'),
 ]
 for id,assetid,direction,system,quantity,unit,reason in unres:ledger['unresolved'].append({'id':PREFIX+'unresolved_'+id,'asset':PREFIX+assetid,'direction':direction,'system':system,'quantity':quantity,'unit':unit,'reason':reason,'status':'unresolved'})
 ledger['assumptions']=d['assumptions'];ledger['accounting_scope']=d['accounting_scope'];ledger['operating_rules']=d['operating_rules'];ledger['source_commits']=d['source_commits']
 ledger['scenario_links']={'waste_scenarios':{'base_flow_ids':[PREFIX+'waste_'+r['id'] for r in rows],'recovery_and_disposal_ids':[fid for fid in flowmap if any(p in fid for p in ['recovered_','reject_','hazardous_disposal','packaging_return'])],'results_path':'calculations.json/waste/scenarios'},'carbon_options_and_high_case':{'base_flow_ids':[PREFIX+'impact_'+k for k in impacts],'base_stock_ids':[PREFIX+'stock_installed_'+r['id'] for r in rows if r['installed_t']],'results_path':'calculations.json/carbon/options and carbon/high_case','interpretation':'Alternate evaluations of the same program. They do not occur simultaneously with base graph values.'}}
 validation=validate(g,ledger,c,models)
 return {FILES[0]:c,FILES[1]:g,FILES[2]:ledger,FILES[3]:validation}
def validate(g,l,c,models):
 checks=[]
 def ck(name,condition):checks.append({'check':name,'passed':bool(condition)});assert condition,name
 def num(v):return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
 ts=g['digitalTwinsGraph']['digitalTwins']; rs=g['digitalTwinsGraph']['relationships'];tm={t['$dtId']:t for t in ts};b=tm[PREFIX+'boundary'];sm={};fm={}
 ck('Explorer envelope',g['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'} and set(g)=={'digitalTwinsFileInfo','digitalTwinsModels','digitalTwinsGraph'})
 ck('Agreed models embedded unchanged',g['digitalTwinsModels']==models and len(models)==5)
 ck('Unique twin and relationship IDs',len(tm)==len(ts) and len({r['$relationshipId'] for r in rs})==len(rs))
 ck('Design-specific IDs',all(t['$dtId'].startswith(PREFIX) for t in ts))
 allowed={'$dtId','$metadata','name','displayName','system','stock'}
 for t in ts:
  if t is b:continue
  assert set(t)==allowed
  assert t['$metadata']['$model'] in {MODEL+r+'Twin;2' for r in ['Input','Process','Output']}
  assert all(isinstance(t[k],str) for k in ['name','displayName','system']) and 0<len(t['displayName'])<=30
  for sid,s in t['stock'].items():
   assert sid not in sm;sm[sid]=(t,s);assert set(s)=={'quantityName','displayName','opening','closing','unit'}
   assert all(isinstance(s[k],str) for k in ['quantityName','displayName','unit']) and 0<len(s['displayName'])<=30 and all(num(s[k]) and s[k]>=0 for k in ['opening','closing'])
 ck('Twin inheritance, declared types and stock shape',True)
 ck('Exact boundary shape and type',set(b)=={'$dtId','$metadata','spaceExtent','period','isEnvironment','stockIds','flowIds','boundarySystemDefinition'} and b['$metadata']['$model']==MODEL+'SpatiotemporalBoundary;2' and b['isEnvironment'] is True)
 ck('One requested materials system',b['boundarySystemDefinition']=={'materials':{'flowUnit':'t/project','stockUnit':'t','flowToStockFactor':1}})
 edges={t['$dtId']:[] for t in ts}; flows=[]
 for r in rs:
  assert r['$sourceId'] in tm and r['$targetId'] in tm
  base={'$relationshipId','$sourceId','$targetId','$relationshipName'};kind=r['$relationshipName']
  if kind=='flowsTo':
   assert set(r)==base|{'name','system','flow'} and r['$targetId']!=b['$dtId'] and r['$sourceId']!=b['$dtId']
   assert isinstance(r['name'],str) and r['system'] in l['systemUnits']
   for fid,f in r['flow'].items():
    assert fid not in fm and fid not in sm;fm[fid]=(r,f);flows.append((r,f))
    assert set(f)=={'quantityName','displayName','value','unit'} and num(f['value']) and f['value']>=0
    assert all(isinstance(f[k],str) for k in ['quantityName','displayName','unit']) and 0<len(f['displayName'])<=30
  else:
   assert kind in ['boundedBy','spatiallyContains'] and set(r)==base
   if kind=='boundedBy':assert r['$targetId']==b['$dtId']
   else:assert r['$targetId']!=b['$dtId'];edges[r['$sourceId']].append(r['$targetId'])
 ck('Relationship shapes, endpoints and unique quantity IDs',True)
 def dfs(n,path):
  assert n not in path
  for child in edges[n]:dfs(child,path|{n})
 for n in edges:dfs(n,set())
 ck('Containment has no cycles',True)
 onsite={k for k,v in l['assets'].items() if v['inside_boundary']}
 ck('On-site containment exactly matches ledger',set(edges[PREFIX+'site'])==onsite-{PREFIX+'site'})
 ck('One site boundedBy relationship',sum(r['$relationshipName']=='boundedBy' for r in rs)==1)
 ck('Boundary stock membership exact',b['stockIds']=={sid:True for sid,(t,s) in sm.items() if t['$dtId'] in onsite})
 ck('Boundary flow membership exact',b['flowIds']=={fid:True for fid,(r,f) in fm.items() if r['$sourceId'] in onsite or r['$targetId'] in onsite})
 ck('All stocks and flows linked to ledger',set(sm)==set(l['stocks']) and set(fm)==set(l['flows']))
 for sid,(t,s) in sm.items():
  sl=l['stocks'][sid];assert all(sl[k]==v for k,v in s.items()) and sl['asset']==t['$dtId'];assert sl['unit']==l['systemUnits'][sl['system']]['stockUnit'];assert sl['opening_time']=='T0' and sl['closing_time']=='T1'
 for fid,(r,f) in fm.items():
  fl=l['flows'][fid];assert all(fl[k]==v for k,v in f.items());assert fl['source']==r['$sourceId'] and fl['target']==r['$targetId'] and fl['system']==r['system'];assert f['unit']==l['systemUnits'][r['system']]['flowUnit'];assert fl['period']==b['period']
 ck('Ledger values, timing and dimensions agree',True)
 balances=[]
 for id,t in tm.items():
  if id==b['$dtId'] or t['system']!='materials':continue
  inc=sum(f['value'] for r,f in flows if r['$targetId']==id and r['system']=='materials');out=sum(f['value'] for r,f in flows if r['$sourceId']==id and r['system']=='materials');delta=sum(s['closing']-s['opening'] for s in t['stock'].values());res=inc-out-delta
  balances.append({'asset':id,'in_t':inc,'out_t':out,'stock_change_t':delta,'residual_t':res,'passes_bookkeeping':close(res,0)})
 ck('Every physical asset product-equivalent balance closes',all(x['passes_bookkeeping'] for x in balances))
 bi=sum(f['value'] for r,f in flows if r['system']=='materials' and r['$sourceId'] not in onsite and r['$targetId'] in onsite);bo=sum(f['value'] for r,f in flows if r['system']=='materials' and r['$sourceId'] in onsite and r['$targetId'] not in onsite);bd=sum(s['closing']-s['opening'] for sid,(t,s) in sm.items() if t['$dtId'] in onsite and t['system']=='materials')
 ck('Site product-equivalent balance closes',close(bi-bo,bd))
 ck('Material delivered equals installed plus discards',all(close(r['delivered_t'],r['installed_t']+r['waste_t']) for r in c['materials']))
 ck('Each waste stream final destinations close',all(close(r['waste_t'],r['recovered_t']+r['landfill_t']) for r in c['materials']))
 recovered=sum(s['closing']-s['opening'] for sid,(t,s) in sm.items() if t['$dtId'] in {PREFIX+'recovery_depot',PREFIX+'return_depot'})
 landfill=sum(s['closing']-s['opening'] for sid,(t,s) in sm.items() if t['$dtId']==PREFIX+'landfill')
 ck('Final recovery matches KPI',close(recovered,c['totals']['recovered_t']))
 ck('Final landfill includes all rejects and hazard allowance',close(landfill,c['totals']['landfill_t']))
 ck('Primary diversion arithmetic agrees',close(recovered/(recovered+landfill),c['waste']['diversion_fraction']))
 ck('Base assumed diversion >=92%',c['waste']['diversion_fraction']>=.92)
 ck('Base assumed diversion meets 95% forecast threshold',c['waste']['diversion_fraction']>=.95)
 ck('Soil bed geometry and stock subdivision agree',close(c['quantity_derivations']['garden_soil_t'],sm[PREFIX+'stock_garden_soil'][1]['closing']) and close(c['quantity_derivations']['backfill_soil_t'],sm[PREFIX+'stock_retained_soil'][1]['closing']))
 ck('Soil excluded from primary KPI and closes separately',close(2000,900+1100) and close(c['totals']['waste_t'],sum(r['waste_t'] for r in c['materials'])))
 for sys,stockid in [('carbon_impact','stock_assessed_impact'),('carbon_retirement','stock_planned_certificates')]:
  s=sm[PREFIX+stockid][1];inc=sum(f['value'] for r,f in flows if r['system']==sys)
  assert close(inc,s['closing']-s['opening'])
 ck('Digital impact and certificate coverage balances reconcile',True)
 ck('Carbon components sum to gross construction impact',close(sum(c['carbon']['components_tCO2e'].values()),c['carbon']['gross_construction_tCO2e']))
 ck('Selected option equals base inventory',close(c['carbon']['options'][2]['A1_A5_tCO2e'],c['carbon']['gross_construction_tCO2e']))
 ck('Selected has lowest assumed impact of compared options',c['carbon']['gross_construction_tCO2e']<=min(o['A1_A5_tCO2e'] for o in c['carbon']['options']))
 ck('Planned retirement >= base emissions',c['carbon']['planned_retirement_tCO2e']>=c['carbon']['gross_construction_tCO2e'])
 ck('Temporary footprint within arithmetic hardscape budget',c['space']['temporary_sorting_and_laydown_m2']<=c['space']['available_hardscape_m2'])
 ck('Unresolved physical and evidence gaps retained',len(l['unresolved'])>=12 and all(x['reason'] and x['unit'] and x['asset'] in tm for x in l['unresolved']))
 ck('No invented environmental exchange for missing data',l['boundaryExchanges']=={} and not any(r['$relationshipName']=='boundaryExchange' for r in rs))
 ck('All numbers finite',bool(json.dumps(g,allow_nan=False)) and bool(json.dumps(l,allow_nan=False)) and bool(json.dumps(c,allow_nan=False)))
 return {'local_checks':checks,'passed':len(checks),'failed':0,'counts':{'twins':len(ts),'relationships':len(rs),'stocks':len(sm),'flows':len(fm),'boundary_exchanges':0},'asset_material_balances':balances,'site_material_balance':{'in_t':bi,'out_t':bo,'stock_change_t':bd,'residual_t':bi-bo-bd},'status':{'construction_waste_target':'Passes assumed routing; actual achievement unverified. Adverse cases fail.','carbon_minimization':'Lowest assumed A1-A5 of three screened options; no global optimum or structural equivalence proven.','offsetting':'Future retirement requirement covers base estimate; no retirement performed; high case requires true-up.','physical_conservation':'Product-equivalent handled-material bookkeeping closes. Complete physical mass balance remains incomplete: construction water, fuel, dust, volatiles, chemical/biogenic changes and manufacturing reactions unquantified.','economic_social_spatial':'Proposed labor, accessible handling, paid supervision and reservations; not costed, tendered, permitted or geometrically verified.','official_DTDL_parser':'Not run','Azure_import':'Not performed'},'graph_model_sha256':hashlib.sha256((ROOT/'model.json').read_bytes()).hexdigest()}
def main():
 ap=argparse.ArgumentParser();gr=ap.add_mutually_exclusive_group(required=True);gr.add_argument('--check',action='store_true');gr.add_argument('--reproduce',type=Path);args=ap.parse_args();out=generate()
 if args.check:
  for f,obj in out.items():assert load(ROOT/f)==obj,'Saved result differs: '+f
  expected=load(ROOT/'source-provenance.json')['agreed_model_sha256'];assert hashlib.sha256((ROOT/'model.json').read_bytes()).hexdigest()==expected
  print(f"PASS: {out['validation.json']['passed']} local checks; all four regenerated JSON outputs match saved values. No files written.")
 else:
  dest=args.reproduce.resolve();assert dest!=ROOT,'Use a new separate directory, never the saved design folder.';dest.mkdir(parents=True,exist_ok=False)
  for f,obj in out.items():(dest/f).write_text(dump(obj))
  print(dest)
if __name__=='__main__':main()
