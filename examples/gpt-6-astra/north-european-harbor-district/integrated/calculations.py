#!/usr/bin/env python3
"""Read-only integrated reference-year arithmetic and local export validation.
Run: python calculations.py [directory-containing-deliverables]
Only Python standard library is required. Input sibling hashes are checked when
available. Official DTDL parser, Azure import and field validation are not done.
All flows are annual totals per 365 days; stock endpoints span that same year.
"""
from pathlib import Path
from collections import defaultdict
import hashlib,json,math,sys
B=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
M=json.loads((B/'model.json').read_text());G=json.loads((B/'graph.json').read_text());L=json.loads((B/'ledger.json').read_text())
def close(a,b,name,tol=1e-8):
 assert math.isfinite(a) and math.isfinite(b),(name,a,b)
 assert abs(a-b)<=tol*max(1,abs(b)),(name,a,b)
def finite(x):
 if isinstance(x,float):assert math.isfinite(x)
 elif isinstance(x,dict):
  for v in x.values():finite(v)
 elif isinstance(x,list):
  for v in x:finite(v)
for obj in [M,G,L]:finite(obj)
assert hashlib.sha256((B/'model.json').read_bytes()).hexdigest()==L['provenance']['agreed_model_sha256']
assert G['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'}
assert G['digitalTwinsModels']==M
models={m['@id']:m for m in M}
assert set(models)=={f'dtmi:com:example:{n};2' for n in ['Twin','InputTwin','ProcessTwin','OutputTwin','SpatiotemporalBoundary']}
assert all(m['@context']=='dtmi:dtdl:context;2' for m in M)
schemas={s['@id']:s for m in M for s in m.get('schemas',[])}
def contents(mid):
 m=models[mid];p=m.get('extends',[]);p=[p] if isinstance(p,str) else p;d={}
 for par in p:d.update(contents(par))
 d.update({c['name']:c for c in m.get('contents',[])})
 return d
def matches(v,s):
 if isinstance(s,str):
  if s=='string':assert isinstance(v,str)
  elif s=='double':assert isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
  elif s=='boolean':assert isinstance(v,bool)
  else:matches(v,schemas[s])
 elif s['@type']=='Map':
  assert isinstance(v,dict)
  for k,x in v.items():matches(k,s['mapKey']['schema']);matches(x,s['mapValue']['schema'])
 elif s['@type']=='Object':
  fields={f['name']:f['schema'] for f in s['fields']};assert set(v)==set(fields)
  for k,x in v.items():matches(x,fields[k])
 elif s['@type']=='Enum':assert v in {e['enumValue'] for e in s['enumValues']}
 else:raise AssertionError(s)
def label(v):assert isinstance(v,str) and 1<=len(v)<=30,(v,len(v))
T=G['digitalTwinsGraph']['digitalTwins'];R=G['digitalTwinsGraph']['relationships'];twin={t['$dtId']:t for t in T}
assert len(twin)==len(T);assert len({r['$relationshipId'] for r in R})==len(R)
stock={};qty={};flow={};exch={};parents={}
for t in T:
 assert t['$dtId'].startswith('nehi-');assert set(t['$metadata'])=={'$model'}
 c=contents(t['$metadata']['$model']);props={k:v for k,v in c.items() if v['@type']=='Property'}
 assert set(t)==set(props)|{'$dtId','$metadata'},t['$dtId']
 for k,p in props.items():matches(t[k],p['schema'])
 if 'displayName' in t:label(t['displayName'])
 for k,v in t.get('stock',{}).items():
  assert k not in stock;label(v['displayName']);stock[k]=(t['$dtId'],v)
  assert v['opening']>=0 and v['closing']>=0
for r in R:
 a,b=r['$sourceId'],r['$targetId'];assert a in twin and b in twin
 typ=r['$relationshipName'];c=contents(twin[a]['$metadata']['$model']);assert typ in c and c[typ]['@type']=='Relationship'
 targetmodel=twin[b]['$metadata']['$model'];target=models[targetmodel]
 assert targetmodel==c[typ]['target'] or target.get('extends')==c[typ]['target'],(a,b,typ)
 props={p['name']:p for p in c[typ].get('properties',[])}
 assert set(r)=={'$relationshipId','$sourceId','$targetId','$relationshipName'}|set(props)
 for k,p in props.items():matches(r[k],p['schema'])
 if typ=='spatiallyContains':assert b not in parents;parents[b]=a
 if typ=='flowsTo':
  for k,v in r['flow'].items():
   assert k not in qty and k not in stock;label(v['displayName']);assert v['value']>=0
   qty[k]=v;flow[k]=(r,v)
 elif typ=='boundaryExchange':
  k=r['$relationshipId'];assert k not in qty and k not in stock;label(r['displayName']);assert r['value']>=0
  qty[k]=r;exch[k]=r
for start in parents:
 seen=set();cur=start
 while cur in parents:
  assert cur not in seen;seen.add(cur);cur=parents[cur]
assert len([t for t in T if t['$metadata']['$model'].endswith('SpatiotemporalBoundary;2')])==1
boundary=twin['nehi-boundary'];assert boundary['isEnvironment'] is True
assert set(boundary['boundarySystemDefinition'])=={'energy','water','waste'}
inside={k for k,a in L['assets'].items() if a['location']=='on-site'}
assert inside==set(parents)|{'nehi-site'}
assert len([r for r in R if r['$relationshipName']=='boundedBy'])==1
assert {k for k,v in boundary['stockIds'].items() if v}=={k for k,(a,v) in stock.items() if a in inside}
assert all(boundary['stockIds'].values()) and all(boundary['flowIds'].values())
assert set(boundary['flowIds'])=={k for k,(r,v) in flow.items() if r['$sourceId'] in inside or r['$targetId'] in inside}
assert set(qty)==set(L['quantities']);assert set(stock)==set(L['stocks'])
for k,(a,v) in stock.items():
 sm=L['stocks'][k];assert sm['asset_id']==a;assert sm['system']==twin[a]['system'];assert sm['opening_time'] and sm['closing_time']
 for f,x in v.items():assert sm[f]==x,(k,f)
 assert v['unit']==L['systemUnits'][sm['system']]['stockUnit']
for k,v in qty.items():
 lm=L['quantities'][k]
 for f in ['quantityName','displayName','value','unit']:assert lm[f]==v[f],(k,f)
 assert lm['duration_days']==365 and lm['period']==boundary['period']
 assert v['unit']==L['systemUnits'][lm['system']]['flowUnit']
 if k in flow:
  r=flow[k][0];assert lm['source_asset']==r['$sourceId'] and lm['target_asset']==r['$targetId'];assert lm['system']==r['system'];assert lm['relationship_id']==r['$relationshipId']
 else:
  r=exch[k];assert r['$sourceId']=='nehi-boundary' and r['$targetId'] in inside;assert lm['asset_id']==r['$targetId'];assert lm['direction']==r['direction']
for k,u in L['systemUnits'].items():assert u['flowToStockFactor']==1.0
assert all(u['asset'] in twin for u in L['unresolved'])
assert len({u['id'] for u in L['unresolved']})==len(L['unresolved'])
# Recompute amounts independently from physical design inputs.
def value(k):return qty[k]['value']
def vclose(k,v):close(value(k),v,k)
area=11000*90;useful=area*50/1000;production=useful/.95+50
potable=25000*95*365/1000;indoor=25000*93*365/1000;reuse=25000*25*365/1000;grey=25000*30*365/1000
sewage=indoor-25000*5*365/1000;eff=sewage*.995;sludge=sewage*.005
raw=sewage*1.163*8/1000;potential=eff*1.163*8/1000;captured=.9*potential;wwpower=captured/(4-1);wwheat=captured+wwpower
harborheat=production-9000-99-wwheat;harborpower=harborheat/3.5;harborsource=harborheat-harborpower;sea=harborsource*1000/(1.163*3)
waterpower=potable*.15/1000+grey*.6/1000+reuse*.15/1000+sewage*.65/1000+714000*.03/1000
wastepower=50+30+15+5+5+150;offsite=3750*.05+2850*.06+275*.1+500*.01+150
onsite=8910+wwpower+harborpower+100+500+150+200+waterpower+wastepower
factor=useful/production
expected={'heated_area_m2':area,'useful_heat_MWh':useful,'plant_heat_MWh':production,'wastewater_m3':sewage,'effluent_to_heat_recovery_m3':eff,'ww_potential_MWh':potential,'ww_source_MWh':captured,'ww_heat_MWh':wwheat,'ww_electricity_MWh':wwpower,'harbor_heat_MWh':harborheat,'harbor_electricity_MWh':harborpower,'harbor_source_MWh':harborsource,'harbor_water_m3':sea,'heat_shortfall_reassigned_MWh':15281.82-wwheat,'electricity_rebalance_delta_MWh':wwpower+harborpower-(3820.455+7935.555187969926),'onsite_electricity_MWh':onsite,'external_allocated_electricity_MWh':offsite,'all_allocated_electricity_MWh':onsite+offsite,'purchased_heat_MWh':9000,'onsite_electricity_kWh_m2':onsite*1000/area,'all_allocated_electricity_kWh_m2':(onsite+offsite)*1000/area,'onsite_purchased_energy_kWh_m2':(onsite+9000)*1000/area,'conservative_purchased_energy_kWh_m2':(onsite+offsite+9000)*1000/area,'conservative_electric_headroom_MWh':area*.025-onsite-offsite,'extra_boiler_heat_headroom_MWh':(area*.025-onsite-offsite)/(1/.99-1/3.5),'minimum_area_for_conservative_25_cap_m2':(onsite+offsite)*1000/25,'delivered_source_factor':factor,'residual_waste_source_delivered_MWh':9000*factor,'wastewater_source_delivered_MWh':captured*factor,'residual_waste_recovery_fraction':.9*factor,'effluent_sensible_recovery_fraction':.9*factor,'wastewater_sensible_recovery_fraction':captured*factor/raw,'selected_combined_recovery_fraction':(9000+captured)*factor/(10000+raw),'raw_sensible_heat_MWh':raw,'sludge_carrier_sensible_MWh':sludge*1.163*8/1000,'cooled_effluent_degC':7+(potential-captured-50)*1000/(eff*1.163),'potable_m3':potable,'potable_Lpd':potable*1000/(25000*365),'potable_reduction_fraction':1-95/200,'potable_headroom_m3':25000*5*365/1000,'grey_reuse_m3':reuse,'landfill_tonne':75+200+5000*(.25+.04),'baseline_landfill_tonne':25000*.5*.5,'landfill_reduction_fraction':1-1725/6250,'landfill_headroom_tonne':6250*.4-1725,'minimum_landfill_baseline_tonne':1725/.4,'known_combustion_mass_residual_tonne':5000-1450,'identified_land_reservations_ha':8.95+3+.3,'site_land_ha':200-50,'peak_heat_MW':(990000*35/1e6+6)/.95,'boiler_available_with_all_units_MW':3*15,'harbor_peak_intake_m3_h':24*1000/(1.163*3),'rain_land_m3':150*10000*.7,'rain_ET_m3':126000+210000+71400,'rain_harbor_m3':714000*.9,'direct_harbor_rain_m3':50*10000*.7,'unclosed_harbor_water_m3':350000+642600,'storm_30mm_demand_m3':105*10000*.03,'storm_active_capacity_m3':36000,'storm_60mm_overflow_m3':105*10000*.06-36000}
assert set(expected)==set(L['calculations'])
for k,v in expected.items():close(L['calculations'][k],v,k)
for k,v in {'nehi-w-f-potable-in':potable,'nehi-w-f-potable-homes':indoor,'nehi-w-f-grey-capture':grey,'nehi-w-f-reuse-toilets':reuse,'nehi-w-f-sewer-in':sewage,'nehi-w-f-plant-effluent':eff,'nehi-w-f-sludge-water':sludge,'nehi-f-effluent-to-tank':eff,'nehi-f-cooled-effluent':eff,'nehi-e-f-heat-homes':useful,'nehi-e-f-ww-thermal':raw,'nehi-f-sewer-sensible':raw,'nehi-f-treated-sensible':potential,'nehi-f-effluent-source-heat':potential,'nehi-e-f-ww-source':captured,'nehi-e-f-ww-residual':potential-captured-50,'nehi-e-f-ww-heat':wwheat,'nehi-e-f-elec-ww':wwpower,'nehi-e-f-harbor-heat':harborheat,'nehi-e-f-elec-harbor':harborpower,'nehi-f-harbor-source':harborsource,'nehi-e-f-harbor-source':harborsource,'nehi-f-seawater-intake':sea,'nehi-f-seawater-return':sea,'nehi-x-f-residual-feed':5000,'nehi-x-f-waste-fuel':10000,'nehi-x-f-returned-heat':9000}.items():vclose(k,v)
close(sum(v['value'] for r,v in flow.values() if r['$sourceId']=='nehi-grid' and r['$targetId'] in inside),onsite,'metered onsite grid sum')
close(sum(v['value'] for r,v in flow.values() if r['$sourceId']=='nehi-grid' and r['$targetId'] not in inside),offsite,'external grid sum')
assert len([1 for r,v in flow.values() if r['$sourceId']=='nehi-wte' and r['$targetId']=='nehi-e-network'])==1
assert len([1 for r,v in flow.values() if r['$sourceId']=='nehi-sludge' and r['system']=='water'])==1
for sys,p in L['pollutant_results'].items():
 total=25000*365*{'COD':.1,'nitrogen':.012,'phosphorus':.0018}[sys];vclose('nehi-w-f-'+sys+'-in',total)
 close(p['mass_reduction_fraction'],1-p['effluent_load']/total,sys+' removal')
 vclose('nehi-f-'+sys+'-cooled-export',p['effluent_load'])
 vclose('nehi-w-f-'+sys+'-sludge-export',p['sludge_load'])
# Independent balance routine validates ledger balances including retained residuals.
def balances(sel):
 d=defaultdict(lambda:{'input':0.,'output':0.,'stock_change':0.,'reaction_sink':0.})
 for r,v in flow.values():
  a,b=r['$sourceId'],r['$targetId'];sys=r['system']
  if a not in sel and b in sel:d[sys]['input']+=v['value']
  if a in sel and b not in sel:d[sys]['output']+=v['value']
 for r in exch.values():
  if r['$targetId'] in sel:d[r['system']]['input' if r['direction']=='inflow' else 'output']+=r['value']
 for a,v in stock.values():
  if a in sel:d[twin[a]['system']]['stock_change']+=v['closing']-v['opening']
 for rx in L['reactions'].values():
  if rx['asset_id'] in sel:d[rx['system']]['reaction_sink']+=rx['value']
 for s,x in d.items():x['known_residual']=x['input']-x['output']-x['stock_change']-x['reaction_sink']
 return d
for key,sel in [('whole_site',inside),('engineered_excluding_natural_harbor',inside-{'nehi-w-harbor'})]:
 d=balances(sel)
 for s,x in d.items():
  for k,v in x.items():close(L['boundary_balances'][key][s][k],v,key+' '+s+' '+k)
  if key=='engineered_excluding_natural_harbor':close(x['known_residual'],0,s+' engineered conditional closure')
close(balances(inside)['water']['known_residual'],992600,'open harbor water')
close(balances(inside)['energy']['known_residual'],-harborsource,'open harbor heat')
for row in L['asset_balances']:
 d=balances({row['asset_id']})[row['system']]
 for k,v in d.items():close(row[k],v,row['asset_id']+' '+row['system']+' '+k)
 if row['status'].startswith('Conditional'):close(d['known_residual'],0,'conditional asset allocation')
close(balances({'nehi-wte'})['waste']['known_residual'],3550,'unclosed combustion mass')
# Monthly flow allocations and stress cases must recompute rather than assert feasibility.
months=L['monthly_dispatch'];assert len(months)==12 and sum(m['days'] for m in months)==365
for fld,target in [('delivered_heat_MWh',useful),('waste_heat_MWh',9000),('wastewater_heat_MWh',wwheat),('boiler_heat_MWh',99),('harbor_heat_MWh',harborheat),('harbor_electricity_MWh',harborpower),('buffer_loss_MWh',50)]:close(sum(m[fld] for m in months),target,fld+' monthly sum')
for m in months:
 assert m['harbor_heat_MWh']>=0;close(m['delivered_heat_MWh']/.95+m['buffer_loss_MWh'],sum(m[f] for f in ['waste_heat_MWh','wastewater_heat_MWh','boiler_heat_MWh','harbor_heat_MWh']),'monthly heat balance')
 for ref in m['annual_flow_refs']:assert ref in qty
for sc in L['scenarios'][:6]:
 ew=.9*sc['effluent_potential_MWh']/(sc['ww_COP']-1);hw=.9*sc['effluent_potential_MWh']+ew
 hh=production-sc['waste_return_MWh']-99-hw-sc['additional_boiler_heat_MWh'];eh=hh/sc['harbor_COP'];eb=100+sc['additional_boiler_heat_MWh']/.99
 e=(8910+ew+eh+eb+500+150+200+waterpower+wastepower+offsite)*1000/area
 close(sc['conservative_electricity_kWh_m2'],e,sc['name']);close(sc['conservative_total_kWh_m2'],e+sc['waste_return_MWh']*1000/area,sc['name']+' total');assert sc['passes_25_cap']==(e<=25)
assert L['scenarios'][0]['passes_25_cap'] and not L['scenarios'][1]['passes_25_cap'] and not L['scenarios'][2]['passes_25_cap']
assert 95+25*.2==100 and 95+25==120
assert 1725<=6250*.4 and (1725+2422.5)>6250*.4
# Saved source files can be absent in a standalone delivery; no silent changed-file acceptance.
verified=[];missing=[]
for path,sha in L['provenance']['input_sha256'].items():
 f=B.parent/path
 if f.exists():assert hashlib.sha256(f.read_bytes()).hexdigest()==sha,path;verified.append(path)
 else:missing.append(path)
print(json.dumps({'status':'PASS: local export, independent arithmetic and retained open-balance checks','models':len(M),'twins':len(T),'relationships':len(R),'populated_stocks':len(stock),'quantified_transfers':len(qty),'unresolved_records':len(L['unresolved']),'input_hashes_verified':len(verified),'missing_optional_sibling_inputs':missing,'nominal_conservative_electricity_kWh_m2':expected['all_allocated_electricity_kWh_m2'],'nominal_conservative_total_kWh_m2':expected['conservative_purchased_energy_kWh_m2'],'potable_Lpd':95,'landfill_reduction_fraction':.724,'wastewater_sensible_recovery_fraction':expected['wastewater_sensible_recovery_fraction'],'whole_site_water_residual_m3':992600,'whole_site_energy_residual_MWh':-harborsource,'combustion_known_mass_residual_tonne':3550,'official_DTDL_parser':'NOT RUN','Azure_import':'NOT PERFORMED','full_broad_target_compliance':'UNVERIFIED'},indent=2))
