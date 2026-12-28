import json, pathlib, math
P=pathlib.Path(__file__).parent
model=json.loads((P/'model.json').read_text(encoding='utf-8-sig'))
(P/'model.json').write_text(json.dumps(model,indent=2)+'\n',encoding='utf-8')
prefix='rgw_'
twins=[]; rel=[]; quantities={}; stocks={}; assets={}
period='Representative steady-state operating year, 365 days; opening day 0, closing day 365; excludes commissioning'
def asset(i,label,role,inside=True,system='waste'):
 id=prefix+i; assets[id]={'location':'inside' if inside else 'outside','role':role}
 twins.append({'$dtId':id,'$metadata':{'$model':'dtmi:com:example:'+role+'Twin;2'},'name':label,'displayName':label,'system':system,'stock':{}})
 return id
site=asset('site','Rooftop garden','Process')
cafes=[asset('cafe'+str(i),'Cafe '+str(i)+' kitchen','Input',False) for i in range(1,4)]
recv=asset('receiving','Sealed receiving bins','Process')
bulk=asset('bulking','Dry bulking store','Process')
plant=asset('plant','Compost vessel assembly','Process')
product=asset('product','Finished compost bins','Output')
supplier=asset('supplier','Bulking supplier depot','Input',False)
nursery=asset('nursery','Compost recipient nursery','Output',False)
grid=asset('grid','Building electrical panel','Input',False,'electricity')
boundary=prefix+'boundary'
def link(s,t,n,**properties):
 r={'$relationshipId':prefix+'r'+str(len(rel)+1),'$sourceId':s,'$targetId':t,'$relationshipName':n,**properties};rel.append(r);return r
link(site,boundary,'boundedBy')
for t in [recv,bulk,plant,product]:link(site,t,'spatiallyContains')
def stock(a,k,label,val):
 id=prefix+k; rec={'quantityName':label,'displayName':label,'opening':val,'closing':val,'unit':'kg'}
 next(t for t in twins if t['$dtId']==a)['stock'][id]=rec
 stocks[id]={'asset':a,**rec,'system':'waste','period':period,'basis':'Assumed representative circulating inventory, not capacity','boundaryStatus':'inside'}
stock(recv,'s_receiving','Food in receiving bins',20)
stock(bulk,'s_bulk','Stored bulking material',150)
stock(plant,'s_process','Composting mixture',900)
stock(product,'s_product','Stored finished compost',100)
def flow(s,t,k,label,v,system='waste',unit='kg/year'):
 id=prefix+k; q={'quantityName':label,'displayName':label,'value':v,'unit':unit}
 r=link(s,t,'flowsTo',name=label,system=system,flow={id:q})
 quantities[id]={'source':s,'target':t,**q,'system':system,'period':period,'kind':'flow','relationshipId':r['$relationshipId'],'basis':'Design assumption or calculation; see calculations.md'}
for i,c in enumerate(cafes):flow(c,recv,'f_cafe'+str(i+1),'Source-separated food',4700/3)
flow(recv,plant,'f_food','Accepted food scraps',4700)
flow(supplier,bulk,'f_bulk_import','Dry bulking delivery',2350)
flow(bulk,plant,'f_bulk_feed','Bulking to compost',2350)
food=4700; bulking=2350; dry=food*.25+bulking*.8; water=food*.75+bulking*.2
oxidized=dry*.4; oxygen=oxidized*32/30; co2=oxidized*44/30; metabolic=oxidized*18/30; retained=dry-oxidized; compost=retained/.6; evap=water+metabolic-compost*.4
flow(plant,product,'f_compost','Cured compost',compost)
flow(product,nursery,'f_export','Compost for beneficial use',compost)
flow(grid,plant,'f_power','Composter electricity',240,'electricity','kWh/year')
def exchange(k,label,v,direction):
 id=prefix+k
 r={'$relationshipId':id,'$sourceId':boundary,'$targetId':plant,'$relationshipName':'boundaryExchange','direction':direction,'system':'waste','quantityName':label,'displayName':label,'value':v,'unit':'kg/year'}
 rel.append(r);quantities[id]={'asset':plant,'direction':direction,'system':'waste','quantityName':label,'displayName':label,'value':v,'unit':'kg/year','period':period,'kind':'boundaryExchange','basis':'Idealized CH2O oxidation; calculated, not measured'}
exchange('x_oxygen','Consumed atmospheric oxygen',oxygen,'inflow')
exchange('x_co2','Biogenic carbon dioxide',co2,'outflow')
exchange('x_vapor','Net water vapor',evap,'outflow')
twins.append({'$dtId':boundary,'$metadata':{'$model':'dtmi:com:example:SpatiotemporalBoundary;2'},'spaceExtent':'560 m2 rooftop garden; 58 m2 covered waste installation inside roof; cafes, supplier, electrical panel and nursery outside','period':period,'isEnvironment':True,'stockIds':{k:True for k in stocks},'flowIds':{k:True for k,v in quantities.items() if v['kind']=='flow'},'boundarySystemDefinition':{'waste':{'flowUnit':'kg/year','stockUnit':'kg','flowToStockFactor':1}}})
graph={'digitalTwinsFileInfo':{'fileVersion':'1.0.0'},'digitalTwinsModels':model,'digitalTwinsGraph':{'digitalTwins':twins,'relationships':rel}}
unknown=[]
def unresolved(id,a,direction,system,q,unit,reason):unknown.append({'id':prefix+id,'asset':a,'direction':direction,'system':system,'quantity':q,'unit':unit,'reason':reason})
unresolved('u_wash',recv,'inflow','water','Wash water','m3/year','Cleaning schedule and local sanitary arrangements unknown; water balance incomplete')
unresolved('u_effluent',recv,'outflow','water','Bin wash effluent','m3/year','Must collect and discharge only to approved sanitary route; destination unverified')
unresolved('u_heat',plant,'outflow','heat','Reaction and electrical heat','kWh/year','No thermal model; heat balance and humid-season drying performance untested')
unresolved('u_tracegas',plant,'outflow','waste','Methane, ammonia and nitrous oxide','kg/year','Omitted from idealized reaction; actual gas and elemental balances incomplete')
unresolved('u_drain',plant,'outflow','waste','Net leachate export','kg/year','Design retains and recirculates drainage internally; actual surplus unmeasured; closed process mass balance conditional')
unresolved('u_cafe',cafes[0],'inflow','waste','Cafe upstream food and inventory','kg/year','All three cafes outside boundary; food procurement and stock balances excluded')
unresolved('u_nutrients',plant,'outflow','waste','Carbon nitrogen phosphorus and salts','kg/year','Feed and compost assays absent; C:N and nutrient balance cannot be validated')
unresolved('u_roof',site,'not_applicable','waste','Permissible roof loads','kg/m2','Structural drawings and load capacity not supplied; localized loads and wind restraint require engineering')
unresolved('u_quality',product,'outflow','waste','Acceptable mature compost','kg/year','Modeled total product is 3055 kg/year but usable fraction unverified; nursery acceptance and quality tests absent')
unresolved('u_cost',site,'not_applicable','finance','Annual operating and capital costs','currency/year','No jurisdiction, equipment quotes, transport route, labor rate or budget provided')
ledger={'design':'Independent rooftop garden waste benchmark','prompt':'Design a waste system that diverts 4.7 t/year of food waste from landfill for a 560 m² rooftop garden that receives food waste from three local cafes, in a humid subtropical climate.','period':period,'assets':assets,'stocks':stocks,'quantities':quantities,'systemUnits':{'electricity':{'flowUnit':'kWh/year','stockUnit':'kWh','flowToStockFactor':1},'water':{'flowUnit':'m3/year','stockUnit':'m3','flowToStockFactor':1},'heat':{'flowUnit':'kWh/year','stockUnit':'kWh','flowToStockFactor':1}},'capacities':{'roofArea_m2':560,'facilityArea_m2':58,'remainingGardenArea_m2':502,'vessels':3,'vesselVolumeEach_m3':2,'totalGrossVolume_m3':6,'assumedBulkDensity_kg_m3':400,'nominalResidence_days':56,'peakFeedMultiplier':1.5,'volumeAllowanceFactor':1.3,'receivingCapacity_kg':100,'bulkingStoreCapacity_kg':400,'finishedStoreCapacity_kg':500,'materialOnlyMaximumLoad_kg':3400},'assumptions':{'foodWaterMassFraction':.75,'bulkingWaterMassFraction':.2,'dryMatterDestroyedFraction':.4,'productWaterMassFraction':.4,'oxidizedMaterialFormula':'CH2O surrogate, ignores ash and nitrogen chemistry','foodLandfillResidual_kg_year':0,'foodLandfillResidualBasis':'Conditional scenario assumption; not measured diversion','steadyState':True,'bulkingRatio_kg_per_kg_food':.5,'collection':'Daily sealed collection; reject contaminants at cafe; weighed net food 4700 kg/year','productDestination':'Proposed offsite nursery beneficial use; no agreement yet; no assumed roof soil incorporation'},'unresolved':unknown,'schemaLimitations':['Time, capacity, evidence and unresolved exchanges are linked in ledger because agreed DTDL does not provide these fields.','Material constituents and biochemical transformations are calculations, not extra transfers. They do not represent independently transferred stocks.'],'sources':[{'url':'https://archive.epa.gov/epawaste/nonhaz/municipal/web/pdf/chapter7.pdf','use':'General aerobic composting guidance: 50-60% moisture and initial C:N about 30; does not validate site yield, residence time or capacity.'},{'url':'https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer','use':'Explorer JSON graph import/export workflow checked; no actual Azure import.'}]}
for name,data in [('graph.json',graph),('ledger.json',ledger)]: (P/name).write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
