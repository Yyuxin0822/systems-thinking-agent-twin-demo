#!/usr/bin/env python3
"""Reproduce the food concept in a NEW directory or check saved files read-only.
Python standard library only. This does not run an official DTDL parser or Azure import.
"""
import argparse, hashlib, json, math, pathlib, shutil
ROOT=pathlib.Path(__file__).resolve().parent
PREFIX='cbsr2f_'
def dump(obj): return json.dumps(obj,indent=2,allow_nan=False)+'\n'
def generate():
 d=json.loads((ROOT/'design-inputs.json').read_text()); a=d['assumptions']; h=d['inherited']; period=d['period']
 m=json.loads((ROOT/'model.json').read_text()); p=PREFIX
 annual_harvest=a['cultivated_area_m2']*a['harvest_yield_kg_m2_year']
 graded=annual_harvest*(1-a['grading_reject_fraction']); cold=graded*(1-a['cold_store_loss_fraction'])
 local=cold*(1-a['prep_trim_fraction']); demand=h['occupants']*h['occupied_days']*a['produce_portion_kg']
 imported=demand-local; eaten=demand*(1-a['plate_waste_fraction']); residues=annual_harvest*a['crop_residue_kg_per_kg_harvest']
 organics=residues+annual_harvest-graded+graded-cold+cold-local+demand-eaten
 moist=a['fresh_material_water_fraction']/1000
 irrigation=sum(h['irrigation_m3_month'])*a['irrigation_allocation_fraction']; rain=sum(h['rainfall_mm_month'])*a['cultivated_area_m2']/1000
 et=sum(a['et_mm_month'])*a['cultivated_area_m2']/1000
 drainage=rain+irrigation-et-(annual_harvest+residues)*moist
 soil_water=a['cultivated_area_m2']*a['soil_depth_m']*a['field_capacity_vol_fraction']
 available_soil=a['cultivated_area_m2']*a['soil_depth_m']*(a['field_capacity_vol_fraction']-a['wilting_vol_fraction'])
 foodE=sum(a['food_electricity_MWh_year'].values()); all_extra=h['water_electricity_MWh_year']+foodE
 energy_ratio=h['pv_generation_MWh_year']/(h['site_energy_MWh_year']+(1+h['distribution_loss_fraction'])*all_extra)
 calc={'harvest_kg_year':annual_harvest,'field_residue_kg_year':residues,'graded_food_kg_year':graded,'cold_out_kg_year':cold,'local_served_kg_year':local,'imported_ready_to_serve_kg_year':imported,'program_served_kg_year':demand,'consumed_kg_year':eaten,'organics_export_kg_year':organics,'local_served_fraction':local/demand,'local_80g_portions_year':local/a['produce_portion_kg'],'food_irrigation_m3_year':irrigation,'food_wash_m3_year':a['food_potable_water_m3_year'],'direct_rain_on_beds_m3_year':rain,'crop_et_m3_year':et,'crop_drainage_m3_year':drainage,'soil_liquid_endpoint_m3':soil_water,'readily_available_soil_water_m3':available_soil,'food_electricity_MWh_year':foodE,'water_plus_food_energy_MWh_year':all_extra,'site_services_remaining_if_allocated_MWh_year':h['site_services_MWh_year']-all_extra,'energy_ratio_if_all_water_and_food_additional':energy_ratio,'annual_labor_hours':a['garden_labor_h_week']*52+a['prep_labor_h_occupied_day']*h['occupied_days'],'yearly_site_land_m2':{'building':h['building_footprint_m2'],'canopy':h['canopy_ground_m2'],'hardscape':h['hardscape_m2'],'plant_service':h['plant_service_m2'],'garden':a['garden_reservation_m2'],'other_landscape':a['remaining_landscape_m2']}}
 monthly=[]
 for n in range(12):
  H=annual_harvest*a['harvest_fraction_month'][n]; R=residues*a['harvest_fraction_month'][n]; L=H*(1-a['grading_reject_fraction'])*(1-a['cold_store_loss_fraction'])*(1-a['prep_trim_fraction'])
  D=h['occupants']*h['occupied_days_month'][n]*a['produce_portion_kg']; P=h['rainfall_mm_month'][n]*a['cultivated_area_m2']/1000; I=h['irrigation_m3_month'][n]*a['irrigation_allocation_fraction']; E=a['et_mm_month'][n]*a['cultivated_area_m2']/1000
  monthly.append({'month':n+1,'harvest_kg':H,'local_served_kg':L,'program_served_kg':D,'import_kg':D-L,'rain_m3':P,'irrigation_m3':I,'et_m3':E,'crop_water_export_m3':(H+R)*moist,'drainage_m3':P+I-E-(H+R)*moist,'opening_soil_water_m3':soil_water,'closing_soil_water_m3':soil_water,'old_whole_irrigation_m3':h['irrigation_m3_month'][n],'remaining_landscape_irrigation_m3':h['irrigation_m3_month'][n]-I})
 calc['monthly']=monthly
 calc['yield_scenarios']=[{'yield_kg_m2_year':y,'harvest_kg_year':y*a['cultivated_area_m2'],'local_served_fraction':local/demand*y/a['harvest_yield_kg_m2_year'],'passes_local_20pct_target':local/demand*y/a['harvest_yield_kg_m2_year']>=a['local_served_fraction_target']} for y in [1.5,2,3,4]]
 calc['yield_needed_for_local_target_kg_m2_year']=a['local_served_fraction_target']*demand/a['cultivated_area_m2']/((1-a['grading_reject_fraction'])*(1-a['cold_store_loss_fraction'])*(1-a['prep_trim_fraction']))
 stress_et=a['dry_spell_et_mm_day']*a['cultivated_area_m2']/1000; deficit=stress_et-a['dry_spell_irrigation_m3_day']
 calc['dry_spell']={'days':a['dry_spell_days'],'rainfall_mm':0,'et_m3_day':stress_et,'irrigation_m3_day':a['dry_spell_irrigation_m3_day'],'days_until_available_soil_water_exhausted':available_soil/deficit,'unmet_water_m3':max(0,deficit*a['dry_spell_days']-available_soil),'passes':deficit*a['dry_spell_days']<=available_soil,'scope':'Independent dry-weather screening, not a rerun of saved cistern simulation. Crop-growth demand/yield response is uncalibrated; no extra supply credited.'}
 calc['capacity_checks']={'peak_monthly_harvest_kg':max(x['harvest_kg'] for x in monthly),'peak_harvest_day_kg':max(x['harvest_kg']/h['occupied_days_month'][i] for i,x in enumerate(monthly))*a['harvest_peak_factor'],'cold_store_capacity_kg':a['storage_capacity_kg']['cold_store'],'three_peak_harvest_days_kg':3*max(x['harvest_kg']/h['occupied_days_month'][i] for i,x in enumerate(monthly))*a['harvest_peak_factor'],'serving_day_kg':h['occupants']*a['produce_portion_kg'],'organics_design_pickup_interval_days':2,'two_average_days_organics_kg':2*organics/h['occupied_days']}
 twins=[]; rels=[]; assets={}; stocks={}; flows={}; exchanges={}
 units={'food':{'flowUnit':'kg/year','stockUnit':'kg','flowToStockFactor':1.0},'water':{'flowUnit':'m3/year','stockUnit':'m3','flowToStockFactor':1.0},'energy':{'flowUnit':'MWh/year','stockUnit':'MWh','flowToStockFactor':1.0}}
 def asset(k,label,name,role='Process',system='food',location='on-site',inside=True,capacities=None):
  i=p+k; twins.append({'$dtId':i,'$metadata':{'$model':f'dtmi:com:example:{role}Twin;2'},'name':name,'displayName':label,'system':system,'stock':{}})
  assets[i]={'displayName':label,'role':role.lower(),'location':location,'insideSpatialBoundary':location.startswith('on-site'),'insideFunctionalBoundary':inside,'capacities':capacities or {},'description':name}; return i
 def rel(k,s,t,n,**kw):
  z={'$relationshipId':p+'r_'+k,'$sourceId':p+s,'$targetId':p+t,'$relationshipName':n};z.update(kw);rels.append(z);return z
 def stock(k,assetkey,label,value,system='food',note='Matched-state endpoint assumption, not measured inventory.'):
  sid=p+'s_'+k; rec={'quantityName':label+' held in the identified asset','displayName':label,'opening':float(value),'closing':float(value),'unit':units[system]['stockUnit']}
  next(t for t in twins if t['$dtId']==p+assetkey)['stock'][sid]=rec
  stocks[sid]={'asset':p+assetkey,'system':system,**rec,'openingTime':'Y1 start','closingTime':'Y2 start','basis':note}
 def flow(k,s,t,label,value,system='food',note='Assumed base operating-year mass flow; see calculations.json.'):
  fid=p+'f_'+k; rec={'quantityName':label+' transferred between the identified assets','displayName':label,'value':float(value),'unit':units[system]['flowUnit']};r=rel(k,s,t,'flowsTo',name=label,system=system,flow={fid:rec})
  flows[fid]={'relationshipId':r['$relationshipId'],'source':p+s,'target':p+t,'system':system,**rec,'period':period,'basis':note}
 def exchange(k,t,label,value,system,direction):
  r=rel(k,'boundary',t,'boundaryExchange',direction=direction,system=system,quantityName=label,displayName=label,value=float(value),unit=units[system]['flowUnit'])
  exchanges[r['$relationshipId']]={'asset':p+t,**{k:r[k] for k in ['direction','system','quantityName','displayName','value','unit']},'period':period,'basis':'Explicit scenario or operating assumption; see design-inputs.json and calculations.json.'}
 asset('site','Campus food assets','Food-growing, preparation and collection asset assembly on the 5000 m2 campus site',capacities={'site_m2':5000,'building_floor_m2':3400})
 asset('garden','Teaching food garden','900 m2 reserved food garden assembly within existing landscape; contains crop beds, permeable paths and tool/bin area',capacities={'reservation_m2':900,'cultivated_m2':600,'path_m2':250,'tool_bin_m2':50})
 asset('crop_beds','Food beds and soil','600 m2 cultivated soil beds and living seasonal crop stands; no PV or roof displacement',capacities={'bed_m2':600,'soil_depth_m':.3,'field_soil_water_m3':soil_water,'available_soil_water_m3':available_soil})
 asset('drip_manifold','Rain-only drip manifold','Separate subsurface edible-crop drip branch before greywater mixing, with meter, isolation and moisture control',system='water',capacities={'annual_allocation_m3':irrigation,'max_monthly_m3':max(x['irrigation_m3'] for x in monthly)})
 asset('grading_bench','Harvest grading bench','Covered washable garden bench; separates field culls from food-grade harvest',capacities={'working_capacity_kg':30})
 asset('cold_store','Produce refrigerator','150 kg produce cold cabinet in the indoor food room; hold local harvest and release in small batches',capacities={'food_kg':150,'design_setpoint_C':4,'setpoint_note':'Operating assumption; crop and food-safety limits require approval.'})
 asset('prep_room','Produce preparation room','Indoor wash and portioning bench; separate potable wash supply, sanitary drain and ready-to-serve purchased produce receiving',capacities={'room_total_m2':24,'working_food_kg':60,'washwater_m3_year':15})
 asset('serving_counter','Campus produce counter','Covered collection and eating area serving one 80 g produce supplement per occupant per occupied day',role='Output',capacities={'daily_serving_kg':24,'people':300,'occupied_days':250})
 asset('organics_bins','Sealed organics bins','100 kg combined lidded washable bins for food and crop residues; contracted collection every two occupied days',role='Output',capacities={'wet_mass_kg':100,'pickup_interval_occupied_days':2})
 asset('tool_shed','Garden tool shed','Small unheated garden tool, control and work-light assembly within 50 m2 service reservation')
 asset('produce_supplier','External produce depot','Off-site supplier of ready-to-serve produce covering supplemental-program shortfall',role='Input',location='off-site',inside=False)
 asset('organics_processor','Off-site organics plant','Off-site contracted composting or other accepted organics-processing facility; processing outputs and capacity not yet verified',role='Output',location='off-site',inside=False)
 asset('rain_branch','Existing rainwater plant','Saved water-design filtered and disinfected rain make-up train, with proposed food irrigation branch before reuse-tank blending',role='Input',system='water',location='on-site support, outside food boundary',inside=False,capacities={'saved_nonpotable_rain_m3_year':295})
 asset('potable_branch','Existing potable plant','Existing dedicated potable-rainwater network; 15 m3 of the saved 1125 m3 pantry-inclusive budget allocated to food use',role='Input',system='water',location='on-site support, outside food boundary',inside=False)
 asset('sewer','Sanitary sewer','Receiving sanitary sewer; food wastewater is excluded from greywater collection',role='Output',system='water',location='off-site',inside=False)
 asset('switchboard','Existing site switchboard','Existing energy-design switchboard; food electricity modeled once without copying upstream generation',role='Input',system='energy',location='on-site support, outside food boundary',inside=False)
 asset('reuse_tank','Existing reuse tank','Saved 10 m3 blended reuse tank; proposed rain inflow reduced to 175 m3 while greywater remains 855 m3',system='water',location='on-site support, outside food boundary',inside=False)
 asset('grey_plant','Existing greywater plant','Saved greywater treatment plant, unchanged 855 m3/year product to reuse',role='Input',system='water',location='on-site support, outside food boundary',inside=False)
 asset('other_nonpot_fixtures','Existing WC and cleaning','Saved toilet and controlled-access cleaning fixture assemblies supplied from blended reuse',role='Output',system='water',location='on-site support, outside food boundary',inside=False)
 asset('other_landscape','Other landscape planting','Remaining nonfood planting within the saved landscape reservation, using 30 m3/year supplementary irrigation',role='Output',system='water',location='on-site support, outside food boundary',inside=False)
 asset('other_potable_fixtures','Other potable fixtures','Saved nonfood potable fixture assembly using the remaining 1110 m3/year allocation',role='Output',system='water',location='on-site support, outside food boundary',inside=False)
 rel('site_boundary','site','boundary','boundedBy')
 for k in ['garden','cold_store','prep_room','serving_counter','rain_branch','potable_branch','switchboard','reuse_tank','grey_plant','other_nonpot_fixtures','other_landscape','other_potable_fixtures']:rel('contains_'+k,'site',k,'spatiallyContains')
 for k in ['crop_beds','drip_manifold','grading_bench','organics_bins','tool_shed']:rel('contains_'+k,'garden',k,'spatiallyContains')
 stock('standing_biomass','crop_beds','Standing crop biomass',a['crop_biomass_endpoint_kg'],note='Assumed 40 kg fresh living crop biomass at matching crop-stage endpoints; not growing area or annual harvest.')
 stock('bed_water','crop_beds','Soil and crop water',soil_water+a['crop_biomass_endpoint_kg']*moist,'water','54 m3 soil water plus 0.036 m3 moisture in standing crop biomass; illustrative monthly bucket, not field measurements.')
 for k,v in a['endpoint_food_kg'].items():
  stock(k,k,'Held '+k.replace('_',' '),v)
  stock(k+'_moisture',k,'Food water '+k.replace('_',' '),v*moist,'water','Moisture component of the same fresh material stock; do not add to wet-mass stock as an independent material.')
 food_flows=[('harvest','crop_beds','grading_bench','Gross edible harvest',annual_harvest),('field_residue','crop_beds','organics_bins','Crop residues',residues),('graded','grading_bench','cold_store','Graded harvest',graded),('culls','grading_bench','organics_bins','Grading culls',annual_harvest-graded),('cold_out','cold_store','prep_room','Harvest to preparation',cold),('spoilage','cold_store','organics_bins','Storage spoilage',graded-cold),('local_served','prep_room','serving_counter','Local prepared produce',local),('imports','produce_supplier','prep_room','Purchased ready produce',imported),('import_served','prep_room','serving_counter','Purchased portions',imported),('trim','prep_room','organics_bins','Preparation trimmings',cold-local),('plate_waste','serving_counter','organics_bins','Uneaten produce',demand-eaten),('organics_export','organics_bins','organics_processor','Organics collected',organics)]
 for k,s,t,label,v in food_flows:
  flow(k,s,t,label,v)
  flow(k+'_moisture',s,t,'Water: '+label.lower(),v*moist,'water','90 percent water by fresh mass, density 1000 kg/m3. Component accounting of the same food transfer, not extra water or added wet mass.')
 exchange('ingested','serving_counter','Produce ingested',eaten,'food','outflow')
 exchange('ingested_moisture','serving_counter','Ingested food water',eaten*moist,'water','outflow')
 flow('rain_to_reuse','rain_branch','reuse_tank','Rain remaining for reuse',175,'water','Proposed food-interface rerouting of saved 295 m3/year rain product: 120 food plus 175 reuse. Both endpoints are outside food functional accounting.')
 flow('grey_to_reuse','grey_plant','reuse_tank','Recycled greywater',855,'water','Unchanged saved-water interface; supporting transfer outside food functional accounting.')
 flow('reuse_to_WC','reuse_tank','other_nonpot_fixtures','Water to toilets',900,'water','Unchanged saved-water interface; supporting transfer outside food functional accounting.')
 flow('reuse_to_cleaning','reuse_tank','other_nonpot_fixtures','Water to cleaning',100,'water','Unchanged saved-water interface; supporting transfer outside food functional accounting.')
 flow('reuse_to_landscape','reuse_tank','other_landscape','Other landscape irrigation',30,'water','Remaining 20 percent of saved 150 m3/year irrigation allocation; outside food functional accounting.')
 flow('other_potable','potable_branch','other_potable_fixtures','Other potable allocation',1110,'water','Remaining potable allowance after 15 m3/year food-contact use; not additional demand.')
 flow('irrigation_supply','rain_branch','drip_manifold','Rain irrigation supplied',irrigation,'water','Reallocation within saved 150 m3/year landscape irrigation budget; no extra capture or cistern capacity credited.')
 flow('irrigation_beds','drip_manifold','crop_beds','Rainwater drip applied',irrigation,'water')
 flow('washwater','potable_branch','prep_room','Potable food washwater',a['food_potable_water_m3_year'],'water','Subset of inherited 1125 m3/year potable allowance, not additional demand.')
 flow('wash_sewer','prep_room','sewer','Food washwater to sewer',a['food_potable_water_m3_year']*a['washwater_sewer_fraction'],'water')
 exchange('wash_evap','prep_room','Washwater evaporation',a['food_potable_water_m3_year']*(1-a['washwater_sewer_fraction']),'water','outflow')
 exchange('rain','crop_beds','Rain on cultivated beds',rain,'water','inflow')
 exchange('crop_et','crop_beds','Crop evapotranspiration',et,'water','outflow')
 exchange('drainage','crop_beds','Bed drainage and runoff',drainage,'water','outflow')
 for k,v in a['food_electricity_MWh_year'].items():
  flow('power_'+k,'switchboard',k,'Power to '+k.replace('_',' '),v,'energy')
  exchange('power_heat_'+k,k,'Electrical heat '+k.replace('_',' '),v,'energy','outflow')
 boundary={'$dtId':p+'boundary','$metadata':{'$model':'dtmi:com:example:SpatiotemporalBoundary;2'},'spaceExtent':'Food-growing, handling and collection assets on the 5000 m2 campus site. Existing upstream water and electrical assets are on-site support outside this functional boundary. External food and organics depots and sewer are off-site. Soil hydrology covers cultivated 600 m2 only.','period':period,'isEnvironment':True,'stockIds':{s:True for s,v in stocks.items() if assets[v['asset']]['insideSpatialBoundary']},'flowIds':{f:True for f,v in flows.items() if assets[v['source']]['insideSpatialBoundary'] or assets[v['target']]['insideSpatialBoundary']},'boundarySystemDefinition':{'food':units['food']}}
 twins.append(boundary)
 unresolved=[]
 def unknown(k,asset,direction,system,quantity,unit,reason,check):unresolved.append({'id':p+'u_'+k,'asset':p+asset,'direction':direction,'system':system,'quantity':quantity,'unit':unit,'reason':reason,'affectedCheck':check})
 unknown('biology','crop_beds','inflow/outflow','food','Photosynthesis, respiration, dry matter, seed inputs and decomposition','kg/year','Harvest plus residues requires 2400 kg/year net fresh biomass formation. Its carbon, mineral and gas transfers are not measured or stoichiometrically modeled; this derived formation is not a fabricated external food inflow.','Physical crop and whole-food mass conservation remains incomplete; postharvest mass accounting is complete.')
 unknown('nutrients','crop_beds','inflow/outflow','nutrient','Soil nutrient inventories, nutrient amendment, uptake and leaching','kg/year','Soil tests, crop nutrient concentrations and approved amendment product are absent. No zero nutrient input, compost-return benefit or closed nutrient loop is claimed.','Soil fertility and nutrient loss checks incomplete; ledger extension required for nutrient-specific units when known.')
 unknown('construction','garden','inflow','material','Growing-medium, irrigation hardware, refrigerator and structural material inventories','kg','No surveyed soil depth, construction specification or bill of materials. Quantified soil depth is a hydrology scenario, not a procurement quantity.','Embodied material and lifecycle impact incomplete.')
 unknown('yield','crop_beds','outflow','food','Actual edible crop yield and quality','kg/year','3 kg/m2/year is a concept assumption. Location, shading, soil, pests, cultivar, operator performance and measured harvest data are absent.','Actual 20 percent local-produce target unverified; low-yield scenarios fail.')
 unknown('water_reliability','crop_beds','inflow/outflow','water','Actual root-zone moisture, evapotranspiration and dry-period irrigation demand','m3/year','Monthly synthetic rainfall and ET cannot establish daily crop viability. Drainage is a water-balance residual, not infiltration or stormwater simulation.','90-day crop dry-screen fails; actual irrigation reliability unresolved.')
 unknown('water_interfaces','potable_branch','inflow','water','Verified pantry allocation and approved irrigation branch','m3/year','15 m3 washwater must fit the saved pantry-inclusive potable allowance; rain-only branch must be built before reuse blending. Existing treatment permissions/quality remain unresolved.','No increase in annual design water demand is arithmetic, not source-quality or plumbing approval.')
 unknown('refrigeration','cold_store','inflow/outflow','energy','Food enthalpy, ambient heat gains and rejected refrigeration heat','MWh/year','Graph closes only incremental electric-energy dissipation. Full refrigeration thermodynamic duty and peak power have not been calculated.','Full cold-system thermal balance and resilience incomplete.')
 unknown('food_safety','prep_room','inflow/outflow','food','Food safety performance and permissible handling program','not_quantified','No jurisdiction, hazard analysis, source sampling or operator plan; crop/soil/water suitability and cold chain need competent review.','No food-service or irrigation-safety approval claimed.')
 unknown('organics_contract','organics_processor','outflow','food','Off-site processing products, emissions and recovered nutrients','kg/year','A receiving contract, recovery efficiency and contamination limits are absent; only collected wet mass is modeled.','No verified diversion-rate, fertilizer return or carbon benefit claimed.')
 unknown('whole_diet','serving_counter','inflow','food','Other meals and whole-diet calorie and protein supply','kg/year','Quantified service is an 80 g produce supplement only; menu and complete campus food program are unknown.','No complete nutritional adequacy or food-self-sufficiency claim.')
 unknown('finance','garden','inflow','finance','Capital, operations and staffing budget','currency/year','1124 labor hours/year, purchased produce and maintenance need funding; prices and local currency are unspecified.','Economic affordability and procurement feasibility untested.')
 ledger={'designId':d['design_id'],'period':period,'inputPolicy':d['input_policy'],'sourceCommits':{'energy':d['source_energy_commit'],'water':d['source_water_commit']},'designStage':'Assumption-based supplemental produce concept; not an engineered or commissioned food service.','boundary':boundary['spaceExtent'],'boundarySelectionPolicy':'Graph stockIds and flowIds select the physical on-site boundary, including supporting utility flows with at least one on-site endpoint. insideSpatialBoundary identifies this export membership. insideFunctionalBoundary separately selects the food-process accounting subset used in the reported balances; it does not exclude supporting on-site transfers from the graph boundary indexes.','systemUnits':units,'quantityConvention':'food is wet mass of crop and food material, including separately labeled nonedible residues. water includes the moisture component of those same transfers; never add food wet mass and embedded water as independent material. All base transfers are annual totals; opening/closing inventories use the same cycle endpoints.','assets':assets,'stocks':stocks,'flows':flows,'boundaryExchanges':exchanges,'unresolved':unresolved,'schemaLimitations':['Agreed DTDL lacks per-stock system and time, capacities, evidence and uncertainty fields; these are in this ledger keyed by the exact graph ID. No undeclared graph properties are added.','Biological transformations are not flows between assets. Net fresh biomass formation is a derived production requirement, recorded as unresolved physical conservation rather than disguised as an environmental inflow. Nutrient and material records must be added after quantities are defensible.','Subannual states and alternative scenarios are not simultaneous annual flows. Monthly calculations correspond to annual graph IDs by the links below.'],'subannualAndScenarioLinks':{'monthly.harvest_kg':p+'f_harvest','monthly.local_served_kg':p+'f_local_served','monthly.import_kg':p+'f_imports','monthly.rain_m3':p+'r_rain','monthly.irrigation_m3':p+'f_irrigation_beds','monthly.et_m3':p+'r_crop_et','monthly.drainage_m3':p+'r_drainage','monthly.opening_soil_water_m3':p+'s_bed_water','monthly.closing_soil_water_m3':p+'s_bed_water','soil_stock_note':'Monthly soil-only states exclude 0.036 m3 of crop moisture included in graph bed-water stock. Both endpoints match.','yield_scenarios':'Alternative values affecting harvest and its downstream transfers; not extra base graph transfers.','dry_spell':'Alternative crop-water stress test; not an operating claim for the base graph.'},'assumptions':a,'inherited':h,'operatingRules':d['operating_rules'],'sourceAssetAliases':{p+'rain_branch':'cbsr2w_nonpotable_plant',p+'potable_branch':'cbsr2w_potable_tank',p+'reuse_tank':'cbsr2w_reuse_tank',p+'grey_plant':'cbsr2w_grey_plant',p+'other_nonpot_fixtures':['cbsr2w_toilets','cbsr2w_cleaning'],p+'other_landscape':'part of cbsr2w_landscape',p+'other_potable_fixtures':'nonfood part of cbsr2w_fixtures',p+'switchboard':'cbsr2w_switchboard; same underlying saved energy source'},'evidence':['Human request and same-case preceding prompts plus frozen saved energy/water designs. All new numerical performance inputs are assumptions.','Microsoft Learn current Explorer import/export workflow and DTDL v2 support checked; no external agricultural design values used.'],'targets':{'reserved_food_land_m2':900,'net_cultivated_m2':600,'local_produce_fraction':.2,'municipal_routine_water_m3':0,'inherited_energy_generation_ratio_min':1.05},'coupling':{'food_irrigation_reallocated_m3':120,'other_landscape_m3':30,'rain_makeup_to_reuse_m3':175,'grey_reuse_m3':855,'reuse_to_WC_cleaning_other_landscape_m3':1030,'food_potable_allocation_m3':15,'remaining_potable_other_use_m3':1110,'food_wash_sewer_subset_of_saved_112_5_m3':14.25,'food_wash_evap_subset_of_saved_112_5_m3':0.75,'saved_file_mutation':'None. Proposed connections and budget allocation are documented only in this food design.','double_counting_rule':'Water and energy graph upstream assets are aliases to saved assets, not new supply. Do not add the food allocation to the already-budgeted water demand; energy sensitivity conservatively treats all water and food electricity as additional.'}}
 for i,v in assets.items():
  v['receives']=[k for k,x in flows.items() if x['target']==i]+[k for k,x in exchanges.items() if x['asset']==i and x['direction']=='inflow']
  v['releases']=[k for k,x in flows.items() if x['source']==i]+[k for k,x in exchanges.items() if x['asset']==i and x['direction']=='outflow']
  v['accumulates']=[k for k,x in stocks.items() if x['asset']==i]
  v['transforms']='See incident quantities and unresolved physical-process records; outputs do not by themselves prove physical conversion efficiency.'
 graph={'digitalTwinsFileInfo':{'fileVersion':'1.0.0'},'digitalTwinsModels':m,'digitalTwinsGraph':{'digitalTwins':twins,'relationships':rels}}
 validation=validate(graph,ledger,calc,d,m)
 return {'graph.json':graph,'ledger.json':ledger,'calculations.json':calc,'validation.json':validation}

def validate(g,l,c,d,m):
 checks=[]
 def ck(name,ok,detail=''):checks.append({'check':name,'passes':bool(ok),'detail':detail})
 T=g['digitalTwinsGraph']['digitalTwins']; R=g['digitalTwinsGraph']['relationships']; ids=[x['$dtId'] for x in T]; byid={x['$dtId']:x for x in T}; rid=[x['$relationshipId'] for x in R]; models={x['@id']:x for x in m}; b=byid[PREFIX+'boundary']; A=l['assets']; units=l['systemUnits']; tol=1e-8
 ck('Explorer envelope',set(g)=={'digitalTwinsFileInfo','digitalTwinsModels','digitalTwinsGraph'} and g['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'})
 ck('Embedded agreed models',g['digitalTwinsModels']==m and len(m)==5)
 ck('Unique twin and relationship IDs',len(ids)==len(set(ids)) and len(rid)==len(set(rid)))
 ck('Exact declared model references',all(t['$metadata']['$model'] in models for t in T))
 ck('Boundary only food system',set(b['boundarySystemDefinition'])=={'food'} and b['isEnvironment'] is True)
 ck('Relationship endpoint existence',all(r['$sourceId'] in byid and r['$targetId'] in byid for r in R))
 def finite(x):
  if isinstance(x,float):return math.isfinite(x)
  if isinstance(x,dict):return all(finite(v) for v in x.values())
  if isinstance(x,list):return all(finite(v) for v in x)
  return True
 ck('Finite numeric values',finite(g) and finite(l) and finite(c))
 labels=[x['displayName'] for x in T if 'displayName' in x]+[x['displayName'] for x in l['stocks'].values()]+[x['displayName'] for x in l['flows'].values()]+[x['displayName'] for x in l['boundaryExchanges'].values()]
 ck('All asset and quantity labels 1 to 30 characters',all(1<=len(x)<=30 for x in labels),'; '.join(x for x in labels if len(x)>30))
 stockids=[s for t in T for s in t.get('stock',{})]; flowids=[f for r in R for f in r.get('flow',{})]
 ck('Globally unique stock and flow IDs',len(stockids+flowids)==len(set(stockids+flowids)))
 ck('Stock ledger complete',set(stockids)==set(l['stocks']))
 ck('Flow ledger complete',set(flowids)==set(l['flows']))
 ck('Exchange ledger complete',{r['$relationshipId'] for r in R if r['$relationshipName']=='boundaryExchange'}==set(l['boundaryExchanges']))
 ck('Stock spatial-boundary membership',b['stockIds']=={s:True for s,x in l['stocks'].items() if A[x['asset']]['insideSpatialBoundary']})
 ck('Flow spatial-boundary membership',b['flowIds']=={f:True for f,x in l['flows'].items() if A[x['source']]['insideSpatialBoundary'] or A[x['target']]['insideSpatialBoundary']})
 def model_contents(mid):
  z=models[mid]; arr=list(z.get('contents',[])); parent=z.get('extends');return (model_contents(parent) if parent else [])+arr
 shape=True; agreement=True; dimensions=True
 schemas={s['@id']:s for z in m for s in z.get('schemas',[])}
 def conforms(value,schema):
  if isinstance(schema,str):
   if schema=='string':return isinstance(value,str)
   if schema=='boolean':return isinstance(value,bool)
   if schema=='double':return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value)
   return conforms(value,schemas[schema])
  typ=schema['@type']
  if typ=='Map':return isinstance(value,dict) and all(isinstance(k,str) and conforms(v,schema['mapValue']['schema']) for k,v in value.items())
  if typ=='Object':return isinstance(value,dict) and set(value)=={f['name'] for f in schema['fields']} and all(conforms(value[f['name']],f['schema']) for f in schema['fields'])
  if typ=='Enum':return value in [e['enumValue'] for e in schema['enumValues']]
  return False
 for t in T:
  contents=model_contents(t['$metadata']['$model']); props={z['name']:z for z in contents if z['@type']=='Property'}
  shape &= set(t)=={'$dtId','$metadata'}|set(props) and all(conforms(t[k],x['schema']) for k,x in props.items())
  for k,x in t.get('stock',{}).items():
   agreement &= all(l['stocks'][k][a]==v for a,v in x.items());dimensions &= x['unit']==units[l['stocks'][k]['system']]['stockUnit']
 for r in R:
  contents=model_contents(byid[r['$sourceId']]['$metadata']['$model']); allowed={z['name']:z for z in contents if z['@type']=='Relationship'}
  if r['$relationshipName'] not in allowed:shape=False;continue
  spec=allowed[r['$relationshipName']]; props={z['name']:z for z in spec.get('properties',[])}
  shape &= set(r)=={'$relationshipId','$sourceId','$targetId','$relationshipName'}|set(props) and all(conforms(r[k],v['schema']) for k,v in props.items())
  target=byid[r['$targetId']]['$metadata']['$model'];shape &= target==spec['target'] or models[target].get('extends')==spec['target']
  for k,x in r.get('flow',{}).items():
   agreement &= all(l['flows'][k][a]==v for a,v in x.items()); dimensions &= x['unit']==units[r['system']]['flowUnit']
  if r['$relationshipName']=='boundaryExchange':
   agreement &= all(l['boundaryExchanges'][r['$relationshipId']][k]==r[k] for k in ['displayName','quantityName','value','unit','direction','system']); dimensions &= r['unit']==units[r['system']]['flowUnit']
 ck('Declared and inherited schema types; no extra properties',shape)
 ck('Graph values equal ledger values',agreement)
 ck('Dimensions and conversion factors',dimensions and all(v['flowToStockFactor']==1 for v in units.values()))
 children={i:[] for i in ids}
 for r in R:
  if r['$relationshipName']=='spatiallyContains':children[r['$sourceId']].append(r['$targetId'])
 def acyclic(i,seen):return i not in seen and all(acyclic(j,seen|{i}) for j in children[i])
 ck('No containment cycles',all(acyclic(i,set()) for i in ids))
 ck('One site boundary link',sum(r['$relationshipName']=='boundedBy' and r['$sourceId']==PREFIX+'site' for r in R)==1)
 ck('Populated stocks and flows',len(stockids)>0 and len(flowids)>0 and all(x['value']>=0 for x in l['flows'].values()) and all(x['value']>=0 for x in l['boundaryExchanges'].values()))
 ck('Unknowns explicit, not invented zeros',len(l['unresolved'])>=10 and all('reason' in x and 'affectedCheck' in x for x in l['unresolved']))
 ck('Site area exactly 5000 m2',abs(sum(c['yearly_site_land_m2'].values())-5000)<tol)
 ck('Garden internal area and inherited landscape',d['assumptions']['cultivated_area_m2']+d['assumptions']['garden_paths_m2']+d['assumptions']['garden_tool_and_bin_area_m2']==900 and 900+d['assumptions']['remaining_landscape_m2']==1500)
 ck('Local portion target 20 percent, assumed base',c['local_served_fraction']>=.20)
 ck('Monthly local harvest does not exceed program',all(x['import_kg']>=0 for x in c['monthly']))
 ck('Monthly quantities sum to annual graph',all(abs(sum(x[mk] for x in c['monthly'])-c[ak])<tol for mk,ak in [('harvest_kg','harvest_kg_year'),('local_served_kg','local_served_kg_year'),('import_kg','imported_ready_to_serve_kg_year'),('rain_m3','direct_rain_on_beds_m3_year'),('irrigation_m3','food_irrigation_m3_year'),('et_m3','crop_et_m3_year'),('drainage_m3','crop_drainage_m3_year')]))
 ck('Monthly water budget and nonnegative drainage',all(abs(x['irrigation_m3']+x['remaining_landscape_irrigation_m3']-x['old_whole_irrigation_m3'])<tol and x['drainage_m3']>=0 for x in c['monthly']))
 val=lambda k:l['flows'][PREFIX+'f_'+k]['value']
 ck('Annual reuse branch conservation',abs(d['inherited']['rain_nonpotable_product_m3_year']-val('irrigation_supply')-val('rain_to_reuse'))<tol and abs(val('grey_to_reuse')+val('rain_to_reuse')-val('reuse_to_WC')-val('reuse_to_cleaning')-val('reuse_to_landscape'))<tol)
 adjacency={i:[] for i in ids}
 for x in l['flows'].values():
  if x['system']=='water':adjacency[x['source']].append(x['target'])
 def reaches(start,target,seen=None):
  seen=set() if seen is None else seen
  if start==target:return True
  if start in seen:return False
  return any(reaches(n,target,seen|{start}) for n in adjacency[start])
 ck('Rain-only edible irrigation topology',reaches(PREFIX+'rain_branch',PREFIX+'crop_beds') and not reaches(PREFIX+'grey_plant',PREFIX+'crop_beds'))
 ck('Potable allocation within saved annual budget',abs(val('washwater')+val('other_potable')-d['inherited']['potable_m3_year'])<tol)
 ck('Energy target retained, all loads additional',c['energy_ratio_if_all_water_and_food_additional']>=1.05)
 ck('Three peak harvest days fit cold storage',c['capacity_checks']['three_peak_harvest_days_kg']<=150)
 ck('Peak grading bench and serving counter',c['capacity_checks']['peak_harvest_day_kg']<=30 and c['capacity_checks']['serving_day_kg']<=30)
 ck('Two average organics days fit bins',c['capacity_checks']['two_average_days_organics_kg']<=100,'Seasonal peaks require collection scheduling; average check is not a guarantee.')
 balances=[]
 for i,v in A.items():
  if not v['insideFunctionalBoundary']:continue
  for sy in units:
   ins=sum(x['value'] for x in l['flows'].values() if x['target']==i and x['system']==sy)+sum(x['value'] for x in l['boundaryExchanges'].values() if x['asset']==i and x['direction']=='inflow' and x['system']==sy)
   outs=sum(x['value'] for x in l['flows'].values() if x['source']==i and x['system']==sy)+sum(x['value'] for x in l['boundaryExchanges'].values() if x['asset']==i and x['direction']=='outflow' and x['system']==sy)
   delta=sum(x['closing']-x['opening'] for x in l['stocks'].values() if x['asset']==i and x['system']==sy)
   if ins or outs or any(x['asset']==i and x['system']==sy for x in l['stocks'].values()):
    incomplete=i==PREFIX+'crop_beds' and sy=='food'
    balances.append({'asset':i,'system':sy,'input':ins,'output':outs,'stock_change':delta,'raw_residual':ins-outs-delta,'unit':units[sy]['stockUnit'],'status':'incomplete biological conversion' if incomplete else ('passes assumed accounting' if abs(ins-outs-delta)<tol else 'fails'),'limitation':'Unresolved formation of 2400 kg fresh biomass; not a physical food inflow.' if incomplete else ('Water conservation is a synthetic assumed bucket/embedded-moisture check.' if sy=='water' else ('Incremental electrical dissipation only, not full refrigeration thermodynamics.' if sy=='energy' else 'Postharvest fresh-mass bookkeeping only.'))})
 boundary_balances=[]
 for sy in units:
  ins=sum(x['value'] for x in l['flows'].values() if x['system']==sy and not A[x['source']]['insideFunctionalBoundary'] and A[x['target']]['insideFunctionalBoundary'])+sum(x['value'] for x in l['boundaryExchanges'].values() if x['system']==sy and x['direction']=='inflow')
  outs=sum(x['value'] for x in l['flows'].values() if x['system']==sy and A[x['source']]['insideFunctionalBoundary'] and not A[x['target']]['insideFunctionalBoundary'])+sum(x['value'] for x in l['boundaryExchanges'].values() if x['system']==sy and x['direction']=='outflow')
  delta=sum(x['closing']-x['opening'] for x in l['stocks'].values() if x['system']==sy and A[x['asset']]['insideFunctionalBoundary'])
  boundary_balances.append({'system':sy,'input':ins,'output':outs,'stock_change':delta,'raw_residual':ins-outs-delta,'unit':units[sy]['stockUnit'],'status':'incomplete biological conversion' if sy=='food' else ('passes assumed accounting' if abs(ins-outs-delta)<tol else 'fails')})
 ck('All modeled nonbiological asset balances',all(x['status']!='fails' for x in balances))
 ck('Supporting water and incremental energy boundary balances',all(x['status']!='fails' for x in boundary_balances))
 ck('Biological mass gap explicitly detected',next(x for x in boundary_balances if x['system']=='food')['raw_residual']==-2400)
 return {'local_validation_passes':all(x['passes'] for x in checks),'check_count':len(checks),'checks':checks,'asset_balances':balances,'boundary_balances':boundary_balances,'performance_tests':{'base_local_produce_fraction':{'value':c['local_served_fraction'],'target':.2,'passes_assumptions':True,'field_verified':False},'crop_90_day_dry_screen':c['dry_spell'],'low_yield_scenarios':c['yield_scenarios']},'unperformed':['Official DTDL parser','Actual Azure import','Site/soil/shade survey','Measured agricultural or rainfall model calibration','Full carbon, nutrient, material and biological mass conservation','Full refrigeration thermal simulation and peak power check','Permitting, food safety validation and costed procurement'],'scope':'Local type, map, relationship, ledger and arithmetic checks. Passes are conditional on assumptions; physical crop/whole-food mass balance is incomplete and drought crop reliability fails.'}

def main():
 ap=argparse.ArgumentParser(); x=ap.add_mutually_exclusive_group(required=True);x.add_argument('--check',action='store_true');x.add_argument('--reproduce',type=pathlib.Path);args=ap.parse_args(); outputs=generate()
 if args.check:
  for f,v in outputs.items():
   saved=json.loads((ROOT/f).read_text());assert saved==v,f+' differs from recalculation'
  assert outputs['validation.json']['local_validation_passes'],dump(outputs['validation.json']['checks'])
  print(f"PASS: {outputs['validation.json']['check_count']} local checks; saved graph, ledger, calculations and validation match. Crop mass conservation incomplete; drought test fails as reported. No saved files changed.")
 else:
  target=args.reproduce.resolve();assert target!=ROOT,'Use a separate new directory';target.mkdir(parents=True,exist_ok=False)
  for f in ['design-inputs.json','model.json','source-provenance.json']:shutil.copyfile(ROOT/f,target/f)
  for f,v in outputs.items():(target/f).write_text(dump(v))
  print('Reproduced JSON in',target)
if __name__=='__main__':main()
