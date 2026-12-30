#!/usr/bin/env python3
"""Recompute the conditional waste design and validate the delivered export.
Run: python calculations.py
Reads only this directory and (if present) adjacent frozen energy/water files.
Does not write files. Local structural checks are not an official DTDL parser/import.
"""
from pathlib import Path
import json,math,hashlib
from collections import defaultdict
D=Path(__file__).resolve().parent

def read(n):
 def bad(s):raise ValueError('Nonfinite JSON constant '+s)
 return json.loads((D/n).read_text(),parse_constant=bad)

def near(a,b): assert math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-7),(a,b)
def numeric(x):assert isinstance(x,(float,int)) and not isinstance(x,bool) and math.isfinite(x),x
def label(x):assert isinstance(x,str) and 1<=len(x)<=30,x

def verify():
 L=read('ledger.json');G=read('graph.json');M=read('model.json')
 assert G['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'}
 assert G['digitalTwinsModels']==M
 assert hashlib.sha256((D/'model.json').read_bytes()).hexdigest()==L['provenance']['agreed_model_sha256']
 expected={'dtmi:com:example:'+s+';2' for s in ['Twin','InputTwin','ProcessTwin','OutputTwin','SpatiotemporalBoundary']}
 assert {m['@id'] for m in M}==expected
 assert all(m['@context']=='dtmi:dtdl:context;2' for m in M)
 model={m['@id']:m for m in M}
 schemas={s['@id']:s for m in M for s in m.get('schemas',[])}
 def properties(mid):
  m=model[mid];p={}
  if 'extends'in m:p.update(properties(m['extends']))
  p.update({x['name']:x['schema'] for x in m.get('contents',[]) if x['@type']=='Property'})
  return p
 def relationships(mid):
  m=model[mid];r={}
  if 'extends'in m:r.update(relationships(m['extends']))
  r.update({x['name']:x for x in m.get('contents',[]) if x['@type']=='Relationship'})
  return r
 def check(v,s):
  if s=='string':assert isinstance(v,str)
  elif s=='boolean':assert isinstance(v,bool)
  elif s=='double':numeric(v)
  elif isinstance(s,str):check(v,schemas[s])
  elif s['@type']=='Map':
   assert isinstance(v,dict)
   for k,val in v.items():check(k,s['mapKey']['schema']);check(val,s['mapValue']['schema'])
  elif s['@type']=='Object':
   assert set(v)=={f['name'] for f in s['fields']}
   for f in s['fields']:check(v[f['name']],f['schema'])
  elif s['@type']=='Enum':assert v in [x['enumValue'] for x in s['enumValues']]
  else:raise AssertionError(s)
 ts=G['digitalTwinsGraph']['digitalTwins'];rs=G['digitalTwinsGraph']['relationships']
 T={t['$dtId']:t for t in ts};assert len(T)==len(ts)
 b=[t for t in ts if t['$metadata']['$model'].endswith('SpatiotemporalBoundary;2')];assert len(b)==1;b=b[0]
 assert b['boundarySystemDefinition']=={'waste':L['systemUnits']['waste']};assert b['isEnvironment'] is True
 aid=set(T)-{b['$dtId']};assert aid==set(L['assets'])
 stocks={};flows={};exchanges={};rid=set();children=defaultdict(list)
 inside={i for i,a in L['assets'].items() if a['location']=='on-site'}
 for t in ts:
  mid=t['$metadata']['$model'];assert mid in model
  p=properties(mid);assert set(t)=={'$dtId','$metadata'}|set(p)
  assert set(t['$metadata'])=={'$model'}
  for k,s in p.items():check(t[k],s)
  if t['$dtId'] in aid:
   label(t['displayName']);assert t['displayName']==L['assets'][t['$dtId']]['displayName']
   for sid,q in t['stock'].items():
    assert sid not in stocks;stocks[sid]=q;label(q['displayName']);assert q['opening']>=0 and q['closing']>=0
    s=L['stocks'][sid];assert s['asset_id']==t['$dtId'];assert s['system']==t['system']
    for k,v in q.items():assert s[k]==v
    assert q['unit']==L['systemUnits'][s['system']]['stockUnit']
 for r in rs:
  rr=r['$relationshipId'];assert rr not in rid;rid.add(rr)
  src=r['$sourceId'];dst=r['$targetId'];assert src in T and dst in T
  definition=relationships(T[src]['$metadata']['$model'])[r['$relationshipName']]
  targetmodel=T[dst]['$metadata']['$model'];target=definition['target']
  assert targetmodel==target or model[targetmodel].get('extends')==target
  props={x['name']:x['schema'] for x in definition.get('properties',[])}
  assert set(r)=={'$relationshipId','$sourceId','$targetId','$relationshipName'}|set(props)
  for k,s in props.items():check(r[k],s)
  if r['$relationshipName']=='spatiallyContains':children[src].append(dst);assert dst in inside
  if r['$relationshipName']=='boundedBy':assert src=='nehx-site' and dst==b['$dtId']
  if r['$relationshipName']=='flowsTo':
   for fid,q in r['flow'].items():
    assert fid not in flows;flows[fid]=q;label(q['displayName']);assert q['value']>=0
    x=L['quantities'][fid];assert x['relationship_id']==rr and x['source_asset']==src and x['target_asset']==dst
    assert x['system']==r['system'];assert q['unit']==L['systemUnits'][r['system']]['flowUnit']
    for k,v in q.items():assert x[k]==v
    assert (src in inside or dst in inside)==(b['flowIds'].get(fid) is True)
  if r['$relationshipName']=='boundaryExchange':
   assert src==b['$dtId'] and dst in inside;assert rr not in exchanges;exchanges[rr]=r
   label(r['displayName']);assert r['value']>=0
   x=L['quantities'][rr];assert x['asset_id']==dst
   for k in props:assert x[k]==r[k]
   assert r['unit']==L['systemUnits'][r['system']]['flowUnit']
 assert set(L['quantities'])==set(flows)|set(exchanges)
 assert set(L['stocks'])==set(stocks)
 assert set(stocks).isdisjoint(flows);assert set(stocks).isdisjoint(exchanges);assert set(flows).isdisjoint(exchanges)
 assert b['stockIds']=={k:True for k,s in L['stocks'].items() if s['inside_boundary']}
 assert set(b['flowIds'])<=(set(flows))
 assert set(children['nehx-site'])==inside-{'nehx-site'}
 def dfs(n,trail):
  assert n not in trail
  for c in children[n]:dfs(c,trail+[n])
 dfs('nehx-site',[])
 # Independently compute design, using plain arithmetic and the stated inputs.
 pop=25000;gen=pop*500/1000;baseline=gen*.5
 reuse_in=500;dry_in=3750;organic_in=3000;special_in=275;inert_in=500
 direct_residual=gen-sum([reuse_in,dry_in,organic_in,special_in,inert_in])
 reuse_out=reuse_in*.9;reuse_reject=reuse_in-reuse_out
 dry_out=3425;dry_reject=dry_in-dry_out
 organic_reject=organic_in*.05;ad_feed=organic_in-organic_reject
 residual=direct_residual+reuse_reject+dry_reject+organic_reject
 special_product=200;special_disposal=special_in-special_product
 inert_product=300;inert_disposal=inert_in-inert_product
 bottom=residual*.25;flue=residual*.04;direct=special_disposal+inert_disposal;landfill=bottom+flue+direct
 biogas=ad_feed*.15;digestate=ad_feed-biogas
 expected_calc={'generated_tonne':gen,'baseline_landfill_tonne':baseline,'target_landfill_ceiling_tonne':baseline*.4,'reuse_tonne':reuse_out,'recycling_products_tonne':dry_out+special_product+inert_product,'organics_to_ad_tonne':ad_feed,'residual_to_wte_tonne':residual,'direct_landfill_tonne':direct,'bottom_ash_tonne':bottom,'flue_residue_tonne':flue,'total_landfill_tonne':landfill,'landfill_reduction_fraction':1-landfill/baseline,'landfill_fraction_of_generation':landfill/gen,'headroom_tonne':baseline*.4-landfill,'minimum_baseline_for_60_percent_tonne':landfill/.4,'minimum_baseline_landfill_share':landfill/.4/gen,'sorting_rejects_tonne':reuse_reject+dry_reject+organic_reject,'accepted_reuse_and_recycling_tonne':reuse_out+dry_out+special_product+inert_product,'biogas_tonne':biogas,'digestate_tonne':digestate,'site_waste_in_tonne':gen+dry_reject,'site_waste_out_tonne':reuse_out+dry_in+ad_feed+special_in+inert_in+residual,'known_combustion_mass_residual_tonne':residual-bottom-flue,'onsite_inventory_open_tonne':35+15+10+40+5+10,'onsite_inventory_close_tonne':35+15+10+40+5+10,'residual_headroom_days_at_mean':(100-40)/(residual/365),'organic_stock_residence_days_at_mean':10/(organic_in/365),'organic_capacity_days_at_mean':30/(organic_in/365),'onsite_power_MWh':50+30+15+5+5+150,'onsite_incremental_power_MWh':30+15+5+5+150,'offsite_power_MWh':150+187.5+171+27.5+5,'offsite_incremental_power_MWh':187.5+171+27.5+5,'additional_land_ha':.15+.15,'shared_refuse_land_ha':.5,'total_identified_reservations_ha':3+8.95+.3,'fixed_residual_extractable_MWh':residual*2,'fixed_returned_heat_MWh':residual*2*.9,'sludge_carrier_m3':4015}
 for k,v in expected_calc.items():near(L['calculations'][k],v)
 qv={k:q['value'] for k,q in L['quantities'].items()}
 expected_flows={'reuse-products':reuse_out,'reuse-reject':reuse_reject,'dry-products':dry_out,'dry-reject':dry_reject,'organics-feed':ad_feed,'organics-reject':organic_reject,'residual-feed':residual,'bottom-ash':bottom,'flue-residue':flue,'biogas':biogas,'digestate':digestate,'waste-fuel':residual*2,'returned-heat':residual*2*.9}
 for k,v in expected_flows.items():near(qv['nehx-f-'+k],v)
 near(sum(qv['nehx-f-'+k] for k in ['special-landfill','inert-landfill','bottom-ash','flue-residue']),landfill)
 for bcheck in L['asset_balances']:
  a=bcheck['asset_id'];sys=bcheck['system'];i=o=0
  for q in L['quantities'].values():
   if q['system']!=sys:continue
   if q['kind']=='flow':
    if q['source_asset']==a:o+=q['value']
    if q['target_asset']==a:i+=q['value']
   elif q['asset_id']==a:
    if q['direction']=='inflow':i+=q['value']
    else:o+=q['value']
  ds=sum(s['closing']-s['opening'] for s in L['stocks'].values() if s['asset_id']==a and s['system']==sys)
  near(i,bcheck['input']);near(o,bcheck['output']);near(ds,bcheck['stock_change']);near(i-o-ds,bcheck['known_transfer_residual'])
  if not L['assets'][a]['terminal_interface'] and not(a=='nehx-wte' and sys=='waste'):near(i-o-ds,0)
 for bc in L['boundary_balances']:
  sys=bc['system'];i=sum(q['value'] for q in L['quantities'].values() if q['system']==sys and q['boundary_status']=='inflow');o=sum(q['value'] for q in L['quantities'].values() if q['system']==sys and q['boundary_status']=='outflow')
  ds=sum(s['closing']-s['opening'] for s in L['stocks'].values() if s['system']==sys and s['inside_boundary'])
  near(i,bc['input']);near(o,bc['output']);near(i-o-ds,bc['residual'])
  if sys!='energy':near(i-o-ds,0)
 for sc in L['sensitivity_scenarios']:
  near(sc['reduction_fraction'],1-sc['landfill_tonne']/sc['baseline_tonne'])
  assert sc['target_pass']==(sc['landfill_tonne']<=sc['baseline_tonne']*.4+1e-9)
 assert len(L['unresolved'])>=20
 for u in L['unresolved']:assert {'id','asset','direction','system','quantity','unit','reason','affected_check','status'}<=set(u) and u['asset'] in aid
 # Hash/source checks are possible at the intended sibling repository location.
 checked=[];missing=[]
 for f,h in L['provenance']['read_only_input_sha256'].items():
  p=D.parent/f
  if p.exists():assert hashlib.sha256(p.read_bytes()).hexdigest()==h,f;checked.append(f)
  else:missing.append(f)
 if not missing:
  e=json.loads((D.parent/'energy/ledger.json').read_text());w=json.loads((D.parent/'water/ledger.json').read_text())
  near(e['quantities']['nehe-f-waste-mass']['value'],residual)
  near(e['quantities']['nehe-f-waste-heat']['value'],qv['nehx-f-returned-heat'])
  for new,old in L['interfaces'][2]['quantity_links'].items():
   if new in L['stocks']:near(L['stocks'][new]['opening'],w['stocks'][old]['opening'])
   else:near(qv[new],w['quantities'][old]['value'])
  near(L['calculations']['fixed_residual_recovery_fraction'],e['calculations']['waste_recovery_fraction'])
  near(L['calculations']['energy_existing_water_heat_shortfall_MWh'],w['calculations']['energy_fixed_heat_shortfall_MWh'])
  pwr=expected_calc['onsite_incremental_power_MWh'];f=1000/e['calculations']['heated_area_m2']
  near(L['calculations']['combined_electricity_without_thermal_rebalance_kWh_m2'],e['calculations']['conservative_electricity_kWh_per_m2']+(w['calculations']['incremental_water_power_MWh']+pwr)*f)
  near(L['calculations']['combined_diagnostic_with_water_rebalance_kWh_m2'],w['calculations']['energy_conditional_combined_conservative_kWh_m2']+pwr*f)
  near(L['calculations']['combined_diagnostic_including_new_offsite_kWh_m2'],w['calculations']['energy_conditional_combined_conservative_kWh_m2']+(pwr+expected_calc['offsite_incremental_power_MWh'])*f)
 return {'local_export_validation':'PASS','arithmetic_and_ledger_agreement':'PASS','twins':len(ts),'relationships':len(rs),'quantified_transfers':len(L['quantities']),'populated_stocks':len(stocks),'unresolved_records':len(L['unresolved']),'nominal_landfill_tonne':landfill,'conditional_reduction_percent':100*(1-landfill/baseline),'minimum_baseline_tonne':landfill/.4,'read_only_input_files_verified':len(checked),'missing_optional_sibling_files':missing,'combustion_mass_balance':'INCOMPLETE:3550 t known-transfer residual, plus unknown reactants/gases','broad_actual_landfill_target':'UNVERIFIED','official_DTDL_parser':'NOT RUN','Azure_import':'NOT PERFORMED'}
if __name__=='__main__':print(json.dumps(verify(),indent=2))
