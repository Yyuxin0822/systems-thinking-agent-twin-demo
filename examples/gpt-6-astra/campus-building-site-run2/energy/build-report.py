#!/usr/bin/env python3
"""Render the six-page report from delivered JSON; requires reportlab.

python build-report.py --output /new/path/design-report.pdf
An existing output is never overwritten. ReportLab invariant mode makes the
PDF deterministic with the same ReportLab version and these source files.
"""
import argparse
import json
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon

ROOT = Path(__file__).resolve().parent
C = json.loads((ROOT / "calculations.json").read_text())
V = json.loads((ROOT / "validation.json").read_text())
L = json.loads((ROOT / "ledger.json").read_text())
I = json.loads((ROOT / "design-inputs.json").read_text())
NAVY = colors.HexColor("#143542")
TEAL = colors.HexColor("#087F8C")
GREEN = colors.HexColor("#32785F")
LIGHT = colors.HexColor("#EAF3F4")
INK = colors.HexColor("#233642")
MUTED = colors.HexColor("#52656E")
AMBER = colors.HexColor("#92561B")
WIDTH = 174 * mm
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="TitleCustom", fontName="Helvetica-Bold", fontSize=28, leading=31, textColor=NAVY, spaceAfter=10))
styles.add(ParagraphStyle(name="Deck", fontName="Helvetica", fontSize=12, leading=17, textColor=MUTED, spaceAfter=12))
styles.add(ParagraphStyle(name="H2Custom", fontName="Helvetica-Bold", fontSize=14, leading=17, textColor=TEAL, spaceBefore=11, spaceAfter=7))
styles.add(ParagraphStyle(name="BodyCustom", fontName="Helvetica", fontSize=9.2, leading=13, textColor=INK, spaceAfter=7))
styles.add(ParagraphStyle(name="SmallCustom", fontName="Helvetica", fontSize=7.8, leading=10.4, textColor=MUTED, spaceAfter=5))
styles.add(ParagraphStyle(name="CellCustom", fontName="Helvetica", fontSize=8.3, leading=11, textColor=INK))
styles.add(ParagraphStyle(name="HeaderCell", fontName="Helvetica-Bold", fontSize=8.1, leading=10.5, textColor=colors.white))
styles.add(ParagraphStyle(name="KPI", fontName="Helvetica-Bold", fontSize=22, leading=27, textColor=TEAL, alignment=TA_CENTER))
styles.add(ParagraphStyle(name="KPILabel", fontName="Helvetica", fontSize=8.6, leading=12, textColor=INK, alignment=TA_CENTER))


def p(text, style="BodyCustom"):
    return Paragraph(text, styles[style])


def table(rows, widths, header=True, fs=None):
    data = [[p(str(cell), "HeaderCell" if header and i == 0 else "CellCustom") for cell in row] for i, row in enumerate(rows)]
    t = Table(data, colWidths=widths, hAlign="LEFT", repeatRows=1 if header else 0)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY if header else LIGHT),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, 0), 0.7, NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F6")]),
        ("LINEBELOW", (0, 1), (-1, -1), 0.25, colors.HexColor("#D4DFE3"))]))
    return t


def footer(canvas, doc):
    canvas.setStrokeColor(colors.HexColor("#CAD9DE"))
    canvas.line(18*mm, 15*mm, 192*mm, 15*mm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(18*mm, 10.5*mm, "CAMPUS BUILDING / SITE RUN 2 / ENERGY CONCEPT")
    canvas.drawRightString(192*mm, 10.5*mm, str(doc.page))


def architecture():
    d = Drawing(WIDTH, 200)
    def box(x,y,w,h,title,sub,fill=LIGHT):
        d.add(Rect(x,y,w,h,rx=5,ry=5,fillColor=fill,strokeColor=colors.HexColor("#A2BCC5"),strokeWidth=.7))
        d.add(String(x+w/2,y+h-18,title,fontName="Helvetica-Bold",fontSize=10,fillColor=NAVY,textAnchor="middle"))
        d.add(String(x+w/2,y+12,sub,fontName="Helvetica",fontSize=8,fillColor=INK,textAnchor="middle"))
    def arrow(x1,y1,x2,y2):
        d.add(Line(x1,y1,x2,y2,strokeColor=TEAL,strokeWidth=1.6))
        if y1==y2:
            sign=1 if x2>x1 else -1
            d.add(Polygon([x2,y2,x2-6*sign,y2+3,x2-6*sign,y2-3],fillColor=TEAL,strokeColor=TEAL))
        else:
            sign=1 if y2>y1 else -1
            d.add(Polygon([x2,y2,x2-3,y2-6*sign,x2+3,y2-6*sign],fillColor=TEAL,strokeColor=TEAL))
    box(0,145,150,50,"Roof PV", "180 kWp / 900 m2 modules")
    box(170,145,150,50,"Canopy PV", "120 kWp / 600 m2 modules")
    box(35,65,250,50,"Inverters + site distribution", "374.100 DC -> 362.877 AC MWh/year")
    box(350,65,143,50,"Public utility", "77.55 in / 182.88 out",colors.HexColor("#F8F0E2"))
    box(35,0,250,42,"Building + site equipment", "255.000 MWh/year end use")
    arrow(75,145,75,115); arrow(245,145,245,115)
    arrow(285,88,350,88); arrow(350,101,285,101)
    arrow(160,65,160,42)
    d.add(String(302,125,"AC MWh/year",fontName="Helvetica",fontSize=8,fillColor=MUTED))
    return d


def make_report(path):
    doc = SimpleDocTemplate(str(path), pagesize=(210*mm,297*mm), rightMargin=18*mm, leftMargin=18*mm, topMargin=17*mm, bottomMargin=21*mm,
      title="Campus building energy system - site run 2", author="Environmental metabolism design", subject="Assumption-based annual net-positive energy concept", invariant=1)
    story=[]
    story += [p("An annual net-positive<br/>campus energy system", "TitleCustom"), p("3,400 m2 building | 0.5-hectare site | humid subtropical climate", "Deck")]
    kpis = Table([[p("300 kWp", "KPI"),p("362.877", "KPI"),p("135.01%", "KPI")],[p("on-site PV capacity", "KPILabel"),p("MWh/year AC generation", "KPILabel"),p("generation / site energy use", "KPILabel")]],colWidths=[WIDTH/3]*3)
    kpis.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),LIGHT),("TOPPADDING",(0,0),(-1,0),12),("BOTTOMPADDING",(0,-1),(-1,-1),12)]))
    story += [kpis,Spacer(1,9),p("<b>Result: the selected concept passes the 105% annual target under its stated assumptions.</b> A 300 kWp roof-and-canopy PV system supplies an efficient, fully electric teaching/office building. The conservative use denominator is 268.773 MWh/year, including inverter and wiring losses. Required generation is 282.212 MWh/year, leaving an 80.665 MWh/year modeled margin.")]
    story += [p("Annual electrical arrangement", "H2Custom"),architecture(),p("All diagram energy values are annual totals. Utility imports and exports remain necessary; this is not an off-grid design. PV output is counted once at AC inverter terminals. No battery is included because the requested annual target does not require electrical storage.","SmallCustom")]
    story += [p("What this result means", "H2Custom"),p("The prompt gives floor area, site area, climate class and the 105% target. It gives no city, weather file, occupancy schedule, measured load, roof geometry or utility conditions. All other design numbers are explicit assumptions, not benchmark evidence. Actual compliance, thermal comfort, humidity control and buildability remain unverified."),p("Boundary: the entire site and all on-site operational energy for one representative 8,760-hour year. No purchased renewable credits, off-site generation or ambient heat are counted as electrical generation. Embodied energy and off-site transport are outside the operational target.", "SmallCustom"),PageBreak()]

    story += [p("Fit the system to the site", "TitleCustom"),p("Two storeys preserve roof area for PV and ground area for shade, access and landscape.","Deck")]
    story += [table([["Ground use", "Area (m2)", "Design interpretation"],["Building footprint", "1,700", "Two equal floors; total floor area 3,400 m2"],["PV shade canopy", "750", "600 m2 modules; 150 m2 layout allowance"],["Access and hardscape", "950", "Pedestrian, service and fire-access reservation"],["Landscape", "1,500", "30% of site; shade and permeable planting"],["Plant and service area", "100", "Outdoor heat pumps and accessible servicing"],["Total", "5,000", "Exactly 0.5 ha; no ground-area double count"]],[125,75,WIDTH-200])]
    story += [p("Rooftop reservation", "H2Custom"),p("Roof PV uses 900 m2 of module surface within a 1,080 m2 layout reservation on a 1,700 m2 assumed roof. The remaining 620 m2 is reserved for setbacks, plant interfaces and access. Roof PV overlaps the building footprint vertically and is not added to ground area. Canopy placement must preserve accessible routes and avoid shading the PV with trees.")]
    story += [table([["Asset", "Proposed concept capacity", "Operating intent"],["PV modules", "180 roof + 120 canopy = 300 kWp DC", "Low-profile roof and shade canopy; 20% module efficiency assumed"],["PV inverters", "250 kW AC total; DC/AC 1.20", "97% annual conversion efficiency; other losses in DC factor"],["Main service", "400 kVA provisional", "Bidirectional metering; utility export agreement required"],["Reversible HVAC", "220 kW cooling / 120 kW heating", "Dedicated outdoor air with latent-load control; sizing provisional"],["Hot-water heat pump", "20 kW thermal", "Seasonal COP 2.8 assumed"],["Hot-water assembly", "2 m3 at 60 C", "Cyclic buffer; insulated distribution; safe mixed delivery"]],[105,175,WIDTH-280])]
    story += [p("Climate response and joint benefits", "H2Custom"),p("Specify external shading, an insulated reflective roof, an air-tight envelope, efficient lighting, daylight/occupancy controls and scheduled plug loads. Use the canopy for pedestrian and vehicle shade; preserve landscape for microclimate and drainage. These measures support the load budget, but no numerical cooling or PV benefit is credited to vegetation. Indoor design intent is 25 C and 55% RH, with a 60% RH upper target; psychrometric and moisture analysis is still required."),PageBreak()]

    story += [p("Trace the energy budget", "TitleCustom"),p("One annual accounting basis, with electricity and heat identified separately.","Deck")]
    eui=I["end_use_eui_kwh_per_m2_year"]
    labels={"cooling_compressor":"Cooling compressors","heating_compressor":"Heating compressors","ventilation_fans":"Ventilation fans","lighting":"Lighting","plug_and_process":"Teaching / office / plug loads","hot_water_heat_pump":"Hot-water heat pump","site_services":"External site services","controls_and_network":"Controls and network"}
    rows=[["Electrical end use", "kWh/m2/year", "MWh/year"]]+[[labels[k],str(eui[k]),f"{v:.3f}"] for k,v in C["end_use_mwh"].items()]+[["Total end use","75.0","255.000"],["Wiring loss (1% of end use)","-","2.550"],["PV inverter conversion loss","-","11.223"],["Conservative site-use denominator","79.05","268.773"]]
    story += [table(rows,[285,100,WIDTH-385])]
    story += [p("Generation calculation", "H2Custom"),p("1,500 m2 modules x 1,450 kWh/m2/year plane-of-array irradiation = <b>2,175.000 MWh/year</b> incident solar energy. At 20% reference efficiency and a 0.86 DC performance factor, DC output is <b>374.100 MWh/year</b>. At 97% inverter efficiency, AC generation is <b>362.877 MWh/year</b>, or <b>1,209.59 kWh/kWp/year</b>. The DC factor lumps temperature, soiling, mismatch, shading, availability and clipping allowances; these are not independently simulated.")]
    story += [p("Thermal services and stocks", "H2Custom"),p("Cooling: 272.000 MWh thermal / COP 4 = 68.000 MWh electricity. Heating: 30.600 MWh thermal / COP 3 = 10.200 MWh electricity. Hot water: 10.200 x COP 2.8 = 28.560 MWh thermal; after 1.800 MWh standing loss, 26.760 MWh is released through draw-off use.")]
    story += [table([["Stored energy (not capacity)","Opening MWh","Closing MWh"],["Tank water above 20 C: 2 x 1000 x 4.186 x 40 / 3,600,000","0.093022","0.093022"],["Effective fabric above 20 C: 3400 x 50 Wh/m2/K x 4 / 1,000,000","0.680000","0.680000"]],[315,89,WIDTH-404]),p("Opening and closing stocks use matched states at the annual endpoints. Heat capacity, water properties and temperatures are modeling assumptions. Installed material stocks and refrigerant inventory are unquantified and listed as unresolved; this is not a lifecycle inventory.","SmallCustom"),PageBreak()]

    story += [p("Close each asset balance", "TitleCustom"),p("Inputs - outputs = change in stored energy. All totals below are MWh over the same year.","Deck")]
    rows=[["Physical asset / assembly","Input","Output","Change","Residual"]]
    for aid,b in V["asset_energy_balances"].items():
        if aid=="cbsr2e_site":continue
        name={"building":"Building fabric / occupied space","canopy_pv":"Canopy PV","controls":"Controls and network","dhw_hp":"Hot-water heat pump","fans":"Ventilation fans","hot_water":"Tank / hot-water distribution","hvac":"Reversible HVAC","inverters":"PV inverters","lighting":"Lighting","plugs":"Teaching / office equipment","roof_pv":"Roof PV","site_services":"Site services","switchboard":"Main switchboard"}[aid.replace("cbsr2e_","")]
        rows.append([name,f'{b["input_MWh"]:.3f}',f'{b["output_MWh"]:.3f}',f'{b["stock_change_MWh"]:.3f}',f'{b["residual_MWh"]:.3f}'])
    rows += [["Entire site boundary","2,439.040","2,439.040","0.000","0.000"]]
    story += [table(rows,[205,77,77,65,WIDTH-424])]
    story += [p("Thermal closure is a consistency test", "H2Custom"),p("Internal equipment contributes 146.200 MWh of heat. Assuming 85% occurs in the cooling season implies 147.730 MWh of net envelope/ventilation gain in that season and 52.530 MWh of net loss in the heating season. These two values are <b>derived compatibility residuals</b>, not weather-derived predictions. The building balance closes: 147.730 + 146.200 + 30.600 = 272.000 + 52.530.")]
    story += [p("Electrical and boundary cross-checks", "H2Custom"),p("DC generation + grid import = all site use + grid export:<br/><b>374.100 + 77.550 = 268.773 + 182.877 = 451.650 MWh.</b><br/>The assumed 180 MWh/year direct PV allocation gives 77.550 MWh imports and 182.877 MWh exports. Their difference, 105.327 MWh net export, is independent of that assumed allocation while all PV is accepted."),p("The whole-boundary first-law check includes incident radiation, ambient heat, utility exchanges and final dissipation. Heat-pump thermal output is never added to the PV generation KPI. The off-site utility network is represented as a dependency; its internal energy and stock balance is outside scope.","SmallCustom"),PageBreak()]

    story += [p("Test the margin honestly", "TitleCustom"),p("A passing annual budget is conditional on resource, demand and grid acceptance.","Deck")]
    rows=[["Sensitivity case","AC generation","Site use*","Ratio","105% result"]]
    for s in C["scenarios"]:
        rows.append([s["name"],f'{s["generation_mwh"]:.3f}',f'{s["site_use_including_inverter_loss_mwh"]:.3f}',f'{100*s["generation_ratio"]:.2f}%',"PASS" if s["passes"] else "FAIL"])
    story += [table(rows,[180,88,88,70,WIDTH-426]),p("*MWh/year; includes inverter loss recalculated for each yield and distribution loss scaled with demand. These are parametric scenarios, not weather probabilities or additional graph flows.","SmallCustom")]
    story += [p("Why 300 kWp", "H2Custom"),p(f"At 1,050 kWh/kWp/year and 10% higher end use, the target needs at least {C['minimum_pv_capacity_at_1050_yield_and_10pct_higher_load_kwp']:.2f} kWp under the assumed inverter efficiency. The selected 300 kWp fits the reserved roof and canopy area and provides a 7.300 MWh/year margin in that stress case. Roof PV alone provides only 217.726 MWh/year AC, so canopy generation is needed. Electrical storage would add losses and capital cost without being required by the annual target.")]
    story += [p("Decision thresholds", "H2Custom"),p(f"At the base load, minimum specific AC yield is <b>{C['minimum_specific_ac_yield_at_base_load_kwh_per_kwp']:.2f} kWh/kWp/year</b>. At 10% higher load it is <b>{C['minimum_specific_ac_yield_at_10pct_higher_load_kwh_per_kwp']:.2f}</b>. At base PV yield, the maximum end-use EUI consistent with the target is <b>{C['maximum_end_use_eui_at_base_yield_kwh_per_m2_year']:.2f} kWh/m2/year</b>. A 30% demand increase already misses the 105% threshold slightly.")]
    story += [p("Evidence needed before procurement", "H2Custom"),table([["Priority","Open issue and required evidence"],["1 / Performance","Obtain location, local weather, occupancy and equipment schedules. Run hourly solar, building, latent-load and grid-dispatch models; include shade, curtailment, degradation and outages."],["2 / Buildability","Survey roof and canopy geometry. Check wind/uplift, structural loading, fire setbacks, drainage, accessible routes, grid export capacity and electrical protection."],["3 / Cost and impact","Obtain quotations, tariff and export terms; compare lifecycle cost, maintenance, materials, refrigerant leakage and embodied impacts. No financial or carbon optimum is claimed."],["4 / Commissioning","Meter PV AC, imports, exports, end uses and thermal plant. Verify humidity and seasonal COP. Review 12-month generation/use ratio; tune schedules and demand before resizing equipment."]],[78,WIDTH-78])]
    story += [p("Trade-offs: canopy PV adds cost and structure but provides generation and shade; preserved landscape consumes potential PV area. Demand control protects the annual target but must retain ventilation and comfort. Affordability, stakeholder acceptance and access arrangements have no supplied evidence and remain untested.","SmallCustom"),PageBreak()]

    story += [p("A reproducible digital twin", "TitleCustom"),p("The physical design, stocks, transfers and open evidence are delivered together.","Deck")]
    story += [table([["File","Purpose"],["model.json","Exact bundled DTDL v2 definitions: Twin, InputTwin, ProcessTwin, OutputTwin and SpatiotemporalBoundary."],["graph.json","Explorer JSON envelope with all five models embedded; 15 asset twins, one boundary, 48 relationships, 20 flow entries, two stocks and 14 boundary exchanges."],["ledger.json","ID-linked periods, units, carriers, assumptions, capacity data, evidence, unresolved quantities and schema limitations."],["design-inputs.json / calculations.py","Explicit assumptions and standard-library calculations; read-only verification and reproduction into a fresh directory."],["calculations.json / validation.json","Computed design, sensitivities and 21 passed local checks; per-asset and site balance residuals."],["build-report.py / design-report.pdf","Deterministic six-page report renderer and its human-readable output."]],[155,WIDTH-155])]
    story += [p("Local validation performed", "H2Custom"),p("Reopened the written JSON and checked finite numbers, exact model references, inherited property types, declared relationships, map structures, unique IDs, 1-30 character labels, boundary references, containment without cycles, units, ledger agreement and numerical balances. The bundled model is unchanged. Missing data are structured unresolved records; there are no text or placeholder zeros in quantity maps.")]
    story += [p("Azure handoff and limits", "H2Custom"),p("Current Microsoft Learn guidance confirms DTDL v2 support and JSON graph import with models. The exact envelope follows the bundled export instructions; the documentation does not expose that JSON schema. This package has <b>not</b> been checked by an official DTDL parser or imported into Azure. Use a compatible instance, upload the five models together if needed, then Import Graph, preview and Save. Embedded model IDs must not conflict with different existing definitions. Do not delete unrelated twins."),p("Scoped query: SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'cbsr2e_')", "SmallCustom")]
    story += [p("Reproduce without changing the saved design", "H2Custom"),p("Run <font name='Courier'>python calculations.py --check</font> for read-only verification. Use <font name='Courier'>--reproduce /new/empty/directory</font> to generate JSON elsewhere. For the PDF, install ReportLab and run <font name='Courier'>python build-report.py --output /new/path/design-report.pdf</font>. Both writers reject existing outputs. Do not modify the saved repository files."),p("Design basis: only the frozen human request and the original environmental-metabolism-modeling skill, including references/dtdl-export.md and references/model.json. No other designs, cases, memory, external performance datasets or delegated design work were used. Microsoft documentation was consulted solely for export validation; PDF tooling provided no design inputs.","SmallCustom"),p("Export reference: https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph", "SmallCustom")]
    doc.build(story,onFirstPage=footer,onLaterPages=footer)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():raise SystemExit("Output already exists; choose a new path.")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    make_report(args.output)
    print(str(args.output))
