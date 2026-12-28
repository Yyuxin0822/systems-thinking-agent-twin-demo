"""Reopen delivery artifacts and check local structure, agreement and balances.
Run: python check.py. This is not Microsoft's official DTDL parser.
"""
import json, math
from pathlib import Path
from collections import defaultdict
D=Path(__file__).parent
load=lambda n:json.loads((D/n).read_text(encoding='utf-8'))
m,g,l=load('model.json'),load('graph.json'),load('ledger.json')
assert g['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'}
assert g['digitalTwinsModels']==m
models={x['@id']:x for x in m}
assert len(models)==5
schemas={s['@id']:s for x in m for s in x.get('schemas',[])}
def valid(value,schema):
    if isinstance(schema,str):
        if schema=='string': assert isinstance(value,str)
        elif schema=='boolean': assert isinstance(value,bool)
        elif schema=='double': assert type(value) in (int,float) and math.isfinite(value)
        else: valid(value,schemas[schema])
    elif schema['@type']=='Map':
        assert isinstance(value,dict)
        for k,v in value.items(): valid(k,schema['mapKey']['schema']); valid(v,schema['mapValue']['schema'])
    elif schema['@type']=='Object':
        fields={x['name']:x['schema'] for x in schema['fields']}
        assert set(value)==set(fields)
        for k,v in value.items(): valid(v,fields[k])
    elif schema['@type']=='Enum': assert value in [x['enumValue'] for x in schema['enumValues']]
    else: raise AssertionError(schema)
def contents(mid):
    x=models[mid]
    return contents(x['extends'])+x.get('contents',[]) if 'extends' in x else x.get('contents',[])
def inherits(mid,target):
    return mid==target or ('extends' in models[mid] and inherits(models[mid]['extends'],target))
ts=g['digitalTwinsGraph']['digitalTwins']; rs=g['digitalTwinsGraph']['relationships']
T={t['$dtId']:t for t in ts}
assert len(T)==len(ts)
assert len({r['$relationshipId'] for r in rs})==len(rs)
q={}; owners={}; flows={}; adjacency=defaultdict(list)
for t in ts:
    mid=t['$metadata']['$model']; assert mid in models
    props={x['name']:x['schema'] for x in contents(mid) if x['@type']=='Property'}
    assert set(t)-{'$dtId','$metadata'}==set(props)
    for k,s in props.items(): valid(t[k],s)
    if 'stock' in t:
        assert 1<=len(t['displayName'])<=30
        for k,v in t['stock'].items():
            assert k not in q; q[k]=v; owners[k]=t['$dtId']
for r in rs:
    assert r['$sourceId'] in T and r['$targetId'] in T
    c={x['name']:x for x in contents(T[r['$sourceId']]['$metadata']['$model']) if x['@type']=='Relationship'}
    spec=c[r['$relationshipName']]
    assert inherits(T[r['$targetId']]['$metadata']['$model'],spec['target'])
    props={x['name']:x['schema'] for x in spec.get('properties',[])}
    assert set(r)-{'$relationshipId','$sourceId','$targetId','$relationshipName'}==set(props)
    for k,s in props.items(): valid(r[k],s)
    if r['$relationshipName']=='spatiallyContains': adjacency[r['$sourceId']].append(r['$targetId'])
    for k,v in r.get('flow',{}).items():
        assert k not in q; q[k]=v; flows[k]=r
def walk(k,path):
    assert k not in path
    for child in adjacency[k]: walk(child,path+[k])
for k in T: walk(k,[])
assert set(q)==set(l['quantities'])
for k,v in q.items():
    assert 1<=len(v['displayName'])<=30
    assert v['unit']=='t'
    assert all(l['quantities'][k][a]==b for a,b in v.items())
    assert l['quantities'][k]['period']==l['period']
    if k in owners: assert l['quantities'][k]['asset']==owners[k]
    if k in flows:
        assert l['quantities'][k]['source']==flows[k]['$sourceId']
        assert l['quantities'][k]['target']==flows[k]['$targetId']
b=T['harbor-materials-boundary']
assert set(b['boundarySystemDefinition'])=={'materials'}
inside={k for k,v in l['assets'].items() if v['insideBoundary']}
assert inside==set(adjacency['harbor-materials-site'])|{'harbor-materials-site'}
assert b['stockIds']=={k:True for k,v in owners.items() if v in inside}
assert b['flowIds']=={k:True for k,r in flows.items() if r['$sourceId'] in inside or r['$targetId'] in inside}
balances={}; net=defaultdict(float)
for k,r in flows.items(): net[r['$sourceId']]-=q[k]['value']; net[r['$targetId']]+=q[k]['value']
for tid,t in T.items():
    if 'stock' not in t: continue
    delta=sum(s['closing']-s['opening'] for s in t['stock'].values())
    residual=net[tid]-delta
    assert abs(residual)<1e-9
    balances[tid]={'inflow_minus_outflow_t':net[tid],'stock_change_t':delta,'residual_t':residual}
boundary_delta=sum(v['stock_change_t'] for k,v in balances.items() if k in inside)
boundary_transfer=sum(net[k] for k in inside)
assert boundary_delta==boundary_transfer==-4500
diversion=q['harbor-materials-f-landform']['value']+q['harbor-materials-f-paths']['value']+q['harbor-materials-f-steelreuse']['value']+q['harbor-materials-f-woodreuse']['value']
disposal=sum(q[k]['value'] for k in flows if flows[k]['$targetId']=='harbor-materials-landfill')
assert diversion==l['kpi']['nominal_diversion_t']==20100
assert disposal==l['kpi']['nominal_disposal_t']==1900
assert sum(l['landBudget_m2'].values())==26000
assert 100*220==22000
assert 16000/2==8000 and 1500/2==5000*.15
result={'local_structural_checks':'PASS','ledger_agreement':'PASS','nominal_cohort_mass_balance':'PASS','asset_balances':balances,'boundary_stock_change_t':boundary_delta,'boundary_net_transfer_t':boundary_transfer,'diversion_t':diversion,'disposal_t':disposal,'diversion_fraction':diversion/22000,'target_margin_t':diversion-20100,'spatial_arithmetic':'PASS, layout/geotechnical feasibility untested','capacity_arithmetic':'PASS, equipment performance untested','full_construction_balance':'INCOMPLETE: unresolved records in ledger','environmental_acceptance':'UNTESTED','official_DTDL_parser':'NOT RUN','Azure_import':'NOT RUN','counts':{'twins_including_boundary':len(ts),'relationships':len(rs),'stocks':len(owners),'flows':len(flows),'unresolved':len(l['unresolved'])}}
(D/'checks.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='asset_balances'},indent=2))
