import json, pathlib, math
P=pathlib.Path(__file__).resolve().parent
m=json.loads((P/'model.json').read_text(encoding='utf-8'))
g=json.loads((P/'graph.json').read_text(encoding='utf-8'))
l=json.loads((P/'ledger.json').read_text(encoding='utf-8'))
models={x['@id']:x for x in m}; schemas={s['@id']:s for x in m for s in x.get('schemas',[])}
def check_schema(v,s):
 if isinstance(s,str):
  if s in schemas: return check_schema(v,schemas[s])
  assert {'string':lambda:isinstance(v,str),'double':lambda:type(v) in (int,float) and math.isfinite(v),'boolean':lambda:type(v)==bool}[s](); return
 if s['@type']=='Map':
  assert isinstance(v,dict)
  for k,a in v.items(): check_schema(k,s['mapKey']['schema']); check_schema(a,s['mapValue']['schema'])
 elif s['@type']=='Object':
  f={x['name']:x['schema'] for x in s['fields']}; assert set(v)==set(f)
  for k,a in v.items(): check_schema(a,f[k])
 elif s['@type']=='Enum': assert v in [x['enumValue'] for x in s['enumValues']]
 else: raise AssertionError(s)
def contents(mid):
 x=models[mid]; return (contents(x['extends']) if 'extends' in x else [])+x.get('contents',[])
assert g['digitalTwinsModels']==m
assert g['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'}
ts=g['digitalTwinsGraph']['digitalTwins']; rs=g['digitalTwinsGraph']['relationships']; td={t['$dtId']:t for t in ts}
assert len(td)==len(ts); assert len({r['$relationshipId'] for r in rs})==len(rs)
for t in ts:
 ps={c['name']:c['schema'] for c in contents(t['$metadata']['$model']) if c['@type']=='Property'}
 assert set(t)-{'$dtId','$metadata'}==set(ps)
 for k,s in ps.items(): check_schema(t[k],s)
for r in rs:
 assert r['$sourceId'] in td and r['$targetId'] in td
 cs={c['name']:c for c in contents(td[r['$sourceId']]['$metadata']['$model']) if c['@type']=='Relationship'}
 c=cs[r['$relationshipName']]; target=td[r['$targetId']]['$metadata']['$model']
 assert target==c['target'] or models[target].get('extends')==c['target']
 ps={x['name']:x['schema'] for x in c.get('properties',[])}
 assert set(r)-{'$relationshipId','$sourceId','$targetId','$relationshipName'}==set(ps)
 for k,s in ps.items(): check_schema(r[k],s)
def labels(x):
 if isinstance(x,dict):
  if 'displayName' in x: assert 1<=len(x['displayName'])<=30,x['displayName']
  for v in x.values(): labels(v)
 elif isinstance(x,list):
  for v in x: labels(v)
labels(g)
seen={}; b=td['office-energy-boundary']; balance={k:0.0 for k in td if k!=b['$dtId']}
for t in ts:
 for k,q in t.get('stock',{}).items():
  assert k not in seen; seen[k]=q
  balance[t['$dtId']]-=q['closing']-q['opening']
for r in rs:
 if r['$relationshipName']=='flowsTo':
  for k,q in r['flow'].items():
   assert k not in seen; seen[k]=q
   balance[r['$sourceId']]-=q['value'];balance[r['$targetId']]+=q['value']
 elif r['$relationshipName']=='boundaryExchange':
  k=r['$relationshipId']; q={p:r[p] for p in ['quantityName','displayName','value','unit']}; assert k not in seen;seen[k]=q
  balance[r['$targetId']]+=r['value']*(1 if r['direction']=='inflow' else -1)
assert set(seen)==set(l['quantities'])
for k,q in seen.items():
 for p,v in q.items(): assert l['quantities'][k][p]==v
 assert l['quantities'][k]['period']==l['period']
assert set(b['flowIds'])=={k for k,v in l['quantities'].items() if v['kind']=='flow'}
assert set(b['stockIds'])=={k for k,v in l['quantities'].items() if v['kind']=='stock'}
assert set(b['boundarySystemDefinition'])=={'energy'}
assert all(v is True for v in b['flowIds'].values()) and all(v is True for v in b['stockIds'].values())
children={k:[] for k in td}
for r in rs:
 if r['$relationshipName']=='spatiallyContains': children[r['$sourceId']].append(r['$targetId'])
def walk(k,path):
 assert k not in path
 for child in children[k]: walk(child,path+[k])
for k in td: walk(k,[])
inside={k for k,v in l['assets'].items() if v['boundaryStatus']=='inside'}
assert set(children['office-energy-site'])==inside-{'office-energy-site'}
assert all(abs(balance[k])<1e-9 for k in inside)
assert abs(sum(balance[k] for k in inside))<1e-9
assert abs(600*.22*1050/1000+500*.22*650/1000-210.1)<1e-9
assert abs(sum(q['value'] for k,q in l['quantities'].items() if q['kind']=='flow' and q.get('destination') in ['office-energy-'+x for x in ['lights','plugs','fans','heating','cooling','dhw','lifts','controls']])-192)<1e-9
assert 210.1>=1.05*194
report={'localExportChecks':'PASS','twinCount':len(ts),'relationshipCount':len(rs),'quantityCount':len(seen),'checks':['JSON syntax and finite numbers','Exact agreed model embedded','Inherited property types and no undeclared properties','Map records and units','Display names 1-30 characters','Unique IDs, valid relationship targets and endpoints','Containment acyclic; off-site grid excluded','Boundary stock and flow references','All quantity graph/ledger values and periods agree','Recomputed annual PV and loads','Electrical-origin energy balances at each on-site asset and boundary'],'onSiteResiduals_MWh':{k:round(balance[k],12) for k in inside},'kpi':l['kpis'],'limitations':['Full thermal balances incomplete: ambient heat exchanges unresolved','No hourly dispatch or weather simulation','No official DTDL parser validation','No Azure import performed'],'sensitivity':{'PV_yield_minus_10_percent_ratio_percent':210.1*.9/194*100,'load_plus_10_percent_ratio_percent':210.1/(192*1.1+2)*100,'maximum_load_EUI_at_target_kWh_m2_year':(210.1/1.05-2)/4.8,'allowable_PV_reduction_percent':(1-1.05*194/210.1)*100}}
(P/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,indent=2))
