"""Read-only local export checks and reproducible annual scenario arithmetic.
Run: python check_and_calculate.py
Prints JSON; to refresh the report deliberately redirect stdout to validation.json.
This is neither an official DTDL parser nor an Azure import test.
"""
import json, math
from pathlib import Path

ROOT=Path(__file__).resolve().parent
def read(name):
    return json.loads((ROOT/name).read_text(encoding='utf-8'),parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
model,graph,ledger=map(read,['model.json','graph.json','ledger.json'])
assert graph['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'}
assert graph['digitalTwinsModels']==model
unitdefs={'materials':{'flowUnit':'t/campaign','stockUnit':'t','flowToStockFactor':1.0},**ledger['systemUnits']}
models={m['@id']:m for m in model}
schemas={s['@id']:s for m in model for s in m.get('schemas',[])}
assert len(models)==5 and all(m['@context']=='dtmi:dtdl:context;2' for m in model)
def contents(mid):
    m=models[mid]; return contents(m['extends'])+m.get('contents',[]) if 'extends' in m else m.get('contents',[])
def valid(value,schema):
    if isinstance(schema,str):
        if schema in schemas: return valid(value,schemas[schema])
        if schema=='string': return isinstance(value,str)
        if schema=='boolean': return isinstance(value,bool)
        if schema=='double': return type(value) in (float,int) and math.isfinite(value)
        raise AssertionError(schema)
    if schema['@type']=='Map': return isinstance(value,dict) and all(isinstance(k,str) and valid(v,schema['mapValue']['schema']) for k,v in value.items())
    if schema['@type']=='Object': return isinstance(value,dict) and set(value)=={f['name'] for f in schema['fields']} and all(valid(value[f['name']],f['schema']) for f in schema['fields'])
    if schema['@type']=='Enum': return value in [v['enumValue'] for v in schema['enumValues']]
    raise AssertionError(schema)
twins=graph['digitalTwinsGraph']['digitalTwins'];rels=graph['digitalTwinsGraph']['relationships']
byid={t['$dtId']:t for t in twins}; assert len(byid)==len(twins)
qseen={}; flowids=set();stockids=set();rids=set(); children={}
def label(q): assert isinstance(q['displayName'],str) and 1<=len(q['displayName'])<=30
def record(qid,q):
    assert qid not in qseen
    qseen[qid]=q
    assert qid in ledger['quantities']
    l=ledger['quantities'][qid]
    for k,v in q.items(): assert l[k]==v,(qid,k)
    assert 'period' in l or ('openingTime' in l and 'closingTime' in l)
    label(q)
for t in twins:
    mid=t['$metadata']['$model'];assert mid in models
    props={p['name']:p for p in contents(mid) if p['@type']=='Property'}
    assert set(t)-{'$dtId','$metadata'}==set(props),(t['$dtId'],'property completeness')
    for k,p in props.items():assert valid(t[k],p['schema']),(t['$dtId'],k)
    if 'stock' in t:
        label(t);assert t['$dtId'] in ledger['assets']
        for sid,q in t['stock'].items():record(sid,q);stockids.add(sid);assert ledger['quantities'][sid]['asset']==t['$dtId']
for r in rels:
    rid=r['$relationshipId'];assert rid not in rids;rids.add(rid)
    assert r['$sourceId'] in byid and r['$targetId'] in byid
    source=byid[r['$sourceId']];target=byid[r['$targetId']]
    allowed={p['name']:p for p in contents(source['$metadata']['$model']) if p['@type']=='Relationship'}
    assert r['$relationshipName'] in allowed
    spec=allowed[r['$relationshipName']]
    targetmid=target['$metadata']['$model']
    assert targetmid==spec['target'] or models[targetmid].get('extends')==spec['target']
    props={p['name']:p for p in spec.get('properties',[])}
    assert set(r)-{'$relationshipId','$sourceId','$targetId','$relationshipName'}==set(props)
    for k,p in props.items():assert valid(r[k],p['schema']),(rid,k)
    if r['$relationshipName']=='spatiallyContains':children.setdefault(r['$sourceId'],[]).append(r['$targetId'])
    if 'flow' in r:
        for fid,q in r['flow'].items():
            record(fid,q);flowids.add(fid);assert q['value']>=0 and q['unit']==unitdefs[r['system']]['flowUnit']
            l=ledger['quantities'][fid];assert l['source']==r['$sourceId'] and l['target']==r['$targetId'] and l['relationshipId']==rid
    if r['$relationshipName']=='boundaryExchange':
        q={k:r[k] for k in ['quantityName','displayName','value','unit']};record(rid,q)
        assert r['value']>=0 and r['unit']==unitdefs[r['system']]['flowUnit']
        l=ledger['quantities'][rid];assert l['asset']==r['$targetId'] and l['direction']==r['direction']
def walk(node,ancestors=()):
    assert node not in ancestors,'containment cycle'
    descendants={node}
    for child in children.get(node,[]): descendants |= walk(child,ancestors+(node,))
    return descendants
P='campus-materials-'; inside=walk(P+'site')
for t in byid:walk(t)
boundary=byid[P+'boundary']
assert boundary['stockIds']=={sid:True for t in twins if t['$dtId'] in inside for sid in t.get('stock',{})}
assert boundary['flowIds']=={fid:True for r in rels if r['$sourceId'] in inside or r['$targetId'] in inside for fid in r.get('flow',{})}
assert boundary['boundarySystemDefinition']=={'materials':{'flowUnit':'t/campaign','stockUnit':'t','flowToStockFactor':1.0}}
assert set(qseen)==set(ledger['quantities'])
assert {k for k,v in ledger['assets'].items() if v['boundaryStatus']=='inside'}==inside
assert all(P+k not in inside for k in ['processor','products','landfill'])
assert sum(r['$relationshipName']=='boundedBy' and r['$sourceId']==P+'site' and r['$targetId']==P+'boundary' for r in rels)==1
for r in rels:
    if 'flow' in r:assert r['system']=='materials'
    if r['$relationshipName']=='boundaryExchange':assert r['$sourceId']==P+'boundary' and r['$targetId'] in inside

def close(a,b):assert abs(a-b)<1e-8,(a,b)
def val(k):return qseen[P+'f-'+k]['value']
residual={k:0.0 for k in byid if k!=P+'boundary'}
for r in rels:
    if 'flow' in r:
        v=sum(q['value'] for q in r['flow'].values())
        residual[r['$sourceId']]-=v;residual[r['$targetId']]+=v
for t in twins:
    for q in t.get('stock',{}).values():
        assert q['unit']=='t'; residual[t['$dtId']]-=q['closing']-q['opening']
for k,v in residual.items():close(v,-200 if k==P+'workface' else 0)
boundary_net=sum((int(r['$targetId'] in inside)-int(r['$sourceId'] in inside))*sum(q['value'] for q in r.get('flow',{}).values()) for r in rels)
delta=sum(q['closing']-q['opening'] for t in twins if t['$dtId'] in inside for q in t.get('stock',{}).values())
close(boundary_net,-220);close(delta,-20);close(boundary_net-delta,-200)
generated=reuse=recovered=reject=0
for row in ledger['streams']:
    k=row['material'];g=row['generated_t'];u=row['onsiteReuse_t'];p=row['plantInput_t'];n=row['netRecovered_t'];l=row['landfillReject_t']
    close(val('generated-'+k),g);close(val('haul-'+k),p);close(val('recovered-'+k),n);close(val('reject-'+k),l)
    if u:close(val('reuse-'+k),u)
    close(g,u+p);close(p,n+l)
    generated+=g;reuse+=u;recovered+=n;reject+=l
close(generated,200);close(reuse,10);close(recovered,175.05);close(reject,14.95)
close(generated,reuse+recovered+reject)
close(val('soil-excavated'),ledger['assumptions']['soilVolume_m3']*ledger['assumptions']['soilBulkDensity_tPerM3'])
close(val('soil-excavated'),val('soil-reuse')+val('soil-disposal'))
close(sum(ledger['assumptions']['spatial_m2'].values()),5000)
close(ledger['assumptions']['wasteIntensity_kgPerM2'],generated*1000/3400)
assert ledger['assumptions']['temporarySortingArea_m2']<=ledger['assumptions']['spatial_m2']['canopyAndBuriedCistern']
assert all(u['asset'] in byid and all(k in u for k in ['id','asset','direction','system','quantity','unit','reason']) for u in ledger['unresolved'])
assert len({u['id'] for u in ledger['unresolved']})==len(ledger['unresolved'])
assert not(set(qseen)&{u['id'] for u in ledger['unresolved']})
assert not(set(byid)&rids) and not(set(qseen)&set(byid)) and stockids.isdisjoint(flowids)
rate=(reuse+recovered)/generated;inclusive=(reuse+recovered+val('soil-reuse'))/(generated+val('soil-excavated'))
threshold=generated*.92;headroom=reuse+recovered-threshold
stress= (reuse+recovered-2)/generated
lower=(reuse+recovered*.95)/generated
close(rate,.92525);close(inclusive,.9438125);close(headroom,1.05);close(stress,.91525)
result={'structuralChecks':'PASS: reopened JSON, model inclusion and references, inherited property types, maps, finite values, labels, unique IDs, endpoints, relationship targets, units, timing, boundary membership, containment cycles and ledger agreement',
 'counts':{'models':len(model),'twins':len(twins),'relationships':len(rels),'stocks':len(stockids),'flows':len(flowids),'boundaryFlows':len(boundary['flowIds']),'quantityRecords':len(qseen)},
 'goal':{'generatedNonsoil_t':generated,'onsiteReuse_t':reuse,'netRecycled_t':recovered,'landfillNonsoil_t':reject,'nonsoilDiversion_percent':rate*100,'target_percent':92,'headroom_t':headroom,'status':'CONDITIONAL PASS of assumed campaign scenario; actual diversion unverified'},
 'soil':{'excavated_t':600,'reused_t':570,'landfill_t':30,'inclusiveDiversion_percent':inclusive*100,'note':'Soil excluded from primary KPI to prevent dilution by bulk earthworks'},
 'balances':{'assetResiduals_t':residual,'parcelNetFlow_t':boundary_net,'parcelStockChange_t':delta,'parcelResidual_t':boundary_net-delta,'status':'Waste sorting, soil parcel, retained reuse, offsite recovery and landfill stocks close. Workface and whole-parcel full material balances INCOMPLETE: input and new installed mass unresolved; -200 t residual is known generated waste, not a physical loss.'},
 'stress':{'additional2tRejects_percent':stress*100,'additional2tRejects':'FAIL','netRecyclingMinus5percent_percent':lower*100,'netRecyclingMinus5percent':'FAIL','maximumAdditionalRejects_t':headroom},
 'notPerformed':ledger['checksNotPerformed'],
 'overall':'FIRST RESULT retained: conditional target pass with narrow margin and failed rejection stress cases; site feasibility and realised diversion unverified.'}
print(json.dumps(result,indent=2))
