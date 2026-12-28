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
            record(fid,q);flowids.add(fid);assert q['value']>=0 and q['unit']=='m3/year'
            l=ledger['quantities'][fid];assert l['source']==r['$sourceId'] and l['target']==r['$targetId'] and l['relationshipId']==rid
    if r['$relationshipName']=='boundaryExchange':
        q={k:r[k] for k in ['quantityName','displayName','value','unit']};record(rid,q)
        assert r['value']>=0 and r['unit']=='m3/year'
        l=ledger['quantities'][rid];assert l['asset']==r['$targetId'] and l['direction']==r['direction']
def walk(node,ancestors=()):
    assert node not in ancestors,'containment cycle'
    descendants={node}
    for child in children.get(node,[]): descendants |= walk(child,ancestors+(node,))
    return descendants
P='campus-water-'; inside=walk(P+'site')
for t in byid:walk(t)
boundary=byid[P+'boundary']
assert boundary['stockIds']=={sid:True for sid in stockids}
assert boundary['flowIds']=={fid:True for fid in flowids}
assert boundary['boundarySystemDefinition']=={'water':{'flowUnit':'m3/year','stockUnit':'m3','flowToStockFactor':1.0}}
assert set(qseen)==set(ledger['quantities'])
assert {k for k,v in ledger['assets'].items() if v['boundaryStatus']=='inside'}==inside
assert P+'sewer' not in inside
assert sum(r['$relationshipName']=='boundedBy' and r['$sourceId']==P+'site' and r['$targetId']==P+'boundary' for r in rels)==1
for r in rels:
    if 'flow' in r:assert r['$sourceId'] in inside or r['$targetId'] in inside
    if r['$relationshipName']=='boundaryExchange':assert r['$sourceId']==P+'boundary' and r['$targetId'] in inside
def val(key):return qseen[P+'f-'+key]['value']
def ex(key):return qseen[P+'x-'+key]['value']
def close(a,b):assert abs(a-b)<1e-8,(a,b)
capture=val('roof-capture')+val('canopy-capture')
demand=200*250*25/1000+100+150
close(demand,1500)
close(capture,3100*1.4*.8)
close(val('raw-feed')*.95,val('product'))
close(val('product'),val('building')+val('irrigation'))
close(val('building'),200*250*25/1000+100)
close(val('wastewater'),val('building')*.9)
close(val('irrigation'),1000*.150)
close(capture-val('raw-feed'),val('overflow'))
residuals={k:0. for k in inside}
boundary_net=0.
for r in rels:
    if 'flow' in r:
        v=sum(q['value'] for q in r['flow'].values())
        si=r['$sourceId'] in inside;ti=r['$targetId'] in inside
        if si:residuals[r['$sourceId']]-=v
        if ti:residuals[r['$targetId']]+=v
        boundary_net+=(int(ti)-int(si))*v
    if r['$relationshipName']=='boundaryExchange':
        v=r['value']*(1 if r['direction']=='inflow' else -1)
        residuals[r['$targetId']]+=v;boundary_net+=v
for t in twins:
    if t['$dtId'] in inside:
        for q in t.get('stock',{}).values():residuals[t['$dtId']]-=q['closing']-q['opening'];boundary_net-=q['closing']-q['opening']
for k in ['roof','canopy','cistern','plant','clear','fixtures']:close(residuals[P+k],0)
close(sum(residuals.values()),boundary_net)
close(boundary_net,ex('ground-rain')+val('irrigation')+val('roof-bypass')+val('canopy-bypass')+val('overflow'))
months=ledger['monthlyStorage'];rawstock=qseen[P+'s-raw'];last=rawstock['opening']
for m in months:
    close(m['opening_m3'],last)
    close(m['capture_m3'],m['rain_mm']*3.1*.8)
    close(m['rawDraw_m3'],val('raw-feed')/12)
    close(m['delivered_m3'],m['rawDraw_m3']*.95)
    close(m['overflow_m3'],max(0,last+m['capture_m3']-m['rawDraw_m3']-520))
    close(m['closing_m3'],last+m['capture_m3']-m['rawDraw_m3']-m['overflow_m3'])
    assert 20<=m['closing_m3']<=520
    last=m['closing_m3']
close(last,rawstock['closing'])
close(sum(m['overflow_m3'] for m in months),val('overflow'))
close(sum(m['capture_m3'] for m in months),capture)
close(sum(m['delivered_m3'] for m in months),demand)
close(sum(m['rain_mm'] for m in months),1400)
s=ledger['assumptions']['spatial']
assert s['parcel_m2']==s['roofCatchment_m2']+s['canopyCatchment_m2']+s['energyCompound_m2']+s['remainingAccessLandscape_m2']
assert s['tankUnderCanopy_m2']<=s['canopyCatchment_m2']
close(200*2.6,520)
daily_raw=val('raw-feed')/365
scenarios={'rain_minus30_percent_available_product_m3':capture*.7*.95,'demand_plus25_percent_m3':demand*1.25,'combinedAnnualSupplyToDemand':capture*.7*.95/(demand*1.25),'minimumAnnualRain_mm':demand/(3100*.8*.95)*1000,'rain_500mm_available_product_m3':.5*3100*.8*.95,'rain_500mm_targetPass':.5*3100*.8*.95>=demand,'fullTankDryAutonomy_days':500/daily_raw,'dry90days_requiredRaw_m3':90*daily_raw,'dry90days_pass_fromFull':90*daily_raw<=500,'dry120days_requiredRaw_m3':120*daily_raw,'dry120days_pass_fromFull':120*daily_raw<=500,'interpretation':'Annual sensitivity ignores event timing; dry-spell tests use annual-average daily demand and full tank. No reliability probability is inferred.'}
result={'structuralChecks':'PASS: reopened graph/model/ledger; Explorer envelope, included models, exact and inherited properties/types, labels, finite values, maps, unique IDs, relationship names/endpoints, containment, boundary selections, units/timing, ledger agreement',
 'counts':{'models':len(model),'twins':len(twins),'relationships':len(rels),'stocks':len(stockids),'flows':len(flowids),'quantityRecords':len(qseen)},
 'annualResults':{'serviceDemand_m3':demand,'deliveredRainwater_m3':val('product'),'serviceCoverage_fraction':val('product')/demand,'capturedRain_m3':capture,'rawFeed_m3':val('raw-feed'),'processReject_m3':val('reject'),'overflow_m3':val('overflow'),'availableProductBeforeOverflow_m3':capture*.95,'municipalDomesticSupply_m3':0.,'supplySubsystem':'Conditional annual quantity PASS; no potable or daily reliability claim'},
 'monthlyStorage':{'status':'PASS synthetic monthly arithmetic only','openingAndClosing_m3':rawstock['opening'],'minMonthEnd_m3':min(m['closing_m3'] for m in months),'maxMonthEnd_m3':max(m['closing_m3'] for m in months),'minimumWorkingReserve_m3':min(m['closing_m3'] for m in months)-20,'seasonalReliability':'NOT established by monthly means'},
 'balances':{'supplyAssets':'PASS annual assumed volume balances','assetKnownFlowResiduals_m3':dict(sorted(residuals.items())),'fullParcel':'INCOMPLETE: grounds evapotranspiration, infiltration, runoff and soil stocks unresolved; fire water and small asset inventories unresolved','wholeBoundaryKnownFlowResidual_m3':boundary_net,'physicalInterpretation':'Grounds residual is unassigned hydrologic outflow/stock change, not a water supply credit.'},
 'sensitivity':scenarios,'space':'PASS conceptual area arithmetic only, structural excavation/drainage and equipment layout untested',
 'energyCoupling':'UNRESOLVED: pumping, treatment and controls electricity must be reconciled with prior energy design; no additional generation or combined energy target claimed.',
 'notPerformed':['Official DTDL parser','Actual Azure import','Daily historical rainfall and stochastic drought simulation','Source-water or treatment validation','Fire-flow sizing and testing demand','Survey/soil/structure/drainage design','Cost estimate or lifecycle assessment','Local water, sewer and public-health approval'],
 'overall':'FIRST RESULT: conditional annual service-volume PASS; guaranteed 100% autonomous supply NOT DEMONSTRATED; 500 mm rainfall and 120-day dry stress cases FAIL.'}
print(json.dumps(result,indent=2))
