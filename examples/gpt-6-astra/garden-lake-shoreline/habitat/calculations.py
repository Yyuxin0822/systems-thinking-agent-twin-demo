"""Fixed conceptual habitat run. Run only in a COPY of the published directory.
Uses the supplied prompt, explicit design assumptions and bundled DTDL model.
No network, environmental datasets or other case inputs. Python standard library.
"""
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PERIOD = 'C0-C1: before construction to commissioning of the full proposed package; calendar dates and duration unresolved'
P = 'glh_'

def save(name, data):
    (ROOT/name).write_text(json.dumps(data, indent=2, allow_nan=False)+'\n', encoding='utf-8')

def calculate():
    L = 9200 * .8
    h, slope, bench, depth, buffer = 2., 4., 1.5, .3, 5.
    run = slope*h
    face = L*math.hypot(run,h)
    bench_area, buffer_area = L*bench, L*buffer
    wedge, shelf_cut = L*run*h/2, bench_area*(h+depth)
    quantities = {'bank_plugs':math.ceil(face*2), 'buffer_plugs':int(buffer_area*2),
                  'bench_plugs':int(bench_area*4), 'toe_modules':int(L/2),
                  'blanket_net_m2':face, 'blanket_gross_m2':math.ceil(face*1.10),
                  'bank_cut_m3':wedge, 'bench_cut_m3':shelf_cut, 'soil_export_m3':wedge+shelf_cut}
    quantities['all_plugs'] = sum(quantities[k] for k in ('bank_plugs','buffer_plugs','bench_plugs'))
    quantities['blanket_overlap_m2'] = quantities['blanket_gross_m2']-face
    sensitivity=[]
    for test_h in (1.6,2.,2.5,3.):
        cut=L*(.5*slope*test_h**2+bench*(test_h+depth))
        sensitivity.append({'bank_height_m':test_h,'setback_m':bench+slope*test_h+buffer,
                            'land_corridor_ha':L*(bench+slope*test_h+buffer)/10000,
                            'excavation_m3_in_situ':cut})
    return {'period':PERIOD,'provided':{'lake_area_ha':24,'shoreline_m':9200,'bank_height_m':'>1.5',
            'climate':'humid continental','condition':'old turf, badly eroded, nearly vertical banks; poor lake water and aquatic habitat'},
            'geometry':{'treated_length_m':L,'deferred_length_m':9200-L,'treated_share_percent':80,
            'bank_height_m':h,'slope_H_to_V':slope,'bank_run_m':run,'bench_width_m':bench,
            'bench_depth_below_normal_water_m':depth,'buffer_width_m':buffer,
            'landward_setback_m':bench+run+buffer,'land_corridor_m2':L*(bench+run+buffer),
            'bank_plan_m2':L*run,'bank_surface_m2':face,'buffer_m2':buffer_area,'bench_m2':bench_area,
            'existing_lake_m2':240000,'scenario_lake_m2':240000+bench_area,
            'wet_bench_percent_of_existing_lake':100*bench_area/240000,
            'note':'Straight uniform cross-section without overlaps; landward bench expansion, not lakeward fill. Survey fit unresolved.'},
            'quantities':quantities,
            'planting':{'bank_density_per_surface_m2':2,'buffer_density_per_m2':2,'bench_density_per_m2':4,
            'inventory_basis':'Nursery-origin rooted planting units; no biomass or biodiversity equivalence; counts are commissioning procurement quantities.'},
            'pilot':{'length_m':460,'share_of_proposed_package_percent':100*460/L,
                     'excavation_m3_in_situ':(wedge+shelf_cut)*460/L,'land_corridor_m2':460*(bench+run+buffer),
                     'note':'Included within 7360 m, never added to it. Survey and monitor before wider rollout.'},
            'height_sensitivity':sensitivity,
            'equations':{'bank_face':'L * sqrt((4h)^2+h^2)',
              'bank_cut':'L * (4h)*h/2', 'bench_cut':'L * 1.5*(h+0.3)',
              'corridor':'L * (1.5+4h+5)',
              'planting':'ceil(bank_surface*2) + buffer_area*2 + bench_area*4',
              'balance':'opening + inflow - outflow - closing; each system separately'},
            'operational_outcomes':{'native_cover':None,'bank_erosion_reduction_percent':None,
              'lake_total_phosphorus_change_percent':None,'lake_water_balance_m3':None,
              'status':'unresolved; no environmental response model or baseline supplied'}}

def build(c):
    models=json.loads((ROOT/'model.json').read_text(encoding='utf-8'))
    twins, rels, assets, stocks, flows = [], [], {}, {}, {}
    definitions={
      'habitat':{'flowUnit':'planting_units/period','stockUnit':'planting_units','flowToStockFactor':1.0},
      'soil':{'flowUnit':'m3_in_situ_equivalent/period','stockUnit':'m3_in_situ_equivalent','flowToStockFactor':1.0},
      'toe_modules':{'flowUnit':'modules/period','stockUnit':'modules','flowToStockFactor':1.0},
      'blanket':{'flowUnit':'m2_product/period','stockUnit':'m2_product','flowToStockFactor':1.0},
      'water':{'flowUnit':'m3/period','stockUnit':'m3','flowToStockFactor':1.0},
      'sediment':{'flowUnit':'kg_dry/period','stockUnit':'kg_dry','flowToStockFactor':1.0},
      'phosphorus':{'flowUnit':'kg_P/period','stockUnit':'kg_P','flowToStockFactor':1.0},
      'nitrogen':{'flowUnit':'kg_N/period','stockUnit':'kg_N','flowToStockFactor':1.0},
      'biomass':{'flowUnit':'kg_dry/period','stockUnit':'kg_dry','flowToStockFactor':1.0},
      'fuel':{'flowUnit':'L/period','stockUnit':'L','flowToStockFactor':1.0},
      'anchor_material':{'flowUnit':'kg/period','stockUnit':'kg','flowToStockFactor':1.0}}
    def asset(key,name,label,role,system,inside,note):
        tid=P+key
        twins.append({'$dtId':tid,'$metadata':{'$model':'dtmi:com:example:'+role+'Twin;2'},
                      'name':name,'displayName':label,'system':system,'stock':{}})
        assets[tid]={'name':name,'displayName':label,'role':role,'system':system,'insideBoundary':inside,'scope':note}
        return tid
    site=asset('garden','Public garden lake and shoreline restoration assembly','Garden lake shore','Process','habitat',True,
               'Site container; no aggregate quantities duplicated from children. Existing lakes plus proposed working corridor; total garden area unknown.')
    bank=asset('bank','Regraded native herbaceous bank assembly','Native bank','Process','habitat',True,
               '7360 m conceptual reach, 2 m scenario height, 4H:1V. Holds new plant cohorts and blanket; existing retained soil and biomass unquantified.')
    bench=asset('bench','Landward shallow emergent habitat bench assembly','Shallow habitat bench','Process','habitat',True,
                '1.5 m wide excavated bench, 0.3 m nominal submergence at normal water; no lakeward imported fill. Final depth/microtopography requires hydroperiod design.')
    buffer=asset('buffer','Native upper-bank meadow buffer assembly','Native meadow buffer','Process','habitat',True,
                 '5 m wide no-mow, no-fertilizer strip behind regraded bank; retains existing substrate; actual soil preparation unknown.')
    toe=asset('toe','Anchored biodegradable toe-module assembly','Biodegradable toe','Process','toe_modules',True,
              '3680 nominal 2 m modules along restored bank toe; location at normal-water transition. Conditional on wave, ice, uplift and scour checks; not a retaining wall.')
    cut=asset('cut','Existing soil within the proposed excavation prism','Bank excavation prism','Input','soil',True,
              'Only the modeled cut prism before works, not all bank soil. Includes bench cut and bank layback cut; vegetation stripping and moisture composition unquantified.')
    staging=asset('staging','Covered and bunded temporary soil staging bays','Soil staging bays','Process','soil',True,
                  'Sequence short reaches with direct haul where feasible. Zero commissioning inventory is a clearance requirement, not assumed disappearance.')
    lake=asset('lakes','Existing garden lake water bodies and lake beds','Garden lakes','Process','water',True,
               '24 ha existing aggregate surface. Inflows, depth, storage, chemistry and lake connectivity unknown; operating balance cannot be closed.')
    remaining=asset('deferred','Remaining turf bank reaches pending reach-specific design','Deferred bank reaches','Process','habitat',True,
                    '1840 m not credited as restored or stabilized. Survey, access constraints and separate protection design required; ongoing erosion unresolved.')
    equipment=asset('equipment','Temporary excavation and sediment-control equipment assembly','Construction equipment','Process','soil',True,
                    'Plant, isolation curtains, localized dewatering and erosion controls; capacities and fuel use unresolved.')
    nursery=asset('nursery','Offsite regional-native plant nursery allocated project lot','Native plant nursery','Input','habitat',False,
                  'Proposed procurement source, facility not selected. Opening stock is the project allocation, not total nursery inventory.')
    supplier=asset('supplier','Offsite erosion-control product supplier allocated project lot','Erosion-control supplier','Input','toe_modules',False,
                   'Proposed supplier; nominal modules and blanket takeoff only. Product material composition and anchors unresolved.')
    receiver=asset('receiver','Offsite permitted soil receiving facility allocated project lot','Soil receiving facility','Output','soil',False,
                   'Destination not selected. Receiving allowance is conditional on testing, acceptance and haul permissions; no reuse or diversion credit claimed.')
    plant_returns=asset('returns','Offsite nursery return and plant-residue receiving facility','Plant returns facility','Output','habitat',False,
                        'Commissioning rejects, transport loss and later replacement unknown. No numeric zero substituted; unresolved transfer only.')
    lookup={t['$dtId']:t for t in twins}
    def stock(key,aid,system,name,label,opening,closing,basis):
        sid=P+'s_'+key
        rec={'quantityName':name,'displayName':label,'opening':float(opening),'closing':float(closing),'unit':definitions[system]['stockUnit']}
        lookup[aid]['stock'][sid]=rec
        stocks[sid]={**rec,'asset':aid,'system':system,'period':PERIOD,'basis':basis}
        return sid
    def flow(key,src,dst,system,name,label,value,basis):
        fid=P+'f_'+key; rid=P+'r_'+key
        rec={'quantityName':name,'displayName':label,'value':float(value),'unit':definitions[system]['flowUnit']}
        rels.append({'$relationshipId':rid,'$sourceId':src,'$targetId':dst,'$relationshipName':'flowsTo',
                     'name':name,'system':system,'flow':{fid:rec}})
        flows[fid]={**rec,'source':src,'target':dst,'relationshipId':rid,'system':system,'period':PERIOD,'basis':basis}
    q=c['quantities']
    for key,aid,label in [('bank',bank,'Bank planting units'),('buffer',buffer,'Buffer planting units'),('bench',bench,'Bench planting units')]:
        n=q[key+'_plugs']
        basis='A04 commissioning minimum accepted live rooted units. Procurement allowance excludes unresolved rejection/replacement. No growth or survival forecast.'
        stock(key,aid,'habitat','Accepted native rooted planting units installed in '+key,label,0,n,basis)
        flow(key,nursery,aid,'habitat','Accepted nursery planting units delivered and installed in '+key,label,n,basis)
    stock('nursery',nursery,'habitat','Allocated accepted native rooted planting units','Allocated planting units',q['all_plugs'],0,'A04 allocated project lot, sufficient for accepted installations; supplier production outside scope.')
    stock('cut',cut,'soil','Soil occupying the calculated excavation prism','Cut-prism soil',q['soil_export_m3'],0,'A01-A03 geometry; measured as original in-situ equivalent, not loose volume or entire existing bank.')
    stock('staging',staging,'soil','Excavated project soil in staging bays','Staged excavated soil',0,0,'A05 bays initially empty and cleared at commissioning; transient occupancy is capacity, not closing stock.')
    stock('receiver',receiver,'soil','Exported project soil accepted at receiving facility','Received project soil',0,q['soil_export_m3'],'A05 project-specific cumulative receipt at C1 before onward processing; not whole-facility stock.')
    flow('cut_stage',cut,staging,'soil','Excavated bank and bench soil to controlled staging','Excavated soil',q['soil_export_m3'],'A01-A03; original in-situ equivalent volume retained through transport accounting.')
    flow('stage_receiver',staging,receiver,'soil','Project excavated soil exported to receiving facility','Exported soil',q['soil_export_m3'],'A05 all cut soil exported in base scenario; local reuse location not supplied. Destination and classification unresolved.')
    stock('toe_supplier',supplier,'toe_modules','Allocated 2 m biodegradable toe modules','Allocated toe modules',q['toe_modules'],0,'A06 nominal modules; no allowance for overlap, breakage or anchors, which require detailing.')
    stock('toe',toe,'toe_modules','Installed 2 m biodegradable toe modules','Installed toe modules',0,q['toe_modules'],'A06 commissioning module inventory, not organic mass; later decay unknown.')
    flow('toe',supplier,toe,'toe_modules','Toe modules delivered and installed','Toe modules',q['toe_modules'],'A06 length / 2 m module; structural suitability unresolved.')
    stock('blanket_supplier',supplier,'blanket','Allocated biodegradable erosion blanket product area','Allocated blanket area',q['blanket_gross_m2'],0,'A07 full bank surface plus 10% overlap/detail allowance rounded up; not site plan area.')
    stock('blanket',bank,'blanket','Installed biodegradable erosion blanket gross product area','Installed blanket area',0,q['blanket_gross_m2'],'A07 allowance remains incorporated as overlaps/edge returns. Cutting waste unknown; not treated as zero whole-project waste.')
    flow('blanket',supplier,bank,'blanket','Gross biodegradable erosion blanket area delivered and incorporated','Blanket product area',q['blanket_gross_m2'],'A07 procurement minimum; all modeled gross area incorporated. Unmodeled cutting waste requires additional procurement.')
    bid=P+'boundary'
    boundary={'$dtId':bid,'$metadata':{'$model':'dtmi:com:example:SpatiotemporalBoundary;2'},
        'spaceExtent':'Existing 24 ha garden lakes, full 9.2 km shoreline and proposed landward work corridor; garden outer boundary and corridor fit unresolved',
        'period':PERIOD,'isEnvironment':True,
        'stockIds':{k:True for k,v in stocks.items() if assets[v['asset']]['insideBoundary']},
        'flowIds':{k:True for k,v in flows.items() if assets[v['source']]['insideBoundary'] or assets[v['target']]['insideBoundary']},
        'boundarySystemDefinition':{'habitat':definitions['habitat']}}
    twins.append(boundary)
    rels.append({'$relationshipId':P+'bounded','$sourceId':site,'$targetId':bid,'$relationshipName':'boundedBy'})
    for tid,a in assets.items():
        if a['insideBoundary'] and tid!=site:
            rels.append({'$relationshipId':P+'contains_'+tid,'$sourceId':site,'$targetId':tid,'$relationshipName':'spatiallyContains'})
    unresolved=[]
    def unknown(key,aid,direction,system,quantity,reason,affected,other=None):
        item={'id':P+'u_'+key,'asset':aid,'direction':direction,'system':system,'quantity':quantity,
              'unit':definitions[system]['stockUnit' if direction=='stock' else 'flowUnit'],
              'value':None,'period':PERIOD,'reason':reason,'affectedCheck':affected,
              'spatialScope':'asset_stock' if direction=='stock' else 'internal_transfer' if other and assets[other]['insideBoundary'] else 'external_or_unmapped_transfer'}
        if other:item['counterparty']=other
        unresolved.append(item)
    unknown('water_storage',lake,'stock','water','Opening and closing lake-water volume','Lake depth, stage-storage curves and stage change absent. Surface area is not storage.','lake water balance')
    for k,d,r in [('precipitation','inflow','No precipitation series or time duration'),('runoff','inflow','Catchment extent and runoff absent'),
                  ('groundwater_in','inflow','Groundwater inflow absent'),('groundwater_out','outflow','Groundwater outflow absent'),
                  ('inlets','inflow','Inlet flow and lake connectivity absent'),('outlet','outflow','Outlet flow absent'),
                  ('evaporation','outflow','Evaporation series absent')]:
        unknown(k,lake,d,'water',k.replace('_',' ')+' water',r,'lake water balance and pollutant transport')
    unknown('irrigation',buffer,'inflow','water','Establishment irrigation water','Source, soil moisture and planting season unknown; no automatic lake withdrawal assumed.','construction and establishment demand')
    for aid in (bank,bench,buffer,remaining):
        unknown('biomass_'+aid,aid,'stock','biomass','Existing and future living and dead biomass','Plant size, biomass, recruitment, mortality and decomposition unknown; planting unit count does not quantify biomass.','ecosystem biomass balance')
    for sys in ('phosphorus','nitrogen','sediment'):
        unknown(sys+'_stock',lake,'stock',sys,'Opening and closing lake '+sys+' inventory','Water/sediment concentrations, depths and active sediment layer unknown.','lake '+sys+' balance')
        unknown(sys+'_in',lake,'inflow',sys,'External '+sys+' loading','No measured tributary, runoff, groundwater or deposition loading.','lake '+sys+' balance')
        unknown(sys+'_out',lake,'outflow',sys,'Exported '+sys+' load','No discharge concentrations or flux measurements; no removal credit.','lake '+sys+' balance')
    unknown('bank_sediment',bank,'outflow','sediment','Eroded soil reaching lake','Bank-retreat rate, density, delivery ratio and design reduction unknown.', 'erosion reduction',lake)
    unknown('deferred_sediment',remaining,'outflow','sediment','Eroded soil from deferred reaches','Untreated reaches can dominate continuing lake inputs.','whole shoreline erosion',lake)
    unknown('disturbance',equipment,'outflow','sediment','Construction sediment escape to lake','Isolation and turbidity control efficiency and disturbed soil fraction unknown.','construction water quality',lake)
    unknown('internal_P',lake,'inflow','phosphorus','Internal sediment-to-water phosphorus release','Internal exchange within lake asset, not external boundary input. Requires subcompartment model and measurements.','water-column response')
    unresolved[-1]['spatialScope']='internal_subcompartment_transfer'
    for aid in (bank,bench,buffer):
        unknown('plant_reject_'+aid,aid,'outflow','habitat','Rejected or failed delivered planting units','Extra units and rejection rates not known; modeled deliveries are accepted installed minimum only.','gross procurement and losses',plant_returns)
        unknown('nutrients_'+aid,aid,'stock','phosphorus','Plant and soil phosphorus retention','No uptake, burial or export quantities assigned; retention is not permanent removal.','nutrient performance')
    unknown('fuel',equipment,'inflow','fuel','Machinery diesel or other liquid fuel','Fleet, haul distances, production and duration absent.','construction resource footprint')
    unknown('retained_soil',bank,'stock','soil','Existing soil retained outside excavation prism','Only cut prism is quantified; existing bank is not assigned zero stock.','whole bank material balance')
    unknown('toe_anchors',toe,'stock','anchor_material','Toe foundation and anchor material mass','Product choice, geotechnical substrate, scour and wave/ice forces absent; split actual material types after detailing.','structural feasibility')
    unknown('blanket_waste',equipment,'outflow','blanket','Blanket offcuts exported','No cutting plan; additional waste procurement unresolved.','whole-project blanket procurement')
    assumptions=[
      {'id':'A01','statement':'Target 80% of 9.2 km for one continuous-style restoration treatment, subject to reach mapping. Remaining 20% is deferred, not counted as repaired.'},
      {'id':'A02','statement':'Use hypothetical 2.0 m bank height, 4H:1V layback, and 5 m upland buffer. Actual banks only known to exceed 1.5 m. No stability certification follows.'},
      {'id':'A03','statement':'Excavate 1.5 m bench landward of current vertical face, uniformly 0.3 m below normal water for takeoff. Existing ground assumed at bank-top elevation; normal-water datum and geometry unverified.'},
      {'id':'A04','statement':'2 rooted native plugs per m2 bank slope surface and buffer; 4 per m2 emergent bench. These establish procurement scale, not predicted cover or biodiversity. Regional native species and wetness bands remain to be selected.'},
      {'id':'A05','statement':'Base case exports all cut soil to an accepted offsite receiver. No onsite fill need or receiver is evidenced. Volumes share original in-situ-equivalent basis; no loose-volume, mass or truck-load conversion.'},
      {'id':'A06','statement':'Provisional 2 m biodegradable toe modules, 3680 units. Anchoring, wave exposure, ice, floods, toe scour and retaining needs are unresolved; do not use modules to restrain vertical banks.'},
      {'id':'A07','statement':'Biodegradable blanket on full regraded bank surface; 10% gross-area allowance incorporated as overlaps/returns, rounded upward. Species-friendly material and mesh, anchors and cutting waste need specification.'},
      {'id':'A08','statement':'Pilot 460 m within the proposed 7360 m, evaluated before expansion. Commissioning period covers all proposed work without assigned calendar duration; maturation targets use separate relative years.'}]
    ledger={'schemaVersion':'1.0','designStatus':'conditional conceptual scenario; not construction-ready',
        'boundary':{'id':bid,'period':PERIOD,'spaceExtent':boundary['spaceExtent'],'system':'habitat',
                    'balanceScope':'Commissioning inventories of accepted native planting units, modeled cut soil, toe modules and blanket only. Lake and ecosystem balances incomplete.'},
        'systemUnits':definitions,'assets':assets,'stocks':stocks,'flows':flows,'exchanges':{},
        'assumptions':assumptions,'unresolved':unresolved,'geometry':c['geometry'],'pilot':c['pilot'],
        'quantityInterpretation':{'newStocks':'Zero opening applies only to proposed installations and empty allocated receiving lots, not existing ecosystems.',
           'period':'Graph stocks close at commissioning. Plant survival, growth, coir decay and lake processes after C1 are unquantified.',
           'soil':'Reference volume inventory is not a physical mass conservation proof; moisture, density and swell remain unknown.',
           'planting':'Rooted-unit inventory counts different native species one unit each; no biomass equivalence, productivity, food-web or biodiversity closure.',
           'externalLots':'Outside nursery and product lots are project allocations; soil receiver represents the project lot held at C1.',
           'parameterRule':'Areas, lengths, counts for sampling, densities, targets and capacities are design parameters in ledger, not fabricated resource flows.'},
        'kpis':[
          {'id':'H1','goal':'Restore native shoreline habitat','target':'7360 m (80%) restored, with 1.104 ha bench, 6.0692 ha planted bank surface and 3.68 ha buffer under base geometry. >=70% native live cover and <=10% invasive cover in each zone by end of third growing season; >=80% first-season survival of tagged nursery cohort.',
           'rationale':'Majority shoreline coverage with native dominance; cover and survival thresholds are selected management triggers, not external standards.',
           'modeled':'239145 accepted rooted units at commissioning','status':'inventory modeled; spatial feasibility and ecological recovery unresolved'},
          {'id':'E1','goal':'Reduce erosion','target':'>=50% reduction in annual bank-volume loss per treated metre by year 3 against prework profiles with comparable exposure/control reaches; no new progressive failures.',
           'rationale':'A substantial reduction beyond marginal change; selected target, not modeled efficacy.',
           'modeled':None,'status':'unresolved; retreat, soil strength, waves, ice and stage variation absent'},
          {'id':'W1','goal':'Improve lake water quality','target':'>=20% reduction in growing-season median total phosphorus by year 3 relative to baseline, interpreted with concurrent control/reference lake or inflow/weather data; no deterioration in dawn dissolved oxygen.',
           'rationale':'Measurable water-quality improvement with oxygen safeguard; selected management target, no load-reduction or concentration prediction. Phosphorus is a provisional diagnostic KPI; the prompt does not establish it as the dominant cause of poor water quality.',
           'modeled':None,'status':'unresolved; external loads, sediment release, residence time and baseline chemistry absent'}],
        'operatingDesign':{'vegetation':'Use verified regional-native wet meadow/sedge-rush/forb guilds in upper buffer, dense moisture-tolerant bank cover, and emergent species zoned by measured hydroperiod. No species labeled native from climate alone. Protect existing valuable trees and habitat where survey finds them.',
           'waterQuality':'Stop fertilizer in restoration corridor, prevent direct mowing/clipping discharge, intercept diffuse runoff through buffer, and stabilize sediment source. Survey point-source inlets; do not route unknown catchment flow through an assumed treatment wetland.',
           'ecology':'Vary local planting structure, retain safe refuge reaches while working, use seasonal work windows based on survey, and avoid simultaneous disturbance around all lakes. No fish stocking or aeration system sized without oxygen/load diagnosis.',
           'access':'Keep public access on existing retained routes outside works; protected viewing points/crossings need separate accessible design. Proposed buffer does not justify eliminating required access.',
           'maintenance':'Inspect storm and freeze-thaw damage; repair exposed soil and toe defects, replace failed plants after diagnosing cause, control invasive plants, and retain dormant stems where safe. Do not assume biomass harvest or nutrient export.'},
        'monitoring':{'pilotLength_m':460,'bankProfiles':'Permanent cross-sections and photo points before works, after works, after major storms/ice events and at least annually; sample matched treated/control exposure classes.',
           'plantPlots':'Permanent stratified quadrats in each planting zone at commissioning and each growing season; record native cover, invasive cover, tagged cohort survival and recruitment separately.',
           'water':'Baseline full seasonal cycle where feasible; fixed inlet, nearshore and open-water stations for phosphorus, nitrogen, turbidity/TSS, temperature and dawn dissolved oxygen. Pair storms and inflow measurements; define station count after lake topology survey.',
           'decision':'Advance pilot only after measured space, bank/toe stability, plant establishment and construction water-quality controls are acceptable. If nutrient sources dominate outside shore, develop a separate source-control plan; do not inflate shoreline benefits.'},
        'economicAndSocialConstraints':'No budget, supplier prices, haul distance, staging footprint or receiver acceptance supplied. High excavation and plug procurement may limit deliverability. Preserve required public access and sequence closures; no cost, affordability or carbon-saving claim.',
        'decisionGates':['Survey corridor widths and reach overlap; 10.672 ha landward footprint is not evidenced as available.',
             'Map actual bank heights, lake stages, bathymetry, sediment condition, existing vegetation and lake connections.',
             'Check global bank stability, seepage, toe scour, wave/ice forces and flood levels; add engineered protection only where justified and re-quantify in a new run.',
             'Qualify excavated soil and secure receiver and construction access; major haul and disturbance burden may require reducing treated extent.',
             'Select regional natives and seasonal work windows with local ecological review; protect public access.',
             'Resolve statutory permissions, utilities and construction sediment-control criteria before works.'],
        'schemaLimitations':[{'issue':'No per-stock system or time fields in bundled StockRecord','resolution':'ledger.stocks carries system, period and basis keyed by stock ID; never sum an asset stock map across unlike units.'},
             {'issue':'No geometry, capacity, confidence or unknown numeric value fields','resolution':'Linked ledger records carry parameters and unresolved transfers; unknown exchanges omitted from graph.'},
             {'issue':'Growth, mortality, nutrient transformations and lake subcompartments not represented by simple conserved inventories','resolution':'Keep biomass, water and nutrients unresolved; later model must distinguish live/dead and water/sediment pools. No habitat effectiveness inferred from count closure.'}],
        'validationScope':{'local':'schema, graph-ledger parity, dimensional bookkeeping and numerical inventory closure',
             'officialDTDLParser':'not run','azureImport':'not performed','geotechnicalHydraulicEcologicalModels':'not performed'},
        'sources':[{'id':'P01','type':'user_prompt','designInput':True,'note':'Exact prompt in design-inputs.md'},
             {'id':'S01','type':'invoked_skill','designInput':True,'name':'Environmental Metabolism Modeling','reference':'skill://user/6ae557603e308191b76b65ac53c68eb5/environmental-metabolism-modeling/SKILL.md'},
             {'id':'I01','type':'export_workflow_only','designInput':False,'url':'https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph','accessed':'2026-12-28'}]}
    graph={'digitalTwinsFileInfo':{'fileVersion':'1.0.0'},'digitalTwinsModels':models,
           'digitalTwinsGraph':{'digitalTwins':twins,'relationships':rels}}
    balances={}
    for sys in ('habitat','soil','toe_modules','blanket'):
        o=sum(s['opening'] for s in stocks.values() if s['system']==sys and assets[s['asset']]['insideBoundary'])
        z=sum(s['closing'] for s in stocks.values() if s['system']==sys and assets[s['asset']]['insideBoundary'])
        i=sum(f['value'] for f in flows.values() if f['system']==sys and not assets[f['source']]['insideBoundary'] and assets[f['target']]['insideBoundary'])
        e=sum(f['value'] for f in flows.values() if f['system']==sys and assets[f['source']]['insideBoundary'] and not assets[f['target']]['insideBoundary'])
        balances[sys]={'opening':o,'imports':i,'exports':e,'closing':z,'residual':o+i-e-z,'unit':definitions[sys]['stockUnit']}
    c['boundaryBalances']=balances
    save('calculations.json',c);save('ledger.json',ledger);save('graph.json',graph)
    with (ROOT/'quantity-schedule.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['quantity','value','unit','status'])
        for k,v in q.items():
            unit='planting_units' if 'plugs' in k else 'modules' if k=='toe_modules' else 'm2_surface' if k=='blanket_net_m2' else 'm2_product' if 'blanket' in k else 'm3_in_situ_equivalent'
            w.writerow([k,v,unit,'conditional commissioning scenario; see ledger'])
    return graph,ledger

if __name__=='__main__':
    c=calculate();g,l=build(c)
    print(json.dumps({'geometry':c['geometry'],'quantities':c['quantities'],'balances':c['boundaryBalances'],
                      'twins':len(g['digitalTwinsGraph']['digitalTwins']),'unresolved':len(l['unresolved'])},indent=2))
