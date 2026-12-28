#!/usr/bin/env python3
"""Builds the figures and design-report.pdf from results.json, ledger.json and validation.json."""
import json, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, FancyBboxPatch, FancyArrowPatch
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak, KeepTogether

HERE = os.path.dirname(os.path.abspath(__file__))
L = lambda n: json.load(open(os.path.join(HERE, n)))
R, G, V = L('results.json'), L('ledger.json'), L('validation.json')
P, g, k, base = R['parameters'], R['geometry'], R['kpi'], R['baseline']
YEARS = R['years']
INK, INK2, GRID = '#191919', '#666666', '#e4e4e4'
S = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17']
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.edgecolor': GRID, 'axes.labelcolor': INK2,
                     'xtick.color': INK2, 'ytick.color': INK2, 'text.color': INK, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.axisbelow': True})
def save(fig, name):
    p = os.path.join(HERE, 'figures', name); fig.savefig(p, dpi=200, bbox_inches='tight', facecolor='white'); plt.close(fig); return p

# ---------------- Figure 1: cross-sections ----------------
def fig_sections():
    H, d0, sb, W, t = P['bank_height_m'], P['toe_depth_m'], P['bed_slope'], g['W'], g['shelf_face_m']
    fig, axes = plt.subplots(2, 1, figsize=(7.4, 5.6), sharex=True)
    bed = lambda x: -(d0 + sb * (-x))
    for ax, title in zip(axes, ('Existing bank: near-vertical turf, 1.6 m high', 'Type A section: buffer, 4:1 wet-meadow slope, emergent shelf, aquatic bed')):
        ax.grid(False); ax.set_xlim(-14, 18); ax.set_ylim(-2.3, 3.4); ax.set_aspect(2.0)
        ax.fill_between([-14, 0 if ax is axes[0] else 0], [-2.3, -2.3], [0, 0], color='#cce3fd', lw=0)
        ax.set_title(title, loc='left', fontsize=9.5, color=INK, fontweight='bold')
        ax.set_ylabel('m above water')
    ax = axes[0]
    ax.add_patch(Polygon([(-14, -2.3), (-14, bed(-14)), (0, bed(0)), (0, H), (18, H), (18, -2.3)], closed=True, fc='#d9c9ad', ec='#8a7350', lw=1))
    ax.plot([0, 18], [H, H], color='#7fb069', lw=3)
    ax.annotate('mown turf to the edge', (9, H), (9, 2.6), ha='center', color=INK2, arrowprops=dict(arrowstyle='-', color=INK2, lw=0.6))
    ax.annotate('bank recedes about 0.06 m a year\n(assumed)', (0, 0.8), (-6, 2.0), ha='center', color=INK2, arrowprops=dict(arrowstyle='->', color=INK2, lw=0.6))
    ax.text(-9, -0.55, 'bare bed, no plants', ha='center', color=INK2)
    ax = axes[1]
    wA = g['wA']; e = P['shelf_edge_depth_m']
    ax.add_patch(Polygon([(-14, -2.3), (-14, bed(-14)), (-W - t, bed(-W - t)), (-W, -e), (0, 0), (wA, H), (18, H), (18, -2.3)], closed=True, fc='#d9c9ad', ec='#8a7350', lw=1))
    ax.add_patch(Polygon([(0, bed(0)), (-W - t, bed(-W - t)), (-W, -e), (0, 0)], closed=True, fc='#b89b6a', ec='none'))
    ax.plot([0, 0, wA], [0, H, H], color='#8a7350', lw=0.8, ls=(0, (3, 3)))
    ax.plot([wA, min(18, wA + P['buffer_A_m'])], [H, H], color=S[5], lw=4, solid_capstyle='butt')
    ax.plot([0, wA], [0, H], color=S[2], lw=4, solid_capstyle='butt')
    ax.plot([-W, 0], [-e, 0], color=S[0], lw=4, solid_capstyle='butt')
    ax.plot([-W - P['sav_width_m'], -W - t, -W], [bed(-W - P['sav_width_m']), bed(-W - t), -e], color=S[6 - 2] if False else S[4], lw=4, solid_capstyle='butt')
    ax.plot([-W], [-e + 0.05], marker='o', ms=7, color='#8a5a2b')
    lab = [(wA + 5, H, 'native buffer\n10 m', 2.55), (4.4, 1.1, 'wet-meadow slope\n6.4 m, 4:1', 2.55), (-W / 2, 0, 'emergent shelf\n%.1f m' % W, 1.5), (-W - 3.4, -1.25, 'aquatic bed\n5 m', 1.2)]
    for x, y, s, ty in lab:
        ax.annotate(s, (x, y), (x, ty), ha='center', va='bottom', color=INK, fontsize=8.5, arrowprops=dict(arrowstyle='-', color=INK2, lw=0.6))
    ax.annotate('subsoil fill (cut from bank)', (-2.4, -0.62), (2.0, -1.55), color=INK2, fontsize=8, ha='left', va='center', arrowprops=dict(arrowstyle='-', color=INK2, lw=0.6))
    ax.annotate('coir-log toe', (-W, -e + 0.05), (-12.2, 0.45), color=INK2, fontsize=8, ha='center', arrowprops=dict(arrowstyle='-', color=INK2, lw=0.6))
    ax.text(1.75, 1.22, 'soil cut away', color=INK2, fontsize=7.5, ha='center', rotation=0)
    ax.set_xlabel('distance from existing water edge, m (lake to the left, land to the right; vertical scale doubled)')
    return save(fig, 'sections.png')

# ---------------- Figure 2: asset and flow diagram ----------------
def fig_system():
    fig, ax = plt.subplots(figsize=(10.5, 6.6)); ax.axis('off'); ax.set_xlim(0, 100); ax.set_ylim(0, 66)
    ax.add_patch(FancyBboxPatch((21, 4), 58, 58, boxstyle='round,pad=0.4,rounding_size=1.5', fc='#f6f6f6', ec='#9c9c9c', lw=1, ls=(0, (4, 3))))
    ax.text(50, 63.6, 'Analysis boundary: lakes and shoreline corridor, 2027-2036', fontsize=8.5, color=INK2, ha='center')
    box = {}
    def b(key, x, y, w, h, txt, fc='white'):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.2,rounding_size=1', fc=fc, ec='#666666', lw=0.9))
        ax.text(x + w / 2, y + h / 2, txt, ha='center', va='center', fontsize=9, color=INK); box[key] = (x, y, w, h)
    b('catch', 1, 44, 15, 9, 'Garden catchment\nand storm drains'); b('nursery', 1, 31, 15, 8, 'Native plant\nnursery')
    b('quarry', 1, 19, 15, 6, 'Stone quarry'); b('coir', 1, 8, 15, 6, 'Coir supplier')
    b('turf', 24, 44, 15, 9, 'Eroding turf banks\n(existing)', '#f3e6cf')
    b('buffer', 24, 31, 15, 8, 'Upland native\nbuffer', '#dff0df'); b('slope', 24, 19, 15, 8, 'Regraded wet-\nmeadow slope', '#dff0df')
    b('bankB', 24, 7, 15, 8, 'Type B soil-lift\nbanks', '#dff0df')
    b('edgeC', 43, 7, 14, 8, 'Type C stone\naccess edges', '#eeeeee')
    b('pocket', 43, 44, 14, 9, 'Outfall wetland\npockets', '#dbeeff')
    b('shelf', 43, 31, 14, 8, 'Emergent\nmarsh shelf', '#dbeeff'); b('sav', 43, 19, 14, 8, 'Submerged\naquatic bed', '#dbeeff')
    b('lake', 62, 19, 15, 34, '\n\n\n\n\n\n\nGarden lakes\n24 ha\n(existing)', '#cce3fd')
    b('down', 84, 44, 15, 9, 'Downstream\nwatercourse'); b('yard', 84, 31, 15, 8, 'Green-waste and\nwood yard'); b('reuse', 84, 7, 15, 8, 'Garden soil\nreuse area')
    def pt(key, side, f=0.5):
        x, y, w, h = box[key]
        return {'r': (x + w, y + h * f), 'l': (x, y + h * f), 't': (x + w * f, y + h), 'b': (x + w * f, y)}[side]
    def arr(p0, p1, col, txt='', lab=None, rad=0.0, ls='-'):
        ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle='-|>', mutation_scale=9, lw=1.2, color=col, connectionstyle='arc3,rad=%s' % rad, ls=ls, shrinkA=1, shrinkB=1))
        if txt: ax.text(lab[0], lab[1], txt, fontsize=8, color=col, ha='center', va='center')
    BR = '#8a5a2b'
    arr(pt('catch', 'r'), pt('turf', 'l'), S[0], 'sheet flow', (20, 50.2))
    arr(pt('catch', 't'), pt('pocket', 't'), S[0], 'storm-drain flow', (29, 59.6), rad=-0.3)
    arr(pt('turf', 'b', 0.3), pt('buffer', 't', 0.3), S[5], 'land', (26.2, 41.6))
    arr(pt('turf', 'r', 0.6), pt('pocket', 'l', 0.6), BR, 'subsoil', (41, 51.2))
    arr(pt('turf', 'r', 0.25), pt('shelf', 'l', 0.7), BR, 'subsoil fill', (41.2, 41.6))
    arr(pt('turf', 't', 0.75), pt('lake', 't'), S[1], 'bank erosion', (58.5, 59.2), rad=-0.22)
    arr(pt('buffer', 'b'), pt('slope', 't'), S[0], 'runoff', (34.6, 29))
    arr(pt('pocket', 'r'), pt('lake', 'l', 0.87), S[0])
    arr(pt('slope', 'b', 0.8), pt('lake', 'b', 0.3), S[0], 'runoff, residual erosion', (69.5, 16.6), rad=0.22)
    arr(pt('bankB', 'r', 0.75), pt('lake', 'b', 0.6), S[0], '', None, rad=0.0)
    arr(pt('lake', 'l', 0.47), pt('shelf', 'r'), S[2], 'P uptake', (59.5, 36.6))
    arr(pt('lake', 'l', 0.12), pt('sav', 'r'), S[5], 'lake bed', (59.5, 24.6))
    arr(pt('lake', 'r', 0.87), pt('down', 'l'), S[0], 'outflow', (80.5, 50.2))
    arr(pt('buffer', 'r', 0.85), pt('yard', 'l', 0.8), S[5], 'mowings', (80.5, 39.2), rad=-0.0, ls=(0, (3, 2)))
    arr(pt('nursery', 'r'), pt('buffer', 'l'), S[5], 'plants, seed', (20, 36.6))
    arr(pt('quarry', 'r'), pt('bankB', 'l', 0.8), INK2, 'stone', (20, 19.5))
    arr(pt('coir', 'r'), pt('bankB', 'l', 0.3), INK2, 'coir', (20, 11.5))
    arr((79.5, 11), pt('reuse', 'l'), BR, 'surplus topsoil\nfrom the banks', (81.5, 16.3), ls=(0, (3, 2)))
    ax.text(50, -1.5, 'Blue: water carrying sediment and phosphorus.  Orange: eroded soil.  Brown: excavated soil.  Green: land, plants, biomass.  Main flows only; all 97 are in graph.json.', fontsize=7.4, color=INK2, ha='center')
    return save(fig, 'system.png')

# ---------------- Figure 3: performance over time ----------------
def fig_time():
    fl, ex = G['flows'], G['exchanges']
    cat = {'Bank erosion': [f for f in fl if f.startswith('F-p-') and f.endswith('-erosion')],
           'Storm drains': ['F-p-catch-lake', 'F-p-pocket-lake'],
           'Sheet flow': ['F-p-turf-lake-runoff', 'F-p-slope-lake-runoff', 'F-p-bankB-lake-runoff', 'F-p-edgeC-lake-runoff'],
           'Construction': ['F-p-shelf-lake-loss', 'F-p-pocket-lake-loss']}
    ser = {c: [sum(fl[i]['annual'][y] for i in ids) for y in range(10)] for c, ids in cat.items()}
    ser['Atmosphere'] = ex['gls-hab-X-p-lake-atm']['annual']
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 3.0), gridspec_kw=dict(width_ratios=[1, 1.25, 1], wspace=0.42))
    ax = axes[0]
    ax.plot(YEARS, R['withoutProject']['erosion_t'], color='#9c9c9c', lw=2); ax.plot(YEARS, k['erosion_t'], color=S[0], lw=2)
    ax.text(2036, R['withoutProject']['erosion_t'][-1] - 90, 'no project', ha='right', va='top', color=INK2, fontsize=8)
    ax.text(2036, k['erosion_t'][-1] + 60, 'design: %.0f' % k['erosion_t'][-1], ha='right', color=INK, fontsize=8)
    ax.set_ylim(0, 1400); ax.set_title('Bank soil eroded\ninto lakes, t/year', loc='left', fontsize=8.5, fontweight='bold')
    ax = axes[1]; bot = [0.0] * 10
    order = ['Bank erosion', 'Storm drains', 'Sheet flow', 'Construction', 'Atmosphere']
    for i, c in enumerate(order):
        ax.bar(YEARS, ser[c], bottom=bot, color=S[i], width=0.7, edgecolor='white', linewidth=1.0, label=c)
        bot = [a + b for a, b in zip(bot, ser[c])]
    ax.axhline(base['ext_tp_kg'], color=INK2, lw=0.8, ls=(0, (4, 3))); ax.text(2036.4, base['ext_tp_kg'] + 12, 'before project: %.0f' % base['ext_tp_kg'], ha='right', fontsize=7.5, color=INK2)
    ax.set_ylim(0, 640); ax.legend(fontsize=6.8, frameon=False, loc='upper right', bbox_to_anchor=(1.02, 0.80), handlelength=1, labelspacing=0.25)
    ax.set_title('Phosphorus entering\nlakes, kg/year', loc='left', fontsize=8.5, fontweight='bold')
    ax = axes[2]
    ax.plot(YEARS, R['withoutProject']['tp_ug_l'], color='#9c9c9c', lw=2); ax.plot(YEARS, k['tp_ug_l'], color=S[0], lw=2)
    ax.text(2036, R['withoutProject']['tp_ug_l'][-1] - 10, 'no project', ha='right', va='top', color=INK2, fontsize=8)
    ax.text(2036, k['tp_ug_l'][-1] + 8, 'design: %.0f' % k['tp_ug_l'][-1], ha='right', color=INK, fontsize=8)
    ax.set_ylim(0, 190); ax.set_title('Lake total P, ug/L\n(indicative)', loc='left', fontsize=8.5, fontweight='bold')
    for ax in axes:
        ax.set_xticks([2027, 2030, 2033, 2036]); ax.grid(axis='x', visible=False); ax.tick_params(length=0)
    return save(fig, 'performance.png')

# ---------------- Figure 4: habitat areas ----------------
def fig_habitat():
    a = g['area']
    rows = [('Native upland buffer', a['buffer']), ('Wet-meadow slope', a['slope']), ('Emergent marsh shelf', a['shelf']), ('Submerged aquatic bed', a['sav']),
            ('Type B vegetated banks', a['bankB']), ('Outfall wetland pockets', a['pocket'])]
    fig, ax = plt.subplots(figsize=(7.4, 2.3))
    names = [r[0] for r in rows][::-1]; vals = [r[1] for r in rows][::-1]
    ax.barh(names, vals, color=S[0], height=0.55)
    for n, v in zip(names, vals): ax.text(v + 0.08, n, '%.2f ha' % v, va='center', fontsize=8.5, color=INK)
    ax.set_xlim(0, 7); ax.grid(axis='y', visible=False); ax.tick_params(length=0); ax.set_xlabel('hectares of native habitat in place at the end of 2036 (none at the start of 2027)')
    for lab in ax.get_yticklabels(): lab.set_color(INK)
    return save(fig, 'habitat.png')

# ---------------- PDF ----------------
def main():
    f1, f2, f3, f4 = fig_sections(), fig_system(), fig_time(), fig_habitat()
    st = dict(
        h0=ParagraphStyle('h0', fontName='Helvetica-Bold', fontSize=19, leading=23, spaceAfter=4, textColor=colors.HexColor(INK)),
        sub=ParagraphStyle('sub', fontName='Helvetica', fontSize=10, leading=14, textColor=colors.HexColor(INK2), spaceAfter=10),
        h1=ParagraphStyle('h1', fontName='Helvetica-Bold', fontSize=12.5, leading=16, spaceBefore=12, spaceAfter=5, keepWithNext=1, textColor=colors.HexColor(INK)),
        p=ParagraphStyle('p', fontName='Helvetica', fontSize=9.4, leading=13.2, spaceAfter=6, textColor=colors.HexColor(INK)),
        b=ParagraphStyle('b', fontName='Helvetica', fontSize=9.4, leading=13.2, leftIndent=11, bulletIndent=2, spaceAfter=2.5, textColor=colors.HexColor(INK)),
        c=ParagraphStyle('c', fontName='Helvetica', fontSize=7.8, leading=10, textColor=colors.HexColor(INK)),
        ch=ParagraphStyle('ch', fontName='Helvetica-Bold', fontSize=7.8, leading=10, textColor=colors.HexColor(INK)),
        cap=ParagraphStyle('cap', fontName='Helvetica-Oblique', fontSize=8, leading=10.5, textColor=colors.HexColor(INK2), spaceAfter=8))
    story = []
    Pp = lambda t: story.append(Paragraph(t, st['p']))
    H1 = lambda t: story.append(Paragraph(t, st['h1']))
    def BL(items):
        for t in items: story.append(Paragraph(t, st['b'], bulletText='\u2022'))
        story.append(Spacer(1, 4))
    def TB(rows, widths, head=True):
        data = [[Paragraph(str(c), st['ch'] if (head and i == 0) else st['c']) for c in r] for i, r in enumerate(rows)]
        t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if head else 0)
        t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LINEBELOW', (0, 0), (-1, 0), 0.8, colors.HexColor(INK2)),
                               ('LINEBELOW', (0, 1), (-1, -1), 0.25, colors.HexColor('#cfcfcf')), ('TOPPADDING', (0, 0), (-1, -1), 2.5),
                               ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5), ('LEFTPADDING', (0, 0), (-1, -1), 3), ('RIGHTPADDING', (0, 0), (-1, -1), 3)]))
        story.append(t); story.append(Spacer(1, 8))
    def IM(path, w, cap):
        from PIL import Image as PI
        iw, ih = PI.open(path).size
        story.append(Image(path, width=w * mm, height=w * mm * ih / iw)); story.append(Paragraph(cap, st['cap']))
    pc = lambda x: '%.0f%%' % (100 * x)
    a = g['area']; cnt = R['counts']; lk = R['lake']

    story.append(Paragraph('Garden lake shoreline: habitat system', st['h0']))
    story.append(Paragraph('Design report. Environmental metabolism model of 24 ha of lakes and 9.2 km of shoreline in a public garden, humid continental climate. Accounting period 2027 to 2036.', st['sub']))
    H1('Summary')
    Pp('The design replaces the near-vertical turf banks with a planted gradient from dry land to open water. On 65% of the shoreline the bank is cut back to a 4:1 slope and the excavated subsoil is placed in the lake as a shallow shelf for marsh plants, so almost no subsoil leaves the site. Where paths or trees leave no room (25%), the bank is rebuilt as planted soil lifts on a stone toe. The remaining 10% becomes stone ledges that give the public a safe way to the water.')
    BL(['<b>Habitat:</b> %.1f ha of native habitat where there is none today, on %s of the shoreline; planted shallows cover %s of the lake area.' % (k['native_ha'], pc(k['native_edge_frac']), pc(k['littoral_frac'])),
        '<b>Erosion:</b> bank soil entering the lakes falls from %.0f to %.0f t/year (%s) by 2036. This follows from the assumed performance of established planted banks, not from a measurement.' % (base['erosion_t'], k['erosion_t'][-1], pc(k['erosion_red'])),
        '<b>Water quality:</b> phosphorus entering the lakes falls from %.0f to %.0f kg/year (%s) and suspended sediment by %s. The lake phosphorus level this supports is about %.0f ug/L, against about %.0f ug/L today.' % (base['ext_tp_kg'], k['ext_tp_kg'][-1], pc(k['tp_red']), pc(k['ss_red']), k['tp_final'], base['tp_ug_l']),
        '<b>Main caveat:</b> the brief gives only lake area, shoreline length and the bank description. Depth, catchment, soil, erosion rate and inflow points are assumptions and need a survey. Phosphorus released from old lake sediment and from waterfowl is not in the model, so the lake will respond more slowly than the figure above suggests.'])
    V_ = V['summary']
    Pp('All %s structure, agreement and balance checks on the exported files pass, and all 16 performance and physical checks with a target pass. These are local checks. The graph has not been imported into Azure Digital Twins and has not been run through the official DTDL parser.' % V_['structureAndAgreement'].split(' ')[2])

    H1('1. Goals and what counts as success')
    Pp('The brief sets three open goals and no numeric targets. The targets below are design judgments, set before the model was run.')
    rows = [['Goal', 'Measure', 'Target', 'Result', '']]
    for c in R['checks'][:9]:
        v = c['value']; val = pc(v) if c['unit'] == 'fraction' else ('%.1f %s' % (v, c['unit']) if c['unit'] != 'horizontal:1' else '%.0f:1' % v)
        tg = c['target'].replace('<=', 'at most').replace('>=', 'at least')
        if c['unit'] == 'fraction': tg = tg.replace('0.85', '85%').replace('0.60', '60%').replace('0.90', '90%').replace('0.80', '80%').replace('0.20 to 0.35', '20% to 35%')
        rows.append([c['goal'], c['name'], tg, val, 'pass' if c['passed'] else 'FAIL'])
    TB(rows, [22, 78, 27, 22, 11])
    Pp('Goals that the model cannot represent are judged by evidence on site: at least 80% native plant cover by the third growing season, no invasive plant above 5% cover, bank movement on erosion pins below 5 mm a year, and use by breeding amphibians, fish, marsh birds and pollinators against a pre-works survey. These are monitoring criteria and are untested.')

    H1('2. The design')
    IM(f1, 165, 'Figure 1. Existing bank and the Type A section. Bed levels are assumed (0.5 m of water at the bank foot, falling 1 in 10).')
    TB([['Shoreline type', 'Length', 'Where', 'What is built'],
        ['A. Naturalised', '%.2f km (65%%)' % (g['LA'] / 1000), 'Wherever 17 m of land is free behind the bank', '10 m native buffer on existing ground; bank cut back to 4:1 and planted as wet meadow under a coir blanket; %.1f m emergent shelf of subsoil fill behind a coir-log toe; 5 m band of submerged and floating-leaved plants with log clusters and gravel spawning beds.' % g['W']],
        ['B. Bioengineered', '%.2f km (25%%)' % (g['LB'] / 1000), 'Paths, specimen trees or structures close to the bank', 'Stone toe, three coir-wrapped soil lifts at 2:1 planted with sedges and live stakes, 3 m native strip on top.'],
        ['C. Access edge', '%.2f km (10%%)' % (g['LC'] / 1000), 'About 46 points of 20 m, one every 200 m', 'Stone ledges stepping to the water, overlooks. Built, not counted as habitat.'],
        ['Outfall pockets', '%.1f ha' % a['pocket'], 'At storm-drain outlets (20 assumed)', 'Shelf widened behind a low berm so drain water runs through marsh before reaching open water.']], [26, 24, 42, 73])
    Pp('<b>How the design was generated.</b> Twelve options were modelled: bank slopes of 3:1, 4:1 and 5:1, each with 0, 0.5, 1.0 or 1.5 ha of outfall pockets. In every option the shelf width is solved so that all excavated subsoil becomes in-water fill. Options had to keep a shelf of at least 4 m, planted shallows between 20% and 35% of the lake, a lake volume loss of at most 10%, a slope of 4:1 or flatter for public safety, and pocket loading of at most 25 m/year. Three options passed. The one chosen scores best on an equal weighting of phosphorus reduction and shelf width.')
    rows = [['Slope', 'Pockets, ha', 'Shelf, m', 'Planted shallows', 'Volume loss', 'P load cut', 'Feasible', 'Chosen']]
    for o in R['options']:
        rows.append(['%.0f:1' % o['slope'], '%.1f' % o['pocket_ha'], '%.1f' % o['shelf_w_m'], pc(o['littoral_frac']), '%.1f%%' % (100 * o['vol_loss']), '%.1f%%' % (100 * o['tp_red']), 'yes' if o['feasible'] else 'no', 'yes' if o['selected'] else ''])
    TB(rows, [16, 20, 18, 28, 22, 20, 18, 18])
    Pp('<b>Revisions made during validation.</b> (1) The first phosphorus check showed that placing fertilised topsoil under water would feed the lake, so topsoil is stripped, 0.15 m goes back on the slope and the rest goes to garden beds; only subsoil is placed in water. (2) After the banks are treated, storm drains become the largest phosphorus source, so part of the fill was moved from the shelf to outfall pockets. (3) The first set of limits (planted shallows at most 30%, volume loss at most 8%) left no feasible option; they were relaxed to 35% and 10%, which still keeps about 70% of the lake as open water.')
    IM(f4, 165, 'Figure 2. Native habitat created, by zone. Total %.1f ha; %.2f ha of stone access edge is extra.' % (k['native_ha'], a['edgeC']))
    Pp('<b>Planting.</b> About %s plugs, shrubs, trees and live stakes and %.0f kg of seed. The brief does not say which region, and native species differ between humid continental regions, so the species list must be set by a local ecologist from local-ecotype stock. The design fixes the plant communities: tall-grass and flowering-herb meadow with shrub and tree groups in the buffer, sedge and rush wet meadow on the slope, emergent sedges, bulrushes, bur-reeds and arrowheads on the shelf, and pondweeds and water lilies in the aquatic bed. Herbivore fencing is needed on the shelf for two seasons.' % ('{:,.0f}'.format(sum(cnt['plants'].values()) * 1.1), sum(cnt['seed_kg'].values())))
    Pp('<b>Phasing.</b> One third of each type is built in the autumn and winter of 2027, 2028 and 2029, when water is low and outside the fish spawning and bird nesting seasons, and planted the next spring. In-water fill is placed behind silt curtains.')

    H1('3. Assets, stocks and flows')
    IM(f2, 165, 'Figure 3. Assets (digital twins) and main flows. Dashed outline is the analysis boundary.')
    Pp('The model has %d asset twins and one boundary, %d stocks, %d flows between assets and %d exchanges across the boundary with no asset at the other end (rain, evaporation, atmospheric phosphorus, plant growth, plant deaths, coir decay). Nine quantities are tracked, each in its own unit: habitat area, soil, phosphorus, water, biomass, plants, seed, stone and coir. Habitat is the requested system; the others support it. Graph values are mean annual rates over the ten years; year-by-year values are in ledger.json.' % (len(G['twins']), len(G['stocks']), len(G['flows']), len(G['exchanges'])))
    sv = lambda s: G['stocks'][s]
    fv = lambda f: G['flows'][f]
    rows = [['Stock', 'Asset', 'Start of 2027', 'End of 2036', 'Unit']]
    for sid, nm in (('S-hab-turf', 'Mown turf bank strip'), ('S-hab-lake', 'Unvegetated open water'), ('S-soil-turf-prism', 'Bank soil to be moved'), ('S-soil-shelf-fill', 'Shelf fill in place'),
                    ('S-soil-lake-bed', 'New lake-bed deposit'), ('S-p-lake-water', 'Phosphorus in lake water'), ('S-w-lake', 'Lake water volume'), ('S-bio-buffer', 'Live biomass, buffer'),
                    ('S-bio-shelf', 'Live biomass, marsh shelf'), ('S-pl-shelf', 'Installed plants alive, shelf'), ('S-st-edgeC', 'Ledge stone in place'), ('S-coir-shelf', 'Coir in place, shelf')):
        s = sv(sid); rows.append([nm, s['twin'].replace('gls-hab-', ''), '{:,.1f}'.format(s['opening']), '{:,.1f}'.format(s['closing']), s['unit']])
    TB(rows, [56, 24, 30, 30, 20])
    rows = [['Flow', 'From', 'To', '2027-36 total', '2036 rate', 'Unit of total']]
    for fid, nm in (('F-hab-turf-buffer', 'Turf converted to native buffer'), ('F-hab-lake-shelf', 'Bare bed converted to marsh shelf'), ('F-hab-turf-lake', 'Land lost to bank retreat before treatment'),
                    ('F-soil-turf-lake-erosion', 'Erosion of untreated banks'), ('F-soil-slope-lake-erosion', 'Residual erosion, Type A slopes'), ('F-soil-turf-shelf-fill', 'Subsoil placed as shelf fill'),
                    ('F-soil-turf-reuse-topsoil', 'Surplus topsoil to garden beds'), ('F-p-turf-lake-erosion', 'Phosphorus in eroded bank soil'), ('F-p-catch-pocket', 'Drain phosphorus into pockets'),
                    ('F-p-pocket-lake', 'Drain phosphorus passing pockets'), ('F-p-lake-shelf', 'Phosphorus taken up by marsh shelf'), ('F-p-lake-down', 'Phosphorus leaving by the outlet'),
                    ('F-w-lake-down', 'Lake outflow'), ('F-bio-buffer-yard', 'Mown buffer biomass removed'), ('F-pl-nursery-shelf', 'Plants supplied to shelf')):
        f = fv(fid); rows.append([nm, f['source'].replace('gls-hab-', ''), f['target'].replace('gls-hab-', ''), '{:,.1f}'.format(f['periodTotal']), '{:,.1f}'.format(f['finalYear']), f['periodTotalUnit']])
    TB(rows, [62, 16, 16, 26, 22, 22])
    Pp('Earthworks: %s m3 excavated; %s m3 of subsoil to the shelf and %s m3 to the pockets; %s m3 of topsoil and %s m3 of subsoil to garden beds. Stone: %s t. Coir: %.0f t. %d log clusters and %d spawning beds.' % tuple(['{:,.0f}'.format(x) for x in (g['excav_total'], g['shelf_fill_total'], g['pocket_fill'], g['top_surplus'], g['sub_surplus'], sum(cnt['stone_t'].values()))] + [sum(cnt['coir_t'].values()), cnt['log_clusters'], cnt['spawning_beds']]))

    H1('4. Validation')
    IM(f3, 165, 'Figure 4. Modelled performance by year. Left: bank erosion. Middle: phosphorus entering the lakes by source. Right: lake phosphorus supported by those loads; it leaves out release from old sediment and waterfowl.')
    Pp('<b>Balances.</b> For every asset inside the boundary and for the boundary as a whole, the change in stock from 2027 to 2036 equals inflows less outflows in each of the nine systems. check.py recomputes this from graph.json alone.')
    rows = [['System', 'Stock change', 'In across boundary', 'Out across boundary', 'Residual', 'Unit']]
    for bb in V['balances']:
        if bb['scope'] == 'boundary': rows.append([bb['system'], '{:,.1f}'.format(bb['stockChange']), '{:,.1f}'.format(bb['inflow']), '{:,.1f}'.format(bb['outflow']), '%.0e' % abs(bb['residual']), bb['unit']])
    TB(rows, [26, 30, 34, 34, 20, 20])
    Pp('<b>Physical and spatial checks.</b>')
    rows = [['Check', 'Value', 'Limit', '']]
    for c in R['checks'][9:]:
        rows.append([c['name'] + ' (' + c['basis'] + ')', ('%.1f%%' % (100 * c['value'])) if c['unit'] == 'fraction' else '%.3g %s' % (c['value'], c['unit']), c['target'].replace('<=', 'at most').replace('>=', 'at least'), {True: 'pass', False: 'FAIL', None: 'info'}[c['passed']]])
    TB(rows, [96, 30, 28, 11])
    fails = []
    for x in R['sensitivity']:
        why = []
        if x['erosion_red'] < 0.90: why.append('the erosion cut is %s, below the 90%% target' % pc(x['erosion_red']))
        if x['tp_red'] < 0.60: why.append('the phosphorus cut is %s, below the 60%% target' % pc(x['tp_red']))
        if x['final_tp_ug_l'] > 50: why.append('lake phosphorus is %.0f ug/L, above the 50 ug/L target' % x['final_tp_ug_l'])
        if x['vol_loss'] > 0.10: why.append('the lake loses %.1f%% of its volume, above the 10%% limit' % (100 * x['vol_loss']))
        if x['shelf_w_m'] < 4.0: why.append('the balanced shelf is %.1f m wide, below the 4 m minimum' % x['shelf_w_m'])
        if why: fails.append('<b>%s</b>: %s' % (x['case'], '; '.join(why)))
    Pp('<b>Sensitivity.</b> Each row changes one assumption and reruns the model. %d of %d cases keep every target. The others are listed below; each points to a survey item that must be settled before detailed design.' % (len(R['sensitivity']) - len(fails), len(R['sensitivity'])))
    BL(fails)
    rows = [['Case', 'Shelf, m', 'Volume loss', 'Erosion cut', 'P load before, kg/yr', 'P load 2036, kg/yr', 'P cut', 'Lake P 2036, ug/L']]
    for s in R['sensitivity']:
        rows.append([s['case'], '%.1f' % s['shelf_w_m'], '%.1f%%' % (100 * s['vol_loss']), pc(s['erosion_red']), '%.0f' % s['base_tp_kg'], '%.0f' % s['final_tp_kg'], pc(s['tp_red']), '%.0f' % s['final_tp_ug_l']])
    TB(rows, [36, 16, 20, 20, 24, 22, 14, 18])
    Pp('<b>Social, economic and environmental constraints.</b>')
    BL(['<b>Public use:</b> %.1f ha of lawn becomes planted ground, a strip about 16 m wide on Type A reaches. The 1.6 m drop at the water edge is removed. Access to the water is kept at about 46 stone-ledge points. Low planting should be used where views across the water matter.' % k['land_take_ha'],
        '<b>Lake size:</b> fill, stone and new sediment take %.1f%% of the assumed lake volume, and planted shallows take %s of the surface. The lakes average about 52 m wide, so this is visible; it is the price of balancing the earthworks on site.' % (100 * k['vol_loss'], pc(k['littoral_frac'])),
        '<b>Cost:</b> not estimated; there is no location or price basis. The bill of quantities in ledger.json can be priced. Reusing all subsoil on site avoids hauling about %s m3, and about %.1f ha no longer needs mowing every week.' % ('{:,.0f}'.format(g['sub_total']), k['land_take_ha']),
        '<b>Construction impact:</b> placing fill adds about %.0f t of fine sediment to the lakes over three years, which is counted in the model.' % (G['flows']['F-soil-shelf-lake-loss']['periodTotal'] + G['flows']['F-soil-pocket-lake-loss']['periodTotal']),
        '<b>Climate:</b> winter ice can lift coir logs and stone; the shelf slope is kept gentle and toes must be keyed in. Coir lasts about five years and plants need three to take over, a margin of two years.',
        '<b>Remaining phosphorus:</b> in 2036 storm drains carry %.0f of the %.0f kg/year. Further gains need work in the catchment, outside this system.' % (k['tp_load_parts_final']['storm_drains'], k['ext_tp_kg'][-1])])

    H1('5. Assumptions')
    rows = [['ID', 'Assumption or decision', 'Basis and how to verify']]
    for i in G['inputs']:
        if i['kind'] != 'given': rows.append([i['id'], i['statement'], i['basis']])
    TB(rows, [11, 84, 70])

    H1('6. Unresolved quantities and incomplete checks')
    rows = [['ID', 'Quantity', 'Why it is unresolved and what it affects']]
    for u in G['unresolved']: rows.append([u['id'], u['quantity'], u['reason']])
    TB(rows, [11, 62, 92])
    Pp('<b>Incomplete balances.</b> ' + ' '.join(G['incompleteBalances']))
    Pp('<b>Not tested.</b> ' + ' '.join(V['notTested']))
    Pp('<b>Schema limits.</b> ' + ' '.join(G['schemaLimitations']))

    H1('7. Files and import')
    BL(['<b>model.json</b>: the DTDL interface definitions (Twin, InputTwin, ProcessTwin, OutputTwin, SpatiotemporalBoundary, version 2).',
        '<b>graph.json</b>: twins and relationships in the Azure Digital Twins Explorer format, with the models embedded. In Explorer choose Import Graph, open the file, review and save. Twin IDs start with gls-hab-; query with SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, \'gls-hab-\').',
        '<b>ledger.json</b>: every stock, flow and exchange with yearly values, the assumptions, baseline, bill of quantities, unresolved items and schema limits.',
        '<b>calculations.py, export.py, check.py, report.py</b>: the model, the exporter, the independent checker and this report. <b>results.json, validation.json, checks.txt</b>: their outputs.'])

    def footer(canvas, doc):
        canvas.setFont('Helvetica', 7.5); canvas.setFillColor(colors.HexColor(INK2))
        canvas.drawString(20 * mm, 10 * mm, 'Garden lake shoreline: habitat system'); canvas.drawRightString(190 * mm, 10 * mm, 'Page %d' % doc.page)
    doc = SimpleDocTemplate(os.path.join(HERE, 'design-report.pdf'), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=17 * mm, bottomMargin=17 * mm,
                            title='Garden lake shoreline: habitat system design report', author='Claude (claude-fable-5-2)')
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print('wrote design-report.pdf')

if __name__ == '__main__':
    main()
