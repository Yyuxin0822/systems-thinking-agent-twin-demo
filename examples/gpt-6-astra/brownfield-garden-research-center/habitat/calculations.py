#!/usr/bin/env python3
"""Read-only reproducer and checker for this frozen habitat scenario.
Run python calculations.py --check; --write is preparation-only.
No external packages, network, service import or prior-snapshot modification.
"""
import argparse,json,math,pathlib,hashlib
D=pathlib.Path(__file__).resolve().parent
P='bgrc-habitat-'
def read(f):return json.loads((D/f).read_text())
def close(a,b):return math.isclose(a,b,abs_tol=1e-8,rel_tol=1e-10)
def run():
 i=read('inputs.json');l=read('ledger.json');model=read('model.json');g=read('graph.json');checks=[]
 def ck(name,ok):
  checks.append({'check':name,'pass':bool(ok)})
  if not ok:raise AssertionError(name)
 ck('exact bundled model hash',hashlib.sha256((D/'model.json').read_bytes()).hexdigest()=='652aac6996f8cbdbdc77a48e93831b6f3721f512793ec7ef8d190d26f70cf3fe')
 def finite(v,path):
  if isinstance(v,float):ck(path+' finite',math.isfinite(v))
  if isinstance(v,list):
   for j,x in enumerate(v):finite(x,path+'/'+str(j))
  if isinstance(v,dict):
   for k,x in v.items():finite(x,path+'/'+k)
 def label(v,path):ck(path+' label',isinstance(v,str) and 1<=len(v)<=30)
 def validate_graph(gr,fn):
  finite(gr,fn);ck(fn+' envelope keys',set(gr)=={'digitalTwinsFileInfo','digitalTwinsModels','digitalTwinsGraph'})
  ck(fn+' file version',gr['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'});ck(fn+' bundled models',gr['digitalTwinsModels']==model)
  ts=gr['digitalTwinsGraph']['digitalTwins'];rs=gr['digitalTwinsGraph']['relationships'];ids={t['$dtId'] for t in ts};mids={m['@id'] for m in model}
  ck(fn+' unique twin IDs',len(ids)==len(ts));ck(fn+' unique relationship IDs',len({r['$relationshipId'] for r in rs})==len(rs))
  stocks={};flows={};inside_ids=set();bounds=[];children={};exchanges={}
  for t in ts:
   ck(t['$dtId']+' model ref',t['$metadata']['$model'] in mids)
   if t['$metadata']['$model'].endswith('SpatiotemporalBoundary;2'):
    bounds.append(t);ck(t['$dtId']+' exact properties',set(t)=={'$dtId','$metadata','spaceExtent','period','isEnvironment','stockIds','flowIds','boundarySystemDefinition'})
    ck(t['$dtId']+' environment',t['isEnvironment'] is True);ck(t['$dtId']+' requested system',list(t['boundarySystemDefinition'])==['habitat'])
    ck(t['$dtId']+' text scope',all(isinstance(t[k],str) and t[k] for k in ['spaceExtent','period']))
   else:
    ck(t['$dtId']+' exact properties',set(t)=={'$dtId','$metadata','name','displayName','system','stock'});label(t['displayName'],t['$dtId'])
    ck(t['$dtId']+' text fields',all(isinstance(t[k],str) and t[k] for k in ['name','system']))
    for sid,s in t['stock'].items():
     ck(sid+' unique',sid not in stocks);stocks[sid]=(t['$dtId'],s);label(s['displayName'],sid)
     ck(sid+' keys',set(s)=={'quantityName','displayName','opening','closing','unit'})
     ck(sid+' numbers',all(isinstance(s[k],(int,float)) and not isinstance(s[k],bool) and s[k]>=0 for k in ['opening','closing']))
     ck(sid+' strings',isinstance(s['quantityName'],str) and isinstance(s['unit'],str))
  ck(fn+' one boundary',len(bounds)==1);b=bounds[0]
  for r in rs:
   rid=r['$relationshipId'];src=r['$sourceId'];dst=r['$targetId'];kind=r['$relationshipName'];base={'$relationshipId','$sourceId','$targetId','$relationshipName'}
   ck(rid+' endpoints',src in ids and dst in ids)
   if kind=='flowsTo':
    ck(rid+' keys',set(r)==base|{'name','system','flow'});ck(rid+' asset endpoints',src!=b['$dtId'] and dst!=b['$dtId'])
    for fid,f in r['flow'].items():
     ck(fid+' unique',fid not in flows and fid not in stocks);flows[fid]=(r,f);label(f['displayName'],fid)
     ck(fid+' fields',set(f)=={'quantityName','displayName','value','unit'});ck(fid+' nonnegative',isinstance(f['value'],(int,float)) and not isinstance(f['value'],bool) and f['value']>=0)
   elif kind=='boundaryExchange':
    ck(rid+' keys',set(r)==base|{'direction','system','quantityName','displayName','value','unit'});ck(rid+' direction',r['direction'] in ['inflow','outflow']);ck(rid+' boundary endpoint',src==b['$dtId'] and dst!=src);ck(rid+' value',isinstance(r['value'],(int,float)) and not isinstance(r['value'],bool) and r['value']>=0);label(r['displayName'],rid);exchanges[rid]=r
   else:
    ck(rid+' kind',kind in ['spatiallyContains','boundedBy']);ck(rid+' plain fields',set(r)==base)
    if kind=='spatiallyContains':children.setdefault(src,[]).append(dst);ck(rid+' asset endpoints',src!=b['$dtId'] and dst!=b['$dtId'])
    else:ck(rid+' correct boundary',dst==b['$dtId'] and src!=dst)
  def visit(v,trail):
   ck(v+' acyclic containment '+str(len(trail)),v not in trail)
   for x in children.get(v,[]):visit(x,trail+[v])
  for v in children:visit(v,[])
  ck(fn+' boundary stock refs',set(b['stockIds'])==set(stocks) and all(v is True for v in b['stockIds'].values()))
  ck(fn+' boundary flow refs',set(b['flowIds'])==set(flows) and all(v is True for v in b['flowIds'].values()))
  ll=l if fn=='graph.json' else l['scenarios'][fn]
  for sid,(aid,s) in stocks.items():
   q=ll['stocks'][sid];ck(sid+' ledger asset',q['asset']==aid)
   for k,v in s.items():ck(sid+' ledger '+k,q[k]==v)
   if fn=='graph.json':ck(sid+' stock system unit',l['systemUnits'][q['system']]['stockUnit']==s['unit'])
  for fid,(r,f) in flows.items():
   q=ll['flows'][fid];ck(fid+' ledger endpoints',q['source']==r['$sourceId'] and q['target']==r['$targetId'] and q['relationshipId']==r['$relationshipId'])
   for k,v in f.items():ck(fid+' ledger '+k,q[k]==v)
   ck(fid+' system unit',l['systemUnits'][r['system']]['flowUnit']==f['unit'])
  for rid,r in exchanges.items():
   q=ll['exchanges'][rid];ck(rid+' ledger asset',q['asset']==r['$targetId'])
   for k in ['direction','system','quantityName','displayName','value','unit']:ck(rid+' ledger '+k,q[k]==r[k])
  return {'twins':len(ts),'relationships':len(rs),'stocks':len(stocks),'flows':len(flows),'exchanges':len(exchanges)}
 count=validate_graph(g,'graph.json')
 for d in [60,90,120]:validate_graph(read(f'drought-{d}-graph.json'),f'drought-{d}-graph.json')
 # Carbon balances for each new plant and litter cohort.
 balances={};tot={'nursery_kgC':0,'gross_fixation_kgC':0,'plant_respiration_kgC':0,'litter_transfer_kgC':0,'litter_respiration_kgC':0,'living_closing_kgC':0,'litter_closing_kgC':0}
 rows=[]
 for z in i['zones']:
  k=z['id'];a=z['area_m2'];delivery=z['plant_carbon_kg'];fix=a*z['gpp_kgC_m2_year'];resp=a*z['resp_kgC_m2_year'];lit=a*z['litter_kgC_m2_year'];dec=lit*i['litter_mineralization_fraction'];live=delivery+fix-resp-lit;dead=lit-dec
  ck(k+' plant carbon stock calc',close(l['stocks'][P+'s-'+k+'-living']['closing'],live));ck(k+' litter stock calc',close(l['stocks'][P+'s-'+k+'-litter-dead']['closing'],dead))
  for sid,v in [('plant-'+k,delivery),('litter-'+k,lit)]:ck(k+' calculated flow '+sid,close(l['flows'][P+'f-'+sid]['value'],v))
  for sid,v in [('fixation-'+k,fix),('respiration-'+k,resp),('decomposition-'+k,dec)]:ck(k+' calculated exchange '+sid,close(l['exchanges'][P+'x-'+sid]['value'],v))
  balances[k]={'plant_carbon_residual_kgC':delivery+fix-resp-lit-live,'new_litter_carbon_residual_kgC':lit-dec-dead}
  for n,v in zip(tot,[delivery,fix,resp,lit,dec,live,dead]):tot[n]+=v
  rows.append({'zone':k,'area_m2':a,'root_volume_m3':a*z['root_depth_m'],'nursery_kgC':delivery,'gross_fixation_kgC':fix,'respiration_kgC':resp,'litter_transfer_kgC':lit,'living_closing_kgC':live,'litter_closing_kgC':dead,'irrigation_m3_year':z['irrigation_m3_year']})
 tot['new_living_growth_kgC']=tot['living_closing_kgC']-tot['nursery_kgC'];tot['new_living_growth_fraction']=tot['new_living_growth_kgC']/tot['nursery_kgC'];tot['nursery_dry_biomass_kg']=tot['nursery_kgC']/i['carbon_fraction_dry_biomass'];tot['closing_living_dry_biomass_kg']=tot['living_closing_kgC']/i['carbon_fraction_dry_biomass'];tot['new_living_dry_biomass_gain_kg']=tot['new_living_growth_kgC']/i['carbon_fraction_dry_biomass'];tot['nominal_new_cohort_carbon_residual_kgC']=tot['nursery_kgC']+tot['gross_fixation_kgC']-tot['plant_respiration_kgC']-tot['litter_respiration_kgC']-tot['living_closing_kgC']-tot['litter_closing_kgC']
 ck('new-cohort carbon boundary closure',close(tot['nominal_new_cohort_carbon_residual_kgC'],0))
 rootvol=sum(r['root_volume_m3'] for r in rows);oldvol=i['inherited_soil_t']/i['soil_density_t_m3']+i['inherited_compost_t']/i['compost_density_t_m3'];extra=(rootvol-oldvol)*i['soil_density_t_m3']
 soilflow=sum(f['value'] for f in l['flows'].values() if f['system']=='rooting-medium');soilchange=sum(s['closing']-s['opening'] for s in l['stocks'].values() if s['system']=='rooting-medium');ck('additional soil calculation',close(soilflow,extra));ck('nominal medium closure',close(soilflow,soilchange))
 for z in i['zones']:
  k=z['id'];share=z['area_m2']*z['root_depth_m']/rootvol;ss=l['stocks'][P+'s-'+k+'-rootzone-medium'];ff=l['flows'][P+'f-soil-'+k]
  ck(k+' root medium opening',close(ss['opening'],880*share));ck(k+' additional medium',close(ff['value'],extra*share));ck(k+' root medium closing',close(ss['closing'],(880+extra)*share));ck(k+' medium asset balance',close(ff['value'],ss['closing']-ss['opening']))
  if z['irrigation_m3_year']>0:ck(k+' irrigation flow allocation',close(l['flows'][P+'f-irrigation-'+k]['value'],z['irrigation_m3_year']))
 soil={'required_volume_m3':rootvol,'inherited_nominal_volume_m3':oldvol,'volume_gap_m3':rootvol-oldvol,'additional_mineral_soil_t':extra,'nominal_medium_closing_t':880+extra,'nominal_mass_residual_t':soilflow-soilchange,'extended_installed_mass_t':5415+extra,'salvage_fraction_with_added_soil':294/(5415+extra),'rooting_depth_sufficient':None,'site_existing_soil_carbon':None}
 area=sum(z['area_m2'] for z in i['zones']);ck('site area closure',area+i['building_footprint_m2']+i['canopy_area_m2']+i['paving_area_m2']==i['site_area_m2']);ck('former 4000 garden subdivision',sum(z['area_m2'] for z in i['zones'] if z['id'] in ['grove','sensory','wet-meadow','aquatic'])==4000)
 irrigation=sum(z['irrigation_m3_year'] for z in i['zones']);ck('frozen irrigation allocation',close(irrigation,600));ck('water source allocation',close(i['inherited_reclaimed_irrigation_m3_year']+i['inherited_rain_irrigation_m3_year'],irrigation))
 pond_area=next(z['area_m2'] for z in i['zones'] if z['id']=='aquatic');op=i['pond_open_m3'];rain=pond_area*i['rain_m_year'];evap=pond_area*i['pond_evaporation_m_year'];overflow=rain-evap
 pond={'opening_m3':op,'rain_m3_year':rain,'ET_m3_year':evap,'overflow_m3_year':overflow,'closing_m3':op,'balance_residual_m3':rain-evap-overflow,'ecological_min_m3':i['pond_min_m3'],'nominal_rainless_days_to_minimum':(op-i['pond_min_m3'])/(pond_area*i['pond_dry_evaporation_m_day']),'storm_capacity_credit_m3':0,'commissioning_fill_m3':op,'status':'Conditional rain-only annual scenario; complete habitat/terrestrial water balance unresolved.'}
 for fld in ['opening','closing']:ck('pond nominal '+fld+' stock',close(l['stocks'][P+'s-aquatic-water'][fld],op))
 ck('pond nominal rain exchange',close(l['exchanges'][P+'x-pond-rain']['value'],rain));ck('pond nominal evaporation exchange',close(l['exchanges'][P+'x-pond-evap']['value'],evap));ck('pond nominal overflow flow',close(l['flows'][P+'f-pond-overflow']['value'],overflow))
 ck('pond annual closure',close(pond['balance_residual_m3'],0))
 dry={}
 for days in [60,90,120]:
  ev=pond_area*i['pond_dry_evaporation_m_day']*days;cl=op-ev;dry[str(days)]={'evaporation_m3':ev,'closing_water_m3':cl,'passes_20m3_screen':cl>=i['pond_min_m3'],'deficit_to_minimum_m3':max(0,i['pond_min_m3']-cl)}
  sc=l['scenarios'][f'drought-{days}-graph.json'];q=next(iter(sc['stocks'].values()));x=next(iter(sc['exchanges'].values()));ck(str(days)+' drought closing',close(q['closing'],cl));ck(str(days)+' drought opening',close(q['opening'],op));ck(str(days)+' drought evaporation',close(x['value'],ev))
 path=350*3+6*50+150;ck('paved area compatibility',path==1500)
 results={'area':{'habitat_m2':area,'habitat_site_fraction':area/12000,'terrestrial_m2':area-200,'aquatic_m2':200,'paving_m2':path,'planting_assigned_m2':area},'carbon':tot,'zone_rows':rows,'rooting_medium':soil,'pond':pond,'drought':dry,'irrigation':{'allocated_m3_year':irrigation,'vegetated_irrigated_area_m2':3800,'equivalent_depth_m_year':irrigation/3800,'zero_irrigation_year_unwanted_reclaimed_m3':288.8975,'status':'Allocation only; actual plant demand and quality unverified, no disposal irrigation.'},'sensitivity':{'low_fixation_case':'50% gross fixation with fixed baseline respiration/turnover gives negative cohort stocks; rejected as physically infeasible. See ledger.', 'living_growth_target_fraction':0.5,'minimum_gross_fixation_multiplier_for_50pct_living_growth':(tot['plant_respiration_kgC']+tot['litter_transfer_kgC']+0.5*tot['nursery_kgC'])/tot['gross_fixation_kgC'],'conditions':'Delivery held fixed; this is an algebraic threshold, not independent ecological evidence.'},'balances':balances,'graph_counts':count,'status':'New-cohort carbon, nominal root-medium and pond arithmetic only; no complete ecosystem, contamination, water, construction or lifecycle balance.'}
 goals=[{'goal':'Native community coverage and biodiversity','status':'target only','finding':'8470 m2 including 200 m2 aquatic allocated; exact native taxa and measured biodiversity absent.'},{'goal':'Raise biomass','status':'conditional nominal pass; actual restoration gain unresolved','finding':f"New plant cohort dry biomass grows {tot['new_living_growth_fraction']*100:.2f}% under assumed rates; existing biomass baseline unknown. Low-fixation stress is infeasible."},{'goal':'Aquatic support','status':'conditional; extended drought miss','finding':'60- and 90-day volume screens pass; 120-day closes at 8 m3, below 20 m3 target. Quality, winter and colonization untested.'},{'goal':'Safe brownfield restoration','status':'unresolved','finding':'Contaminants, cap, root loads, remediation and safe exposure not investigated.'},{'goal':'Biophilic access','status':'spatial concept fits; accessibility unverified','finding':'1500 m2 paving allowance retained; steep-site grade, views and safe public aquatic edge not proven.'},{'goal':'Integrated material salvage','status':'miss in extended scope','finding':f"Added root soil reduces known 294 t salvage to {soil['salvage_fraction_with_added_soil']*100:.2f}% of extended installed mass, below frozen 5% target; other habitat hardware unquantified."}]
 validation={'local_checks_passed':len(checks),'checks':checks,'graph_counts':count,'numerical_balances':balances,'goal_assessments':goals,'official_dtdl_parser_run':False,'azure_import_performed':False,'complete_ecosystem_balance':False,'unresolved_records':len(l['unresolved'])}
 return results,validation
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--write',action='store_true');ap.add_argument('--check',action='store_true');args=ap.parse_args();res,val=run()
 if args.write:
  (D/'calculation-results.json').write_text(json.dumps(res,indent=2)+'\n');(D/'validation.json').write_text(json.dumps(val,indent=2)+'\n')
 else:
  assert res==read('calculation-results.json'),'Results differ from snapshot';assert val==read('validation.json'),'Validation differs from snapshot'
 print(json.dumps({'checks_passed':val['local_checks_passed'],'graph':res['graph_counts'],'living_dry_biomass_gain_kg':res['carbon']['new_living_dry_biomass_gain_kg'],'additional_soil_t':res['rooting_medium']['additional_mineral_soil_t'],'extended_salvage_fraction':res['rooting_medium']['salvage_fraction_with_added_soil'],'drought_120':res['drought']['120'],'official_parser':False,'azure_import':False},indent=2))
