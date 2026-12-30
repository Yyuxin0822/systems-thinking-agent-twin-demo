#!/usr/bin/env python3
"""Render the checked design PDF elsewhere. Requires ReportLab; refuses overwrite."""
import argparse, json, pathlib
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon, PolyLine

ROOT=pathlib.Path(__file__).resolve().parent
NAVY=colors.HexColor('#173A43');TEAL=colors.HexColor('#127E83');GREEN=colors.HexColor('#367C61');INK=colors.HexColor('#263A40');MUTED=colors.HexColor('#53686F');PALE=colors.HexColor('#EAF3F1');ORANGE=colors.HexColor('#BD6B28');RED=colors.HexColor('#AA3F3F')
STYLES={
 'title':ParagraphStyle('title',fontName='Helvetica-Bold',fontSize=27,leading=31,textColor=NAVY,spaceAfter=16),
 'subtitle':ParagraphStyle('sub',fontName='Helvetica',fontSize=12,leading=17,textColor=MUTED,spaceAfter=16),
 'h':ParagraphStyle('h',fontName='Helvetica-Bold',fontSize=13,leading=17,textColor=NAVY,spaceBefore=14,spaceAfter=7),
 'p':ParagraphStyle('p',fontName='Helvetica',fontSize=9.6,leading=13.5,textColor=INK,spaceAfter=8),
 'small':ParagraphStyle('small',fontName='Helvetica',fontSize=8,leading=11,textColor=MUTED,spaceAfter=6),
 'cell':ParagraphStyle('cell',fontName='Helvetica',fontSize=8.5,leading=11.2,textColor=INK),
 'head':ParagraphStyle('head',fontName='Helvetica-Bold',fontSize=8.5,leading=11.2,textColor=colors.white),
}
def P(s,kind='p'):return Paragraph(s,STYLES[kind])
def T(rows,widths):
    cells=[[P(str(x),'head' if i==0 else 'cell') for x in row] for i,row in enumerate(rows)]
    t=Table(cells,colWidths=widths,hAlign='LEFT',repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,PALE]),('LINEBELOW',(0,-1),(-1,-1),.5,colors.HexColor('#CAD9D8'))]))
    return t
def draw_flow():
    d=Drawing(500,260)
    def box(x,y,w,h,title,sub,color=TEAL):
        d.add(Rect(x,y,w,h,rx=5,ry=5,fillColor=colors.white,strokeColor=color,strokeWidth=1.3))
        d.add(String(x+w/2,y+h-16,title,textAnchor='middle',fontName='Helvetica-Bold',fontSize=9,fillColor=NAVY))
        d.add(String(x+w/2,y+10,sub,textAnchor='middle',fontName='Helvetica',fontSize=8,fillColor=MUTED))
    def arrow(points,label=None,lx=0,ly=0):
        d.add(PolyLine(points,strokeColor=MUTED,strokeWidth=1.1))
        x,y=points[-2:];px,py=points[-4:-2]
        if x>px:tri=[x,y,x-5,y+3,x-5,y-3]
        elif x<px:tri=[x,y,x+5,y+3,x+5,y-3]
        elif y>py:tri=[x,y,x-3,y-5,x+3,y-5]
        else:tri=[x,y,x-3,y+5,x+3,y+5]
        d.add(Polygon(tri,fillColor=MUTED,strokeColor=MUTED))
        if label:d.add(String(lx,ly,label,fontName='Helvetica',fontSize=7.5,fillColor=MUTED))
    box(0,205,140,45,'Roof + PV canopy','2,300 m2 collection')
    box(180,205,140,45,'Rainwater cistern','450 m3 usable / 470 m3 total')
    box(360,205,140,45,'Potable treatment','1,125 m3/year product')
    box(360,120,140,45,'Potable fixtures','DHW is part of this demand')
    box(180,120,140,45,'Greywater plant','855 m3/year recycled')
    box(0,120,140,45,'Reuse tank + pumps','1,150 m3/year delivery')
    box(0,30,140,45,'WC + cleaning + drip','900 + 100 + 150 m3/year')
    box(180,30,140,45,'Sanitary sewer','Wastewater + liquid rejects',GREEN)
    box(360,30,140,45,'Separate fire service','Municipal; flow unresolved',ORANGE)
    arrow([140,228,180,228],'2,932.5',145,236)
    arrow([320,228,360,228],'1,148.0',322,236)
    arrow([430,205,430,165])
    arrow([360,142,320,142],'900',331,151)
    arrow([180,142,140,142],'855',151,151)
    arrow([70,120,70,75])
    arrow([180,210,153,210,153,182,70,182,70,165],'295 treated rain makeup',8,189)
    arrow([140,52,180,52],'drains',144,61)
    d.add(String(250,10,'Arrow volumes: m3/year. First flush and overflow go to the storm drain.',textAnchor='middle',fontName='Helvetica',fontSize=8,fillColor=MUTED))
    return d
def draw_storage(c):
    d=Drawing(500,205);x0=38;y0=28;w=448;h=151
    for val in [0,150,300,450]:
        y=y0+val/450*h;d.add(Line(x0,y,x0+w,y,strokeColor=colors.HexColor('#D4DEDE'),strokeWidth=.5));d.add(String(x0-6,y-3,str(val),textAnchor='end',fontSize=7,fillColor=MUTED))
    for day in [1,90,180,270,365]:
        x=x0+(day-1)/364*w;d.add(String(x,y0-14,str(day),textAnchor='middle',fontSize=7,fillColor=MUTED))
    for idx,color in [(0,TEAL),(5,GREEN),(6,RED)]:
        points=[]
        for r in c['scenarios'][idx]['daily']:points.extend([x0+(r['day']-1)/364*w,y0+(r['raw_stock_closing_m3']-20)/450*h])
        d.add(PolyLine(points,strokeColor=color,strokeWidth=1.2))
    d.add(String(38,193,'Usable cistern water (m3)',fontName='Helvetica-Bold',fontSize=8,fillColor=NAVY))
    d.add(String(486,0,'Synthetic day',textAnchor='end',fontSize=7,fillColor=MUTED))
    for x,label,col in [(48,'Base',TEAL),(170,'90-day dry gap',GREEN),(335,'120-day dry gap',RED)]:
        d.add(Line(x,7,x+18,7,strokeColor=col,strokeWidth=2));d.add(String(x+23,4,label,fontSize=7.5,fillColor=MUTED))
    return d

def build(output):
    if output.exists():raise FileExistsError('Refusing to overwrite '+str(output))
    c=json.loads((ROOT/'calculations.json').read_text());v=json.loads((ROOT/'validation.json').read_text());a=json.loads((ROOT/'design-inputs.json').read_text());l=json.loads((ROOT/'ledger.json').read_text())
    output.parent.mkdir(parents=True,exist_ok=True)
    story=[];add=story.append
    add(P('Campus water autonomy','title'))
    add(P('Campus building + site | run 2\n<br/>Concept design and environmental metabolism model','subtitle'))
    add(T([['MODELED SERVICE','FRESH / RECYCLED','STORAGE'],['100% of 2,275 m3/year','1,420 / 855 m3/year','450 m3 usable rainwater']], [166,168,166]))
    add(Spacer(1,12))
    add(P('Rainwater plus separated greywater reuse meets the assumed annual demand without municipal routine supply. Municipal water is reserved for an independent fire service. This is a conditional design result: actual rainfall, demand, water quality, buildability and permissions remain unverified.'))
    add(P('Design basis','h'))
    add(P('The previous prompt specifies a 3,400 m2 campus building on a 5,000 m2 site in a humid subtropical climate. The saved energy design assumes two storeys, a 1,700 m2 roof, a 750 m2 PV canopy reservation and 1,500 m2 of landscape. Those assumptions are inherited without altering the energy design.'))
    add(T([['End use','Basis','Annual m3'],['Potable fixtures and DHW','300 people x 250 days x 15 L','1,125'],['Toilet flushing','300 people x 250 days x 12 L','900'],['Cleaning','0.4 m3 per occupied day','100'],['Supplementary irrigation','100 mm over 1,500 m2','150'],['Total routine demand','Fire suppression excluded','2,275']], [163,267,70]))
    add(P('Why this configuration','h'))
    add(P(f"A rain-only option needs {c['design_comparison']['rain_only_raw_need_m3_year']:,.1f} m3/year of raw rainwater. Recycling 855 m3/year of greywater reduces that requirement to {c['raw_requirement_m3_year']:,.1f} m3/year. A 300 m3 usable tank failed the selected 90-day dry-spell test, serving only 92.51%; increasing it to 450 m3 passes that synthetic test."))
    add(P('Scope: ordinary teaching/office uses. No dormitory, laboratory, commercial kitchen, pool, cooling tower or unspecified process water is assumed. Air-cooled HVAC is an explicit water-design assumption. Actual programs require a new demand inventory.','small'))
    add(PageBreak())

    add(P('Separate clean and reused water','title'))
    add(draw_flow())
    add(P('Treatment and operating sequence','h'))
    add(P('<b>Rain collection.</b> Use the full roof and 600 m2 of sealed canopy underdeck. Protect PV access and drainage. Leaf screens and first-flush diversion precede the buried cistern. The assumed annual 85% capture fraction is split explicitly from 5% first flush and 10% wetting/evaporation loss.'))
    add(P('<b>Potable supply.</b> Fine filtration, ultrafiltration, source-specific carbon treatment if required, UV and residual disinfection feed a sealed potable tank. Do not release water until local drinking-water targets and commissioned treatment performance are met. Recovery of 98% is a water-yield assumption; it does not prove contaminant removal.'))
    add(P('<b>Reuse supply.</b> Collect only compatible washbasin/shower greywater. Exclude toilet and kitchen drains. Aerobic biological treatment, membrane filtration and disinfection yield an assumed 95% recovery. Air-gapped, separately filtered rainwater supplies the reuse deficit. Toilet, cleaning and drip-irrigation pipes are labeled and physically separate from potable pipes.'))
    add(P('<b>Safe failure.</b> Quality alarms isolate delivered water; off-spec greywater diverts to sewer. No untreated bypass is provided. Low cistern level triggers irrigation curtailment and an occupancy/service contingency. Curtailment is a failure to meet unrestricted demand, not a claimed water saving in the base KPI. Operator response and outage reliability require commissioning.'))
    add(P('The diagram summarizes main service paths. The graph also records rejects, first flush, overflow, consumptive losses, hot-water passage, eight water stocks and supporting electricity. Fire flow is deliberately unquantified.','small'))
    add(PageBreak())

    add(P('Size, fit and shared energy','title'))
    add(T([['Asset','Selected concept size','Check / limitation'],['Buried rain cistern','2 x 235 m3 total; 450 m3 usable + 20 m3 dead water','250 m2 including access within 950 m2 hardscape; 2.5 m water depth'],['Potable train / tank','10 m3/day feed; 10 m3 tank','Synthetic peak feed 4.59 m3/day; 5 m3 endpoint inventory'],['Greywater tank / train','5 m3 equalization; 6 m3/day feed','3.60 m3/day feed; 2 m3 reactor inventory'],['Rain makeup / reuse tank','3 m3/day feed; 10 m3 reuse tank','Synthetic peak feed 1.56 m3/day; 5 m3 endpoint inventory'],['Indoor equipment','30 m2 plant-room reservation','Uses existing building floor area; program/structure unconfirmed'],['Existing hot-water tank','2 m3, 60 C','Same asset as energy design; no additional tank credited']], [125,185,190]))
    add(P('No extra ground-area claim','h'))
    add(P('Keep the previous 5,000 m2 plan: building 1,700, canopy 750, access 950, landscape 1,500 and service area 100 m2. The cistern occupies subsurface hardscape; it does not remove 250 m2 from the land budget a second time. Confirm vehicle loading, uplift, groundwater, utilities and safe maintenance access. A 600 m2 collection deck is within the canopy reservation; it does not add PV capacity.'))
    add(P('Stored water is not storage capacity','h'))
    total_stock=sum(x['opening'] for x in l['stocks'].values())
    add(P(f"The simulated raw-tank opening and closing inventory is {c['scenarios'][0]['opening_total_stock_m3']:.3f} m3, including dead water; total modeled water inventory is {total_stock:.3f} m3. Potable, reuse, equalization, DHW and treatment vessels have explicit matched endpoints. Pipe hold-up is unresolved; equal opening/closing pipe states are assumed. All initial fills must be harvested before occupation."))
    add(P('Energy compatibility','h'))
    add(P(f"Water treatment, pumps and controls require an assumed {c['water_energy_MWh_year']:.3f} MWh/year. Reserve this within the existing 20.4 MWh/year site-services allowance, leaving {c['site_services_remaining_if_allocated_MWh_year']:.3f} MWh/year for other services. If entirely additional, including 1% distribution loss, the saved energy generation/use ratio remains {100*c['energy_ratio_if_all_water_load_additional']:.2f}% versus its 105% target. This is annual arithmetic, not motor sizing or power-outage assurance."))
    add(P(f"The saved 26.76 MWh/year useful DHW heat corresponds to {c['dhw_60C_draw_m3_year']:.3f} m3/year of 60 C water heated from 20 C. This is included in the 1,125 m3 potable total. It is a compatibility calculation, not evidence for the assumed hot-water schedule.",'small'))
    add(PageBreak())

    add(P('A closed annual service balance','title'))
    sewer=sum(x['value'] for x in l['flows'].values() if x['destination']=='cbsr2w_sewer')
    storm=sum(x['value'] for x in l['flows'].values() if x['destination']=='cbsr2w_storm')
    add(T([['Boundary water volume','Input m3/year','Output m3/year'],['Rain on selected roof and canopy','3,450.000','-'],['Storm outfall: first flush + overflow','-',f'{storm:,.3f}'],['Sanitary sewer: wastewater + treatment rejects','-',f'{sewer:,.3f}'],['Wetting, potable consumption and cleaning losses','-','467.500'],['Supplementary water to landscape soil','-','150.000'],['Total; annual stock change = 0','3,450.000','3,450.000']], [300,100,100]))
    add(P('The boundary is the operational water-service system across the building and site. Receiving landscape soil, storm and sanitary networks lie outside that functional boundary. Full-site rainfall, infiltration, evapotranspiration and flood routing are not balanced; their missing evidence is recorded explicitly.','small'))
    add(P('Monthly tank operation: base synthetic year','h'))
    rows=[['Month','Rain mm','Captured m3','Raw draw m3','Overflow m3','End stock m3']]
    for row in c['monthly_base']:rows.append([str(row['month']),f"{row['rainfall_mm']:.0f}",f"{row['captured_m3']:.1f}",f"{row['raw_draw_m3']:.1f}",f"{row['overflow_m3']:.1f}",f"{row['closing_stock_m3']:.1f}"])
    add(T(rows,[48,68,98,98,94,94]))
    add(P(f"Annual captured volume {c['captured_m3_year']:,.1f} = raw treatment feed {c['raw_requirement_m3_year']:,.3f} + overflow {c['raw_overflow_m3_year']:,.3f} m3. Greywater recycle is internal and adds no new rainwater credit. Each in-boundary asset balances separately; electricity is never added to a water-volume balance.",'small'))
    add(PageBreak())

    add(P('Test the dry periods','title'))
    add(draw_storage(c))
    rows=[['Alternative synthetic case','Demand served','Unmet m3/year','Result']]
    for s in c['scenarios']:rows.append([s['name'],f"{100*s['served_fraction']:.2f}%",f"{s['unmet_end_use_m3_year']:.2f}",'PASS' if s['passes'] else 'FAIL'])
    add(T(rows,[272,86,86,56]))
    add(P('Method and limits','h'))
    add(P('Distribute each assumed monthly rain total over events every five days, and spread occupied days through each month. Each day adds captured rainfall, spills above 450 m3 usable storage and meets potable demand first. Lost potable supply also reduces recoverable greywater. Repeat the same year to a cyclic endpoint, so opening stocks cannot hide an annual deficit. The 90- and 120-day dry intervals start on day 152; removed rainfall is redistributed elsewhere to preserve the 1,500 mm annual total.'))
    add(P(f"The volume-only threshold is {c['minimum_annual_rainfall_mm_for_volume_only']:.1f} mm/year at the assumed 85% capture rate, compared with {c['design_comparison']['rain_only_minimum_annual_rainfall_mm']:.1f} mm/year without recycling. That threshold ignores rainfall timing and is not a design drought standard. Seven synthetic cases are sensitivity tests, not a statistical reliability analysis."))
    add(P('Daily operation does not verify intraday greywater timing, distribution pressures, water age, storm peaks, equipment downtime, or treatment quality. A location-specific multi-year daily series, actual demand schedules and outage rules are needed before claiming dependable 100% annual service.','small'))
    add(PageBreak())

    add(P('Validation and completion gates','title'))
    add(P(f"Local checking covers {v['counts']['checks']} structural and numerical checks: the unchanged agreed model; typed properties and map records; unique IDs; labels of 1-30 characters; endpoints and acyclic containment; graph-ledger values; explicit stocks and flows; asset and boundary balances; daily capacities; cyclic storage; source coupling; and spatial arithmetic. There are {v['counts']['assets']} asset twins, one boundary, {v['counts']['stocks']} stocks, {v['counts']['flows']} quantified flows and {v['counts']['boundary_exchanges']} exchanges."))
    add(T([['Evidence still required','Practical consequence'],['Location, rain record and actual campus program','Annual and drought autonomy cannot yet be certified. Obtain multi-year daily weather and a full demand audit.'],['Source chemistry, microbial targets and jurisdiction','Potable treatment, reuse permissions, monitoring limits and operator responsibilities need qualified design and approval.'],['Soils, structures, utilities and drainage outlets','Tank buildability, buoyancy, storm peaks and permitted sewer/storm discharge remain unverified.'],['Fixture counts, pump duty, power and reliability','Pressure, intraday storage, water age, emergency operation and treatment downtime need commissioning tests.'],['Fire hydraulics and municipal use rules','Fire capacity, reserve and testing supply are unresolved; no domestic municipal fallback is provided.'],['Costs, chemical/media use, solids and ecological impacts','No cost optimum, embodied-material balance or full landscape hydrology claim is made.']], [210,290]))
    add(P('Reproduce and import','h'))
    add(P('<font name="Courier">python calculations.py --check</font><br/><font name="Courier">python calculations.py --reproduce /new/empty/directory</font><br/><font name="Courier">python build-report.py --output /new/path/design-report.pdf</font>','small'))
    add(P('JSON checks use the Python standard library. The report renderer needs ReportLab. Writers reject existing destinations. graph.json uses the Azure Digital Twins Explorer envelope and includes all five agreed DTDL v2 model definitions. If equivalent models are already loaded, avoid re-upload conflicts; use the exported graph with its model list removed in a separate import working copy. Import Graph, review, then Save. Actual Azure import and official DTDL-parser validation were not performed.'))
    add(P('Scope a query with <font name="Courier">SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, \'cbsr2w_\')</font>. Do not delete unrelated twins. These files are a separate water design; energy files remain unchanged.','small'))
    add(P('Sources and provenance','h'))
    add(P('Only the present request, ctl/01.txt, the saved energy design at commit d1a8fd39d8735fa8578f646f764386391a325066, and the original Environmental Metabolism Modeling skill and references supplied design context. All new numeric inputs are labeled assumptions. Microsoft Learn, "Use Azure Digital Twins Explorer", import/export section, was reviewed solely for export workflow: https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph.','small'))
    def footer(canv,doc):
        canv.saveState();canv.setStrokeColor(colors.HexColor('#C7D7D7'));canv.line(48,43,548,43);canv.setFont('Helvetica',7);canv.setFillColor(MUTED);canv.drawString(48,31,'CAMPUS BUILDING + SITE  |  WATER RUN 2  |  CONDITIONAL CONCEPT');canv.drawRightString(548,31,f'{doc.page}');canv.restoreState()
    class FixedCanvas(canvas.Canvas):
        def __init__(self,*args,**kwargs):kwargs['invariant']=1;super().__init__(*args,**kwargs)
    doc=SimpleDocTemplate(str(output),pagesize=(596,842),leftMargin=48,rightMargin=48,topMargin=48,bottomMargin=56,title='Campus building and site - water run 2',author='Environmental Metabolism Modeling',subject='Conditional water-autonomy design with populated DTDL graph and reproducible balances')
    doc.build(story,onFirstPage=footer,onLaterPages=footer,canvasmaker=FixedCanvas)
    print(output)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=pathlib.Path);args=p.parse_args();build(args.output.resolve())
