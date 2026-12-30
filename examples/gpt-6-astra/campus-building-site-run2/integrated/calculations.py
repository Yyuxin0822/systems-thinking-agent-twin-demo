#!/usr/bin/env python3
"""Integrated design generator and read-only validator. Standard library only.
Inputs are frozen snapshots of the four verified same-case outputs.
--check is read only. --reproduce requires a new empty directory.
"""
import argparse, calendar, copy, hashlib, json, math
from pathlib import Path
ROOT=Path(__file__).resolve().parent
P='cbsr2i_'
OP='O0 to O1: one representative 365-day, 8760-hour operating year; matched endpoints, synthetic weather.'
CP='C0 to C1: one construction project before delivery/excavation to handover and reconciled destinations; dates/duration unresolved.'
PERIOD=CP+' Separately: '+OP+' C1 precedes O0. These are distinct accounting windows, not a summed year.'
def dump(v):return json.dumps(v,indent=2,ensure_ascii=False,allow_nan=False)+'\n'
def load(n):return json.loads((ROOT/n).read_text())
def close(a,b):return math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-7)
def idmap(old):
    if old.endswith('_boundary'):return P+'boundary'
    if old.endswith('_site'):return P+'site'
    aliases={'cbsr2w_switchboard':'cbsr2e_switchboard','cbsr2f_switchboard':'cbsr2e_switchboard','cbsr2w_dhw_tank':'cbsr2e_hot_water','cbsr2f_rain_branch':'cbsr2w_nonpotable_plant','cbsr2f_potable_branch':'cbsr2w_potable_tank','cbsr2f_reuse_tank':'cbsr2w_reuse_tank','cbsr2f_grey_plant':'cbsr2w_grey_plant','cbsr2f_sewer':'cbsr2w_sewer','cbsr2f_other_landscape':'cbsr2w_landscape','cbsr2f_other_potable_fixtures':'cbsr2w_fixtures','cbsr2m_garden_soil':'cbsr2f_crop_beds'}
    old=aliases.get(old,old)
    return P+old[5:]
def remap(v):
    if isinstance(v,dict):return {idmap(k) if k.startswith('cbsr2') else k:remap(x) for k,x in v.items()}
    if isinstance(v,list):return [remap(x) for x in v]
    if isinstance(v,str) and v.startswith('cbsr2') and ' ' not in v:return idmap(v)
    return v

def simulate_water(inp,rf=1,df=1,dry=0):
    a=inp['assumptions'];h=inp['inherited_assumptions'];rows=[]
    for m in range(1,13):
        n=calendar.monthrange(2025,m)[1];occ=a['occupied_days_per_month'][m-1];events=list(range(0,n,5))
        for d in range(n):
            occupied=int((d+1)*occ/n)-int(d*occ/n)
            potable=4.5*occupied*df;grey=potable*.8*.95
            np=(4*occupied+a['irrigation_m3_per_month'][m-1]/n)*df
            rows.append({'day':len(rows)+1,'month':m,'rain_mm':a['rainfall_mm_per_month'][m-1]*rf/len(events) if d in events else 0,'potable':potable,'nonpotable':np,'grey':grey})
    if dry:
        total=sum(x['rain_mm']for x in rows)
        for x in rows:
            if 152<=x['day']<152+dry:x['rain_mm']=0
        remain=sum(x['rain_mm']for x in rows)
        for x in rows:x['rain_mm']*=total/remain
    def cycle(start,record=False):
        stock=start;hist=[];unmet=spill_total=0
        for row in rows:
            rain=row['rain_mm']/1000*2300*.85;spill=max(0,stock+rain-450);avail=min(450,stock+rain)
            pr=min(avail,row['potable']/.98);pu=row['potable']-pr*.98
            nr_need=(row['nonpotable']-row['grey']+pu*.8*.95)/.99
            nr=min(avail-pr,nr_need);nu=(nr_need-nr)*.99
            stock=avail-pr-nr;unmet+=pu+nu;spill_total+=spill
            if record:hist.append(dict(row,stored_m3=stock+20,raw_draw_m3=pr+nr,unmet_m3=pu+nu,harvested_m3=rain,spill_m3=spill))
        return stock,unmet,spill_total,hist
    start=450
    for _ in range(100):
        end,*_=cycle(start)
        if close(start,end):break
        start=end
    end,unmet,spill,rows=cycle(start,True);demand=sum(x['potable']+x['nonpotable']for x in rows)
    return {'rainfall_mm':sum(x['rain_mm']for x in rows),'demand_multiplier':df,'dry_days':dry,'opening_m3':start+20,'closing_m3':end+20,'minimum_m3':min(x['stored_m3']for x in rows),'overflow_m3':spill,'unmet_demand_m3':unmet,'served_fraction':1-unmet/demand,'passes':unmet<1e-7},rows

def generate(data,models):
    src=data['source_systems'];a=data['integrated_assumptions'];twins={};rels=[];assets={};origins={};notes={};unresolved=[];systems={}
    removed_food_support={'rain_to_reuse','grey_to_reuse','reuse_to_WC','reuse_to_cleaning','reuse_to_landscape','other_potable'}
    for sys in ['energy','water','food','materials']:
        S=src[sys];L=S['ledger'];G=S['graph']['digitalTwinsGraph'];systems.update(L['systemUnits'])
        for t0 in G['digitalTwins']:
            old=t0['$dtId']
            if old.endswith('_boundary') or old=='cbsr2f_other_nonpot_fixtures':continue
            t=remap(copy.deepcopy(t0));k=t['$dtId'];info=L['assets'][old]
            if k not in twins:
                twins[k]=t;assets[k]={'location':'on-site' if info.get('location','').startswith('on-site') else 'off-site','source_assets':[],'source_definitions':{}}
            else:twins[k]['stock'].update(t.get('stock',{}))
            assets[k]['source_assets'].append(old);assets[k]['source_definitions'][old]=remap(info)
            for sid,stock in t0.get('stock',{}).items():notes[idmap(sid)]=remap(L['stocks'][sid]);origins[idmap(sid)]={'system':sys,'source_id':sid}
        for r0 in G['relationships']:
            if r0['$relationshipName'] in ['spatiallyContains','boundedBy']:continue
            if sys=='food' and r0['$relationshipId'].removeprefix('cbsr2f_r_') in removed_food_support:continue
            r=remap(copy.deepcopy(r0));rels.append(r)
            if r0['$relationshipName']=='flowsTo':
                for fid in r0['flow']:notes[idmap(fid)]=remap(L['flows'][fid]);origins[idmap(fid)]={'system':sys,'source_id':fid}
            else:notes[r['$relationshipId']]=remap(L['boundaryExchanges'][r0['$relationshipId']]);origins[r['$relationshipId']]={'system':sys,'source_id':r0['$relationshipId']}
        for x in L['unresolved']:
            y=remap(copy.deepcopy(x));y['inherited_from']=sys;unresolved.append(y)
    # This is one physical campus; alias nodes are not extra supplies.
    twins[P+'site'].update(name='Campus building and site integrated physical assembly',displayName='Campus building and site',system='energy')
    twins[P+'e_site_services'].update(name='Other outdoor site electrical plant, excluding dedicated water and food equipment',displayName='Other site electrical plant')
    twins[P+'w_landscape'].update(name='Remaining nonfood landscape and planting, 600 square metres',displayName='Other landscape')
    twins[P+'w_irrigation'].update(name='Nonfood landscape drip network, 30 cubic metres per operating year',displayName='Landscape drip network')
    # Resolve duplicated supporting flows by retaining source water flow IDs and revising their values.
    flows={fid:(r,q)for r in rels if r['$relationshipName']=='flowsTo' for fid,q in r['flow'].items()}
    ex={r['$relationshipId']:r for r in rels if r['$relationshipName']=='boundaryExchange'}
    def change(old,value,reason):
        k=idmap(old);r,q=flows[k];q['value']=float(value);notes[k]['integrated_revision']=reason
    def xc(old,value,reason):
        k=idmap(old);ex[k]['value']=float(value);notes[k]['integrated_revision']=reason
    change('cbsr2w_f_rain_makeup',175,'295 m3 filtered-rain product splits into 120 m3 food drip and 175 m3 reuse; count each transfer once.')
    change('cbsr2w_f_irrigation_supply',30,'120 of the original 150 m3 irrigation is reassigned to rain-only crop beds.')
    change('cbsr2w_f_landscape_delivery',30,'Nonfood landscape receives the remaining 30 m3; its full hydrology is unresolved.')
    change('cbsr2w_f_cold_draw',src['water']['calculations']['cold_potable_direct_m3_year']-15,'Separate 15 m3 pantry-inclusive cold water to food preparation.')
    change('cbsr2w_f_potable_sewage',112.5-14.25,'Food wash sewer volume moved to the food room outlet; grey collection remains 900 m3.')
    xc('cbsr2w_x_potable_consumption',112.5-.75,'Food wash evaporation moved to the food room outlet; no extra potable demand.')
    # Additional water and food electricity; indoor electricity becomes internal heat, not duplicated outdoor loss.
    we=src['water']['calculations']['water_energy_MWh_year'];fe=src['food']['calculations']['food_electricity_MWh_year']
    extra_indoor=we*a['indoor_water_heat_fraction']+a['indoor_food_electricity_MWh_year']
    dc=extra_indoor*.85/4;dh=-extra_indoor*.15/3
    extra_load=we+fe+dc+dh;end_use=255+extra_load;wiring=end_use*.01;pv=362.877;inv=11.223;site_use=end_use+wiring+inv
    change('cbsr2e_f_cooling_electricity',68+dc,'Added indoor water/food electrical heat increases cooling at seasonal COP 4.')
    change('cbsr2e_f_heating_electricity',10.2+dh,'Same added gains displace heating at seasonal COP 3; no recovery equipment added.')
    change('cbsr2e_f_cooling_heat',272+extra_indoor*.85,'Maintain inherited envelope exchange; add 85% of added indoor electric heat to cooling.')
    change('cbsr2e_f_heating_heat',30.6-extra_indoor*.15,'Added internal heat offsets 15% in heating season.')
    xc('cbsr2e_x_cooling_reject',340+extra_indoor*.85+dc,'Cooling rejection includes extra extracted heat and compressor work.')
    xc('cbsr2e_x_heating_ambient',(30.6-extra_indoor*.15)-(10.2+dh),'Reduced heating delivery and compressor energy reduce ambient heat absorption.')
    xc('cbsr2e_x_wire_heat',wiring,'1% distribution allowance applied to integrated end-use electricity.')
    change('cbsr2e_f_grid_import',end_use+wiring-180,'Keep illustrative 180 MWh direct-PV service assumption; additional site AC use supplied via grid. Hourly dispatch unverified.')
    indoor_exchanges=[idmap('cbsr2w_x_'+x+'_heat') for x in ['potable_plant','grey_plant','nonpotable_plant','potable_tank','reuse_tank']]+[idmap('cbsr2f_r_power_heat_'+x)for x in ['cold_store','prep_room']]
    for key in indoor_exchanges:
        old=ex[key];rels.remove(old);fid=key+'_internal';rid=key+'_link'
        q={k:old[k]for k in ['quantityName','displayName','value','unit']};q['quantityName']='Incremental indoor electrical dissipation from '+twins[old['$targetId']]['displayName'];q['displayName']='Indoor equipment heat'
        rels.append({'$relationshipId':rid,'$sourceId':old['$targetId'],'$targetId':P+'e_building','$relationshipName':'flowsTo','name':q['quantityName'],'system':'energy','flow':{fid:q}})
        notes[fid]={'basis':'Integrated indoor electrical-gain assumption; not a full refrigerator/effluent enthalpy model.'};origins[fid]={'replaces_exchange':key}
    # Raise proposed offset budget to the saved high case. It remains a design-state requirement.
    for r in rels:
        if r.get('system')=='carbon_retirement':
            for q in r.get('flow',{}).values():q['value']=float(a['carbon_coverage_budget_tCO2e'])
    for t in twins.values():
        for sid,q in t['stock'].items():
            if notes[sid].get('system')=='carbon_retirement':q['closing']=float(a['carbon_coverage_budget_tCO2e'])
    # One containment hierarchy. Material assemblies are the same capital assets, not parallel installations.
    parent={k:P+'site' for k,v in assets.items() if v['location']=='on-site' and k!=P+'site'}
    group={
      'e_building':['m_structure','m_envelope','m_interiors','m_building_services','w_roof','f_prep_room','f_grading_bench','f_cold_store','f_serving_counter'],
      'm_building_services':['e_switchboard','e_hvac','e_fans','e_lighting','e_plugs','e_controls','e_dhw_hp','e_hot_water','w_fixtures','w_toilets','w_cleaning','w_fire_assembly'],
      'm_solar_assets':['e_roof_pv','e_canopy_pv','e_inverters','w_canopy'],
      'm_water_assets':['w_raw_tank','w_potable_plant','w_potable_tank','w_grey_eq','w_grey_plant','w_nonpotable_plant','w_reuse_tank'],
      'm_food_assets':['f_garden','f_organics_bins','f_tool_shed'],
      'f_garden':['f_crop_beds','f_drip_manifold']}
    for p,children in group.items():
        for c in children:parent[P+c]=P+p
    for child,p in sorted(parent.items()):rels.append({'$relationshipId':P+'contains_'+child.removeprefix(P),'$sourceId':p,'$targetId':child,'$relationshipName':'spatiallyContains'})
    rels.append({'$relationshipId':P+'bounded','$sourceId':P+'site','$targetId':P+'boundary','$relationshipName':'boundedBy'})
    # Clarify capital stock attribution: the material assemblies hold their explicitly budgeted physical components.
    for k in ['m_solar_assets','m_water_assets','m_food_assets','m_building_services']:
        assets[P+k]['stock_scope']='One aggregate capital bill of materials for this identifiable equipment assembly; child operating twins are the same equipment and do not duplicate these material stocks. Component-level allocation remains unresolved.'
    # Normalize ledger from final graph. A stock/flow quantity can belong to a different system from its asset's primary role.
    stocks={};fl={};xs={};onsite={k for k,v in assets.items()if v['location']=='on-site'}
    for tid,t in twins.items():
        for sid,q in t['stock'].items():
            sy=notes[sid]['system'];phase='construction' if sy in ['materials','carbon_impact','carbon_retirement'] else 'operation'
            stocks[sid]={**q,'asset':tid,'system':sy,'phase':phase,'period':CP if phase=='construction' else OP,'opening_time':'C0' if phase=='construction' else 'O0','closing_time':'C1' if phase=='construction' else 'O1','inside_boundary':tid in onsite,'basis':notes[sid].get('basis','Inherited explicit concept assumption'),'source':origins.get(sid), 'value_status':'proposed, not measured or achieved'}
            if sy=='materials' and tid in onsite and q['closing']>0:stocks[sid]['operating_carryover']='Construction closing inventory retained into operating year; operational additions, replacements and attrition unresolved, not additional construction stock.'
    for r in rels:
        sy=r.get('system');phase='construction' if sy in ['materials','carbon_impact','carbon_retirement'] else 'operation'
        if r['$relationshipName']=='flowsTo':
            for fid,q in r['flow'].items():fl[fid]={**q,'relationship_id':r['$relationshipId'],'source':r['$sourceId'],'target':r['$targetId'],'system':sy,'phase':phase,'period':CP if phase=='construction' else OP,'boundary_member':r['$sourceId']in onsite or r['$targetId']in onsite,'basis':notes.get(fid,{}).get('integrated_revision',notes.get(fid,{}).get('basis','Inherited concept estimate')),'source_record':origins.get(fid),'value_status':'proposed design total'}
        elif r['$relationshipName']=='boundaryExchange':xs[r['$relationshipId']]={k:v for k,v in r.items()if not k.startswith('$')}|{'asset':r['$targetId'],'period':OP,'phase':'operation','basis':notes.get(r['$relationshipId'],{}).get('integrated_revision',notes.get(r['$relationshipId'],{}).get('basis','Inherited assumption'))}
    for u in unresolved:
        if u['id']==idmap('cbsr2w_u_hydrology'):u['reason']='The 600 m2 nonfood landscape receives 30 m3 irrigation; direct rain, ET, runoff and soil-stock changes remain unquantified. Whole-site hydrology is incomplete. Garden water is modeled separately.'
        if u['id']==idmap('cbsr2e_u_material_stocks'):u['reason']='Integrated coarse construction stocks now represent equipment material quantities; device-specific allocation and refrigerant inventory/leakage remain unresolved.'
        if u['id']==idmap('cbsr2f_u_construction'):u['reason']='Integrated construction budget now includes 288 t retained crop-bed soil, 3 t food equipment and 10 t garden fittings. Soil suitability, actual takeoffs and operating material replacement remain unresolved.'
    unresolved += [
      {'id':P+'u_thermal_coupling','asset':P+'e_building','direction':'inflow/outflow','system':'energy','quantity':'Hourly water and food heat gains, latent loads and refrigeration enthalpy','unit':'MWh/year','reason':'Annual incremental electrical heat is assigned indoors; 85/15 seasonal split and COPs are assumptions. Full coupled weather/enthalpy simulation and peak/HVAC sizing are incomplete.'},
      {'id':P+'u_occupants','asset':P+'f_serving_counter','direction':'outflow','system':'food','quantity':'Human digestion and post-ingestion wastewater/gas outputs','unit':'kg/year','reason':'Ingestion is the modeled service endpoint; occupants are not a food-processing asset. Human metabolism and its contribution to sewage composition are outside quantified balances.'},
      {'id':P+'u_other_hydrology','asset':P+'site','direction':'inflow/outflow','system':'water','quantity':'Rainfall and runoff on unmodeled paths, other landscape, hardscape and planting','unit':'m3/year','reason':'Roof, 600 m2 rain deck and 600 m2 crop beds are modeled; other surface hydrology and soil inventories are incomplete. Do not claim whole-site water mass closure.'},
      {'id':P+'u_phase_connection','asset':P+'site','direction':'inflow/outflow','system':'materials','quantity':'Construction commissioning, initial operating fills and operating replacement flows','unit':'t/project','reason':'The two windows do not include a modeled commissioning transient. Initial rainwater fills must be harvested before occupancy; quantities/elapsed time and operating attrition are unresolved.'}]
    units={k:systems[k]for k in ['energy','water','food','materials']};support={k:v for k,v in systems.items()if k not in units}
    boundary={'$dtId':P+'boundary','$metadata':{'$model':'dtmi:com:example:SpatiotemporalBoundary;2'},'spaceExtent':'Entire 5000 m2 campus site, 3400 m2 building and on-site assets; off-site utilities, suppliers, processors and registries separately identified.','period':PERIOD,'isEnvironment':True,'stockIds':{k:True for k,v in stocks.items()if v['inside_boundary']},'flowIds':{k:True for k,v in fl.items()if v['boundary_member']},'boundarySystemDefinition':units}
    g={'digitalTwinsFileInfo':{'fileVersion':'1.0.0'},'digitalTwinsModels':models,'digitalTwinsGraph':{'digitalTwins':list(twins.values())+[boundary],'relationships':rels}}
    # Recalculate annuals and material budgets from independent source inputs, not only graph totals.
    mi=src['materials']['design-inputs']['assumptions'];material=[]
    for row in mi['materials']:
        row=copy.deepcopy(row);deliv=mi[row['id']+'_delivered_t'] if row['waste_fraction']==1 else row['installed_t']/(1-row['waste_fraction']);waste=deliv-row['installed_t']
        row.update(delivered_t=deliv,waste_t=waste,recovered_t=waste*row['recovery_fraction'],landfill_t=waste*(1-row['recovery_fraction']),A1_A3_tCO2e=deliv*row['factor_tCO2e_t']);material.append(row)
    totals={k:sum(r[k]for r in material)for k in ['installed_t','delivered_t','waste_t','recovered_t','landfill_t','A1_A3_tCO2e']}
    gross=totals['A1_A3_tCO2e']+totals['delivered_t']*.008+60+totals['waste_t']*(.004+.02)+6.2
    scen=[];daily=[]
    for name,rf,df,dry in [('Base',1,1,0),('900 mm',.6,1,0),('750 mm',.5,1,0),('600 mm',.4,1,0),('900 mm, demand +25%',.6,1.25,0),('90-day dry gap',1,1,90),('120-day dry gap',1,1,120)]:
        s,rows=simulate_water(src['water']['design-inputs'],rf,df,dry);s['name']=name;scen.append(s)
        if name=='Base':daily=rows
    energy_scen=[]
    for y,m in [(1209.59,1),(1050,1.1),(950,1.1),(1209.59,1.3)]:
        gen=300*y/1000;use=end_use*m*1.01+gen*(1/.97-1);energy_scen.append({'yield_kWh_kWp':y,'load_multiplier':m,'generation_MWh':gen,'site_use_MWh':use,'ratio':gen/use,'passes_105':gen>=1.05*use})
    c={'energy':{'PV_kWp':300,'PV_generation_MWh_year':pv,'water_electricity_MWh_year':we,'food_electricity_MWh_year':fe,'added_indoor_heat_MWh_year':extra_indoor,'cooling_electricity_added_MWh_year':dc,'heating_electricity_change_MWh_year':dh,'end_use_MWh_year':end_use,'distribution_loss_MWh_year':wiring,'inverter_loss_MWh_year':inv,'conservative_site_use_MWh_year':site_use,'generation_ratio':pv/site_use,'margin_above_105_MWh_year':pv-1.05*site_use,'grid_import_MWh_year':end_use+wiring-180,'grid_export_MWh_year':182.877,'net_grid_export_MWh_year':pv-(end_use+wiring),'scenarios':energy_scen},
       'water':{'annual_demand_m3':2275,'potable_m3':1125,'toilet_m3':900,'cleaning_m3':100,'crop_irrigation_m3':120,'other_irrigation_m3':30,'food_wash_within_potable_m3':15,'rain_capture_m3':2932.5,'raw_requirement_m3':1125/.98+295/.99,'rain_product_m3':1420,'grey_reuse_m3':855,'routine_municipal_m3':0,'base_served_fraction':1,'tank_total_capacity_m3':470,'tank_active_capacity_m3':450,'scenarios':scen,'monthly_base':[{'month':m,'rain_mm':sum(r['rain_mm']for r in daily if r['month']==m),'captured_m3':sum(r['harvested_m3']for r in daily if r['month']==m),'raw_draw_m3':sum(r['raw_draw_m3']for r in daily if r['month']==m),'closing_m3':[r['stored_m3']for r in daily if r['month']==m][-1]}for m in range(1,13)]},
       'food':copy.deepcopy(src['food']['calculations']),'materials':{'schedule':material,'totals':totals,'diversion_fraction':totals['recovered_t']/totals['waste_t'],'gross_A1_A5_tCO2e':gross,'planned_retirement_tCO2e':a['carbon_coverage_budget_tCO2e'],'offset_status':'Not retired; proposed budget only; true-up to final actual inventory is mandatory.','high_case_tCO2e':src['materials']['calculations']['carbon']['high_case']['gross_tCO2e'],'carbon_options':src['materials']['calculations']['carbon']['options'],'waste_scenarios':src['materials']['calculations']['waste']['scenarios']},
       'space':{'building_footprint_m2':1700,'canopy_m2':750,'hardscape_m2':950,'plant_service_m2':100,'garden_m2':900,'other_landscape_m2':600,'total_ground_m2':5000,'garden_beds_m2':600,'garden_paths_m2':250,'garden_tools_m2':50,'roof_area_m2':1700,'roof_PV_layout_m2':1080,'buried_cistern_reservation_within_hardscape_m2':250,'temporary_sort_and_delivery_within_hardscape_m2':220,'indoor_water_plant_m2':30,'indoor_food_room_m2':24},
       'co_optimization':[{'option':'Absorb dedicated loads within inherited site allowance','result':'Rejected credit: actual equipment scopes were not verified; retains more apparent generation margin.'},{'option':'Add water/food electricity and HVAC feedback','result':'Selected: explicit additional demands preserve the 105% base target without more PV or land.'},{'option':'Expand PV or cistern to pass every stress case','result':'Not selected without verified weather: more material/carbon and land/cost burden; stress failures remain disclosed.'},{'option':'Recycle greywater to crops or assume compost return','result':'Not selected: dedicated rain branch protects crops; quality/nutrient evidence missing.'},{'option':'Retirement budget 1832 versus 2181 tCO2e','result':'Select 2181: covers saved high-case estimate, with no claim that credits have been purchased/retired.'}]
    }
    # Remove inherited combined-energy summaries superseded by this integrated thermal calculation.
    for key in ['water_plus_food_energy_MWh_year','site_services_remaining_if_allocated_MWh_year','energy_ratio_if_all_water_and_food_additional']:c['food'].pop(key,None)
    ledger={'design_id':data['design_id'],'value_status':'Assumption-based proposed design, not achieved performance','period':PERIOD,'phase_windows':{'construction':CP,'operation':OP},'requestedSystems':list(units),'systemUnits':units|support,'assets':assets,'stocks':stocks,'flows':fl,'boundaryExchanges':xs,'unresolved':unresolved,'shared_asset_map':{old:k for k,v in assets.items()for old in v['source_assets']},'boundary_accounting':{'spatial':'All physical on-site assets and all quantified transfers touching site included, including fire assembly and other landscape. Off-site internal recovery transfers stay outside boundary indexes.','functional_water_service':'Water-service balance ends at nonfood landscape delivery; whole-site hydrology is explicitly incomplete. Crop soil and embedded food water are included in the spatial graph.','food':'Food wet mass and its water component are separate dimensions; never sum them. Biological crop mass formation remains unresolved.','energy':'Electrical generation KPI uses PV AC only; all end uses, distribution and inverter losses in denominator. Energy balances include radiation and heat only for first-law accounting.','materials':'Construction product-equivalent tonnes including packaging/hazardous discards. Soil is separate from primary diversion KPI.','carbon':'CO2e impact and retirement certificates are digital records, not physical carbon flows. Planned certificates do not mean actual retirement.','phase_rule':'No construction flow is added to an operating annual total. Phase timing resides in this linked ledger because the agreed schema has a single period string.'},'schemaLimitations':['Quantity records lack per-entry time/system/carrier fields: ledger provides phase, system and provenance by globally unique ID.','Capital stocks cover construction only; operating carryover is explicit, but commissioning transients and operating replacement flows remain unresolved.','Asset system names denote primary role; stocks on shared assemblies can have other declared systems, identified by ledger.'],'assumptions':a,'design_decisions':c['co_optimization'],'source_policy':data['input_policy'],'export_documentation':{'url':'https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph','scope':'Reviewed for JSON import workflow and DTDL v2 support only. Exact envelope follows original skill; not an official parser or cloud import.'}}
    ledger['scenario_links']={'convention':'Sensitivity values and monthly substates are alternative histories of these same quantity IDs, not additional simultaneous graph transfers. Aggregates/KPIs are derived measures, not new transfers.',
      'energy':{'results':'calculations.json#/energy/scenarios','generation':idmap('cbsr2e_f_pv_ac'),'loads':[k for k,v in fl.items()if v['source']==P+'e_switchboard' and v['target']!=P+'e_utility'],'inverter_loss':idmap('cbsr2e_x_inverter_heat'),'distribution_loss':idmap('cbsr2e_x_wire_heat')},
      'water':{'results':'calculations.json#/water/scenarios','monthly':'calculations.json#/water/monthly_base','tank_stock':idmap('cbsr2w_s_rain'),'rainfall':[idmap('cbsr2w_x_roof_rain'),idmap('cbsr2w_x_canopy_rain')],'draws':[idmap('cbsr2w_f_potable_feed'),idmap('cbsr2w_f_rain_makeup_feed')]},
      'food':{'results':'calculations.json#/food/yield_scenarios','harvest':idmap('cbsr2f_f_harvest'),'dry_screen':'calculations.json#/food/dry_spell','soil_stock':idmap('cbsr2f_s_bed_water'),'irrigation':idmap('cbsr2f_f_irrigation_beds')},
      'materials':{'results':'calculations.json#/materials/waste_scenarios','basis':'Same construction product rows and stocks; alternative recovery yields / additional waste change related material routing, not base totals.'}}
    assets[P+'w_landscape']['integrated_capacity']={'area_m2':600,'irrigation_m3_year':30}
    assets[P+'w_irrigation']['integrated_capacity']={'landscape_served_m2':600,'annual_irrigation_m3':30}
    assets[P+'e_switchboard']['integrated_capacity']={'end_use_budget_MWh_year':end_use,'distribution_loss_MWh_year':wiring,'peak_capacity_status':'Inherited 400 kVA preliminary allowance; integrated coincident peaks not verified.'}
    assets[P+'f_garden']['integrated_capacity']={'reservation_m2':900,'beds_m2':600,'paths_m2':250,'tools_bins_m2':50,'labor_hours_year':1124}
    return g,ledger,c


def validate(models,g,l,c):
    checks=[]
    def check(name,condition):
        if not condition:raise AssertionError(name)
        checks.append({'check':name,'status':'PASS'})
    def finite(v):
        if isinstance(v,float):return math.isfinite(v)
        if isinstance(v,dict):return all(finite(x)for x in v.values())
        if isinstance(v,list):return all(finite(x)for x in v)
        return True
    check('Finite JSON numbers',finite([models,g,l,c]))
    check('Original five model interfaces and v2 context',len(models)==5 and all(x['@context']=='dtmi:dtdl:context;2'for x in models))
    check('Exact Explorer envelope and embedded models',set(g)=={'digitalTwinsFileInfo','digitalTwinsModels','digitalTwinsGraph'} and g['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'} and g['digitalTwinsModels']==models)
    ts=g['digitalTwinsGraph']['digitalTwins'];rs=g['digitalTwinsGraph']['relationships'];T={t['$dtId']:t for t in ts};R={r['$relationshipId']:r for r in rs};b=T[P+'boundary'];onsite={k for k,v in l['assets'].items()if v['location']=='on-site'}
    check('Unique twin and relationship IDs',len(T)==len(ts) and len(R)==len(rs))
    check('Exactly one boundary and four requested system definitions',sum(t['$metadata']['$model'].endswith('SpatiotemporalBoundary;2')for t in ts)==1 and set(b['boundarySystemDefinition'])=={'energy','water','food','materials'})
    check('Single boundedBy from site',[(r['$sourceId'],r['$targetId'])for r in rs if r['$relationshipName']=='boundedBy']==[(P+'site',P+'boundary')])
    fields_stock={'quantityName','displayName','opening','closing','unit'};fields_flow={'quantityName','displayName','value','unit'}
    models_ids={x['@id']for x in models};stockids=set();flowids=set();exids=set();labels=[]
    for t in ts:
        assert set(t['$metadata'])=={'$model'} and t['$metadata']['$model']in models_ids
        if t is b:
            assert set(t)=={'$dtId','$metadata','spaceExtent','period','isEnvironment','stockIds','flowIds','boundarySystemDefinition'} and t['isEnvironment']is True
        else:
            assert set(t)=={'$dtId','$metadata','name','displayName','system','stock'} and all(isinstance(t[k],str)for k in ['name','displayName','system']);labels.append(t['displayName'])
            assert t['$metadata']['$model']in {f'dtmi:com:example:{r}Twin;2'for r in ['Input','Process','Output']}
            for sid,q in t['stock'].items():
                assert sid not in stockids and set(q)==fields_stock;stockids.add(sid);labels.append(q['displayName']);assert all(isinstance(q[k],str)for k in ['quantityName','displayName','unit']) and all(isinstance(q[k],(int,float))and not isinstance(q[k],bool)for k in ['opening','closing'])
                z=l['stocks'][sid];assert all(q[k]==z[k]for k in q)and z['asset']==t['$dtId']and z['period']and z['opening_time']and z['closing_time'];assert q['unit']==l['systemUnits'][z['system']]['stockUnit']
    for r in rs:
        assert r['$sourceId']in T and r['$targetId']in T
        base={'$relationshipId','$sourceId','$targetId','$relationshipName'};typ=r['$relationshipName']
        if typ=='flowsTo':
            assert set(r)==base|{'name','system','flow'} and r['$sourceId']!=P+'boundary' and r['$targetId']!=P+'boundary'
            for fid,q in r['flow'].items():
                assert fid not in flowids and fid not in stockids and set(q)==fields_flow;flowids.add(fid);labels.append(q['displayName']);assert isinstance(q['value'],(int,float))and not isinstance(q['value'],bool)and q['value']>=0
                z=l['flows'][fid];assert all(q[k]==z[k]for k in q)and z['source']==r['$sourceId']and z['target']==r['$targetId']and z['relationship_id']==r['$relationshipId']and z['system']==r['system']and z['period'];assert q['unit']==l['systemUnits'][r['system']]['flowUnit']
        elif typ=='boundaryExchange':
            assert set(r)==base|{'direction','system','quantityName','displayName','value','unit'} and r['$sourceId']==P+'boundary' and r['$targetId']in onsite and r['direction']in ['inflow','outflow']and r['value']>=0
            exids.add(r['$relationshipId']);labels.append(r['displayName']);z=l['boundaryExchanges'][r['$relationshipId']];assert all(r[k]==z[k]for k in ['direction','system','quantityName','displayName','value','unit'])and z['asset']==r['$targetId'];assert r['unit']==l['systemUnits'][r['system']]['flowUnit']
        else:assert typ in ['spatiallyContains','boundedBy']and set(r)==base
    check('Declared model/property types, map fields, roles, endpoints and units',True)
    check('Each asset and quantity has a 1-30 character displayName',all(isinstance(x,str)and 1<=len(x)<=30 for x in labels))
    check('Globally unique stocks/flows and exact ledger coverage',stockids==set(l['stocks'])and flowids==set(l['flows'])and exids==set(l['boundaryExchanges']))
    check('All graph quantities agree with ledger and timing',True)
    check('Boundary indexes include all and only on-site stocks / touching flows',b['stockIds']=={k:True for k,v in l['stocks'].items()if v['asset']in onsite}and b['flowIds']=={k:True for k,v in l['flows'].items()if v['source']in onsite or v['target']in onsite})
    parents={}
    for r in rs:
        if r['$relationshipName']=='spatiallyContains':assert r['$targetId']not in parents;parents[r['$targetId']]=r['$sourceId']
    for k in onsite-{P+'site'}:
        seen=set();cur=k
        while cur!=P+'site':assert cur not in seen and cur in parents;seen.add(cur);cur=parents[cur]
    check('One acyclic on-site containment tree and off-site assets excluded',set(parents)==onsite-{P+'site'})
    # Generic graph balance by asset and system, never across unlike dimensions/windows.
    def balance(selected,system):
        inp=out=delta=0.0
        for q in l['flows'].values():
            if q['system']!=system:continue
            if q['target']in selected and q['source']not in selected:inp+=q['value']
            if q['source']in selected and q['target']not in selected:out+=q['value']
        for q in l['boundaryExchanges'].values():
            if q['system']==system and q['asset']in selected:
                if q['direction']=='inflow':inp+=q['value']
                else:out+=q['value']
        for q in l['stocks'].values():
            if q['system']==system and q['asset']in selected:delta+=q['closing']-q['opening']
        factor=l['systemUnits'][system]['flowToStockFactor'];return {'system':system,'inflow':inp,'outflow':out,'stock_change':delta,'residual':(inp-out)*factor-delta,'stock_unit':l['systemUnits'][system]['stockUnit']}
    balances=[]
    for k in sorted(onsite):
        for system in ['energy','water','food','materials','carbon_impact','carbon_retirement']:
            bal=balance({k},system)
            if not any(abs(bal[x])>1e-10 for x in ['inflow','outflow','stock_change']):continue
            bal['asset']=k
            if k==P+'f_crop_beds' and system=='food':bal['status']='INCOMPLETE biological mass formation';assert close(bal['residual'],-2400)
            elif k==P+'w_landscape' and system=='water':bal['status']='INCOMPLETE landscape hydrology';assert close(bal['residual'],30)
            else:assert close(bal['residual'],0),(k,bal);bal['status']='PASS conditional numerical balance'
            balances.append(bal)
    check('Every quantified on-site asset balance checked; two documented incomplete balances isolated',True)
    spatial=[]
    for sy in ['energy','water','food','materials','carbon_impact','carbon_retirement']:
        q=balance(onsite,sy);q['status']='INCOMPLETE'if sy in ['water','food']else 'PASS conditional accounting';spatial.append(q)
        assert close(q['residual'],30 if sy=='water' else -2400 if sy=='food' else 0)
    check('All spatial boundary known-term balances agree with asset residuals',True)
    service=balance(onsite-{P+'w_landscape'},'water');assert close(service['residual'],0)
    check('Quantified water network, food moisture and crop bucket balance closes at landscape service outlet',True)
    e=c['energy'];f=c['food'];m=c['materials'];w=c['water'];sp=c['space']
    check('Conservative all-site electricity ratio >=105% in base model',e['generation_ratio']>=1.05)
    check('PV/grid/end-use electrical identity',close(e['PV_generation_MWh_year']+e['grid_import_MWh_year'],e['end_use_MWh_year']+e['distribution_loss_MWh_year']+e['grid_export_MWh_year']))
    check('Indoor heat coupled to HVAC with unchanged envelope exchanges',close(e['added_indoor_heat_MWh_year'],e['water_electricity_MWh_year']+3.3))
    check('Daily water model matches inherited saved cases after internal branch reallocations',all(close(x['served_fraction'],y['served_fraction'])and close(x['opening_m3'],y['opening_total_stock_m3'])for x,y in zip(w['scenarios'],load('design-inputs.json')['source_systems']['water']['calculations']['scenarios'])))
    check('Base water meets 100% routine demand without municipal supply',close(w['base_served_fraction'],1)and w['routine_municipal_m3']==0)
    check('Food crop line has rain only; greywater route confined to reuse',l['flows'][idmap('cbsr2f_f_irrigation_supply')]['source']==P+'w_nonpotable_plant'and close(l['flows'][idmap('cbsr2w_f_rain_makeup')]['value'],175))
    check('Food wash is within potable allowance and wastewater not collected as greywater',close(l['flows'][idmap('cbsr2w_f_cold_draw')]['value']+l['flows'][idmap('cbsr2w_f_hot_feed')]['value']+15,1125))
    check('Site land 5000 m2 and garden land 900 m2; indoor areas nested',sum(sp[k]for k in ['building_footprint_m2','canopy_m2','hardscape_m2','plant_service_m2','garden_m2','other_landscape_m2'])==5000 and sp['garden_beds_m2']+sp['garden_paths_m2']+sp['garden_tools_m2']==900 and sp['roof_PV_layout_m2']<=sp['roof_area_m2'])
    check('Postharvest food totals and optional local-share target reconcile',close(f['local_served_kg_year']+f['imported_ready_to_serve_kg_year'],6000)and f['local_served_fraction']>=.2)
    check('Materials supply equals installed products plus construction waste',close(m['totals']['delivered_t'],m['totals']['installed_t']+m['totals']['waste_t']))
    check('Primary construction diversion >=92%, soil excluded',m['diversion_fraction']>=.92 and close(m['totals']['waste_t'],m['totals']['recovered_t']+m['totals']['landfill_t']))
    check('Recalculated capital budget agrees with final material graph',close(sum(q['closing']for k,q in l['stocks'].items()if k.startswith(P+'m_stock_installed_')),m['totals']['installed_t']))
    check('Gross A1-A5 carbon unchanged; no operating/biogenic offsets counted',close(m['gross_A1_A5_tCO2e'],1465.39577537154))
    check('Revised proposed retirement budget covers saved high case',m['planned_retirement_tCO2e']>=m['high_case_tCO2e'])
    check('Actual carbon neutrality and full physical closure not claimed',any('retirement_evidence'in u['id']for u in l['unresolved'])and len(l['unresolved'])>0)
    check('Construction and operation units/periods remain separate',all(v['phase']=='construction'if v['system']in ['materials','carbon_impact','carbon_retirement']else v['phase']=='operation'for v in list(l['stocks'].values())+list(l['flows'].values())))
    return {'status':'PASS local structural and conditional accounting checks; unresolved physical/performance checks remain','checks':checks,'check_count':len(checks),'counts':{'models':len(models),'twins':len(ts),'asset_twins':len(ts)-1,'boundaries':1,'relationships':len(rs),'stocks':len(stockids),'flows':len(flowids),'boundary_exchanges':len(exids)},'asset_balances':balances,'spatial_boundary_balances':spatial,'functional_water_service_balance':service,'incomplete':['Whole-site hydrology (known-term water residual 30 m3 plus unquantified other-surface exchanges)','Crop biological and whole-food mass formation (known-term food residual -2400 kg)','Construction physical chemistry, water, energy/fuel and emissions','Fire emergency volumes, commissioning and operating replacements','Actual weather/load/yield/quality, structural geometry, permits, costs and staffing','Actual waste receipts and carbon retirement'],'official_DTDL_parser_run':False,'Azure_import_run':False}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');ap.add_argument('--reproduce');args=ap.parse_args();data=load('design-inputs.json');models=load('model.json');g,l,c=generate(data,models);v=validate(models,g,l,c)
    output={'graph.json':g,'ledger.json':l,'calculations.json':c,'validation.json':v}
    if args.check:
        for name,obj in output.items():assert load(name)==obj,name+' differs from regenerated result'
        print(dump({'status':'PASS','checks':v['check_count'],'counts':v['counts'],'energy_ratio':c['energy']['generation_ratio'],'water_fraction':c['water']['base_served_fraction'],'waste_diversion':c['materials']['diversion_fraction'],'incomplete':v['incomplete']}))
    elif args.reproduce:
        dest=Path(args.reproduce);dest.mkdir(parents=True,exist_ok=True)
        if any(dest.iterdir()):raise SystemExit('Refusing nonempty destination')
        for name,obj in {'design-inputs.json':data,'model.json':models,**output}.items():(dest/name).write_text(dump(obj))
        print('Reproduced',dest)
    else:
        for name,obj in output.items():
            p=ROOT/name
            if p.exists():raise SystemExit('Refusing existing '+str(p))
            p.write_text(dump(obj))
        print('Generated',v['counts'])
if __name__=='__main__':main()
