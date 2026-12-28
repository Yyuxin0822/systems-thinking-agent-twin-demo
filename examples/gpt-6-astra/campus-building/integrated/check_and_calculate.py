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
boundary0=next(t for t in graph['digitalTwinsGraph']['digitalTwins'] if t['$metadata']['$model'].endswith('SpatiotemporalBoundary;2'))
unitdefs={**boundary0['boundarySystemDefinition'],**ledger['systemUnits']}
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
P='campus-integrated-'; inside=walk(P+'site'); boundary=byid[P+'boundary']
for tid in byid:walk(tid)
assert len([t for t in twins if t['$metadata']['$model'].endswith('SpatiotemporalBoundary;2')])==1
assert set(boundary['boundarySystemDefinition'])=={'energy','water','food','materials'}
assert boundary['stockIds']=={sid:True for t in twins if t['$dtId'] in inside for sid in t.get('stock',{})}
assert boundary['flowIds']=={fid:True for r in rels if r['$sourceId'] in inside or r['$targetId'] in inside for fid in r.get('flow',{})}
assert inside=={k for k,v in ledger['assets'].items() if v['boundaryStatus']=='inside'}
assert set(qseen)==set(ledger['quantities'])
assert len([r for r in rels if r['$relationshipName']=='boundedBy'])==1
for r in rels:
 if r['$relationshipName']=='boundaryExchange':assert r['$sourceId']==P+'boundary' and r['$targetId'] in inside
for qid,q in qseen.items():
 l=ledger['quantities'][qid];assert l['system'] in unitdefs
 assert q['unit']==unitdefs[l['system']]['stockUnit' if 'opening' in q else 'flowUnit']
 assert l['period']==('construction campaign' if l['system']=='materials' else 'representative operating year')
assert len({u['id'] for u in ledger['unresolved']})==len(ledger['unresolved'])
for u in ledger['unresolved']:assert u['asset'] in byid,(u['id'],u['asset'])
assert not(set(byid)&rids) and not(set(qseen)&set(byid)) and stockids.isdisjoint(flowids)
def v(suffix):return qseen[P+suffix]['value']
def close(a,b):assert abs(a-b)<1e-7,(a,b)
residuals={s:{tid:0.0 for tid in byid if tid!=P+'boundary'} for s in unitdefs}
boundary_residual={s:0.0 for s in unitdefs}
for r in rels:
 if 'flow' in r:
  s=r['system'];value=sum(q['value'] for q in r['flow'].values());a,b=r['$sourceId'],r['$targetId']
  residuals[s][a]-=value;residuals[s][b]+=value
  boundary_residual[s]+=((b in inside)-(a in inside))*value
 if r['$relationshipName']=='boundaryExchange':
  s=r['system'];value=r['value']*(1 if r['direction']=='inflow' else -1)
  residuals[s][r['$targetId']]+=value;boundary_residual[s]+=value
for t in twins:
 for sid,q in t.get('stock',{}).items():
  s=ledger['quantities'][sid]['system'];delta=q['closing']-q['opening'];residuals[s][t['$dtId']]-=delta
  if t['$dtId'] in inside:boundary_residual[s]-=delta
for s in unitdefs:close(sum(residuals[s][k] for k in inside),boundary_residual[s])
for s,names in {'energy':['energy-roof-pv','energy-canopy-pv','energy-bus','energy-battery'],'water':['water-roof','water-canopy','water-cistern','water-plant','water-clear','water-fixtures'],'food':['food-bench'],'materials':['materials-bays','materials-soil','materials-fill','materials-reuse','materials-processor','materials-products','materials-landfill']}.items():
 for name in names:close(residuals[s][P+name],0)
close(boundary_residual['water'],5571.0526315789475);close(boundary_residual['food'],-1200);close(boundary_residual['amendment'],400);close(boundary_residual['materials'],-200)
close(residuals['water'][P+'food-beds'],680);close(residuals['water'][P+'food-native'],590);close(residuals['water'][P+'water-grounds'],4301.0526315789475)
assert P+'food-water' not in byid and P+'water-f-irrigation' not in qseen
close(v('food-f-irrigation')+v('food-f-native'),150)
rain=sum(r['value'] for r in rels if r['$relationshipName']=='boundaryExchange' and r['system']=='water' and r['direction']=='inflow');close(rain,7000)
gen=v('energy-f-roof-pv')+v('energy-f-canopy-pv')
known=sum(v('energy-f-'+n+'-use') for n in ['hvac','lights','plugs','dhw','lifts','controls','grounds'])+v('energy-x-battery-loss')+v('energy-x-battery-aux-heat')+v('energy-x-cable-loss')
close(gen,500);close(known,356);headroom=gen/1.05-known
generated=sum(v('materials-f-generated-'+s) for s in ['concrete','timber','metal','gypsum','cardboard','plastic','mixed'])
recovered=sum(v('materials-f-recovered-'+s) for s in ['concrete','timber','metal','gypsum','cardboard','plastic','mixed'])
reuse=v('materials-f-reuse-timber');diversion=(reuse+recovered)/generated*100;close(diversion,92.525)
s=ledger['spatial'];close(sum(s[k] for k in ['building_m2','canopy_m2','energyCompound_m2','garden_m2','remainingPlanting_m2','otherAccess_m2']),5000)
close(s['beds_m2']+s['gardenPaths_m2']+s['gardenPad_m2'],s['garden_m2'])
close(v('food-f-harvest'),s['beds_m2']*3);close(v('food-f-produce'),v('food-f-harvest')*.9)
rows=ledger['monthlyStorage'];assert len(rows)==12
prev=qseen[P+'water-s-raw']['opening']
for row in rows:
 close(row['opening_m3'],prev);close(row['capture_m3'],row['rain_mm']*3.1*.8)
 close(row['closing_m3'],row['opening_m3']+row['capture_m3']-row['rawDraw_m3']-row['overflow_m3'])
 assert 20<=row['closing_m3']<=520
 close(row['delivered_m3'],row['rawDraw_m3']*.95);prev=row['closing_m3']
close(prev,qseen[P+'water-s-raw']['closing']);close(sum(r['overflow_m3'] for r in rows),v('water-f-overflow'))
close(sum(r['delivered_m3'] for r in rows),v('water-f-product'))
excavation=v('materials-f-soil-excavated')/1.5
assert excavation==400 and excavation<520
result={'structuralChecks':'PASS: reopened model, graph and ledger; Explorer envelope; exact embedded model and references; inherited properties, types, maps and relationship targets; finite values; labels; unique IDs; endpoints; containment cycles; one boundary; boundary stock/flow inclusion; declared systems and units; ledger agreement and periods; linked unresolved assets.',
 'counts':{'models':len(model),'twins':len(twins),'relationships':len(rels),'stocks':len(stockids),'flows':len(flowids),'boundaryExchanges':sum(r['$relationshipName']=='boundaryExchange' for r in rels),'quantities':len(qseen)},
 'integrationChecks':{'oneSharedTreatedTank':'PASS','irrigationCountedOnce_m3_year':150,'wholeSiteRainCountedOnce_m3_year':rain,'permanentLand_m2':5000,'campaignAndOperatingWindows':'PASS separated units and quantity periods','fullWaterPowerAndCropTiming':'INCOMPLETE','excavation_m3':excavation,'buriedCisternLiquidCapacity_m3':520,'sharedExcavation':'FAIL: total excavation smaller than buried tank liquid capacity before structural and working space. Quantities retained; extra soil unresolved.'},
 'results':{'PV_MWh_year':gen,'knownEnergy_MWh_year':known,'energyCoverageFormula':'500 / (356 + E); E is unresolved additional water-service electricity in MWh/year','maximumCoverage_percent':gen/known*100,'maximumAdditionalEFor105_MWh_year':headroom,'energyTarget':'INCOMPLETE; conditional pass only if E <= headroom and base budgets valid','waterDemandAndDelivered_m3_year':v('water-f-product'),'waterTarget':'CONDITIONAL annual volume 100%; daily autonomy and potable safety unverified','gardenReserved_m2':s['garden_m2'],'netBeds_m2':s['beds_m2'],'usableProduce_kgFresh_year':v('food-f-produce'),'constructionDiversion_percent':diversion,'materialsTarget':'CONDITIONAL scenario PASS; actual recovery unverified'},
 'balances':{'method':'Input minus output minus stock change, separately by system and window; all assets including external endpoints tested numerically. Zero recorded residual is not proof of completeness.','knownAssetResiduals':residuals,'knownBoundaryResiduals':boundary_residual,'fullPhysicalClosure':'INCOMPLETE: heat and water-service energy, hydrology, biological production and stock, purchased construction materials and installed stock remain unknown.'},
 'stressTests':{'energyMinus15YieldPlus15KnownLoad_maxCoverage_percent':gen*.85/(known*1.15)*100,'energyCombinedStatus':'FAIL even at E=0','rain500mm_maxProduct_m3':.5*3100*.8*.95,'rain500mmStatus':'FAIL 1178 < 1500 before timing losses','dry120DaysRawNeed_m3':1500/.95/365*120,'dry120Status':'FAIL > 500 usable m3','cropIrrigationPlus50_total_m3':v('food-f-irrigation')*1.5+v('food-f-native'),'cropIrrigationStatus':'FAIL 210 > 150 allocated; extra 60 not claimed supplied','extra2tReject_diversion_percent':(reuse+recovered-2)/generated*100,'extra2tRejectStatus':'FAIL < 92','recyclingMinus5Percent_diversion_percent':(reuse+recovered*.95)/generated*100},
 'notPerformed':['Official DTDL parser','Azure import','Hourly energy or daily multi-year water simulation','Surveyed layout and construction logistics','Water quality, soil or crop validation','Cost, carbon, nutrient and complete physical balances'],
 'overall':'HONEST FIRST INTEGRATED RESULT: shared tank and land accounting reconcile; shared excavation assumption FAILS; targets are conditional or incomplete and stress failures remain.'}
print(json.dumps(result,indent=2))
