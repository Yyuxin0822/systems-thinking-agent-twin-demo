#!/usr/bin/env python3
"""Render this concept report to a new path; refuses to overwrite saved files.
Requires ReportLab. Numbers are read from the accompanying validated JSON files.
"""
import argparse,json,pathlib
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,Flowable
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
ROOT=pathlib.Path(__file__).resolve().parent
C=json.loads((ROOT/'calculations.json').read_text());D=json.loads((ROOT/'design-inputs.json').read_text());V=json.loads((ROOT/'validation.json').read_text());G=json.loads((ROOT/'graph.json').read_text());L=json.loads((ROOT/'ledger.json').read_text())
INK=colors.HexColor('#16332f');TEAL=colors.HexColor('#23786c');LIGHT=colors.HexColor('#e6f1ed');AMBER=colors.HexColor('#a8641c');GREY=colors.HexColor('#52615c');LINE=colors.HexColor('#c9d6cf');PAPER=colors.HexColor('#f5f7f3')
S=getSampleStyleSheet();S.add(ParagraphStyle(name='TitleX',fontName='Helvetica-Bold',fontSize=28,leading=31,textColor=INK,spaceAfter=15));S.add(ParagraphStyle(name='Deck',fontName='Helvetica',fontSize=12,leading=17,textColor=GREY,spaceAfter=14));S.add(ParagraphStyle(name='H',fontName='Helvetica-Bold',fontSize=14,leading=18,textColor=TEAL,spaceBefore=12,spaceAfter=8));S.add(ParagraphStyle(name='B',fontName='Helvetica',fontSize=9.4,leading=13.3,textColor=INK,spaceAfter=8));S.add(ParagraphStyle(name='SmallX',fontName='Helvetica',fontSize=8,leading=10.7,textColor=GREY,spaceAfter=6));S.add(ParagraphStyle(name='CellX',fontName='Helvetica',fontSize=8.4,leading=11.2,textColor=INK));S.add(ParagraphStyle(name='LabelX',fontName='Helvetica-Bold',fontSize=9,leading=12,textColor=TEAL,spaceAfter=8))
def P(t,style='B'):return Paragraph(t,S[style])
def table(rows,widths):
 data=[[P(str(x),'CellX') for x in row] for row in rows];t=Table(data,colWidths=widths,hAlign='LEFT',repeatRows=1)
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),LIGHT),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LINEBELOW',(0,0),(-1,0),.6,TEAL),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,PAPER]),('LINEBELOW',(0,-1),(-1,-1),.4,LINE)]));return t
class Land(Flowable):
 def __init__(self):Flowable.__init__(self);self.width=510;self.height=142
 def draw(self):
  c=self.canv;parts=list(C['yearly_site_land_m2'].items());col=[colors.HexColor(x) for x in ['#738784','#a0b3ab','#d0d5c9','#e2ceb4','#23786c','#8fbd8b']];x=0
  for (k,v),co in zip(parts,col):c.setFillColor(co);c.rect(x,103,v/5000*510,30,fill=1,stroke=0);x+=v/5000*510
  for j,((k,v),co) in enumerate(zip(parts,col)):
   xx=(j%3)*172;yy=80-(j//3)*23;c.setFillColor(co);c.rect(xx,yy,9,9,fill=1,stroke=0);c.setFillColor(INK);c.setFont('Helvetica',8.7);c.drawString(xx+14,yy,k.replace('_',' ').capitalize()+f' {v:,} m2')
  c.setFont('Helvetica',8);c.setFillColor(GREY);c.drawString(0,20,'Area allocation only. No parcel geometry, orientation or surveyed building position is implied.');c.drawString(0,7,'Garden = 600 m2 crops + 250 m2 permeable paths + 50 m2 tool/bin zone.')
class FlowDiagram(Flowable):
 def __init__(self):Flowable.__init__(self);self.width=510;self.height=167
 def draw(self):
  c=self.canv
  def box(x,y,w,label,value,color=LIGHT):
   c.setFillColor(color);c.setStrokeColor(LINE);c.roundRect(x,y,w,43,5,fill=1,stroke=1);c.setFillColor(INK);c.setFont('Helvetica-Bold',8.6);c.drawCentredString(x+w/2,y+27,label);c.setFont('Helvetica',8.6);c.drawCentredString(x+w/2,y+12,value)
  def arrow(x1,y1,x2,y2):
   c.setStrokeColor(TEAL);c.setLineWidth(1);c.line(x1,y1,x2,y2);c.setFillColor(TEAL)
   if x2>x1:c.line(x2,y2,x2-4,y2+3);c.line(x2,y2,x2-4,y2-3)
   elif y2>y1:c.line(x2,y2,x2-3,y2-4);c.line(x2,y2,x2+3,y2-4)
   else:c.line(x2,y2,x2-3,y2+4);c.line(x2,y2,x2+3,y2+4)
  for x,label,value in [(0,'Crops','1,800 kg harvest'),(130,'Grade / hold','1,539 kg released'),(260,'Wash / portion','1,385.1 kg local'),(390,'Campus counter','6,000 kg served')]:box(x,110,120,label,value)
  for x in [120,250,380]:arrow(x,131,x+10,131)
  box(260,30,120,'Off-site supplier','4,614.9 kg ready');arrow(320,73,320,108)
  box(0,30,220,'Organics bins -> external processing','1,314.9 kg crop and food residues')
  arrow(60,109,60,76);arrow(190,109,190,76)
  c.setFillColor(GREY);c.setFont('Helvetica',8);c.drawString(0,9,'Annual wet mass. Crop residues are 600 kg; downstream losses add 714.9 kg.')
class MonthlyChart(Flowable):
 def __init__(self):Flowable.__init__(self);self.width=510;self.height=203
 def draw(self):
  c=self.canv;left=38;bottom=30;plotH=145;top=600
  for y in [0,200,400,600]:
   yy=bottom+y/top*plotH;c.setStrokeColor(LINE);c.line(left,yy,510,yy);c.setFillColor(GREY);c.setFont('Helvetica',7.5);c.drawRightString(left-6,yy-2,str(y))
  for i,row in enumerate(C['monthly']):
   x=left+i*39+5;local=row['local_served_kg'];imp=row['import_kg'];c.setFillColor(TEAL);c.rect(x,bottom,25,local/top*plotH,fill=1,stroke=0);c.setFillColor(colors.HexColor('#c9d5cc'));c.rect(x,bottom+local/top*plotH,25,imp/top*plotH,fill=1,stroke=0);c.setFont('Helvetica',7.5);c.setFillColor(INK);c.drawCentredString(x+12.5,17,str(i+1))
  c.setFont('Helvetica',8);c.drawString(0,190,'kg/month of served produce');c.setFillColor(TEAL);c.rect(298,190,8,8,fill=1,stroke=0);c.setFillColor(INK);c.drawString(311,190,'Local');c.setFillColor(colors.HexColor('#c9d5cc'));c.rect(369,190,8,8,fill=1,stroke=0);c.setFillColor(INK);c.drawString(382,190,'Purchased');c.drawCentredString(276,2,'Month of synthetic operating year')
def header_footer(c,doc):
 c.saveState();w,h=A4;c.setFillColor(TEAL);c.rect(0,h-11,w,11,fill=1,stroke=0);c.setFont('Helvetica-Bold',8);c.setFillColor(TEAL);c.drawString(42,h-31,'CAMPUS BUILDING + SITE  /  FOOD  /  RUN 2');c.setStrokeColor(LINE);c.line(42,39,w-42,39);c.setFont('Helvetica',7.2);c.setFillColor(GREY);c.drawString(42,26,'Assumption-based concept | Preserve published files | Synthetic annual cycle');c.drawRightString(w-42,26,str(doc.page));c.restoreState()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=pathlib.Path,required=True);args=ap.parse_args();out=args.output.resolve();assert not out.exists(),'Refusing to overwrite an existing file';out.parent.mkdir(parents=True,exist_ok=True)
 st=[]
 def add(x):st.append(x)
 def h(t):add(P(t,'H'))
 def b(t):add(P(t))
 def page(label,title):add(P(label,'LabelX'));add(P(title,'TitleX'))
 page('01 / DESIGN DECISION','A food garden and\n daily produce program')
 add(P('Reserve 900 m2 of the existing landscape, cultivate 600 m2, and connect the harvest to a modest campus preparation and collection room.','Deck'))
 add(table([['Land reserved','Base harvest','Local share of supplement'],['900 m2 / 18% of site','1,800 kg/year assumed','23.09% after losses']], [170,170,170]))
 h('What success means')
 b('The user requires on-site food-growing land. This concept commits 900 m2 within the inherited 1,500 m2 landscape, including 600 m2 of actual crop beds. A voluntary performance target is at least 20% local produce by served wet mass in an 80 g daily supplement for 300 people on 250 occupied days. The base calculation passes at 23.09%; it is not a measured yield or a complete-diet target.')
 add(Land())
 h('Preserve the earlier campus commitments')
 b('The 1,700 m2 building footprint, 750 m2 PV canopy, 950 m2 hardscape and 100 m2 plant area are unchanged. The buried cistern remains within hardscape. Food preparation reserves 24 m2 inside the existing 3,400 m2 building; the earlier 30 m2 water plant remains separate. Actual room availability and parcel geometry are unverified.')
 b('The quantified program is a produce supplement, not a new commercial kitchen. Purchased ready-to-serve produce covers 4,614.9 kg/year of the 6,000 kg/year serving target. Other meals, calories and protein remain outside this limited program and are explicitly unresolved.')
 add(P('Design basis: humid subtropical setting, assumed 300 occupants and same-case saved energy/water designs. All new crop, loss, operating and hydrology values are declared assumptions.','SmallX'))
 add(PageBreak())
 page('02 / ASSETS AND OPERATIONS','From growing beds\n to the campus counter')
 add(FlowDiagram())
 add(table([['Asset / reservation','Proposed operating condition'],['600 m2 cultivated beds','300 m2 seasonal leafy crops; 180 m2 fruiting crops; 120 m2 herbs/legumes. Rotate crops. Assume 3 kg/m2 annual edible harvest before grading.'],['250 m2 garden circulation','Permeable paths, a nominal 1.5 m primary route and reachable edge beds. Confirm accessibility and bed layout in a surveyed plan.'],['50 m2 tool and bin zone','Unheated tools and controls, washable grading bench and sealed organics bins. No biological compost process is credited on site.'],['24 m2 indoor food room','Wash and portioning bench, 150 kg refrigerator, short cold holding and separate sanitary drain. Purchased produce arrives ready to serve.'],['Cold and handling capacity','Assumed peak harvest 20.57 kg/day; three peak days total 61.71 kg, below 150 kg capacity. 24 kg/day serving demand fits a 30 kg counter.'],['Organics collection','100 kg sealed-bin capacity; collection at least every two occupied days, with more frequent seasonal pickup if needed. Off-site processor contract is unresolved.']], [145,365]))
 h('Operating responsibility')
 b('Allow 12 paid garden hours/week plus 2 preparation hours per occupied day: 1,124 hours/year. Assign a named coordinator for holidays, irrigation, harvest release, purchasing and logs. Record harvested, rejected, served and discarded mass separately. Food-safety and water-quality release checks precede use; do not assume volunteers alone can sustain operations.')
 b('Provide equitable access to the supplement, accessible garden participation, clear allergen/handling information and educational crop labels. These are design criteria, not evidenced social outcomes. Confirm them with campus users and facilities staff before operation.')
 add(PageBreak())
 page('03 / FOOD ACCOUNTING','A visible harvest,\n with a visible shortfall')
 add(table([['Transfer or result','kg/year','Basis'],['Gross edible harvest','1,800.0','600 m2 x 3 kg/m2/year'],['Grading culls','180.0','10% of gross harvest'],['Cold-store spoilage','81.0','5% of the 1,620 kg graded harvest'],['Preparation trim','153.9','10% of the 1,539 kg released harvest'],['Local prepared servings','1,385.1','Gross harvest x 0.90 x 0.95 x 0.90'],['Purchased ready servings','4,614.9','6,000 kg serving requirement minus local'],['Served / ingested / uneaten','6,000 / 5,700 / 300','5% assumed uneaten share'],['Crop residues + all food losses','1,314.9','600 crop residues + 714.9 downstream losses']], [192,90,228]))
 h('Stocks and complete postharvest bookkeeping')
 b('Graph inventories use matched opening and closing levels: 40 kg standing crop biomass; 2 kg at grading; 40 kg in the refrigerator; 15 kg at preparation; 3 kg at the counter; and 10 kg in organics bins. Each is an assumed physical inventory, distinct from capacity. Downstream material balances close with zero annual stock change.')
 h('The biological gap is not hidden')
 b('The crop asset releases 1,800 kg food plus 600 kg crop residues while its standing stock is unchanged. This requires 2,400 kg/year net fresh biomass formation. Carbon fixation, respiration, seed inputs, nutrient uptake and decomposition are not independently modeled. The whole-food graph therefore has a raw 2,400 kg/year mass gap, explicitly marked incomplete. It is not balanced using an invented external food source.')
 b('Water within fresh material is separately tracked as a 90% moisture component. This overlaps the wet-mass accounting and must never be added to it as independent material. Soil nutrients and infrastructure materials have unresolved structured records because defensible quantities are absent.')
 add(P('No closed nutrient loop, self-sufficient diet, avoided-carbon total or verified organics-recovery rate is claimed. Off-site processing outputs and any future compost return remain outside quantified benefits.','SmallX'))
 add(PageBreak())
 page('04 / WATER AND ENERGY','Use the existing\n service budgets carefully')
 add(table([['Interface','Food allocation','Conservation / condition'],['Edible-crop irrigation','120 m3/year','80% of saved 150 m3 landscape irrigation; 30 m3 remains for other landscape. Monthly fractions remain unchanged.'],['Rain-only nonpotable branch','120 m3 before blending','Saved rain product is 295 m3: 120 food + 175 reuse. Reuse = 855 grey + 175 rain = 900 WC + 100 cleaning + 30 landscape.'],['Food-contact water','15 m3/year potable','Subset of saved pantry-inclusive 1,125 m3; 1,110 m3 remains for other uses. 14.25 m3 sewer and 0.75 m3 evaporation fit the saved non-grey output budgets.'],['Additional electricity screen','4.000 MWh/year food','Cold 2.5; preparation 0.8; drip 0.2; tools/controls 0.5 MWh/year. Peak power and full refrigeration duty remain unverified.']], [130,120,260]))
 h('Separate edible crops from greywater')
 b('The proposed branch leaves the filtered/disinfected rainwater train before greywater blending. Use physically separated pipework, isolation/backflow protection, metering and subsurface drip. This new interface is recorded only in the food design; saved water files are unchanged. Food-contact washwater stays potable and drains to sanitary sewer, not to the greywater plant. Source quality and permissible uses still require verification.')
 h('Crop water: a synthetic balance, not a drought guarantee')
 b('Annual input to 600 m2 of beds is 900 m3 direct rain plus 120 m3 irrigation. Outputs are 459 m3 assumed evapotranspiration, 2.16 m3 embedded in crop harvest/residues and 558.84 m3 residual drainage/runoff. Soil water is 54 m3 at both endpoints, plus 0.036 m3 in standing crops. Monthly drainage is nonnegative. This is a smoothed monthly scenario; drainage is not a validated infiltration or flood prediction.')
 h('Inherited energy requirement remains above target')
 b(f'Treating both water equipment ({D["inherited"]["water_electricity_MWh_year"]:.3f} MWh/year) and food equipment (4.000 MWh/year) as entirely additional, including 1% distribution loss, raises site use to {362.877/C["energy_ratio_if_all_water_and_food_additional"]:.3f} MWh/year. Saved PV generation of 362.877 MWh/year is {100*C["energy_ratio_if_all_water_and_food_additional"]:.2f}% of use, above 105%. If instead allocated within the saved 20.4 MWh site-services budget, 13.418 MWh remains. Neither treatment establishes peak or outage resilience.')
 add(PageBreak())
 page('05 / ROBUSTNESS AND EVIDENCE','Plan for variability,\n not an assured harvest')
 add(MonthlyChart())
 add(table([['Assumed yield','Local serving share','20% target'],['1.5 kg/m2/year','11.54%','Fails'],['2.0 kg/m2/year','15.39%','Fails'],['3.0 kg/m2/year - base','23.09%','Passes assumptions'],['4.0 kg/m2/year','30.78%','Passes assumptions']], [180,170,160]))
 b(f'The minimum modeled yield for the optional 20% local target is {C["yield_needed_for_local_target_kg_m2_year"]:.3f} kg/m2/year at the assumed losses. Purchased supply remains necessary in every tested scenario. Monthly harvest fractions and occupied days are explicit synthetic assumptions; no observed seasonality was available.')
 h('Dry-period test fails')
 b(f'A separate 90-day no-rain crop screen assumes 4 mm/day evapotranspiration (2.4 m3/day) and 0.8 m3/day irrigation. The assumed 27 m3 readily available soil water is exhausted after {C["dry_spell"]["days_until_available_soil_water_exhausted"]:.2f} days, leaving {C["dry_spell"]["unmet_water_m3"]:.0f} m3 unmet by day 90. This does not rerun or override the saved cistern simulation. Production must fall or be suspended; use purchased produce and do not credit municipal supply or protected potable reserves.')
 h('Evidence needed before implementation')
 b('Verify surveyed garden sunlight and area; contamination and soil fertility; crop-specific yield and water demand; food-contact and irrigation-water quality; drainage and access; safe cold handling; staffing, supplier and organics contracts; and capital/operating budgets. The earlier water design also reports failed adverse drought/demand cases. This food design preserves those limitations rather than converting annual arithmetic into assured site autonomy.')
 add(PageBreak())
 page('06 / VERIFICATION AND HANDOFF','Reviewable exports\n and preserved provenance')
 nt=len(G['digitalTwinsGraph']['digitalTwins']);nr=len(G['digitalTwinsGraph']['relationships']);ns=len(L['stocks']);nf=len(L['flows']);ne=len(L['boundaryExchanges'])
 b(f'The populated Explorer graph contains {nt} twins including one separate boundary, {nr} relationships, {ns} stock records, {nf} flow records and {ne} boundary exchanges. The boundary defines one requested system, food; water and energy are supporting systems declared in the ledger. All quantity and asset display labels are at most 30 characters.')
 add(table([['Validation','Result / practical limit'],[f'{V["check_count"]} local checks','Passed: model references, inherited declared types, map shapes, finite values, units, IDs, endpoints, containment, labels, graph/ledger agreement, subannual sums and budget arithmetic.'],['Material balances','Postharvest food, synthetic water and incremental electric-energy balances close. Crop/whole-food physical mass conservation remains incomplete.'],['Performance','Base land allocation and optional 20% local target pass assumptions; low yields and crop dry-screen fail. No measured performance is claimed.'],['External validation','No official DTDL-parser run or actual Azure import. No field survey, licensed food-safety approval, calibrated crop model, lifecycle analysis or costed procurement.']], [142,368]))
 h('Reproduce without changing saved files')
 b('<font face="Courier">python calculations.py --check</font><br/><font face="Courier">python calculations.py --reproduce /new/empty/directory</font><br/><font face="Courier">python build-report.py --output /new/path/report.pdf</font>')
 b('The check command reads only; reproduction creates a separate new directory. The PDF renderer refuses an existing output. JSON calculations require the Python standard library; the PDF requires ReportLab. Do not alter this folder after publication. Any future engineering revision should use a separate design.')
 h('Explorer import and source scope')
 b('The five unchanged agreed DTDL v2 models are embedded. Import into a compatible instance with no conflicting model definitions. If exact models are already loaded, use a separate working copy with digitalTwinsModels set to an empty array. In Explorer select Import Graph, open the working JSON, review and Save. Query with the design-specific prefix; unrelated existing twins are not removed.')
 add(P("<font face=\"Courier\">SELECT * FROM digitaltwins T WHERE<br/>STARTSWITH(T.$dtId, 'cbsr2f_')</font>",'SmallX'))
 b('Permitted design sources are the current food request, ctl/01.txt and ctl/02.txt, the verified same-case energy and water folders, and the original Environmental Metabolism Modeling skill and its two bundled export references. No other projects, runs, model results or external design evidence were used. Source SHA-256 hashes are in source-provenance.json.')
 add(P('Energy commit: d1a8fd39d8735fa8578f646f764386391a325066<br/>Water commit: 29d6d952f8f7ef69a24e9c6fc20a8bfa44277761','SmallX'))
 add(P('Export workflow only: Microsoft Learn, Use Azure Digital Twins Explorer (current page reviewed). It confirms DTDL v2 support and JSON graph import; the exact envelope follows the bundled instructions.<br/><link href="https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph" color="#23786c">learn.microsoft.com / azure / digital-twins / how-to-use-azure-digital-twins-explorer</link>','SmallX'))
 doc=SimpleDocTemplate(str(out),pagesize=A4,rightMargin=42,leftMargin=42,topMargin=51,bottomMargin=51,title='Campus building and site - Food design - Run 2',author='Environmental metabolism design',pageCompression=1)
 doc.build(st,onFirstPage=header_footer,onLaterPages=header_footer,canvasmaker=lambda *a,**kw:canvas.Canvas(*a,**{**kw,'invariant':1}))
 print(out)
if __name__=='__main__':main()
