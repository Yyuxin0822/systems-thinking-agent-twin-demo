"""Reproduce design-report.pdf from the supplied concept inputs only.

Requires reportlab. Run: python make_report.py
No network, external assets, design references, or private project records are used.
All model masses are dry-equivalent design tonnes, not measured scale weights.
"""
from pathlib import Path
from math import atan2, cos, sin, pi
import argparse

from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

HERE = Path(__file__).resolve().parent
W, H = 595.276, 841.890
M = 44
CW = W - 2 * M
INK = HexColor('#153C37')
GREEN = HexColor('#246759')
MINT = HexColor('#BBD6C8')
PALE = HexColor('#EDF3EF')
CREAM = HexColor('#F7F5EE')
GRAY = HexColor('#536660')
LINE = HexColor('#CCD7CF')
ORANGE = HexColor('#B35C36')
SOIL = HexColor('#766B60')

FONT, BOLD = 'Helvetica', 'Helvetica-Bold'
arial = Path('C:/Windows/Fonts/arial.ttf')
arial_bold = Path('C:/Windows/Fonts/arialbd.ttf')
if arial.exists() and arial_bold.exists():
    pdfmetrics.registerFont(TTFont('ReportArial', str(arial)))
    pdfmetrics.registerFont(TTFont('ReportArialBold', str(arial_bold)))
    FONT, BOLD = 'ReportArial', 'ReportArialBold'
pdfmetrics.registerFontFamily(FONT, normal=FONT, bold=BOLD, italic=FONT, boldItalic=BOLD)

RUBBLE = 1450.0
YIELD = 0.70
AREAS = [('Paths / plazas', 4000), ('Planted terraces', 14000), ('Retained rock / shore buffer', 8000)]
TAKEOFF = [
    dict(name='Subbase', area=4000, depth=.15, density=1.8, mass=1080, provenance='1,015 t on-site rubble + 65 t imported recycled aggregate'),
    dict(name='Bedding', area=4000, depth=.03, density=1.6, mass=192, provenance='Imported secondary fine aggregate'),
    dict(name='Reclaimed pavers', area=4000, depth=.06, density=2.3, mass=552, provenance='Imported reclaimed paving units'),
    dict(name='Growing medium', area=14000, depth=.30, density=1.3, mass=5460, provenance='Imported recovered mineral / compost blend; provisional provenance'),
]
INSTALLED = sum(row['mass'] for row in TAKEOFF)
ONSITE = RUBBLE * YIELD
IMPORTED = INSTALLED - ONSITE
EXPORTED = RUBBLE - ONSITE
FIXED_IMPORTS = 192 + 552 + 5460


def fmt(value, decimals=0):
    return f'{value:,.{decimals}f}'


class Report:
    def __init__(self, target):
        self.c = canvas.Canvas(str(target), pagesize=(W, H), invariant=1)
        self.c.setTitle('Recycled-material terrace park | Concept design and solids account')
        self.c.setAuthor('Concept report prepared from supplied design inputs')
        self.c.setSubject('2.6 ha former fuel terminal; proposed reuse and recycled-material system; unresolved technical gates')
        self.page = 0

    def rect(self, x, y, w, h, color, stroke=None, radius=0):
        self.c.setFillColor(color)
        self.c.setStrokeColor(stroke or color)
        if radius:
            self.c.roundRect(x, y, w, h, radius, fill=1, stroke=bool(stroke))
        else:
            self.c.rect(x, y, w, h, fill=1, stroke=bool(stroke))

    def text(self, text, x, y, size=10, color=INK, bold=False):
        self.c.setFillColor(color)
        self.c.setFont(BOLD if bold else FONT, size)
        self.c.drawString(x, y, text)

    def para(self, text, x, top, width=CW, size=10, leading=None, color=INK, bold=False):
        style = ParagraphStyle('p', fontName=BOLD if bold else FONT, fontSize=size,
                               leading=leading or size * 1.38, textColor=color,
                               spaceBefore=0, spaceAfter=0)
        p = Paragraph(text, style)
        _, height = p.wrap(width, H)
        p.drawOn(self.c, x, top - height)
        return top - height

    def rule(self, y, color=LINE):
        self.c.setStrokeColor(color)
        self.c.setLineWidth(.7)
        self.c.line(M, y, W - M, y)

    def start(self, chapter, title, subtitle):
        self.page += 1
        self.rect(0, 0, W, H, CREAM)
        self.rect(M, H - 48, 22, 4, GREEN)
        self.text('RECYCLED MATERIALS / WATERFRONT TERRACES', M + 31, H - 48, 8, GRAY, True)
        self.text(chapter, M, H - 82, 9, GREEN, True)
        self.para(title, M, H - 102, CW, 24, 28, INK, True)
        self.para(subtitle, M, H - 168, CW, 10, 14, GRAY)
        self.rule(53)
        self.text('CONCEPT ONLY  |  No survey or external design evidence', M, 35, 7.7, GRAY)
        self.c.setFont(BOLD, 8)
        self.c.setFillColor(GREEN)
        self.c.drawRightString(W - M, 35, f'{self.page:02d} / 06')

    def end(self):
        self.c.showPage()

    def box(self, x, top, w, h, label, value=None, detail=None, color=PALE):
        self.rect(x, top - h, w, h, color, radius=6)
        self.para(label, x + 14, top - 12, w - 28, 8.5, 11, GREEN, True)
        if value:
            self.text(value, x + 14, top - 48, 23, INK, True)
        if detail:
            self.para(detail, x + 14, top - (62 if value else 34), w - 28, 9, 12, GRAY)

    def arrow(self, x1, y1, x2, y2, color=GREEN, width=1.6):
        self.c.setStrokeColor(color)
        self.c.setFillColor(color)
        self.c.setLineWidth(width)
        self.c.line(x1, y1, x2, y2)
        a = atan2(y2 - y1, x2 - x1)
        p = self.c.beginPath()
        p.moveTo(x2, y2)
        p.lineTo(x2 - 6*cos(a-.45), y2 - 6*sin(a-.45))
        p.lineTo(x2 - 6*cos(a+.45), y2 - 6*sin(a+.45))
        p.close()
        self.c.drawPath(p, fill=1, stroke=0)

    def label(self, text, x, top, width, size=9):
        return self.para(text, x, top, width, size, size*1.3)

    def table(self, x, top, widths, headers, rows, heights, sizes=None):
        hh = 35
        self.rect(x, top-hh, sum(widths), hh, INK)
        xx = x
        for j, title in enumerate(headers):
            self.para(title, xx+9, top-8, widths[j]-18, 8.5, 10.5, white, True)
            xx += widths[j]
        y = top - hh
        for i, row in enumerate(rows):
            rh = heights[i] if isinstance(heights, list) else heights
            self.rect(x, y-rh, sum(widths), rh, white if i % 2 == 0 else PALE)
            xx = x
            for j, val in enumerate(row):
                self.para(str(val), xx+9, y-11, widths[j]-18,
                          sizes[j] if sizes else 9, 12, INK, j == 0)
                xx += widths[j]
            y -= rh
        return y


def page_one(r):
    r.start('01 / DESIGN INTENT', 'A terrace park built around\nmaterials already in use',
            '2.6 ha former fuel storage terminal | Stepped rocky waterfront | Humid subtropical setting')
    r.box(M, 622, 158, 102, 'SITE AREA', '26,000 m2', 'Existing terraces shape a low-earthwork concept.')
    r.box(M+174, 622, 159, 102, 'ON-SITE RUBBLE REUSE', '1,015 t', 'Base case: 70% usable product yield after testing.')
    r.box(M+349, 622, 158, 102, 'QUANTIFIED PACKAGE', '7,284 t', 'Bulk layers and surfacing only; whole-park total unknown.')
    r.para('Keep the landform. Reduce new demand.', M, 490, CW, 15, 19, INK, True)
    r.para('Preserve the stepped terraces and reserve the rocky waterfront. Use tested on-site rubble for path subbase, complete the demand with imported recycled aggregate, and lay reclaimed pavers dry so they can be lifted for future reuse. Establish raised planting above an eventual approved isolation system.', M, 461, CW, 10.5, 15)
    r.text('PROPOSED AREA ALLOCATION', M, 375, 9, GREEN, True)
    x = M
    colors = [GREEN, MINT, SOIL]
    for (label, area), color in zip(AREAS, colors):
        width = CW * area / 26000
        r.rect(x, 337, width, 18, color)
        x += width
    rows = [[label, f'{fmt(area)} m2', f'{area/26000*100:.1f}%'] for label, area in AREAS]
    r.table(M, 321, [305, 110, CW-415], ['Use', 'Area', 'Share'], rows, 34)
    r.rect(M, 95, CW, 70, HexColor('#F0E5D9'), radius=6)
    r.para('The 8,000 m2 rock / shore buffer is reserved from public access pending investigation. It is not assumed safe or exempt from required cover. The planted and paved areas also depend on investigation, remediation design and opening approvals.', M+13, 151, CW-26, 9.5, 13, INK)
    r.end()


def page_two(r):
    r.start('02 / SPATIAL & LAYER CONCEPT', 'Reversible surfaces above\nan approved isolation system',
            'Schematic section only. No survey, design level, engineering detail or contamination-cap thickness is established.')
    # A deliberately symbolic pair of above-ground assemblies.
    left, right, bw = M, 310, 241
    r.text('PATH / PLAZA  |  4,000 m2', left, 615, 10, GREEN, True)
    r.text('RAISED PLANTING  |  14,000 m2', right, 615, 10, GREEN, True)
    r.rect(left, 549, bw, 40, MINT, stroke=GREEN)
    for x in range(int(left)+40, int(left+bw), 40):
        r.c.setStrokeColor(GREEN)
        r.c.line(x, 581, x, 589)
    r.para('Reclaimed pavers<br/><b>0.06 m takeoff depth</b>', left+10, 580, bw-20, 9, 12)
    r.rect(left, 515, bw, 34, HexColor('#E3D9BF'), stroke=LINE)
    r.para('Secondary fine aggregate | <b>0.03 m</b>', left+10, 538, bw-20, 8.5, 11)
    r.rect(left, 455, bw, 60, HexColor('#C9D1C9'), stroke=LINE)
    r.para('Tested rubble / recycled aggregate<br/><b>0.15 m subbase takeoff depth</b>', left+10, 495, bw-20, 9, 12)
    r.rect(right, 455, bw, 103, HexColor('#C3BAA3'), stroke=SOIL)
    r.para('Recovered mineral / compost blend<br/><b>0.30 m takeoff depth</b><br/>Recipe and performance unresolved', right+12, 526, bw-24, 9, 13)
    # Simple plants: symbolic, with no species assumption.
    for xx in [right+35, right+118, right+200]:
        r.c.setStrokeColor(GREEN)
        r.c.setLineWidth(1.4)
        r.c.line(xx, 558, xx, 588)
        r.c.line(xx, 571, xx-13, 584)
        r.c.line(xx, 577, xx+13, 591)
    r.rect(M, 408, CW, 47, INK)
    r.para('Eventual approved isolation + lined collection + controlled outlet<br/><b>Materials, thickness, gradients and treatment requirements: TBD</b>', M+12, 444, CW-24, 9.5, 13, white)
    r.arrow(M+15, 416, W-M-14, 416, MINT, 1.0)
    r.rect(M, 352, CW, 56, SOIL)
    r.para('Existing ground / original contaminated soil<br/><b>Reuse as backfill prohibited. Stock and remediation masses unknown.</b>', M+12, 393, CW-24, 9.5, 13, white)
    r.para('Figure 1. Symbolic assembly, not to scale. The illustration does not validate support, separation, cap design, drainage feasibility or planting performance.', M, 337, CW, 8.5, 12, GRAY)
    r.para('Water must have a controlled route.', M, 280, CW, 14, 18, INK, True)
    r.para('Do not assume direct infiltration through contaminated soil. Develop a separate lined collection system and controlled outlet after contamination, water-quality and coastal flood constraints are understood. The assumed bulk depths above are quantity inputs, not contamination-cap dimensions or an engineered specification.', M, 252, CW, 10, 14)
    r.para('Hold the terrace geometry until it is verified.', M, 173, CW, 14, 18, INK, True)
    r.para('Validate slopes and accessible routes, load and settlement behavior, retaining works, erosion and coastal flooding. Preserve existing terraces where feasible; any necessary regrading, cover or structural additions change the material account.', M, 145, CW, 10, 14)
    r.end()


def page_three(r):
    r.start('03 / QUANTITIES & PROCUREMENT', 'A defined bulk package,\nwith provisional specifications',
            'All quantities below are design estimates. Density and moisture basis: dry-equivalent tonnes, not measured weights.')
    rows = []
    for item in TAKEOFF:
        rows.append([item['name'], f"{fmt(item['area'])} x {item['depth']:.2f} x {item['density']:.1f}",
                     fmt(item['mass']), item['provenance']])
    bottom = r.table(M, 622, [93, 127, 62, CW-282],
                     ['Material', 'Area x depth x density\n(m2 x m x t/m3)', 'Mass (t)', 'Modeled supply'], rows, [76, 64, 64, 88], sizes=[9, 9, 10, 9])
    r.rect(M, bottom-43, CW, 43, MINT)
    r.text('INSTALLED QUANTIFIED PACKAGE', M+12, bottom-26, 9, INK, True)
    r.c.setFont(BOLD, 16); r.c.setFillColor(INK)
    r.c.drawRightString(W-M-12, bottom-28, f'{fmt(INSTALLED)} t')
    r.para('Procurement conditions', M, 238, CW, 15, 19, INK, True)
    r.para('<b>All rubble:</b> test before acceptance. Crushing changes size; it does not remove contamination. The 70% yield represents usable product after all process rejects, and is a scenario rather than a test result.', M, 208, CW, 10, 14)
    r.para('<b>Imported products:</b> verify recovered or reclaimed provenance, technical suitability and delivery masses. The growing-medium blend is provisionally modeled as entirely secondary material; its recipe, agronomic performance and safety remain unresolved.', M, 151, CW, 10, 14)
    r.para('Not included: membranes, drainage, edges, retaining works, amenities, remediation and other unquantified materials. No virgin content or whole-park material total is inferred for those items.', M, 94, CW, 8.5, 12, GRAY)
    r.end()


def page_four(r):
    r.start('04 / CONSTRUCTION SOLIDS ACCOUNT', 'Close the tracked balance;\nkeep the claim boundary visible',
            'Boundary starts after rubble is produced, before sorting, and ends at handover. No actual calendar dates were supplied.')
    # Main flow: rectangles sized for clear labels, all inputs explicitly meet at installation.
    r.box(M, 621, 145, 94, 'OPENING RUBBLE', '1,450 t', 'Distributed on demolition terraces')
    r.box(224, 621, 145, 94, 'SORT / TEST / PROCESS', '1,450 t', '70% usable product yield')
    r.arrow(189, 580, 224, 580)
    r.box(404, 621, 147, 94, 'ON-SITE REUSE', '1,015 t', 'Path subbase only')
    r.arrow(369, 580, 404, 580)
    r.box(224, 494, 145, 88, 'EXCLUDED MATERIAL', '435 t', 'Receiving facility; classification pending', HexColor('#F0E5D9'))
    r.arrow(296, 527, 296, 494, ORANGE)
    r.box(M, 365, 196, 87, 'IMPORTED SECONDARY SUPPLY', '6,269 t', '65 + 192 + 552 + 5,460 t')
    r.box(355, 365, 196, 87, 'INSTALLED PACKAGE', '7,284 t', 'At construction handover')
    r.arrow(240, 322, 355, 322)
    r.arrow(477, 527, 477, 365)
    r.para('No off-site recycling credit is assigned to the 435 t export. The 8,000 m2 reserved buffer and original soil stock are outside this quantified package, not outside investigation or remediation duties.', M, 270, CW, 9, 13, GRAY)
    r.rect(M, 184, CW, 45, INK, radius=5)
    r.para('<b>1,450 + 6,269 = 7,284 + 435 t</b><br/>Opening tracked solids + imports = installed stock + exports', M+14, 219, CW-28, 11, 14, white)
    rows = [
        ['Rubble reused on site', '70.0%', '1,015 / 1,450'],
        ['On-site share of package', '13.93%', '1,015 / 7,284'],
        ['Reused / recycled package', '100% modeled', 'Conditional on all secondary provenance'],
    ]
    r.table(M, 174, [210, 101, CW-311], ['Indicator', 'Base case', 'Definition / limit'], rows, 25, sizes=[8.5, 8.5, 8.2])
    r.end()


def page_five(r):
    r.start('05 / YIELD & BUILDABILITY', 'Test the yield assumption;\nstage the processing footprint',
            'The installed package remains 7,284 t in every scenario. External recycled aggregate replaces any on-site subbase shortfall.')
    rows = []
    for y in (0, .55, .70, .85):
        accepted = RUBBLE*y
        used = min(accepted, 1080)
        aggregate = max(0, 1080-used)
        exports = RUBBLE-used
        imported = FIXED_IMPORTS+aggregate
        rows.append([f'{y:.0%}', fmt(accepted, 1), fmt(used, 1), fmt(aggregate, 1), fmt(exports, 1), fmt(imported, 1)])
    r.table(M, 622, [57, 84, 89, 95, 83, CW-408],
            ['Usable yield', 'Accepted (t)', 'Used on site (t)', 'Imported subbase (t)', 'Exported (t)', 'Total imports (t)'], rows, 38, sizes=[10, 9.5, 9.5, 9.5, 9.5, 9.5])
    r.para('At 85% yield, 1,232.5 t is accepted but only 1,080 t fits the path demand. The remaining 152.5 t is accepted surplus, included in the 370 t export together with 217.5 t of rejects. It receives no on-site reuse or off-site recycling credit.', M, 417, CW, 9.5, 13)
    r.para('Calculation rule: on-site use = min(1,450 x yield, 1,080); imported subbase = max(0, 1,080 - use); exports = 1,450 - use. Other imports remain 6,204 t.', M, 358, CW, 8.7, 12, GRAY)
    r.para('One temporary pad; staged arrivals.', M, 307, CW, 15, 19, INK, True)
    r.box(M, 274, 158, 98, 'TEMPORARY PAD', '1,000 m2', 'Overlaps future 4,000 m2 paving; removed before opening.')
    r.box(M+174, 274, 159, 98, 'PROCESSING ALLOWANCE', '29 days', '1,450 t / 50 t per day; active days only.')
    r.box(M+349, 274, 158, 98, 'BATCH / BAY', '250 t', '2 m pile x 1.5 t/m3 loose density.')
    r.para('Each 250 t bay requires 83.33 m2 net. Three nominal bays occupy 250 m2, leaving 750 m2 for circulation, plant and segregation within the assumed pad. This footprint is an unvalidated planning allowance.', M, 166, CW, 9.5, 13)
    r.para('Stage release / delivery from the distributed opening rubble stock so 1,450 t is not held on the pad at once. Demolition precedes the accounting boundary. The calendar programme, pad containment, access, segregation and handling sequence remain unvalidated.', M, 110, CW, 9.5, 13)
    r.end()


def page_six(r):
    r.start('06 / DECISION GATES & EVIDENCE', 'A conditional concept,\nready for investigation',
            'Proposed whole-park goal: at least 95% recycled / reused material by installed mass. Status: UNRESOLVED.')
    rows = [
        ['Before material acceptance', 'Characterize all rubble and original soil; define testing and acceptance criteria, classification, segregation and receiving routes. Confirm no original soil is used as backfill.'],
        ['Before technical design', 'Validate ground support, settlement, terrace geometry, accessible slopes, retaining works, flood and erosion conditions. Design approved isolation, lined drainage and a controlled outlet.'],
        ['Before procurement', 'Confirm supplier capacities, recovered provenance, unit properties, growing-medium recipe and performance. Quantify unmodeled works and recalculate the whole-park recycled share.'],
        ['Before processing / opening', 'Validate pad and staging layout, dust and water management, monitoring, removal and handover acceptance. Reconcile measured imports, accepted product, installed quantities, exports and residual stocks.'],
    ]
    r.table(M, 622, [141, CW-141], ['Gate', 'Evidence / action required'], rows, [76, 83, 76, 83], sizes=[9.5, 9.2])
    r.para('What the current account can establish', M, 245, CW, 14, 18, INK, True)
    r.para('The tracked solids arithmetic closes under the planning assumptions. Zero final processing / stockpile stocks are completion targets, not proof of no losses. Water and dust emissions are unresolved; this is not a complete environmental mass balance.', M, 218, CW, 9.5, 13)
    r.para('Source and validation statement', M, 163, CW, 12, 16, INK, True)
    r.para('Design inputs: user prompt and Environmental Metabolism Modeling skill. Area allocation, layer depths, densities, rubble yield, supply and processing scenarios are generated planning assumptions. No survey, sampling, supplier evidence, precedent case or external design dataset was used.', M, 139, CW, 8.8, 12)
    r.para('Local validation: quantity / balance checks and all six PDF pages inspected. Official Explorer parser / import not run.', M, 81, CW, 8.5, 11, GRAY)
    r.end()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=HERE/'design-report.pdf')
    args = parser.parse_args()
    assert sum(area for _, area in AREAS) == 26000
    assert all(abs(i['area']*i['depth']*i['density'] - i['mass']) < 1e-8 for i in TAKEOFF)
    assert all(abs(actual - expected) < 1e-8 for actual, expected in
               [(INSTALLED, 7284), (IMPORTED, 6269), (ONSITE, 1015), (EXPORTED, 435)])
    assert abs(RUBBLE + IMPORTED - INSTALLED - EXPORTED) < 1e-8
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = Report(args.output)
    for make_page in [page_one, page_two, page_three, page_four, page_five, page_six]:
        make_page(report)
    report.c.save()
    print(f'Created {args.output} ({report.page} pages)')


if __name__ == '__main__':
    main()
