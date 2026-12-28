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
            record(fid,q);flowids.add(fid);assert q['value']>=0 and q['unit']=='MWh/year'
            l=ledger['quantities'][fid];assert l['source']==r['$sourceId'] and l['target']==r['$targetId'] and l['relationshipId']==rid
    if r['$relationshipName']=='boundaryExchange':
        q={k:r[k] for k in ['quantityName','displayName','value','unit']};record(rid,q)
        assert r['value']>=0 and r['unit']=='MWh/year'
        l=ledger['quantities'][rid];assert l['asset']==r['$targetId'] and l['direction']==r['direction']
def walk(node,ancestors=()):
    assert node not in ancestors,'containment cycle'
    descendants={node}
    for child in children.get(node,[]): descendants |= walk(child,ancestors+(node,))
    return descendants
P='campus-energy-'; inside=walk(P+'site')
for t in byid:walk(t)
boundary=byid[P+'boundary']
assert boundary['stockIds']=={sid:True for sid in stockids}
assert boundary['flowIds']=={fid:True for fid in flowids}
assert boundary['boundarySystemDefinition']=={'energy':{'flowUnit':'MWh/year','stockUnit':'MWh','flowToStockFactor':1.0}}
assert set(qseen)==set(ledger['quantities'])
assert {k for k,v in ledger['assets'].items() if v['boundaryStatus']=='inside'}==inside
assert P+'grid' not in inside
assert sum(r['$relationshipName']=='boundedBy' and r['$sourceId']==P+'site' and r['$targetId']==P+'boundary' for r in rels)==1
for r in rels:
    if 'flow' in r:assert r['$sourceId'] in inside or r['$targetId'] in inside
    if r['$relationshipName']=='boundaryExchange':assert r['$sourceId']==P+'boundary' and r['$targetId'] in inside
def val(key):return qseen[P+'f-'+key]['value']
def ex(key):return qseen[P+'x-'+key]['value']
pv=val('roof-pv')+val('canopy-pv')
assert pv==400*1250/1000
for k in ['roof-pv','canopy-pv']:
    assert ex(k+'-sun')==1000*1600/1000
    assert val(k)==ex(k+'-sun')*.20*.78125
building=sum(val(k+'-use') for k in ['hvac','lights','plugs','dhw','lifts','controls'])
enduses=building+val('grounds-use')
battloss=ex('battery-loss')+ex('battery-aux-heat')
use=enduses+battloss+ex('cable-loss')
assert val('discharge')==val('charge')*.90
residuals={k:0.0 for k in sorted(inside)}
for r in rels:
    if 'flow' in r:
        v=sum(q['value'] for q in r['flow'].values())
        if r['$sourceId'] in inside:residuals[r['$sourceId']]-=v
        if r['$targetId'] in inside:residuals[r['$targetId']]+=v
    if r['$relationshipName']=='boundaryExchange':residuals[r['$targetId']]+=r['value']*(1 if r['direction']=='inflow' else -1)
for t in twins:
    if t['$dtId'] in inside:
        for q in t.get('stock',{}).values():residuals[t['$dtId']]-=q['closing']-q['opening']
for k in ['roof-pv','canopy-pv','bus','battery']:assert abs(residuals[P+k])<1e-9
assert abs(pv+val('import')-val('export')-use)<1e-9
assert abs(sum(residuals.values())-enduses)<1e-9
s=ledger['assumptions']['spatial']
assert s['parcel_m2']==sum(s[k] for k in ['buildingFootprint_m2','canopyGround_m2','batteryElectricalCompound_m2','uncoveredAccessAndLandscape_m2'])
assert s['roofGross_m2']==s['roofPVAllocation_m2']+s['roofRemaining_m2']
assert s['roofPVModule_m2']<=s['roofPVAllocation_m2'] and s['canopyPVModule_m2']<=s['canopyGround_m2']
result={'localStructuralChecks':'PASS: JSON, model inclusion, exact/inherited properties and types, endpoints, relationship types, unique IDs, finite quantities, labels, map structures, boundary selections, containment cycles, units and ledger agreement',
 'counts':{'models':len(model),'twins':len(twins),'relationships':len(rels),'quantityRecords':len(qseen),'stocks':len(stockids),'flows':len(flowids),'boundaryExchanges':sum(r['$relationshipName']=='boundaryExchange' for r in rels)},
 'annualResults':{'PV_AC_MWh':pv,'buildingUse_MWh':building,'groundsUse_MWh':val('grounds-use'),'batteryConversionAndAuxiliary_MWh':battloss,'distributionLoss_MWh':ex('cable-loss'),'siteUse_MWh':use,'targetGeneration_MWh':1.05*use,'generationFraction':pv/use,'surplusAboveTarget_MWh':pv-1.05*use,'gridImport_MWh':val('import'),'gridExport_MWh':val('export'),'netExport_MWh':val('export')-val('import'),'buildingEUI_kWh_m2':building*1000/3400,'minimumYieldForTarget_kWh_kWp':1.05*use*1000/400},
 'sensitivity':{'PV_minus15percent_ratio':pv*.85/use,'use_plus15percent_ratio':pv/(use*1.15),'combined_ratio':pv*.85/(use*1.15),'combinedTargetPass':pv*.85>=1.05*use*1.15,'interpretation':'Illustrative perturbations, not confidence intervals; dispatch not recalculated'},
 'balanceChecks':{'annualElectricalAccounting':'PASS under stated budgets and illustrative dispatch','PVConversionBatteryAndBus':'PASS under assumptions; residuals below 1e-9 MWh','physicalAssetResiduals_MWh':residuals,'wholeBoundaryKnownFlowResidual_MWh':sum(residuals.values()),'fullThermodynamicClosure':'INCOMPLETE: terminal end-use heat/work and ambient exchanges, building thermal stocks unresolved; 345 MWh of known electrical input terminates at loads, not a claimed conservation violation','containers':'Zero represented transfer is not evidence of a complete building/site balance'},
 'spatialCheck':'PASS conceptual allocation only; roof survey and layout not validated',
 'notPerformed':['Official DTDL parser','Azure Digital Twins import','PVWatts/weather simulation','Hourly dispatch/peak capacity/resilience simulation','EnergyPlus/thermal simulation','Structural and fire review','Interconnection approval','Cost and lifecycle carbon assessment'],
 'overall':'Conditional modeled annual KPI PASS; real-world target achievement remains UNVERIFIED; combined downside case FAILS'}
print(json.dumps(result,indent=2))
