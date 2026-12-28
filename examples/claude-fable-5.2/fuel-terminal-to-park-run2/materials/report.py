#!/usr/bin/env python3
"""Builds figures/ and design-report.pdf from calculations.py results."""
import os, math, collections
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
import calculations as C
R = C.RESULT; HERE = C.HERE; q = R["q"]
os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
INK, INK2 = "#191919", "#666666"
COL = {"onsite": "#257de0", "recycled": "#f47230", "virgin": "#00b894", "waste": "#666666", "feed": "#257de0"}
LAB = {"onsite": "From site demolition rubble", "recycled": "Off-site recycled or reused", "virgin": "New material"}
NAME = {t[0]: t[3] for t in R["T"]}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK})

# ---- figure 1: material placed by asset and source class
assets = sorted(R["placed"], key=lambda k: R["placed"][k])
by = {a: collections.Counter() for a in assets}
for f in R["F"]:
    if f[2] in by: by[f[2]][f[6]] += f[5]
fig, ax = plt.subplots(figsize=(7.2, 3.4), dpi=200)
left = [0]*len(assets)
for cls in ("onsite", "recycled", "virgin"):
    vals = [by[a][cls] for a in assets]
    ax.barh(range(len(assets)), vals, left=left, color=COL[cls], height=0.55, label=LAB[cls], edgecolor="white", linewidth=1.2)
    left = [l+v for l, v in zip(left, vals)]
for i, a in enumerate(assets):
    ax.text(left[i]+120, i, f"{left[i]:,.0f} t", va="center", fontsize=8.5, color=INK)
ax.set_yticks(range(len(assets))); ax.set_yticklabels([NAME[a] for a in assets])
ax.set_xlabel("Material placed by park handover (t)"); ax.set_xlim(0, 10800)
ax.xaxis.grid(True, color="#e6e6e6", linewidth=0.6); ax.set_axisbelow(True)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color("#cccccc"); ax.tick_params(length=0)
ax.legend(frameon=False, loc="lower right", fontsize=8.5)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figures", "material-by-asset.png")); plt.close(fig)

# ---- figure 2: flow map
pos = {}
left_nodes = ["soil-depot", "glass-plant", "compost-facility", "cd-yard", "paver-plant", "readymix-plant", "steel-recycler", "timber-yard", "geotextile-supplier"]
mid_nodes = ["blending-pad", "crusher", "rubble-stockpile", "contaminated-soil"]
right_nodes = ["planted-terraces", "lawn-terrace", "rain-gardens", "paths-plazas", "gabion-walls", "pavilion-deck", "play-area"]
for i, n in enumerate(left_nodes): pos[n] = (0.0, 9.6 - i*1.05)
pos.update({"blending-pad": (4.2, 8.6), "crusher": (4.2, 5.0), "rubble-stockpile": (4.2, 3.3), "contaminated-soil": (4.2, 1.7)})
for i, n in enumerate(right_nodes): pos[n] = (8.4, 9.6 - i*1.2)
pos.update({"waste-facility": (0.0, -0.4), "soil-treatment": (4.2, -0.4)})
W, H = 2.5, 0.62
fig, ax = plt.subplots(figsize=(7.4, 6.6), dpi=200)
ax.add_patch(Rectangle((2.6, 0.9), 7.4, 9.5, fill=False, edgecolor=INK, linewidth=1.0, linestyle=(0, (4, 3))))
ax.text(2.7, 10.5, "Site boundary (2.6 ha), construction period", fontsize=8.5, color=INK, va="bottom")
ax.text(-1.25, 10.5, "Off-site suppliers", fontsize=8.5, color=INK, va="bottom")
pairs = collections.OrderedDict()
for f in R["F"]: pairs.setdefault((f[1], f[2]), collections.Counter())[f[6]] += f[5]
def edge(a, b, v, c, ls="-"):
    (x1, y1), (x2, y2) = pos[a], pos[b]
    if x1 < x2: xs, xe = x1+W/2, x2-W/2
    elif x1 > x2: xs, xe = x1-W/2, x2+W/2
    else: xs = xe = x1; y1, y2 = (y1-H/2, y2+H/2) if y1 > y2 else (y1+H/2, y2-H/2)
    lw = 0.6 + 0.045*math.sqrt(v)
    ax.plot([xs, xe], [y1, y2], color=c, linewidth=lw, alpha=0.75, solid_capstyle="butt", linestyle=ls, zorder=1)
    return lw
for (a, b), cnt in pairs.items():
    cls = max(cnt, key=cnt.get); v = sum(cnt.values())
    edge(a, b, v, COL[cls])
(x1, y1), (x2, y2) = pos["contaminated-soil"], pos["soil-treatment"]
ax.plot([x1, x2], [y1-H/2, y2+H/2], color=INK2, linewidth=1.6, linestyle=(0, (2, 2)), zorder=1)
ax.text(x1+0.12, (y1+y2)/2, "quantity unresolved (U01)", fontsize=7.5, color=INK2, va="center")
tot_out = collections.Counter(); tot_in = collections.Counter()
for f in R["F"]: tot_out[f[1]] += f[5]; tot_in[f[2]] += f[5]
for n, (x, y) in pos.items():
    ax.add_patch(FancyBboxPatch((x-W/2, y-H/2), W, H, boxstyle="round,pad=0.0,rounding_size=0.08", facecolor="white", edgecolor=INK, linewidth=0.9, zorder=3))
    v = tot_in[n] if n in right_nodes or n in ("waste-facility",) else tot_out[n]
    sub = f"{v:,.0f} t" if v else "t unresolved"
    if n == "crusher": sub = f"{tot_in[n]:,.0f} t in"
    if n == "blending-pad": sub = f"{tot_in[n]:,.0f} t blended"
    ax.text(x, y+0.11, NAME[n], ha="center", va="center", fontsize=7.6, color=INK, zorder=4)
    ax.text(x, y-0.16, sub, ha="center", va="center", fontsize=7.2, color=INK2, zorder=4)
ax.text(-1.25, 0.25, "Off-site receivers", fontsize=8.5, color=INK, va="bottom")
h = [plt.Line2D([0], [0], color=COL[k], lw=3) for k in ("onsite", "recycled", "virgin", "waste")]
ax.legend(h, ["Site rubble and products made from it", "Off-site recycled or reused", "New material", "Leaves site (recycling, disposal)"], frameon=False, fontsize=7.8, loc="lower right", bbox_to_anchor=(1.0, -0.075), ncol=1)
ax.set_xlim(-1.4, 10.1); ax.set_ylim(-1.0, 11.0); ax.axis("off")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figures", "flow-map.png")); plt.close(fig)

# ---- PDF
ss = lambda n, **k: ParagraphStyle(n, fontName=k.pop("fontName", "Helvetica"), textColor=colors.black, **k)
H1 = ss("h1", fontName="Helvetica-Bold", fontSize=18, leading=22, spaceAfter=4)
H2 = ss("h2", fontName="Helvetica-Bold", fontSize=12, leading=15, spaceBefore=10, spaceAfter=4)
B = ss("b", fontSize=9.2, leading=12.6, spaceAfter=5)
SM = ss("sm", fontSize=7.6, leading=9.6)
SMB = ss("smb", fontName="Helvetica-Bold", fontSize=7.6, leading=9.6)
CAP = ss("cap", fontSize=8, leading=10, spaceAfter=6)
def tbl(rows, widths, head=True):
    data = [[Paragraph(str(c), SMB if (head and i == 0) else SM) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w*mm for w in widths], repeatRows=1 if head else 0)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.black), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5), ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]))
    return t
n = lambda v, d=0: f"{v:,.{d}f}"
pct = lambda v, d=1: f"{100*v:.{d}f}%"
M2 = "m<super>2</super>"; M3 = "m<super>3</super>"
tp = R["total_placed"]; rev = R["revision"]
soil_reuse = sum(f[5] for f in R["F"] if f[1] == "soil-depot")
st = []
st += [Paragraph("Fuel terminal to park: materials system", H1),
 Paragraph("Design report, run 2. Generative environmental metabolism model of fill and construction materials for a 2.6 ha public park on a former fuel storage terminal. Single system: materials. Accounting period " + R["PERIOD"] + " (assumed 18-month construction). All masses in tonnes, as delivered.", B),
 Paragraph("1. Summary", H2),
 Paragraph(f"The park places <b>{n(tp)} t</b> of fill and construction material, of which <b>{pct(R['k1'])}</b> is recycled or reused and {n(R['virgin'])} t ({pct(R['virgin']/tp, 2)}) is new. No quarried aggregate, new topsoil or original site soil is used as fill. New material is limited to cement and fine sand inside recycled-aggregate pavers and concrete, a 10% non-recycled share of steel, and separation geotextile.", B),
 Paragraph(f"The 1,450 t of demolition rubble is crushed on site: {n(q['rca_onsite'],1)} t ({pct(R['k4'])}) becomes gabion stone, pavement sub-base and gravel path surfacing, {n(q['rebar'],1)} t of reinforcing steel goes to a steel recycler, and an assumed {n(q['rejects'],1)} t of unusable rejects goes to licensed disposal. <b>The rubble covers only {pct(R['onsite']/tp)} of what the park needs.</b> The rest of the recycled supply has to come from off-site streams, dominated by {n(soil_reuse)} t of certified clean surplus soil from other construction sites. That supply is not evidenced and is the main risk to the result.", B),
 Paragraph("The quantity of contaminated soil is not given and could not be estimated defensibly, so its stock and removal flow are recorded as unresolved and are left out of every balance. The design does not depend on it: all new fill depths are measured up from the exposed rock benches.", B),
 tbl([["KPI", "Definition", "Target", "Result", "Status"],
  ["KPI-1", "Recycled or reused share of all fill and construction material placed, by mass", ">= 95%", pct(R["k1"], 2), "Pass"],
  ["KPI-2", "Same, excluding growing media and mulch (so soil mass cannot hide the built elements)", ">= 90%", pct(R["k2"], 2), "Pass"],
  ["KPI-3", "Demolition rubble diverted from disposal (on-site reuse + steel recycling)", ">= 90%", pct(R["k3"]), "Pass, conditional on 5% reject assumption"],
  ["KPI-4", "Demolition rubble reused on site as aggregate", ">= 85%", pct(R["k4"]), "Pass, same condition"],
  ["KPI-5", "Contaminated original soil reused as backfill", "0 t", "0 t", "Pass by design; removal quantity unresolved"],
  ["KPI-6", "New quarried aggregate or new topsoil used as fill", "0 t", "0 t", "Pass, conditional on soil supply (U05)"]], [14, 82, 18, 18, 42]),
 Paragraph("2. Goals and how they were interpreted", H2),
 Paragraph("The brief sets one open goal: use recycled material instead of new material for fill and construction. It sets no numeric target, so the targets above are design judgment. Boundary: the 2.6 ha site, from the end of demolition to park handover. \"Recycled\" covers three classes that are tracked separately: material recovered from the site rubble, off-site recycled products (crushed concrete, glass aggregate and sand, compost, wood chip), and off-site reuse (surplus excavated soil, reclaimed timber). Manufactured products are split into their recycled-content mass and new-material mass, with only the former counted. Planting, water, energy, cost and carbon are outside this single-system request; where the materials design depends on them the dependency is listed in section 7.", B),
 Paragraph("A second, qualitative goal was added because the site is a public park on a former industrial waterfront: keep the terminal legible. Criterion: the cut rock steps stay visible and the crushed tank-base rubble is used where visitors see and touch it. Evidence: the stepped benches are kept without regrading, 4,000 " + M2 + " of rock and shoreline is left exposed, and the coarse rubble fills 420 m of gabion seat walls along the step edges. This was not scored numerically.", B),
 Paragraph("3. The design", H2),
 Paragraph("<b>Keep the cut.</b> The benches that held the tanks become the park terraces. There is no bulk regrading and no fill to restore a natural slope, which is the single largest saving against a conventional approach. <b>Remove, do not bury.</b> Contaminated soil is excavated down to rock and sent to a licensed off-site treatment facility; capping in place was rejected because a thin soil layer over rock drains straight to the water. <b>Build soil only where plants need it.</b> Depths vary by use instead of one blanket depth. <b>Put each recycled material where its weakness does not matter.</b> Crushed concrete is alkaline, so it goes under paving and into gabions, never into planting soil or planting drainage layers; those use pH-neutral crushed glass.", B),
 tbl([["Park asset", "Area", "Build-up (bottom to top)", "Placed (t)"],
  ["Planted terraces", "11,000 " + M2, "0.30 m reused subsoil (plus 0.40 m more over 1,500 " + M2 + " of tree zones), 0.20 m manufactured topsoil, 75 mm recycled wood chip mulch", n(R["placed"]["planted-terraces"], 1)],
  ["Lawn terrace", "3,000 " + M2, "Geotextile, 0.15 m crushed glass drainage layer, 0.15 m reused subsoil, 0.15 m manufactured topsoil", n(R["placed"]["lawn-terrace"], 1)],
  ["Rain gardens", "1,300 " + M2, "Geotextile, 0.15 m crushed glass drainage layer, 0.45 m bioretention media", n(R["placed"]["rain-gardens"], 1)],
  ["Paths and plazas", "5,200 " + M2, "Geotextile, 0.15 m crushed concrete sub-base on rock; half with glass sand bedding and 80 mm recycled-aggregate pavers, half with 60 mm self-binding crushed rubble gravel", n(R["placed"]["paths-plazas"], 1)],
  ["Gabion terrace walls", "420 m", "1.0 m high x 0.75 m wide baskets filled with 75-150 mm crushed site rubble, set back from the splash zone", n(R["placed"]["gabion-walls"], 1)],
  ["Pavilion and deck", "300 " + M2, "60 " + M3 + " recycled-aggregate concrete footings, 23 t steel (90% recycled content), 26 t reclaimed hardwood", n(R["placed"]["pavilion-deck"], 1)],
  ["Play area", "1,200 " + M2, "0.10 m crushed concrete sub-base, 0.30 m engineered wood fibre", n(R["placed"]["play-area"], 1)],
  ["Retained rock and shoreline", "4,000 " + M2, "Left as found. No material placed.", "0"],
  ["Total", "26,000 " + M2, "", n(tp, 1)]], [32, 20, 100, 22]),
 Spacer(1, 4),
 Paragraph("Manufactured topsoil is 60% reused soil, 20% recycled glass sand and 20% green waste compost by mass; bioretention media is 25 / 60 / 15. Both are blended on a pad inside the site. Two temporary assets do the processing: a mobile crusher and screen, and the blending pad. Both sit on ground that later becomes paving and both are empty at handover.", B),
 Paragraph("4. Assets and flows", H2),
 Image(os.path.join(HERE, "figures", "flow-map.png"), width=165*mm, height=165*mm*6.6/7.4),
 Paragraph("Figure 1. Material flows over the construction period. Line width scales with the square root of tonnage. Each box is one twin in graph.json. Values under supplier boxes are tonnes delivered; under park assets, tonnes received.", CAP),
 Image(os.path.join(HERE, "figures", "material-by-asset.png"), width=160*mm, height=160*mm*3.4/7.2),
 Paragraph("Figure 2. Material placed in each park asset by source class. New material is a thin sliver in paths and pavilion and too small to see in gabions and geotextile (" + n(R["virgin"], 1) + " t in total).", CAP),
 Paragraph("Flows recorded in graph.json (t over the period)", H2)]
rows = [["ID", "From", "To", "Quantity", "t", "Class"]]
CL = {"onsite": "site rubble", "recycled": "off-site recycled / reused", "virgin": "new", "waste": "leaves site", "feed": "feed"}
for f in R["F"]: rows.append([f[0], NAME[f[1]], NAME[f[2]], f[3], n(f[5], 2), CL[f[6]]])
for x in R["X"]: rows.append([x[0], NAME[x[1]], "(boundary exchange)", x[3], n(x[5], 2), "loss"])
st += [tbl(rows, [9, 31, 31, 66, 15, 22]),
 Paragraph("Stocks recorded in graph.json (t)", H2)]
rows = [["ID", "Asset", "Quantity", "Opening", "Closing"]]
for s in R["S"]: rows.append([s[0], NAME[s[1]], s[2], n(s[4], 2), n(s[5], 2)])
st += [tbl(rows, [9, 36, 93, 18, 18]),
 Paragraph("Opening is the start of the period, after demolition and before site works. Closing is park handover. Off-site twins carry no stock because they lie outside the boundary.", CAP),
 Paragraph("5. Validation", H2),
 Paragraph(f"calculations.py ran {len(R['checks'])} numerical checks and {len(R['exp'])} export integrity checks; all pass. The full list with values is in calculations.md and ledger.json. What they cover:", B),
 tbl([["Perspective", "What was checked", "Finding"],
  ["Physical and mathematical balance", "Inflow - outflow = change in stock for each of the 10 on-site assets with quantified flows, and for each of the 25 stocks. Crusher yield fractions against feed. Recipe fractions. Site boundary as a whole.", f"All close to zero. Boundary: {n(R['open_tot'],1)} opening + {n(R['cross_in'],1)} imports - {n(R['cross_out'],1)} exports and losses = {n(R['close_tot'],1)} t closing. The contaminated soil layer balance is incomplete (U01)."],
  ["Physical law (preliminary)", "Gabion wall as a gravity wall on rock: active thrust from 1.0 m of drained fill at 30 degrees, no surcharge.", f"Factor of safety {R['fs_ot']:.1f} against overturning and {R['fs_sl']:.1f} against sliding. Not a substitute for geotechnical design."],
  ["Performance evidence", "KPIs 1 to 6. Coarse fraction asked of the crusher.", f"KPIs pass. Gabion stone needs {pct(q['gabion_fill']/q['rca_onsite'])} of the crushed product at 75-150 mm, inside the 40% limit assumed for primary jaw crushing; needs a crushing trial. No dataset or simulation model was available; densities, yields and recycled contents are typical values, labelled as assumptions."],
  ["Spatial", "Land allocation against site area. Temporary works footprint.", f"Allocation sums to 26,000 m2. Rubble pile, crusher and blending pad need about {n(R['lay'])} m2, which fits on the future paths and plazas if soil is delivered in phases."],
  ["Socio-economic-environmental", "Inbound haulage through the neighbourhood.", f"{R['trucks_in']} inbound truck loads at 20 t, an average of {R['trucks_in']/(R['months']*22):.1f} per working day over 18 months. Peak days, routes, cost and carbon were not evaluated."]], [34, 70, 70]),
 Paragraph("Design revision", H2),
 Paragraph("The first pass was a conventional specification made with recycled inputs: one 0.60 m soil profile on all unpaved ground, 0.20 m sub-base and unit pavers on all paving. It balanced, but it only met the goal by importing far more. Four changes followed: (1) leave 4,000 " + M2 + " of rock and shoreline exposed and vary soil depth by planting type; (2) thin the sub-base to 0.15 m because it sits on rock; (3) surface half the paths with self-binding gravel made from the site rubble instead of manufactured pavers; (4) take crushed concrete out of planting drainage layers and replace it with crushed glass, which costs nothing in mass but removes an alkalinity risk to plants and to runoff reaching the water.", B),
 tbl([["", "First pass", "Revised", "Change"],
  ["Material placed (t)", n(rev["baseline"]["total_placed_t"]), n(rev["revised"]["total_placed_t"]), f"{rev['change_pct']['total_placed_t']:+.0f}%"],
  ["Imported to site (t)", n(rev["baseline"]["imported_t"]), n(rev["revised"]["imported_t"]), f"{rev['change_pct']['imported_t']:+.0f}%"],
  ["New material (t)", n(rev["baseline"]["new_material_t"]), n(rev["revised"]["new_material_t"]), f"{rev['change_pct']['new_material_t']:+.0f}%"],
  ["Inbound truck loads", n(rev["baseline"]["truck_loads_in"]), n(rev["revised"]["truck_loads_in"]), f"{rev['change_pct']['truck_loads_in']:+.0f}%"]], [50, 30, 30, 30]),
 Paragraph("6. Trade-offs", H2),
 Paragraph("<b>Recycled share against haulage.</b> A high recycled percentage is easy to reach by importing a lot of recycled soil. The revision treats total imports as a co-objective, which is why the share stayed near 99% while imports fell by more than a quarter. <b>Shallow soil against planting.</b> 0.50 m over rock suits meadow and shrubs but limits trees to the 1,500 " + M2 + " of deeper zones and raises drought stress between rains. <b>Site rubble against demand.</b> The rubble is all used, and paths still need " + n(q["rca_import_paths"]) + " t of imported crushed concrete. Keeping more tank bases in place as plaza floors would cut both rubble and sub-base demand, but the brief fixes the rubble at 1,450 t. <b>Gabions on a waterfront.</b> Rubble-filled gabions show the site's history but steel wire is vulnerable to salt, so they are kept inland of the splash zone and the shoreline stays as existing rock.", B),
 Paragraph("7. Assumptions, unresolved items and what was not tested", H2),
 tbl([["ID", "Item", "Status and consequence"],
  ["U01", "Contaminated soil stock and removal flow", f"Unresolved. No extent or depth in the brief. Omitted from the graph, not set to zero. A planning range of {n(R['soil_lo'])} to {n(R['soil_hi'])} t (30-60% of the site, 0.2-0.6 m deep) is given for scoping only. Needs a site investigation. Outbound truck numbers exclude it."],
  ["U05", f"Supply of {n(soil_reuse)} t certified clean surplus soil", "Unresolved. Largest dependency. If only part is available, the fallback is to shrink planted area toward more exposed rock, not to buy new topsoil."],
  ["U03", "Haul distances, transport and embodied carbon", "Unresolved. No carbon claim is made."],
  ["U02", "Dust suppression water at the crusher", "Unresolved, small. The 0.5% process loss is net of it."],
  ["U04, U06, U07", "Plant biomass; mass of retained rock; annual mulch top-up after handover", "Outside the scope or period. Recorded in ledger.json."],
  ["A", "Rubble composition: 3% steel, 5% rejects, 0.5% loss", "Assumption. Hydrocarbon staining of tank bases could raise rejects well above 5%; test the rubble before crushing. Each extra 1% rejected removes 14.5 t of sub-base, replaced by imported crushed concrete."],
  ["A", "Bulk densities, crusher size split, recycled content of pavers (70%), concrete (52%), steel (90%)", "Typical values, not supplier data. To be replaced with test results and product declarations."],
  ["Not tested", "Stormwater performance in humid subtropical rain, leachate from crushed concrete near the water, soil blend horticultural performance, wire durability, cost", "Not evaluated in this run."]], [20, 54, 100]),
 Paragraph("8. Deliverables and completion check", H2),
 Paragraph("<b>model.json</b>: the agreed DTDL v2 interfaces, unchanged. <b>graph.json</b>: Azure Digital Twins Explorer import file with 24 twins (1 boundary, 1 site, 11 on-site assets, 11 off-site assets), 42 relationships, 25 populated stocks and 33 populated flows; the models are embedded, so no separate upload is needed. <b>ledger.json</b>: inputs, bases, capacities, KPIs, checks, unresolved items and schema limitations. <b>calculations.py / calculations.md</b>: the calculation and its output. To import: open Explorer, Twin Graph, Import Graph, choose graph.json, review, Save. Scope queries with: SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, 'ftp2-mat-').", B),
 Paragraph("Checked locally: JSON syntax, unique IDs, model references, relationship endpoints and names, finite values, label length, boundary references, single system definition, no containment cycles, ledger and graph agreement, populated maps. <b>Not done:</b> validation with the official DTDL parser and an actual import into an Azure Digital Twins instance.", B),
 Paragraph("Schema limitations: the model has no field for material class, layer geometry, capacity or an unquantified transfer. These are carried in ledger.json; a suggested extension is listed there.", B)]
def foot(c, d):
    c.setFont("Helvetica", 7.5); c.setFillColor(colors.black)
    c.drawString(18*mm, 10*mm, "Fuel terminal to park (run 2) - materials system"); c.drawRightString(192*mm, 10*mm, f"{d.page}")
SimpleDocTemplate(os.path.join(HERE, "design-report.pdf"), pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=16*mm, bottomMargin=17*mm,
    title="Fuel terminal to park: materials system design report", author="Claude (claude-fable-5-2)").build(st, onFirstPage=foot, onLaterPages=foot)
print("report built")
