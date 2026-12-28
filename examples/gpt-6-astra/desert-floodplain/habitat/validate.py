"""Local structural, ledger and numerical checks. Not an official DTDL parser."""
import json, math
from pathlib import Path
R=Path(__file__).resolve().parent
def load(n):return json.loads((R/n).read_text(encoding='utf-8'))
g=load('graph.json');m=load('model.json');l=load('ledger.json');c=load('calculations.json')
T=g['digitalTwinsGraph']['digitalTwins'];E=g['digitalTwinsGraph']['relationships']; D={t['$dtId']:t for t in T}; M={x['@id']:x for x in m};checks=[]
def check(ok,label):
    assert ok,label
    checks.append(label)
def finite(x):
    if isinstance(x,float):assert math.isfinite(x)
    if isinstance(x,dict):
        for v in x.values():finite(v)
    if isinstance(x,list):
        for v in x:finite(v)
for obj in (g,m,l,c):finite(obj)
check(True,'JSON parse and finite numbers')
check(g['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'} and g['digitalTwinsModels']==m,'Explorer envelope and embedded model agreement')
check(len(D)==len(T),'Unique twin identifiers')
check(len(set(e['$relationshipId'] for e in E))==len(E),'Globally unique relationship identifiers')
schemas={s['@id']:s for model in m for s in model.get('schemas',[])}
def value(v,s):
    if isinstance(s,str):
        if s in schemas:return value(v,schemas[s])
        return {'string':lambda:isinstance(v,str),'boolean':lambda:type(v)==bool,'double':lambda:type(v) in (int,float)}[s]()
    if s['@type']=='Object':return set(v)=={x['name'] for x in s['fields']} and all(value(v[x['name']],x['schema']) for x in s['fields'])
    if s['@type']=='Map':return isinstance(v,dict) and all(isinstance(k,str) and value(a,s['mapValue']['schema']) for k,a in v.items())
    if s['@type']=='Enum':return v in [x['enumValue'] for x in s['enumValues']]
    raise AssertionError(s)
def contents(mid):
    a=M[mid];return (contents(a['extends']) if 'extends' in a else [])+a.get('contents',[])
for t in T:
    check(t['$metadata']['$model'] in M,'Exact model reference: '+t['$dtId'])
    p={x['name']:x for x in contents(t['$metadata']['$model']) if x['@type']=='Property'}
    check(set(t)-{'$dtId','$metadata'}==set(p) and all(value(t[k],p[k]['schema']) for k in p),'Declared inherited properties and types: '+t['$dtId'])
for e in E:
    check(e['$sourceId'] in D and e['$targetId'] in D,'Relationship endpoints: '+e['$relationshipId'])
    choices={x['name']:x for x in contents(D[e['$sourceId']]['$metadata']['$model']) if x['@type']=='Relationship'}
    spec=choices[e['$relationshipName']];p={x['name']:x for x in spec.get('properties',[])}
    check(set(e)-{'$relationshipId','$sourceId','$targetId','$relationshipName'}==set(p) and all(value(e[k],p[k]['schema']) for k in p),'Relationship declared properties: '+e['$relationshipId'])
    target=D[e['$targetId']]['$metadata']['$model']
    check(target==spec['target'] or M[target].get('extends')==spec['target'],'Relationship target type: '+e['$relationshipId'])
def labels(x):
    if isinstance(x,dict):
        if 'displayName' in x:assert 1<=len(x['displayName'])<=30
        for y in x.values():labels(y)
    elif isinstance(x,list):
        for y in x:labels(y)
labels(T);labels(E);check(True,'All asset and quantity labels 1-30 characters')
b=next(t for t in T if t['$metadata']['$model'].endswith('SpatiotemporalBoundary;2'))
check(len(b['boundarySystemDefinition'])==1 and 'habitat' in b['boundarySystemDefinition'],'Single requested habitat system; supporting units in ledger')
children={t['$dtId']:[] for t in T}
for e in E:
    if e['$relationshipName']=='spatiallyContains':children[e['$sourceId']].append(e['$targetId'])
def visit(n,trail):
    assert n not in trail
    for k in children[n]:visit(k,trail+[n])
for n in children:visit(n,[])
check(True,'Containment is acyclic')
site='b09-floodplain-site';inside={site,*children[site]}; allstocks={};allflows={};balances={}
def add(asset,sys,v):balances[(asset,sys)]=balances.get((asset,sys),0)+v
for t in T:
    for k,s in t.get('stock',{}).items():
        check(k not in allstocks,'Unique stock: '+k);allstocks[k]=s
        rec=l['records'][k];check(all(rec[a]==s[a] for a in s),'Stock ledger agreement: '+k)
        definitions={**b['boundarySystemDefinition'],**l['systemUnits']}
        check(s['unit']==definitions[rec['system']]['stockUnit'],'Stock dimensions: '+k)
        if t['$dtId'] in inside:add(t['$dtId'],rec['system'],-(s['closing']-s['opening']))
for e in E:
    kind=e['$relationshipName']
    if kind=='flowsTo':
        for k,f in e['flow'].items():
            check(k not in allflows and k not in allstocks,'Unique flow: '+k);allflows[k]=(e,f)
            check(all(l['records'][k][a]==f[a] for a in f),'Flow ledger agreement: '+k)
            check(f['unit']==definitions[e['system']]['flowUnit'],'Flow dimensions: '+k)
            if e['$sourceId'] in inside:add(e['$sourceId'],e['system'],-f['value'])
            if e['$targetId'] in inside:add(e['$targetId'],e['system'],f['value'])
    if kind=='boundaryExchange':
        check(e['$sourceId']==b['$dtId'] and e['$targetId'] in inside and e['value']>=0,'Boundary exchange references and sign: '+e['$relationshipId'])
        rec=l['records'][e['$relationshipId']];check(all(rec[k]==e[k] for k in ('direction','system','quantityName','displayName','value','unit')),'Exchange ledger agreement: '+e['$relationshipId'])
        check(e['unit']==definitions[e['system']]['flowUnit'],'Exchange dimensions: '+e['$relationshipId'])
        add(e['$targetId'],e['system'],e['value']*(1 if e['direction']=='inflow' else -1))
check(set(b['stockIds'])==set(allstocks) and all(b['stockIds'].values()),'Boundary stock selection')
check(set(b['flowIds'])=={k for k,(e,f) in allflows.items() if e['$sourceId'] in inside or e['$targetId'] in inside} and all(b['flowIds'].values()),'Boundary flow selection')
check(all(abs(v)<1e-6 for v in balances.values()),'Every modeled onsite asset/system balance closes')
check(abs(c['gross_irrigation_m3']+c['rainfall_m3']-c['network_leakage_m3']-c['et_m3']-c['drainage_m3'])<1e-6,'Whole site water balance')
check(abs(.5*c['gross_irrigation_m3']-.5*c['network_leakage_m3']-2*c['drainage_m3']-c['salt_stock_change_kg'])<1e-6,'Whole site salt balance')
check(sum(z['ha'] for z in c['zones'])+c['corridor_and_infrastructure_ha']==142,'142 ha nonoverlapping allocation')
check(c['surviving_original_plants']==sum(z['survivors'] for z in c['zones']) and c['deaths']+c['surviving_original_plants']==130000,'Cohort and survival calculation agreement')
check(c['survival_percent']<90 and c['shortfall_plants']==600,'Honest failed KPI preserved')
check(c['peak_gross_irrigation_m3_day']<=l['capacities']['tank_and_network']['pump_capacity_m3_day'],'Conceptual pump daily capacity exceeds assumed seasonal peak')
report={'status':'LOCAL CHECKS PASS; DESIGN KPI FAILS; FIELD PERFORMANCE UNVALIDATED','check_count':len(checks),'checks':checks,'asset_system_residuals':[{'asset':k[0],'system':k[1],'residual':v} for k,v in balances.items()],'twins':len(T),'relationships':len(E),'stocks':len(allstocks),'flows':len(allflows),'boundary_exchanges':sum(e['$relationshipName']=='boundaryExchange' for e in E),'not_performed':['Official DTDL parser','Azure import','Hydraulic/flood model','Soil transport model','Field survival calibration','Cost feasibility','Ecological impact assessment']}
(R/'checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(report['status']);print('Checks:',len(checks))
