#!/usr/bin/env python3
"""Reproduce the frozen annual energy budget and locally check the export.
No network, no third-party packages. Default/--check is read only. --write writes
calculation-results.json and validation.json during artifact preparation only.
This is a local structural check, not an official DTDL parser or an Azure import.
"""
import json, math, hashlib, sys
from pathlib import Path
D=Path(__file__).resolve().parent
P='bgrc-energy-'
def load(n): return json.loads((D/n).read_text())
def close(a,b):return math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-9)
def calculate(i):
 a=i['area_m2'];h=a*i['heating_kwh_m2_year']/1000;c=a*i['cooling_kwh_m2_year']/1000;d=a*i['dhw_kwh_m2_year']/1000;loss=365*i['tank_loss_kwh_day']/1000
 loads={k:a*v/1000 for k,v in i['indoor_electricity_intensities_kwh_m2_year'].items()};loads.update(i['site_electricity_mwh_year']);loads.update(space_heat=h/i['seasonal_heating_cop'],space_cool=c/i['seasonal_cooling_cop'],dhw=(d+loss)/i['dhw_cop'])
 total=sum(loads.values());kwp=i['roof_pv_kwp']+i['canopy_pv_kwp'];generation=kwp*i['pv_yield_mwh_per_kwp_year'];low=kwp*i['low_yield_mwh_kwp_year'];high=total*i['stress_load_multiplier'];agefactor=(1-i['degradation_fraction_per_year'])**(i['design_year_for_age_test']-1)
 tank=i['tank_volume_l']*i['water_heat_kj_kg_k']*i['tank_usable_delta_k']/3600000
 scenarios=[]
 for name,g,l in [('Nominal first year',generation,total),('Low solar yield',low,total),('Demand +25%',generation,high),('Low solar and demand +25%',low,high),('Year 20 nominal',generation*agefactor,total),('Year 20 low solar and demand +25%',low*agefactor,high),('Low solar and demand +50%',low,total*1.5)]:
  scenarios.append({'name':name,'generation_mwh_year':g,'demand_mwh_year':l,'coverage_ratio':g/l,'surplus_mwh_year':g-l,'annual_target_pass':g>=l})
 return {'method':'Deterministic annual energy budgets; no hourly weather/building/dispatch simulation','loads_mwh_year':loads,'building_electricity_mwh_year':total-sum(i['site_electricity_mwh_year'].values()),'site_and_pv_aux_electricity_mwh_year':sum(i['site_electricity_mwh_year'].values()),'total_electricity_mwh_year':total,'building_eui_kwh_m2_year':(total-sum(i['site_electricity_mwh_year'].values()))*1000/a,'site_inclusive_eui_kwh_m2_year':total*1000/a,'pv_capacity_kwp':kwp,'generation_mwh_year':generation,'coverage_ratio':generation/total,'surplus_mwh_year':generation-total,'direct_pv_use_mwh_year_scenario':i['pv_direct_use_mwh_year_scenario'],'grid_import_mwh_year_scenario':total-i['pv_direct_use_mwh_year_scenario'],'grid_export_mwh_year_scenario':generation-i['pv_direct_use_mwh_year_scenario'],'self_supply_fraction_scenario':i['pv_direct_use_mwh_year_scenario']/total,'space_heating_mwh_year':h,'space_cooling_mwh_year':c,'dhw_useful_mwh_year':d,'tank_loss_mwh_year':loss,'tank_capacity_mwh':tank,'tank_opening_mwh':tank*i['tank_open_close_fraction'],'tank_closing_mwh':tank*i['tank_open_close_fraction'],'space_ambient_heat_mwh_year':h-loads['space_heat'],'cooling_rejection_mwh_year':c+loads['space_cool'],'dhw_ambient_heat_mwh_year':d+loss-loads['dhw'],'net_building_thermal_exchange_mwh_year':h+sum(loads[k] for k in i['indoor_electricity_intensities_kwh_m2_year'])+loss-c,'module_area_m2':kwp/i['module_density_kwp_m2'],'building_footprint_m2_assumed':a/i['floor_count_assumed'],'unallocated_site_area_m2':i['site_area_m2']-a/i['floor_count_assumed']-i['canopy_reservation_m2'],'minimum_first_year_yield_kwh_kwp':total/kwp*1000,'minimum_pv_kwp_at_nominal_yield':total/i['pv_yield_mwh_per_kwp_year'],'maximum_additional_load_mwh_year_at_nominal':generation-total,'scenarios':scenarios,'quantities_vs_scenarios':'Graph carries final nominal flows and explicit dispatch scenario; sensitivity alternatives do not represent concurrent transfers.','formulas':{'demand':'sum of branch electricity allowances; useful heating/cooling/DHW divided by respective seasonal COP; DHW includes tank loss','pv':'(100 + 150) kWp * 1.05 MWh/(kWp year) = 262.5 MWh/year net AC','coverage':'on-site net AC renewable generation / all electricity demand','grid':'import = demand - direct PV use; export = generation - direct PV use; export - import = generation - demand','tank':'1000 kg * 4.186 kJ/(kg K) * 40 K / 3,600,000 kJ/MWh; opening and closing = capacity * 0.5','age':'year-N generation = first-year generation * (1 - 0.005)^(N-1)','thermal':'heating delivered = electrical input + ambient heat; cooling rejection = cooling removed + electrical input'}}

def validate(g,m,l,c):
 failures=[];checks=[]
 def check(condition,name):
  checks.append({'check':name,'pass':bool(condition)})
  if not condition:failures.append(name)
 def finite(x):
  if isinstance(x,dict):return all(finite(v) for v in x.values())
  if isinstance(x,list):return all(finite(v) for v in x)
  return not isinstance(x,float) or math.isfinite(x)
 check(finite([g,m,l,c]),'All numeric values finite')
 check(g['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'},'Explorer envelope and version')
 check(g['digitalTwinsModels']==m,'Embedded models equal model.json')
 modelids={x['@id'] for x in m};t=g['digitalTwinsGraph']['digitalTwins'];r=g['digitalTwinsGraph']['relationships'];byid={x['$dtId']:x for x in t}
 check(len(t)==len(byid),'Unique twin IDs');check(len(r)==len({x['$relationshipId'] for x in r}),'Unique relationship IDs')
 check(all(x['$metadata']=={'$model':x['$metadata']['$model']} and x['$metadata']['$model'] in modelids for x in t),'Exact declared model references')
 bound=byid[P+'boundary'];check(bound['isEnvironment'] is True and list(bound['boundarySystemDefinition'])==['energy'],'One requested energy system in boundary')
 check(bound['boundarySystemDefinition']['energy']=={'flowUnit':'MWh/year','stockUnit':'MWh','flowToStockFactor':1.0},'Energy flow/stock dimensions and annual conversion')
 check(len([x for x in t if x['$metadata']['$model'].endswith('SpatiotemporalBoundary;2')])==1,'One separate boundary twin')
 stocks={};flows={};exchanges={};children={};balances={k:0.0 for k in byid if k!=P+'boundary'}
 for x in t:
  k=x['$dtId']
  if k==P+'boundary':
   check(set(x)=={'$dtId','$metadata','spaceExtent','period','isEnvironment','stockIds','flowIds','boundarySystemDefinition'},'Boundary declared properties only')
   continue
  check(set(x)=={'$dtId','$metadata','name','displayName','system','stock'},k+' declared twin properties')
  check(all(isinstance(x[f],str) for f in ['name','displayName','system']) and 1<=len(x['displayName'])<=30,k+' property types and label')
  check(k in l['assets'],k+' ledger asset mapping')
  for sid,q in x['stock'].items():
   check(sid not in stocks,'Unique stock '+sid);stocks[sid]=q
   check(set(q)=={'quantityName','displayName','opening','closing','unit'} and 1<=len(q['displayName'])<=30 and q['unit']=='MWh','Stock shape '+sid)
   check(isinstance(q['opening'],(float,int)) and isinstance(q['closing'],(float,int)),'Stock numeric levels '+sid)
   z=l['stocks'].get(sid,{});check(all(z.get(f)==v for f,v in q.items()) and z.get('asset')==k,'Stock ledger agreement '+sid)
   balances[k]-=q['closing']-q['opening']
 for x in r:
  src=x['$sourceId'];dst=x['$targetId'];typ=x['$relationshipName'];rid=x['$relationshipId'];base={'$relationshipId','$sourceId','$targetId','$relationshipName'}
  check(src in byid and dst in byid,'Relationship endpoints '+rid)
  if typ=='flowsTo':
   check(src!=P+'boundary' and dst!=P+'boundary','Flow asset endpoints '+rid)
   check(set(x)==base|{'name','system','flow'} and x['system']=='energy','Flow declared properties '+rid)
   for fid,q in x['flow'].items():
    check(fid not in flows,'Unique flow '+fid);flows[fid]=q
    check(set(q)=={'quantityName','displayName','value','unit'} and 1<=len(q['displayName'])<=30 and isinstance(q['value'],(float,int)) and q['value']>=0 and q['unit']=='MWh/year','Flow quantity shape '+fid)
    z=l['flows'].get(fid,{});check(all(z.get(f)==v for f,v in q.items()) and z.get('relationshipId')==rid and z.get('source')==src and z.get('target')==dst,'Flow ledger agreement '+fid)
    balances[src]-=q['value'];balances[dst]+=q['value']
  elif typ=='boundaryExchange':
   check(src==P+'boundary' and l['assets'].get(dst,{}).get('insideBoundary') is True,'Boundary exchange placement '+rid)
   check(set(x)==base|{'direction','system','quantityName','displayName','value','unit'} and x['direction'] in ['inflow','outflow'] and 1<=len(x['displayName'])<=30 and x['unit']=='MWh/year' and isinstance(x['value'],(float,int)) and x['value']>=0,'Boundary exchange shape '+rid)
   exchanges[rid]=x;z=l['exchanges'].get(rid,{});check(all(z.get(f)==x[f] for f in ['direction','system','quantityName','displayName','value','unit']) and z.get('asset')==dst,'Exchange ledger agreement '+rid)
   balances[dst]+=(1 if x['direction']=='inflow' else -1)*x['value']
  elif typ=='spatiallyContains':
   check(set(x)==base and src!=P+'boundary' and dst!=P+'boundary','Containment declared properties '+rid);children.setdefault(src,[]).append(dst)
  elif typ=='boundedBy':check(set(x)==base and dst==P+'boundary','Boundary link type '+rid)
  else:check(False,'Unknown relationship type '+rid)
 def cycle(k,path):return k in path or any(cycle(ch,path|{k}) for ch in children.get(k,[]))
 check(not any(cycle(k,set()) for k in children),'No containment cycles')
 def descendants(k):return set(children.get(k,[]))|set().union(*(descendants(ch) for ch in children.get(k,[]))) if children.get(k) else set()
 inside={k for k,z in l['assets'].items() if z['insideBoundary']}
 check(descendants(P+'site')==inside-{P+'site'},'Every on-site asset contained exactly within site')
 check(P+'grid' not in descendants(P+'site'),'Off-site grid left outside site')
 check(set(stocks)==set(l['stocks'])==set(bound['stockIds']) and all(v is True for v in bound['stockIds'].values()),'Stock boundary coverage')
 check(set(flows)==set(l['flows'])==set(bound['flowIds']) and all(v is True for v in bound['flowIds'].values()),'Flow boundary coverage')
 check(set(exchanges)==set(l['exchanges']),'Exchange ledger coverage')
 check(len(set(stocks)|set(flows))==len(stocks)+len(flows),'Globally unique stock and flow IDs')
 check(all(z.get('period')==bound['period'] for z in list(l['flows'].values())+list(l['exchanges'].values())),'All flow and exchange periods identified')
 check(all('openingTime' in z and 'closingTime' in z for z in l['stocks'].values()),'Stock opening and closing times identified')
 check(all(z.get('value') is None and z.get('reason') for z in l['unresolved']),'Unknowns explicitly unresolved, not zeroed')
 ledger_demand=sum(z['value'] for z in l['flows'].values() if z['source']==P+'bus' and z['target']!=P+'grid' and z['carrier']=='electricity')
 ledger_pv=sum(z['value'] for z in l['flows'].values() if z['source'] in [P+'roof-pv',P+'canopy-pv'] and z['carrier']=='electricity')
 check(close(ledger_demand,c['total_electricity_mwh_year']) and close(ledger_pv,c['generation_mwh_year']),'Calculation demand and PV agree with graph')
 for key in ['grid-import','grid-export']:
  check(close(flows[P+'f-'+key]['value'],c['grid_'+key.split('-')[1]+'_mwh_year_scenario']),'Calculated '+key+' agrees with graph')
 check(close(stocks[P+'s-tank-thermal']['opening'],c['tank_opening_mwh']) and close(stocks[P+'s-tank-thermal']['closing'],c['tank_closing_mwh']),'Calculated tank stock agrees with graph')
 check(close(exchanges[P+'x-building-net-heat']['value'],c['net_building_thermal_exchange_mwh_year']),'Calculated net thermal aggregate agrees with graph')
 balancechecks=[]
 for k in sorted(inside):
  balancechecks.append({'asset':k,'residual_mwh_year':balances[k],'status':'pass under stated aggregate assumptions' if close(balances[k],0) else 'fail'})
  check(close(balances[k],0),'Asset annual energy closure '+k)
 external_in=sum(x['value'] for x in exchanges.values() if x['direction']=='inflow')+flows[P+'f-grid-import']['value'];external_out=sum(x['value'] for x in exchanges.values() if x['direction']=='outflow')+flows[P+'f-grid-export']['value'];stockdelta=sum(x['closing']-x['opening'] for x in stocks.values());residual=external_in-external_out-stockdelta
 check(close(residual,0),'Aggregate site energy closure')
 return {'status':'pass' if not failures else 'fail','local_check_count':len(checks),'failures':failures,'checks':checks,'counts':{'twins':len(t),'relationships':len(r),'asset_twins':len(t)-1,'stocks':len(stocks),'flows':len(flows),'boundary_exchanges':len(exchanges)},'assetEnergyBalances':balancechecks,'siteEnergyBalance':{'external_input_mwh_year':external_in,'external_output_mwh_year':external_out,'stock_change_mwh':stockdelta,'residual_mwh_year':residual,'caveat':'Uses net building thermal exchange derived by residual and aggregate service dissipation assumptions. Algebraic closure is not independent validation of thermal physics.'},'annualElectricityTarget':{'coverage_ratio':c['coverage_ratio'],'passUnderAssumptions':c['coverage_ratio']>=1,'verifiedActualPerformance':False},'notPerformed':['Official Microsoft DTDL parser validation','Actual Azure Digital Twins import','Hourly load, weather, PV, dispatch or comfort simulation','Surveyed structural, slope and contamination feasibility','Tariff, project cost or carbon assessment'],'model_sha256':hashlib.sha256((D/'model.json').read_bytes()).hexdigest()}
if __name__=='__main__':
 i=load('inputs.json');c=calculate(i);v=validate(load('graph.json'),load('model.json'),load('ledger.json'),c)
 if '--write' in sys.argv:
  for n,x in [('calculation-results.json',c),('validation.json',v)]: (D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
 elif (D/'calculation-results.json').exists():
  assert c==load('calculation-results.json'),'Frozen results differ from reproduced calculations'
 print(json.dumps({'status':v['status'],'checks':v['local_check_count'],'failures':v['failures'],'demand_mwh_year':c['total_electricity_mwh_year'],'pv_mwh_year':c['generation_mwh_year'],'coverage_ratio':c['coverage_ratio'],'scenarios':c['scenarios']},indent=2))
 if v['failures']:sys.exit(1)
