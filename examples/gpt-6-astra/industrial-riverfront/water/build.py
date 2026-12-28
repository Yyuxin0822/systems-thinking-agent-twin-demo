"""Reproduce the first planning result using only Python's standard library."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
P='irw-'
period='Representative 24-hour dry-weather design day; opening t=0 h, closing t=24 h'
models=json.loads((ROOT/'model.json').read_text(encoding='utf-8'))
twins=[]; rels=[]; records={}; assets={}; reactions=[]
def save(name,data):
    (ROOT/name).write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
def asset(i,label,role,on,details):
    t={'$dtId':P+i,'$metadata':{'$model':f'dtmi:com:example:{role}Twin;2'},'name':details,'displayName':label,'system':'water','stock':{}}
    twins.append(t); assets[P+i]={'onSite':on,'role':role,'description':details}; return t
def rel(a,b,typ,**props):
    r={'$relationshipId':P+'r'+str(len(rels)+1),'$sourceId':P+a,'$targetId':P+b,'$relationshipName':typ,**props}; rels.append(r); return r
def stock(t,system,label,opening,closing,unit,note):
    i=P+'s'+str(len(records)+1)
    v={'quantityName':system+' inventory','displayName':label,'opening':opening,'closing':closing,'unit':unit}
    t['stock'][i]=v
    records[i]={'kind':'stock','asset':t['$dtId'],'system':system,**v,'period':period,'basis':note}
def flow(a,b,system,value,unit,label,note):
    i=P+'f'+str(len(records)+1)
    v={'quantityName':system+' transfer','displayName':label,'value':value,'unit':unit}
    r=rel(a,b,'flowsTo',name=system+' transfer',system=system,flow={i:v})
    records[i]={'kind':'flow','source':P+a,'target':P+b,'relationship':r['$relationshipId'],'system':system,**v,'period':period,'basis':note}
def exchange(a,system,value,unit,label,note):
    r=rel('boundary',a,'boundaryExchange',direction='inflow' if system=='oxygen' else 'outflow',system=system,quantityName=system+' environmental transfer',displayName=label,value=value,unit=unit)
    records[r['$relationshipId']]={'kind':'exchange','asset':P+a,**{k:v for k,v in r.items() if not k.startswith('$')},'period':period,'basis':note}
def reaction(a,system,value,note):
    reactions.append({'id':P+'rx'+str(len(reactions)+1),'asset':P+a,'system':system,'displayName':system+' reaction','sink':value,'unit':'kg/day','period':period,'basis':note})

site=asset('site','Riverfront site','Process',True,'Proposed 14-hectare former industrial riverfront site assembly')
river=asset('river-intake','River intake reach','Input',False,'Upstream river reach supplying pumped abstraction; no river inventory estimated')
plant=asset('plant','Treatment plant','Process',True,'Covered screen, equalization, coagulation-lamella, aerated biofilter, granular carbon and UV assembly')
wet=asset('wetland','Lined wetland','Process',True,'8000 m2 lined subsurface polishing wetland with replaceable phosphorus media and outlet aeration')
basin=asset('basin','Verification basin','Process',True,'Covered 120 m3 verification and isolation basin with sensors and controlled discharge')
waste=asset('sludge','Sludge buffer','Process',True,'Covered 48 m3 mixed sludge/backwash holding tank, daily 24 m3 export')
receiving=asset('receiving','Receiving river reach','Output',False,'Downstream river receiving treated water, only released after quality verification')
hauler=asset('hauler','Waste tanker','Output',False,'Off-site licensed liquid residuals tanker and treatment dependency; acceptance unconfirmed')
grid=asset('grid','Grid connection','Input',False,'Off-site electricity connection supplying plant and wetland equipment')
for x in ['plant','wetland','basin','sludge']: rel('site',x,'spatiallyContains')
rel('site','boundary','boundedBy')

Q=2400.; Qs=24.; Qp=Q-Qs; ET=36.; Qo=Qp-ET
# Concentrations are explicit hypotheses, not measured data or calibrated predictions.
Cin={'cod':40.,'nitrogen':3.,'phosphorus':.4,'ammonia_n':2.,'oxygen':2.}
Cp={'cod':14.,'nitrogen':2.8,'phosphorus':.14,'ammonia_n':.4,'oxygen':6.}
Li={s:Q*c/1000 for s,c in Cin.items()}; Lp={s:Qp*c/1000 for s,c in Cp.items()}
Lo={'cod':Qo*12/1000,'nitrogen':Lp['nitrogen'],'phosphorus':Lp['phosphorus']*.8,'ammonia_n':Qo*.35/1000,'oxygen':Qo*6.5/1000}
Ls={'cod':12.,'nitrogen':Li['nitrogen']-Lp['nitrogen'],'phosphorus':Li['phosphorus']-Lp['phosphorus'],'ammonia_n':.048,'oxygen':.048}
plant_nitr=Li['ammonia_n']-Lp['ammonia_n']-Ls['ammonia_n']
wet_nitr=Lp['ammonia_n']-Lo['ammonia_n']
plant_cod=Li['cod']-Lp['cod']-Ls['cod']; wet_cod=Lp['cod']-Lo['cod']
plant_o2=plant_cod+4.57*plant_nitr+Lp['oxygen']+Ls['oxygen']-Li['oxygen']
wet_o2=wet_cod+4.57*wet_nitr+Lo['oxygen']-Lp['oxygen']
for a,b,v in [('river-intake','plant',Q),('plant','wetland',Qp),('plant','sludge',Qs),('wetland','basin',Qo),('basin','receiving',Qo),('sludge','hauler',Qs)]:
    flow(a,b,'water',v,'m3/day','Water', 'Hydraulic design-day accounting; no dilution water or external backwash water')
exchange('wetland','water',ET,'m3/day','Evapotranspiration','Assumed dry-day net ET: 4.5 mm/day x 8000 m2; no rain on this day')
for s in Cin:
    for a,b,v in [('river-intake','plant',Li[s]),('plant','wetland',Lp[s]),('plant','sludge',Ls[s]),('wetland','basin',Lo[s]),('basin','receiving',Lo[s]),('sludge','hauler',Ls[s])]:
        flow(a,b,s,v,'kg/day',s.replace('_',' ').title(),'Load = water flow x assumed concentration / 1000; see calculations.json. COD is oxygen-demand equivalent; ammonia is a subset of total N.')
exchange('plant','oxygen',plant_o2,'kg/day','Absorbed oxygen','Atmospheric oxygen transfer required by COD-equivalent oxidation, nitrification and dissolved oxygen balance; not blower airflow')
exchange('wetland','oxygen',wet_o2,'kg/day','Absorbed oxygen','Required aeration transfer, including nitrification and final dissolved oxygen; performance unverified')
reaction('plant','cod',plant_cod,'COD-equivalent destruction; not carbon mass exported to atmosphere')
reaction('wetland','cod',wet_cod,'COD-equivalent destruction; nonconservative analytical quantity')
reaction('plant','ammonia_n',plant_nitr,'Conversion to oxidized N; total N conserved separately, no denitrification credited')
reaction('wetland','ammonia_n',wet_nitr,'Conversion to oxidized N; no total-N removal credited')
reaction('plant','oxygen',plant_cod+4.57*plant_nitr,'Oxygen consumption assumes 1 kg O2/kg destroyed COD and 4.57 kg O2/kg nitrified ammonia-N')
reaction('wetland','oxygen',wet_cod+4.57*wet_nitr,'Same simplified stoichiometry; biomass-yield effects unresolved')
for a,kwh in [('plant',1080.),('wetland',120.)]:
    flow('grid',a,'electricity',kwh,'kWh/day','Electricity','Planning allowance, total 0.5 kWh/m3 raw intake; equipment sizing unverified')
    exchange(a,'heat',kwh,'kWh/day','Dissipated energy','Steady daily allowance: all imported electrical energy ultimately dissipated; no recovered work or energy accumulation credited')
for t,V,C in [(plant,600.,Cp),(wet,1920.,{s:Lo[s]*1000/Qo for s in Lo}),(basin,120.,{s:Lo[s]*1000/Qo for s in Lo})]:
    stock(t,'water','Water inventory',V,V,'m3','Steady representative day; working volume, not geometric capacity')
    for s,c in C.items(): stock(t,s,s.title()+' inventory',V*c/1000,V*c/1000,'kg','Assumed mixed-water inventory at outlet concentration; same at t=0 and t=24 h')
stock(wet,'phosphorus','Captured phosphorus',0.,Lp['phosphorus']-Lo['phosphorus'],'kg','First day after replacing phosphorus media in established wetland; opening incremental captured P is zero, not total media P')
stock(waste,'water','Residual water',0.,0.,'m3','Accounting starts and ends just after daily emptying; peak 24 m3, capacity 48 m3')
for s in Cin: stock(waste,s,s.title()+' residual',0.,0.,'kg','Accounting starts and ends just after daily emptying; no retained residual credit')

boundary={'$dtId':P+'boundary','$metadata':{'$model':'dtmi:com:example:SpatiotemporalBoundary;2'},'spaceExtent':'14 ha former industrial riverfront; plant, lined wetland, verification basin and sludge buffer on site; river reaches, grid and waste treatment off site','period':period,'isEnvironment':True,'stockIds':{i:True for i,r in records.items() if r['kind']=='stock'},'flowIds':{i:True for i,r in records.items() if r['kind']=='flow'},'boundarySystemDefinition':{'water':{'flowUnit':'m3/day','stockUnit':'m3','flowToStockFactor':1.}}}
twins.append(boundary)
graph={'digitalTwinsFileInfo':{'fileVersion':'1.0.0'},'digitalTwinsModels':models,'digitalTwinsGraph':{'digitalTwins':twins,'relationships':rels}}
unresolved=[]
def unknown(i,asset,quantity,unit,reason,direction='inflow',system='water'):
    unresolved.append({'id':P+'u'+i,'asset':P+asset,'direction':direction,'system':system,'quantity':quantity,'unit':unit,'reason':reason,'status':'unresolved'})
unknown('1','plant','Actual influent pollutants and temporal variability','mg/L','Grade V is a category, not a measured composition. All inlet concentrations are scenario assumptions.')
unknown('2','plant','Coagulant, alkalinity, polymer and carbon replacement','kg/day','Jar tests, alkalinity and adsorption testing required; no reagent consumption or added carrier water invented.',system='chemicals')
unknown('3','wetland','Wet-season rain and storm inflow','m3/day','Dry-day scenario only. Site rainfall, flood level and storm drainage unprovided; annual and event balances incomplete.')
unknown('4','wetland','Media, vegetation and infrastructure inventories','kg','No material takeoff or initial elemental composition; incremental captured P only is quantified.',system='materials')
unknown('5','plant','Carbon dioxide, biomass and complete elemental carbon balance','kg/day','COD is an analytical oxygen-demand equivalent. Carbon speciation and yield missing; no claim of carbon mass closure.','outflow','carbon')
unknown('6','plant','Metals, organics, pathogens, pH and temperature compliance','various','Industrial legacy contaminants and all unmodeled GB 3838 parameters require baseline tests and demonstrated treatment.')
unknown('7','plant','Total suspended solids and dry sludge solids','kg/day','Sludge liquid volume and selected constituent loads are modeled; dry solids and waste classification require testing.','outflow','solids')
unknown('8','plant','Treated effluent and bypass during failure','m3/day','No time-series reliability model. Stop intake on failure; tank volume cannot guarantee indefinite containment.','outflow')
unknown('9','wetland','Phosphorus media capacity and breakthrough time','kg','No capacity claimed; capture fraction is an unverified hypothesis, not a service-life prediction.','outflow','phosphorus')
unknown('10','site','Soil leachate and groundwater exchange','m3/day','Lined treatment units isolate process water; contaminated soil and flood pathways need investigation. Full-site hydrology not closed.')
ledger={'case':'industrial-riverfront/water','version':'first-result-1','prompt':'Design a water system that treats up to 2,400 m³/day of polluted river water from Grade V to Grade II (China\'s surface water quality standard) for a 14-hectare former industrial riverfront in a humid subtropical climate.','period':period,'assets':assets,'records':records,'systemUnits':{s:{'flowUnit':'kg/day','stockUnit':'kg','flowToStockFactor':1} for s in Cin},'reactionRecords':reactions,'unresolved':unresolved,'schemaLimitations':[{'id':'reaction-extension','description':'Bundled DTDL has no internal reaction field. reactionRecords here provide linked numeric sources/sinks by asset and system; these are transformations, not physical transfers. Do not render COD destruction as a physical flow.'},{'id':'stock-system-link','description':'Stock entries lack system and period fields; records keyed by stock ID supply both.'},{'id':'energy-conversion','description':'Electrical input and heat output have separate system names; calculations couple them as energy without counting them twice.'}],'assumptions':{'scenario':'Dry 24 h at maximum intake, steady water inventory; established biological units, first day after P-media replacement','inletConcentrations_mgL':Cin,'plantOutletConcentrations_mgL':Cp,'wetlandCOD_mgL':12,'wetlandAmmoniaN_mgL':.35,'wetlandDO_mgL':6.5,'wetlandP_capture_fraction':.2,'areaAllocation_m2':{'treatment_buildings_and_service_yard':3000,'lined_wetland':8000,'monitoring_and_buffer_zone':2000,'remaining_site':127000},'capacities':{'raw_intake_m3_day':2400,'plant_working_water_m3':600,'equalization_component_m3':300,'equalization_included_in_plant':True,'wetland_area_m2':8000,'wetland_media_depth_m':.6,'wetland_porosity':.4,'wetland_water_m3':1920,'verification_basin_m3':120,'sludge_buffer_m3':48,'daily_liquid_residual_m3':24}},'evidence':{'standard':'https://www.mee.gov.cn/ywgz/fgbz/bz/bzwb/shjbh/shjzlbz/200206/W020061027509896672057.pdf','explorer':'https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph','performance':'All treatment performance numbers are labeled design hypotheses. No pilot dataset, calibrated process simulation or trained model was used.'},'overallStatus':'FAIL: modeled TP exceeds river Grade II; full standard compliance untested','importStatus':'Local structural checks only; no official DTDL-parser validation and no Azure import performed'}
ledger['systemUnits'].update({s:{'flowUnit':'kWh/day','stockUnit':'kWh','flowToStockFactor':1} for s in ['electricity','heat']})
calc={'hydraulics':{'intake_m3_day':Q,'sludge_export_m3_day':Qs,'wetland_feed_m3_day':Qp,'ET_m3_day':ET,'outfall_m3_day':Qo,'net_return_fraction':Qo/Q,'water_boundary_residual_m3_day':Q-Qs-ET-Qo,'plant_nominal_HRT_h':600/Q*24,'wetland_HRT_h':1920/Qp*24,'wetland_HLR_m_day':Qp/8000,'verification_HRT_h':120/Qo*24,'equalization_at_max_intake_h':300/Q*24},'loads_kg_day':{'influent':Li,'plant_outlet':Lp,'outfall':Lo,'sludge':Ls},'outfallConcentrations_mgL':{s:v*1000/Qo for s,v in Lo.items()},'reactions':reactions,'oxygenTransfer_kg_day':{'plant':plant_o2,'wetland':wet_o2,'total':plant_o2+wet_o2},'performanceChecks':{'COD':{'value':12.,'limit':15.,'unit':'mg/L','status':'conditional_pass'},'ammonia_N':{'value':.35,'limit':.5,'unit':'mg/L','status':'conditional_pass'},'TP':{'value':Lo['phosphorus']*1000/Qo,'limit':.1,'unit':'mg/L','status':'fail'},'DO':{'value':6.5,'minimum':6.,'unit':'mg/L','status':'conditional_pass'},'full_Grade_II':{'status':'unproven_and_screened_TP_fails'}},'phosphorus':{'captured_increment_kg_day':Lp['phosphorus']-Lo['phosphorus'],'boundary_residual_kg_day':Li['phosphorus']-Ls['phosphorus']-Lo['phosphorus']-(Lp['phosphorus']-Lo['phosphorus']),'shortfall_kg_day':Lo['phosphorus']-Qo*.1/1000,'minimum_wetland_capture_fraction_for_target':1-Qo*.1/1000/Lp['phosphorus']},'area_m2':ledger['assumptions']['areaAllocation_m2'],'equations':['L (kg/day) = Q (m3/day) * C (mg/L) / 1000','closing - opening = inflows - outflows - reaction sinks over one day','COD is kg oxygen-demand equivalent; not kg elemental carbon','Total N and ammonia-N are overlapping metrics and must never be added','Absorbed O2 = COD destruction + 4.57 * nitrified ammonia-N + aqueous O2 out - aqueous O2 in']}
save('graph.json',graph); save('ledger.json',ledger); save('calculations.json',calc)
print('First-result files generated; run validate.py separately to reopen and check them.')
