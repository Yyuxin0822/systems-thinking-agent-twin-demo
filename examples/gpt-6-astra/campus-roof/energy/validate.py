"""Local structural and numerical checks, not an official DTDL parser."""
import json, math
from pathlib import Path
from calculate import calculate
ROOT=Path(__file__).resolve().parent
def main():
    read=lambda f: json.loads((ROOT/f).read_text(encoding='utf-8'))
    graph,model,ledger,calc=map(read,['graph.json','model.json','ledger.json','calculations.json'])
    assert calc==calculate()==ledger['results']
    assert graph['digitalTwinsModels']==model
    assert graph['digitalTwinsFileInfo']=={'fileVersion':'1.0.0'}
    models={m['@id']:m for m in model}; schemas={}
    for m in model:
        assert m['@context']=='dtmi:dtdl:context;2'
        for s in m.get('schemas',[]): schemas[s['@id']]=s
    def contents(mid):
        m=models[mid]
        return (contents(m['extends']) if 'extends' in m else [])+m.get('contents',[])
    def check(value,schema):
        if isinstance(schema,str):
            if schema in schemas: return check(value,schemas[schema])
            if schema=='string': assert isinstance(value,str)
            elif schema=='boolean': assert isinstance(value,bool)
            elif schema=='double': assert type(value) in [float,int] and math.isfinite(value)
            else: raise AssertionError(schema)
        elif schema['@type']=='Map':
            assert isinstance(value,dict)
            for k,v in value.items(): check(k,schema['mapKey']['schema']);check(v,schema['mapValue']['schema'])
        elif schema['@type']=='Object':
            assert set(value)=={f['name'] for f in schema['fields']}
            for f in schema['fields']: check(value[f['name']],f['schema'])
        elif schema['@type']=='Enum': assert value in [v['enumValue'] for v in schema['enumValues']]
        else: raise AssertionError(schema)
    ts=graph['digitalTwinsGraph']['digitalTwins'];rs=graph['digitalTwinsGraph']['relationships']
    twins={t['$dtId']:t for t in ts};assert len(twins)==len(ts)
    assert len({r['$relationshipId'] for r in rs})==len(rs)
    stocks={};flows={};exchanges={};edges={}
    def label(value): assert 1<=len(value)<=30
    for t in ts:
        mid=t['$metadata']['$model'];assert mid in models
        props={c['name']:c for c in contents(mid) if c['@type']=='Property'}
        assert set(t)-{'$dtId','$metadata'}==set(props)
        for k,p in props.items(): check(t[k],p['schema'])
        if 'displayName' in t: label(t['displayName'])
        for k,s in t.get('stock',{}).items():
            assert k not in stocks;stocks[k]=s;label(s['displayName'])
            assert all(ledger['quantities'][k][p]==v for p,v in s.items())
    boundaries=[t for t in ts if t['$metadata']['$model'].endswith('SpatiotemporalBoundary;2')]
    assert len(boundaries)==1;b=boundaries[0]
    for r in rs:
        assert r['$sourceId'] in twins and r['$targetId'] in twins
        source,target=twins[r['$sourceId']],twins[r['$targetId']]
        defs={c['name']:c for c in contents(source['$metadata']['$model']) if c['@type']=='Relationship'}
        d=defs[r['$relationshipName']]
        target_model=target['$metadata']['$model']
        assert target_model==d['target'] or models[target_model].get('extends')==d['target']
        props={p['name']:p for p in d.get('properties',[])}
        assert set(r)-{'$relationshipId','$sourceId','$targetId','$relationshipName'}==set(props)
        for k,p in props.items(): check(r[k],p['schema'])
        for fid,f in r.get('flow',{}).items():
            assert fid not in flows and fid not in stocks;flows[fid]=f;label(f['displayName'])
            assert f['value']>=0
            assert r['system']=='energy' and f['unit']=='kWh/year'
            assert all(ledger['quantities'][fid][k]==v for k,v in f.items())
        if r['$relationshipName']=='boundaryExchange':
            assert r['$sourceId']==b['$dtId'];label(r['displayName']);assert r['value']>=0
            exchanges[r['$relationshipId']]=r
            assert r['system']=='energy' and r['unit']=='kWh/year'
            assert all(ledger['quantities'][r['$relationshipId']][k]==r[k] for k in props)
        if r['$relationshipName']=='spatiallyContains': edges.setdefault(r['$sourceId'],[]).append(r['$targetId'])
    def visit(node,path):
        assert node not in path
        for nxt in edges.get(node,[]):visit(nxt,path+[node])
    for node in edges:visit(node,[])
    assert set(b['stockIds'])==set(stocks) and all(b['stockIds'].values())
    assert set(b['flowIds'])==set(flows) and all(b['flowIds'].values())
    assert set(b['boundarySystemDefinition'])=={'energy'}
    assert b['boundarySystemDefinition']['energy']=={'flowUnit':'kWh/year','stockUnit':'kWh','flowToStockFactor':1.0}
    for sid,s in stocks.items():
        assert s['unit']==('kWh' if ledger['quantities'][sid]['system']=='energy' else 'kg')
    assert set(ledger['quantities'])==set(stocks)|set(flows)|set(exchanges)
    inside={t for t in twins if not t.endswith(('-grid','-boundary'))}
    balances={}
    for scenario in ['baseline','proposal']:
        balance={t:0.0 for t in inside}; boundary_net=0.0
        for r in rs:
            if r['$relationshipName']=='flowsTo':
                fid,f=next(iter(r['flow'].items()))
                if ledger['quantities'][fid]['scenario']!=scenario:continue
                v=f['value'];a=r['$sourceId'];z=r['$targetId']
                if a in inside:balance[a]-=v
                if z in inside:balance[z]+=v
                if a not in inside and z in inside:boundary_net+=v
                if a in inside and z not in inside:boundary_net-=v
            elif r['$relationshipName']=='boundaryExchange' and ledger['quantities'][r['$relationshipId']]['scenario']==scenario:
                v=r['value']*(1 if r['direction']=='inflow' else -1)
                balance[r['$targetId']]+=v;boundary_net+=v
        for t in inside:
            if twins[t]['system']=='energy':
                delta=sum(s['closing']-s['opening'] for s in twins[t]['stock'].values())
                assert abs(balance[t]-delta)<1e-7
        assert abs(boundary_net)<1e-7
        balances[scenario]={'asset_energy_residuals_kWh':balance,'boundary_energy_residual_kWh':boundary_net}
        electricity=sum(f['value'] for fid,f in flows.items() if ledger['quantities'][fid]['scenario']==scenario and ledger['quantities'][fid]['carrier']=='electricity')
        assert abs(electricity-calc[scenario]['electricity_kWh'])<1e-8
    for s in stocks.values():assert s['opening']==s['closing']
    report={'local_checks':'PASS','official_DTDL_parser':'not run','Azure_import':'not run','weather_simulation':'not run','site_target':'unresolved; conditional arithmetic pass only',
        'counts':{'twins':len(ts),'relationships':len(rs),'stock_entries':len(stocks),'flow_entries':len(flows),'boundary_exchanges':len(exchanges)},'balances':balances,
        'checks':['JSON syntax and finite numbers','Exact bundled model references and inherited property types','No undeclared properties; map structures','Labels 1-30 characters','Unique IDs and valid relationship endpoints and target types','No containment cycles','Exact boundary stock and flow selection','Ledger/graph/calculation agreement','Each scenario energy balance and periodic stock change','Material stock constant over operational year','One requested-system definition','KPI arithmetic reproduced'],
        'incomplete':['Site weather and as-built U validation','Full radiative and hygrothermal balance','Off-site grid generation and primary energy','Embodied materials and installation energy','Structural, fire, fastening, drainage and moisture design','Economic and social evidence','Azure service validation']}
    print(json.dumps(report,indent=2))
    return report
if __name__=='__main__': main()
