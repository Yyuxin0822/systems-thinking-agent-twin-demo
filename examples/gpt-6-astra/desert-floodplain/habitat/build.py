"""Reproduce the frozen conceptual first-pass export using only Python stdlib."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
P = 'b09-floodplain-'
PERIOD = 'Establishment year Y1; 365 days from first planting; opening immediately before planting'
def write(name, data):
    (ROOT/name).write_text(json.dumps(data, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
models = json.loads((ROOT/'model.json').read_text(encoding='utf-8'))
twins=[]; rels=[]; records={}; stocks={}; flowids={}
units={'habitat':{'flowUnit':'plant/Y1','stockUnit':'plant','flowToStockFactor':1.0},'water':{'flowUnit':'m3/Y1','stockUnit':'m3','flowToStockFactor':1.0},'salt':{'flowUnit':'kg/Y1','stockUnit':'kg','flowToStockFactor':1.0}}
def asset(i,label,role,system,on=True):
    t={'$dtId':P+i,'$metadata':{'$model':'dtmi:com:example:'+role+'Twin;2'},'name':label,'displayName':label,'system':system,'stock':{}}
    twins.append(t)
    if on and i!='site': relationship('contains-'+i,'site',i,'spatiallyContains')
    return t
def relationship(i,src,dst,kind,**props):
    r={'$relationshipId':P+i,'$sourceId':P+src,'$targetId':P+dst,'$relationshipName':kind,**props};rels.append(r);return r
def stock(t,i,label,a,b,sys,basis):
    key=P+i; r={'quantityName':label,'displayName':label,'opening':float(a),'closing':float(b),'unit':units[sys]['stockUnit']};t['stock'][key]=r;stocks[key]=True
    records[key]={'kind':'stock','asset':t['$dtId'],'system':sys,**r,'period':PERIOD,'basis':basis,'status':'scenario assumption, not measured'}
def flow(i,src,dst,label,v,sys,basis):
    key=P+i;r={'quantityName':label,'displayName':label,'value':float(v),'unit':units[sys]['flowUnit']}
    relationship('rel-'+i,src,dst,'flowsTo',name=label,system=sys,flow={key:r});flowids[key]=True
    records[key]={'kind':'flow','source':P+src,'destination':P+dst,'system':sys,**r,'period':PERIOD,'basis':basis,'status':'scenario assumption, not measured'}
def exchange(i,assetid,label,v,sys,direction,basis):
    r=relationship(i,'boundary',assetid,'boundaryExchange',direction=direction,system=sys,quantityName=label,displayName=label,value=float(v),unit=units[sys]['flowUnit'])
    records[r['$relationshipId']]={'kind':'boundaryExchange','asset':P+assetid,'period':PERIOD,'basis':basis,'status':'scenario assumption, not measured',**{k:v for k,v in r.items() if not k.startswith('$')}}
site=asset('site','Floodplain habitat site','Process','habitat')
asset('nursery','Regional native nursery','Input','habitat',False)
asset('supply','External water works','Input','water',False)
irrigation=asset('irrigation','Tank and drip network','Process','water')
stock(irrigation,'tank-water','Tank water',1500,1500,'water','Assumed tank half full at both census endpoints; capacity is separately 3000 m3')
stock(irrigation,'tank-salt','Tank dissolved salt',750,750,'salt','Assumed tank water at feed TDS 0.5 kg/m3 at both endpoints')
asset('receiver','Licensed drain receiver','Output','water',False)
dead=asset('dead','Dead planted remains','Output','habitat')
buffer=asset('buffer','Corridor and access land','Process','water')
zones=[dict(id='lower',label='Lower riparian benches',ha=60,n=60000,p=.94,ir=420000,et=432000,dr=48000),dict(id='middle',label='Middle saline terraces',ha=50,n=50000,p=.88,ir=275000,et=292500,dr=32500),dict(id='upper',label='Upper saline terraces',ha=20,n=20000,p=.80,ir=100000,et=108000,dr=12000)]
total_dead=0
for z in zones:
    t=asset(z['id'],z['label'],'Process','habitat'); n=z['n']; live=round(n*z['p']); deaths=n-live; total_dead+=deaths
    z.update(survivors=live,deaths=deaths,rain=z['ha']*1000,water_stock=z['ha']*1200,salt_open=z['ha']*2400)
    z['salt_close']=z['salt_open']+.5*z['ir']-2*z['dr']
    stock(t,'live-'+z['id'],'Living original plants',0,live,'habitat','Closing = installed cohort times assumed zone survival; no replacement counted')
    stock(t,'water-'+z['id'],'Root zone water',z['water_stock'],z['water_stock'],'water','Assume equal seasonal endpoints, 0.12 m water equivalent over entire zone')
    stock(t,'salt-'+z['id'],'Root zone dissolved salt',z['salt_open'],z['salt_close'],'salt','Opening = assumed root water times 2 kg/m3; closing = opening + irrigation salt - drainage salt; no ECe conversion')
    flow('plant-'+z['id'],'nursery',z['id'],'Original planting cohort',n,'habitat','1000 counted transplants/ha; no natural recruitment in denominator')
    flow('death-'+z['id'],z['id'],'dead','Dead original plants',deaths,'habitat','Transfer of dead individuals to the retained dead-remains assembly; not biomass mass or off-site movement')
    flow('irrigation-'+z['id'],'irrigation',z['id'],'Applied irrigation water',z['ir'],'water','Assumed allocated net irrigation')
    flow('salt-in-'+z['id'],'irrigation',z['id'],'Applied irrigation salt',.5*z['ir'],'salt','Assumed irrigation TDS 0.5 kg/m3')
    flow('drain-'+z['id'],z['id'],'receiver','Collected drainage',z['dr'],'water','Required captured drainage; receiver and capture not demonstrated')
    flow('salt-out-'+z['id'],z['id'],'receiver','Drainage dissolved salt',2*z['dr'],'salt','Conservative assumed mean drainage TDS 2 kg/m3; preferential paths possible; not mechanistic transport')
    exchange('rain-'+z['id'],z['id'],'Rainfall',z['rain'],'water','inflow','100 mm annual effective precipitation over zone; scenario, not local climatology')
    exchange('et-'+z['id'],z['id'],'Evapotranspiration',z['et'],'water','outflow','Assumed whole-zone ET; includes soil evaporation and plants')
stock(dead,'dead-stock','Dead original plants',0,total_dead,'habitat','Identifiable dead cohort retained within site at census; decomposition tracked as missing biomass accounting')
stock(buffer,'buffer-water','Corridor soil water',14400,14400,'water','0.12 m equivalent, 12 ha; equal seasonal endpoints assumed')
exchange('buffer-rain','buffer','Corridor rainfall',12000,'water','inflow','100 mm on 12 ha')
exchange('buffer-et','buffer','Corridor evapotranspiration',12000,'water','outflow','Equals rainfall in this no-groundwater corridor scenario')
net=sum(z['ir'] for z in zones); gross=net/.9; loss=gross-net
flow('supply-water','supply','irrigation','Imported irrigation water',gross,'water','90 percent conveyance and application delivery; not measured')
flow('supply-salt','supply','irrigation','Imported dissolved salt',gross*.5,'salt','Imported water times 0.5 kg/m3 TDS')
exchange('network-loss','irrigation','Conveyance water leakage',loss,'water','outflow','All 10 percent loss assumed liquid leakage leaving modeled site; not evaporative loss')
exchange('network-salt-loss','irrigation','Leakage dissolved salt',loss*.5,'salt','outflow','Liquid leakage at feed TDS; off-site receiving impact unresolved')
boundary={'$dtId':P+'boundary','$metadata':{'$model':'dtmi:com:example:SpatiotemporalBoundary;2'},'spaceExtent':'142 ha river floodplain; generic hot desert with saline soils and invasive salt cedar; location unspecified','period':PERIOD,'isEnvironment':True,'stockIds':stocks,'flowIds':flowids,'boundarySystemDefinition':{'habitat':units['habitat']}}
twins.append(boundary);relationship('bounded','site','boundary','boundedBy')
graph={'digitalTwinsFileInfo':{'fileVersion':'1.0.0'},'digitalTwinsModels':models,'digitalTwinsGraph':{'digitalTwins':twins,'relationships':rels}}
calc={'zones':zones,'area_ha':142,'planted_ha':130,'corridor_and_infrastructure_ha':12,'original_plants':130000,'surviving_original_plants':130000-total_dead,'deaths':total_dead,'survival_percent':100*(130000-total_dead)/130000,'target_percent':90,'target_count':117000,'shortfall_plants':117000-(130000-total_dead),'gross_irrigation_m3':gross,'net_irrigation_m3':net,'rainfall_m3':142000,'network_leakage_m3':loss,'et_m3':sum(z['et'] for z in zones)+12000,'drainage_m3':sum(z['dr'] for z in zones),'salt_stock_change_kg':sum(z['salt_close']-z['salt_open'] for z in zones),'peak_net_irrigation_m3_day':net*.7/120,'peak_gross_irrigation_m3_day':gross*.7/120,'sensitivity_survival_minus_5_points_percent':100*sum(z['n']*(z['p']-.05) for z in zones)/130000,'sensitivity_survival_plus_5_points_percent':100*sum(z['n']*min(1,z['p']+.05) for z in zones)/130000}
unresolved=[]
for i,assetid,sys,q,unit,reason in [
('flood','site','water','Flood inundation exchange','m3/Y1','No river hydrograph, topography or flood scour model; omitted, not assumed physically zero'),
('groundwater','site','water','Groundwater exchange','m3/Y1','Water-table depth and upward saline flux unknown; can reverse water and salt conclusions'),
('gw-salt','site','salt','Groundwater salt exchange','kg/Y1','Unquantified salt source'),
('baseline','site','habitat','Existing vegetation cohort','plant','No initial native or salt cedar census; first cohort survival excludes existing plants'),
('tamarix','site','biomass','Salt cedar removal biomass','kg/Y1','No cover, density or biomass survey; removal waste, salt and carbon budgets incomplete'),
('biomass','dead','biomass','Plant growth and decomposition','kg/Y1','Counts are not dry matter; no carbon or nutrient balance claimed'),
('power','irrigation','energy','Pumping electricity','kWh/Y1','Head and source location not known'),
('cost','site','cost','Capital and operating costs','currency','No jurisdiction, rates, contractor quotes or budget'),
('salt-solid','site','salt','Solid phase salt exchange','kg/Y1','Dissolution, precipitation and sorption absent; dissolved inventory alone is a provisional box model')]:
    unresolved.append({'id':P+'unknown-'+i,'asset':P+assetid,'direction':'unresolved','system':sys,'quantity':q,'unit':unit,'reason':reason})
ledger={'case':'Independent first-pass desert floodplain habitat design','prompt':'Design a habitat system that reaches 90% plant survival for a 142-hectare river floodplain with saline soils and invasive salt cedar, in a hot desert climate.','period':PERIOD,'boundary':'Site only; nursery, external water works and drain receiver outside; no external balance closure claimed','systemUnits':{'water':units['water'],'salt':units['salt']},'records':records,'assumptions':{'status':'All numerical environmental and survival inputs are illustrative engineering assumptions, not field measurements or literature-calibrated coefficients','survival':'Alive original transplants at 365 days divided by all 130000 original transplants; replacement, recruitment and pre-existing plants excluded. Year 3 persistence unresolved.','planting_density_per_ha':1000,'species':'Local provenance salt-tolerant shrubs and grasses on terraces; riparian trees only on suitable lower benches. Candidate palette must be checked for regional nativity and measured ECe/SAR. No plant suitability claim for an unspecified location.','no_double_counting':'Nursery plant inputs and dead-remains transfers use plant counts. Water and salt have separate systems and relationships. Stocks with different dimensions can share a physical twin; records identify their system.','salt':'Root water and initial concentration assumed. Fixed drainage concentration is a conservative scenario, not a soil transport simulation. TDS is not soil ECe.','first_result_preserved':True},'capacities':{'tank_and_network':{'tank_volume_m3':3000,'pump_capacity_m3_day':6000,'basis':'Conceptual sizing: peak season uses 70% of annual supply in 120 days; tank about half a peak day; outage resilience incomplete'},'land':{'lower_ha':60,'middle_ha':50,'upper_ha':20,'corridor_access_and_infrastructure_ha':12,'basis':'Proposed nonoverlapping allocation; GIS absent'},'drainage':{'annual_required_m3':calc['drainage_m3'],'design_status':'Not hydraulically sized; no unlicensed discharge proposed'}},'unresolved':unresolved,'schemaLimitations':['The schema has no capacities, field monitoring, uncertainty, land-area, survival probability or evidence properties; linked records and capacities in this ledger supply them.','Twin.system expresses the principal asset role; stock-system associations for supporting water and salt are recorded here.','Counts of plants track a cohort, not material mass; carbon, nutrients and biomass conservation are not demonstrated.'],'result':{'status':'FAIL for nominal 90% survival; UNVALIDATED for real-world survival','survival_percent':calc['survival_percent'],'shortfall_plants':calc['shortfall_plants'],'salt_balance':'Arithmetic closes under assumed flows, but soluble salt accumulates; long-term suitability fails to be demonstrated'},'evidence':[{'url':'https://research.fs.usda.gov/feis/species-reviews/tamspp','use':'Qualitative support for salinity disadvantage of many native plants, reinvasion management and revegetation after removal; does not supply survival probabilities.'},{'url':'https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph','use':'Current Explorer documentation checked: JSON export/import supported, models can be included, preview and Save required. No official parser or Azure import performed.'}]}
write('graph.json',graph);write('ledger.json',ledger);write('calculations.json',calc)
print(json.dumps(calc,indent=2))
