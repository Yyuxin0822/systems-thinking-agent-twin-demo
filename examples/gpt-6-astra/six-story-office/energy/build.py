import json, pathlib, math
P=pathlib.Path(__file__).resolve().parent
PREFIX='office-energy-'
def id(s): return PREFIX+s
period='Representative 8760-hour operating year; opening t=0, closing t=8760 h'
models=json.loads((P/'model.json').read_text(encoding='utf-8'))
twins=[]; rels=[]; quantities={}; assets={}
def asset(key,label,role,description,capacity=None,offsite=False):
 t={'$dtId':id(key),'$metadata':{'$model':'dtmi:com:example:'+role+'Twin;2'},'name':description,'displayName':label,'system':'energy','stock':{}}
 twins.append(t); assets[id(key)]={'description':description,'boundaryStatus':'outside' if offsite else 'inside','capacity':capacity,'role':role}; return t
site=asset('site','Office site','Process','940 square metre office site and six-story building assembly')
roof=asset('roof','Roof solar','Input','Roof photovoltaic array with dedicated inverter assembly',{'moduleArea_m2':600,'dc_kWp':132,'inverter_kWac':120})
facade=asset('facade','Facade solar','Input','Facade photovoltaic array with dedicated inverter assembly',{'moduleArea_m2':500,'dc_kWp':110,'inverter_kWac':100})
bus=asset('bus','Main switchboard','Process','Main electrical switchboard and revenue meter assembly')
battery=asset('battery','Battery','Process','Lithium iron phosphate battery and bidirectional converter',{'nominalEnergy_MWh':0.1,'usableEnergy_MWh':0.08,'power_kW':50})
grid=asset('grid','Utility grid','Input','External electricity distribution network',offsite=True)
loads=[('lights','LED lighting',24),('plugs','Office equipment',57.6),('fans','Ventilation fans',19.2),('heating','Space heat pumps',48),('cooling','Cooling equipment',14.4),('dhw','Hot water heat pumps',9.6),('lifts','Elevators',9.6),('controls','Pumps and controls',9.6)]
for key,label,v in loads: asset(key,label,'Output',label+' assembly serving the 4800 square metre office')
stockid=id('stored-electricity')
battery['stock'][stockid]={'quantityName':'Electrochemical energy stored in battery','displayName':'Stored energy','opening':0.05,'closing':0.05,'unit':'MWh'}
quantities[stockid]={'kind':'stock',**battery['stock'][stockid],'asset':id('battery'),'period':period,'basis':'Assumed periodic operating state, not a simulated dispatch result'}
def flow(key,source,target,label,v,basis):
 fid=id('flow-'+key); rid=id('rel-'+key)
 q={'quantityName':label,'displayName':label[:30],'value':v,'unit':'MWh/year'}
 rels.append({'$relationshipId':rid,'$sourceId':id(source),'$targetId':id(target),'$relationshipName':'flowsTo','name':label,'system':'energy','flow':{fid:q}})
 quantities[fid]={'kind':'flow',**q,'source':id(source),'destination':id(target),'period':period,'basis':basis}
def exchange(key,target,label,v,direction,basis):
 rid=id('exchange-'+key)
 r={'$relationshipId':rid,'$sourceId':id('boundary'),'$targetId':id(target),'$relationshipName':'boundaryExchange','direction':direction,'system':'energy','quantityName':label,'displayName':label[:30],'value':v,'unit':'MWh/year'}
 rels.append(r); quantities[rid]={'kind':'exchange','asset':id(target),'direction':direction,'quantityName':label,'displayName':label[:30],'value':v,'unit':'MWh/year','period':period,'basis':basis}
flow('roof','roof','bus','Roof AC generation',138.6,'132 kWp x 1050 kWh/kWp/year /1000; assumed net AC yield')
flow('facade','facade','bus','Facade AC generation',71.5,'110 kWp x 650 kWh/kWp/year /1000; assumed net AC yield')
flow('import','grid','bus','Grid import',70,'Illustrative annual dispatch assumption; no hourly simulation')
flow('export','bus','grid','Grid export',86.1,'Derived residual 210.1 +70 -192 -2')
flow('charge','bus','battery','Battery charge',20,'Assumed annual AC charge throughput')
flow('discharge','battery','bus','Battery discharge',18,'20 x 0.90 AC round-trip efficiency')
exchange('battery-loss','battery','Battery heat loss',2,'outflow','20 -18; annual periodic state')
for key,label,v in loads:
 flow(key,'bus',key,label+' input',v,'Design electricity budget; EUI component '+str(v/4.8)+' kWh/m2/year')
 exchange(key+'-conversion',key,label+' conversion',v,'outflow','Electrical energy converted to thermal/mechanical output; tracks electrical-origin energy only, not complete thermal balance')
exchange('roof-sun','roof','Roof solar irradiation',750,'inflow','600 m2 x1250 kWh/m2/year /1000 assumed plane-of-array irradiation')
exchange('roof-loss','roof','Roof rejected solar energy',611.4,'outflow','750-138.6: optical, thermal and electrical losses combined')
exchange('facade-sun','facade','Facade solar irradiation',387.5,'inflow','500 m2 x775 kWh/m2/year /1000 assumed weighted plane-of-array irradiation')
exchange('facade-loss','facade','Facade rejected solar energy',316,'outflow','387.5-71.5: optical, thermal and electrical losses combined')
boundary={'$dtId':id('boundary'),'$metadata':{'$model':'dtmi:com:example:SpatiotemporalBoundary;2'},'spaceExtent':'940 m2 site; 800 m2 assumed building footprint; six floors totalling 4800 m2; grid outside','period':period,'isEnvironment':True,'stockIds':{stockid:True},'flowIds':{k:True for k,v in quantities.items() if v['kind']=='flow'},'boundarySystemDefinition':{'energy':{'flowUnit':'MWh/year','stockUnit':'MWh','flowToStockFactor':1}}}
twins.append(boundary)
rels.append({'$relationshipId':id('bounded-site'),'$sourceId':id('site'),'$targetId':id('boundary'),'$relationshipName':'boundedBy'})
for key in assets:
 if key not in [id('site'),id('grid')]: rels.append({'$relationshipId':id('contains-'+key),'$sourceId':id('site'),'$targetId':key,'$relationshipName':'spatiallyContains'})
graph={'digitalTwinsFileInfo':{'fileVersion':'1.0.0'},'digitalTwinsModels':models,'digitalTwinsGraph':{'digitalTwins':twins,'relationships':rels}}
unresolved=[]
for key in ['heating','cooling','dhw']:
 unresolved.append({'id':id('unknown-ambient-'+key),'asset':id(key),'direction':'inflow' if key!='cooling' else 'outflow','system':'energy','quantity':'Environmental and conditioned-space heat transfers','unit':'MWh/year','reason':'No weather file, thermal simulation or equipment performance curves; electrical budget does not resolve complete heat-pump thermodynamics','affectedCheck':'Full asset and building thermal balance incomplete'})
unresolved += [{'id':'site-weather','reason':'City, hemisphere, azimuths, shading and weather file unspecified; annual solar yield and EUI are design assumptions, not measured or simulated evidence.'},{'id':'dispatch','reason':'Hourly imports, exports, battery cycling, peak demand and export curtailment unresolved. Annual gross flows are illustrative.'},{'id':'structural','reason':'Roof loading, fire access, facade fixing, glazing/daylight, setbacks and grid interconnection require engineering review.'},{'id':'life-cycle','reason':'Embodied energy, capital cost, tariffs, replacement, fire safety and end-of-life quantities unresolved; outside operating-energy KPI.'},{'id':'stocks','reason':'Thermal and embodied-energy stocks not estimated; no fabricated zeros. Electrical balance assumes negligible annual change outside battery. Thermal balance incomplete.'}]
ledger={'case':'six-story-office/energy','designStatus':'First independent concept; conditional numerical target pass; feasibility not established','prompt':'Design an energy system that generates at least 105% of annual energy use on site for a six-story, 4,800 m² office building on a 940 m² site in a marine climate.','period':period,'systemUnits':{},'assets':assets,'quantities':quantities,'unresolved':unresolved,'schemaLimitations':['The agreed schema has no capacity, evidence or quantity timestamp fields; these are linked here by asset or quantity ID. No undeclared graph properties added.','Energy system pools joule-equivalent transfers; ledger distinguishes radiation, electricity and electrical-origin heat. Environmental heat is excluded from generation credit.'],'assumptions':{'climate':'Unspecified marine climate; no specific city selected','building':{'floorArea_m2':4800,'floors':6,'footprint_m2':800,'plan_m':[20,40],'height_m':24,'siteArea_m2':940,'remainingGround_m2':140,'grossFacadeArea_m2':2880},'roof':{'moduleArea_m2':600,'reservedArea_m2':200,'netYield_kWh_per_kWp_year':1050},'facade':{'moduleArea_m2':500,'netYield_kWh_per_kWp_year':650,'placement':'200 m2 equator-facing facade, 150 m2 east, 150 m2 west; 24 m height assumed'},'moduleEfficiency':0.22,'batteryRoundTripEfficiency':0.9,'loadEUI_kWh_per_m2_year':40,'operation':'All electric, efficient envelope, external shading, heat recovery ventilation, heat pumps, LED/daylight controls and controlled plug loads; no combustion or fuel imports'},'kpis':{'generation_MWh_year':210.1,'buildingUse_MWh_year':192,'batteryLoss_MWh_year':2,'totalUse_MWh_year':194,'requiredGeneration_MWh_year':203.7,'generationToUse_percent':210.1/194*100,'margin_MWh_year':6.4,'annualNetExport_MWh_year':16.1,'targetStatus':'conditional arithmetic pass'},'evidence':[{'url':'https://pvwatts.nlr.gov/docs/help_system_sysloss.php','use':'Methodology context only: system losses and inverter losses differ; NOT a source for assumed local yields. No PVWatts run performed.'},{'url':'https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph','use':'Current Explorer import/export workflow checked; model and graph import require an authorized Azure instance.'}]}
for name,obj in [('graph.json',graph),('ledger.json',ledger)]: (P/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps(ledger['kpis'],indent=2))
