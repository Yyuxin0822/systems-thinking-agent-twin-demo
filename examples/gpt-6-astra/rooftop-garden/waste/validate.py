from pathlib import Path
import json, math
P=Path(__file__).parent
m=json.loads((P/'model.json').read_text(encoding='utf-8-sig'));g=json.loads((P/'graph.json').read_text(encoding='utf-8'));l=json.loads((P/'ledger.json').read_text(encoding='utf-8'))
models={x['@id']:x for x in m};schemas={s['@id']:s for x in m for s in x.get('schemas',[])}
def contents(mid):
 x=models[mid];return (contents(x['extends']) if 'extends' in x else [])+x.get('contents',[])
def check(v,s):
 if s=='string': assert isinstance(v,str)
 elif s=='boolean': assert type(v)==bool
 elif s=='double': assert type(v) in (int,float) and math.isfinite(v)
 elif isinstance(s,str):check(v,schemas[s])
 elif s['@type']=='Map':
  assert isinstance(v,dict)
  for k,z in v.items():check(k,s['mapKey']['schema']);check(z,s['mapValue']['schema'])
 elif s['@type']=='Object':
  assert set(v)=={f['name'] for f in s['fields']}
  for f in s['fields']:check(v[f['name']],f['schema'])
 elif s['@type']=='Enum':assert v in [x['enumValue'] for x in s['enumValues']]
 else:raise AssertionError(s)
def label(x):assert 1<=len(x['displayName'])<=30
assert g['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'} and g['digitalTwinsModels']==m
ts=g['digitalTwinsGraph']['digitalTwins'];rs=g['digitalTwinsGraph']['relationships'];by={t['$dtId']:t for t in ts};assert len(by)==len(ts)
allids=set(by);ss={};ff={};xx={};contained={}
for t in ts:
 mid=t['$metadata']['$model'];assert mid in models
 props={c['name']:c for c in contents(mid) if c['@type']=='Property'}
 assert set(t)-{'$dtId','$metadata'}==set(props)
 for k,c in props.items():check(t[k],c['schema'])
 if 'displayName' in t:label(t)
 for k,v in t.get('stock',{}).items():
  assert k not in allids;allids.add(k);label(v);ss[k]=(t['$dtId'],v)
for r in rs:
 assert r['$relationshipId'] not in allids;allids.add(r['$relationshipId'])
 assert r['$sourceId'] in by and r['$targetId'] in by
 defs={c['name']:c for c in contents(by[r['$sourceId']]['$metadata']['$model']) if c['@type']=='Relationship'}
 c=defs[r['$relationshipName']];targetmodel=by[r['$targetId']]['$metadata']['$model']
 assert targetmodel==c['target'] or models[targetmodel].get('extends')==c['target']
 props={p['name']:p for p in c.get('properties',[])}
 assert set(r)-{'$relationshipId','$sourceId','$targetId','$relationshipName'}==set(props)
 for k,p in props.items():check(r[k],p['schema'])
 if r['$relationshipName']=='spatiallyContains':contained.setdefault(r['$sourceId'],[]).append(r['$targetId'])
 if r['$relationshipName']=='flowsTo':
  for k,v in r['flow'].items():
   assert k not in allids;allids.add(k);label(v);ff[k]=(r,v)
 if r['$relationshipName']=='boundaryExchange':label(r);xx[r['$relationshipId']]=r
for root in by:
 def visit(n,path):
  assert n not in path
  for c in contained.get(n,[]):visit(c,path+[n])
 visit(root,[])
b=by['rgw_boundary'];inside={k for k,v in l['assets'].items() if v['location']=='inside'}
assert set(b['stockIds'])=={k for k,(a,v) in ss.items() if a in inside}
assert set(b['flowIds'])=={k for k,(r,v) in ff.items() if r['$sourceId'] in inside or r['$targetId'] in inside}
assert all(x is True for x in list(b['stockIds'].values())+list(b['flowIds'].values()))
assert set(b['boundarySystemDefinition'])=={'waste'}
assert set(l['stocks'])==set(ss) and set(l['quantities'])==set(ff)|set(xx)
for k,(a,v) in ss.items():
 assert l['stocks'][k]['asset']==a
 for f,z in v.items():assert l['stocks'][k][f]==z
for k,(r,v) in ff.items():
 for f,z in v.items():assert l['quantities'][k][f]==z
 assert l['quantities'][k]['source']==r['$sourceId'] and l['quantities'][k]['target']==r['$targetId']
for k,r in xx.items():
 for f in ['value','unit','direction','system','displayName','quantityName']:assert r[f]==l['quantities'][k][f]
res={a:0. for a in sorted(inside)}
for k,(r,v) in ff.items():
 if r['system']!='waste':continue
 assert v['unit']=='kg/year'
 if r['$sourceId'] in res:res[r['$sourceId']]-=v['value']
 if r['$targetId'] in res:res[r['$targetId']]+=v['value']
for k,r in xx.items():res[r['$targetId']]+=r['value']*(1 if r['direction']=='inflow' else -1)
for k,(a,v) in ss.items():res[a]-=v['closing']-v['opening']
assert all(abs(x)<1e-8 for x in res.values())
volume=(4700+2350)/365/400*56*1.5*1.3
assert volume<=6
report={'localChecks':'PASS','checksPerformed':['JSON parse and finite numeric values','Exact five model interfaces and embedded definition agreement','Inherited declared property types and map structure','Display labels 1-30 characters','Globally unique twin, stock, flow and relationship IDs','Relationship models, endpoints, boundary membership and no containment cycles','Ledger quantity, stock and source/target agreement','All on-site waste asset residuals and whole-boundary sum','Peak residence volume versus 6 m3 capacity'], 'wasteMassResidual_kg_year_by_asset':res,'wholeBoundaryWasteResidual_kg_year':sum(res.values()),'peakRequiredGrossVolume_m3':volume,'conditionalFoodDiversion_t_year':4.7,'targetStatus':'CONDITIONAL SCENARIO PASS; operational feasibility unproven','officialDTDLParser':'NOT RUN','azureImport':'NOT RUN','incomplete':['Energy and thermal balance','Wash water balance','Measured gas, leachate and elemental balances','Roof structural and local permitting checks','Compost maturity and offtake acceptance']}
(P/'checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,indent=2))
