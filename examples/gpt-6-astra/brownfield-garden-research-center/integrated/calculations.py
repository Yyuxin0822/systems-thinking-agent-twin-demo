#!/usr/bin/env python3
"""Read-only calculation and local export validation. --write is preparation-only."""
import json, math, pathlib, hashlib, argparse
P=pathlib.Path(__file__).resolve().parent

def load(n):return json.loads((P/n).read_text())
def calculate():
 i=load('inputs.json');s=i['sourceResults'];g=load('graph.json')['digitalTwinsGraph'];cg=load('construction-graph.json')['digitalTwinsGraph']
 flows={k:(r,q) for r in g['relationships'] for k,q in r.get('flow',{}).items()};stocks={k:(t,q) for t in g['digitalTwins'] for k,q in t.get('stock',{}).items()}
 f=lambda id:flows['bgrc-integrated-'+id][1]['value']
 pv=f('energy-f-roof-pv')+f('energy-f-canopy-pv');demand=sum(q['value'] for r,q in flows.values() if r['$sourceId']=='bgrc-integrated-energy-bus' and r['$targetId']!='bgrc-integrated-energy-grid')
 mass=sum(q['closing'] for t,q in stocks.values() if q['unit']=='t');salvage=s['materials']['sourcing']['salvaged_installed_t'];extra=i['construction_extra_soil_t']
 cf={k:(r,q) for r in cg['relationships'] for k,q in r.get('flow',{}).items()};ct={t['$dtId']:t for t in cg['digitalTwins']};ca=load('ledger.json')['scenarios']['construction-graph.json']['assets']
 inflow=sum(q['value'] for r,q in cf.values() if not ca[r['$sourceId']]['insideBoundary'] and ca[r['$targetId']]['insideBoundary'])
 outflow=sum(q['value'] for r,q in cf.values() if ca[r['$sourceId']]['insideBoundary'] and not ca[r['$targetId']]['insideBoundary'])
 energy_stress=[]
 for name,yield_kwh,mult,years in [('Nominal',1050,1,0),('Low solar +25% total load',850,1.25,0),('Year 20 low solar +25% load',850,1.25,19),('Low solar +50% total load',850,1.5,0)]:
  gen=250*yield_kwh/1000*(1-.005)**years;dem=demand*mult
  energy_stress.append({'name':name,'generation_MWh_year':gen,'demand_MWh_year':dem,'coverage_fraction':gen/dem,'surplus_MWh_year':gen-dem,'passes_annual_target':gen>=dem,'interpretation':'Parameter sensitivity, also populated in the corresponding energy-stress graph (nominal is graph.json); never add alternatives to nominal inventory.'})
 rain=sum(r['value'] for r in g['relationships'] if r['$relationshipName']=='boundaryExchange' and r['system']=='water' and r['direction']=='inflow')
 et=sum(r['value'] for r in g['relationships'] if r['$relationshipName']=='boundaryExchange' and r['system']=='water' and r['direction']=='outflow' and r['$relationshipId']!='bgrc-integrated-water-x-potable-consumed')
 living=sum(q['closing'] for k,(t,q) in stocks.items() if k.endswith('-living'));litter=sum(q['closing'] for k,(t,q) in stocks.items() if k.endswith('-dead'));nursery=sum(q['value'] for r,q in flows.values() if r['$sourceId']=='bgrc-integrated-habitat-nursery')
 return {'energy':{'pv_kWp':250,'generation_MWh_year':pv,'demand_MWh_year':demand,'coverage_fraction':pv/demand,'surplus_MWh_year':pv-demand,'grid_import_MWh_year':f('energy-f-grid-import'),'grid_export_MWh_year':f('energy-f-grid-export'),'direct_pv_assumption_MWh_year':100,'increment_from_water_MWh_year':2.5,'headroom_at_850_yield_MWh_year':212.5-demand,'stress_scenarios':energy_stress,'status':'Conditional annual budget only; hourly dispatch, weather, new loads and shading unknown.'},'water':{'rain_m3_year':rain,'potable_import_m3_year':f('water-f-municipal'),'treated_m3_year':f('water-f-raw-plant'),'nonpotable_demand_m3_year':f('water-f-flush-supply')+f('water-f-jan-supply')+600,'irrigation_m3_year':sum(f('habitat-f-irrigation-'+z) for z in ['grove','sensory','wet-meadow']),'reclaimed_irrigation_m3_year':f('water-f-seasonal-irrig'),'rain_irrigation_m3_year':f('water-f-rain-irrig'),'site_ET_m3_year':et,'potable_consumptive_m3_year':47.45,'residual_haul_m3_year':f('water-f-residual-haul'),'storm_outfall_m3_year':f('water-f-filter-outfall'),'storm_usable_m3':1300,'storm_max_depth_mm_if_empty':1300/12000*1000,'storm_100mm_m3':1200,'drought_90day_shortfall_m3':78.765,'no_irrigation_reclaimed_surplus_m3_year':288.8975,'status':'Nominal quantities close; actual water quality, local five-year storm, daily reliability and effluent endpoint unverified.'},'materials':{'construction_installed_t':mass,'added_root_medium_t':extra,'campaign_deliveries_with_packaging_t':inflow,'campaign_outbound_residue_t':outflow,'campaign_mass_residual_t':inflow-outflow-mass,'salvaged_installed_t':salvage,'salvage_fraction':salvage/mass,'salvage_5pct_target_pass':salvage/mass>=.05,'candidate_local_minimum_fraction_if_added_soil_nonlocal':4804/mass,'candidate_local_fraction_if_all_added_soil_local':(4804+extra)/mass,'verified_local_fraction':None,'known_disposal_t':s['materials']['construction_mass']['disposal_with_packaging_t'],'zero_waste_pass':False,'concrete_assessment':s['materials']['concrete_carbon'],'status':'Partial nominal construction product mass only; added-media residue, habitat hardware, contamination, replacements and certification incomplete.'},'habitat':{'area_m2':8470,'nursery_C_kg':nursery,'living_closing_C_kg':living,'litter_closing_C_kg':litter,'living_dry_biomass_gain_kg':(living-nursery)/.5,'new_living_gain_fraction':(living-nursery)/nursery,'root_medium_stock_t':sum(q['closing'] for k,(t,q) in stocks.items() if 'rootzone' in k),'root_medium_volume_m3':2624,'pond_opening_and_closing_m3':80,'pond_120day_minimum_shortfall_m3':12,'status':'New-cohort only; no proof of improvement over unknown ecological baseline or whole-ecosystem carbon sequestration.'},'spatial':{'building_m2':1130,'canopy_m2':900,'paving_m2':1500,'habitat_m2':8470,'total_m2':1130+900+1500+8470,'site_m2':12000,'status':'Area arithmetic only; slope, cap and buried-tank overlaps not verified.'},'not_performed':['Site survey, hourly energy/daily water/physical ecosystem simulations','Official DTDL parser or live Azure import','Regulatory approvals, verified product/fsc/local evidence, full lifecycle costing or LCA']}

def validate(results):
 l=load('ledger.json');model=load('model.json');checks=[];fail=[];counts={};balances={}
 def ck(ok,msg):checks.append(msg);fail.extend([] if ok else [msg])
 def close(a,b,msg):ck(abs(a-b)<1e-7*max(1,abs(a),abs(b)),msg)
 models={m['@id'] for m in model};ck(len(models)==5,'five exact model definitions')
 schema=dict((m['@id'],m) for m in model)
 def schema_check(v,s,path):
  if isinstance(s,str) and s.startswith('dtmi:'):
   s=next(sc for m in model for sc in m.get('schemas',[]) if sc.get('@id')==s)
  if isinstance(s,str):ck((isinstance(v,str) if s=='string' else isinstance(v,bool) if s=='boolean' else isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)),path+' type');return
  if s['@type']=='Map':
   ck(isinstance(v,dict),path+' map')
   for k,val in v.items():ck(isinstance(k,str),path+' key');schema_check(val,s['mapValue']['schema'],path+'/'+k)
  elif s['@type']=='Object':
   fs={x['name']:x['schema'] for x in s['fields']};ck(set(v)==set(fs),path+' fields')
   for k,val in v.items():schema_check(val,fs[k],path+'/'+k)
  elif s['@type']=='Enum':ck(v in [e['enumValue'] for e in s['enumValues']],path+' enum')
 def contents(mid):
  m=schema[mid];return contents(m['extends'])+m.get('contents',[]) if 'extends' in m else m.get('contents',[])
 names=['graph.json']+sorted(l['scenarios'])
 for fn in names:
  g=load(fn);d=g['digitalTwinsGraph'];ts=d['digitalTwins'];rs=d['relationships'];td={t['$dtId']:t for t in ts};b=[t for t in ts if t['$metadata']['$model'].endswith('SpatiotemporalBoundary;2')];rec=l if fn=='graph.json' else l['scenarios'][fn]
  ck(g['digitalTwinsModels']==model,fn+' exact models');ck(g['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'},fn+' Explorer envelope');ck(len(td)==len(ts),fn+' unique twins');ck(len({r['$relationshipId'] for r in rs})==len(rs),fn+' unique relationships');ck(len(b)==1,fn+' one boundary');b=b[0];bid=b['$dtId']
  if fn in ['graph.json','construction-graph.json']:ck(set(b['boundarySystemDefinition'])=={'energy','water','materials','habitat'},fn+' four requested systems')
  ids=set();sids=set();fids=set();adj={k:[] for k in td};onsite=set()
  for t in ts:
   mid=t['$metadata']['$model'];ck(mid in models,fn+' model reference');decl={c['name']:c for c in contents(mid) if c['@type']=='Property'};ck(set(t)-{'$dtId','$metadata'}<=set(decl),fn+' declared twin properties '+t['$dtId'])
   for k,v in t.items():
    if k in decl:schema_check(v,decl[k]['schema'],fn+'/'+t['$dtId']+'/'+k)
   if 'displayName' in t:ck(1<=len(t['displayName'])<=30,fn+' twin label')
   for id,q in t.get('stock',{}).items():
    ck(id not in ids,fn+' unique stock '+id);ids.add(id);sids.add(id);ck(1<=len(q['displayName'])<=30,fn+' stock label');ck(q['opening']>=0 and q['closing']>=0,fn+' nonnegative stock');ck(id in rec['stocks'],fn+' stock ledger '+id)
    for k,v in q.items():ck(rec['stocks'][id][k]==v,fn+' stock agreement '+id+'/'+k)
  for r in rs:
   ck(r['$sourceId'] in td and r['$targetId'] in td,fn+' relationship endpoints '+r['$relationshipId']);mid=td[r['$sourceId']]['$metadata']['$model'];decl={c['name']:c for c in contents(mid) if c['@type']=='Relationship'};rn=r['$relationshipName'];ck(rn in decl,fn+' relationship declared');fields={v['name']:v['schema'] for v in decl[rn].get('properties',[])};ck(set(r)-{'$relationshipId','$sourceId','$targetId','$relationshipName'}==set(fields),fn+' relationship fields')
   target=td[r['$targetId']]['$metadata']['$model'];ck(target==decl[rn]['target'] or (decl[rn]['target']=='dtmi:com:example:Twin;2' and target in models and not target.endswith('SpatiotemporalBoundary;2')),fn+' target type')
   for k,s in fields.items():schema_check(r[k],s,fn+'/'+r['$relationshipId']+'/'+k)
   if rn=='spatiallyContains':adj[r['$sourceId']].append(r['$targetId'])
   if rn=='boundedBy':ck(r['$targetId']==bid,fn+' boundary target')
   for id,q in r.get('flow',{}).items():
    ck(id not in ids,fn+' unique flow '+id);ids.add(id);fids.add(id);ck(1<=len(q['displayName'])<=30,fn+' flow label');ck(q['value']>=0,fn+' nonnegative flow');ck(id in rec['flows'],fn+' flow ledger '+id)
    for k,v in q.items():ck(rec['flows'][id][k]==v,fn+' flow agreement '+id+'/'+k)
   if rn=='boundaryExchange':
    ck(r['$sourceId']==bid,fn+' exchange boundary source');ck(r['value']>=0,fn+' exchange nonnegative');ck(1<=len(r['displayName'])<=30,fn+' exchange label');ck(r['$relationshipId'] in rec['exchanges'],fn+' exchange ledger')
    for k in ['quantityName','displayName','value','unit','system','direction']:ck(rec['exchanges'][r['$relationshipId']][k]==r[k],fn+' exchange agreement')
  visiting=set();done=set()
  def walk(a):
   ck(a not in visiting,fn+' containment acyclic')
   if a in visiting or a in done:return
   visiting.add(a)
   for child in adj[a]:walk(child)
   visiting.remove(a);done.add(a)
  for a in td:walk(a)
  for r in rs:
   if r['$relationshipName']=='boundedBy':
    def collect(a):
     if a in onsite:return
     onsite.add(a)
     for child in adj[a]:collect(child)
    collect(r['$sourceId'])
  selected_s={k for t in ts if t['$dtId'] in onsite for k in t.get('stock',{})};selected_f={k for r in rs if r['$relationshipName']=='flowsTo' and (r['$sourceId'] in onsite or r['$targetId'] in onsite) for k in r['flow']}
  ck(set(b['stockIds'])==selected_s,fn+' selected stocks');ck(set(b['flowIds'])==selected_f,fn+' selected flows');ck(all(v is True for v in b['stockIds'].values()),fn+' stock flags');ck(all(v is True for v in b['flowIds'].values()),fn+' flow flags')
  # Dimensional per-asset closure; annual biomass, water and material masses never mixed.
  bal={}
  for a in onsite:bal[a]={}
  def add(a,unit,v):
   if a in bal:bal[a][unit]=bal[a].get(unit,0)+v
  for r in rs:
   if r['$relationshipName']=='flowsTo':
    for q in r['flow'].values():u=q['unit'].split('/')[0];add(r['$sourceId'],u,-q['value']);add(r['$targetId'],u,q['value'])
   elif r['$relationshipName']=='boundaryExchange':u=r['unit'].split('/')[0];add(r['$targetId'],u,r['value']*(1 if r['direction']=='inflow' else -1))
  for t in ts:
   for q in t.get('stock',{}).values():add(t['$dtId'],q['unit'],q['opening']-q['closing'])
  for a,bb in bal.items():
   for u,v in bb.items():close(v,0,fn+' nominal asset balance '+a+' '+u)
  balances[fn]=bal;counts[fn]={'twins':len(ts),'relationships':len(rs),'stocks':len(sids),'flows':len(fids),'exchanges':len(rec['exchanges'])}
 close(results['water']['rain_m3_year'],12000,'site rainfall counted once');close(results['water']['site_ET_m3_year'],6679,'land ET counted once');close(results['water']['irrigation_m3_year'],600,'irrigation counted once');close(results['materials']['construction_installed_t'],8101.933333333333,'medium counted once');close(results['materials']['campaign_mass_residual_t'],0,'campaign boundary mass');close(results['spatial']['total_m2'],12000,'area arithmetic');close(results['energy']['demand_MWh_year'],166.5315238095238,'water power replacement');close(results['habitat']['living_dry_biomass_gain_kg'],1373.6,'new cohort biomass gain')
 all_asset_ids={t['$dtId'] for fn in names for t in load(fn)['digitalTwinsGraph']['digitalTwins']}
 for u in l['unresolved']:ck(u['asset'] in all_asset_ids,'unresolved asset reference '+u['id'])
 return {'status':'PASS_LOCAL_CHECKS' if not fail else 'FAIL','check_count':len(checks),'failures':fail,'graph_counts':counts,'nominal_asset_balances':balances,'checks':checks,'qualification':'Arithmetic and export validity only. Preserved real design misses are not validator errors. Completeness and performance remain conditional.','official_dtdl_parser_run':False,'actual_azure_import_run':False,'model_sha256':hashlib.sha256((P/'model.json').read_bytes()).hexdigest()}

def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');a.add_argument('--write',action='store_true');args=a.parse_args();r=calculate();v=validate(r)
 if args.write:
  for n,d in [('calculation-results.json',r),('validation.json',v)]:(P/n).write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
 elif (P/'calculation-results.json').exists():
  assert r==load('calculation-results.json'),'Stored calculations differ'
 print(json.dumps({'status':v['status'],'checks':v['check_count'],'failures':v['failures'],'energy_coverage':r['energy']['coverage_fraction'],'installed_mass_t':r['materials']['construction_installed_t'],'salvage_fraction':r['materials']['salvage_fraction'],'graphs':v['graph_counts']},indent=2))
 raise SystemExit(bool(v['failures']))
if __name__=='__main__':main()
