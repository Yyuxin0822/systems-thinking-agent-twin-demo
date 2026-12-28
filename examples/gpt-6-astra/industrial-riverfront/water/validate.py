"""Local structural and balance checks; not an official DTDL validator."""
import json, math
from pathlib import Path
R=Path(__file__).resolve().parent
def read(n): return json.loads((R/n).read_text(encoding='utf-8'))
g=read('graph.json'); m=read('model.json'); l=read('ledger.json'); c=read('calculations.json')
checks=[]
def check(name,condition):
    assert condition,name
    checks.append(name)
def finite(x):
    if isinstance(x,float): assert math.isfinite(x)
    elif isinstance(x,dict):
        for v in x.values(): finite(v)
    elif isinstance(x,list):
        for v in x: finite(v)
for v in [g,m,l,c]: finite(v)
check('Finite JSON values',True)
check('Explorer envelope and embedded models',g['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'} and g['digitalTwinsModels']==m)
T=g['digitalTwinsGraph']['digitalTwins']; E=g['digitalTwinsGraph']['relationships']; ts={t['$dtId']:t for t in T}
check('Unique twins and relationships',len(ts)==len(T) and len({e['$relationshipId'] for e in E})==len(E))
ids={x['@id'] for x in m}; boundary=ts['irw-boundary']; q={}; edges={}
check('Exact models and DTDL contexts',all(t['$metadata']['$model'] in ids for t in T) and all(x['@context']=='dtmi:dtdl:context;2' for x in m))
for t in T:
    if t is boundary:
        check('Boundary declared properties',set(t)=={'$dtId','$metadata','spaceExtent','period','isEnvironment','stockIds','flowIds','boundarySystemDefinition'})
        check('Boundary primitive types',isinstance(t['spaceExtent'],str) and isinstance(t['period'],str) and t['isEnvironment'] is True)
        continue
    check(t['$dtId']+' declared inherited properties',set(t)=={'$dtId','$metadata','name','displayName','system','stock'})
    check(t['$dtId']+' string properties',all(isinstance(t[k],str) for k in ['name','displayName','system']))
    check(t['$dtId']+' label',1<=len(t['displayName'])<=30)
    for i,s in t['stock'].items():
        check(i+' stock structure',set(s)=={'quantityName','displayName','opening','closing','unit'} and all(isinstance(s[k],str) for k in ['quantityName','displayName','unit']) and all(isinstance(s[k],(int,float)) for k in ['opening','closing']))
        check(i+' label and unique',1<=len(s['displayName'])<=30 and i not in q)
        q[i]=s; check(i+' ledger agreement',all(l['records'][i][k]==v for k,v in s.items()))
for e in E:
    typ=e['$relationshipName']; base={'$relationshipId','$sourceId','$targetId','$relationshipName'}
    check(e['$relationshipId']+' endpoints',e['$sourceId'] in ts and e['$targetId'] in ts)
    check(e['$relationshipId']+' relationship name',typ in ['flowsTo','spatiallyContains','boundedBy','boundaryExchange'])
    if typ=='flowsTo':
        check(e['$relationshipId']+' flow properties',set(e)==base|{'name','system','flow'} and isinstance(e['name'],str) and isinstance(e['system'],str) and e['$sourceId']!='irw-boundary' and e['$targetId']!='irw-boundary')
        for i,f in e['flow'].items():
            check(i+' flow structure',set(f)=={'quantityName','displayName','value','unit'} and isinstance(f['value'],(int,float)) and f['value']>=0 and all(isinstance(f[k],str) for k in ['quantityName','displayName','unit']))
            check(i+' label and unique',i not in q and 1<=len(f['displayName'])<=30)
            q[i]=f; check(i+' ledger agreement',all(l['records'][i][k]==v for k,v in f.items()))
    elif typ=='boundaryExchange':
        check(e['$relationshipId']+' exchange properties',set(e)==base|{'direction','system','quantityName','displayName','value','unit'} and e['$sourceId']=='irw-boundary' and e['$targetId']!='irw-boundary' and e['direction'] in ['inflow','outflow'] and e['value']>=0)
        check(e['$relationshipId']+' label',1<=len(e['displayName'])<=30)
        check(e['$relationshipId']+' ledger agreement',all(l['records'][e['$relationshipId']][k]==v for k,v in e.items() if not k.startswith('$')))
    else:
        check(e['$relationshipId']+' plain relationship',set(e)==base)
        if typ=='spatiallyContains':
            check(e['$relationshipId']+' containment targets',e['$sourceId']!='irw-boundary' and e['$targetId']!='irw-boundary')
            edges.setdefault(e['$sourceId'],[]).append(e['$targetId'])
        else: check(e['$relationshipId']+' boundary target',e['$targetId']=='irw-boundary')
def walk(x,path):
    assert x not in path,'Containment cycle'
    for y in edges.get(x,[]): walk(y,path+[x])
for t in ts: walk(t,[])
check('Containment acyclic',True)
check('One requested system definition',boundary['boundarySystemDefinition']=={'water':{'flowUnit':'m3/day','stockUnit':'m3','flowToStockFactor':1}})
check('Exact boundary stock selection',boundary['stockIds']=={i:True for i,r in l['records'].items() if r['kind']=='stock' and l['assets'][r['asset']]['onSite']})
check('Exact boundary flow selection',boundary['flowIds']=={i:True for i,r in l['records'].items() if r['kind']=='flow' and (l['assets'][r['source']]['onSite'] or l['assets'][r['target']]['onSite'])})
check('All quantities have period',all(r['period']==l['period'] for r in l['records'].values()))
units={**boundary['boundarySystemDefinition'],**l['systemUnits']}
for i,r in l['records'].items():
    check(i+' declared dimensions',r['system'] in units and r['unit']==units[r['system']]['stockUnit' if r['kind']=='stock' else 'flowUnit'])
balances=[]
def residual(scope,system):
    v=0.
    for r in l['records'].values():
        if r['system']!=system: continue
        if r['kind']=='flow': v+=r['value']*((r['target'] in scope)-(r['source'] in scope))
        elif r['kind']=='exchange' and r['asset'] in scope: v+=r['value']*(1 if r['direction']=='inflow' else -1)
        elif r['kind']=='stock' and r['asset'] in scope: v-=r['closing']-r['opening']
    v-=sum(r['sink'] for r in l['reactionRecords'] if r['asset'] in scope and r['system']==system)
    return v
onsite={i for i,a in l['assets'].items() if a['onSite']}
for scope,name in [(set([i]),i) for i in onsite]+[(onsite,'boundary')]:
    for system in ['water','cod','nitrogen','phosphorus','ammonia_n','oxygen']:
        v=residual(scope,system); check(name+' '+system+' balance',abs(v)<1e-9)
        balances.append({'scope':name,'system':system,'residual':v,'unit':units[system]['flowUnit'],'status':'pass_with_declared_reactions'})
    v=residual(scope,'electricity')+residual(scope,'heat')
    check(name+' coupled energy balance',abs(v)<1e-9)
    balances.append({'scope':name,'system':'electricity_to_heat','residual':v,'unit':'kWh/day','status':'pass_assumed_dissipation'})
check('Calculations match graph outfall',all(abs(sum(r['value'] for r in l['records'].values() if r['kind']=='flow' and r['source']=='irw-basin' and r['system']==s)-v)<1e-9 for s,v in c['loads_kg_day']['outfall'].items()))
check('TP failure preserved',c['performanceChecks']['TP']['value']>.1 and c['performanceChecks']['TP']['status']=='fail')
check('Site area',sum(c['area_m2'].values())==140000)
check('Declared unresolved items complete',all(set(['id','asset','direction','system','quantity','unit','reason']).issubset(u) for u in l['unresolved']))
report={'status':'local_checks_pass; design_TP_fail; full_compliance_unproven','checksPassed':len(checks),'checks':checks,'balances':balances,'excludedValidation':['Official DTDL parser','Azure import','Pilot or site sampling','Hydraulic dynamic model','Whole-site wet-weather hydrology','Complete elemental carbon, reagent and solids balances'],'performance':c['performanceChecks']}
(R/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'checksPassed':len(checks),'twins':len(T),'relationships':len(E),'records':len(l['records']),'TP_mgL':c['performanceChecks']['TP']['value'],'status':report['status']}))
