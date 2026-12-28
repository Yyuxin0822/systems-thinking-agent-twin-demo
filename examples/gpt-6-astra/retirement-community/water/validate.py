import json, math
from pathlib import Path
D=Path(__file__).resolve().parent
G=json.loads((D/'graph.json').read_text()); L=json.loads((D/'ledger.json').read_text()); C=json.loads((D/'calculations.json').read_text()); M=json.loads((D/'model.json').read_text())
checks=[]
def check(name,condition):
    assert condition,name
    checks.append({'check':name,'status':'pass'})
T=G['digitalTwinsGraph']['digitalTwins'];R=G['digitalTwinsGraph']['relationships']; byid={t['$dtId']:t for t in T}; models={m['@id']:m for m in M};schemas={s['@id']:s for m in M for s in m.get('schemas',[])}
def valid(value,schema):
    if isinstance(schema,str):
        if schema=='string':return isinstance(value,str)
        if schema=='double':return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value)
        if schema=='boolean':return isinstance(value,bool)
        return valid(value,schemas[schema])
    if schema['@type']=='Map':return isinstance(value,dict) and all(isinstance(k,str) and valid(v,schema['mapValue']['schema']) for k,v in value.items())
    if schema['@type']=='Object':return isinstance(value,dict) and set(value)=={f['name'] for f in schema['fields']} and all(valid(value[f['name']],f['schema']) for f in schema['fields'])
    if schema['@type']=='Enum':return value in [e['enumValue'] for e in schema['enumValues']]
    raise ValueError(schema)
def contents(mid):
    m=models[mid];return (contents(m['extends']) if 'extends' in m else [])+m.get('contents',[])
check('Explorer envelope and embedded agreed models',G['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'} and G['digitalTwinsModels']==M)
check('Unique twin and relationship IDs',len(byid)==len(T) and len({r['$relationshipId'] for r in R})==len(R))
for t in T:
    mid=t['$metadata']['$model'];check('Exact model reference '+t['$dtId'],mid in models)
    props={p['name']:p['schema'] for p in contents(mid) if p['@type']=='Property'}
    check('Declared properties and inherited types '+t['$dtId'],set(t)-{'$dtId','$metadata'}==set(props) and all(valid(t[k],s) for k,s in props.items()))
for r in R:
    check('Endpoints '+r['$relationshipId'],r['$sourceId'] in byid and r['$targetId'] in byid)
    defs={x['name']:x for x in contents(byid[r['$sourceId']]['$metadata']['$model']) if x['@type']=='Relationship'}
    name=r['$relationshipName']; check('Relationship declaration '+r['$relationshipId'],name in defs)
    d=defs[name];target=byid[r['$targetId']]['$metadata']['$model'];check('Relationship target type '+r['$relationshipId'],target==d['target'] or models[target].get('extends')==d['target'])
    props={p['name']:p['schema'] for p in d.get('properties',[])}
    check('Relationship properties '+r['$relationshipId'],set(r)-{'$relationshipId','$sourceId','$targetId','$relationshipName'}==set(props) and all(valid(r[k],s) for k,s in props.items()))
quant={}; stocks={}; flows={}
for t in T:
    for id,s in t.get('stock',{}).items():check('Unique stock '+id,id not in quant);quant[id]=s;stocks[id]=t['$dtId']
for r in R:
    for id,f in r.get('flow',{}).items():check('Unique flow '+id,id not in quant);quant[id]=f;flows[id]=r
    if r['$relationshipName']=='boundaryExchange':quant[r['$relationshipId']]={k:r[k] for k in ['value','unit','displayName']}
for id,q in quant.items():check('Ledger agreement '+id,id in L['quantities'] and all(L['quantities'][id][k]==v for k,v in q.items()))
def walk(x):
    if isinstance(x,dict):
        for k,v in x.items():
            if k=='displayName':assert isinstance(v,str) and 1<=len(v)<=30
            if isinstance(v,float):assert math.isfinite(v)
            walk(v)
    elif isinstance(x,list):
        for v in x:walk(v)
walk(G);check('Finite graph values and display labels',True)
b=byid['rcw_boundary'];check('One requested system',set(b['boundarySystemDefinition'])=={'water'})
check('Complete inside stock references',set(b['stockIds'])==set(stocks) and all(b['stockIds'].values()))
check('Complete flow references',set(b['flowIds'])==set(flows) and all(b['flowIds'].values()))
adj={}
for r in R:
    if r['$relationshipName']=='spatiallyContains':adj.setdefault(r['$sourceId'],[]).append(r['$targetId'])
def visit(node,path):
    assert node not in path
    for child in adj.get(node,[]):visit(child,path+[node])
for node in adj:visit(node,[])
check('No containment cycles; offsite assets excluded',not {'rcw_neighbor','rcw_channel'} & set(adj.get('rcw_site',[])))
maxres=0.
for s in C['results']:
    sid=s['id'];check('Calculation ledger agreement '+sid,s in L['scenarios'])
    for asset in ['rcw_catchment','rcw_inlet','rcw_basin']:
        inflow=outflow=delta=0.
        for id,r in flows.items():
            if L['quantities'][id]['scenario']!=sid:continue
            value=r['flow'][id]['value'];inflow+=value if r['$targetId']==asset else 0.;outflow+=value if r['$sourceId']==asset else 0.
        for r in R:
            if r['$relationshipName']=='boundaryExchange' and r['$targetId']==asset and L['quantities'][r['$relationshipId']]['scenario']==sid:inflow+=r['value']
        for id,owner in stocks.items():
            if owner==asset and L['quantities'][id]['scenario']==sid:delta+=quant[id]['closing']-quant[id]['opening']
        residual=inflow-outflow-delta;maxres=max(maxres,abs(residual));check('Asset conservation '+sid+' '+asset,abs(residual)<1e-6)
    check('Boundary conservation '+sid,abs(s['input_volume_m3']-s['output_volume_m3']-s['closing_stock_m3'])<1e-6)
    if sid!='y100_long':
        peak=s['input_peak_m3_s']*(1-C['K_s']/3600*math.log(2-math.exp(-3600/C['K_s'])))
        check('Independent analytic peak '+sid,abs(peak-s['output_peak_m3_s'])<1e-6)
check('Prismoidal basin geometry',abs(C['usable_capacity_m3']-2.2/3*(120**2+137.6**2+120*137.6))<1e-8)
check('Land reservation within site',141.6**2<24000<80000)
check('First-design long-duration failure preserved',not C['results'][-1]['peak_pass'] and not C['results'][-1]['capacity_pass'])
report={'local_checks':checks,'count':len(checks),'maximum_asset_balance_residual_m3':maxres,'not_performed':['Official DTDL parser validation','Azure Digital Twins import','Calibrated rainfall-runoff and hydraulic simulation','Physical outlet, spillway, geotechnical and site-layout verification'],'overall':'All implemented local checks passed; conditional design cases pass; long-duration stress fails; real-site compliance unresolved'}
(D/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(report['count'],report['overall']);print('max residual',maxres)
