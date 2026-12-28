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
unitdefs={'food':{'flowUnit':'kg fresh/year','stockUnit':'kg fresh','flowToStockFactor':1.0},**ledger['systemUnits']}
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
P='campus-food-'; inside=walk(P+'site')
for t in byid:walk(t)
boundary=byid[P+'boundary']
assert boundary['stockIds']=={sid:True for sid in stockids}
assert boundary['flowIds']=={fid:True for fid in flowids}
assert boundary['boundarySystemDefinition']=={'food':{'flowUnit':'kg fresh/year','stockUnit':'kg fresh','flowToStockFactor':1.0}}
assert set(qseen)==set(ledger['quantities'])
assert {k for k,v in ledger['assets'].items() if v['boundaryStatus']=='inside'}==inside
assert all(P+k not in inside for k in ['compost','dining','recycler'])
assert sum(r['$relationshipName']=='boundedBy' and r['$sourceId']==P+'site' and r['$targetId']==P+'boundary' for r in rels)==1
for r in rels:
    if 'flow' in r:assert r['$sourceId'] in inside or r['$targetId'] in inside
    if r['$relationshipName']=='boundaryExchange':assert r['$sourceId']==P+'boundary' and r['$targetId'] in inside
def val(key):return qseen[P+'f-'+key]['value']
def close(a,b):assert abs(a-b)<1e-8,(a,b)
s=ledger['assumptions']['spatial']; a=ledger['assumptions']
close(s['parcel_m2'],s['buildingFootprint_m2']+s['pvCanopy_m2']+s['energyCompound_m2']+s['accessLandscape_m2'])
close(s['accessLandscape_m2'],s['gardenGross_m2']+s['remainingPlanting_m2']+s['otherAccessLandscape_m2'])
close(s['priorPlanting_m2'],s['gardenGross_m2']+s['remainingPlanting_m2'])
close(s['gardenGross_m2'],s['netBeds_m2']+s['gardenPaths_m2']+s['gardenPad_m2'])
close(val('harvest'),s['netBeds_m2']*a['harvestYield_kgFreshPerM2Year'])
close(val('produce'),val('harvest')*(1-a['sortingLoss_fraction']))
close(val('rejects'),val('harvest')*a['sortingLoss_fraction'])
close(val('harvest'),val('produce')+val('rejects'))
close(val('irrigation'),s['netBeds_m2']*a['bedIrrigation_mPerYear'])
close(val('native'),s['remainingPlanting_m2']*a['otherPlantingIrrigation_mPerYear'])
close(val('irrigation')+val('native'),150)
close(val('amendment'),s['netBeds_m2']*a['compostDry_kgPerM2Year'])
close(qseen[P+'x-rain']['value'],s['netBeds_m2']*a['rain_mPerYear'])
# Compute separate dimensional balances, never sum unlike systems.
residuals={system:{k:0.0 for k in sorted(inside)} for system in unitdefs}
boundary_residual={system:0.0 for system in unitdefs}
for r in rels:
    if 'flow' in r:
        system=r['system'];v=sum(q['value'] for q in r['flow'].values())
        si=r['$sourceId'] in inside;ti=r['$targetId'] in inside
        if si:residuals[system][r['$sourceId']]-=v
        if ti:residuals[system][r['$targetId']]+=v
        boundary_residual[system]+=(int(ti)-int(si))*v
    if r['$relationshipName']=='boundaryExchange':
        system=r['system'];v=r['value']*(1 if r['direction']=='inflow' else -1)
        residuals[system][r['$targetId']]+=v;boundary_residual[system]+=v
for t in twins:
    if t['$dtId'] in inside:
        for q in t.get('stock',{}).values():
            assert q['unit']==unitdefs[t['system']]['stockUnit']
            delta=q['closing']-q['opening'];residuals[t['system']][t['$dtId']]-=delta;boundary_residual[t['system']]-=delta
for system in unitdefs:close(sum(residuals[system].values()),boundary_residual[system])
close(residuals['food'][P+'bench'],0)
close(residuals['food'][P+'beds'],-1200)
close(residuals['water'][P+'beds'],680)
close(residuals['water'][P+'water'],-150)
close(residuals['water'][P+'native'],30)
close(boundary_residual['food'],-1200)
close(boundary_residual['water'],560)
close(boundary_residual['amendment'],400)
assert all(u['asset'] in byid and all(k in u for k in ['id','asset','direction','system','quantity','unit','reason']) for u in ledger['unresolved'])
assert len({u['id'] for u in ledger['unresolved']})==len(ledger['unresolved'])
assert not (set(qseen)&{u['id'] for u in ledger['unresolved']})
# Case IDs are disjoint from one another, as are stock and flow IDs.
assert not (set(byid)&rids) and not (set(qseen)&set(byid))
assert set(stockids).isdisjoint(flowids)
# Every populated operating quantity is accounted for in the equations/balances above.
assert len(qseen)==8
yield_low=val('harvest')*.5*(1-a['sortingLoss_fraction'])
loss_high=val('harvest')*.75
irrigation_high=val('irrigation')*1.5
irrigation_total_high=irrigation_high+val('native')
shortfall=irrigation_total_high-(val('irrigation')+val('native'))
close(yield_low,540);close(loss_high,900);close(irrigation_total_high,210);close(shortfall,60)
result={'structuralChecks':'PASS: reopened JSON, Explorer envelope, embedded model equality, exact model references and inherited property types, finite values, quantity maps, globally unique IDs, labels, relationship targets, boundary selections, acyclic containment, units, timing, ledger agreement and unresolved-record links',
'counts':{'models':len(model),'twins':len(twins),'relationships':len(rels),'stocks':len(stockids),'flows':len(flowids),'quantityRecords':len(qseen)},
'goal':{'grossReserved_m2':600,'grossShareOfParcel':.12,'netGrowing_m2':400,'netShareOfParcel':.08,'status':'PASS conceptual area reservation; actual site designation, sunlight, soil suitability and legal protection not demonstrated'},
'annualResults':{'grossHarvest_kgFresh':val('harvest'),'usableDispatch_kgFresh':val('produce'),'sortingRejects_kgFresh':val('rejects'),'producePerNominalOccupant_kgFresh':val('produce')/a['sharedOccupancy_people'],'cropIrrigation_m3':val('irrigation'),'otherIrrigation_m3':val('native'),'allIrrigation_m3':150,'compost_kgDry':val('amendment'),'cropBedKnownWaterInput_m3':680},
'balances':{'harvestBench':'PASS mass in minus mass out equals zero stock change','knownAssetResidualsBySystem':residuals,'knownBoundaryResidualsBySystem':boundary_residual,'fullBiologicalAndParcelBalance':'INCOMPLETE: standing biomass, photosynthesis, residues, soil stocks, nutrient transfers and hydrologic outputs unresolved. Supporting tank is an allocated interface only, not an independent supply balance. Residuals are NOT asserted physical losses, new resources or validated stock gains.'},
'sensitivity':{'yieldMinus50percent_usable_kgFresh':yield_low,'sortingLoss25percent_usable_kgFresh':loss_high,'gardenIrrigationPlus50percent_m3':irrigation_high,'totalIrrigationPlusGarden50percent_m3':irrigation_total_high,'shortfallAgainstPriorAllowance_m3':shortfall,'waterAllowanceStress':'FAIL: 210 exceeds prior 150 m3/year. Prior water design is not modified; no spare annual volume claimed as drought reliability.'},
'coupling':'Prior roof, canopy, energy compound, buried cistern and indoor water plant allocations retained. No new energy target or combined water autonomy claim. Extra pumping/labor and seasonal demand unresolved.',
'notPerformed':['Official DTDL parser','Actual Azure import','Measured sunlight/shading or surveyed setbacks','Soil and compost tests','Crop growth and daily irrigation simulation','Stakeholder staffing and accessibility review','Food safety process approval','Cost or lifecycle assessment'],
'overall':'FIRST RESULT: conditional reservation pass; annual harvest is illustrative; complete biological conservation and viable growing conditions not demonstrated. Irrigation stress case fails prior allowance.'}
print(json.dumps(result,indent=2))
