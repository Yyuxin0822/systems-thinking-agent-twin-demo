#!/usr/bin/env python3
"""Recompute the water concept, check Explorer export and preserve unresolved balances.
Run: python calculations.py [directory_containing_export]
Uses Python standard library. It reads files and prints results; it never changes files.
This is a local structural/dimensional/arithmetic check, not an official DTDL parser,
Azure import, calibrated simulation, field validation or evidence of regulatory compliance.
"""
from pathlib import Path
from collections import defaultdict
import sys,json,math,hashlib
D=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
M=json.loads((D/'model.json').read_text());G=json.loads((D/'graph.json').read_text());L=json.loads((D/'ledger.json').read_text())
P='nehw-';T=G['digitalTwinsGraph']['digitalTwins'];R=G['digitalTwinsGraph']['relationships']
def close(a,b,label='',tol=1e-7):
 assert math.isfinite(a) and math.isfinite(b) and abs(a-b)<=tol*max(1.,abs(a),abs(b)),(label,a,b)
def label(s):assert isinstance(s,str) and 1<=len(s)<=30,(s,len(s))
assert G['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'}
assert G['digitalTwinsModels']==M
mi={m['@id']:m for m in M};assert len(mi)==5
assert set(mi)=={f'dtmi:com:example:{s};2' for s in ['Twin','InputTwin','ProcessTwin','OutputTwin','SpatiotemporalBoundary']}
assert all(m['@context']=='dtmi:dtdl:context;2' for m in M)
schemas={s['@id']:s for m in M for s in m.get('schemas',[])}
def content(mid):
 m=mi[mid];base=content(m['extends']) if 'extends' in m else {};return base|{x['name']:x for x in m.get('contents',[])}
def conforms(value,schema):
 if isinstance(schema,str):
  if schema=='string':assert isinstance(value,str)
  elif schema=='double':assert isinstance(value,(float,int)) and not isinstance(value,bool) and math.isfinite(value)
  elif schema=='boolean':assert isinstance(value,bool)
  else:conforms(value,schemas[schema])
 elif schema['@type']=='Map':
  assert isinstance(value,dict)
  for k,v in value.items():conforms(k,schema['mapKey']['schema']);conforms(v,schema['mapValue']['schema'])
 elif schema['@type']=='Object':
  assert set(value)=={f['name'] for f in schema['fields']}
  for f in schema['fields']:conforms(value[f['name']],f['schema'])
 elif schema['@type']=='Enum':assert value in {v['enumValue'] for v in schema['enumValues']}
 else:raise AssertionError(schema)
by={t['$dtId']:t for t in T};assert len(by)==len(T)
assert len({r['$relationshipId'] for r in R})==len(R)
assert all(a.startswith(P) for a in by)
stock={};flows={};ex={};children=defaultdict(list)
for t in T:
 c=content(t['$metadata']['$model']);props={k:v for k,v in c.items() if v['@type']=='Property'}
 assert set(t)=={'$dtId','$metadata'}|set(props)
 for k,v in props.items():conforms(t[k],v['schema'])
 if 'displayName' in t:label(t['displayName'])
 for sid,z in t.get('stock',{}).items():
  assert sid not in stock;stock[sid]=(t['$dtId'],z);label(z['displayName']);q=L['stocks'][sid]
  for k,v in z.items():assert q[k]==v
  assert q['asset_id']==t['$dtId'] and q['system']==t['system']
  assert z['unit']==L['systemUnits'][t['system']]['stockUnit']
  assert q['opening_time'] and q['closing_time'] and q['period']==L['period']['label']
for r in R:
 a,b=r['$sourceId'],r['$targetId'];assert a in by and b in by
 spec=content(by[a]['$metadata']['$model'])[r['$relationshipName']];assert spec['@type']=='Relationship'
 target=by[b]['$metadata']['$model']; assert target==spec['target'] or(spec['target']=='dtmi:com:example:Twin;2' and target in {f'dtmi:com:example:{x}Twin;2' for x in ['Input','Process','Output']})
 props={v['name']:v for v in spec.get('properties',[])}
 assert set(r)=={'$relationshipId','$sourceId','$targetId','$relationshipName'}|set(props)
 for k,v in props.items():conforms(r[k],v['schema'])
 if r['$relationshipName']=='spatiallyContains':children[a].append(b)
 if r['$relationshipName']=='flowsTo':
  for fid,z in r['flow'].items():
   assert fid not in flows;flows[fid]=(r,z);label(z['displayName']);assert z['value']>=0
   q=L['quantities'][fid]
   for k,v in z.items():assert q[k]==v
   assert q['source_asset']==a and q['target_asset']==b and q['relationship_id']==r['$relationshipId'] and q['system']==r['system']
   assert z['unit']==L['systemUnits'][r['system']]['flowUnit']
   assert q['period']==L['period']['label'] and q['duration_days']==365
 if r['$relationshipName']=='boundaryExchange':
  eid=r['$relationshipId'];assert a==P+'boundary';ex[eid]=r;label(r['displayName']);assert r['value']>=0
  q=L['quantities'][eid]
  for k in ['direction','system','quantityName','displayName','value','unit']:assert q[k]==r[k]
  assert q['asset_id']==b and q['period']==L['period']['label'] and q['duration_days']==365
  assert r['unit']==L['systemUnits'][r['system']]['flowUnit']
assert set(stock)==set(L['stocks'])
assert set(flows)|set(ex)==set(L['quantities'])
assert not(set(flows)&set(stock))
def descend(a,path=()):
 assert a not in path,'containment cycle';s={a}
 for b in children[a]:s|=descend(b,path+(a,))
 return s
inside=descend(P+'site');assert inside=={k for k,v in L['assets'].items() if v['location']=='on-site'}
assert set(L['assets'])==set(by)-{P+'boundary'}
bd=by[P+'boundary'];assert bd['stockIds']=={s:True for s,(a,z) in stock.items() if a in inside}
assert bd['flowIds']=={fid:True for fid,(r,z) in flows.items() if r['$sourceId'] in inside or r['$targetId'] in inside}
assert bd['boundarySystemDefinition']=={'water':{'flowUnit':'m3/year','stockUnit':'m3','flowToStockFactor':1.}}
assert sum(r['$relationshipName']=='boundedBy' for r in R)==1
for r in ex.values():assert r['$targetId'] in inside
for q in L['unresolved']:
 assert all(k in q for k in ['id','asset','direction','system','quantity','unit','reason','affected_check'])
 assert q['asset'] in by and q['id'] not in L['quantities']
def F(k):return flows[P+'f-'+k][1]['value']
def X(k):return ex[P+'x-'+k]['value']
# Independent unit arithmetic: people * litres/person/day * days / 1000 = m3/year.
n=25000;days=365;factor=n*days/1000;potable=95*factor;reuse=25*factor;grey=30*factor;ww=88*factor;sludge=.005*ww;eff=ww-sludge
expected={'potable-in':potable,'potable-homes':93*factor,'grey-capture':grey,'reuse-product':.95*grey,'reuse-toilets':reuse,'reuse-surplus':.95*grey-reuse,'grey-reject':.05*grey,'direct-sewage':83*factor,'sewer-in':ww,'plant-effluent':eff,'effluent-export':eff,'sludge-water':sludge,'sludge-export':sludge,'runoff-greenroof':84000,'runoff-roof':105000,'runoff-hardscape':385000,'runoff-landscape':140000,'storm-harbor':642600}
for k,v in expected.items():close(F(k),v,k)
expected_x={'potable-leak':2*factor,'house-consumption':5*factor,'rain-greenroof':30*10000*.7,'rain-roof':15*10000*.7,'rain-hardscape':55*10000*.7,'rain-landscape':50*10000*.7,'rain-harbor':50*10000*.7,'roof-et':30*10000*.7*.6,'land-et':50*10000*.7*.6,'storm-et':714000*.1}
for k,v in expected_x.items():close(X(k),v,k)
power={'network':potable*.15/1000,'grey':grey*.6/1000,'reuse':reuse*.15/1000,'plant':ww*.65/1000,'storm':714000*.03/1000}
for k,v in power.items():close(F('power-'+k),v,k);close(X('power-release-'+k),v,k)
for sy,g,ef,sf,rf in [('COD',100,.1,.1,.8),('nitrogen',12,.2,.15,.65),('phosphorus',1.8,.1,.9,0)]:
 load=n*days*g/1000;close(X('load-'+sy),load,sy);close(F(sy+'-in'),load,sy)
 for suffix,v in [('eff',ef),('export',ef),('sludge',sf),('sludge-export',sf)]:close(F(sy+'-'+suffix),load*v,sy+suffix)
 z=L['pollutant_results'][sy]
 close(z['mass_reduction_fraction'],1-ef,sy);assert 1-ef>=.5
 close(z['effluent_concentration_mg_L'],load*ef/eff*1000,sy)
 close(z['baseline_concentration_mg_L'],load/(200*factor)*1000,sy)
 close(z['concentration_reduction_fraction_if_baseline_sewer_200_Lpd'],1-ef*200*factor/eff,sy)
 assert z['concentration_reduction_fraction_if_baseline_sewer_200_Lpd']>=.5
 if sy=='nitrogen':close(X('nitrogen-gas'),load*rf,sy)
 if sy=='COD':close(L['reactions'][P+'rx-cod']['value'],load*rf,'COD reaction')
# Known transfers are balanced without inventing an unquantified harbor outflow.
S=defaultdict(lambda:[0.,0.]);B=defaultdict(lambda:[0.,0.])
for r,z in flows.values():
 a,b,sy=r['$sourceId'],r['$targetId'],r['system'];v=z['value'];S[a,sy][1]+=v;S[b,sy][0]+=v
 if a not in inside and b in inside:B[sy][0]+=v
 if a in inside and b not in inside:B[sy][1]+=v
for r in ex.values():
 i=0 if r['direction']=='inflow' else 1;S[r['$targetId'],r['system']][i]+=r['value'];B[r['system']][i]+=r['value']
for (a,sy),(i,o) in S.items():
 q=L['asset_balances'][a+'|'+sy];react=730000 if a==P+'plant' and sy=='COD' else 0
 for k,v in [('input',i),('output',o),('reaction_sink',react),('known_transfer_residual',i-o),('residual_after_assumed_reaction_and_cyclic_stock',i-o-react)]:close(q[k],v,a+sy+k)
 if a in inside and a!=P+'harbor':close(i-o-react,0.,a+' conditional closure')
 if a==P+'harbor':close(i-o,992600.,'known harbor inputs');assert q['stock_change_assumption'] is None
for sy,(i,o) in B.items():
 q=L['boundary_balances'][sy];react=730000 if sy=='COD' else 0
 for k,v in [('input',i),('output',o),('reaction_sink',react),('known_transfer_residual',i-o),('residual_after_reaction',i-o-react)]:close(q[k],v,sy+k)
 if sy!='water':close(i-o-react,0.,sy+' conditional boundary')
 else:close(i-o,992600.,'whole-site unknown water terms')
for sid,(a,z) in stock.items():close(z['closing']-z['opening'],0.,sid)
# Capacity calculations describe a hypothetical event, not an annual flow claimed to occur.
area_eff=(45+55)*.9+50*.3;storm=30/1000*area_eff*10000
close(storm,31500.,'30 mm runoff');assert storm<=36000
close(60/1000*area_eff*10000-36000,27000.,'60 mm exceedance')
assert (6600-2200)>=2*(ww/365)
assert (1500-500)>=grey/365
# Compare to frozen energy assumptions; this does not revise its graph or dispatch.
oldpotential=1368750*1.163*8/1000;potential=eff*1.163*8/1000
oldsource=.9*oldpotential;source=.9*potential;heatgap=(oldsource-source)*4/3;extra_hp=heatgap/3.5-(oldsource-source)/3
energy_conservative=(21666.010187969925+150+sum(power.values())+extra_hp)*1000/990000
C={'residents':n,'days':days,'baseline_potable_m3':200*factor,'nominal_potable_m3':potable,'nominal_L_per_person_day':95.,'target_max_m3':100*factor,'saving_fraction':1-95/200,'potable_headroom_m3':5*factor,'indoor_potable_m3':93*factor,'toilet_reuse_m3':reuse,'greywater_capture_m3':grey,'greywater_product_m3':.95*grey,'wastewater_m3':ww,'treated_effluent_m3':eff,'sludge_carrier_m3':sludge,'mean_wastewater_m3_day':ww/365,'incremental_water_power_MWh':sum(power.values()),'land_precipitation_m3':150*10000*.7,'direct_waterbody_precipitation_m3':50*10000*.7,'land_evapotranspiration_m3':126000+210000+71400,'land_harbor_return_m3':642600.,'rainfall_return_fraction':(407400+642600)/1050000,'storm_design_depth_mm':30.,'storm_effective_area_ha':area_eff,'storm_design_storage_demand_m3':storm,'storm_active_storage_m3':36000.,'storm_design_storage_headroom_m3':36000-storm,'storm_drawdown_hours_at_300_L_s':storm/(.3*3600),'storm_60_mm_overflow_m3':27000.,'reuse_10_percent_outage_Lpd':95+25*.1,'reuse_max_outage_fraction_to_meet_100':(100-95)/25,'reuse_complete_outage_Lpd':95+25,'potable_tank_gross_hours_at_mean':1500/(potable/365)*24,'reuse_usable_hours_at_mean':600/(reuse/365)*24,'reuse_setpoint_available_hours':400/(reuse/365)*24,'energy_fixed_wastewater_flow_m3':1368750.,'energy_water_flow_ratio':eff/1368750.,'energy_fixed_wastewater_potential_MWh':oldpotential,'energy_water_benchmark_potential_MWh':potential,'energy_water_benchmark_source_MWh':source,'energy_fixed_heat_shortfall_MWh':heatgap,'energy_rebalance_extra_HP_power_MWh':extra_hp,'energy_conditional_combined_conservative_kWh_m2':energy_conservative,'energy_no_rebalance_extra_water_power_kWh_m2':sum(power.values())*1000/990000,'engineered_water_input_m3':potable+1050000,'engineered_water_output_m3':(2+5)*factor+eff+sludge+407400+642600,'engineered_water_residual_m3':0.}
assert set(C)|{'annual_infiltration_credit_m3'}==set(L['calculations'])
assert L['calculations']['annual_infiltration_credit_m3'] is None
for k,v in C.items():close(L['calculations'][k],v,k)
assert 95<=100 and heatgap>0 and 95+25>100
assert L['scenarios']['treatment_degradation']['concentration_KPI_pass'] is False
# Ensure saved read-only energy inputs still match when available beside water/.
energy_dir=D.parent/'energy'; energy_hash_check='not available in standalone water package'
if energy_dir.exists():
 for name,digest in L['provenance']['energy_input_sha256'].items():assert hashlib.sha256((energy_dir/name).read_bytes()).hexdigest()==digest,name+' changed'
 energy_hash_check='PASS: all five read-only energy inputs unchanged'
print(json.dumps({'status':'PASS: local structure, dimensions and conditional annual arithmetic','counts':{'models':len(M),'twins':len(T),'relationships':len(R),'stocks':len(stock),'flows':len(flows),'boundary_exchanges':len(ex),'unresolved':len(L['unresolved'])},'results':C,'energy_inputs':energy_hash_check,'known_misses':L['validation']['known_misses'],'not_performed':['Official DTDL parser','Azure import','Calibrated hydrology or biological treatment simulation','Real-world performance validation']},indent=2))
