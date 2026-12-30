#!/usr/bin/env python3
"""Recompute the harbor energy design and locally check its DTDL/Explorer export.

Run: python calculations.py [directory-containing-model-graph-ledger]
Uses only the Python standard library. It reads but never rewrites deliverables.
A pass establishes internal arithmetic/structure, not empirical feasibility,
official DTDL-parser acceptance, certification, or a successful Azure import.
All annual flow units are totals per one 365-day year; stock units are levels.
"""
from pathlib import Path
from collections import defaultdict
import json, math, sys

BASE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
M = json.loads((BASE / 'model.json').read_text())
G = json.loads((BASE / 'graph.json').read_text())
L = json.loads((BASE / 'ledger.json').read_text())
P = 'nehe-'
def close(a, b, label, tol=1e-7):
    assert math.isfinite(a) and math.isfinite(b), label
    assert abs(a-b) <= tol * max(1., abs(b)), (label, a, b)
def finite_walk(x):
    if isinstance(x, float): assert math.isfinite(x)
    elif isinstance(x, dict):
        for v in x.values(): finite_walk(v)
    elif isinstance(x, list):
        for v in x: finite_walk(v)
for x in (M,G,L): finite_walk(x)
assert G['digitalTwinsFileInfo'] == {'fileVersion':'1.0.0'}
assert G['digitalTwinsModels'] == M
interfaces={x['@id']:x for x in M}
expected_ids={f'dtmi:com:example:{n};2' for n in ['Twin','InputTwin','ProcessTwin','OutputTwin','SpatiotemporalBoundary']}
assert set(interfaces)==expected_ids
assert all(x['@context']=='dtmi:dtdl:context;2' for x in M)
schemas={s['@id']:s for x in M for s in x.get('schemas',[])}

def content(model):
    obj=interfaces[model]; result={}
    parent=obj.get('extends',[])
    if isinstance(parent,str): parent=[parent]
    for p in parent: result.update(content(p))
    result.update({x['name']:x for x in obj.get('contents',[])})
    return result

def conforms(value, schema):
    if isinstance(schema,str):
        if schema=='string': assert isinstance(value,str)
        elif schema=='double': assert isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value)
        elif schema=='boolean': assert isinstance(value,bool)
        else: conforms(value, schemas[schema])
        return
    kind=schema['@type']
    if kind=='Map':
        assert isinstance(value,dict)
        for k,v in value.items(): conforms(k,schema['mapKey']['schema']); conforms(v,schema['mapValue']['schema'])
    elif kind=='Object':
        fields={f['name']:f['schema'] for f in schema['fields']}
        assert set(value)==set(fields)
        for k,v in value.items(): conforms(v,fields[k])
    elif kind=='Enum': assert value in {e['enumValue'] for e in schema['enumValues']}
    else: raise AssertionError(kind)

def label(s): assert isinstance(s,str) and 1<=len(s)<=30, s
T=G['digitalTwinsGraph']['digitalTwins']; R=G['digitalTwinsGraph']['relationships']
assert len({t['$dtId'] for t in T})==len(T)
assert len({r['$relationshipId'] for r in R})==len(R)
byid={t['$dtId']:t for t in T}; stocks={}; flows={}; exchanges={}
for t in T:
    assert t['$dtId'].startswith(P)
    c=content(t['$metadata']['$model'])
    props={n:v for n,v in c.items() if v['@type']=='Property'}
    assert set(t)=={'$dtId','$metadata'}|set(props), (t['$dtId'],set(t))
    for n,v in props.items(): conforms(t[n],v['schema'])
    if 'displayName' in t: label(t['displayName'])
    for sid,s in t.get('stock',{}).items():
        assert sid not in stocks; stocks[sid]=(t['$dtId'],s); label(s['displayName'])
        ls=L['stocks'][sid]
        assert ls['asset_id']==t['$dtId']
        for k in ['quantityName','displayName','unit']: assert ls[k]==s[k]
        for k in ['opening','closing']: close(ls[k],s[k],sid+k)
        assert ls['period']==L['period']['label']
        assert ls['opening_time'] and ls['closing_time']

children=defaultdict(list)
for r in R:
    a,b=r['$sourceId'],r['$targetId']; assert a in byid and b in byid
    c=content(byid[a]['$metadata']['$model']); spec=c[r['$relationshipName']]
    assert spec['@type']=='Relationship'
    dest=byid[b]['$metadata']['$model']
    assert dest==spec['target'] or (spec['target']=='dtmi:com:example:Twin;2' and dest in {f'dtmi:com:example:{k}Twin;2' for k in ['Input','Process','Output']})
    props={x['name']:x for x in spec.get('properties',[])}
    assert set(r)=={'$relationshipId','$sourceId','$targetId','$relationshipName'}|set(props)
    for k,v in props.items(): conforms(r[k],v['schema'])
    if r['$relationshipName']=='spatiallyContains': children[a].append(b)
    if r['$relationshipName']=='flowsTo':
        for fid,f in r['flow'].items():
            assert fid not in flows; flows[fid]=(r,f); label(f['displayName']); assert f['value']>=0
            q=L['quantities'][fid]
            assert q['source_asset']==a and q['target_asset']==b and q['relationship_id']==r['$relationshipId']
            assert q['system']==r['system']
            for k in ['quantityName','displayName','unit']: assert q[k]==f[k]
            close(q['value'],f['value'],fid)
            assert q['period']==L['period']['label'] and q['duration_days']==365
    if r['$relationshipName']=='boundaryExchange':
        eid=r['$relationshipId']; exchanges[eid]=r; label(r['displayName']); assert r['value']>=0
        q=L['quantities'][eid]
        assert q['asset_id']==b and a==P+'boundary'
        assert L['assets'][b]['location']=='on-site'
        for k in ['system','quantityName','displayName','unit','direction']: assert q[k]==r[k]
        close(q['value'],r['value'],eid)
        assert q['period']==L['period']['label'] and q['duration_days']==365

assert not (set(stocks)&set(flows))
assert set(stocks)==set(L['stocks'])
assert set(flows)|set(exchanges)==set(L['quantities'])
def visit(a,path):
    assert a not in path, 'containment cycle'
    for b in children[a]: visit(b,path+[a])
visit(P+'site',[])
def descendants(a):
    out={a}
    for b in children[a]: out|=descendants(b)
    return out
inside=descendants(P+'site')
assert inside=={a for a,v in L['assets'].items() if v['location']=='on-site'}
bd=byid[P+'boundary']; assert bd['isEnvironment'] is True
assert bd['stockIds']=={s:True for s,(a,v) in stocks.items() if a in inside}
assert bd['flowIds']=={f:True for f,(r,v) in flows.items() if r['$sourceId'] in inside or r['$targetId'] in inside}
assert bd['boundarySystemDefinition']=={'energy':{'flowUnit':'MWh/year','stockUnit':'MWh','flowToStockFactor':1.}}
assert sum(r['$relationshipName']=='boundedBy' for r in R)==1
for fid,(r,f) in flows.items(): assert f['unit']==L['systemUnits'][r['system']]['flowUnit']
for eid,r in exchanges.items(): assert r['unit']==L['systemUnits'][r['system']]['flowUnit']
for sid,(a,s) in stocks.items(): assert s['unit']==L['systemUnits'][byid[a]['system']]['stockUnit']
for q in L['unresolved']:
    assert all(k in q for k in ['id','asset','direction','system','quantity','unit','reason','affected_check'])
    assert q['asset'] in byid and q['id'] not in L['quantities']

def F(k): return flows[P+k][1]['value']
def X(k): return exchanges[P+k]['value']
# Physical design assumptions are explicit, not estimated from prior cases.
apartments=11000; residents=25000; area=apartments*90.
space=area*25/1000; dhw=area*25/1000; useful=space+dhw
water=residents*0.150*365
ww_potential=water*1.163*(15-7)/1000  # m3 * kWh/(m3 K) * K / 1000 -> MWh
ww_source=0.90*ww_potential
ww_e=ww_source/(4-1); ww_heat=ww_source+ww_e
waste_mass=5000.; waste_potential=waste_mass*2.; waste_heat=.90*waste_potential
plant=useful/.95+50
harbor_heat=plant-waste_heat-ww_heat-99
harbor_e=harbor_heat/3.5; harbor_source=harbor_heat-harbor_e
sea=harbor_source*1000/(1.163*3)
expected={
'f-heat-homes':useful,'f-ww-thermal':ww_potential,'f-ww-source':ww_source,
'f-ww-residual':ww_potential-ww_source-50,'f-ww-heat':ww_heat,
'f-harbor-source':harbor_source,'f-harbor-heat':harbor_heat,
'f-boiler-heat':99.,'f-store-charge':5000.,'f-store-discharge':4950.,
'f-waste-export':waste_potential,'f-waste-heat':waste_heat,'f-waste-loss':waste_potential+150-waste_heat,
'f-elec-services':area*9/1000,'f-elec-ww':ww_e,'f-elec-harbor':harbor_e,'f-elec-boiler':100.,
'f-elec-network':500.,'f-elec-ww-aux':150.,'f-elec-intake':200.,'f-elec-refuse':50.,'f-elec-waste-hub':150.,
'f-water-supply':water,'f-water-waste':water,'f-water-treatment':water,'f-waste-mass':waste_mass}
assert set(P+k for k in expected)==set(flows)
for k,v in expected.items(): close(F(k),v,k)
expected_x={'x-waste-energy':waste_potential,'x-waste-mass':waste_mass,'x-harbor-heat':harbor_source,
'x-seawater-in':sea,'x-seawater-out':sea,'x-building-dissipation':useful+area*9/1000-ww_potential,
'x-network-loss':useful/.95-useful,'x-buffer-loss':50.,'x-boiler-loss':1.,'x-ww-tank-loss':50.,
'x-aux-network':500.,'x-aux-wastewater-station':150.,'x-aux-harbor-intake':200.,'x-aux-refuse-stations':50.}
assert set(P+k for k in expected_x)==set(exchanges)
for k,v in expected_x.items(): close(X(k),v,k)
grid=sum(f['value'] for r,f in flows.values() if r['$sourceId']==P+'grid' and r['$targetId'] in inside)
delivery=useful/plant
results={'heated_area_m2':area,'useful_heat_MWh':useful,'plant_heat_MWh':plant,'grid_onsite_MWh':grid,
'purchased_energy_MWh':grid+waste_heat,'purchased_energy_kWh_per_m2':(grid+waste_heat)*1000/area,
'electricity_kWh_per_m2':grid*1000/area,'conservative_electricity_kWh_per_m2':(grid+150)*1000/area,
'conservative_total_kWh_per_m2':(grid+150+waste_heat)*1000/area,
'delivered_fraction_of_source_heat':delivery,'waste_recovery_fraction':waste_heat*delivery/waste_potential,
'wastewater_recovery_fraction':ww_source*delivery/ww_potential,
'combined_recovery_fraction':(waste_heat+ww_source)*delivery/(waste_potential+ww_potential),
'peak_plant_MW':(area*35/1e6+6)/.95,
'storage_capacity_MWh':2870*1.163*30/1000,'harbor_annual_intake_m3':sea,
'ww_effective_outlet_degC':7+(ww_potential-ww_source-50)/(water*1.163/1000),
'max_extra_boiler_heat_before_conservative_25_limit_MWh':(area*.025-grid-150)/(1/.99-1/3.5)}
for k,v in results.items(): close(L['calculations'][k],v,k)
assert results['purchased_energy_kWh_per_m2']<80
assert results['conservative_electricity_kWh_per_m2']<25
assert results['waste_recovery_fraction']>.8 and results['wastewater_recovery_fraction']>.8
assert results['peak_plant_MW']<45
close(sum(v for k,v in L['source_attribution'].items() if k.endswith('_MWh')),useful,'source attribution')
# All modeled on-site flow systems close; open off-site interfaces remain explicit.
asset_sum=defaultdict(lambda:[0.,0.])
boundary_sum=defaultdict(lambda:[0.,0.])
for r,f in flows.values():
    s=r['system']; v=f['value']; a=r['$sourceId']; b=r['$targetId']
    asset_sum[(a,s)][1]+=v; asset_sum[(b,s)][0]+=v
    if a not in inside and b in inside: boundary_sum[s][0]+=v
    if a in inside and b not in inside: boundary_sum[s][1]+=v
for r in exchanges.values():
    i=0 if r['direction']=='inflow' else 1; s=r['system']; v=r['value']
    asset_sum[(r['$targetId'],s)][i]+=v; boundary_sum[s][i]+=v
for sid,(a,s) in stocks.items(): asset_sum[(a,byid[a]['system'])]
for (a,s),(inc,out) in asset_sum.items():
    delta=sum(v['closing']-v['opening'] for aid,v in stocks.values() if aid==a and byid[aid]['system']==s)
    old=L['asset_balances'][a+'|'+s]
    for k,v in [('input',inc),('output',out),('stock_change',delta),('residual',inc-out-delta)]:close(old[k],v,a+s+k)
    if a in inside: close(inc-out,delta,a+s+' annual asset balance')
    if a==P+'waste-hub' and s=='energy': close(inc,out,'external waste hub energy balance')
for s,(inc,out) in boundary_sum.items():
    delta=sum(v['closing']-v['opening'] for a,v in stocks.values() if a in inside and byid[a]['system']==s)
    close(inc-out,delta,'boundary '+s)
    for k,v in [('input',inc),('output',out),('stock_change',delta),('residual',inc-out-delta)]:close(L['boundary_balances'][s][k],v,s+k)
# Monthly model: all recovery is used, installed thermal ratings not exceeded on monthly averages.
monthly=L['monthly_dispatch']['records']; assert len(monthly)==12
for m in monthly:
    h=m['delivered_heat_MWh']; q=m['waste_heat_MWh']+m['wastewater_heat_MWh']+m['harbor_heat_MWh']+m['boiler_heat_MWh']
    close(q,h/.95+m['buffer_loss_MWh'],m['month']+' heat')
    assert m['harbor_heat_MWh']>=0
    assert m['wastewater_heat_MWh']/(24*m['days'])<=2.4
    assert m['harbor_heat_MWh']/(24*m['days'])<=36
    for ref in m['flow_refs'].values(): assert ref in L['quantities']
for k,ref in monthly[0]['flow_refs'].items(): close(sum(m[k] for m in monthly),L['quantities'][ref]['value'],'monthly '+k)
# Scenarios recompute both compressor electricity and heat output, preventing double counting.
for name,s in L['sensitivity_scenarios'].items():
    ew=ww_source/(s['ww_COP']-1); qw=ww_source+ew
    qh=plant-waste_heat-qw-99-s['shift_to_boiler_MWh_heat']
    service_rate=10 if name=='earlier_services_10' else 9
    e=area*service_rate/1000+ew+qh/s['harbor_COP']+100+s['shift_to_boiler_MWh_heat']/.99+900
    close(e,s['onsite_electricity_MWh'],name)
    close((e+150)*1000/area,s['including_offsite_aux_kWh_per_m2'],name+' conservative')
    assert s['passes_25_limit']==((e+150)*1000/area<=25)
assert L['sensitivity_scenarios']['both_COP_3']['passes_25_limit']
assert not L['sensitivity_scenarios']['cold_COP_3_and_2_5']['passes_25_limit']
assert not L['sensitivity_scenarios']['extra_boiler_4500_MWh']['passes_25_limit']
# Earlier candidate: worse services at both COP 3 would exceed the limit.
earlier_cold=L['sensitivity_scenarios']['both_COP_3']['onsite_electricity_MWh']+area/1000
assert (earlier_cold+150)*1000/area>25
assert .85*delivery>.8
print(json.dumps({'status':'PASS - local structure and reference-year arithmetic only',
'counts':{'models':len(M),'twins':len(T),'relationships':len(R),'stocks':len(stocks),'flows':len(flows),'boundary_exchanges':len(exchanges),'unresolved_records':len(L['unresolved'])},
'results':results,'boundary_balances':L['boundary_balances'],
'known_misses':{'cold_COP_case_kWh_m2':L['sensitivity_scenarios']['cold_COP_3_and_2_5']['including_offsite_aux_kWh_per_m2'],
'extra_4500_MWh_boiler_case_kWh_m2':L['sensitivity_scenarios']['extra_boiler_4500_MWh']['including_offsite_aux_kWh_per_m2'],
'exhaust_air_20_limit':False,'complete_wastewater_chemical_energy_scope':'unresolved',
'green_label_evidence':'unresolved','official_DTDL_parser':'not run','Azure_import':'not performed'}},indent=2))
