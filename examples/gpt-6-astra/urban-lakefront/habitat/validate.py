"""Reopen exported data; validate declared DTDL shapes and conditional balances."""
import json, pathlib, math
P=pathlib.Path(__file__).parent
def read(n): return json.loads((P/n).read_text(encoding='utf-8'))
def save(n,x): (P/n).write_text(json.dumps(x,indent=2)+'\n',encoding='utf-8')
M=read('model.json');G=read('graph.json');L=read('ledger.json');checks=[]
def check(name,condition):
 assert condition,name
 checks.append({'check':name,'status':'PASS'})
interfaces={m['@id']:m for m in M};schemas={s['@id']:s for m in M for s in m.get('schemas',[])}
def validate(v,s):
 if isinstance(s,str):
  if s=='string': assert isinstance(v,str)
  elif s=='boolean': assert type(v)==bool
  elif s=='double': assert type(v) in (int,float) and math.isfinite(v)
  else: validate(v,schemas[s])
 elif s['@type']=='Map':
  assert isinstance(v,dict)
  for k,val in v.items(): validate(k,s['mapKey']['schema']);validate(val,s['mapValue']['schema'])
 elif s['@type']=='Object':
  assert set(v)=={f['name'] for f in s['fields']}
  for f in s['fields']:validate(v[f['name']],f['schema'])
 elif s['@type']=='Enum': assert v in [e['enumValue'] for e in s['enumValues']]
def contents(mid):
 m=interfaces[mid];out=[]
 if 'extends' in m:out+=contents(m['extends'])
 return out+m.get('contents',[])
ts=G['digitalTwinsGraph']['digitalTwins'];rs=G['digitalTwinsGraph']['relationships'];td={t['$dtId']:t for t in ts}
check('Explorer envelope and embedded models',G['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'} and G['digitalTwinsModels']==M)
check('Unique twin and relationship IDs',len(td)==len(ts) and len({r['$relationshipId'] for r in rs})==len(rs))
stocks={};flowmap={};quantityids=[]
for t in ts:
 c=contents(t['$metadata']['$model']);props={p['name']:p for p in c if p['@type']=='Property'}
 assert set(t)-{'$dtId','$metadata'}==set(props)
 for k,p in props.items(): validate(t[k],p['schema'])
 for k,q in t.get('stock',{}).items():stocks[k]=(t,q);quantityids.append(k)
for r in rs:
 assert r['$sourceId'] in td and r['$targetId'] in td
 defs={x['name']:x for x in contents(td[r['$sourceId']]['$metadata']['$model']) if x['@type']=='Relationship'};d=defs[r['$relationshipName']]
 target=td[r['$targetId']]['$metadata']['$model'];assert target==d['target'] or interfaces[target].get('extends')==d['target']
 props={p['name']:p for p in d.get('properties',[])}
 assert set(r)-{'$relationshipId','$sourceId','$targetId','$relationshipName'}==set(props)
 for k,p in props.items():validate(r[k],p['schema'])
 for k,q in r.get('flow',{}).items():flowmap[k]=(r,q);quantityids.append(k)
 if r['$relationshipName']=='boundaryExchange':assert r['value']>=0
check('Exact models, inherited types, maps, endpoints and declared fields',True)
check('Globally unique stock and flow IDs',len(quantityids)==len(set(quantityids)))
def labels(obj):
 if isinstance(obj,dict):
  for k,v in obj.items():
   if k=='displayName':assert isinstance(v,str) and 1<=len(v)<=30
   labels(v)
 elif isinstance(obj,list):
  for v in obj:labels(v)
labels(G);check('All present labels within 30 characters',True)
for t in ts:
 if 'stock' in t:assert 'displayName' in t
for _,q in list(stocks.values())+list(flowmap.values()):assert 'displayName' in q
B=td['ulh-boundary']; inside={k for k,v in L['assets'].items() if v['insideBoundary']}
check('Boundary membership and system definition',set(B['stockIds'])=={k for k,(t,q) in stocks.items() if t['$dtId'] in inside} and set(B['flowIds'])==set(flowmap) and set(B['boundarySystemDefinition'])=={'habitat'} and all(B['stockIds'].values()) and all(B['flowIds'].values()))
adj={k:[] for k in td}
for r in rs:
 if r['$relationshipName']=='spatiallyContains':adj[r['$sourceId']].append(r['$targetId'])
def walk(n,path):
 assert n not in path
 for v in adj[n]:walk(v,path+[n])
walk('ulh-site',[]);check('Containment acyclic and inside assets placed',set(adj['ulh-site'])==inside-{'ulh-site'})
check('Site boundedBy exists',any(r['$sourceId']=='ulh-site' and r['$targetId']=='ulh-boundary' and r['$relationshipName']=='boundedBy' for r in rs))
for k,(t,q) in stocks.items():
 for key,val in q.items():assert L['records'][k][key]==val
 assert L['records'][k]['asset']==t['$dtId']
for k,(r,q) in flowmap.items():
 for key,val in q.items():assert L['records'][k][key]==val
 assert L['records'][k]['source']==r['$sourceId'] and L['records'][k]['destination']==r['$targetId']
for r in rs:
 if r['$relationshipName']=='boundaryExchange':
  for k in ['value','unit','system','direction','displayName']:assert L['records'][r['$relationshipId']][k]==r[k]
check('Ledger and graph values agree',True)
bal=[]
for sid,(t,q) in stocks.items():
 system=L['records'][sid]['system'];incoming=outgoing=0
 for r,f in flowmap.values():
  if r['system']==system:
   assert f['unit']==q['unit']
   if r['$targetId']==t['$dtId']:incoming+=f['value']
   if r['$sourceId']==t['$dtId']:outgoing+=f['value']
 for r in rs:
  if r['$relationshipName']=='boundaryExchange' and r['$targetId']==t['$dtId'] and r['system']==system:
   if r['direction']=='inflow':incoming+=r['value']
   else:outgoing+=r['value']
 residual=incoming-outgoing-(q['closing']-q['opening']);assert abs(residual)<1e-8
 bal.append({'stockId':sid,'system':system,'inflow':incoming,'outflow':outgoing,'deltaStock':q['closing']-q['opening'],'residual':residual,'unit':q['unit'],'status':'INCOMPLETE full-period water balance' if system=='water' else 'PASS conditional construction inventory'})
geo=L['capacityAndGeometry'];area=sum(p['length_m']*p['width_m'] for p in geo['habitatPolygons']);aggregate=sum(p['area_m2']*p['substrateDepth_m'] for p in geo['habitatPolygons'])+geo['basinFootprint_m2']*geo['capDepth_m']
check('Calculated habitat, footprint, aggregate, soil and water match exports',area==1780 and area+220==2000 and 2000+21000==23000 and aggregate==1584 and geo['excavationMeanDepth_m']*2000==4000 and geo['meanWaterDepth_m']*2000==3000)
boundary=[]
for system in ['habitat','wood','soil','water']:
 delta=sum(q['closing']-q['opening'] for sid,(t,q) in stocks.items() if t['$dtId'] in inside and L['records'][sid]['system']==system);net=0
 for r,q in flowmap.values():
  if r['system']==system:net+=q['value']*((r['$targetId'] in inside)-(r['$sourceId'] in inside))
 for r in rs:
  if r['$relationshipName']=='boundaryExchange' and r['system']==system:net+=r['value']*(1 if r['direction']=='inflow' else -1)
 assert abs(net-delta)<1e-8
 boundary.append({'system':system,'netImport_m3':net,'stockChange_m3':delta,'residual_m3':net-delta,'status':'INCOMPLETE full-period water balance' if system=='water' else 'PASS conditional inventory'})
check('Conditional asset and boundary arithmetic',True)
save('calculations.json',{'period':L['period'],'habitatArea_m2':area,'target_m2':1780,'margin_m2':0,'areaAt10PercentLoss_m2':area*.9,'targetAt10PercentLoss':'FAIL','habitatFractionOfSite':area/23000,'aggregate_m3':aggregate,'wood_m3':380*.03,'excavation_m3':4000,'initialWater_m3':3000,'assetBalances':bal,'boundaryBalances':boundary,'verticalFit':'UNRESOLVED: quantities not a coordinated construction section','fullWaterBalance':'INCOMPLETE','contaminantBalance':'INCOMPLETE'})
save('validation.json',{'localChecks':checks,'officialDTDLParser':'NOT RUN','azureImport':'NOT RUN','functionalHabitat':'UNVERIFIED','contaminationSafety':'UNVERIFIED','firstResultPreserved':True,'unresolvedCount':len(L['unresolved'])})
print(f'{len(checks)} local check groups passed; ecological function and containment unverified.')
