#!/usr/bin/env python3
"""Read-only reproducible water budget and local export validation. No network."""
import json, math, sys, calendar
from pathlib import Path
D=Path(__file__).resolve().parent
def calculate(i):
    d=i['days']; p=i['potable_m3_day']; pc=i['potable_consumptive_m3_day']; t=i['toilet_m3_day']; j=i['janitorial_m3_day']
    w=p-pc+t+j; treated=w*d; recovered=treated*i['recovery_fraction']; surplus=recovered-(t+j)*d
    irrig=i['irrigated_area_m2']*i['irrigation_depth_m_year']; rain_need=irrig-surplus
    catch=i['roof_area_m2']+i['canopy_area_m2']; rain_capture=catch*i['annual_rain_m']*i['capture_fraction']
    plant=sum(i[k] for k in ['irrigated_area_m2','terrace_area_m2','other_planting_area_m2'])
    rain_overflow=rain_capture-rain_need
    storm=catch*i['annual_rain_m']*(1-i['capture_fraction'])+i['pavement_area_m2']*i['annual_rain_m']*i['paving_runoff_fraction']+plant*i['annual_rain_m']*(1-i['planting_rain_ET_fraction'])+rain_overflow
    et=plant*i['annual_rain_m']*i['planting_rain_ET_fraction']+i['pavement_area_m2']*i['annual_rain_m']*(1-i['paving_runoff_fraction'])+irrig
    daily_surplus=surplus/d; max_season=daily_surplus*(d-i['irrigation_days']); initial_season=daily_surplus*94
    dry_need=(irrig/i['irrigation_days']-daily_surplus)*i['dry_test_days']
    storm_cap=i['storm_vault_usable_m3']+i['storm_terrace_usable_m3']; event=i['site_area_m2']*i['storm_test_depth_mm']/1000
    initial_rain=i['rain_usable_m3']; rs=initial_rain; ss=initial_season; monthly=[]
    for m in range(1,13):
        nd=calendar.monthrange(2025,m)[1]; irr=irrig/i['irrigation_days']*i['monthly_irrigation_days'][m-1]
        rr=surplus/i['irrigation_days']*i['monthly_irrigation_days'][m-1]
        prev_ss=ss; ss+=daily_surplus*nd-rr; prev_rs=rs
        capture=catch*i['monthly_rain_mm'][m-1]/1000*i['capture_fraction']; need=irr-rr
        overflow=max(0.,rs+capture-need-i['rain_usable_m3']); rs+=capture-need-overflow
        monthly.append({'month':m,'days':nd,'rain_capture_m3':capture,'irrigation_m3':irr,'reclaimed_irrigation_m3':rr,'rain_irrigation_m3':need,'rain_opening_m3':prev_rs,'rain_closing_m3':rs,'rain_overflow_m3':overflow,'reclaimed_opening_m3':prev_ss,'reclaimed_closing_m3':ss})
    r={'annual_wastewater_m3':treated,'wastewater_m3_day':w,'annual_recovered_m3':recovered,'annual_treated_residual_water_m3':treated-recovered,'toilet_m3_year':t*d,'janitorial_m3_year':j*d,'potable_m3_year':p*d,'potable_consumptive_m3_year':pc*d,'potable_wastewater_m3_year':(p-pc)*d,'irrigation_m3_year':irrig,'reclaimed_irrigation_m3_year':surplus,'rain_irrigation_m3_year':rain_need,'rain_capture_m3_year':rain_capture,'rain_overflow_m3_year':rain_overflow,'storm_outfall_m3_year':storm,'site_ET_m3_year':et,'precipitation_m3_year':i['site_area_m2']*i['annual_rain_m'],'boundary_in_m3':i['site_area_m2']*i['annual_rain_m']+p*d,'boundary_out_m3':storm+et+pc*d+treated-recovered,'boundary_residual_m3':i['site_area_m2']*i['annual_rain_m']+p*d-storm-et-pc*d-treated+recovered,'reclaimed_daily_surplus_m3':daily_surplus,'seasonal_opening_closing_m3':initial_season,'seasonal_peak_m3':max_season,'seasonal_spare_m3':i['seasonal_reclaimed_usable_m3']-max_season,'additional_no_irrigation_days':(i['seasonal_reclaimed_usable_m3']-max_season)/daily_surplus,'dry_test_rain_draw_m3':dry_need,'dry_test_rain_closing_m3':i['rain_usable_m3']-dry_need,'dry_autonomy_days':i['rain_usable_m3']/(irrig/i['irrigation_days']-daily_surplus),'raw_emergency_days':(i['raw_equalization_usable_m3']-i['raw_normal_inventory_m3'])/w,'sludge_30day_water_m3':(treated-recovered)/d*30,'storm_capacity_m3':storm_cap,'storm_event_m3':event,'storm_margin_m3':storm_cap-event,'storm_max_depth_mm':storm_cap/i['site_area_m2']*1000,'storm_drawdown_l_s':event/i['post_storm_drawdown_hours']/3.6,'full_storm_drawdown_l_s':storm_cap/i['post_storm_drawdown_hours']/3.6,'monthly':monthly,'energy_increment_over_frozen_pumps_mwh_year':max(0,i['water_electricity_mwh_year_allowance']-i['previous_site_pump_allowance_mwh_year'])}
    r['residual_peak_31day_m3']=1.+(treated-recovered)/d*31
    r['energy_nominal_coverage_with_increment']=i['previous_pv_mwh_year']/(i['previous_total_energy_mwh_year']+r['energy_increment_over_frozen_pumps_mwh_year'])
    r['scenarios']=[{'name':'Nominal annual nonpotable','demand_m3':irrig+(t+j)*d,'municipal_nonpotable_m3':0.,'status':'conditional pass; assumed demands and rainfall'}, {'name':'60-day dry, daily surplus only','required_rain_m3':dry_need,'available_rain_m3':i['rain_usable_m3'],'status':'pass if tank initially full and treatment sustained'}, {'name':'90-day dry, daily surplus only','required_rain_m3':dry_need*1.5,'shortfall_m3':max(0,dry_need*1.5-i['rain_usable_m3']),'status':'fail'}, {'name':'No irrigation year','reclaimed_surplus_m3':surplus,'increase_beyond_empty_seasonal_capacity_m3':surplus-i['seasonal_reclaimed_usable_m3'],'overflow_from_cyclic_opening_m3':initial_season+surplus-i['seasonal_reclaimed_usable_m3'],'status':'fail without separately permitted effluent endpoint or occupancy limit'}, {'name':'100 mm storm, empty storage','event_m3':event,'margin_m3':storm_cap-event,'status':'volumetric pass; actual 5-year depth unknown'}, {'name':'125 mm storm','event_m3':i['site_area_m2']*.125,'shortfall_m3':i['site_area_m2']*.125-storm_cap,'status':'fail'}, {'name':'100 mm storm, 20% occupied','event_m3':event,'available_m3':storm_cap*.8,'shortfall_m3':event-storm_cap*.8,'status':'fail'}, {'name':'8-day treatment outage','raw_accumulation_m3':w*8,'raw_reserve_m3':i['raw_equalization_usable_m3']-i['raw_normal_inventory_m3'],'rain_flushing_janitorial_m3':(t+j)*8,'status':'capacity pass only; no untreated bypass; stop occupancy before reserve exhausted'}]
    return r
def validate(graph,ledger,models,scenario):
    checks=[]
    def ck(label,v):
        checks.append({'check':label,'pass':bool(v)})
    def num(v): return isinstance(v,(float,int)) and not isinstance(v,bool) and math.isfinite(v)
    g=graph['digitalTwinsGraph']; ts=g['digitalTwins']; rels=g['relationships']; ids={t['$dtId'] for t in ts}; mids={m['@id'] for m in models}
    ck('envelope version',graph['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'})
    ck('included exact model definitions',graph['digitalTwinsModels']==models)
    ck('unique twin IDs',len(ids)==len(ts)); ck('unique relationship IDs',len({r['$relationshipId'] for r in rels})==len(rels))
    bs=[t for t in ts if t['$metadata']['$model'].endswith('SpatiotemporalBoundary;2')]; ck('one boundary',len(bs)==1); b=bs[0]
    ck('only requested water system',set(b['boundarySystemDefinition'])=={'water'})
    stocks={}; flows={}; balances={t['$dtId']:0. for t in ts if t!=b}; containment={}
    inside={k for k,a in ledger['assets'].items() if a['insideBoundary'] and a['scenario']==scenario}
    for t in ts:
        tid=t['$dtId']; ck(tid+' exact model',t['$metadata']['$model'] in mids)
        allowed={'$dtId','$metadata','spaceExtent','period','isEnvironment','stockIds','flowIds','boundarySystemDefinition'} if t==b else {'$dtId','$metadata','name','displayName','system','stock'}
        ck(tid+' properties',set(t)==allowed)
        if t==b: continue
        ck(tid+' label',isinstance(t['displayName'],str) and 1<=len(t['displayName'])<=30)
        for sid,s in t['stock'].items():
            ck(sid+' unique',sid not in stocks); stocks[sid]=s
            ck(sid+' fields',set(s)=={'quantityName','displayName','opening','closing','unit'})
            ck(sid+' values',all(num(s[k]) for k in ['opening','closing']))
            ck(sid+' stock unit',s['unit']=='m3')
            ck(sid+' capacity',0<=s['opening']<=ledger['stocks'][sid]['usable_capacity_m3'] and 0<=s['closing']<=ledger['stocks'][sid]['usable_capacity_m3'])
            ck(sid+' label',1<=len(s['displayName'])<=30)
            ck(sid+' ledger',all(ledger['stocks'][sid][k]==v for k,v in s.items()))
            ck(sid+' time',bool(ledger['stocks'][sid]['period']))
            if s['unit']=='m3': balances[tid]-=s['closing']-s['opening']
    for r in rels:
        rid=r['$relationshipId']; a=r['$sourceId']; z=r['$targetId']; typ=r['$relationshipName']; base={'$relationshipId','$sourceId','$targetId','$relationshipName'}
        ck(rid+' endpoints',a in ids and z in ids)
        ck(rid+' relationship',typ in ['spatiallyContains','boundedBy','flowsTo','boundaryExchange'])
        if typ=='spatiallyContains': containment.setdefault(a,[]).append(z); ck(rid+' properties',set(r)==base)
        elif typ=='boundedBy': ck(rid+' boundary target',z==b['$dtId']); ck(rid+' properties',set(r)==base)
        elif typ=='flowsTo':
            ck(rid+' properties',set(r)==base|{'name','system','flow'})
            for fid,f in r['flow'].items():
                ck(fid+' unique',fid not in flows and fid not in stocks); flows[fid]=f
                ck(fid+' fields',set(f)=={'quantityName','displayName','value','unit'})
                ck(fid+' value',num(f['value']) and f['value']>=0); ck(fid+' label',1<=len(f['displayName'])<=30)
                ck(fid+' ledger',all(ledger['flows'][fid][k]==v for k,v in f.items()))
                ck(fid+' time',bool(ledger['flows'][fid]['period']))
                ck(fid+' water unit',r['system']!='water' or f['unit']==b['boundarySystemDefinition']['water']['flowUnit'])
                if r['system']=='water': balances[a]-=f['value']; balances[z]+=f['value']
        else:
            ck(rid+' properties',set(r)==base|{'direction','system','quantityName','displayName','value','unit'})
            ck(rid+' boundary source',a==b['$dtId']); ck(rid+' value',num(r['value']) and r['value']>=0); ck(rid+' label',1<=len(r['displayName'])<=30)
            ck(rid+' ledger',all(ledger['exchanges'][rid][k]==r[k] for k in ['direction','system','quantityName','displayName','value','unit']))
            ck(rid+' quantity unit',r['unit']==(b['boundarySystemDefinition']['water']['flowUnit'] if r['system']=='water' else ledger['systemUnits'][r['system']]['flowUnit']))
            if r['system']=='water': balances[z]+=r['value']*(1 if r['direction']=='inflow' else -1)
    ck('selected stocks exact',set(b['stockIds'])==set(stocks) and all(b['stockIds'].values()))
    ck('selected flows exact',set(b['flowIds'])==set(flows) and all(b['flowIds'].values()))
    def cyclic(n,path): return n in path or any(cyclic(c,path|{n}) for c in containment.get(n,[]))
    ck('no containment cycles',not any(cyclic(n,set()) for n in containment))
    for a,v in balances.items():
        if a in inside: ck(a+' water balance',abs(v)<1e-7)
    return {'scenario':scenario,'checks':checks,'passed':sum(c['pass'] for c in checks),'failed':[c['check'] for c in checks if not c['pass']],'water_asset_residuals_m3':{k:v for k,v in balances.items() if k in inside},'official_DTDL_parser':False,'Azure_import':False}
def main():
    i=json.loads((D/'inputs.json').read_text()); r=calculate(i); ledger=json.loads((D/'ledger.json').read_text()); models=json.loads((D/'model.json').read_text())
    vr=[validate(json.loads((D/n).read_text()),ledger,models,s) for n,s in [('graph.json','annual'),('storm-event-graph.json','storm24h')]]
    extra=[]
    def ck(n,v):extra.append({'check':n,'pass':bool(v)})
    for fid,result in [('raw-plant','annual_wastewater_m3'),('recovered','annual_recovered_m3'),('residual-water','annual_treated_residual_water_m3'),('flush-supply','toilet_m3_year'),('jan-supply','janitorial_m3_year'),('seasonal-irrig','reclaimed_irrigation_m3_year'),('rain-irrig','rain_irrigation_m3_year'),('irrig-delivery','irrigation_m3_year'),('rain-overflow','rain_overflow_m3_year'),('filter-outfall','storm_outfall_m3_year')]:
        ck('calculation/graph '+fid,abs(ledger['flows']['bgrc-water-f-'+fid]['value']-r[result])<1e-8)
    ck('surface allocation',sum(i[k] for k in ['roof_area_m2','canopy_area_m2','pavement_area_m2','irrigated_area_m2','terrace_area_m2','other_planting_area_m2'])==i['site_area_m2'])
    ck('daily treatment limit',r['wastewater_m3_day']<=i['wastewater_limit_m3_day']+1e-10)
    ck('each treatment train full duty',i['treatment_train_m3_day']>=i['wastewater_limit_m3_day'])
    ck('residual 31day holding',r['residual_peak_31day_m3']<=i['sludge_tank_usable_m3'])
    ck('seasonal nominal maximum',r['seasonal_peak_m3']<=i['seasonal_reclaimed_usable_m3'])
    ck('rain 60day conditional storage',r['dry_test_rain_draw_m3']<=i['rain_usable_m3'])
    ck('annual monthly rain sum',abs(sum(x['rain_capture_m3'] for x in r['monthly'])-r['rain_capture_m3_year'])<1e-8)
    ck('annual monthly irrigation sum',abs(sum(x['irrigation_m3'] for x in r['monthly'])-r['irrigation_m3_year'])<1e-8)
    ck('annual monthly rain overflow sum',abs(sum(x['rain_overflow_m3'] for x in r['monthly'])-r['rain_overflow_m3_year'])<1e-8)
    ck('monthly stock ranges',all(0<=x['rain_closing_m3']<=i['rain_usable_m3'] and -1e-8<=x['reclaimed_closing_m3']<=i['seasonal_reclaimed_usable_m3'] for x in r['monthly']))
    ck('cyclic seasonal stock',abs(r['monthly'][-1]['reclaimed_closing_m3']-r['seasonal_opening_closing_m3'])<1e-8)
    vr.append({'scenario':'calculation agreement','checks':extra,'passed':sum(c['pass'] for c in extra),'failed':[c['check'] for c in extra if not c['pass']]})
    out={'local_checks_passed':sum(v['passed'] for v in vr),'failed':[f for v in vr for f in v['failed']],'graphs':vr,'annual_boundary_residual_m3':r['boundary_residual_m3'],'limitations':'Local structural and arithmetic checks only; not an official DTDL parser, Azure import, hydrologic routing, treatment certification or measured performance.'}
    if '--write' in sys.argv:
        (D/'calculation-results.json').write_text(json.dumps(r,indent=2)+'\n'); (D/'validation.json').write_text(json.dumps(out,indent=2)+'\n')
    else:
        saved=json.loads((D/'calculation-results.json').read_text()); assert saved==r,'Saved calculation results differ'
    print(json.dumps({'checks':out['local_checks_passed'],'failed':out['failed'],'annual_boundary_residual_m3':r['boundary_residual_m3']},indent=2))
    if out['failed'] or abs(r['boundary_residual_m3'])>1e-7: sys.exit(1)
if __name__=='__main__': main()
