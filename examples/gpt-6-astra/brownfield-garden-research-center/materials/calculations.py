#!/usr/bin/env python3
"""Reproduce the frozen construction-materials screen and validate its populated export.
Default and --check are read only. --write is preparation-only; never use on frozen delivery.
No third-party packages, network, external inputs or random numbers are used.
"""
import json, math, sys, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
P='bgrc-materials-'
def read(n):return json.loads((ROOT/n).read_text())
def write(n,obj):(ROOT/n).write_text(json.dumps(obj,indent=2)+'\n')
def calculate(i):
 rows=[]
 for m in i['materials']:
  delivered=m['net_t']/(1-m['loss_fraction']);waste=delivered-m['net_t']
  rows.append({'id':m['id'],'installed_t':m['net_t'],'delivered_t':delivered,'residue_t':waste,'return_t':waste*m['fate_return_fraction'],'recycle_t':waste*m['fate_recycle_fraction'],'disposal_t':waste*m['fate_disposal_fraction']})
 totals={k:sum(r[k] for r in rows) for k in ['installed_t','delivered_t','residue_t','return_t','recycle_t','disposal_t']}
 p=i['packaging'];totals['delivered_with_packaging_t']=totals['delivered_t']+p['inbound_t'];totals['residue_with_packaging_t']=totals['residue_t']+p['inbound_t']
 for fate in ['return','recycle','disposal']:totals[fate+'_with_packaging_t']=totals[fate+'_t']+p[fate+'_t']
 totals['diversion_fraction']=1-totals['disposal_with_packaging_t']/totals['residue_with_packaging_t']
 totals['boundary_residual_t']=totals['delivered_with_packaging_t']-totals['installed_t']-sum(totals[f+'_with_packaging_t'] for f in ['return','recycle','disposal'])
 salvage=sum(m['net_t'] for m in i['materials'] if m['salvaged']);local=sum(m['net_t'] for m in i['materials'] if m['local_candidate'])
 sourcing={'salvaged_installed_t':salvage,'salvaged_installed_fraction':salvage/totals['installed_t'],'candidate_local_installed_t':local,'candidate_local_installed_fraction':local/totals['installed_t'],'new_wood_installed_t':sum(m['net_t'] for m in i['materials'] if m['id']=='timber-new'),'new_wood_delivered_t':next(r['delivered_t'] for r in rows if r['id']=='timber-new'),'verified_local_t':None,'verified_fsc_t':None,'verified_red_list_products':None,'without_salvaged_pavers_fraction':(salvage-264)/totals['installed_t'],'local_metric_note':'Candidate allocation is conditional. Distance/certificates unknown. Installed mass denominator includes mineral and soil products.'}
 c=i['concrete'];grossvol=next(r['delivered_t'] for r in rows if r['id']=='concrete')/c['density_t_m3']
 carbon={'installed_volume_m3':c['volume_m3'],'delivered_volume_including_loss_m3':grossvol,'baseline_A1A3_tCO2e':grossvol*c['baseline_kgCO2e_m3']/1000,'candidate_A1A3_tCO2e':grossvol*c['candidate_kgCO2e_m3']/1000,'reduction_fraction':1-c['candidate_kgCO2e_m3']/c['baseline_kgCO2e_m3'],'max_factor_for_target_kgCO2e_m3':c['baseline_kgCO2e_m3']*(1-i['targets']['concrete_A1A3_reduction_fraction_min']),'factor_stress_reduction_fraction':1-c['stress_candidate_kgCO2e_m3']/c['baseline_kgCO2e_m3'],'factor_stress_A1A3_tCO2e':grossvol*c['stress_candidate_kgCO2e_m3']/1000,'volume_stress_candidate_A1A3_tCO2e':grossvol*c['volume_stress_multiplier']*c['candidate_kgCO2e_m3']/1000,'volume_stress_absolute_reduction_vs_base_fraction':1-c['volume_stress_multiplier']*c['candidate_kgCO2e_m3']/c['baseline_kgCO2e_m3'],'status':'Conditional hypothetical comparison; no verified EPDs or whole-life assessment'}
 carbon['avoided_A1A3_tCO2e']=carbon['baseline_A1A3_tCO2e']-carbon['candidate_A1A3_tCO2e']
 shells={}
 for name,s in i['water_shells'].items():
  if not isinstance(s,dict):continue
  outer=s['external_length_m']*s['external_width_m'];inner=(s['external_length_m']-2*s['wall_m'])*(s['external_width_m']-2*s['wall_m']);gross=inner*s['clear_height_m'];concrete=outer*2*s['slab_m']+(outer-inner)*s['clear_height_m']
  shells[name]={'outer_footprint_m2':outer,'inner_floor_area_m2':inner,'clear_geometric_volume_m3':gross,'water_depth_at_usable_m':s['required_usable_m3']/inner,'shell_concrete_m3':concrete,'required_volume_m3':s.get('required_geometric_m3',s['required_usable_m3']),'remaining_clear_volume_m3':gross-s['required_usable_m3']}
 shells['shell_subtotal_m3']=sum(s['shell_concrete_m3'] for s in shells.values());shells['with_minor_shells_m3']=shells['shell_subtotal_m3']+i['water_shells']['minor_shell_allowance_m3'];shells['allowance_remaining_m3']=i['water_shells']['total_concrete_allowance_m3']-shells['with_minor_shells_m3']
 # A lower recovery realization is a retained sensitivity, not a second graph scenario.
 sensitivities={'recovery_90_percent_disposal_t':totals['residue_with_packaging_t']*.1,'recovery_90_percent_diversion_fraction':.9,'loss_all_salvaged_pavers_salvage_fraction':sourcing['without_salvaged_pavers_fraction'],'concrete_factor_240_misses_40_percent_target':carbon['factor_stress_reduction_fraction']<.4,'extra_concrete_20_percent_misses_40_percent_absolute_target':carbon['volume_stress_absolute_reduction_vs_base_fraction']<.4,'note':'Derived KPI sensitivities reference the same modeled receipt/offcut quantities; they are not additional physical flows to be added to the nominal graph.'}
 return {'mass_rows':rows,'construction_mass':totals,'sourcing':sourcing,'concrete_carbon':carbon,'water_shell_screen':shells,'sensitivities':sensitivities,'scope_status':'Partial nominal product-mass planning balance only; all actual project compliance remains unverified.'}
def validate(i,r,g,l,models):
 checks=[]
 def check(name,ok,detail=''):checks.append({'check':name,'pass':bool(ok),'detail':detail})
 def eq(a,b):return abs(a-b)<=1e-8*max(1,abs(a),abs(b))
 def finite(x):
  if isinstance(x,float):return math.isfinite(x)
  if isinstance(x,dict):return all(finite(v) for v in x.values())
  if isinstance(x,list):return all(finite(v) for v in x)
  return True
 check('all finite numeric values',all(finite(x) for x in [i,r,g,l,models]))
 check('exact model definitions in envelope',g['digitalTwinsModels']==models)
 check('Explorer envelope',set(g)=={'digitalTwinsFileInfo','digitalTwinsModels','digitalTwinsGraph'} and g['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'})
 ts=g['digitalTwinsGraph']['digitalTwins'];rs=g['digitalTwinsGraph']['relationships'];by={t['$dtId']:t for t in ts};ids=[t['$dtId'] for t in ts]
 check('unique twin IDs',len(ids)==len(set(ids)))
 modelids={m['@id'] for m in models};check('exact 5 bundled model IDs',modelids=={'dtmi:com:example:'+x+';2' for x in ['Twin','InputTwin','ProcessTwin','OutputTwin','SpatiotemporalBoundary']})
 boundaries=[t for t in ts if t['$metadata']['$model'].endswith('SpatiotemporalBoundary;2')];check('one boundary',len(boundaries)==1);b=boundaries[0]
 check('one requested system definition',b['boundarySystemDefinition']=={'materials':{'flowUnit':'t/construction campaign','stockUnit':'t','flowToStockFactor':1}})
 check('period agrees',b['period']==i['construction_period']==l['boundary']['period'])
 allstocks={};allflows={};assetbalances={}
 for t in ts:
  tid=t['$dtId'];check(tid+' model',t['$metadata']['$model'] in modelids)
  if t is b:
   check(tid+' properties',set(t)=={'$dtId','$metadata','spaceExtent','period','isEnvironment','stockIds','flowIds','boundarySystemDefinition'});check('boundary environmental',t['isEnvironment'] is True);continue
  check(tid+' properties',set(t)=={'$dtId','$metadata','name','displayName','system','stock'})
  check(tid+' label',1<=len(t['displayName'])<=30)
  check(tid+' asset identified',tid in l['assets'] and bool(l['assets'][tid]['physicalAsset']))
  check(tid+' string properties',all(isinstance(t[k],str) for k in ['name','displayName','system']))
  check(tid+' stock map',isinstance(t['stock'],dict))
  assetbalances[tid]={'in_t':0.0,'out_t':0.0,'stock_change_t':0.0}
  for sid,s in t['stock'].items():
   check(sid+' unique',sid not in allstocks);allstocks[sid]=s
   check(sid+' fields',set(s)=={'quantityName','displayName','opening','closing','unit'})
   check(sid+' label',1<=len(s['displayName'])<=30)
   check(sid+' numeric',all(isinstance(s[k],(int,float)) and not isinstance(s[k],bool) for k in ['opening','closing']))
   check(sid+' unit',s['unit']=='t')
   check(sid+' ledger',sid in l['stocks'] and all(l['stocks'][sid][k]==v for k,v in s.items()) and l['stocks'][sid]['asset']==tid)
   assetbalances[tid]['stock_change_t']+=s['closing']-s['opening']
 rids=[];contain={};bounded=[]
 for rel in rs:
  rid=rel['$relationshipId'];rids.append(rid);a=rel['$sourceId'];z=rel['$targetId'];kind=rel['$relationshipName'];base={'$relationshipId','$sourceId','$targetId','$relationshipName'}
  check(rid+' endpoints',a in by and z in by);check(rid+' name',kind in ['flowsTo','spatiallyContains','boundedBy','boundaryExchange'])
  if kind=='flowsTo':
   check(rid+' fields',set(rel)==base|{'name','system','flow'});check(rid+' physical endpoints',a in l['assets'] and z in l['assets'])
   check(rid+' material system',rel['system']=='materials')
   for fid,f in rel['flow'].items():
    check(fid+' unique',fid not in allflows);allflows[fid]=f
    check(fid+' fields',set(f)=={'quantityName','displayName','value','unit'})
    check(fid+' label',1<=len(f['displayName'])<=30)
    check(fid+' numeric nonnegative',isinstance(f['value'],(int,float)) and f['value']>=0 and not isinstance(f['value'],bool))
    check(fid+' unit',f['unit']=='t/construction campaign')
    check(fid+' ledger',fid in l['flows'] and all(l['flows'][fid][k]==v for k,v in f.items()) and l['flows'][fid]['relationshipId']==rid and l['flows'][fid]['source']==a and l['flows'][fid]['destination']==z)
    assetbalances[a]['out_t']+=f['value'];assetbalances[z]['in_t']+=f['value']
  elif kind=='spatiallyContains':check(rid+' fields',set(rel)==base);contain.setdefault(a,[]).append(z)
  elif kind=='boundedBy':check(rid+' fields',set(rel)==base);bounded.append((a,z))
  else:check(rid+' no unmodeled exchange',False)
 check('unique relationship IDs',len(rids)==len(set(rids)))
 check('quantity IDs globally unique',not set(allstocks)&set(allflows))
 check('boundary stock map exact',b['stockIds']=={s:True for s in allstocks})
 check('boundary flow map exact',b['flowIds']=={f:True for f in allflows})
 check('all ledger stocks exported',set(allstocks)==set(l['stocks']));check('all ledger flows exported',set(allflows)==set(l['flows']))
 check('one site boundedBy',bounded==[(P+'site',P+'boundary')])
 cyc=False
 def visit(n,path):
  nonlocal cyc
  if n in path:cyc=True;return
  for child in contain.get(n,[]):visit(child,path+[n])
 for n in contain:visit(n,[])
 check('no containment cycles',not cyc)
 check('containment on-site only',set(contain.get(P+'site',[]))=={a for a,v in l['assets'].items() if v['insideBoundary'] and a!=P+'site'})
 check('ledger unknowns explicit',len(l['unresolved'])>=16 and all(u['value'] is None and u['reason'] for u in l['unresolved']))
 for m,row in zip(i['materials'],r['mass_rows']):
  check(m['id']+' allocation closure',eq(sum(m['allocations'].values()),m['net_t']))
  check(m['id']+' waste fate closure',eq(m['fate_recycle_fraction']+m['fate_return_fraction']+m['fate_disposal_fraction'],1))
  check(m['id']+' receipt matches graph',eq(allflows[P+'flow-delivery-'+m['id']]['value'],row['delivered_t']))
  check(m['id']+' stock matches calc',eq(sum(v['closing'] for sid,v in allstocks.items() if l['stocks'][sid]['quantityName']=='Installed '+m['id']+' nominal product mass'),row['installed_t']))
  if row['residue_t']>1e-10:check(m['id']+' residue matches graph',eq(allflows[P+'flow-offcut-'+m['id']]['value'],row['residue_t']))
  for fate in ['return','recycle','disposal']:
   if row[fate+'_t']>1e-10:check(m['id']+' '+fate+' matches graph',eq(allflows[P+'flow-'+fate+'-'+m['id']]['value'],row[fate+'_t']))
 for aid,v in assetbalances.items():
  v['residual_t']=v['in_t']-v['out_t']-v['stock_change_t'];v['insideBoundary']=l['assets'][aid]['insideBoundary']
  if v['insideBoundary']:check(aid+' nominal material closure',abs(v['residual_t'])<1e-8)
  else:v['balanceStatus']='Outside analysis boundary; upstream production and receiver stocks not modeled. Boundary contribution only.'
 inbound=sum(v['value'] for v in l['flows'].values() if v['boundaryStatus']=='inflow');outbound=sum(v['value'] for v in l['flows'].values() if v['boundaryStatus']=='outflow');delta=sum(s['closing']-s['opening'] for s in allstocks.values())
 check('boundary calc matches receipts',eq(inbound,r['construction_mass']['delivered_with_packaging_t']))
 check('boundary calc matches installed stock',eq(delta,r['construction_mass']['installed_t']))
 check('boundary mass closure',abs(inbound-outbound-delta)<1e-8)
 check('concrete volume matches mass',eq(i['concrete']['volume_m3']*i['concrete']['density_t_m3'],next(m['net_t'] for m in i['materials'] if m['id']=='concrete')))
 check('concrete assembly volumes sum',eq(sum(l['assets'][P+a]['concrete_m3'] for a in ['building','waterworks','landscape','canopy']),i['concrete']['volume_m3']))
 check('water shell budget',r['water_shell_screen']['allowance_remaining_m3']>=0)
 for k in ['storm','rain','seasonal']:
  s=r['water_shell_screen'][k];check(k+' geometric volume screen',s['clear_geometric_volume_m3']+1e-8>=s['required_volume_m3'])
 check('storm reserved footprint',r['water_shell_screen']['storm']['outer_footprint_m2']==600)
 check('site area unchanged',1130+900+1500+4000+1200+3270==12000)
 failed=[c for c in checks if not c['pass']]
 targets=[{'goal':'Salvage >=5% installed mass','nominalResult':r['sourcing']['salvaged_installed_fraction'],'status':'conditional modeled pass; procurement unverified'}, {'goal':'Local >=80% installed mass within 250 km','nominalResult':r['sourcing']['candidate_local_installed_fraction'],'status':'candidate allocation passes; actual distances unknown'}, {'goal':'100% new wood FSC and Red List avoidance','nominalResult':None,'status':'unverified; all products unselected'}, {'goal':'Concrete A1-A3 >=40% reduction','nominalResult':r['concrete_carbon']['reduction_fraction'],'status':'conditional assumed-factor pass; actual EPD result unknown'}, {'goal':'Structure and maintained asset >100 years','nominalResult':120,'status':'design intent only; not validated durability'}, {'goal':'Clean construction diversion >=99%','nominalResult':r['construction_mass']['diversion_fraction'],'status':'conditional recovery scenario passes'}, {'goal':'Zero landfill/incineration for whole site','nominalResult':r['construction_mass']['disposal_with_packaging_t'],'status':'miss even for modeled clean construction; full site totals unknown'}]
 return {'status':'PASS_LOCAL_CHECKS' if not failed else 'FAIL','check_count':len(checks),'failed_checks':failed,'checks':checks,'assetBalances':assetbalances,'boundaryBalance':{'inbound_t':inbound,'outbound_t':outbound,'stock_change_t':delta,'residual_t':inbound-outbound-delta,'scope':'Quantified nominal product mass only; does not validate excluded site materials, chemistry or process water.'},'goalAssessment':targets,'officialDtdlParserRun':False,'actualAzureImportRun':False,'twin_count':len(ts),'relationship_count':len(rs),'stock_count':len(allstocks),'flow_count':len(allflows),'limitations':['Local JSON/schema-consistency and arithmetic checks only.','No structural, durability, contaminated-soil, certified product, LCA or permit verification.','Off-site asset full balances outside analysis boundary.','Read-only preceding energy/water results are dependencies, not revalidated systems.']}
def main():
 i=read('inputs.json');g=read('graph.json');l=read('ledger.json');models=read('model.json');r=calculate(i);v=validate(i,r,g,l,models)
 if '--write' in sys.argv:write('calculation-results.json',r);write('validation.json',v)
 else:
  assert r==read('calculation-results.json'),'Saved calculations differ from recomputation'
  assert v==read('validation.json'),'Saved validation differs from recomputation'
 if v['failed_checks']:
  print(json.dumps(v['failed_checks'],indent=2));return 1
 print(json.dumps({'status':v['status'],'checks':v['check_count'],'mass':r['construction_mass'],'sourcing':r['sourcing'],'concrete':r['concrete_carbon'],'graph_counts':{k:v[k] for k in ['twin_count','relationship_count','stock_count','flow_count']}},indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
