#!/usr/bin/env python3
"""Garden lake shoreline - habitat system.

Environmental metabolism model: design generation, 10-year stock/flow simulation,
balance validation and export (results.json, graph.json, ledger.json, validation.json).

Run:  python3 calculations.py
Only the Python standard library is used.
"""
import json, math, copy, itertools, os

HERE = os.path.dirname(os.path.abspath(__file__))
YEARS = list(range(2027, 2037))          # accounting period, 10 calendar years
NY = len(YEARS)
PHASES = 3                               # one third of every shoreline type built at the end of years 1, 2, 3

# ----------------------------------------------------------------------------------------------
# 1. Inputs.  "given" = stated in the brief.  Everything else is a labelled assumption (A-xx)
#    or a design decision (D-xx); see ledger.json for rationale and for what must be surveyed.
# ----------------------------------------------------------------------------------------------
P = dict(
    # ---- given
    lake_area_ha=24.0, shoreline_m=9200.0,
    bank_height_m=1.6,            # A-01 brief says "over 1.5 m"; 1.6 m used
    # ---- site assumptions
    mean_depth_m=1.8,             # A-02
    toe_depth_m=0.5,              # A-03 water depth at foot of the existing bank
    bed_slope=0.10,               # A-03 existing bed falls 1 m in 10 m lakeward of the toe
    recession_m_yr=0.06,          # A-04 lateral bank recession, "severe" class
    bulk_density_t_m3=1.4,        # A-05 dry bulk density of bank soil and placed fill
    deposit_density_t_m3=1.2,     # A-05 dry bulk density of new lake-bed deposit
    fine_fraction=0.5,            # A-06 silt+clay share of eroded bank soil
    p_topsoil_kg_t=0.6,           # A-07 total P, top 0.3 m of fertilised turf soil
    p_subsoil_kg_t=0.3,           # A-07 total P, subsoil
    topsoil_depth_m=0.3,          # A-07
    p_on_fines=0.8,               # A-06 share of eroded P carried by the fine fraction
    precip_m=0.90,                # A-08 annual precipitation
    lake_evap_m=0.70,             # A-08 annual open-water evaporation
    catchment_ha=120.0,           # A-09 garden land draining to the lakes, outside the corridor
    riparian_strip_m=30.0,        # A-09 depth of land that drains to the bank as sheet flow
    runoff_coeff=0.25,            # A-09
    emc_tp_mg_l=0.30,             # A-10 event-mean total P in garden runoff
    emc_tss_mg_l=80.0,            # A-10 event-mean suspended solids in garden runoff
    atm_p_kg_ha_yr=0.3,           # A-11 atmospheric P deposition on open water
    v_p_m_yr=10.0,                # A-12 apparent P settling velocity (Vollenweider)
    v_s_m_yr=65.0,                # A-13 net settling velocity of fine sediment (trap efficiency ~0.98)
    k_wetland_m_yr=12.0,          # A-14 areal first-order P removal in emergent marsh (k-C model)
    land_water_mm=dict(           # A-15 annual partition of rain falling on corridor land
        turf=dict(et=600, ro=160, seep=140),
        native=dict(et=680, ro=40, seep=180),
        stone=dict(et=300, ro=500, seep=100)),
    # ---- design decisions
    frac_A=0.65, frac_B=0.25, frac_C=0.10,   # D-01 shoreline typology by length
    slope_A=4.0,                  # D-02 Type A regraded slope, horizontal : vertical
    slope_BC=2.0,                 # D-03 overall slope of soil lifts (B) and stone ledges (C)
    buffer_A_m=10.0,              # D-04 upland native buffer width, Type A
    buffer_B_m=3.0,               # D-04 native strip at top of Type B banks
    shelf_edge_depth_m=0.3,       # D-05 emergent shelf falls from 0 to 0.3 m water depth
    shelf_outer_slope=3.0,        # D-05 lakeward face of the shelf fill
    sav_width_m=5.0,              # D-06 submerged planting band lakeward of the shelf edge
    pocket_area_ha=1.0,           # D-07 total area of outfall wetland pockets
    pocket_fill_m=1.0,            # D-07 mean fill thickness under the pockets (shelf widened into 1.0-1.6 m of water)
    pocket_treated_frac=0.8,      # A-16 share of annual drain volume passing through the pockets
    topsoil_respread_m=0.15,      # D-08 topsoil returned to the regraded slope
    lift_soil_m3_m=1.2,           # D-09 soil wrapped into coir lifts, Type B (half topsoil, half subsoil)
    backfill_C_m3_m=0.3,          # D-09 subsoil backfill behind stone ledges, Type C
    stone_toe_t_m=0.9,            # D-10 Type B stone toe (0.5 m3/m at 1.8 t/m3)
    stone_ledge_t_m=3.0,          # D-10 Type C stone ledges
    reef_spacing_m=200.0, reef_t=10.2,   # D-11 gravel-cobble spawning beds (20 m2 x 0.3 m x 1.7 t/m3)
    log_spacing_m=50.0, log_cluster_t=0.75,  # D-11 anchored log clusters (3 logs x 0.25 t dry matter)
    fill_loss=0.005,              # A-17 share of in-water fill lost as turbidity behind silt curtains
    resid=dict(A=0.05, B=0.05, C=0.02),  # A-18 established erosion as share of baseline, per metre
    estab=dict(A={1: 0.30, 2: 0.15}, B={1: 0.30, 2: 0.15}, C={1: 0.05}),  # A-18 establishment years
    trap_tss=dict(A=0.75, B=0.50), trap_tp=dict(A=0.50, B=0.30),          # A-19 sheet-flow removal
    buffer_infil=dict(A=0.30, B=0.15),   # A-19 share of run-on that infiltrates
    trap_age={1: 0.5, 2: 0.8},    # A-19 share of full removal reached in years 1 and 2
    cover_age={1: 0.30, 2: 0.60}, cover_full=0.85,   # A-20 emergent cover by age
    pocket_tss_removal=0.70,      # A-14
    biomass_t_ha=dict(turf=6.0, buffer=16.0, slope=14.0, shelf=20.0, pocket=20.0, sav=1.5, bankB=14.0),  # A-21
    biomass_years=5,              # A-21 years to reach the standing biomass above
    mow_ag_t_ha=5.0, mow_share=1/3, mow_from_age=3,  # D-12 rotational mow-and-remove of the buffer
    plants_m2=dict(buffer=0.25, slope=1.0, shelf=2.5, pocket=2.5, sav=0.15, bankB=2.0),  # D-13
    shrubs_ha=400.0, trees_ha=40.0, live_stakes_m=3.0,   # D-13
    mortality=0.20, replacement=0.10,    # A-22
    seed_kg_ha=12.0,              # D-13 pure live seed on buffer, slope and Type B
    coir_log_kg_m=12.0, coir_blanket_kg_m2=0.7, coir_lift_kg_m=6.0, coir_life_yr=5,  # D-14 / A-23
    pocket_count=20,              # A-16 number of storm outfalls (unknown; survey)
    design_wind_m_s=20.0, fetch_m=500.0, coir_wave_limit_m=0.30,  # A-24
)

def area_under_topsoil(m, H, ts):
    """Topsoil (top `ts` m) inside the triangular cut prism of a bank laid back at m:1, m3 per m."""
    return ts * (H - ts) * m + 0.5 * ts * ts * m

def shelf_fill(W, p):
    """In-water fill per metre for a shelf of width W (m3/m) and width of its lakeward face (m)."""
    d0, sb, de, mo = p['toe_depth_m'], p['bed_slope'], p['shelf_edge_depth_m'], p['shelf_outer_slope']
    body = d0 * W + sb * W * W / 2 - de * W / 2
    gap = d0 + sb * W - de
    t = gap / (1 / mo - sb) if gap > 0 else 0.0
    return body + 0.5 * gap * t, t

def geometry(p):
    """Cross-sections, earthwork balance and areas.  Shelf width is solved so that all excavated
    subsoil is reused as in-water fill (no subsoil leaves the corridor); it is then rounded down
    to 0.1 m and the small remainder goes to the garden soil reuse area."""
    H, ts, L = p['bank_height_m'], p['topsoil_depth_m'], p['shoreline_m']
    LA, LB, LC = (L * p['frac_' + k] for k in 'ABC')
    g = dict(LA=LA, LB=LB, LC=LC)
    # Type A
    mA = p['slope_A']; wA = mA * H
    prismA = 0.5 * H * wA
    topA = area_under_topsoil(mA, H, ts)
    surfA = math.hypot(wA, H)
    respread = p['topsoil_respread_m'] * surfA
    g.update(wA=wA, prismA=prismA, excavA=prismA + respread, topA=topA, respreadA=respread,
             subA=prismA - topA + respread, topA_surplus=topA - respread)
    # Type B and C
    mB = p['slope_BC']; wB = mB * H
    prismB = 0.5 * H * wB; topB = area_under_topsoil(mB, H, ts)
    lift = p['lift_soil_m3_m']
    g.update(wB=wB, prismB=prismB, excavB=prismB + lift, liftB=lift,
             subB=prismB - topB + lift - lift / 2, topB_surplus=topB - lift / 2)
    bf = p['backfill_C_m3_m']
    g.update(wC=wB, prismC=prismB, excavC=prismB + bf, backfillC=bf,
             subC=prismB - topB, topC_surplus=topB)
    sub_total = LA * g['subA'] + LB * g['subB'] + LC * g['subC']
    pocket_fill = p['pocket_area_ha'] * 1e4 * p['pocket_fill_m']
    target = (sub_total - pocket_fill) / LA
    lo, hi = 0.0, 30.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if shelf_fill(mid, p)[0] < target: lo = mid
        else: hi = mid
    W = math.floor(lo * 10) / 10
    f, t = shelf_fill(W, p)
    g.update(W=W, W_exact=lo, shelf_fill_m3_m=f, shelf_face_m=t, sub_total=sub_total,
             pocket_fill=pocket_fill, shelf_fill_total=f * LA,
             sub_surplus=sub_total - pocket_fill - f * LA,
             top_surplus=LA * g['topA_surplus'] + LB * g['topB_surplus'] + LC * g['topC_surplus'],
             excav_total=LA * g['excavA'] + LB * g['excavB'] + LC * g['excavC'])
    # areas, ha
    g['area'] = dict(
        buffer=LA * p['buffer_A_m'] / 1e4, slope=LA * wA / 1e4, shelf=LA * W / 1e4,
        sav=LA * p['sav_width_m'] / 1e4, pocket=p['pocket_area_ha'],
        bankB=LB * (wB + p['buffer_B_m']) / 1e4, edgeC=LC * wB / 1e4)
    return g

# ----------------------------------------------------------------------------------------------
# 2. Stock and flow book-keeping
# ----------------------------------------------------------------------------------------------
UNITS = {  # system: (flow unit, stock unit)
    'habitat': ('ha/year', 'ha'), 'soil': ('t/year', 't'), 'phosphorus': ('kg/year', 'kg'),
    'water': ('m3/year', 'm3'), 'biomass': ('t DM/year', 't DM'), 'plants': ('plants/year', 'plants'),
    'seed': ('kg seed/year', 'kg seed'), 'stone': ('t stone/year', 't stone'),
    'coir': ('t coir/year', 't coir')}

class Book:
    def __init__(self):
        self.flows, self.stocks, self.exch = {}, {}, {}
    def flow(self, fid, src, dst, system, name, disp, series, basis):
        assert fid not in self.flows and len(series) == NY and len(disp) <= 30, fid
        assert all(v >= -1e-9 for v in series), (fid, series)
        self.flows[fid] = dict(id=fid, source=src, target=dst, system=system, quantityName=name,
                               displayName=disp, series=[max(0.0, float(v)) for v in series], basis=basis)
    def stock(self, sid, twin, system, name, disp, opening, closing, basis, series=None):
        assert sid not in self.stocks and len(disp) <= 30, sid
        self.stocks[sid] = dict(id=sid, twin=twin, system=system, quantityName=name, displayName=disp,
                                opening=float(opening), closing=float(closing), basis=basis,
                                series=series)
    def exchange(self, xid, twin, direction, system, name, disp, series, basis):
        assert xid not in self.exch and len(disp) <= 30, xid
        assert all(v >= -1e-9 for v in series), (xid, series)
        self.exch[xid] = dict(id=xid, twin=twin, direction=direction, system=system, quantityName=name,
                              displayName=disp, series=[max(0.0, float(v)) for v in series], basis=basis)

Z = lambda: [0.0] * NY
def add(*ss): return [sum(v) for v in zip(*ss)]
def scale(s, k): return [v * k for v in s]

def simulate(p, project=True, book=None):
    """Year-by-year simulation.  Returns KPIs and series; fills `book` with every stock and flow."""
    g = geometry(p)
    rho = p['bulk_density_t_m3']; H = p['bank_height_m']
    A_lake = p['lake_area_ha'] * 1e4
    e0 = p['recession_m_yr'] * H * rho                       # t per m of bank per year
    ts = p['topsoil_depth_m']
    p_profile = (ts * p['p_topsoil_kg_t'] + (H - ts) * p['p_subsoil_kg_t']) / H   # kg P per t eroded
    p_lift = (p['p_topsoil_kg_t'] + p['p_subsoil_kg_t']) / 2
    Lt = dict(A=g['LA'], B=g['LB'], C=g['LC'])
    built = lambda y: (min(PHASES, y) / PHASES) if project else 0.0      # built by END of year index y (1-based)
    build = [(built(y) - built(y - 1)) for y in range(1, NY + 1)]       # share built at end of each year
    def by_age(y, fn):
        """sum over phases already built before year y of fn(age) / PHASES"""
        if not project: return 0.0
        return sum(fn(y - ph) for ph in range(1, PHASES + 1) if ph < y) / PHASES
    untreated = [1 - built(y - 1) for y in range(1, NY + 1)]

    # ---------------- soil (t dry mass) ----------------
    ero_turf = [e0 * p['shoreline_m'] * u for u in untreated]
    def resid_fn(k): return lambda age: p['estab'][k].get(age, p['resid'][k])
    ero = {k: [e0 * Lt[k] * by_age(y, resid_fn(k)) for y in range(1, NY + 1)] for k in 'ABC'}
    fill_shelf = [g['shelf_fill_total'] * rho * b for b in build]
    fill_pock = [g['pocket_fill'] * rho * b for b in build]
    topsoil_slope = [g['LA'] * g['respreadA'] * rho * b for b in build]
    lift_B = [g['LB'] * g['liftB'] * rho * b for b in build]
    backfill_C = [g['LC'] * g['backfillC'] * rho * b for b in build]
    reuse_top = [g['top_surplus'] * rho * b for b in build]
    reuse_sub = [g['sub_surplus'] * rho * b for b in build]
    loss_shelf = scale(fill_shelf, p['fill_loss']); loss_pock = scale(fill_pock, p['fill_loss'])

    # ---------------- water (m3) ----------------
    area = g['area']
    a_now = {k: [area[k] * built(y - 1) for y in range(1, NY + 1)] for k in area}     # ha during year y
    retreat_ha = [p['recession_m_yr'] * p['shoreline_m'] * u / 1e4 for u in untreated]
    turf_convert_total = area['buffer'] + area['slope'] + area['bankB'] + area['edgeC']
    turf_open = turf_convert_total + (sum(retreat_ha) if project else 0.0)
    turf_area = []
    a = turf_open
    for y in range(NY):
        turf_area.append(a)
        a -= retreat_ha[y] + (turf_convert_total * build[y])
    turf_close = a
    strip_ha = p['riparian_strip_m'] * p['shoreline_m'] / 1e4
    ro_m3_ha = p['precip_m'] * p['runoff_coeff'] * 1e4
    sheet_total = strip_ha * ro_m3_ha
    drains_total = (p['catchment_ha'] - strip_ha) * ro_m3_ha
    sheet = {k: [sheet_total * p['frac_' + k] * built(y - 1) for y in range(1, NY + 1)] for k in 'ABC'}
    sheet_turf = [sheet_total * u for u in untreated]
    pk_share = [p['pocket_treated_frac'] * built(y - 1) for y in range(1, NY + 1)]
    drains_pock = [drains_total * s for s in pk_share]
    drains_lake = [drains_total * (1 - s) for s in pk_share]
    lw = p['land_water_mm']
    def land_w(areas, kind):
        return {q: [ha * 1e4 * lw[kind][q] / 1000 for ha in areas] for q in ('et', 'ro', 'seep')}
    W_turf = land_w(turf_area, 'turf'); W_buf = land_w(a_now['buffer'], 'native')
    W_slope = land_w(a_now['slope'], 'native'); W_B = land_w(a_now['bankB'], 'native')
    W_C = land_w(a_now['edgeC'], 'stone')
    rain = lambda areas: [ha * 1e4 * p['precip_m'] for ha in areas]
    infA = [v * p['buffer_infil']['A'] for v in sheet['A']]; surfA = [v - i for v, i in zip(sheet['A'], infA)]
    infB = [v * p['buffer_infil']['B'] for v in sheet['B']]; surfB = [v - i for v, i in zip(sheet['B'], infB)]
    lake_rain = [A_lake * p['precip_m']] * NY; lake_evap = [A_lake * p['lake_evap_m']] * NY
    land_to_lake = add(sheet_turf, W_turf['ro'], W_turf['seep'], infA, W_buf['seep'], surfA, W_buf['ro'],
                       W_slope['ro'], W_slope['seep'], sheet['B'], W_B['ro'], W_B['seep'],
                       sheet['C'], W_C['ro'], W_C['seep'])
    q_in = add(lake_rain, drains_lake, drains_pock, land_to_lake)

    # ---------------- loads carried by runoff ----------------
    tss, tp = p['emc_tss_mg_l'] / 1e6, p['emc_tp_mg_l'] / 1e3      # t per m3, kg per m3
    trapf = lambda age: p['trap_age'].get(age, 1.0)
    eff = lambda y: by_age(y, trapf) / built(y - 1) if project and built(y - 1) > 0 else 0.0
    S, Pp = {}, {}
    for k in 'AB':
        S[k] = dict(inn=scale(sheet[k], tss)); Pp[k] = dict(inn=scale(sheet[k], tp))
        S[k]['trap'] = [v * p['trap_tss'][k] * eff(y + 1) for y, v in enumerate(S[k]['inn'])]
        Pp[k]['trap'] = [v * p['trap_tp'][k] * eff(y + 1) for y, v in enumerate(Pp[k]['inn'])]
        S[k]['out'] = [a - b for a, b in zip(S[k]['inn'], S[k]['trap'])]
        Pp[k]['out'] = [a - b for a, b in zip(Pp[k]['inn'], Pp[k]['trap'])]
    S['C'] = scale(sheet['C'], tss); Pp['C'] = scale(sheet['C'], tp)
    S['turf'] = scale(sheet_turf, tss); Pp['turf'] = scale(sheet_turf, tp)
    coverf = lambda age: p['cover_age'].get(age, p['cover_full'])
    cover = [by_age(y, coverf) for y in range(1, NY + 1)]            # established share of final area
    pk_in_s = scale(drains_pock, tss); pk_in_p = scale(drains_pock, tp)
    pk_trap_s, pk_trap_p, pk_q = [], [], []
    for y in range(NY):
        veg = area['pocket'] * 1e4 * cover[y]
        if drains_pock[y] > 0 and veg > 0:
            q = drains_pock[y] / (area['pocket'] * 1e4 * built(y))
            rem = 1 - math.exp(-p['k_wetland_m_yr'] * veg / drains_pock[y])
            pk_q.append(q)
        else:
            rem = 0.0; pk_q.append(0.0)
        pk_trap_p.append(pk_in_p[y] * rem)
        pk_trap_s.append(pk_in_s[y] * p['pocket_tss_removal'] * eff(y + 1))
    dr_s = scale(drains_lake, tss); dr_p = scale(drains_lake, tp)
    atm_p = [p['atm_p_kg_ha_yr'] * p['lake_area_ha']] * NY

    # ---------------- erosion and construction P ----------------
    ero_turf_p = scale(ero_turf, p_profile)
    ero_p = dict(A=scale(ero['A'], p['p_topsoil_kg_t']), B=scale(ero['B'], p_lift),
                 C=scale(ero['C'], p['p_subsoil_kg_t']))
    loss_shelf_p = scale(loss_shelf, p['p_subsoil_kg_t']); loss_pock_p = scale(loss_pock, p['p_subsoil_kg_t'])

    # ---------------- lake: suspended sediment, water-column P, volume ----------------
    ero_all = add(ero_turf, ero['A'], ero['B'], ero['C'])
    ero_all_p = add(ero_turf_p, ero_p['A'], ero_p['B'], ero_p['C'])
    runoff_s = add(S['turf'], S['A']['out'], S['B']['out'], S['C'], dr_s, [a - b for a, b in zip(pk_in_s, pk_trap_s)])
    runoff_p = add(Pp['turf'], Pp['A']['out'], Pp['B']['out'], Pp['C'], dr_p, [a - b for a, b in zip(pk_in_p, pk_trap_p)])
    load_fine = add(scale(ero_all, p['fine_fraction']), runoff_s, loss_shelf, loss_pock)
    load_coarse = scale(ero_all, 1 - p['fine_fraction'])
    load_p_wc = add(scale(ero_all_p, p['p_on_fines']), runoff_p, loss_shelf_p, loss_pock_p, atm_p)
    load_p_bed = scale(ero_all_p, 1 - p['p_on_fines'])
    ext_tp = add(ero_all_p, runoff_p, loss_shelf_p, loss_pock_p, atm_p)      # total external P load to lake
    ext_ss = add(ero_all, runoff_s, loss_shelf, loss_pock)                    # total external sediment load

    V0 = A_lake * p['mean_depth_m']
    # pre-project steady state (all banks untreated, no works)
    base_q = (A_lake * p['precip_m'] + drains_total + sheet_total + turf_open * 1e4 * (lw['turf']['ro'] + lw['turf']['seep']) / 1000
              - A_lake * p['lake_evap_m'])
    b_ero = e0 * p['shoreline_m']
    b_fine = b_ero * p['fine_fraction'] + (sheet_total + drains_total) * tss
    b_pwc = b_ero * p_profile * p['p_on_fines'] + (sheet_total + drains_total) * tp + atm_p[0]
    Ms = b_fine / ((base_q + p['v_s_m_yr'] * A_lake) / V0)
    Mp = b_pwc / ((base_q + p['v_p_m_yr'] * A_lake) / V0)
    base = dict(q_out=base_q, erosion_t=b_ero, ext_ss_t=b_ero + (sheet_total + drains_total) * tss,
                ext_tp_kg=b_ero * p_profile + (sheet_total + drains_total) * tp + atm_p[0],
                tss_mg_l=Ms / V0 * 1e6, tp_ug_l=Mp / V0 * 1e6, Ms0=Ms, Mp0=Mp, V0=V0,
                residence_yr=V0 / base_q)
    Ms_open, Mp_open = Ms, Mp
    stone_vol = [(g['LB'] * p['stone_toe_t_m'] + g['LA'] / p['reef_spacing_m'] * p['reef_t']) / 1.8 * b for b in build]
    V = V0
    out = dict(V=[], q_out=[], ss_out=[], ss_settle=[], p_out=[], p_settle=[], p_shelf=[], tp=[], tss=[], Ms=[], Mp=[], dep_vol=[])
    for y in range(NY):
        fill_vol = (fill_shelf[y] + fill_pock[y] - loss_shelf[y] - loss_pock[y]) / rho + stone_vol[y]
        a_veg = area['shelf'] * 1e4 * cover[y]
        dep = 0.0
        for _ in range(8):                      # fixed point: deposition displaces water through the outlet
            q = q_in[y] - lake_evap[y] + fill_vol + dep
            ks = (q + p['v_s_m_yr'] * A_lake) / V
            kp_parts = (q, p['v_p_m_yr'] * (A_lake - a_veg), p['k_wetland_m_yr'] * a_veg)
            kp = sum(kp_parts) / V
            def integ(M0, L, k):
                Meq = L / k
                return Meq + (M0 - Meq) * math.exp(-k), Meq + (M0 - Meq) * (1 - math.exp(-k)) / k
            Ms1, iMs = integ(Ms, load_fine[y], ks)
            Mp1, iMp = integ(Mp, load_p_wc[y], kp)
            settle = p['v_s_m_yr'] * A_lake / V * iMs
            dep = (settle + load_coarse[y]) / p['deposit_density_t_m3']
        out['q_out'].append(q); out['ss_out'].append(q / V * iMs); out['ss_settle'].append(settle)
        out['p_out'].append(kp_parts[0] / V * iMp); out['p_settle'].append(kp_parts[1] / V * iMp)
        out['p_shelf'].append(kp_parts[2] / V * iMp)
        out['tp'].append(iMp / V * 1e6); out['tss'].append(iMs / V * 1e6); out['dep_vol'].append(dep)
        Ms, Mp = Ms1, Mp1
        V = V - fill_vol - dep
        out['V'].append(V); out['Ms'].append(Ms); out['Mp'].append(Mp)

    kpi = dict(
        erosion_t=ero_all, ext_ss_t=ext_ss, ext_tp_kg=ext_tp, tp_ug_l=out['tp'], tss_mg_l=out['tss'],
        erosion_red=1 - ero_all[-1] / base['erosion_t'], ss_red=1 - ext_ss[-1] / base['ext_ss_t'],
        tp_red=1 - ext_tp[-1] / base['ext_tp_kg'], tp_final=out['tp'][-1], tss_final=out['tss'][-1],
        native_ha=sum(area[k] for k in ('buffer', 'slope', 'shelf', 'sav', 'pocket', 'bankB')),
        littoral_frac=(area['shelf'] + area['sav'] + area['pocket']) / p['lake_area_ha'],
        vol_loss=1 - out['V'][-1] / V0, land_take_ha=turf_convert_total,
        native_edge_frac=p['frac_A'] + p['frac_B'], shelf_w=g['W'],
        tp_load_parts_final=dict(bank_erosion=ero_all_p[-1], sheet_flow=Pp['turf'][-1] + Pp['A']['out'][-1] + Pp['B']['out'][-1] + Pp['C'][-1],
                                 storm_drains=dr_p[-1] + pk_in_p[-1] - pk_trap_p[-1], atmosphere=atm_p[-1]),
        tp_load_parts_base=dict(bank_erosion=b_ero * p_profile, sheet_flow=sheet_total * tp, storm_drains=drains_total * tp, atmosphere=atm_p[0]),
        pocket_q_m_yr=pk_q[-1], cover=cover)
    res = dict(geometry=g, baseline=base, kpi=kpi, lake=out)
    if book is None:
        return res

    # ==========================================================================================
    # 3. Record every stock and flow
    # ==========================================================================================
    B = book
    cum = lambda s: list(itertools.accumulate(s))
    conv = lambda k: [area[k] * b for b in build]
    # ---- habitat (ha): land-cover and lake-bed conversion
    B.flow('F-hab-turf-buffer', 'turf', 'buffer', 'habitat', 'Turf converted to native upland buffer', 'Turf to native buffer', conv('buffer'), 'D-04 width x Type A length, one third per phase')
    B.flow('F-hab-turf-slope', 'turf', 'slope', 'habitat', 'Turf bank regraded to native wet-meadow slope', 'Turf to wet-meadow slope', conv('slope'), 'D-02 slope footprint x Type A length')
    B.flow('F-hab-turf-bankB', 'turf', 'bankB', 'habitat', 'Turf bank rebuilt as vegetated soil-lift bank with native strip', 'Turf to soil-lift bank', conv('bankB'), 'D-03, D-04')
    B.flow('F-hab-turf-edgeC', 'turf', 'edgeC', 'habitat', 'Turf bank rebuilt as stone-ledge access edge', 'Turf to stone edge', conv('edgeC'), 'D-03')
    B.flow('F-hab-turf-lake', 'turf', 'lake', 'habitat', 'Turf land lost to open water by bank recession before treatment', 'Bank retreat to water', retreat_ha, 'A-04 recession x untreated length')
    B.flow('F-hab-lake-shelf', 'lake', 'shelf', 'habitat', 'Bare littoral bed converted to emergent marsh shelf', 'Bed to emergent shelf', conv('shelf'), 'solved shelf width x Type A length')
    B.flow('F-hab-lake-sav', 'lake', 'sav', 'habitat', 'Bare littoral bed converted to submerged aquatic bed', 'Bed to aquatic bed', conv('sav'), 'D-06')
    B.flow('F-hab-lake-pocket', 'lake', 'pocket', 'habitat', 'Open water at outfalls converted to wetland pockets', 'Water to wetland pocket', conv('pocket'), 'D-07')
    B.stock('S-hab-turf', 'turf', 'habitat', 'Mown turf-grass bank strip (non-native)', 'Turf bank strip', turf_open, turf_close, 'corridor land to be converted plus land lost to recession', None)
    lake_close = p['lake_area_ha'] - area['shelf'] - area['sav'] - area['pocket'] + sum(retreat_ha)
    B.stock('S-hab-lake', 'lake', 'habitat', 'Unvegetated open water and bare lake bed', 'Unvegetated open water', p['lake_area_ha'], lake_close, 'given 24 ha; assumed unvegetated at opening (poor aquatic habitat)')
    names = dict(buffer=('Native upland buffer (prairie-savanna-shrub mosaic)', 'Native upland buffer'),
                 slope=('Native wet-meadow and sedge bank slope', 'Wet-meadow slope'),
                 shelf=('Emergent marsh shelf', 'Emergent marsh'), sav=('Submerged and floating-leaved aquatic bed', 'Aquatic bed'),
                 pocket=('Emergent wetland pockets at storm outfalls', 'Outfall wetland'),
                 bankB=('Vegetated soil-lift bank and native strip', 'Vegetated lift bank'),
                 edgeC=('Stone-ledge public access edge (built, not counted as native habitat)', 'Stone access edge'))
    for k in area:
        B.stock('S-hab-' + k, k, 'habitat', names[k][0], names[k][1], 0.0, area[k], 'built area; counted from the end of the construction year')

    # ---- soil (t dry mass)
    B.flow('F-soil-turf-lake-erosion', 'turf', 'lake', 'soil', 'Bank soil eroded from untreated turf banks into the lake', 'Bank erosion', ero_turf, 'A-04, A-05: recession x height x density x untreated length')
    B.flow('F-soil-turf-shelf-fill', 'turf', 'shelf', 'soil', 'Excavated subsoil placed as emergent shelf fill', 'Subsoil to shelf fill', fill_shelf, 'cut-fill balance, section geometry')
    B.flow('F-soil-turf-pocket-fill', 'turf', 'pocket', 'soil', 'Excavated subsoil placed as outfall wetland pocket fill', 'Subsoil to pocket fill', fill_pock, 'D-07')
    B.flow('F-soil-turf-slope-topsoil', 'turf', 'slope', 'soil', 'Stripped topsoil respread on the regraded slope', 'Topsoil to slope', topsoil_slope, 'D-08')
    B.flow('F-soil-turf-bankB-lifts', 'turf', 'bankB', 'soil', 'Excavated soil wrapped into coir soil lifts', 'Soil to lifts', lift_B, 'D-09')
    B.flow('F-soil-turf-edgeC-backfill', 'turf', 'edgeC', 'soil', 'Excavated subsoil used as backfill behind stone ledges', 'Backfill to stone edge', backfill_C, 'D-09')
    B.flow('F-soil-turf-reuse-topsoil', 'turf', 'reuse', 'soil', 'Surplus topsoil hauled to garden soil reuse area', 'Surplus topsoil', reuse_top, 'topsoil is kept out of the water (P control)')
    B.flow('F-soil-turf-reuse-subsoil', 'turf', 'reuse', 'soil', 'Subsoil remainder after rounding the shelf width', 'Surplus subsoil', reuse_sub, 'cut-fill balance remainder')
    B.flow('F-soil-shelf-lake-loss', 'shelf', 'lake', 'soil', 'Shelf fill lost to the lake as turbidity during placement', 'Shelf fill loss', loss_shelf, 'A-17')
    B.flow('F-soil-pocket-lake-loss', 'pocket', 'lake', 'soil', 'Pocket fill lost to the lake as turbidity during placement', 'Pocket fill loss', loss_pock, 'A-17')
    B.flow('F-soil-slope-lake-erosion', 'slope', 'lake', 'soil', 'Residual erosion from regraded Type A slopes', 'Residual erosion A', ero['A'], 'A-18')
    B.flow('F-soil-bankB-lake-erosion', 'bankB', 'lake', 'soil', 'Residual erosion from Type B soil-lift banks', 'Residual erosion B', ero['B'], 'A-18')
    B.flow('F-soil-edgeC-lake-erosion', 'edgeC', 'lake', 'soil', 'Residual erosion from Type C stone edges', 'Residual erosion C', ero['C'], 'A-18')
    B.flow('F-soil-catch-turf-tss', 'catch', 'turf', 'soil', 'Suspended solids in sheet flow reaching untreated turf banks', 'Sheet-flow solids in', S['turf'], 'A-09, A-10')
    B.flow('F-soil-turf-lake-tss', 'turf', 'lake', 'soil', 'Sheet-flow suspended solids passed over turf banks to the lake', 'Sheet-flow solids out', S['turf'], 'no trapping credited to mown turf')
    B.flow('F-soil-catch-buffer-tss', 'catch', 'buffer', 'soil', 'Suspended solids in sheet flow reaching the native buffer', 'Sheet-flow solids in', S['A']['inn'], 'A-09, A-10')
    B.flow('F-soil-buffer-slope-tss', 'buffer', 'slope', 'soil', 'Suspended solids not trapped by the buffer', 'Untrapped solids', S['A']['out'], 'A-19')
    B.flow('F-soil-slope-lake-tss', 'slope', 'lake', 'soil', 'Sheet-flow suspended solids passed over the slope to the lake', 'Sheet-flow solids out', S['A']['out'], 'no trapping credited to the slope')
    B.flow('F-soil-catch-bankB-tss', 'catch', 'bankB', 'soil', 'Suspended solids in sheet flow reaching Type B banks', 'Sheet-flow solids in', S['B']['inn'], 'A-09, A-10')
    B.flow('F-soil-bankB-lake-tss', 'bankB', 'lake', 'soil', 'Suspended solids not trapped by the Type B native strip', 'Untrapped solids', S['B']['out'], 'A-19')
    B.flow('F-soil-catch-edgeC-tss', 'catch', 'edgeC', 'soil', 'Suspended solids in sheet flow reaching Type C edges', 'Sheet-flow solids in', S['C'], 'A-09, A-10')
    B.flow('F-soil-edgeC-lake-tss', 'edgeC', 'lake', 'soil', 'Sheet-flow suspended solids passed over stone edges to the lake', 'Sheet-flow solids out', S['C'], 'no trapping')
    B.flow('F-soil-catch-pocket-tss', 'catch', 'pocket', 'soil', 'Suspended solids in storm-drain flow entering wetland pockets', 'Drain solids in', pk_in_s, 'A-10, A-16')
    B.flow('F-soil-pocket-lake-tss', 'pocket', 'lake', 'soil', 'Suspended solids passing the wetland pockets', 'Drain solids passed', [a - b for a, b in zip(pk_in_s, pk_trap_s)], 'A-14')
    B.flow('F-soil-catch-lake-tss', 'catch', 'lake', 'soil', 'Suspended solids in storm-drain flow entering the lake untreated', 'Untreated drain solids', dr_s, 'A-10')
    B.flow('F-soil-lake-down', 'lake', 'down', 'soil', 'Suspended sediment leaving through the lake outlet', 'Outlet sediment', out['ss_out'], 'first-order lake model, A-13')
    exc = dict(A=g['LA'] * g['excavA'], B=g['LB'] * g['excavB'], C=g['LC'] * g['excavC'])
    turf_soil_open = g['excav_total'] * rho + sum(ero_turf)
    B.stock('S-soil-turf-prism', 'turf', 'soil', 'Bank soil in the excavation prism and in the strip eroded before treatment', 'Bank soil to be moved', turf_soil_open, 0.0, 'section geometry x length x density, plus pre-treatment erosion')
    B.stock('S-soil-shelf-fill', 'shelf', 'soil', 'Subsoil fill in place under the emergent shelf', 'Shelf fill in place', 0.0, sum(fill_shelf) - sum(loss_shelf), 'placed less placement loss')
    B.stock('S-soil-pocket', 'pocket', 'soil', 'Pocket fill in place plus sediment trapped from storm drains', 'Pocket fill and sediment', 0.0, sum(fill_pock) - sum(loss_pock) + sum(pk_trap_s), 'placed less loss plus trapped')
    B.stock('S-soil-slope-topsoil', 'slope', 'soil', 'Respread topsoil on the regraded slope', 'Slope topsoil', 0.0, sum(topsoil_slope) - sum(ero['A']), 'respread less residual erosion')
    B.stock('S-soil-buffer-trapped', 'buffer', 'soil', 'Sediment trapped in the native buffer since 2027', 'Trapped sediment', 0.0, sum(S['A']['trap']), 'A-19')
    B.stock('S-soil-bankB', 'bankB', 'soil', 'Soil in coir lifts plus sediment trapped by the native strip', 'Lift soil and sediment', 0.0, sum(lift_B) - sum(ero['B']) + sum(S['B']['trap']), 'D-09, A-18, A-19')
    B.stock('S-soil-edgeC', 'edgeC', 'soil', 'Backfill behind stone ledges', 'Ledge backfill', 0.0, sum(backfill_C) - sum(ero['C']), 'D-09, A-18')
    B.stock('S-soil-lake-suspended', 'lake', 'soil', 'Fine sediment suspended in the lake water', 'Suspended sediment', Ms_open, out['Ms'][-1], 'opening = pre-project steady state; closing from simulation', out['Ms'])
    bed = add(out['ss_settle'], load_coarse)
    B.stock('S-soil-lake-bed', 'lake', 'soil', 'Sediment deposited on the lake bed since 2027-01-01', 'New bed deposit', 0.0, sum(bed), 'legacy bed sediment is unresolved (U-03); only new deposit is counted', cum(bed))

    # ---- phosphorus (kg total P)
    pt, ps = p['p_topsoil_kg_t'], p['p_subsoil_kg_t']
    B.flow('F-p-turf-lake-erosion', 'turf', 'lake', 'phosphorus', 'Phosphorus in bank soil eroded from untreated turf banks', 'Bank erosion P', ero_turf_p, 'A-07 profile-weighted P content')
    B.flow('F-p-turf-shelf-fill', 'turf', 'shelf', 'phosphorus', 'Phosphorus in subsoil placed as shelf fill', 'Shelf fill P', scale(fill_shelf, ps), 'A-07')
    B.flow('F-p-turf-pocket-fill', 'turf', 'pocket', 'phosphorus', 'Phosphorus in subsoil placed as pocket fill', 'Pocket fill P', scale(fill_pock, ps), 'A-07')
    B.flow('F-p-turf-slope-topsoil', 'turf', 'slope', 'phosphorus', 'Phosphorus in topsoil respread on the slope', 'Slope topsoil P', scale(topsoil_slope, pt), 'A-07')
    B.flow('F-p-turf-bankB-lifts', 'turf', 'bankB', 'phosphorus', 'Phosphorus in soil wrapped into coir lifts', 'Lift soil P', scale(lift_B, p_lift), 'A-07')
    B.flow('F-p-turf-edgeC-backfill', 'turf', 'edgeC', 'phosphorus', 'Phosphorus in backfill behind stone ledges', 'Backfill P', scale(backfill_C, ps), 'A-07')
    B.flow('F-p-turf-reuse-topsoil', 'turf', 'reuse', 'phosphorus', 'Phosphorus in surplus topsoil hauled to the reuse area', 'Surplus topsoil P', scale(reuse_top, pt), 'A-07')
    B.flow('F-p-turf-reuse-subsoil', 'turf', 'reuse', 'phosphorus', 'Phosphorus in surplus subsoil hauled to the reuse area', 'Surplus subsoil P', scale(reuse_sub, ps), 'A-07')
    B.flow('F-p-shelf-lake-loss', 'shelf', 'lake', 'phosphorus', 'Phosphorus in shelf fill lost during placement', 'Shelf fill loss P', loss_shelf_p, 'A-17')
    B.flow('F-p-pocket-lake-loss', 'pocket', 'lake', 'phosphorus', 'Phosphorus in pocket fill lost during placement', 'Pocket fill loss P', loss_pock_p, 'A-17')
    B.flow('F-p-slope-lake-erosion', 'slope', 'lake', 'phosphorus', 'Phosphorus in residual erosion from Type A slopes', 'Residual erosion P, A', ero_p['A'], 'A-18')
    B.flow('F-p-bankB-lake-erosion', 'bankB', 'lake', 'phosphorus', 'Phosphorus in residual erosion from Type B banks', 'Residual erosion P, B', ero_p['B'], 'A-18')
    B.flow('F-p-edgeC-lake-erosion', 'edgeC', 'lake', 'phosphorus', 'Phosphorus in residual erosion from Type C edges', 'Residual erosion P, C', ero_p['C'], 'A-18')
    B.flow('F-p-catch-turf', 'catch', 'turf', 'phosphorus', 'Phosphorus in sheet flow reaching untreated turf banks', 'Sheet-flow P in', Pp['turf'], 'A-10')
    B.flow('F-p-turf-lake-runoff', 'turf', 'lake', 'phosphorus', 'Sheet-flow phosphorus passed over turf banks to the lake', 'Sheet-flow P out', Pp['turf'], 'no retention credited')
    B.flow('F-p-catch-buffer', 'catch', 'buffer', 'phosphorus', 'Phosphorus in sheet flow reaching the native buffer', 'Sheet-flow P in', Pp['A']['inn'], 'A-10')
    B.flow('F-p-buffer-slope', 'buffer', 'slope', 'phosphorus', 'Phosphorus not retained by the buffer', 'Unretained P', Pp['A']['out'], 'A-19')
    B.flow('F-p-slope-lake-runoff', 'slope', 'lake', 'phosphorus', 'Sheet-flow phosphorus passed over the slope to the lake', 'Sheet-flow P out', Pp['A']['out'], 'no retention credited')
    B.flow('F-p-catch-bankB', 'catch', 'bankB', 'phosphorus', 'Phosphorus in sheet flow reaching Type B banks', 'Sheet-flow P in', Pp['B']['inn'], 'A-10')
    B.flow('F-p-bankB-lake-runoff', 'bankB', 'lake', 'phosphorus', 'Phosphorus not retained by the Type B native strip', 'Unretained P', Pp['B']['out'], 'A-19')
    B.flow('F-p-catch-edgeC', 'catch', 'edgeC', 'phosphorus', 'Phosphorus in sheet flow reaching Type C edges', 'Sheet-flow P in', Pp['C'], 'A-10')
    B.flow('F-p-edgeC-lake-runoff', 'edgeC', 'lake', 'phosphorus', 'Sheet-flow phosphorus passed over stone edges to the lake', 'Sheet-flow P out', Pp['C'], 'no retention')
    B.flow('F-p-catch-pocket', 'catch', 'pocket', 'phosphorus', 'Phosphorus in storm-drain flow entering wetland pockets', 'Drain P in', pk_in_p, 'A-10, A-16')
    B.flow('F-p-pocket-lake', 'pocket', 'lake', 'phosphorus', 'Phosphorus passing the wetland pockets', 'Drain P passed', [a - b for a, b in zip(pk_in_p, pk_trap_p)], 'A-14 k-C model')
    B.flow('F-p-catch-lake', 'catch', 'lake', 'phosphorus', 'Phosphorus in storm-drain flow entering the lake untreated', 'Untreated drain P', dr_p, 'A-10')
    B.flow('F-p-lake-shelf', 'lake', 'shelf', 'phosphorus', 'Phosphorus retained from lake water by the emergent shelf', 'Marsh P retention', out['p_shelf'], 'A-14 areal removal on established cover')
    B.flow('F-p-lake-down', 'lake', 'down', 'phosphorus', 'Phosphorus leaving through the lake outlet', 'Outlet P', out['p_out'], 'first-order lake model, A-12')
    B.exchange('X-p-lake-atm', 'lake', 'inflow', 'phosphorus', 'Atmospheric phosphorus deposition on the lake surface', 'Atmospheric P', atm_p, 'A-11')
    turf_p_open = (g['top_surplus'] * rho * pt + g['sub_surplus'] * rho * ps + (sum(fill_shelf) + sum(fill_pock) + sum(backfill_C)) * ps
                   + sum(topsoil_slope) * pt + sum(lift_B) * p_lift + sum(ero_turf_p))
    B.stock('S-p-turf-prism', 'turf', 'phosphorus', 'Phosphorus in bank soil to be excavated or eroded before treatment', 'P in bank soil to move', turf_p_open, 0.0, 'soil prism mass x P content by layer')
    B.stock('S-p-shelf', 'shelf', 'phosphorus', 'Phosphorus in shelf fill and retained by the marsh', 'Shelf P', 0.0, sum(fill_shelf) * ps - sum(loss_shelf_p) + sum(out['p_shelf']), 'fill P less loss plus retention')
    B.stock('S-p-pocket', 'pocket', 'phosphorus', 'Phosphorus in pocket fill and retained from storm-drain flow', 'Pocket P', 0.0, sum(fill_pock) * ps - sum(loss_pock_p) + sum(pk_trap_p), 'fill P less loss plus retention')
    B.stock('S-p-slope', 'slope', 'phosphorus', 'Phosphorus in respread slope topsoil', 'Slope topsoil P', 0.0, sum(topsoil_slope) * pt - sum(ero_p['A']), 'topsoil P less residual erosion')
    B.stock('S-p-buffer', 'buffer', 'phosphorus', 'Phosphorus retained from sheet flow by the buffer since 2027', 'Retained runoff P', 0.0, sum(Pp['A']['trap']), 'A-19')
    B.stock('S-p-bankB', 'bankB', 'phosphorus', 'Phosphorus in lift soil and retained by the native strip', 'Lift soil P', 0.0, sum(lift_B) * p_lift - sum(ero_p['B']) + sum(Pp['B']['trap']), 'D-09, A-18, A-19')
    B.stock('S-p-edgeC', 'edgeC', 'phosphorus', 'Phosphorus in backfill behind stone ledges', 'Backfill P', 0.0, sum(backfill_C) * ps - sum(ero_p['C']), 'D-09, A-18')
    B.stock('S-p-lake-water', 'lake', 'phosphorus', 'Total phosphorus in the lake water column', 'Water-column P', Mp_open, out['Mp'][-1], 'opening = pre-project steady state; closing from simulation', out['Mp'])
    bedp = add(out['p_settle'], load_p_bed)
    B.stock('S-p-lake-bed', 'lake', 'phosphorus', 'Phosphorus deposited on the lake bed since 2027-01-01', 'New bed P', 0.0, sum(bedp), 'legacy sediment P is unresolved (U-03)', cum(bedp))

    # ---- water (m3)
    B.flow('F-w-catch-lake', 'catch', 'lake', 'water', 'Storm-drain runoff entering the lake untreated', 'Untreated drain flow', drains_lake, 'A-09')
    B.flow('F-w-catch-pocket', 'catch', 'pocket', 'water', 'Storm-drain runoff routed through wetland pockets', 'Drain flow to pockets', drains_pock, 'A-16')
    B.flow('F-w-pocket-lake', 'pocket', 'lake', 'water', 'Storm-drain runoff leaving the wetland pockets', 'Pocket outflow', drains_pock, 'pocket evapotranspiration is counted in lake evaporation')
    B.flow('F-w-catch-turf', 'catch', 'turf', 'water', 'Sheet-flow runoff reaching untreated turf banks', 'Sheet flow in', sheet_turf, 'A-09')
    B.flow('F-w-turf-lake-surface', 'turf', 'lake', 'water', 'Surface runoff from turf banks to the lake', 'Turf surface runoff', add(sheet_turf, W_turf['ro']), 'run-on plus runoff of rain on turf, A-15')
    B.flow('F-w-turf-lake-seep', 'turf', 'lake', 'water', 'Shallow seepage from turf banks to the lake', 'Turf seepage', W_turf['seep'], 'A-15')
    B.flow('F-w-catch-buffer', 'catch', 'buffer', 'water', 'Sheet-flow runoff reaching the native buffer', 'Sheet flow in', sheet['A'], 'A-09')
    B.flow('F-w-buffer-slope', 'buffer', 'slope', 'water', 'Surface flow leaving the buffer onto the slope', 'Buffer surface flow', add(surfA, W_buf['ro']), 'A-15, A-19')
    B.flow('F-w-buffer-lake-seep', 'buffer', 'lake', 'water', 'Shallow seepage from the buffer to the lake', 'Buffer seepage', add(infA, W_buf['seep']), 'A-15, A-19')
    B.flow('F-w-slope-lake-surface', 'slope', 'lake', 'water', 'Surface runoff from the slope to the lake', 'Slope surface runoff', add(surfA, W_buf['ro'], W_slope['ro']), 'A-15')
    B.flow('F-w-slope-lake-seep', 'slope', 'lake', 'water', 'Shallow seepage from the slope to the lake', 'Slope seepage', W_slope['seep'], 'A-15')
    B.flow('F-w-catch-bankB', 'catch', 'bankB', 'water', 'Sheet-flow runoff reaching Type B banks', 'Sheet flow in', sheet['B'], 'A-09')
    B.flow('F-w-bankB-lake-surface', 'bankB', 'lake', 'water', 'Surface runoff from Type B banks to the lake', 'Type B surface runoff', add(surfB, W_B['ro']), 'A-15, A-19')
    B.flow('F-w-bankB-lake-seep', 'bankB', 'lake', 'water', 'Shallow seepage from Type B banks to the lake', 'Type B seepage', add(infB, W_B['seep']), 'A-15, A-19')
    B.flow('F-w-catch-edgeC', 'catch', 'edgeC', 'water', 'Sheet-flow runoff reaching Type C edges', 'Sheet flow in', sheet['C'], 'A-09')
    B.flow('F-w-edgeC-lake-surface', 'edgeC', 'lake', 'water', 'Surface runoff from Type C edges to the lake', 'Type C surface runoff', add(sheet['C'], W_C['ro']), 'A-15')
    B.flow('F-w-edgeC-lake-seep', 'edgeC', 'lake', 'water', 'Shallow seepage from Type C edges to the lake', 'Type C seepage', W_C['seep'], 'A-15')
    B.flow('F-w-lake-down', 'lake', 'down', 'water', 'Lake outflow over the outlet to the downstream watercourse', 'Lake outflow', out['q_out'], 'closure of the lake water balance (no gauge data); includes water displaced by fill and deposit')
    B.exchange('X-w-lake-rain', 'lake', 'inflow', 'water', 'Precipitation on the lake surface', 'Rain on lake', lake_rain, 'A-08')
    B.exchange('X-w-lake-evap', 'lake', 'outflow', 'water', 'Evaporation from the lake surface', 'Lake evaporation', lake_evap, 'A-08')
    for k, areas, Wd, lab in (('turf', turf_area, W_turf, 'turf banks'), ('buffer', a_now['buffer'], W_buf, 'buffer'),
                              ('slope', a_now['slope'], W_slope, 'slope'), ('bankB', a_now['bankB'], W_B, 'Type B banks'),
                              ('edgeC', a_now['edgeC'], W_C, 'Type C edges')):
        B.exchange('X-w-%s-rain' % k, k, 'inflow', 'water', 'Precipitation on ' + lab, 'Rain on ' + lab, rain(areas), 'A-08 x area in each year')
        B.exchange('X-w-%s-et' % k, k, 'outflow', 'water', 'Evapotranspiration from ' + lab, 'ET from ' + lab, Wd['et'], 'A-15')
    B.stock('S-w-lake', 'lake', 'water', 'Water stored in the lakes at normal water level', 'Lake water volume', V0, out['V'][-1], 'A-02; reduced by in-water fill, stone and new deposit', out['V'])

    # ---- biomass (t dry matter)
    bt = p['biomass_t_ha']; ny5 = p['biomass_years']
    devf = lambda age: min(1.0, age / ny5)
    dev_end = [by_age(y + 1, devf) for y in range(1, NY + 1)]         # share of full biomass at END of year y
    turf_cleared = [bt['turf'] * (retreat_ha[y] + turf_convert_total * build[y]) for y in range(NY)]
    B.exchange('X-bio-turf-decay', 'turf', 'outflow', 'biomass', 'Turf biomass killed by conversion or lost with the bank, decomposed', 'Turf biomass lost', turf_cleared, 'A-21')
    B.stock('S-bio-turf', 'turf', 'biomass', 'Live turf biomass, shoots and roots', 'Turf biomass', bt['turf'] * turf_open, bt['turf'] * turf_close, 'A-21')
    mow = [p['mow_ag_t_ha'] * p['mow_share'] * area['buffer'] * by_age(y, lambda age: devf(age) if age >= p['mow_from_age'] else 0.0) for y in range(1, NY + 1)]
    B.flow('F-bio-buffer-yard', 'buffer', 'yard', 'biomass', 'Mown buffer vegetation removed to the green-waste yard', 'Mown biomass', mow, 'D-12')
    for k in ('buffer', 'slope', 'shelf', 'pocket', 'sav', 'bankB'):
        st = [bt[k] * area[k] * d for d in dev_end]
        gain = [st[0]] + [st[i] - st[i - 1] for i in range(1, NY)]
        if k == 'buffer': gain = add(gain, mow)
        B.exchange('X-bio-%s-growth' % k, k, 'inflow', 'biomass', 'Net biomass growth (production less decomposition) in ' + names[k][1].lower(), 'Net growth', gain, 'A-21; stock change plus harvest')
        B.stock('S-bio-' + k, k, 'biomass', 'Live plant biomass, shoots and roots, in ' + names[k][1].lower(), 'Live biomass', 0.0, st[-1], 'A-21', st)
    n_clusters = round(g['LA'] / p['log_spacing_m'])
    logs = [n_clusters * p['log_cluster_t'] * b for b in build]
    B.flow('F-bio-yard-sav-logs', 'yard', 'sav', 'biomass', 'Salvaged logs and root wads anchored as aquatic habitat structure', 'Salvaged logs', logs, 'D-11')
    B.stock('S-bio-sav-wood', 'sav', 'biomass', 'Anchored dead wood habitat structures', 'Habitat logs', 0.0, sum(logs), 'D-11; decay over 10 years under water neglected')

    # ---- plants (number)
    pm = p['plants_m2']
    n0 = {k: pm[k] * area[k] * 1e4 for k in pm}
    n0['buffer'] += (p['shrubs_ha'] + p['trees_ha']) * area['buffer']
    n0['bankB'] += p['live_stakes_m'] * g['LB']
    for k in pm:
        inst = [0.0] * NY; mort = [0.0] * NY
        for ph in range(1, PHASES + 1):
            inst[ph] += n0[k] / PHASES; inst[ph + 1] += n0[k] * p['replacement'] / PHASES
            mort[ph] += n0[k] * p['mortality'] / PHASES
        B.flow('F-pl-nursery-' + k, 'nursery', k, 'plants', 'Native plants supplied and installed in ' + names[k][1].lower(), 'Native plants', inst, 'D-13 densities; planted the spring after construction, 10% replacement a year later')
        B.exchange('X-pl-%s-mortality' % k, k, 'outflow', 'plants', 'Installed plants that die in the first season in ' + names[k][1].lower(), 'Plant mortality', mort, 'A-22')
        B.stock('S-pl-' + k, k, 'plants', 'Surviving installed native plants in ' + names[k][1].lower(), 'Installed plants alive', 0.0, sum(inst) - sum(mort), 'installed less mortality; natural spread is not counted')
    # ---- seed (kg)
    for k in ('buffer', 'slope', 'bankB'):
        s = [p['seed_kg_ha'] * area[k] * b for b in build]
        B.flow('F-seed-nursery-' + k, 'nursery', k, 'seed', 'Native seed mix sown on ' + names[k][1].lower(), 'Native seed', s, 'D-13')
        B.stock('S-seed-' + k, k, 'seed', 'Native seed sown since 2027 on ' + names[k][1].lower(), 'Seed sown', 0.0, sum(s), 'cumulative sown mass; germination is not tracked')
    # ---- stone (t)
    stB = [g['LB'] * p['stone_toe_t_m'] * b for b in build]; stC = [g['LC'] * p['stone_ledge_t_m'] * b for b in build]
    n_reefs = round(g['LA'] / p['reef_spacing_m']); stR = [n_reefs * p['reef_t'] * b for b in build]
    for k, s, nm, dn in (('bankB', stB, 'Stone toe placed along Type B banks', 'Toe stone'), ('edgeC', stC, 'Stone ledges placed along Type C edges', 'Ledge stone'), ('sav', stR, 'Gravel and cobble placed as spawning beds', 'Spawning gravel')):
        B.flow('F-st-quarry-' + k, 'quarry', k, 'stone', nm, dn, s, 'D-10, D-11')
        B.stock('S-st-' + k, k, 'stone', nm.replace('placed', 'in place'), dn + ' in place', 0.0, sum(s), 'D-10, D-11')
    # ---- coir (t)
    pocket_perim = p['pocket_count'] * 60.0
    c0 = dict(shelf=g['LA'] * p['coir_log_kg_m'] / 1000, pocket=pocket_perim * p['coir_log_kg_m'] / 1000,
              slope=g['LA'] * math.hypot(g['wA'], H) * p['coir_blanket_kg_m2'] / 1000,
              bankB=g['LB'] * p['coir_lift_kg_m'] / 1000)
    life = p['coir_life_yr']
    for k in c0:
        inst = [c0[k] * b for b in build]; dec = [0.0] * NY
        for ph in range(PHASES):
            for j in range(1, life + 1): dec[ph + j] += c0[k] / PHASES / life
        B.flow('F-coir-supplier-' + k, 'coir', k, 'coir', 'Coir logs, blankets or fabric installed in ' + names[k][1].lower(), 'Coir products', inst, 'D-14')
        B.exchange('X-coir-%s-decay' % k, k, 'outflow', 'coir', 'Coir fibre biodegraded in ' + names[k][1].lower(), 'Coir biodegraded', dec, 'A-23 linear over 5 years')
        B.stock('S-coir-' + k, k, 'coir', 'Coir fibre remaining in ' + names[k][1].lower(), 'Coir in place', 0.0, sum(inst) - sum(dec), 'installed less biodegraded')
    res['counts'] = dict(log_clusters=n_clusters, spawning_beds=n_reefs, plants=n0, coir_t=c0, pocket_perimeter_m=pocket_perim,
                         seed_kg={k: p['seed_kg_ha'] * area[k] for k in ('buffer', 'slope', 'bankB')},
                         stone_t=dict(toe=sum(stB), ledges=sum(stC), spawning=sum(stR)), mown_t_yr_final=mow[-1])
    res['series'] = dict(untreated=untreated, cover=cover, retreat_ha=retreat_ha, turf_area=turf_area, pocket_q=pk_q,
                         habitat_built={k: [area[k] * built(y) for y in range(1, NY + 1)] for k in area})
    return res

# ----------------------------------------------------------------------------------------------
# 4. Twins
# ----------------------------------------------------------------------------------------------
PFX = 'gls-hab-'
TWINS = {  # key: (role, name, displayName, inside boundary, parent)
    'site': ('Process', 'Public garden lake shoreline corridor (24 ha of lakes and 9.2 km of shoreline)', 'Lake shoreline corridor', True, None),
    'turf': ('Input', 'Existing eroding turf-grass banks, 9.2 km, near vertical, 1.6 m high', 'Eroding turf banks', True, 'site'),
    'lake': ('Process', 'Existing garden lakes, 24 ha', 'Garden lakes', True, 'site'),
    'typeA': ('Process', 'Type A naturalised shoreline reaches, 5.98 km (buffer, slope, shelf, aquatic bed)', 'Type A naturalised reaches', True, 'site'),
    'buffer': ('Process', 'Upland native buffer, 10 m wide, Type A reaches', 'Upland native buffer', True, 'typeA'),
    'slope': ('Process', 'Regraded 4:1 wet-meadow bank slopes with coir blanket, Type A reaches', 'Regraded wet-meadow slope', True, 'typeA'),
    'shelf': ('Process', 'Emergent marsh shelf with coir-log toe, Type A reaches', 'Emergent marsh shelf', True, 'typeA'),
    'sav': ('Process', 'Submerged aquatic bed with log clusters and spawning gravel, Type A reaches', 'Submerged aquatic bed', True, 'typeA'),
    'pocket': ('Process', 'Outfall wetland pockets at storm-drain outlets, %.1f ha in total' % P['pocket_area_ha'], 'Outfall wetland pockets', True, 'site'),
    'bankB': ('Process', 'Type B bioengineered banks, 2.3 km: stone toe, coir soil lifts, 3 m native strip', 'Type B soil-lift banks', True, 'site'),
    'edgeC': ('Process', 'Type C public access edges, 0.92 km: stone ledges and overlooks', 'Type C stone access edges', True, 'site'),
    'catch': ('Input', 'Garden catchment landscape and storm drains draining to the lakes', 'Garden catchment and drains', False, None),
    'nursery': ('Input', 'Native plant nursery (local-ecotype plugs, shrubs, trees and seed)', 'Native plant nursery', False, None),
    'quarry': ('Input', 'Stone quarry supplying toe stone, ledge stone and gravel', 'Stone quarry', False, None),
    'coir': ('Input', 'Erosion-control fibre supplier (coir logs, blankets and fabric)', 'Coir product supplier', False, None),
    'yard': ('Process', 'Garden green-waste and wood yard (receives mowings, supplies salvaged logs)', 'Green-waste and wood yard', False, None),
    'reuse': ('Output', 'Garden soil reuse area for surplus topsoil and subsoil', 'Garden soil reuse area', False, None),
    'down': ('Output', 'Downstream watercourse receiving the lake outflow', 'Downstream watercourse', False, None),
}
TWIN_SYSTEM = dict(catch='water', nursery='plants', quarry='stone', coir='coir', yard='biomass', reuse='soil', down='water')

def balances(book):
    """closing - opening = sum(in) - sum(out) over the period, per in-boundary twin and system, and for the boundary."""
    rows = []
    systems = sorted({f['system'] for f in book.flows.values()} | {x['system'] for x in book.exch.values()})
    for sysn in systems:
        tot = dict(d=0.0, i=0.0, o=0.0)
        for t, meta in TWINS.items():
            if not meta[3]: continue
            st = [s for s in book.stocks.values() if s['twin'] == t and s['system'] == sysn]
            d = sum(s['closing'] - s['opening'] for s in st)
            i = sum(sum(f['series']) for f in book.flows.values() if f['target'] == t and f['system'] == sysn) + \
                sum(sum(x['series']) for x in book.exch.values() if x['twin'] == t and x['system'] == sysn and x['direction'] == 'inflow')
            o = sum(sum(f['series']) for f in book.flows.values() if f['source'] == t and f['system'] == sysn) + \
                sum(sum(x['series']) for x in book.exch.values() if x['twin'] == t and x['system'] == sysn and x['direction'] == 'outflow')
            if not st and i == 0 and o == 0: continue
            err = d - (i - o); ref = max(abs(i), abs(o), abs(d), 1e-12)
            rows.append(dict(scope=PFX + t, system=sysn, unit=UNITS[sysn][1], stockChange=d, inflow=i, outflow=o,
                             residual=err, relative=abs(err) / ref, passed=abs(err) < 1e-9 * ref + 1e-9))
            tot['d'] += d
        inside = lambda k: TWINS[k][3]
        bi = sum(sum(f['series']) for f in book.flows.values() if f['system'] == sysn and inside(f['target']) and not inside(f['source'])) + \
             sum(sum(x['series']) for x in book.exch.values() if x['system'] == sysn and x['direction'] == 'inflow')
        bo = sum(sum(f['series']) for f in book.flows.values() if f['system'] == sysn and inside(f['source']) and not inside(f['target'])) + \
             sum(sum(x['series']) for x in book.exch.values() if x['system'] == sysn and x['direction'] == 'outflow')
        err = tot['d'] - (bi - bo); ref = max(abs(bi), abs(bo), abs(tot['d']), 1e-12)
        rows.append(dict(scope='boundary', system=sysn, unit=UNITS[sysn][1], stockChange=tot['d'], inflow=bi, outflow=bo,
                         residual=err, relative=abs(err) / ref, passed=abs(err) < 1e-9 * ref + 1e-9))
    return rows

def options(p):
    """Design-option sweep used to choose slope and pocket area (generative step)."""
    rows = []
    for m in (3.0, 4.0, 5.0):
        for pk in (0.0, 0.5, 1.0, 1.5):
            q = copy.deepcopy(p); q['slope_A'] = m; q['pocket_area_ha'] = pk
            r = simulate(q)
            k = r['kpi']
            feas = dict(shelf_ge_4m=k['shelf_w'] >= 4.0, littoral_20_35=0.20 <= k['littoral_frac'] <= 0.35,
                        volume_loss_le_10pct=k['vol_loss'] <= 0.10, slope_ge_4to1_public=m >= 4.0,
                        pocket_loading_le_25=(k['pocket_q_m_yr'] <= 25.0))
            rows.append(dict(slope=m, pocket_ha=pk, shelf_w_m=k['shelf_w'], native_ha=k['native_ha'], littoral_frac=k['littoral_frac'],
                             vol_loss=k['vol_loss'], land_take_ha=k['land_take_ha'], tp_red=k['tp_red'], tp_final_ug_l=k['tp_final'],
                             pocket_q_m_yr=k['pocket_q_m_yr'], constraints=feas, feasible=all(feas.values())))
    feas = [r for r in rows if r['feasible']]
    # joint score among feasible options: equal weight on external P-load reduction (water quality)
    # and on shelf width (emergent habitat and wave attenuation), each scaled 0-1 over the feasible set
    def span(key):
        lo, hi = min(r[key] for r in feas), max(r[key] for r in feas)
        return lambda r: (r[key] - lo) / (hi - lo) if hi > lo else 0.0
    f_tp, f_w = span('tp_red'), span('shelf_w_m')
    for r in rows: r['score'] = (0.5 * f_tp(r) + 0.5 * f_w(r)) if r['feasible'] else None
    best = max(feas, key=lambda r: r['score'])
    for r in rows: r['selected'] = r is best
    return rows

def sensitivity(p):
    cases = [('central', {}), ('recession 0.03 m/yr', dict(recession_m_yr=0.03)), ('recession 0.10 m/yr', dict(recession_m_yr=0.10)),
             ('catchment 60 ha', dict(catchment_ha=60.0)), ('catchment 240 ha', dict(catchment_ha=240.0)),
             ('toe depth 0.3 m', dict(toe_depth_m=0.3)), ('toe depth 0.8 m', dict(toe_depth_m=0.8)),
             ('residual erosion 15%', dict(resid=dict(A=0.15, B=0.15, C=0.05))),
             ('P settling 5 m/yr', dict(v_p_m_yr=5.0)), ('P settling 20 m/yr', dict(v_p_m_yr=20.0)),
             ('soil P halved', dict(p_topsoil_kg_t=0.3, p_subsoil_kg_t=0.15)),
             ('mean depth 1.2 m', dict(mean_depth_m=1.2))]
    rows = []
    for name, ch in cases:
        q = copy.deepcopy(p); q.update(ch); r = simulate(q); k, b = r['kpi'], r['baseline']
        rows.append(dict(case=name, shelf_w_m=k['shelf_w'], littoral_frac=k['littoral_frac'], vol_loss=k['vol_loss'],
                         base_erosion_t=b['erosion_t'], erosion_red=k['erosion_red'], ss_red=k['ss_red'],
                         base_tp_kg=b['ext_tp_kg'], final_tp_kg=k['ext_tp_kg'][-1], tp_red=k['tp_red'],
                         base_tp_ug_l=b['tp_ug_l'], final_tp_ug_l=k['tp_final']))
    return rows

if __name__ == '__main__':
    import export
    export.main()
