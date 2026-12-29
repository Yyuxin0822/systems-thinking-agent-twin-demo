"""PDF design report builder for emm_lib.Design (reportlab)."""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib.utils import ImageReader
from emm_lib import fmt

SS = getSampleStyleSheet()
H1 = ParagraphStyle('h1', parent=SS['Heading1'], fontSize=13, spaceBefore=8, spaceAfter=4, textColor=colors.HexColor('#1d3557'))
H2 = ParagraphStyle('h2', parent=SS['Heading2'], fontSize=10.5, spaceBefore=6, spaceAfter=3, textColor=colors.HexColor('#1d3557'))
P = ParagraphStyle('p', parent=SS['BodyText'], fontSize=8.6, leading=11.2, spaceAfter=4)
C = ParagraphStyle('c', parent=SS['BodyText'], fontSize=6.6, leading=7.8)
CB = ParagraphStyle('cb', parent=C, fontName='Helvetica-Bold', textColor=colors.white)
CAP = ParagraphStyle('cap', parent=P, fontSize=7.4, textColor=colors.HexColor('#444444'), alignment=1)
WIDTH = A4[0] - 30 * mm


def esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def table(header, rows, widths=None):
    data = [[Paragraph(esc(h), CB) for h in header]] + [[Paragraph(esc(c), C) for c in r] for r in rows]
    if widths: tot = sum(widths); widths = [w / tot * WIDTH for w in widths]
    t = Table(data, colWidths=widths, repeatRows=1)
    st = [('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1d3557')), ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#aaaaaa')),
          ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, -1), 1.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5),
          ('LEFTPADDING', (0, 0), (-1, -1), 2.5), ('RIGHTPADDING', (0, 0), (-1, -1), 2.5),
          ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f3f5f8')])]
    for i, r in enumerate(rows, 1):
        for j, c in enumerate(r):
            if str(c) in ('FAIL', 'IMBALANCE'): st.append(('BACKGROUND', (j, i), (j, i), colors.HexColor('#f4b6b6')))
            if str(c) in ('PASS',): st.append(('BACKGROUND', (j, i), (j, i), colors.HexColor('#cdeccd')))
    t.setStyle(TableStyle(st)); return t


def img(path, maxw=WIDTH, maxh=225 * mm):
    w, h = ImageReader(path).getSize(); s = min(maxw / w, maxh / h)
    return Image(path, w * s, h * s)


def build_pdf(D, outdir, sc):
    doc = SimpleDocTemplate(os.path.join(outdir, 'design-report.pdf'), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
                            topMargin=14 * mm, bottomMargin=14 * mm, title=D.title, author='Environmental metabolism modelling')
    S = []
    S.append(Paragraph(esc(D.title), ParagraphStyle('t', parent=SS['Title'], fontSize=17, textColor=colors.HexColor('#1d3557'))))
    S.append(Paragraph(esc(f'Design report - environmental metabolism model (input / process / output twins, stocks, flows). Boundary: {D.space}. Period: {D.period}.'), P))

    def sec(title, key):
        S.append(Paragraph(title, H1))
        for p in D.narr.get(key, []):
            if isinstance(p, tuple): S.append(Paragraph(esc(p[0]), H2)); p = p[1]
            S.append(Paragraph(p, P))

    sec('1. Goals, KPIs and design requirements', 'goals')
    S.append(table(['KPI', 'Modelled value', 'Target', 'Unit', 'Status', 'Note'],
                   [[f"{k['id']} {k['name']}", k['value'] if isinstance(k['value'], str) else fmt(k['value']), k['target'], k['unit'], k['status'], k['note']] for k in D.kpis],
                   [26, 10, 12, 9, 7, 36]))
    sec('2. Setting and assumptions', 'setting')
    S.append(table(['ID', 'Assumption', 'Value', 'Unit', 'Basis'],
                   [[a['id'], a['text'], '' if a['value'] is None else (a['value'] if isinstance(a['value'], str) else fmt(a['value'])), a['unit'], a['basis']] for a in D.assumptions],
                   [6, 40, 9, 9, 36]))
    sec('3. Design', 'design')
    for path, cap in D.figs:
        S.append(img(path, maxh=150 * mm)); S.append(Paragraph(esc(cap), CAP))
    S.append(Paragraph('Asset twins', H2))
    S.append(table(['Twin ID', 'Role', 'Asset', 'Location', 'What it is / does'],
                   [[D.tid(k), t['role'] + (' (site)' if t['site'] else ''), t['name'], 'on platform' if t['onsite'] else 'off-platform (outside boundary)', t['desc']] for k, t in D.twins.items()],
                   [14, 7, 20, 11, 48]))
    for title, header, rows, widths in D.extra_tables:
        S.append(Paragraph(esc(title), H2)); S.append(table(header, rows, widths))
    sec('4. Validation', 'validation')
    S.append(Paragraph('4.1 Asset balances (physical conservation per asset over the period)', H2))
    rows = []
    for r in D.twin_balances():
        if 'inflow' in r: rows.append([D.twins[r['twin']]['dname'], r['group'], fmt(r['inflow']), fmt(r['outflow']), fmt(r['dstock']), f"{r['residual']:.2f}", r['status']])
        else: rows.append([D.twins[r['twin']]['dname'], r['group'], '-', '-', '-', '-', r['status']])
    S.append(table(['Asset', 'Balance group', 'Inflow', 'Outflow', 'Stock change', 'Residual', 'Status'], rows, [24, 16, 10, 10, 9, 8, 23]))
    S.append(Paragraph('4.2 Boundary balances', H2))
    bb = D.boundary_balances()
    S.append(table(['Balance group', 'Inflow', 'Outflow', 'Stock change', 'Residual', 'Status'],
                   [[r['group'], fmt(r['inflow']), fmt(r['outflow']), fmt(r['dstock']), f"{r['residual']:.2f}", r['status']] for r in bb], [30, 14, 14, 14, 12, 16]))
    S.append(Paragraph('Units: ' + '; '.join(f'{k} in {v[0]} (stocks {v[1]})' for k, v in D.units.items()) +
                       '. Balance groups combine systems only through the conversion factors recorded in ledger.json (closureGroups).', P))
    if D.spatial:
        S.append(Paragraph('4.3 Spatial constraints', H2))
        S.append(table(['Item', 'Required', 'Available', 'Unit', 'Status', 'Note'], [[s['item'], s['required'], s['available'], s['unit'], s['status'], s['note']] for s in D.spatial], [24, 10, 10, 6, 7, 43]))
    if D.see:
        S.append(Paragraph('4.4 Socio-economic-environmental (SEE) constraints', H2))
        S.append(table(['Aspect', 'Finding', 'Status'], [[s['aspect'], s['finding'], s['status']] for s in D.see], [16, 70, 14]))
    S.append(Paragraph('4.5 What passed, failed or remains untested', H2))
    S.append(table(['Check', 'Result', 'Method / remark'], [[f['check'], f['result'], f['note']] for f in D.findings], [32, 12, 56]))
    sec('5. Trade-offs, unresolved issues and schema limitations', 'tradeoffs')
    if D.unres:
        S.append(table(['ID', 'Asset', 'Direction', 'System', 'Quantity', 'Unit', 'Reason unresolved'],
                       [[u['id'], u['asset'], u['direction'], u['system'], u['quantity'], u['unit'], u['reason']] for u in D.unres], [8, 14, 8, 8, 18, 7, 37]))
    for l in D.limits: S.append(Paragraph('Schema limitation: ' + esc(l), P))
    sec('6. Export and completion check', 'export')
    S.append(table(['Local export check', 'Result', 'Detail'], [[c['check'], c['result'], c['detail']] for c in sc], [56, 10, 34]))
    S.append(PageBreak())
    S.append(Paragraph('Appendix A. Stocks recorded in the graph', H1))
    S.append(table(['Stock ID', 'Asset', 'Quantity', 'Opening', 'Closing', 'Unit', 'Capacity', 'Basis'],
                   [[s['id'], D.twins[s['twin']]['dname'], s['qname'], fmt(s['opening']), fmt(s['closing']), s['unit'], s['capacity'] or '', s['basis']] for s in D.stocks.values()],
                   [16, 13, 17, 8, 8, 6, 10, 22]))
    S.append(Paragraph('Appendix B. Flows recorded in the graph (totals over the period)', H1))
    S.append(table(['Flow ID', 'From', 'To', 'System', 'Quantity', 'Value', 'Unit', 'Evidence', 'Basis'],
                   [[f['id'], D.twins[f['src']]['dname'], D.twins[f['dst']]['dname'], f['system'], f['qname'], fmt(f['value']), f['unit'], f['kind'], f['basis']] for f in D.flows.values()],
                   [14, 10, 10, 6, 14, 7, 8, 9, 22]))
    S.append(Paragraph('Appendix C. Boundary exchanges (no asset at the other end)', H1))
    S.append(table(['Exchange ID', 'Asset', 'Direction', 'System', 'Quantity', 'Value', 'Unit', 'Evidence', 'Basis'],
                   [[e['id'], D.twins[e['twin']]['dname'], e['direction'], e['system'], e['qname'], fmt(e['value']), e['unit'], e['kind'], e['basis']] for e in D.exchs.values()],
                   [14, 11, 7, 6, 16, 7, 8, 9, 22]))

    def foot(c, d):
        c.saveState(); c.setFont('Helvetica', 6.5); c.setFillColor(colors.grey)
        c.drawString(15 * mm, 8 * mm, D.title); c.drawRightString(A4[0] - 15 * mm, 8 * mm, f'page {d.page}'); c.restoreState()
    doc.build(S, onFirstPage=foot, onLaterPages=foot)
