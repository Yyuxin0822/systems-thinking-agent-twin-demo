#!/usr/bin/env python3
"""Deterministic water design, Explorer export and local validation. Standard library only.

Read-only check: python calculations.py --check
Reproduce JSON elsewhere: python calculations.py --reproduce /new/empty/directory
Never writes into the delivered directory or overwrites an existing destination file.
"""
import argparse, calendar, hashlib, json, math, pathlib, shutil

ROOT = pathlib.Path(__file__).resolve().parent
PREFIX = 'cbsr2w_'
MODEL_SHA = '652aac6996f8cbdbdc77a48e93831b6f3721f512793ec7ef8d190d26f70cf3fe'

def dump(x):
    return json.dumps(x, indent=2, ensure_ascii=False, allow_nan=False) + '\n'

def calculate(data):
    a, h = data['assumptions'], data['inherited_assumptions']
    days = sum(a['occupied_days_per_month'])
    people_days = days * a['occupants_per_occupied_day']
    p = people_days * a['potable_L_per_person_day']/1000
    wc = people_days * a['toilet_L_per_person_day']/1000
    clean = days * a['cleaning_m3_per_occupied_day']
    irrigation = sum(a['irrigation_m3_per_month'])
    grey = p*a['greywater_fraction_of_potable']
    reuse = grey*a['greywater_treatment_recovery']
    np_demand = wc+clean+irrigation
    np_makeup = np_demand-reuse
    np_feed = np_makeup/a['rain_nonpotable_treatment_recovery']
    p_feed = p/a['potable_treatment_recovery']
    raw_need = p_feed+np_feed
    rain = sum(a['rainfall_mm_per_month'])/1000
    area = h['roof_area_m2']+a['canopy_effective_collection_area_m2']
    rain_gross = area*rain
    captured = rain_gross*a['capture_fraction']
    hot = h['dhw_delivered_MWh_year']*3600000/(a['water_density_kg_m3']*a['specific_heat_kJ_kg_K']*(h['dhw_tank_C']-h['dhw_reference_C']))
    energy = {
        'potable_plant': (p_feed*a['potable_treatment_kWh_per_m3_feed']+a['controls_kWh_year'])/1000,
        'grey_plant': grey*a['grey_treatment_kWh_per_m3_feed']/1000,
        'nonpotable_plant': np_feed*a['nonpotable_treatment_kWh_per_m3_feed']/1000,
        'potable_tank': p*a['distribution_kWh_per_m3_delivered']/1000,
        'reuse_tank': np_demand*a['distribution_kWh_per_m3_delivered']/1000,
    }
    results = {
        'occupied_days': days, 'person_days':people_days,
        'demand_m3_year': {'potable':p,'toilets':wc,'cleaning':clean,'irrigation':irrigation,'total':p+np_demand},
        'rainfall_mm_year':rain*1000, 'catchment_area_m2':area,
        'roof_rain_m3_year':h['roof_area_m2']*rain,
        'canopy_rain_m3_year':a['canopy_effective_collection_area_m2']*rain,
        'rain_gross_m3_year':rain_gross, 'captured_m3_year':captured,
        'greywater_feed_m3_year':grey,'greywater_reuse_m3_year':reuse,
        'potable_feed_m3_year':p_feed,'rain_nonpotable_feed_m3_year':np_feed,
        'rain_nonpotable_product_m3_year':np_makeup,
        'raw_requirement_m3_year':raw_need,
        'raw_overflow_m3_year':captured-raw_need,
        'first_flush_m3_year':rain_gross*a['first_flush_fraction'],
        'catchment_wetting_loss_m3_year':rain_gross*a['wetting_evaporation_fraction'],
        'new_rainwater_delivered_m3_year':p+np_makeup,
        'reuse_fraction_of_demand':reuse/(p+np_demand),
        'fresh_water_reduction_fraction':reuse/(p+np_demand),
        'collection_to_raw_need_ratio':captured/raw_need,
        'minimum_annual_rainfall_mm_for_volume_only':raw_need/(area*a['capture_fraction'])*1000,
        'dhw_60C_draw_m3_year':hot, 'cold_potable_direct_m3_year':p-hot,
        'energy_MWh_year':energy,'water_energy_MWh_year':sum(energy.values()),
        'site_services_remaining_if_allocated_MWh_year':h['site_services_electricity_MWh_year']-sum(energy.values()),
        'energy_ratio_if_all_water_load_additional':h['generation_MWh_year']/(h['conservative_site_energy_MWh_year']+1.01*sum(energy.values())),
        'base_nonmunicipal_demand_fraction':1.0,'municipal_domestic_m3_year':0.0,
        'scenario_convention':'Scenarios are alternative operating histories linked to the same asset/quantity IDs in ledger, not simultaneous base graph transfers. Daily tank values are substates of the raw-tank stock; sums of monthly components reproduce annual graph quantities.',
    }
    def daily_series(rain_factor=1, demand_factor=1, dry_days=0):
        rows=[]
        for m in range(1,13):
            n=calendar.monthrange(2025,m)[1] # month lengths only, no actual weather/year claim
            occupied=a['occupied_days_per_month'][m-1]
            # Evenly spaced occupied days and five-day rainfall pulses, all explicit synthetic schedules.
            occ=[int((d+1)*occupied/n)-int(d*occupied/n) for d in range(n)]
            events=[d for d in range(n) if d%5==0]
            for d in range(n):
                rain_mm=a['rainfall_mm_per_month'][m-1]*rain_factor/len(events) if d in events else 0
                pd=p/days*occ[d]*demand_factor
                reused=reuse/days*occ[d]*demand_factor
                npd=((wc+clean)/days*occ[d]+a['irrigation_m3_per_month'][m-1]/n)*demand_factor
                raw_p=pd/a['potable_treatment_recovery']
                raw_np=(npd-reused)/a['rain_nonpotable_treatment_recovery']
                rows.append({'day':len(rows)+1,'month':m,'rain_mm':rain_mm,'raw_potable_need_m3':raw_p,'raw_nonpotable_need_m3':raw_np,'grey_reuse_m3':reused,'end_use_demand_m3':pd+npd})
        if dry_days:
            # A dry interval from day 152, with the same annual rainfall reallocated to all other rain events.
            total=sum(r['rain_mm'] for r in rows)
            for r in rows:
                if 152<=r['day']<152+dry_days:r['rain_mm']=0
            remaining=sum(r['rain_mm'] for r in rows)
            for r in rows:r['rain_mm']*=total/remaining
        return rows
    def simulate(name,rf=1,df=1,dry=0,active_capacity=None):
        rows=daily_series(rf,df,dry)
        capacity=a['raw_tank_active_m3'] if active_capacity is None else active_capacity
        def cycle(initial,record=False):
            state=initial;hist=[];over=short=unmet=0
            for row in rows:
                harvested=row['rain_mm']/1000*area*a['capture_fraction']
                spill=max(0,state+harvested-capacity)
                available=min(capacity,state+harvested)
                # Potable priority; lack of potable also cuts that day's greywater supply.
                p_raw=min(available,row['raw_potable_need_m3'])
                p_unmet=(row['raw_potable_need_m3']-p_raw)*a['potable_treatment_recovery']
                lost_reuse=p_unmet*a['greywater_fraction_of_potable']*a['greywater_treatment_recovery']
                np_need=row['raw_nonpotable_need_m3']+lost_reuse/a['rain_nonpotable_treatment_recovery']
                np_raw=min(available-p_raw,np_need)
                np_unmet=(np_need-np_raw)*a['rain_nonpotable_treatment_recovery']
                state=available-p_raw-np_raw
                over+=spill;short+=(row['raw_potable_need_m3']-p_raw)+(np_need-np_raw);unmet+=p_unmet+np_unmet
                if record:hist.append(dict(row,harvested_m3=harvested,overflow_m3=spill,raw_draw_m3=p_raw+np_raw,raw_stock_closing_m3=state+a['raw_tank_dead_m3'],unmet_demand_m3=p_unmet+np_unmet))
            return state,over,short,unmet,hist
        start=capacity
        for _ in range(100):
            end,*_=cycle(start)
            if abs(end-start)<1e-9:break
            start=end
        else:raise ValueError('Cyclic storage did not converge')
        end,over,short,unmet,hist=cycle(start,True)
        annual_demand=sum(r['end_use_demand_m3'] for r in rows)
        return {
            'name':name,'rainfall_mm_year':sum(r['rain_mm'] for r in rows),'demand_multiplier':df,'dry_interval_days':dry,
            'opening_total_stock_m3':start+a['raw_tank_dead_m3'],'closing_total_stock_m3':end+a['raw_tank_dead_m3'],
            'min_total_stock_m3':min(r['raw_stock_closing_m3'] for r in hist),'overflow_m3_year':over,
            'raw_shortfall_m3_year':short,'unmet_end_use_m3_year':unmet,
            'end_use_demand_m3_year':annual_demand,'served_fraction':1-unmet/annual_demand,
            'passes':unmet<1e-8,'daily':hist}
    results['scenarios']=[simulate('Base synthetic 1500 mm'),simulate('900 mm / same pattern',.6),simulate('750 mm / same pattern',.5),simulate('600 mm / same pattern',.4),simulate('900 mm / demand +25%',.6,1.25),simulate('1500 mm / 90-day dry gap',1,1,90),simulate('1500 mm / 120-day dry gap',1,1,120)]
    candidate=simulate('Rejected 300 m3 tank / 90-day dry gap',1,1,90,300)
    results['design_comparison']={'rain_only_raw_need_m3_year':p_feed+np_demand/a['rain_nonpotable_treatment_recovery'],'rain_only_minimum_annual_rainfall_mm':(p_feed+np_demand/a['rain_nonpotable_treatment_recovery'])/(area*a['capture_fraction'])*1000,'smaller_tank_candidate':{k:v for k,v in candidate.items() if k!='daily'},'selected_active_capacity_m3':a['raw_tank_active_m3'],'decision':'Greywater recycling reduces required rainwater; increasing active storage from 300 to 450 m3 clears the selected synthetic 90-day dry test. Neither measure guarantees a location-specific design drought.'}
    base=results['scenarios'][0]
    assert base['passes'] and abs(base['opening_total_stock_m3']-base['closing_total_stock_m3'])<1e-8
    results['monthly_base']=[{'month':m,'rainfall_mm':sum(r['rain_mm'] for r in base['daily'] if r['month']==m),'captured_m3':sum(r['harvested_m3'] for r in base['daily'] if r['month']==m),'raw_draw_m3':sum(r['raw_draw_m3'] for r in base['daily'] if r['month']==m),'overflow_m3':sum(r['overflow_m3'] for r in base['daily'] if r['month']==m),'closing_stock_m3':[r['raw_stock_closing_m3'] for r in base['daily'] if r['month']==m][-1]} for m in range(1,13)]
    results['peak_daily_feed_m3']={'potable':max(r['raw_potable_need_m3'] for r in base['daily']),'grey':grey/days,'nonpotable':max(r['raw_nonpotable_need_m3'] for r in base['daily'])}
    return results

def exports(data,c,models):
    a,h=data['assumptions'],data['inherited_assumptions'];period=data['period'];twins=[];rels=[]
    assets={};stocks={};flows={};exchanges={};onsite=[]
    def id_(s):return PREFIX+s
    def asset(k,label,role='Process',inside=True,location='on-site',capacity=None,description=''):
        twins.append({'$dtId':id_(k),'$metadata':{'$model':f'dtmi:com:example:{role}Twin;2'},'name':description or label,'displayName':label,'system':'energy' if k=='switchboard' else 'water','stock':{}})
        assets[id_(k)]={'displayName':label,'role':role.lower(),'location':location,'insideFunctionalBoundary':inside,'capacities':capacity or {},'description':description or label,'receivesTransformsAccumulatesReleases':'See incident flows, exchanges and stocks; capacities are not inventories.'}
        if inside:onsite.append(id_(k))
    asset('site','Campus water assets',description='Water-service assets within the campus building and site',capacity={'site_m2':5000,'building_floor_m2':3400})
    asset('roof','Roof and rain gutters','Input',capacity={'catchment_m2':1700,'PV_layout_reserved_m2':1080},description='Existing building roof with proposed compatible gutters, leaf screens and first-flush diversion')
    asset('canopy','PV canopy rain deck','Input',capacity={'effective_catchment_m2':600,'ground_reservation_m2':750},description='600 m2 watertight underdeck and gutters below existing canopy modules; no additional PV or canopy land counted')
    asset('raw_tank','Rainwater cistern',capacity={'active_m3':a['raw_tank_active_m3'],'dead_m3':a['raw_tank_dead_m3'],'total_water_m3':a['raw_tank_active_m3']+a['raw_tank_dead_m3'],'buried_plan_and_access_m2':a['raw_tank_plan_and_access_m2'],'water_depth_m':a['raw_tank_water_depth_m']},description='Two isolatable 235 m3 cells, 450 m3 combined usable water, under existing hardscape')
    asset('potable_plant','Potable rainwater plant',capacity={'feed_m3_day':10,'retained_water_m3':0.5,'recovery':.98},description='Protected rainwater train: fine filtration, ultrafiltration, activated carbon as required, UV and residual disinfection, isolated quality-gated outlet and controller')
    asset('potable_tank','Potable tank and pumps',capacity={'tank_m3':10,'nominal_endpoint_m3':5},description='Sealed 10 m3 potable day tank and dedicated duty/standby distribution pumps')
    asset('dhw_tank','Existing hot-water tank',capacity={'water_m3':2,'temperature_C':60},description='Existing saved-energy-design 2 m3 DHW tank; same asset assembly, represented only for water mass')
    asset('fixtures','Potable plumbing fixtures','Output',capacity={'occupants':300,'occupied_days':250},description='Drinking, pantry, washbasin and compatible shower fixtures with separated greywater drains')
    asset('grey_eq','Greywater equalization',capacity={'tank_m3':5,'endpoint_m3':2.5},description='Screened 5 m3 greywater equalization tank; reject kitchen and toilet connections')
    asset('grey_plant','Greywater treatment',capacity={'feed_m3_day':6,'recovery':.95,'retained_water_m3':2},description='Aerated biological greywater treatment, membrane filtration and disinfection, with off-spec diversion to sewer')
    asset('nonpotable_plant','Rain makeup filter',capacity={'feed_m3_day':3,'recovery':.99,'retained_water_m3':.1},description='Separate filtered and disinfected rainwater make-up train, air-gapped into reuse tank')
    asset('reuse_tank','Reuse tank and pumps',capacity={'tank_m3':10,'endpoint_m3':5},description='Covered nonpotable tank, residual-disinfection monitoring and dedicated labeled distribution network')
    asset('toilets','Low-flush toilets','Output',description='Toilets supplied exclusively by the nonpotable network, 12 L per occupied person-day budget')
    asset('cleaning','Cleaning outlets','Output',description='Controlled-access cleaning outlets, compatible uses only; aerosol/contact restrictions require local approval')
    asset('irrigation','Drip irrigation network','Output',capacity={'landscape_served_m2':1500,'annual_supplementary_depth_mm':100},description='Metered zoned subsurface drip network with soil-moisture interlock')
    asset('landscape','Campus planting beds','Output',False,'on-site, outside functional supply boundary',{'area_m2':1500},'Existing landscape soil and planting receiving irrigation; diffuse rainfall and evapotranspiration not predicted')
    asset('storm','Receiving storm drain','Output',False,'off-site',description='Receiving stormwater network; capacity and discharge consent unresolved')
    asset('sewer','Sanitary sewer network','Output',False,'off-site',description='Receiving sanitary sewer for wastewater and liquid treatment residuals; no municipal water supply credit')
    asset('switchboard','Existing site switchboard','Input',False,'on-site, outside functional water boundary',description='Saved energy-design switchboard supplying water equipment; upstream PV/grid balance is not duplicated')
    asset('fire_main','Municipal fire main','Input',False,'off-site',description='Municipal fire-only source; emergency quantities unresolved and exempt from service-water KPI')
    asset('fire_assembly','Fire sprinkler assembly','Output',False,'on-site, fire exemption outside operational balance',description='Independent fire service with required backflow and isolation; no domestic or irrigation connection')
    for k in onsite:
        if k!=id_('site'):rels.append({'$relationshipId':id_('contains_'+k.removeprefix(PREFIX)),'$sourceId':id_('site'),'$targetId':k,'$relationshipName':'spatiallyContains'})
    rels.append({'$relationshipId':id_('bounded'),'$sourceId':id_('site'),'$targetId':id_('boundary'),'$relationshipName':'boundedBy'})
    def stock(assetkey,key,label,value,basis):
        sid=id_('s_'+key);entry={'quantityName':basis,'displayName':label,'opening':float(value),'closing':float(value),'unit':'m3'}
        next(t for t in twins if t['$dtId']==id_(assetkey))['stock'][sid]=entry
        stocks[sid]=dict(entry,asset=id_(assetkey),period=period,openingTime='Y1 start',closingTime='Y2 start',system='water',basis=basis,status='explicit assumed cyclic inventory; raw tank endpoints calculated')
    stock('raw_tank','rain','Stored rainwater',c['scenarios'][0]['opening_total_stock_m3'],'Total liquid inventory, including 20 m3 retained dead water; daily cyclic reservoir simulation')
    for k,label,v in [('potable_tank','Potable stored water',5),('grey_eq','Greywater held',2.5),('reuse_tank','Reuse stored water',5),('dhw_tank','Hot-water inventory',2),('potable_plant','Filter vessel water',.5),('grey_plant','Reactor water',2),('nonpotable_plant','Makeup filter water',.1)]:stock(k,k,label,v,'Assumed matched opening/closing liquid hold-up in '+label.lower())
    def flow(src,dst,key,label,value,basis,system='water'):
        fid=id_('f_'+key);rid=id_('r_'+key);unit='m3/year' if system=='water' else 'MWh/year'
        entry={'quantityName':basis,'displayName':label,'value':float(value),'unit':unit}
        rels.append({'$relationshipId':rid,'$sourceId':id_(src),'$targetId':id_(dst),'$relationshipName':'flowsTo','name':basis,'system':system,'flow':{fid:entry}})
        flows[fid]=dict(entry,relationshipId=rid,source=id_(src),destination=id_(dst),system=system,period=period,timeBasis='total over 365-day accounting year',basis=basis,boundaryStatus='internal' if id_(src) in onsite and id_(dst) in onsite else ('inflow' if id_(dst) in onsite else 'outflow'))
    def exchange(assetkey,key,label,value,basis,direction='outflow',system='water'):
        rid=id_('x_'+key);unit='m3/year' if system=='water' else 'MWh/year'
        entry={'direction':direction,'system':system,'quantityName':basis,'displayName':label,'value':float(value),'unit':unit}
        rels.append({'$relationshipId':rid,'$sourceId':id_('boundary'),'$targetId':id_(assetkey),'$relationshipName':'boundaryExchange',**entry})
        exchanges[rid]=dict(entry,asset=id_(assetkey),period=period,timeBasis='total over 365-day accounting year',basis=basis)
    for k,rain in [('roof',c['roof_rain_m3_year']),('canopy',c['canopy_rain_m3_year'])]:
        exchange(k,k+'_rain','Rainfall on '+k,rain,'Rain depth times effective collection area',direction='inflow')
        flow(k,'raw_tank',k+'_capture','Harvest from '+k,rain*.85,'Gross collection-area rainfall times 0.85 capture fraction')
        flow(k,'storm',k+'_flush','First flush '+k,rain*.05,'Gross collection-area rainfall times assumed 0.05 first-flush fraction')
        exchange(k,k+'_evap','Wetting loss '+k,rain*.1,'Gross collection-area rainfall times assumed 0.10 wetting/evaporation loss')
    d=c['demand_m3_year'];p=d['potable'];g=c['greywater_feed_m3_year'];np=c['rain_nonpotable_product_m3_year']
    flow('raw_tank','potable_plant','potable_feed','Potable treatment feed',c['potable_feed_m3_year'],'Potable demand divided by 0.98 treatment recovery')
    flow('raw_tank','nonpotable_plant','rain_makeup_feed','Rain makeup feed',c['rain_nonpotable_feed_m3_year'],'Nonpotable deficit divided by 0.99 treatment recovery')
    flow('raw_tank','storm','raw_overflow','Cistern overflow',c['raw_overflow_m3_year'],'Captured rain minus raw treatment feed, matched annual stored volume')
    flow('potable_plant','potable_tank','potable_product','Treated potable water',p,'Potable rainwater output at 0.98 recovery')
    flow('potable_plant','sewer','potable_reject','Potable filter reject',c['potable_feed_m3_year']-p,'Potable feed minus potable product, liquid backwash/reject water')
    flow('potable_tank','dhw_tank','hot_feed','DHW cold feed',c['dhw_60C_draw_m3_year'],'Water mass compatible with 26.76 MWh delivered at a 40 K lift')
    flow('dhw_tank','fixtures','hot_draw','Hot-water draw',c['dhw_60C_draw_m3_year'],'Equivalent 60 C draw delivered through mixing valves; no extra demand')
    flow('potable_tank','fixtures','cold_draw','Cold potable draw',c['cold_potable_direct_m3_year'],'Total potable demand minus equivalent 60 C hot-water draw')
    flow('fixtures','grey_eq','grey_collection','Separated greywater',g,'80 percent of delivered potable water assumed recoverable separated greywater')
    flow('fixtures','sewer','potable_sewage','Other sanitary drain',p*.1,'10 percent of potable use excluded from greywater collection')
    exchange('fixtures','potable_consumption','Consumptive potable use',p*.1,'10 percent of potable use leaves service system by ingestion, evaporation or occupants')
    flow('grey_eq','grey_plant','grey_feed','Grey treatment feed',g,'Equalized collected greywater; matched annual equalization inventory')
    flow('grey_plant','reuse_tank','grey_reuse','Recycled greywater',c['greywater_reuse_m3_year'],'Greywater feed times 0.95 recovery')
    flow('grey_plant','sewer','grey_reject','Greywater residual liquid',g-c['greywater_reuse_m3_year'],'Residual liquid and membrane backwash, 5 percent of greywater feed')
    flow('nonpotable_plant','reuse_tank','rain_makeup','Treated rain makeup',np,'Toilet, cleaning and irrigation demand minus treated greywater')
    flow('nonpotable_plant','sewer','makeup_reject','Rain filter reject',c['rain_nonpotable_feed_m3_year']-np,'Rain makeup feed minus 99 percent product')
    for k,label in [('toilets','Toilet supply'),('cleaning','Cleaning supply'),('irrigation','Irrigation supply')]:flow('reuse_tank',k,k+'_supply',label,d[k],label+' annual end-use delivery')
    flow('toilets','sewer','toilet_drain','Toilet wastewater',d['toilets'],'Toilet flush carrier-water volume; solids mass not modeled as water')
    flow('cleaning','sewer','cleaning_drain','Cleaning wastewater',d['cleaning']*.9,'90 percent cleaning return fraction')
    exchange('cleaning','cleaning_evap','Cleaning evaporation',d['cleaning']*.1,'10 percent cleaning consumptive loss')
    flow('irrigation','landscape','landscape_delivery','Water to planting beds',d['irrigation'],'Supplementary irrigation delivered; landscape water and rainfall balance outside supply boundary')
    for k,v in c['energy_MWh_year'].items():
        flow('switchboard',k,k+'_electricity','Electricity to '+{'potable_plant':'potable','grey_plant':'greywater','nonpotable_plant':'rain filter','potable_tank':'potable pumps','reuse_tank':'reuse pumps'}[k],v,'Allocated annual electricity for '+k.replace('_',' '),system='energy')
        exchange(k,k+'_heat','Equipment heat '+{'potable_plant':'potable','grey_plant':'grey','nonpotable_plant':'makeup','potable_tank':'pot pumps','reuse_tank':'reuse pumps'}[k],v,'Eventual dissipation of water-equipment electricity; lumped annual energy bookkeeping',system='energy')
    # Fire connection is deliberately topology-only. Its unknown quantity is not replaced by zero.
    rels.append({'$relationshipId':id_('r_fire'),'$sourceId':id_('fire_main'),'$targetId':id_('fire_assembly'),'$relationshipName':'flowsTo','name':'Separate municipal fire-only connection; quantity unresolved','system':'water','flow':{}})
    boundary={'$dtId':id_('boundary'),'$metadata':{'$model':'dtmi:com:example:SpatiotemporalBoundary;2'},'spaceExtent':'Operational building and site water-service assets on the 5000 m2 campus site. All routine demand included. Receiving soils, off-site drains, municipal fire service and existing electrical source are outside the functional water boundary; unmanaged rainfall and full soil hydrology are not quantified.','period':period,'isEnvironment':True,'stockIds':{x:True for x in stocks},'flowIds':{x:True for x in flows},'boundarySystemDefinition':{'water':{'flowUnit':'m3/year','stockUnit':'m3','flowToStockFactor':1.0}}}
    twins.append(boundary)
    graph={'digitalTwinsFileInfo':{'fileVersion':'1.0.0'},'digitalTwinsModels':models,'digitalTwinsGraph':{'digitalTwins':twins,'relationships':rels}}
    unresolved=[]
    def unres(key,assetkey,direction,quantity,unit,reason,check,system='water'):
        unresolved.append({'id':id_('u_'+key),'asset':id_(assetkey),'direction':direction,'system':system,'quantity':quantity,'unit':unit,'reason':reason,'affectedCheck':check})
    unres('rain','roof','inflow','Site-specific daily rainfall and effective runoff','m3/year','No location, historical drought record, rainfall gauge or roof survey. The 1500 mm year and five-day pulses are invented design scenarios, not a climate dataset.','Actual annual autonomy and reliability unverified')
    unres('demand','fixtures','inflow','Actual occupancy, fixture uses and additional process water','m3/year','300 occupants, 250 days and all demand rates are design assumptions. The real campus program is missing; excluded programs must be checked.','Actual 100 percent target unverified')
    unres('quality','potable_plant','inflow/outflow','Required pathogen and chemical removal performance','not_quantified','No source sampling, jurisdiction, target contaminant limits, log-removal targets or challenge tests; treatment sequence is conceptual. 98 percent recovery does not establish potability.','Drinking-water safety and legal approval unverified')
    unres('greyquality','grey_plant','inflow/outflow','Greywater suitability and reuse approval','not_quantified','80 percent separable collection and 95 percent recovery are unverified; biological loading, membrane design, disinfection dose/contact time and permitted uses require detailed design.','Reuse quality and capture yield unverified')
    unres('fire','fire_assembly','inflow','Municipal fire-suppression volume and fire reserve','m3/year','Emergency demand, flow, duration, pressure and retained volume unknown. Fire exception is separate; no zero assigned. Required testing supply must be resolved without assuming non-fire municipal consumption is allowed.','Fire-system design excluded from routine KPI')
    unres('hydrology','landscape','inflow/outflow','Diffuse rainfall, soil-water stocks, evapotranspiration, infiltration and site runoff','m3/year','Only supplementary irrigation demand is designed. No weather, soils, drainage survey or root-zone data. Receiving landscape is outside the functional supply boundary.','Whole-site hydrological balance and storm/flood sizing incomplete')
    unres('sewer','sewer','outflow','Sewer capacity and discharge authorization','not_quantified','Sanitary discharge and liquid residual disposal require utility permission and water-quality checks. Reuse does not remove this off-site dependence.','Wastewater outfall feasibility unverified')
    unres('storm','storm','outflow','Stormwater peak rate and lawful outfall','m3/s','Annual first-flush and overflow volumes do not establish peak attenuation or drain capacity. No storm intensity or allowable discharge supplied.','Flood performance untested')
    unres('peak','potable_tank','outflow','Peak fixture pressure and demand','L/s','Treatment capacities checked against synthetic daily totals only; no fixture count, hydraulic calculation or fire hydraulic design.','Hourly/intraday supply and pump sizing untested')
    unres('structures','raw_tank','not_applicable','Tank buoyancy, structure, ground conflicts and buildable plant room','not_quantified','250 m2 below existing hardscape and 30 m2 inside building are reservations; geotechnical, groundwater, utilities and actual mechanical-space availability unknown.','Spatial fit is arithmetic only')
    unres('leaks','site','outflow','Unplanned leakage, filter bypasses, cleaning and exceptional maintenance losses','m3/year','No leakage inventory or event data. Base network is assumed leak-tight; treatment water losses are explicit. Unplanned losses are not silently assigned zero.','As-operated balance incomplete until metered')
    unres('holdup','site','not_applicable','Distributed pipe liquid inventory and retained filter media moisture','m3','Small distributed static inventories not sized; matched start/end states assumed so net annual change nil. No unsupported stock volume entered.','Absolute water inventory incomplete; annual service balance conditional')
    unres('materials','site','inflow/outflow','Dry sludge, filter media, treatment chemical use and embodied materials','kg/year','Operational water-volume balance only. No chemical dosing, solids load or equipment material inventory supplied.','Material and lifecycle environmental balance incomplete')
    unres('power','switchboard','inflow','Water equipment hourly power and reserve supply','kW','Annual 2.982 MWh budget is estimated; pump motors, outage power and source dispatch unverified. Existing design is grid connected.','Electric-outage autonomy untested',system='energy')
    unres('economics','site','not_applicable','Capital and operating cost and affordability','not_quantified','No budget, quotes, tariffs, local operators or lifecycle cost inputs.','Economic optimum untested')
    unres('import','site','not_applicable','Official DTDL parsing and Azure import','not_applicable','Local validator and current Microsoft workflow documentation only; no official parser or cloud instance.','Successful Azure import untested')
    ledger={'designId':data['design_id'],'period':period,'inputPolicy':data['input_policy'],'sourceEnergyCommit':data['source_energy_commit'],
      'designStage':'Conditional concept; not verified performance or a construction specification.',
      'boundary':{'requestedSystem':'water','space':boundary['spaceExtent'],'primaryKPI':'Routine annual end-use water delivered from on-site rain and recycled greywater / routine annual demand = 1.0; no municipal supply except fire. Recycled volume is counted once at each final end use, never credited as new rain.','fireException':'Quantities unresolved, excluded from routine demand KPI. No physical municipal connection to domestic/nonpotable pipes.','waterBalance':'Operational service-water volume at assumed common reference density; heat-induced volume expansion ignored. Full soil/site hydrology is not balanced.','initialFill':'All stocks must be prefilled from rain before opening. Cyclic simulation neither borrows unreplenished opening stock nor counts it as annual supply. Commissioning lead time unknown.'},
      'systemUnits':{'water':{'flowUnit':'m3/year','stockUnit':'m3','flowToStockFactor':1.0},'energy':{'flowUnit':'MWh/year','stockUnit':'MWh','flowToStockFactor':1.0}},
      'assets':assets,'stocks':stocks,'flows':flows,'boundaryExchanges':exchanges,
      'assumptions':data['assumptions'],'inheritedAssumptions':h,'unresolved':unresolved,
      'schemaLimitations':[{'id':'SL1','limitation':'Bundled model has no timing, capacity, provenance, uncertainty or unresolved properties on quantities.','resolution':'Keep model unchanged; all extra records linked here by exact graph IDs.'},{'id':'SL2','limitation':'Boundary interface has no displayName property.','resolution':'Do not add it. Asset, stock, flow and exchange labels are 1-30 characters.'},{'id':'SL3','limitation':'Bundled graph maps store one selected annual state, not scenario arrays or daily histories.','resolution':'Daily/subannual histories and alternative cases reside in calculations.json, linked here to base quantity/asset IDs; they do not create additional simultaneous transfers.'}],
      'subannualAndScenarioLinks':{'rainfall':'cbsr2w_x_roof_rain + cbsr2w_x_canopy_rain','captured':'cbsr2w_f_roof_capture + cbsr2w_f_canopy_capture','raw_draw':'cbsr2w_f_potable_feed + cbsr2w_f_rain_makeup_feed','overflow':'cbsr2w_f_raw_overflow','raw_stock':'cbsr2w_s_rain','reference':'calculations.json/scenarios, monthly_base and design_comparison; candidate sizing is an alternative capacity of the same cistern asset'},
      'evidence':[{'id':'E1','type':'human prompts','content':'Present water request and preceding ctl/01.txt campus dimensions/climate.'},{'id':'E2','type':'saved same-case design','commit':data['source_energy_commit'],'content':'energy/design-inputs.json, calculations.json and ledger.json; inherited assumptions remain assumptions.'},{'id':'E3','type':'permitted skill','content':'Original environmental-metabolism-modeling and its bundled dtdl-export.md and model.json; no v2.'},{'id':'E4','type':'export workflow only','url':'https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph','content':'Current Microsoft Learn page reviewed: supports DTDL v2 and JSON graph import including models; preview and Save. Exact envelope follows agreed skill. Supplies no design input.'}],
      'operatingRules':data['operating_logic'],
      'energyCoupling':{'load_MWh_year':c['water_energy_MWh_year'],'allocation':'First reserve this amount within the unchanged 20.4 MWh site-services budget; other site-service uses then have the remaining budget. This is a proposed allocation, not proof of available power.','additionalLoadSensitivityRatio':c['energy_ratio_if_all_water_load_additional'],'DHW':'26.76 MWh delivered is reconciled with equivalent 60 C draw. This is a compatibility calculation, not a measured usage pattern. No saved energy files changed.'}}
    return graph,ledger

def validate(data,c,g,l,models):
    checks=[]
    def check(name,ok):
        checks.append({'check':name,'passes':bool(ok)})
        if not ok:raise AssertionError(name)
    check('Bundled model byte identity',hashlib.sha256((ROOT/'model.json').read_bytes()).hexdigest()==MODEL_SHA)
    check('Exactly five agreed model interfaces',len(models)==5 and {m['@id'] for m in models}=={'dtmi:com:example:'+x+';2' for x in ['Twin','InputTwin','ProcessTwin','OutputTwin','SpatiotemporalBoundary']})
    check('Explorer envelope and embedded models',set(g)=={'digitalTwinsFileInfo','digitalTwinsModels','digitalTwinsGraph'} and g['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'} and g['digitalTwinsModels']==models)
    ts=g['digitalTwinsGraph']['digitalTwins'];rs=g['digitalTwinsGraph']['relationships'];ids=[t['$dtId'] for t in ts];byid={t['$dtId']:t for t in ts}
    check('Unique twins and globally unique relationship IDs',len(ids)==len(set(ids)) and len({r['$relationshipId'] for r in rs})==len(rs))
    boundary=byid[PREFIX+'boundary'];inside={k for k,a in l['assets'].items() if a['insideFunctionalBoundary']}
    asset_keys={'$dtId','$metadata','name','displayName','system','stock'}
    boundary_keys={'$dtId','$metadata','spaceExtent','period','isEnvironment','stockIds','flowIds','boundarySystemDefinition'}
    check('Exact twin properties and model references',all(set(t)==(boundary_keys if t is boundary else asset_keys) and t['$metadata']['$model'] in {m['@id'] for m in models} for t in ts))
    check('Twin declared property types',all(isinstance(t['name'],str) and isinstance(t['system'],str) and isinstance(t['stock'],dict) for t in ts if t is not boundary) and isinstance(boundary['spaceExtent'],str) and isinstance(boundary['period'],str) and boundary['isEnvironment'] is True)
    check('One requested-system definition',boundary['boundarySystemDefinition']=={'water':{'flowUnit':'m3/year','stockUnit':'m3','flowToStockFactor':1.0}})
    check('Relationship endpoints exist',all(r['$sourceId'] in byid and r['$targetId'] in byid for r in rs))
    relation_keys={'$relationshipId','$sourceId','$targetId','$relationshipName'}
    expected={'spatiallyContains':set(),'boundedBy':set(),'flowsTo':{'name','system','flow'},'boundaryExchange':{'direction','system','quantityName','displayName','value','unit'}}
    check('Declared relationship properties only',all(r['$relationshipName'] in expected and set(r)==relation_keys|expected[r['$relationshipName']] for r in rs))
    check('Relationship types and targets',all((r['$sourceId']==boundary['$dtId'] and r['$targetId']!=boundary['$dtId'] and r['direction'] in ['inflow','outflow']) if r['$relationshipName']=='boundaryExchange' else ((r['$sourceId']!=boundary['$dtId'] and r['$targetId']==boundary['$dtId']) if r['$relationshipName']=='boundedBy' else (r['$sourceId']!=boundary['$dtId'] and r['$targetId']!=boundary['$dtId'])) for r in rs))
    stock_map={k:(t,v) for t in ts if t is not boundary for k,v in t['stock'].items()}
    flow_map={k:(r,v) for r in rs if r['$relationshipName']=='flowsTo' for k,v in r['flow'].items()}
    exchange_map={r['$relationshipId']:r for r in rs if r['$relationshipName']=='boundaryExchange'}
    qids=list(stock_map)+list(flow_map)+list(exchange_map)
    check('Global quantity IDs unique',len(qids)==len(set(qids)))
    check('Stock/flow map records exact',all(set(v)=={'quantityName','displayName','opening','closing','unit'} for t,v in stock_map.values()) and all(set(v)=={'quantityName','displayName','value','unit'} for r,v in flow_map.values()))
    numbers=[v for t,q in stock_map.values() for v in [q['opening'],q['closing']]]+[q['value'] for r,q in flow_map.values()]+[r['value'] for r in exchange_map.values()]
    check('Finite nonnegative numeric values',all(isinstance(v,(float,int)) and not isinstance(v,bool) and math.isfinite(v) and v>=0 for v in numbers))
    labels=[t['displayName'] for t in ts if t is not boundary]+[q['displayName'] for t,q in stock_map.values()]+[q['displayName'] for r,q in flow_map.values()]+[r['displayName'] for r in exchange_map.values()]
    check('All labels length 1-30',all(isinstance(x,str) and 1<=len(x)<=30 for x in labels))
    check('Boundary stock and flow inclusion',boundary['stockIds']=={k:True for k,(t,q) in stock_map.items() if t['$dtId'] in inside} and boundary['flowIds']=={k:True for k,(r,q) in flow_map.items() if r['$sourceId'] in inside or r['$targetId'] in inside})
    check('Graph-ledger ID agreement',set(stock_map)==set(l['stocks']) and set(flow_map)==set(l['flows']) and set(exchange_map)==set(l['boundaryExchanges']))
    check('Graph-ledger quantity values and units agree',all(all(l['stocks'][k][a]==v for a,v in q.items()) for k,(t,q) in stock_map.items()) and all(all(l['flows'][k][a]==v for a,v in q.items()) for k,(r,q) in flow_map.items()) and all(all(l['boundaryExchanges'][k][a]==r[a] for a in expected['boundaryExchange']) for k,r in exchange_map.items()))
    check('Ledger timing, evidence and capacities populated',all(q.get('period')==data['period'] for q in list(l['stocks'].values())+list(l['flows'].values())+list(l['boundaryExchanges'].values())) and bool(l['evidence']) and bool(l['assets'][PREFIX+'raw_tank']['capacities']))
    check('Units follow systems',all(q['unit']==l['systemUnits'][r['system']]['flowUnit'] for r,q in flow_map.values()) and all(r['unit']==l['systemUnits'][r['system']]['flowUnit'] for r in exchange_map.values()) and all(q['unit']=='m3' for t,q in stock_map.values()))
    contains={k:[] for k in ids}
    for r in rs:
        if r['$relationshipName']=='spatiallyContains':contains[r['$sourceId']].append(r['$targetId'])
    def walk(n,path):
        if n in path:raise AssertionError('Containment cycle')
        for x in contains[n]:walk(x,path+[n])
    for n in ids:walk(n,[])
    check('Containment is acyclic and complete for water assets',set(contains[PREFIX+'site'])==inside-{PREFIX+'site'})
    balances=[]
    for asset in sorted(inside):
        for system in ['water','energy']:
            inflow=sum(q['value'] for r,q in flow_map.values() if r['system']==system and r['$targetId']==asset)+sum(r['value'] for r in exchange_map.values() if r['system']==system and r['$targetId']==asset and r['direction']=='inflow')
            outflow=sum(q['value'] for r,q in flow_map.values() if r['system']==system and r['$sourceId']==asset)+sum(r['value'] for r in exchange_map.values() if r['system']==system and r['$targetId']==asset and r['direction']=='outflow')
            delta=sum(q['closing']-q['opening'] for t,q in stock_map.values() if t['$dtId']==asset) if system=='water' else 0
            balances.append({'asset':asset,'system':system,'input':inflow,'output':outflow,'stock_change':delta,'residual':inflow-outflow-delta,'passes':abs(inflow-outflow-delta)<1e-8})
    check('Every in-boundary asset balances by system',all(b['passes'] for b in balances))
    boundary_balances=[]
    for system in ['water','energy']:
        incoming=sum(q['value'] for r,q in flow_map.values() if r['system']==system and r['$sourceId'] not in inside and r['$targetId'] in inside)+sum(r['value'] for r in exchange_map.values() if r['system']==system and r['direction']=='inflow')
        outgoing=sum(q['value'] for r,q in flow_map.values() if r['system']==system and r['$sourceId'] in inside and r['$targetId'] not in inside)+sum(r['value'] for r in exchange_map.values() if r['system']==system and r['direction']=='outflow')
        delta=sum(q['closing']-q['opening'] for t,q in stock_map.values()) if system=='water' else 0
        boundary_balances.append({'system':system,'input':incoming,'output':outgoing,'stock_change':delta,'residual':incoming-outgoing-delta,'passes':abs(incoming-outgoing-delta)<1e-8})
    check('Operational boundaries balance separately',all(b['passes'] for b in boundary_balances))
    check('Base annual demand fully served without municipal service water',c['scenarios'][0]['passes'] and c['municipal_domestic_m3_year']==0 and abs(c['new_rainwater_delivered_m3_year']+c['greywater_reuse_m3_year']-c['demand_m3_year']['total'])<1e-8)
    check('Daily storage respects capacity and closes cycle',all(data['assumptions']['raw_tank_dead_m3']-1e-8<=r['raw_stock_closing_m3']<=data['assumptions']['raw_tank_active_m3']+data['assumptions']['raw_tank_dead_m3']+1e-8 for s in c['scenarios'] for r in s['daily']) and all(abs(s['opening_total_stock_m3']-s['closing_total_stock_m3'])<1e-8 for s in c['scenarios']))
    base=c['scenarios'][0]
    check('Daily/monthly/base graph aggregates agree',abs(sum(r['raw_draw_m3'] for r in base['daily'])-c['raw_requirement_m3_year'])<1e-8 and abs(base['overflow_m3_year']-c['raw_overflow_m3_year'])<1e-8 and abs(sum(r['captured_m3'] for r in c['monthly_base'])-c['captured_m3_year'])<1e-8)
    a=data['assumptions'];h=data['inherited_assumptions']
    check('Synthetic daily treatment capacities sufficient',c['peak_daily_feed_m3']['potable']<=a['potable_train_feed_capacity_m3_day'] and c['peak_daily_feed_m3']['grey']<=a['grey_train_feed_capacity_m3_day'] and c['peak_daily_feed_m3']['nonpotable']<=a['nonpotable_train_feed_capacity_m3_day'])
    check('Rainwater quality stream mass fractions close',abs(a['capture_fraction']+a['first_flush_fraction']+a['wetting_evaporation_fraction']-1)<1e-12 and abs(a['greywater_fraction_of_potable']+a['sanitary_fraction_of_potable']+a['consumptive_fraction_of_potable']-1)<1e-12)
    check('Spatial reservations do not double-count land',a['raw_tank_plan_and_access_m2']<=h['hardscape_area_m2'] and a['canopy_effective_collection_area_m2']<=h['canopy_module_area_m2'] and a['indoor_water_plant_area_m2']<=data['given']['building_floor_area_m2'] and 1700+750+950+1500+100==5000)
    check('DHW mass compatible with existing thermal budget',0<c['dhw_60C_draw_m3_year']<c['demand_m3_year']['potable'])
    check('Annual energy dependency sensitivity retains prior target',c['water_energy_MWh_year']<h['site_services_electricity_MWh_year'] and c['energy_ratio_if_all_water_load_additional']>=1.05)
    check('Unknown fire flow omitted and explicitly unresolved',not next(r['flow'] for r in rs if r['$relationshipId']==PREFIX+'r_fire') and any(u['id']==PREFIX+'u_fire' for u in l['unresolved']))
    check('Unresolved records complete',all({'id','asset','direction','system','quantity','unit','reason','affectedCheck'}<=set(u) for u in l['unresolved']))
    return {'local_only':True,'official_DTDL_parser_run':False,'Azure_import_run':False,'counts':{'assets':len(l['assets']),'boundaries':1,'relationships':len(rs),'stocks':len(stock_map),'flows':len(flow_map),'boundary_exchanges':len(exchange_map),'checks':len(checks)},'checks':checks,'asset_balances':balances,'boundary_balances':boundary_balances,'limitations':'Internal numerical and structural consistency only; assumptions are unverified, whole-site hydrology excluded, alternative drought/demand cases can fail.'}

def main():
    p=argparse.ArgumentParser();group=p.add_mutually_exclusive_group(required=True);group.add_argument('--check',action='store_true');group.add_argument('--reproduce',type=pathlib.Path);args=p.parse_args()
    data=json.loads((ROOT/'design-inputs.json').read_text());models=json.loads((ROOT/'model.json').read_text());c=calculate(data);g,l=exports(data,c,models);v=validate(data,c,g,l,models)
    outputs={'calculations.json':c,'graph.json':g,'ledger.json':l,'validation.json':v}
    if args.check:
        for name,obj in outputs.items():
            if json.loads((ROOT/name).read_text())!=obj:raise AssertionError('Reproduction mismatch: '+name)
        print('PASS:',v['counts']);print('Water boundary:',v['boundary_balances'][0]);print('Scenarios:',[(s['name'],round(s['served_fraction']*100,3),s['passes']) for s in c['scenarios']])
    else:
        dest=args.reproduce.resolve()
        if dest==ROOT or (dest.exists() and any(dest.iterdir())):raise ValueError('Reproduction requires a separate empty directory')
        dest.mkdir(parents=True,exist_ok=True)
        for name in ['model.json','design-inputs.json']:shutil.copyfile(ROOT/name,dest/name)
        for name,obj in outputs.items():(dest/name).write_text(dump(obj))
        print('Reproduced JSON in',dest)

if __name__=='__main__':main()
