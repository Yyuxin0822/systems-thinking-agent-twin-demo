"""Environmental-metabolism modelling helper (stocks, flows, balances, DTDL/Explorer export, report).

A Design holds asset twins, stocks, flows and boundary exchanges. It validates
conservation per asset and for the boundary, exports model.json / graph.json /
ledger.json / calculations.md, draws system diagrams and builds design-report.pdf.
All numbers come from the calling calculations.py; nothing is hard-coded here.
"""
import json, math, os
from collections import OrderedDict, defaultdict

NS = 'dtmi:com:example:'
ROLE = {'input': 'InputTwin;2', 'process': 'ProcessTwin;2', 'output': 'OutputTwin;2'}
ROLE_COL = {'input': '#cfe8cf', 'process': '#cfdff2', 'output': '#f6dcc0'}
SYS_COL = {'energy': '#d98c00', 'water': '#1f77b4', 'waste': '#7b5a3a', 'food': '#3a8f3a',
           'materials': '#7a52a3'}


def fmt(v):
    a = abs(v)
    if a >= 100: return f'{v:,.0f}'
    if a >= 10: return f'{v:,.1f}'
    return f'{v:,.2f}'


class Design:
    def __init__(self, prefix, title, requested, other_units=None, space='', period='', closure=None,
                 model_path=None):
        self.prefix, self.title = prefix, title
        self.requested = OrderedDict(requested)            # sys -> (flowUnit, stockUnit, factor)
        self.units = OrderedDict(requested)
        for k, v in (other_units or {}).items(): self.units[k] = v
        self.space, self.period = space, period
        self.closure = closure or [{k: 1.0} for k in requested]
        self.closure_names = None
        self.model_path = model_path
        self.twins, self.stocks, self.flows, self.exchs = OrderedDict(), OrderedDict(), OrderedDict(), OrderedDict()
        self.assumptions, self.kpis, self.unres, self.limits = [], [], [], []
        self.spatial, self.see, self.findings, self.narr = [], [], [], OrderedDict()
        self.extra_tables = []     # (title, header, rows)
        self.figs = []             # (path, caption)

    # ------------------------------------------------------------------ building
    def tid(self, key): return f'{self.prefix}-{key}'

    def twin(self, key, role, name, dname, system, onsite=True, parent='platform', pos=None, desc='',
             terminal=False, site=False):
        if key in self.twins: return key
        assert len(dname) <= 30, dname
        self.twins[key] = dict(key=key, role=role, name=name, dname=dname, system=system, onsite=onsite,
                               parent=(parent if onsite and not site else None), pos=pos, desc=desc,
                               terminal=terminal, site=site)
        return key

    def stock(self, sid, twin, qname, dname, opening, closing, system=None, capacity=None, basis=''):
        assert twin in self.twins and not self.twins[twin]['site']
        assert len(dname) <= 30, dname
        system = system or self.twins[twin]['system']
        fid = f'{self.prefix}_s_{sid}'
        assert fid not in self.stocks
        self.stocks[fid] = dict(id=fid, twin=twin, qname=qname, dname=dname, opening=float(opening),
                                closing=float(closing), system=system, unit=self.units[system][1],
                                capacity=capacity, basis=basis)

    def flow(self, fid, src, dst, system, qname, dname, value, basis='', kind='calculated'):
        assert src in self.twins and dst in self.twins, (src, dst)
        assert not self.twins[src]['site'] and not self.twins[dst]['site']
        assert len(dname) <= 30, dname
        assert value >= 0 and math.isfinite(value), (fid, value)
        full = f'{self.prefix}_f_{fid}'
        assert full not in self.flows, full
        self.flows[full] = dict(id=full, src=src, dst=dst, system=system, qname=qname, dname=dname,
                                value=float(value), unit=self.units[system][0], basis=basis, kind=kind)

    def exch(self, eid, twin, direction, system, qname, dname, value, basis='', kind='calculated'):
        assert self.twins[twin]['onsite'] and not self.twins[twin]['site'], twin
        assert direction in ('inflow', 'outflow') and value >= 0 and math.isfinite(value), (eid, value)
        assert len(dname) <= 30, dname
        full = f'{self.prefix}-x-{eid}'
        assert full not in self.exchs
        self.exchs[full] = dict(id=full, twin=twin, direction=direction, system=system, qname=qname,
                                dname=dname, value=float(value), unit=self.units[system][0], basis=basis,
                                kind=kind)

    def assume(self, aid, text, value=None, unit='', basis='design assumption'):
        self.assumptions.append(dict(id=aid, text=text, value=value, unit=unit, basis=basis))
        return value

    def kpi(self, kid, name, value, target, unit, passed, note=''):
        self.kpis.append(dict(id=kid, name=name, value=value, target=target, unit=unit,
                              status=(passed if isinstance(passed, str) else 'PASS' if bool(passed) else 'FAIL'),
                              note=note))

    def unresolved(self, uid, asset, direction, system, quantity, unit, reason):
        self.unres.append(dict(id=uid, asset=self.tid(asset) if asset in self.twins else asset,
                               direction=direction, system=system, quantity=quantity, unit=unit, reason=reason))

    # ------------------------------------------------------------------ balances
    def net(self, twin, system):
        i = sum(f['value'] for f in self.flows.values() if f['dst'] == twin and f['system'] == system)
        o = sum(f['value'] for f in self.flows.values() if f['src'] == twin and f['system'] == system)
        i += sum(e['value'] for e in self.exchs.values() if e['twin'] == twin and e['system'] == system and e['direction'] == 'inflow')
        o += sum(e['value'] for e in self.exchs.values() if e['twin'] == twin and e['system'] == system and e['direction'] == 'outflow')
        ds = sum((s['closing'] - s['opening']) / self.units[system][2] for s in self.stocks.values()
                 if s['twin'] == twin and s['system'] == system)
        return i, o, ds

    def touched(self, twin):
        ss = set(f['system'] for f in self.flows.values() if twin in (f['src'], f['dst']))
        ss |= set(e['system'] for e in self.exchs.values() if e['twin'] == twin)
        ss |= set(s['system'] for s in self.stocks.values() if s['twin'] == twin)
        return ss

    def gname(self, g):
        return ' + '.join(g.keys())

    def twin_balances(self):
        rows = []
        for k, t in self.twins.items():
            if t['site']: continue
            ts = self.touched(k)
            for g in self.closure:
                gs = [s for s in g if s in ts]
                if not gs: continue
                if not t['onsite']:
                    rows.append(dict(twin=k, group=self.gname(g), status='outside boundary - not balanced')); continue
                if t['terminal']:
                    rows.append(dict(twin=k, group=self.gname(g), status='dependency asset - internal process not modelled')); continue
                I = O = DS = 0.0
                for s in gs:
                    i, o, ds = self.net(k, s); I += i * g[s]; O += o * g[s]; DS += ds * g[s]
                res = I - O - DS
                tol = max(0.5, 1e-4 * max(I, O))
                rows.append(dict(twin=k, group=self.gname(g), inflow=I, outflow=O, dstock=DS, residual=res,
                                 status='balanced' if abs(res) <= tol else 'IMBALANCE'))
        return rows

    def boundary_balances(self):
        rows = []
        for g in self.closure:
            I = O = DS = 0.0; items_in, items_out = [], []
            for f in self.flows.values():
                if f['system'] not in g: continue
                a, b = self.twins[f['src']], self.twins[f['dst']]
                ain = a['onsite'] and not a['terminal']; bin_ = b['onsite'] and not b['terminal']
                v = f['value'] * g[f['system']]
                if bin_ and not ain: I += v; items_in.append((f"{a['dname']} > {b['dname']}: {f['dname']}", v, f['system']))
                if ain and not bin_: O += v; items_out.append((f"{a['dname']} > {b['dname']}: {f['dname']}", v, f['system']))
            for e in self.exchs.values():
                if e['system'] not in g or self.twins[e['twin']]['terminal']: continue
                v = e['value'] * g[e['system']]
                nm = f"{self.twins[e['twin']]['dname']}: {e['dname']}"
                if e['direction'] == 'inflow': I += v; items_in.append((nm, v, e['system']))
                else: O += v; items_out.append((nm, v, e['system']))
            for s in self.stocks.values():
                t = self.twins[s['twin']]
                if s['system'] in g and t['onsite'] and not t['terminal']:
                    DS += (s['closing'] - s['opening']) / self.units[s['system']][2] * g[s['system']]
            res = I - O - DS
            rows.append(dict(group=self.gname(g), inflow=I, outflow=O, dstock=DS, residual=res,
                             status='balanced' if abs(res) <= max(1.0, 1e-4 * max(I, O)) else 'IMBALANCE',
                             items_in=sorted(items_in, key=lambda x: -x[1]), items_out=sorted(items_out, key=lambda x: -x[1])))
        return rows

    # ------------------------------------------------------------------ export
    def graph(self):
        twins, rels = [], []
        bid = self.tid('boundary')
        inb = lambda k: self.twins[k]['onsite']
        b = {'$dtId': bid, '$metadata': {'$model': NS + 'SpatiotemporalBoundary;2'}, 'spaceExtent': self.space,
             'period': self.period, 'isEnvironment': True,
             'stockIds': {s['id']: True for s in self.stocks.values() if inb(s['twin'])},
             'flowIds': {f['id']: True for f in self.flows.values() if inb(f['src']) or inb(f['dst'])},
             'boundarySystemDefinition': {k: {'flowUnit': v[0], 'stockUnit': v[1], 'flowToStockFactor': float(v[2])}
                                          for k, v in self.requested.items()}}
        twins.append(b)
        for k, t in self.twins.items():
            d = {'$dtId': self.tid(k), '$metadata': {'$model': NS + ROLE[t['role']]}, 'name': t['name'],
                 'displayName': t['dname'], 'system': t['system']}
            st = {s['id']: {'quantityName': s['qname'], 'displayName': s['dname'], 'opening': s['opening'],
                            'closing': s['closing'], 'unit': s['unit']} for s in self.stocks.values() if s['twin'] == k}
            if st: d['stock'] = st
            twins.append(d)
            if t['site']:
                rels.append({'$relationshipId': f'{self.prefix}-bounded-{k}', '$sourceId': self.tid(k), '$targetId': bid,
                             '$relationshipName': 'boundedBy'})
            if t['parent']:
                rels.append({'$relationshipId': f"{self.prefix}-contains-{t['parent']}-{k}", '$sourceId': self.tid(t['parent']),
                             '$targetId': self.tid(k), '$relationshipName': 'spatiallyContains'})
        grp = OrderedDict()
        for f in self.flows.values(): grp.setdefault((f['src'], f['dst'], f['system']), []).append(f)
        for (a, c, s), fl in grp.items():
            rels.append({'$relationshipId': f'{self.prefix}-flow-{a}-{c}-{s}', '$sourceId': self.tid(a), '$targetId': self.tid(c),
                         '$relationshipName': 'flowsTo',
                         'name': f"{self.twins[a]['name']} to {self.twins[c]['name']} ({s})", 'system': s,
                         'flow': {f['id']: {'quantityName': f['qname'], 'displayName': f['dname'], 'value': f['value'],
                                            'unit': f['unit']} for f in fl}})
        for e in self.exchs.values():
            rels.append({'$relationshipId': e['id'], '$sourceId': bid, '$targetId': self.tid(e['twin']),
                         '$relationshipName': 'boundaryExchange', 'direction': e['direction'], 'system': e['system'],
                         'quantityName': e['qname'], 'displayName': e['dname'], 'value': e['value'], 'unit': e['unit']})
        model = json.load(open(self.model_path))
        return {'digitalTwinsFileInfo': {'fileVersion': '1.0.0'}, 'digitalTwinsModels': model,
                'digitalTwinsGraph': {'digitalTwins': twins, 'relationships': rels}}

    def ledger(self):
        inb = lambda k: self.twins[k]['onsite']
        tb, bb = self.twin_balances(), self.boundary_balances()
        for r in bb:
            r['items_in'] = [dict(item=a, value=v, system=s) for a, v, s in r['items_in']]
            r['items_out'] = [dict(item=a, value=v, system=s) for a, v, s in r['items_out']]
        return {
            'design': self.title, 'idPrefix': self.prefix,
            'boundary': {'id': self.tid('boundary'), 'spaceExtent': self.space, 'period': self.period,
                         'requestedSystems': {k: dict(flowUnit=v[0], stockUnit=v[1], flowToStockFactor=v[2]) for k, v in self.requested.items()}},
            'systemUnits': {k: dict(flowUnit=v[0], stockUnit=v[1], flowToStockFactor=v[2]) for k, v in self.units.items() if k not in self.requested},
            'closureGroups': [dict(group=self.gname(g), factorsToCommonUnit=g) for g in self.closure],
            'assets': {self.tid(k): dict(role=t['role'], location=('inside boundary (on platform)' if t['onsite'] else 'outside boundary (off-platform)'),
                                         dependencyOnly=t['terminal'], description=t['desc']) for k, t in self.twins.items()},
            'assumptions': self.assumptions,
            'stocks': {s['id']: dict(asset=self.tid(s['twin']), system=s['system'], quantityName=s['qname'], opening=s['opening'],
                                     closing=s['closing'], unit=s['unit'], capacity=s['capacity'], inBoundary=inb(s['twin']),
                                     timing='opening = start of period, closing = end of period', basis=s['basis']) for s in self.stocks.values()},
            'flows': {f['id']: dict(source=self.tid(f['src']), target=self.tid(f['dst']), system=f['system'], quantityName=f['qname'],
                                    value=f['value'], unit=f['unit'], timeBasis='total over the boundary period (one year)',
                                    inBoundary=(inb(f['src']) or inb(f['dst'])), evidenceType=f['kind'], basis=f['basis']) for f in self.flows.values()},
            'boundaryExchanges': {e['id']: dict(asset=self.tid(e['twin']), direction=e['direction'], system=e['system'],
                                                quantityName=e['qname'], value=e['value'], unit=e['unit'],
                                                timeBasis='total over the boundary period (one year)', evidenceType=e['kind'], basis=e['basis']) for e in self.exchs.values()},
            'unresolved': self.unres, 'schemaLimitations': self.limits,
            'kpis': self.kpis, 'assetBalances': tb, 'boundaryBalances': bb,
            'spatialChecks': self.spatial, 'socioEconomicEnvironmental': self.see, 'findings': self.findings,
        }

    def structure_checks(self, g):
        out = []
        tw = g['digitalTwinsGraph']['digitalTwins']; rl = g['digitalTwinsGraph']['relationships']
        ids = [t['$dtId'] for t in tw]; models = {m['@id'] for m in g['digitalTwinsModels']}
        def chk(name, ok, detail=''): out.append(dict(check=name, result='pass' if ok else 'FAIL', detail=detail))
        chk('JSON round-trip of graph.json', json.loads(json.dumps(g)) == g)
        chk('unique twin IDs', len(ids) == len(set(ids)), f'{len(ids)} twins')
        chk('unique relationship IDs', len({r['$relationshipId'] for r in rl}) == len(rl), f'{len(rl)} relationships')
        chk('every twin references a bundled model ID', all(t['$metadata']['$model'] in models for t in tw))
        chk('relationship endpoints exist', all(r['$sourceId'] in ids and r['$targetId'] in ids for r in rl))
        fids, sids, fin = [], [], True
        import re
        keyre = re.compile(r'^[A-Za-z](?:[A-Za-z0-9_]*[A-Za-z0-9])?$')
        for t in tw:
            for k, s in t.get('stock', {}).items():
                sids.append(k); fin &= all(math.isfinite(s[x]) for x in ('opening', 'closing'))
                fin &= set(s) == {'quantityName', 'displayName', 'opening', 'closing', 'unit'}
        for r in rl:
            if r['$relationshipName'] == 'flowsTo':
                for k, f in r['flow'].items():
                    fids.append(k); fin &= math.isfinite(f['value']) and set(f) == {'quantityName', 'displayName', 'value', 'unit'}
            if r['$relationshipName'] == 'boundaryExchange': fin &= math.isfinite(r['value']) and r['value'] >= 0
        chk('stock and flow IDs unique across graph', len(set(fids + sids)) == len(fids + sids), f'{len(sids)} stocks, {len(fids)} flows')
        chk('map keys are valid DTDL map keys', all(keyre.match(k) for k in fids + sids))
        chk('finite numeric values and declared map-entry fields only', bool(fin))
        chk('displayName <= 30 characters', all(len(t.get('displayName', '')) <= 30 for t in tw))
        b = [t for t in tw if t['$metadata']['$model'].endswith('SpatiotemporalBoundary;2')]
        chk('exactly one boundary twin', len(b) == 1)
        chk('boundary stockIds/flowIds reference existing IDs', set(b[0]['stockIds']) <= set(sids) and set(b[0]['flowIds']) <= set(fids))
        chk('one boundarySystemDefinition entry per requested system', set(b[0]['boundarySystemDefinition']) == set(self.requested))
        chk('one boundedBy link from the site twin', sum(r['$relationshipName'] == 'boundedBy' for r in rl) == 1)
        par = {r['$targetId']: r['$sourceId'] for r in rl if r['$relationshipName'] == 'spatiallyContains'}
        def cyc(x):
            seen = set()
            while x in par:
                if x in seen: return True
                seen.add(x); x = par[x]
            return False
        chk('no containment cycles', not any(cyc(x) for x in par))
        chk('boundaryExchange targets are on-site assets', all(self.twins[r['$targetId'][len(self.prefix) + 1:]]['onsite'] for r in rl if r['$relationshipName'] == 'boundaryExchange'))
        # ledger agreement
        ok = True
        for r in rl:
            if r['$relationshipName'] == 'flowsTo':
                for k, f in r['flow'].items(): ok &= abs(self.flows[k]['value'] - f['value']) < 1e-9
        for t in tw:
            for k, s in t.get('stock', {}).items(): ok &= abs(self.stocks[k]['closing'] - s['closing']) < 1e-9
        chk('graph values agree with ledger values', bool(ok))
        return out

    # ------------------------------------------------------------------ figures
    def diagram(self, path, systems=None, title=None, figsize=None, pos=None):
        import matplotlib; matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
        systems = systems or list(self.requested)
        pos = pos or {}
        P_ = lambda k: pos.get(k) or self.twins[k]['pos']
        keys = [k for k, t in self.twins.items() if not t['site'] and P_(k) and
                (set(systems) & (set(f['system'] for f in self.flows.values() if k in (f['src'], f['dst'])) |
                                 set(e['system'] for e in self.exchs.values() if e['twin'] == k)))]
        W, H, DX, DY = 2.7, 0.95, 3.9, 1.75
        xy = {k: (P_(k)[0] * DX, -P_(k)[1] * DY) for k in keys}
        xs = [p[0] for p in xy.values()]; ys = [p[1] for p in xy.values()]
        fig, ax = plt.subplots(figsize=figsize or (max(8, (max(xs) - min(xs) + DX) * 0.92), max(4, (max(ys) - min(ys) + DY) * 0.92)))
        agg = OrderedDict()
        for f in self.flows.values():
            if f['system'] in systems and f['src'] in xy and f['dst'] in xy:
                agg[(f['src'], f['dst'], f['system'])] = agg.get((f['src'], f['dst'], f['system']), 0) + f['value']
        pair_n = defaultdict(int)
        for (a, b, s), v in agg.items():
            (x0, y0), (x1, y1) = xy[a], xy[b]
            n = pair_n[frozenset((a, b))]; pair_n[frozenset((a, b))] += 1
            dx, dy = x1 - x0, y1 - y0
            def edge(x, y, ddx, ddy):
                if abs(ddx) * H / 2 > abs(ddy) * W / 2: return x + math.copysign(W / 2, ddx), y + ddy * (W / 2) / abs(ddx)
                return x + ddx * (H / 2) / abs(ddy) if ddy else x, y + math.copysign(H / 2, ddy)
            p0 = edge(x0, y0, dx, dy); p1 = edge(x1, y1, -dx, -dy)
            rad = 0.10 + 0.14 * n
            col = SYS_COL.get(s, '#555555')
            ax.add_patch(FancyArrowPatch(p0, p1, connectionstyle=f'arc3,rad={rad}', arrowstyle='-|>', mutation_scale=9,
                                         lw=0.9, color=col, alpha=0.85, zorder=1))
            mx, my = p0[0] + 0.42 * (p1[0] - p0[0]), p0[1] + 0.42 * (p1[1] - p0[1])
            L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1
            ox, oy = (p1[1] - p0[1]) / L, -(p1[0] - p0[0]) / L
            ax.text(mx + ox * rad * L * 0.45, my + oy * rad * L * 0.45, fmt(v), fontsize=5.6, color=col, ha='center', va='center',
                    bbox=dict(fc='white', ec='none', pad=0.4, alpha=0.8), zorder=3)
        for k in keys:
            t = self.twins[k]; x, y = xy[k]
            ls = '-' if t['onsite'] else '--'
            fc = '#e4e4e4' if t['terminal'] else ROLE_COL[t['role']]
            ax.add_patch(FancyBboxPatch((x - W / 2, y - H / 2), W, H, boxstyle='round,pad=0.02,rounding_size=0.08', fc=fc,
                                        ec='#333333', lw=0.9, ls=ls, zorder=2))
            ei = sum(e['value'] for e in self.exchs.values() if e['twin'] == k and e['system'] in systems and e['direction'] == 'inflow')
            eo = sum(e['value'] for e in self.exchs.values() if e['twin'] == k and e['system'] in systems and e['direction'] == 'outflow')
            st = [s for s in self.stocks.values() if s['twin'] == k and s['system'] in systems]
            lines = []
            if ei or eo: lines.append('env ' + (f'in {fmt(ei)}' if ei else '') + (' / ' if ei and eo else '') + (f'out {fmt(eo)}' if eo else ''))
            if st: lines.append('stock ' + '; '.join(f"{fmt(s['opening'])}>{fmt(s['closing'])} {s['unit']}" for s in st[:2]))
            ax.text(x, y + (0.2 if lines else 0), t['dname'], fontsize=6.6, ha='center', va='center', weight='bold', zorder=4)
            if lines: ax.text(x, y - 0.2, '\n'.join(lines), fontsize=5.0, ha='center', va='center', color='#333333', zorder=4, style='italic')
        ax.set_xlim(min(xs) - W, max(xs) + W); ax.set_ylim(min(ys) - H * 1.2, max(ys) + H * 1.5)
        ax.axis('off')
        un = '; '.join(f'{s}: {self.units[s][0]}' for s in systems)
        ax.set_title((title or f'{self.title} - asset and flow diagram') + f'\n({un}; green = input, blue = process, orange = output, grey = dependency asset, dashed = outside boundary)', fontsize=8)
        fig.savefig(path, dpi=170, bbox_inches='tight'); plt.close(fig)

    def boundary_chart(self, path, gi=0, title=None, topn=9):
        import matplotlib; matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        b = self.boundary_balances()[gi]
        fig, axs = plt.subplots(1, 2, figsize=(11, 3.6))
        for ax, items, nm, c in ((axs[0], b['items_in'], 'Inflows across boundary', '#4c8f4c'), (axs[1], b['items_out'], 'Outflows across boundary', '#c0763a')):
            ag = {}
            for a_, v_, s_ in items: ag[a_] = ag.get(a_, 0) + v_
            items = sorted(((a_, v_, '') for a_, v_ in ag.items()), key=lambda x: -x[1])
            it = items[:topn]
            if len(items) > topn: it = it + [('other', sum(v for _, v, _ in items[topn:]), '')]
            it = it[::-1]
            ax.barh([a[:60] for a, _, _ in it], [v for _, v, _ in it], color=c)
            for i, (_, v, _) in enumerate(it): ax.text(v, i, ' ' + fmt(v), va='center', fontsize=6)
            ax.set_title(nm, fontsize=8); ax.tick_params(labelsize=6); ax.margins(x=0.18)
            for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
        fig.suptitle(title or f"Boundary balance - {b['group']} (in {fmt(b['inflow'])}, out {fmt(b['outflow'])}, stock change {fmt(b['dstock'])}, residual {fmt(b['residual'])})", fontsize=8.5)
        fig.subplots_adjust(wspace=0.9, top=0.84); fig.savefig(path, dpi=170, bbox_inches='tight'); plt.close(fig)

    # ------------------------------------------------------------------ write-out
    def write(self, outdir, calc_lines, readme_extra=''):
        os.makedirs(outdir, exist_ok=True); os.makedirs(os.path.join(outdir, 'figures'), exist_ok=True)
        tb, bb = self.twin_balances(), self.boundary_balances()
        bad = [r for r in tb if r['status'] == 'IMBALANCE'] + [r for r in bb if r['status'] == 'IMBALANCE']
        for r in bad: print('IMBALANCE', {k: v for k, v in r.items() if not k.startswith('items')})
        assert not bad, 'balance failure'
        g = self.graph(); sc = self.structure_checks(g)
        assert all(c['result'] == 'pass' for c in sc), [c for c in sc if c['result'] != 'pass']
        led = self.ledger(); led['exportStructureChecks'] = sc
        led['importStatus'] = ('Checked locally only (structure, IDs, units, balances). Not validated with the official DTDL parser '
                               'and not imported into an Azure Digital Twins instance.')
        json.dump(json.load(open(self.model_path)), open(os.path.join(outdir, 'model.json'), 'w'), indent=2)
        json.dump(g, open(os.path.join(outdir, 'graph.json'), 'w'), indent=1)
        json.dump(led, open(os.path.join(outdir, 'ledger.json'), 'w'), indent=1)
        # calculations.md
        L = [f'# Calculations - {self.title}', '', 'Generated by `calculations.py` (run it to reproduce every number, the graph, the ledger and the report).', '']
        L += calc_lines
        L += ['', '## Asset balances (inflow - outflow - stock change)', '', '| Asset | Balance group | Inflow | Outflow | Stock change | Residual | Status |', '|---|---|---:|---:|---:|---:|---|']
        for r in tb:
            if 'inflow' in r: L.append(f"| {self.twins[r['twin']]['dname']} | {r['group']} | {fmt(r['inflow'])} | {fmt(r['outflow'])} | {fmt(r['dstock'])} | {r['residual']:.3f} | {r['status']} |")
            else: L.append(f"| {self.twins[r['twin']]['dname']} | {r['group']} | - | - | - | - | {r['status']} |")
        L += ['', '## Boundary balances', '', '| Balance group | Inflow | Outflow | Stock change | Residual | Status |', '|---|---:|---:|---:|---:|---|']
        for r in bb: L.append(f"| {r['group']} | {fmt(r['inflow'])} | {fmt(r['outflow'])} | {fmt(r['dstock'])} | {r['residual']:.3f} | {r['status']} |")
        L += ['', '## KPIs', '', '| KPI | Value | Target | Unit | Status | Note |', '|---|---:|---|---|---|---|']
        for k in self.kpis: L.append(f"| {k['id']} {k['name']} | {k['value'] if isinstance(k['value'], str) else fmt(k['value'])} | {k['target']} | {k['unit']} | {k['status']} | {k['note']} |")
        L += ['', '## Export structure checks (local)', ''] + [f"- {c['check']}: {c['result']} {c['detail']}" for c in sc]
        open(os.path.join(outdir, 'calculations.md'), 'w').write('\n'.join(L) + '\n')
        from emm_report import build_pdf
        build_pdf(self, outdir, sc)
        n_t = len(self.twins); n_f = len(self.flows); n_s = len(self.stocks); n_e = len(self.exchs)
        R = [f'# {self.title}', '', readme_extra, '',
             '## Files', '',
             '- `design-report.pdf` - design, assumptions, validation findings, unresolved issues (the primary document).',
             '- `model.json` - DTDL v2 interface definitions (bundled skill model, unchanged).',
             f'- `graph.json` - Azure Digital Twins Explorer import file: {n_t} asset twins + 1 boundary, {n_f} flow records, {n_s} stocks, {n_e} boundary exchanges (model definitions embedded).',
             '- `ledger.json` - assumptions, evidence type and basis per stock/flow/exchange, capacities, balances, KPIs, unresolved items, schema limitations.',
             '- `calculations.py`, `emm_lib.py`, `emm_report.py` - reproducible calculation and export code; `calculations.md` - calculation record and balance tables.',
             '- `figures/` - diagrams used in the report.', '',
             '## Import into Azure Digital Twins Explorer', '',
             '1. Upload `model.json` in the Models panel (skip if `dtmi:com:example:*;2` is already loaded).',
             '2. Twin Graph > Import Graph > open `graph.json`, review, Save.',
             f"3. Query this design only: `SELECT * FROM digitaltwins T WHERE STARTSWITH(T.$dtId, '{self.prefix}-')`.", '',
             'Status: checked locally only (structure, IDs, units, balances). Not validated with the official DTDL parser and not imported into a live Azure Digital Twins instance.', '',
             '## KPI summary', '', '| KPI | Value | Target | Unit | Status |', '|---|---:|---|---|---|']
        for k in self.kpis: R.append(f"| {k['id']} {k['name']} | {k['value'] if isinstance(k['value'], str) else fmt(k['value'])} | {k['target']} | {k['unit']} | {k['status']} |")
        open(os.path.join(outdir, 'README.md'), 'w').write('\n'.join(R) + '\n')
        print(f'wrote {outdir}: twins {n_t}, flows {n_f}, stocks {n_s}, exchanges {n_e}')


def dispatch(pv_mwh, wind_mwh, load_mwh, batt_mwh, batt_mw, rte=0.88, hub_loss=0.025, seed=7, cool_share=0.2):
    """Hourly dispatch on SYNTHETIC profiles (not measured weather) scaled to the annual totals.
    Returns annual MWh: import, export, charge, discharge, battery loss, hub loss, plus diagnostics."""
    import numpy as np
    rng = np.random.default_rng(seed)
    h = np.arange(8760); hod = h % 24; doy = h // 24
    season = 1 + 0.18 * np.cos(2 * np.pi * (doy - 172) / 365)            # longer, brighter summer days
    cloud_d = np.clip(rng.beta(4, 1.6, 365) * (1 - 0.15 * np.cos(2 * np.pi * (np.arange(365) - 200) / 365)), 0.08, 1)
    pv = np.clip(np.sin(np.pi * (hod - 6) / 12), 0, None) ** 1.2 * season * cloud_d[doy]
    pv *= pv_mwh / pv.sum()
    z = np.zeros(8760); e = rng.normal(0, 1, 8760)
    for i in range(1, 8760): z[i] = 0.985 * z[i - 1] + math.sqrt(1 - 0.985 ** 2) * e[i]
    from math import erf
    u = np.array([0.5 * (1 + erf(v / math.sqrt(2))) for v in z])
    ws = 8.1 * (-np.log(1 - np.clip(u, 1e-6, 1 - 1e-6))) ** (1 / 2.0) * (1 + 0.15 * np.cos(2 * np.pi * (doy - 15) / 365))
    pw = np.clip((ws ** 3 - 3 ** 3) / (11.5 ** 3 - 3 ** 3), 0, 1); pw[ws > 25] = 0
    wind = pw * wind_mwh / pw.sum() if wind_mwh > 0 else np.zeros(8760)
    base = 0.75 + 0.25 * np.sin(np.pi * (hod - 5) / 14).clip(0) + 0.2 * np.exp(-((hod - 19.5) / 2.2) ** 2)
    cool = (0.55 + 0.45 * np.cos(2 * np.pi * (doy - 200) / 365)) * (0.6 + 0.4 * np.exp(-((hod - 15) / 4.5) ** 2))
    load = (1 - cool_share) * base / base.sum() + cool_share * cool / cool.sum(); load *= load_mwh
    eff = math.sqrt(rte); soc = batt_mwh / 2; soc0 = soc
    imp = exp = chg = dis = 0.0; peak_imp = peak_exp = 0.0; unmet_h = 0
    for i in range(8760):
        net = (pv[i] + wind[i]) * (1 - hub_loss) - load[i]
        if net >= 0:
            c = min(net, batt_mw, (batt_mwh - soc) / eff); soc += c * eff; chg += c
            exp += net - c; peak_exp = max(peak_exp, net - c)
        else:
            d = min(-net, batt_mw, soc * eff); soc -= d / eff; dis += d
            m = (-net - d) / (1 - hub_loss); imp += m; peak_imp = max(peak_imp, m); unmet_h += m > 1e-9
    # return battery to its opening state of charge so the annual stock change is zero
    if soc < soc0: extra = (soc0 - soc) / eff; chg += extra; exp -= extra
    else: extra = (soc - soc0) * eff; dis += extra; exp += extra
    gen = pv.sum() + wind.sum()
    return dict(imp=imp, exp=exp, chg=chg, dis=dis, batt_loss=chg - dis, hub_loss=hub_loss * (gen + imp),
                peak_imp=peak_imp, peak_exp=peak_exp, import_hours=int(unmet_h), peak_load=float(load.max()),
                self_cons_share=1 - imp * (1 - hub_loss) / load_mwh)
