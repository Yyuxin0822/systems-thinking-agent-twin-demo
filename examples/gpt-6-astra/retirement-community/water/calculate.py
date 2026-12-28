import json, math, csv
from pathlib import Path
D=Path(__file__).resolve().parent
PFX='rcw_'
K=14400.0
DEPTH=2.2
CAP=14400*DEPTH+960*DEPTH**2+(64/3)*DEPTH**3
END=48*3600
models=json.loads((D/'model.json').read_text(encoding='utf-8'))
results=[]
series=[]
for years,P,reduction,T in [(2,1.57,.53,3600),(10,3.77,.64,3600),(100,7.06,.69,3600),(100,7.06,.69,10800)]:
    sid=f'y{years}'+('_long' if T>3600 else '')
    peak=1.5*P
    S=0.; controlled=spill_total=0.; maxS=maxQ=0.
    for t in range(END):
        def inflow(x): return peak*max(0.,1-abs(x-T)/T)
        a=inflow(t); b=inflow(t+1); slope=b-a
        decay=math.exp(-1/K)
        uncon=S*decay+a*K*(1-decay)+slope*(K-K*K*(1-decay))
        vin=(a+b)/2
        vout=S+vin-uncon
        spill=max(0.,uncon-CAP)
        S=uncon-spill
        controlled+=vout; spill_total+=spill
        maxS=max(maxS,S); maxQ=max(maxQ,vout+spill)
        if t%60==59: series.append([sid,t+1,b,vout+spill,S])
    vol=peak*T
    target=P*(1-reduction)
    results.append(dict(id=sid,years=years,reference_peak_m3_s=P,target_reduction_percent=100*reduction,target_peak_m3_s=target,input_peak_m3_s=peak,triangle_half_duration_s=T,onsite_volume_m3=1.25*P*T,neighbor_volume_m3=.25*P*T,input_volume_m3=vol,controlled_volume_m3=controlled,spill_volume_m3=spill_total,output_volume_m3=controlled+spill_total,closing_stock_m3=S,maximum_stock_m3=maxS,output_peak_m3_s=maxQ,achieved_reduction_percent=100*(1-maxQ/P),peak_pass=maxQ<=target,capacity_pass=spill_total<1e-6,balance_residual_m3=vol-controlled-spill_total-S))
def dump(name,data): (D/name).write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf-8')
dump('calculations.json',{'method':'Exact linear-reservoir solution for piecewise-linear inflow, 1-second routing, end-step spill above capacity; reported discharge is interval average. Four independent scenarios; do not sum.','K_s':K,'usable_capacity_m3':CAP,'basin_bottom_m':[120,120],'active_depth_m':DEPTH,'side_slope_horizontal_to_vertical':4,'freeboard_m':.5,'reserved_land_m2':24000,'accounting_end_s':END,'results':results})
with (D/'hydrographs.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f);w.writerow(['scenario','time_s','inflow_m3_s','outflow_interval_m3_s','stored_m3']);w.writerows(series)
twins=[];rels=[];ledger={'status':'First conceptual design; uncalibrated conditional scenario results, not demonstrated site compliance','systemUnits':{'water':{'flowUnit':'m3/event','stockUnit':'m3','flowToStockFactor':1}},'scenarios':results,'quantities':{},'assets':{},'assumptions':{},'unresolved':[]}
def asset(key,label,role,inside,description):
    twins.append({'$dtId':PFX+key,'$metadata':{'$model':f'dtmi:com:example:{role}Twin;2'},'name':description,'displayName':label,'system':'water','stock':{}})
    ledger['assets'][PFX+key]={'insideBoundary':inside,'description':description}
    return twins[-1]
site=asset('site','Retirement community','Process',True,'Eight-hectare retirement community site assembly')
catch=asset('catchment','Site catchment','Input',True,'On-site roofs, pavement and landscaped runoff collection catchment')
neighbor=asset('neighbor','Neighbor catchment','Input',False,'Adjacent contributing land catchment; delineation unresolved')
forebay=asset('inlet','Inlet and forebay','Process',True,'Vegetated conveyance swale and sediment forebay assembly; no storage or infiltration credit')
basin=asset('basin','Detention basin','Process',True,'Vegetated detention basin, regulated gravity outlet and emergency spillway assembly')
channel=asset('channel','Receiving channel','Output',False,'Downstream receiving drainage channel; surveyed location unresolved')
def rel(id,src,dst,relationship_name,**props):
    r={'$relationshipId':PFX+id,'$sourceId':PFX+src,'$targetId':PFX+dst,'$relationshipName':relationship_name};r.update(props);rels.append(r);return r
rel('site_boundary','site','boundary','boundedBy')
for key in ['catchment','inlet','basin']:rel('contains_'+key,'site',key,'spatiallyContains')
stockIds={};flowIds={}
for r in results:
    sid=r['id'];time={'scenario':sid,'opening_s':0,'closing_s':END,'basis':'independent synthetic event, not additive across scenarios'}
    for key,obj,closing in [('catchment',catch,0.),('inlet',forebay,0.),('basin',basin,r['closing_stock_m3'])]:
        id=PFX+sid+'_'+key+'_water';val={'quantityName':f'Water held in {key}, {sid}','displayName':f'{sid} water','opening':0.,'closing':closing,'unit':'m3'};obj['stock'][id]=val;stockIds[id]=True;ledger['quantities'][id]={**val,**time,'asset':PFX+key,'reason':'Initially empty managed event storage; catchment and inlet ideal transfer elements, not measured physical zeros'}
    for src,dst,vol in [('catchment','inlet',r['onsite_volume_m3']),('neighbor','inlet',r['neighbor_volume_m3']),('inlet','basin',r['input_volume_m3']),('basin','channel',r['output_volume_m3'])]:
        id=PFX+sid+'_'+src+'_'+dst;val={'quantityName':f'Runoff transfer {src} to {dst}, {sid}','displayName':f'{sid} runoff','value':vol,'unit':'m3/event'}
        rel('flow_'+sid+'_'+src+'_'+dst,src,dst,'flowsTo',name=val['quantityName'],system='water',flow={id:val})
        flowIds[id]=True;ledger['quantities'][id]={**val,**time,'source':PFX+src,'target':PFX+dst}
        if src=='basin':ledger['quantities'][id].update(peak_m3_s=r['output_peak_m3_s'],controlled_m3=r['controlled_volume_m3'],spill_m3=r['spill_volume_m3'])
    id=PFX+'effective_runoff_'+sid
    rel('effective_runoff_'+sid,'boundary','catchment','boundaryExchange',direction='inflow',system='water',quantityName=f'Effective storm runoff generated on site, {sid}',displayName=f'{sid} effective runoff',value=r['onsite_volume_m3'],unit='m3/event')
    ledger['quantities'][id]={'value':r['onsite_volume_m3'],'unit':'m3/event',**time,'asset':PFX+'catchment','direction':'inflow','system':'water','displayName':f'{sid} effective runoff','reason':'Effective runoff water entering managed drainage, not gross precipitation. Pre-runoff losses outside process scope.'}
boundary={'$dtId':PFX+'boundary','$metadata':{'$model':'dtmi:com:example:SpatiotemporalBoundary;2'},'spaceExtent':'8-ha site managed stormwater assets; neighboring catchment and receiving channel outside. Gross rainfall-to-runoff partition excluded.','period':'Four independent 0-48 h synthetic event scenarios keyed in ledger; scenario quantities must not be summed','isEnvironment':True,'stockIds':stockIds,'flowIds':flowIds,'boundarySystemDefinition':{'water':{'flowUnit':'m3/event','stockUnit':'m3','flowToStockFactor':1.}}}
twins.append(boundary)
ledger['assumptions']={'reference_scope':'Given predevelopment peaks interpreted as on-site reference. Actual scope unresolved.','onsite_peak_multiplier':1.25,'neighbor_peak_multiplier_of_reference':.25,'coincident_peaks':True,'hydrograph':'Symmetric 2-hour triangle in design cases; 6-hour triangle in stress case','reservoir_law':'Q=S/14400; controlled gravity outlet must be engineered and calibrated to approximate this stage-discharge law','infiltration_and_evaporation_credit':'None in routing; potentially nonzero real losses remain unresolved','geometry':{'bottom_m':[120,120],'active_depth_m':2.2,'side_slope':4,'freeboard_m':.5,'active_capacity_m3':CAP,'outer_freeboard_edge_m':141.6,'reserved_land_m2':24000,'fraction_site':.30},'initial_storage':'Zero event storage, an explicit assumption requiring antecedent-state verification','time_schema':'Scenario, rate peaks and timing stored in linked ledger because agreed DTDL quantity schema has no time/scenario/capacity fields'}
for id,asset,direction,quantity,unit,reason in [('rain','catchment','inflow','Gross precipitation','m3/event','No local rainfall depths or hyetographs; effective runoff modeled instead'),('losses','basin','outflow','Infiltration and evapotranspiration','m3/event','No site soil, groundwater or evaporation data; no credit'),('neighbor_extent','neighbor','inflow','Actual external runoff hydrograph','m3/s','No contributing area, conveyance or timing data; .25 multiplier is a sensitivity assumption'),('sediment','inlet','inflow','Accumulated sediment','kg/event','No sediment concentration or maintenance record'),('outlet','basin','outflow','As-built stage-discharge and tailwater','m3/s','Regulator, ice/blockage and receiving-channel hydraulics unverified')]:
    ledger['unresolved'].append({'id':PFX+id,'asset':PFX+asset,'direction':direction,'system':'water' if unit!='kg/event' else 'sediment','quantity':quantity,'unit':unit,'reason':reason})
ledger['unresolved'].append({'id':PFX+'scope','reason':'Supplied peaks alone cannot establish rainfall, runoff volumes, postdevelopment inflows, critical duration, downstream flood coincidence, geotechnical safety, site fit, cost or permit compliance.'})
dump('graph.json',{'digitalTwinsFileInfo':{'fileVersion':'1.0.0'},'digitalTwinsModels':models,'digitalTwinsGraph':{'digitalTwins':twins,'relationships':rels}})
dump('ledger.json',ledger)
print(json.dumps(results,indent=2));print('capacity',CAP)


