"""Render the conditional garden-shore design from its calculation and ledger files.

Inputs are intentionally limited to calculations.json, ledger.json and optional
validation-results.json. No environmental evidence is fetched by this renderer.
"""
from pathlib import Path
import json
import textwrap
from collections import Counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle, FancyBboxPatch, Polygon, FancyArrowPatch

ROOT = Path(__file__).resolve().parent
calc = json.loads((ROOT / "calculations.json").read_text(encoding="utf-8-sig"))
ledger = json.loads((ROOT / "ledger.json").read_text(encoding="utf-8-sig"))
vp = ROOT / "validation-results.json"
validation = json.loads(vp.read_text(encoding="utf-8-sig")) if vp.exists() else None
g, q, p = calc["geometry"], calc["quantities"], calc["pilot"]
INK, MUTED, GREEN, TEAL = "#17352E", "#5B6B65", "#29735B", "#208B95"
PAPER, PALE, LINE, AMBER = "#FFFFFF", "#F0F5F1", "#D4DFD7", "#A86E2E"
plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":10,
                     "pdf.fonttype":42, "axes.titleweight":"bold"})
W, H = 8.27, 11.69

def n(v, d=0):
    return f"{v:,.{d}f}"

def text(ax, x, y, s, size=10, color=INK, weight="normal", width=None,
         linespacing=1.4, ha="left"):
    if width:
        s = "\n".join(textwrap.fill(t, width=width, break_long_words=False,
                                  break_on_hyphens=False) for t in s.split("\n"))
    ax.text(x, y, s, transform=ax.transAxes, va="top", ha=ha, fontsize=size,
            color=color, fontweight=weight, linespacing=linespacing)

def rule(ax, y):
    ax.plot([.075,.925], [y,y], transform=ax.transAxes, color=LINE, lw=.8)

def label(ax, y, s):
    text(ax,.075,y,s.upper(),8.5,TEAL,"bold")

def page(pdf, num, title, subtitle=""):
    fig=plt.figure(figsize=(W,H), facecolor=PAPER)
    ax=fig.add_axes([0,0,1,1]); ax.set_axis_off()
    text(ax,.075,.955,"GARDEN LAKE SHORE  /  CONDITIONAL CONCEPT",8.2,GREEN,"bold")
    rule(ax,.932)
    text(ax,.075,.908,title,25,INK,"bold")
    if subtitle: text(ax,.075,.861,subtitle,10,MUTED,width=88)
    rule(ax,.055)
    text(ax,.075,.039,"DESIGN SCENARIO  |  C0-C1 commissioning inventory",7.7,MUTED)
    text(ax,.925,.039,f"{num:02d} / 08",7.7,MUTED,ha="right")
    return fig,ax

def finish(pdf,fig):
    pdf.savefig(fig); plt.close(fig)

def box(ax,x,y,w,h,title,body=None,color=PALE,title_size=12,body_size=10):
    ax.add_patch(FancyBboxPatch((x,y-h),w,h,boxstyle="round,pad=0.008,rounding_size=0.009",
                               facecolor=color,edgecolor="none",transform=ax.transAxes))
    text(ax,x+.018,y-.018,title,title_size,GREEN,"bold")
    if body: text(ax,x+.018,y-.055,body,body_size,INK,width=max(20,int(w*100)))

def table(ax, x, y, widths, headers, rows, row_h=.048, size=9.5):
    total=sum(widths)
    ax.add_patch(Rectangle((x,y-row_h),total,row_h,facecolor=GREEN,transform=ax.transAxes))
    xx=x
    for w,s in zip(widths,headers):
        text(ax,xx+.012,y-.013,s,size,"white","bold",width=max(8,int(w*100)))
        xx+=w
    yy=y-row_h
    for i,row in enumerate(rows):
        ax.add_patch(Rectangle((x,yy-row_h),total,row_h,facecolor=PALE if i%2==0 else "white",transform=ax.transAxes))
        xx=x
        for w,s in zip(widths,row):
            text(ax,xx+.012,yy-.012,str(s),size,INK,width=max(8,int(w*105)))
            xx+=w
        yy-=row_h
    return yy

def node(ax,x,y,w,h,title,detail,external=False):
    ax.add_patch(FancyBboxPatch((x,y-h),w,h,boxstyle="round,pad=.008,rounding_size=.008",
                               transform=ax.transAxes,facecolor="#FBF8F2" if external else PALE,
                               edgecolor="#D4BD97" if external else LINE,lw=.8))
    text(ax,x+.012,y-.013,title,9.1,INK,"bold",width=int(w*107))
    text(ax,x+.012,y-.049,detail,8.6,MUTED,width=int(w*109))

def arrow(ax,start,end,label_s=None,label_xy=None):
    ax.add_patch(FancyArrowPatch(start,end,arrowstyle="-|>",mutation_scale=10,
                                 color=TEAL,lw=1.35,transform=ax.transAxes))
    if label_s and label_xy: text(ax,*label_xy,label_s,8.7,TEAL,ha="center")

with PdfPages(ROOT/"design-report.pdf",metadata={"Title":"Garden lake shore - conditional restoration concept",
                "Author":"Environmental metabolism design study", "Subject":"Scenario quantities, inventory balances, decision gates and unresolved outcomes"}) as pdf:
    # 1 - decision brief
    fig,ax=page(pdf,1,"A native shoreline,\nsubject to site evidence")
    text(ax,.075,.797,"Public garden lake restoration",13,GREEN,"bold")
    text(ax,.075,.763,
         f"A conditional regrading, emergent-bench and meadow-buffer package for {n(g['treated_length_m']/1000,2)} km of a {n(calc['provided']['shoreline_m']/1000,1)} km shoreline. The purpose is to restore native habitat, reduce bank erosion and improve lake water quality.",11,width=85)
    cards=[(f"{n(calc['provided']['lake_area_ha'])} ha","Existing lake surface"),
           (f"{n(g['treated_share_percent'])}%","Scenario shoreline extent"),
           (f"{n(g['land_corridor_m2']/10000,3)} ha","Landward corridor required")]
    for i,(a,b) in enumerate(cards):
        x=.075+i*.291
        box(ax,x,.652,.268,.108,a,b,title_size=24,body_size=8.9)
    label(ax,.502,"One package, phased")
    total=calc['provided']['shoreline_m']; xx=.075; bar_y=.447
    segments=[(p['length_m'],TEAL),(g['treated_length_m']-p['length_m'],GREEN),(g['deferred_length_m'],"#CFD8D2")]
    for amount,color in segments:
        ww=.85*amount/total
        ax.add_patch(Rectangle((xx,bar_y),ww,.025,facecolor=color,transform=ax.transAxes)); xx+=ww
    text(ax,.075,.43,f"{n(p['length_m'])} m pilot",9,TEAL,"bold")
    text(ax,.30,.43,f"{n(g['treated_length_m'])} m total proposed",9,GREEN,"bold")
    text(ax,.925,.43,f"{n(g['deferred_length_m'])} m deferred",9,MUTED,ha="right")
    text(ax,.075,.393,"The pilot is included in the proposed extent. Deferred reaches receive no restoration or erosion-reduction credit.",9.5,MUTED,width=93)
    label(ax,.328,"Design direction")
    text(ax,.075,.298,"1  Lay back selected vertical turf banks to a planted 4H:1V slope.\n2  Excavate a shallow emergent bench landward of the present shore.\n3  Establish a 5 m meadow buffer with no routine mowing or fertilizer.",10.4,width=88,linespacing=1.8)
    box(ax,.075,.183,.85,.095,"Decision status: feasibility unresolved",
        "The corridor is not evidenced as available. Inventory closure does not establish bank stability, ecological recovery or lake-water improvement.",title_size=11.6,body_size=9.6,color="#FBF4E9")
    finish(pdf,fig)

    # 2 - section and exact takeoff
    fig,ax=page(pdf,2,"The bank section sets the scale","Illustrative uniform cross-section; actual levels, soils, stages and corridor widths require survey.")
    sec=fig.add_axes([.075,.535,.85,.255])
    h=g['bank_height_m']; bw=g['bench_width_m']; run=g['bank_run_m']; buf=g['buffer_width_m']; d=g['bench_depth_below_normal_water_m']; end=bw+run+buf
    sec.set_xlim(-2.4,end+.5); sec.set_ylim(-.85,3.4); sec.set_aspect('equal',adjustable='box')
    sec.add_patch(Polygon([(-2.4,-.85),(0,-.85),(0,0),(-2.4,0)],color="#CFE8ED"))
    sec.add_patch(Polygon([(0,-.85),(end+.5,-.85),(end+.5,h),(bw+run,h),(bw,0),(bw,-d),(0,-d)],facecolor="#D4C6AB",edgecolor="none"))
    sec.add_patch(Polygon([(0,-d),(bw,-d),(bw,0),(bw+run,h),(0,h)],facecolor="#F5E8CA",edgecolor="none",alpha=.8))
    sec.plot([0,end],[h,h],ls=(0,(4,3)),color=MUTED,lw=1.1)
    sec.plot([0,0],[0,h],ls=(0,(4,3)),color=MUTED,lw=1.1)
    sec.plot([0,bw,bw,bw+run,end],[-d,-d,0,h,h],color=GREEN,lw=2.4)
    sec.plot([-2.4,bw],[0,0],color=TEAL,lw=1.2)
    sec.scatter([bw],[0],s=42,color=AMBER,zorder=5)
    sec.text(-2.2,.1,"Lake",fontsize=9,color=TEAL)
    sec.text(3.5,1.08,"4H:1V",fontsize=10,color=GREEN,rotation=14)
    sec.text(6.5,2.2,"Assumed existing bank-top grade",fontsize=8.5,color=MUTED)
    for a,b,lab in [(0,bw,"1.5 m bench"),(bw,bw+run,"8.0 m bank run"),(bw+run,end,"5.0 m buffer")]:
        sec.annotate("",xy=(a,2.7),xytext=(b,2.7),arrowprops=dict(arrowstyle="|-|",color=INK,lw=.8,mutation_scale=7))
        sec.text((a+b)/2,3.06,lab,ha="center",fontsize=8)
    sec.text(.08,-.73,"Bench: 0.3 m below normal water",fontsize=8,color=TEAL)
    sec.annotate("Toe module (conditional)",xy=(bw,0),xytext=(5.5,-.65),fontsize=8,color=AMBER,
                 arrowprops=dict(arrowstyle="-",color=AMBER,lw=.8))
    sec.annotate("",xy=(-.9,0),xytext=(-.9,h),arrowprops=dict(arrowstyle="|-|",color=INK,lw=.8))
    sec.text(-1.1,1,"2.0 m",ha="right",fontsize=8,rotation=90,va="center")
    sec.set_axis_off()
    text(ax,.075,.525,"Equal horizontal and vertical scales. Dashed: assumed surface; pale: cut prism. Bench cut depth is 2.3 m. Landward excavation preserves existing open water but adds land and excavation demand.",8.5,MUTED,width=102)
    rows=[("Landward setback",f"{n(g['landward_setback_m'],1)} m","Bench + bank run + buffer"),
          ("Bank surface",f"{n(g['bank_surface_m2'],1)} m²","Planting and blanket basis"),
          ("Emergent bench",f"{n(g['bench_m2']/10000,3)} ha","Excavated landward; no lakeward fill"),
          ("Meadow buffer",f"{n(g['buffer_m2']/10000,2)} ha","Existing substrate retained"),
          ("Land corridor",f"{n(g['land_corridor_m2']/10000,3)} ha","Plan area; availability unknown")]
    table(ax,.075,.455,[.24,.18,.43],["Geometry", "Base scenario", "Interpretation"],rows,row_h=.047,size=9)
    label(ax,.148,"Area is not treatment capacity")
    text(ax,.075,.12,f"The {n(g['bench_m2']/10000,3)} ha bench equals {n(g['wet_bench_percent_of_existing_lake'],1)}% of existing lake area. A nominal wetted extent of {n(g['scenario_lake_m2']/10000,3)} ha follows only if the assumed water level is maintained. No lake treatment capacity is inferred.",9.3,MUTED,width=98)
    finish(pdf,fig)

    # 3 - inventory graph
    fig,ax=page(pdf,3,"Assets and commissioning flows","Arrows show C0-C1 total transfers, not annual operating rates. Systems retain separate units.")
    text(ax,.075,.812,"OUTSIDE ALLOCATED LOTS",8.4,AMBER,"bold")
    text(ax,.43,.812,"INSIDE THE DESIGN BOUNDARY",8.4,GREEN,"bold")
    node(ax,.075,.767,.245,.12,"Native plant nursery",f"{n(q['all_plugs'])} accepted rooted units",True)
    for y,aid,key in [(.767,'glh_bank','bank_plugs'),(.627,'glh_bench','bench_plugs'),(.487,'glh_buffer','buffer_plugs')]:
        node(ax,.54,y,.385,.107,ledger['assets'][aid]['displayName'],f"Closing stock: {n(q[key])} planting units")
        arrow(ax,(.327,.701),(.532,y-.052))
    text(ax,.075,.609,"Accepted installed minimum only. Species identity, gross procurement losses and future survival are unresolved.",9,MUTED,width=29)
    rule(ax,.347)
    node(ax,.075,.319,.245,.112,"Product supplier",f"{n(q['toe_modules'])} nominal 2 m modules\n{n(q['blanket_gross_m2'])} m² blanket",True)
    node(ax,.54,.319,.385,.112,"Toe + bank blanket","Separate inventories; no material-mass equivalence")
    arrow(ax,(.327,.263),(.532,.263))
    text(ax,.432,.247,"C0-C1",8.3,TEAL,ha="center")
    rule(ax,.193)
    node(ax,.075,.171,.235,.070,"Cut-prism soil",f"{n(q['soil_export_m3'])} m³")
    node(ax,.382,.171,.235,.070,"Staging bays","Closing stock: 0 m³")
    node(ax,.69,.171,.235,.070,"Offsite soil receiver",f"{n(q['soil_export_m3'])} m³",True)
    arrow(ax,(.319,.136),(.374,.136)); arrow(ax,(.625,.136),(.682,.136))
    text(ax,.075,.074,"Soil volumes throughout: original in-situ equivalent. Receiver and acceptance remain unconfirmed.",8.3,MUTED)
    finish(pdf,fig)

    # 4 - balance and takeoff
    fig,ax=page(pdf,4,"What the numbers close","The quantified model closes installation inventories. Environmental operating balances remain incomplete.")
    rows=[]
    names={'habitat':"Accepted plants",'soil':"Cut-prism soil",'toe_modules':"Toe modules",'blanket':"Blanket product"}
    units={'habitat':"units",'soil':"m³ in situ eq.",'toe_modules':"modules",'blanket':"m² product"}
    for k,b in calc['boundaryBalances'].items():
        rows.append((names[k]+"\n"+units[k],n(b['opening']),n(b['imports']),n(b['exports']),n(b['closing']),n(b['residual'])))
    table(ax,.075,.797,[.225,.125,.125,.125,.125,.125],["Inventory / unit","Open","Import","Export","Close","Residual"],rows,row_h=.065,size=8.9)
    text(ax,.075,.45,"Residual = opening + imports - exports - closing. Internal soil staging transfers are not counted as additional boundary imports or exports.",9.4,MUTED,width=96)
    label(ax,.398,"Takeoff detail")
    rows=[("Native bank",f"{n(q['bank_plugs'])} units",f"{n(calc['planting']['bank_density_per_surface_m2'])} / m² sloping surface"),
          ("Native buffer",f"{n(q['buffer_plugs'])} units",f"{n(calc['planting']['buffer_density_per_m2'])} / m² plan area"),
          ("Emergent bench",f"{n(q['bench_plugs'])} units",f"{n(calc['planting']['bench_density_per_m2'])} / m² plan area"),
          ("Excavation",f"{n(q['soil_export_m3'])} m³",f"{n(q['bank_cut_m3'])} bank + {n(q['bench_cut_m3'])} bench"),
          ("Blanket",f"{n(q['blanket_gross_m2'])} m²",f"{n(q['blanket_net_m2'],1)} net + 10% allowance")]
    table(ax,.075,.365,[.24,.21,.40],["Item","Quantity","Basis"],rows,row_h=.041,size=8.9)
    text(ax,.075,.106,"Zero opening applies to new installations, not existing ecosystems. Unknown rejects, offcuts, retained soil, density, moisture and fuel remain unresolved; soil volume bookkeeping is not a mass-conservation proof.",8.8,MUTED,width=107)
    finish(pdf,fig)

    # 5 - sensitivity
    fig,ax=page(pdf,5,"Height changes the burden","The 2.0 m bank height is an assumption. The supplied site description establishes only that banks exceed 1.5 m.")
    sens=calc['height_sensitivity']; hs=[s['bank_height_m'] for s in sens]
    for left,key,color,title,ylab in [(.085,'excavation_m3_in_situ',AMBER,"Soil export","thousand m³ in situ eq."),(.535,'land_corridor_ha',GREEN,"Land corridor","ha")]:
        chart=fig.add_axes([left,.554,.36,.217])
        vals=[s[key]/1000 if key.startswith('excavation') else s[key] for s in sens]
        chart.plot(hs,vals,color=color,marker='o',lw=2.0,ms=5)
        chart.axvline(g['bank_height_m'],color=LINE,ls='--')
        chart.set_title(title,loc='left',fontsize=11,color=INK,pad=10)
        chart.set_ylabel(ylab,fontsize=8.7,color=MUTED);chart.set_xlabel("Assumed bank height (m)",fontsize=8.7,color=MUTED)
        chart.set_xticks(hs);chart.tick_params(labelsize=8.7,colors=MUTED)
        chart.spines[['top','right']].set_visible(False)
        for k in ['bottom','left']:chart.spines[k].set_color(LINE)
        chart.grid(axis='y',color=LINE,lw=.5);chart.set_axisbelow(True)
    rows=[(f"{n(s['bank_height_m'],1)} m"+ ("  BASE" if s['bank_height_m']==h else ""),f"{n(s['setback_m'],1)} m",f"{n(s['land_corridor_ha'],4)} ha",f"{n(s['excavation_m3_in_situ'],1)} m³") for s in sens]
    table(ax,.075,.474,[.21,.18,.23,.23],["Height", "Setback", "Corridor", "Excavation"],rows,row_h=.045,size=9.2)
    label(ax,.22,"Trade-off and revision rule")
    text(ax,.075,.19,"Revise reach extent and section dimensions together when survey changes bank height or available width. Sensitivity holds length, slope, bench and buffer widths fixed; it does not test stability, flood behavior, waves or ice.",9.5,width=98)
    text(ax,.075,.12,"Garden outer area, budget, prices, haul distance, staging space and receiver acceptance are unknown. All-soil export and plug procurement are major delivery burdens. No cost, affordability or carbon-saving claim is made.",9.3,MUTED,width=98)
    finish(pdf,fig)

    # 6 - targets
    fig,ax=page(pdf,6,"Targets are tests, not forecasts","Management thresholds below are selected design judgments. They are not external standards or predicted effects.")
    blocks=[(.791,"H1  Restore native shoreline habitat",GREEN,
        f"Extent: {n(g['treated_length_m'])} m proposed, subject to corridor fit. By the end of the third growing season: at least 70% native live cover and no more than 10% invasive cover in each zone. First-season tagged nursery-cohort survival: at least 80%.",
        f"Modeled: {n(q['all_plugs'])} accepted rooted units at commissioning. Ecological recovery, habitat use and spatial feasibility remain unresolved."),
       (.555,"E1  Reduce erosion",AMBER,
        "By year 3: at least 50% reduction in annual bank-volume loss per treated metre, evaluated against prework profiles and comparable exposure/control reaches. No new progressive failures.",
        "Unresolved: baseline retreat, soil strength, seepage, lake-stage variation, waves and ice. No numerical erosion reduction has been calculated."),
       (.337,"W1  Improve lake water quality",TEAL,
        "By year 3: at least 20% reduction in growing-season median total phosphorus relative to baseline, interpreted with a reference/control lake or concurrent inflow and weather data. No deterioration in dawn dissolved oxygen.",
        "Phosphorus is a provisional diagnostic KPI; it is not established as the cause of poor water quality. Loads, internal release, water balance and chemistry remain unresolved; no removal credit is assigned.")]
    for yy,title,col,target,status in blocks:
        ax.add_patch(Rectangle((.075,yy-.017),.012,.021,facecolor=col,transform=ax.transAxes))
        text(ax,.105,yy,title,13,col,"bold")
        text(ax,.105,yy-.047,target,10.2,width=84)
        text(ax,.105,yy-.137,status,9.2,MUTED,width=93)
    text(ax,.075,.106,"Planting and buffer design jointly address habitat, erosion and runoff sources; gains remain unquantified. Deferred reaches may continue sediment loading. Plant counts do not establish biomass, biodiversity, food-web recovery or lake-wide outcomes.",9.2,MUTED,width=98)
    finish(pdf,fig)

    # 7 - implementation
    fig,ax=page(pdf,7,"Build evidence before expansion","Advance by decisions tied to measured conditions, with local redesign where the base section does not fit.")
    stages=[("01","Resolve the site envelope","Survey corridor widths, bank heights, lake levels, bathymetry, utilities, connections and existing habitat. Confirm permissions, public access and locally appropriate work windows."),
            ("02","Resolve ground, toe and soil handling","Assess bank stability, seepage, scour, wave and ice forces. Qualify excavated soil; secure an accepted receiver and construction access. Re-quantify revised details."),
            ("03",f"Construct the included {n(p['length_m'])} m pilot",f"Pilot takeoff: {n(p['excavation_m3_in_situ'])} m³ in-situ-equivalent soil and {n(p['land_corridor_m2']/10000,3)} ha corridor. Work in short reaches with sediment controls and safe refuge areas."),
            ("04","Review and stage the remaining reaches","Advance only after acceptable measured space, toe/bank behavior, plant establishment and construction water-quality controls. Retain the option to reduce scope or change the section.")]
    for i,(num,title,body) in enumerate(stages):
        yy=.791-i*.141
        text(ax,.075,yy,num,21,TEAL,"bold")
        text(ax,.155,yy,title,11.5,GREEN,"bold")
        text(ax,.155,yy-.035,body,9.4,width=85)
    label(ax,.204,"Operating and maintenance design")
    text(ax,.075,.174,"Use verified regional-native guilds and measured hydroperiods to zone planting. Protect valuable existing trees and habitat. Stop corridor fertilizer and direct mowing/clipping discharge; retain public routes outside works.",9.7,width=94)
    text(ax,.075,.112,"Inspect after storms and freeze-thaw events. Repair exposed soil and toe defects, diagnose plant failures before replacement, and control invasive plants. Keep dormant stems where safe. Biomass harvest and nutrient export are not assumed.",9.4,MUTED,width=97)
    finish(pdf,fig)

    # 8 - monitoring, validation and provenance
    fig,ax=page(pdf,8,"Measure, verify and revise","The report is a conditional concept and inventory model; it is not a construction specification.")
    table(ax,.075,.792,[.19,.66],["Evidence stream","Monitoring basis"],[
        ("Bank behavior","Permanent profiles and photo points before and after works, after major storms/ice and at least annually; compare exposure classes and controls."),
        ("Native vegetation","Stratified permanent plots by zone at commissioning and each growing season; distinguish cover, invasive cover, tagged survival and recruitment."),
        ("Lake response","Seasonal baseline where feasible; inlet, nearshore and open-water phosphorus, nitrogen, turbidity/TSS, temperature and dawn oxygen; paired inflow/storm measurements.")
        ],row_h=.087,size=9.2)
    label(ax,.404,"Validation and unresolved scope")
    if validation is None:
        vtext="Local validation-results.json was not available when this PDF was generated. Export checks are pending; the residual table reports calculation output only."
    else:
        # Detailed check nomenclature is maintained by the validator; read its summary,
        # with a deliberately bounded statement if its schema changes.
        st=validation.get('status',validation.get('overall',validation.get('passed')))
        if st is not None:
            vtext=f"Local checks: {str(st).upper()}, with {len(validation.get('errors',[]))} errors and {len(validation.get('warnings',[]))} warnings. The companion validation-results.json reports schema structure, graph-ledger agreement and inventory arithmetic; empirical assumptions remain unverified."
        else:
            vtext="Local validation file present; detailed results accompany the export. Local checks concern schema structure, graph-ledger agreement and inventory arithmetic."
    text(ax,.075,.375,vtext,9.4,width=98)
    text(ax,.075,.304,f"The ledger records {len(ledger['unresolved'])} unresolved quantities. Water, phosphorus, nitrogen, sediment, fuel, rejected planting units and material details are incomplete. Official DTDL parser and Azure import were not performed; geotechnical, hydraulic and ecological response models were not run.",9.4,MUTED,width=98)
    label(ax,.215,"Scope and provenance")
    text(ax,.075,.185,"Design inputs: the user's public-garden description and the invoked Environmental Metabolism Modeling skill. Numerical content is read from calculations.json and ledger.json; no past case, memory or environmental web evidence is used. Export documentation, if consulted by the package workflow, is not design evidence.",9.2,width=99)
    text(ax,.075,.106,"C0-C1 runs from before construction to commissioning of the full proposed package; calendar dates and duration are unresolved. Relative year-3 targets extend beyond that inventory period. Linked ledger records retain assumptions, time bases and schema limitations.",9.1,MUTED,width=99)
    finish(pdf,fig)

print(f"Created {ROOT / 'design-report.pdf'} (8 pages)")
