#!/usr/bin/env python3
"""Writes results.json, graph.json and ledger.json from calculations.py (run via calculations.py)."""
import json, math, os
import calculations as C

HERE = os.path.dirname(os.path.abspath(__file__))
PERIOD = '2027-01-01/2036-12-31'
FACTOR = float(C.NY)
MODEL = 'dtmi:com:example:%sTwin;2'
BID = C.PFX + 'boundary'

ASSUMPTIONS = [
 # id, kind, parameter key(s), statement, basis / how to verify
 ('G-01', 'given', 'lake_area_ha', 'Lake area 24 ha', 'Brief'),
 ('G-02', 'given', 'shoreline_m', 'Shoreline length 9.2 km', 'Brief'),
 ('G-03', 'given', None, 'Humid continental climate; banks are old turf grass, badly eroded, almost vertical and over 1.5 m high; lakes have poor water quality and poor aquatic habitat', 'Brief'),
 ('A-01', 'assumption', 'bank_height_m', 'Bank height 1.6 m above normal water level', 'Brief gives "over 1.5 m". Verify by topographic survey.'),
 ('A-02', 'assumption', 'mean_depth_m', 'Mean lake depth 1.8 m, so 432,000 m3 at normal level', 'Typical of constructed ornamental lakes. Verify by bathymetric survey.'),
 ('A-03', 'assumption', 'toe_depth_m, bed_slope', 'Water is 0.5 m deep at the foot of the bank and the bed falls at 1 in 10', 'Sets the shelf fill. Verify by bathymetric survey; tested at 0.3 and 0.8 m.'),
 ('A-04', 'assumption', 'recession_m_yr', 'Banks recede 0.06 m/yr on the full 9.2 km', 'Lower end of the "severe" lateral recession class (0.06-0.15 m/yr) used in bank-erosion inventories, chosen because garden lakes have short fetch. Verify with erosion pins or historic air photos; tested at 0.03 and 0.10.'),
 ('A-05', 'assumption', 'bulk_density_t_m3, deposit_density_t_m3', 'Dry bulk density 1.4 t/m3 for bank soil and placed fill, 1.2 t/m3 for new lake-bed deposit; no net bulking of fill', 'Typical loam values. Verify by soil cores.'),
 ('A-06', 'assumption', 'fine_fraction, p_on_fines', 'Half of eroded soil is silt and clay that stays in suspension; it carries 80% of the eroded phosphorus', 'Loam texture; phosphorus is enriched on fines. Verify by particle-size and P analysis.'),
 ('A-07', 'assumption', 'p_topsoil_kg_t, p_subsoil_kg_t, topsoil_depth_m', 'Total P 0.6 kg/t in the top 0.3 m and 0.3 kg/t below', 'Fertilised turf topsoil and unfertilised subsoil. Verify by soil testing; tested at half these values.'),
 ('A-08', 'assumption', 'precip_m, lake_evap_m', 'Precipitation 900 mm/yr and open-water evaporation 700 mm/yr', 'Mid-range humid continental values. Replace with the local climate normal.'),
 ('A-09', 'assumption', 'catchment_ha, riparian_strip_m, runoff_coeff', '120 ha of garden drains to the lakes (five times the lake area) with runoff coefficient 0.25; the 30 m of land nearest the bank drains as sheet flow and the rest through storm drains', 'No catchment data in the brief. Verify by drainage survey; tested at 60 and 240 ha.'),
 ('A-10', 'assumption', 'emc_tp_mg_l, emc_tss_mg_l', 'Runoff carries 0.30 mg/L total P and 80 mg/L suspended solids', 'Typical event-mean concentrations for managed parkland. Verify by storm sampling.'),
 ('A-11', 'assumption', 'atm_p_kg_ha_yr', 'Atmospheric P deposition 0.3 kg/ha/yr on open water', 'Mid-range literature value.'),
 ('A-12', 'assumption', 'v_p_m_yr', 'Apparent P settling velocity 10 m/yr in open water (Vollenweider-type first-order model)', 'Standard empirical value; tested at 5 and 20 m/yr. Internal loading is not represented (U-02).'),
 ('A-13', 'assumption', 'v_s_m_yr', 'Net fine-sediment settling velocity 65 m/yr, net of resuspension', 'Gives a trap efficiency near 0.98, as the Brune curve gives for a capacity-inflow ratio near 1.'),
 ('A-14', 'assumption', 'k_wetland_m_yr, pocket_tss_removal', 'Emergent marsh removes P at an areal first-order rate of 12 m/yr on established cover; pockets remove 70% of suspended solids from the flow they treat', 'Central value of the k-C treatment-wetland model for total P; at 30 ug/L this is about 0.4 g P/m2/yr.'),
 ('A-15', 'assumption', 'land_water_mm', 'Rain on corridor land is split into evapotranspiration, surface runoff and seepage: turf 600/160/140 mm, native vegetation 680/40/180 mm, stone edge 300/500/100 mm', 'Judgment values that close the annual water balance at 900 mm.'),
 ('A-16', 'assumption', 'pocket_treated_frac, pocket_count', '80% of annual storm-drain volume passes through the pockets (large storms bypass); 20 outfalls assumed', 'Outfall number and positions are unknown (U-08).'),
 ('A-17', 'assumption', 'fill_loss', '0.5% of in-water fill is lost as turbidity during placement behind silt curtains', 'Judgment value. Verify by turbidity monitoring during works.'),
 ('A-18', 'assumption', 'resid, estab', 'Treated banks erode at 30% of the baseline rate in their first year, 15% in the second, then 5% (Types A and B) or 2% (Type C)', 'Performance target for vegetated bioengineered banks; the erosion result follows directly from it. Verify with erosion pins; tested at 15%.'),
 ('A-19', 'assumption', 'trap_tss, trap_tp, buffer_infil, trap_age', 'The Type A buffer removes 75% of suspended solids and 50% of P from sheet flow and infiltrates 30% of it; the Type B strip removes 50% and 30% and infiltrates 15%; removal reaches 50% and 80% of these values in years 1 and 2', 'Mid-range of vegetated buffer studies for widths of 10 m and 3 m.'),
 ('A-20', 'assumption', 'cover_age, cover_full', 'Emergent cover reaches 30%, 60% and 85% of the planted area in years 1, 2 and 3 onward', 'Plug planting at 2.5 per m2 with herbivore exclosures. Verify by cover monitoring.'),
 ('A-21', 'assumption', 'biomass_t_ha, biomass_years', 'Standing live biomass (shoots and roots) at maturity: turf 6, buffer 16, slope 14, marsh 20, aquatic bed 1.5, Type B 14 t dry matter per ha, reached linearly in 5 years', 'Order-of-magnitude literature values.'),
 ('A-22', 'assumption', 'mortality, replacement', '20% of installed plants die in the first season; half of the losses are replanted a year later', 'Common contract allowance.'),
 ('A-23', 'assumption', 'coir_life_yr', 'Coir products biodegrade linearly over 5 years', 'Typical service life 4-6 years.'),
 ('A-24', 'assumption', 'design_wind_m_s, fetch_m, coir_wave_limit_m', 'Design wind 20 m/s over a fetch of at most 500 m; coir-log toes are suited to waves below 0.3 m', 'Fetch is unknown (U-08); the mean lake width is about 52 m.'),
 ('D-01', 'design decision', 'frac_A, frac_B, frac_C', 'Shoreline typology by length: 65% Type A (full naturalised section), 25% Type B (bioengineered bank where paths, trees or structures leave under 17 m of room), 10% Type C (public access edge)', 'Shares depend on a constraints survey (U-08).'),
 ('D-02', 'design decision', 'slope_A', 'Type A banks are laid back to 4 horizontal : 1 vertical', 'Selected in the option sweep; safe for the public without a guard rail and stable under vegetation.'),
 ('D-03', 'design decision', 'slope_BC', 'Type B soil lifts and Type C ledges rise at 2:1 overall', 'Limits land take where space is tight.'),
 ('D-04', 'design decision', 'buffer_A_m, buffer_B_m', 'Native buffer 10 m wide behind Type A slopes and 3 m behind Type B banks', '10 m is the usual minimum for pollutant removal; with the slope the vegetated width is 16.4 m.'),
 ('D-05', 'design decision', 'shelf_edge_depth_m, shelf_outer_slope', 'Emergent shelf falls from the waterline to 0.3 m deep at its coir-log edge, then drops at 3:1 to the bed; its width is solved from the cut-fill balance', 'Shelf width result: see results.json geometry.W.'),
 ('D-06', 'design decision', 'sav_width_m', 'Submerged planting band 5 m wide lakeward of the shelf edge', 'Covers the shelf face and bed to about 1.3 m deep.'),
 ('D-07', 'design decision', 'pocket_area_ha, pocket_fill_m', 'Outfall wetland pockets totalling 1.0 ha, built as widened shelf sections with a low berm so drain flow runs through marsh; mean fill 1.0 m', 'Selected in the option sweep.'),
 ('D-08', 'design decision', 'topsoil_respread_m', '0.15 m of stripped topsoil is respread on the regraded slope; no topsoil is placed in water', 'Revision made after the phosphorus check.'),
 ('D-09', 'design decision', 'lift_soil_m3_m, backfill_C_m3_m', 'Type B lifts hold 1.2 m3 of soil per metre (half topsoil, half subsoil); Type C ledges have 0.3 m3/m of subsoil backfill', ''),
 ('D-10', 'design decision', 'stone_toe_t_m, stone_ledge_t_m', 'Stone toe 0.9 t/m on Type B; ledge stone 3 t/m on Type C', ''),
 ('D-11', 'design decision', 'reef_spacing_m, reef_t, log_spacing_m, log_cluster_t', 'One gravel-cobble spawning bed (10.2 t) per 200 m and one anchored log cluster (0.75 t dry matter) per 50 m of Type A shoreline', ''),
 ('D-12', 'design decision', 'mow_ag_t_ha, mow_share, mow_from_age', 'One third of the buffer is mown and the cut removed each year from the third year, 5 t dry matter per ha mown', 'Rotational management keeps refuge for wildlife.'),
 ('D-13', 'design decision', 'plants_m2, shrubs_ha, trees_ha, live_stakes_m, seed_kg_ha', 'Plant densities per m2: buffer 0.25 plugs plus 400 shrubs and 40 trees per ha; slope 1.0; marsh 2.5; aquatic bed 0.15; Type B 2.0 plus 3 live stakes per m. Seed 12 kg/ha on buffer, slope and Type B', 'Species must be local-ecotype natives chosen by a local ecologist (U-09).'),
 ('D-14', 'design decision', 'coir_log_kg_m, coir_blanket_kg_m2, coir_lift_kg_m', 'Coir log 12 kg/m at the shelf and pocket edges, blanket 0.7 kg/m2 on the slope, lift fabric 6 kg/m on Type B', ''),
]

UNRESOLVED = [
 ('U-01', 'lake', 'inflow', 'phosphorus', 'Phosphorus from waterfowl droppings', 'kg/year', 'Bird numbers are unknown. The lake phosphorus balance and the in-lake concentration are incomplete without it. Tall shoreline vegetation is expected to reduce goose use, which is not credited.'),
 ('U-02', 'lake', 'inflow', 'phosphorus', 'Internal phosphorus release from legacy lake sediment', 'kg/year', 'No sediment chemistry. In-lake concentrations are therefore external-load equilibrium values and will be reached only as the legacy store is buried or treated.'),
 ('U-03', 'lake', 'stock', 'soil', 'Legacy lake-bed sediment and its phosphorus content', 't', 'No sediment survey. Only deposit since 2027 is carried as a stock.'),
 ('U-04', 'lake', 'inflow', 'water', 'Net groundwater exchange with the lakes', 'm3/year', 'No hydrogeological data. The outlet flow is a closure term and absorbs this.'),
 ('U-05', 'buffer', 'outflow', 'phosphorus', 'Phosphorus removed in mown buffer biomass, and phosphorus in runoff generated on corridor land', 'kg/year', 'Both draw on the legacy soil phosphorus of the corridor land, which is unsurveyed. Mown biomass is recorded in the biomass system only.'),
 ('U-06', 'turf', 'inflow', 'phosphorus', 'Fertiliser applied to the shoreline turf', 'kg/year', 'Management records not provided. Ending fertiliser use on 11.5 ha is not credited.'),
 ('U-07', 'site', 'inflow', 'cost', 'Capital and maintenance cost', 'currency/year', 'No location, currency or unit rates. A bill of quantities is provided for pricing.'),
 ('U-08', 'site', 'stock', 'habitat', 'Number of lakes, bathymetry, fetch, outfall positions, and the paths, trees and structures that set the Type A/B/C split', 'various', 'No site survey. The typology shares, shelf width and pocket layout must be confirmed reach by reach.'),
 ('U-09', 'nursery', 'outflow', 'plants', 'Species list and provenance', 'species', 'The region is not stated. Native species lists differ between humid continental regions and must be set locally.'),
 ('U-10', 'lake', 'stock', 'habitat', 'Fish community, including bottom-feeding fish that uproot plants and stir sediment', 'kg', 'No fish survey. Affects aquatic plant establishment and turbidity.'),
 ('U-11', 'lake', 'stock', 'water', 'Nitrogen, dissolved oxygen, chlorophyll and clarity', 'various', 'Not modelled. Phosphorus and suspended sediment are used as the water-quality indicators.'),
 ('U-12', 'quarry', 'outflow', 'carbon', 'Embodied carbon and haulage of stone, coir and plants', 't CO2e', 'Not modelled; source locations are unknown.'),
 ('U-13', 'shelf', 'outflow', 'water', 'Extra evapotranspiration of emergent marsh over open water', 'm3/year', 'Treated as equal to open-water evaporation.'),
 ('U-14', 'shelf', 'inflow', 'soil', 'Fine sediment trapped among shelf vegetation', 't/year', 'Not credited separately from lake settling.'),
]

SCHEMA_LIMITS = [
 'A flow record holds one number. The graph holds the mean annual rate over the 10-year period; the ten annual values, period total and final-year rate are in ledger.json.',
 'A twin has one system string, but the shoreline assets take part in nine systems. Twin.system names the requested system (habitat) for corridor assets; each flowsTo relationship and each stock record carries its own system.',
 'There is no field for capacities, targets, opening and closing dates, or evidence. These are in ledger.json.',
 'Transfers inside one asset cannot be a flowsTo relationship. Settling from lake water to the lake bed (sediment and phosphorus) is recorded under internalTransfers in ledger.json and both stocks are on the lake twin.',
 'A stock record holds a quantity but not habitat condition. Vegetation cover and habitat-structure criteria are recorded as KPIs in ledger.json.',
]

def main():
    P = C.P
    opts = C.options(P)
    sel = next(o for o in opts if o['selected'])
    assert sel['slope'] == P['slope_A'] and sel['pocket_ha'] == P['pocket_area_ha'], ('defaults differ from selected option', sel)
    book = C.Book()
    res = C.simulate(P, True, book)
    nop = C.simulate(P, False)
    sens = C.sensitivity(P)
    bal = C.balances(book)
    g, k, base = res['geometry'], res['kpi'], res['baseline']

    # ---- physical and performance checks ---------------------------------------------------
    Hs = 0.0016 * P['design_wind_m_s'] * math.sqrt(P['fetch_m'] / 9.81)
    sdi = P['shoreline_m'] / (2 * math.sqrt(math.pi * P['lake_area_ha'] * 1e4))
    last_built_age_at_coir_end = P['coir_life_yr']
    checks = [
     dict(id='K-01', goal='habitat', name='Shoreline length with a native vegetated edge', value=k['native_edge_frac'], unit='fraction', target='>= 0.85', passed=k['native_edge_frac'] >= 0.85, basis='Type A + Type B length share'),
     dict(id='K-02', goal='habitat', name='Native habitat created', value=k['native_ha'], unit='ha', target='>= 15', passed=k['native_ha'] >= 15, basis='sum of closing native habitat stocks'),
     dict(id='K-03', goal='habitat', name='Shoreline with the full upland-to-submerged gradient', value=P['frac_A'], unit='fraction', target='>= 0.60', passed=P['frac_A'] >= 0.60, basis='Type A length share'),
     dict(id='K-04', goal='habitat', name='Vegetated littoral area as share of lake area', value=k['littoral_frac'], unit='fraction', target='0.20 to 0.35', passed=0.20 <= k['littoral_frac'] <= 0.35, basis='shelf + pockets + aquatic bed over 24 ha'),
     dict(id='K-05', goal='erosion', name='Reduction in bank sediment load, 2036 against baseline', value=k['erosion_red'], unit='fraction', target='>= 0.90', passed=k['erosion_red'] >= 0.90, basis='follows from assumption A-18; fails at 15% residual erosion (0.86)'),
     dict(id='K-06', goal='erosion', name='Steepest unarmoured bank slope', value=P['slope_A'], unit='horizontal:1', target='>= 3', passed=P['slope_A'] >= 3, basis='Type A; Type B and C are structurally supported'),
     dict(id='K-07', goal='water quality', name='Reduction in external suspended-sediment load to the lakes', value=k['ss_red'], unit='fraction', target='>= 0.80', passed=k['ss_red'] >= 0.80, basis='2036 against baseline'),
     dict(id='K-08', goal='water quality', name='Reduction in external phosphorus load to the lakes', value=k['tp_red'], unit='fraction', target='>= 0.60', passed=k['tp_red'] >= 0.60, basis='2036 against baseline; waterfowl and internal load excluded (U-01, U-02)'),
     dict(id='K-09', goal='water quality', name='External-load equilibrium total P in the lakes, 2036', value=k['tp_final'], unit='ug/L', target='<= 50', passed=k['tp_final'] <= 50, basis='indicative only; excludes internal loading'),
     dict(id='C-01', goal='physics', name='Wave height at the shelf edge against coir-log limit', value=Hs, unit='m', target='<= %.2f' % P['coir_wave_limit_m'], passed=Hs <= P['coir_wave_limit_m'], basis='fetch-limited deep-water estimate H = 0.0016 U sqrt(F/g), U = 20 m/s, F = 500 m (A-24)'),
     dict(id='C-02', goal='physics', name='Subsoil leaving the corridor as share of excavated subsoil', value=g['sub_surplus'] / g['sub_total'], unit='fraction', target='<= 0.02', passed=g['sub_surplus'] / g['sub_total'] <= 0.02, basis='cut-fill balance'),
     dict(id='C-03', goal='physics', name='Lake volume lost to fill, stone and new deposit', value=k['vol_loss'], unit='fraction', target='<= 0.10', passed=k['vol_loss'] <= 0.10, basis='closing against opening lake volume'),
     dict(id='C-04', goal='physics', name='Shelf width', value=g['W'], unit='m', target='>= 4.0', passed=g['W'] >= 4.0, basis='solved from cut-fill balance'),
     dict(id='C-05', goal='physics', name='Coir service life against years for vegetation to reach design erosion resistance', value=P['coir_life_yr'] - 3, unit='years of margin', target='>= 1', passed=P['coir_life_yr'] - 3 >= 1, basis='A-23 against A-18 (design rate from year 3)'),
     dict(id='C-06', goal='physics', name='Hydraulic loading on outfall wetland pockets', value=k['pocket_q_m_yr'], unit='m/year', target='<= 25', passed=k['pocket_q_m_yr'] <= 25, basis='treated drain volume over pocket area'),
     dict(id='C-07', goal='space', name='Turf land converted', value=k['land_take_ha'], unit='ha', target='reported; no limit in brief', passed=None, basis='16.4 m strip on Type A, 6.2 m on Type B, 3.2 m on Type C'),
     dict(id='C-08', goal='space', name='Spacing of public access edges', value=P['shoreline_m'] / (P['frac_C'] * P['shoreline_m'] / 20.0), unit='m', target='<= 250', passed=P['shoreline_m'] / (P['frac_C'] * P['shoreline_m'] / 20.0) <= 250, basis='46 access nodes of 20 m each'),
    ]

    results = dict(
        title='Garden lake shoreline - habitat system', period=PERIOD, years=C.YEARS, parameters=P,
        derived=dict(shoreline_development_index=sdi, mean_lake_width_m=P['lake_area_ha'] * 1e4 / (P['shoreline_m'] / 2), wave_height_m=Hs),
        geometry=g, baseline=base, kpi=k, lake=res['lake'], series=res['series'], counts=res['counts'],
        withoutProject=dict(erosion_t=nop['kpi']['erosion_t'], ext_tp_kg=nop['kpi']['ext_tp_kg'], tp_ug_l=nop['kpi']['tp_ug_l'],
                            land_lost_ha=P['recession_m_yr'] * P['shoreline_m'] / 1e4 * C.NY),
        options=opts, sensitivity=sens, balances=bal, checks=checks)
    json.dump(results, open(os.path.join(HERE, 'results.json'), 'w'), indent=1)

    # ---- graph.json -------------------------------------------------------------------------
    inside = lambda t: C.TWINS[t][3]
    twins = [{
        '$dtId': BID, '$metadata': {'$model': 'dtmi:com:example:SpatiotemporalBoundary;2'},
        'spaceExtent': 'Public garden lakes (24 ha) and their shoreline corridor: 9.2 km of bank with the strip of land reworked by the design (about 16 m wide on Type A reaches)',
        'period': PERIOD, 'isEnvironment': True,
        'stockIds': {s['id']: True for s in book.stocks.values() if inside(s['twin'])},
        'flowIds': {f['id']: True for f in book.flows.values() if inside(f['source']) or inside(f['target'])},
        'boundarySystemDefinition': {'habitat': {'flowUnit': C.UNITS['habitat'][0], 'stockUnit': C.UNITS['habitat'][1], 'flowToStockFactor': FACTOR}},
    }]
    for t, (role, name, disp, ins, parent) in C.TWINS.items():
        tw = {'$dtId': C.PFX + t, '$metadata': {'$model': MODEL % role}, 'name': name, 'displayName': disp,
              'system': C.TWIN_SYSTEM.get(t, 'habitat')}
        st = {s['id']: {'quantityName': s['quantityName'], 'displayName': s['displayName'], 'opening': s['opening'],
                        'closing': s['closing'], 'unit': C.UNITS[s['system']][1]} for s in book.stocks.values() if s['twin'] == t}
        if st: tw['stock'] = st
        twins.append(tw)
    rels = [{'$relationshipId': C.PFX + 'site-boundedBy', '$sourceId': C.PFX + 'site', '$targetId': BID, '$relationshipName': 'boundedBy'}]
    for t, meta in C.TWINS.items():
        if meta[4]:
            rels.append({'$relationshipId': '%s%s-contains-%s' % (C.PFX, meta[4], t), '$sourceId': C.PFX + meta[4], '$targetId': C.PFX + t, '$relationshipName': 'spatiallyContains'})
    groups = {}
    for f in book.flows.values():
        groups.setdefault((f['source'], f['target'], f['system']), []).append(f)
    for (s, t, sysn), fl in groups.items():
        rels.append({'$relationshipId': '%sflow-%s-%s-%s' % (C.PFX, sysn, s, t), '$sourceId': C.PFX + s, '$targetId': C.PFX + t,
                     '$relationshipName': 'flowsTo',
                     'name': '%s: %s to %s' % (sysn, C.TWINS[s][2], C.TWINS[t][2]), 'system': sysn,
                     'flow': {f['id']: {'quantityName': f['quantityName'], 'displayName': f['displayName'],
                                        'value': sum(f['series']) / FACTOR, 'unit': C.UNITS[sysn][0]} for f in fl}})
    for x in book.exch.values():
        rels.append({'$relationshipId': C.PFX + x['id'], '$sourceId': BID, '$targetId': C.PFX + x['twin'], '$relationshipName': 'boundaryExchange',
                     'direction': x['direction'], 'system': x['system'], 'quantityName': x['quantityName'], 'displayName': x['displayName'],
                     'value': sum(x['series']) / FACTOR, 'unit': C.UNITS[x['system']][0]})
    model = json.load(open(os.path.join(HERE, 'model.json')))
    graph = {'digitalTwinsFileInfo': {'fileVersion': '1.0.0'}, 'digitalTwinsModels': model,
             'digitalTwinsGraph': {'digitalTwins': twins, 'relationships': rels}}
    json.dump(graph, open(os.path.join(HERE, 'graph.json'), 'w'), indent=1)

    # ---- ledger.json ------------------------------------------------------------------------
    def val(keys):
        if not keys: return None
        return {kk.strip(): P[kk.strip()] for kk in keys.split(',')}
    ledger = dict(
        title='Garden lake shoreline - habitat system: quantity ledger',
        boundary=dict(id=BID, period=PERIOD, openingTime='2027-01-01', closingTime='2036-12-31', years=C.YEARS),
        conventions=dict(
            flowValue='Graph flow and exchange values are mean annual rates over the 10-year period. periodTotal = meanAnnual x 10. Stock change over the period = sum of period totals in, less out.',
            phasing='One third of every shoreline type is built at the end of 2027, 2028 and 2029 and planted the following spring. A reach counts as untreated for the whole of its construction year.',
            finalYear='finalYear is the 2036 rate, when every reach is at least 7 years old; KPIs compare it with the pre-project baseline.'),
        requestedSystem={'habitat': dict(flowUnit='ha/year', stockUnit='ha', flowToStockFactor=FACTOR)},
        systemUnits={s: dict(flowUnit=u[0], stockUnit=u[1], flowToStockFactor=FACTOR) for s, u in C.UNITS.items() if s != 'habitat'},
        unitMappings=['Soil is dry mass; 1 m3 of bank soil or placed fill = 1.4 t (A-05).',
                      'Phosphorus moves with soil at 0.6 kg/t (topsoil), 0.3 kg/t (subsoil), 0.45 kg/t (lift blend) and 0.356 kg/t (whole 1.6 m bank face).',
                      'Runoff carries 80 g of suspended solids and 0.30 g of P per m3 (A-10).',
                      'Habitat is plan area. 1 m of Type A shoreline = 10 m2 buffer + 6.4 m2 slope + %.1f m2 shelf + 5 m2 aquatic bed.' % g['W']],
        inputs=[dict(id=i, kind=kind, parameters=val(keys), statement=st, basis=b) for i, kind, keys, st, b in ASSUMPTIONS],
        twins={C.PFX + t: dict(role=m[0], name=m[1], insideBoundary=m[3], status='existing' if t in ('turf', 'lake', 'catch', 'yard', 'down', 'site') else ('supplier or receiver' if not m[3] else 'proposed')) for t, m in C.TWINS.items()},
        stocks={s['id']: dict(twin=C.PFX + s['twin'], system=s['system'], quantityName=s['quantityName'], unit=C.UNITS[s['system']][1],
                              opening=s['opening'], closing=s['closing'], openingTime='2027-01-01', closingTime='2036-12-31',
                              endOfYear=s['series'], insideBoundary=inside(s['twin']), basis=s['basis']) for s in book.stocks.values()},
        flows={f['id']: dict(source=C.PFX + f['source'], target=C.PFX + f['target'], system=f['system'], quantityName=f['quantityName'],
                             unit=C.UNITS[f['system']][0], meanAnnual=sum(f['series']) / FACTOR, periodTotal=sum(f['series']),
                             periodTotalUnit=C.UNITS[f['system']][1], annual=f['series'], finalYear=f['series'][-1],
                             boundaryStatus='internal' if inside(f['source']) and inside(f['target']) else ('import' if inside(f['target']) else 'export'),
                             basis=f['basis']) for f in book.flows.values()},
        exchanges={C.PFX + x['id']: dict(twin=C.PFX + x['twin'], direction=x['direction'], system=x['system'], quantityName=x['quantityName'],
                                         unit=C.UNITS[x['system']][0], meanAnnual=sum(x['series']) / FACTOR, periodTotal=sum(x['series']),
                                         annual=x['series'], finalYear=x['series'][-1], basis=x['basis']) for x in book.exch.values()},
        internalTransfers=[
            dict(id='I-soil-lake-settling', twin=C.PFX + 'lake', system='soil', fromStock='S-soil-lake-suspended', toStock='S-soil-lake-bed', unit='t/year', annual=res['lake']['ss_settle'], periodTotal=sum(res['lake']['ss_settle']), basis='A-13'),
            dict(id='I-p-lake-settling', twin=C.PFX + 'lake', system='phosphorus', fromStock='S-p-lake-water', toStock='S-p-lake-bed', unit='kg/year', annual=res['lake']['p_settle'], periodTotal=sum(res['lake']['p_settle']), basis='A-12')],
        baseline=dict(description='Pre-project steady state: all 9.2 km untreated', bankErosion_t_per_year=base['erosion_t'],
                      externalSediment_t_per_year=base['ext_ss_t'], externalPhosphorus_kg_per_year=base['ext_tp_kg'],
                      phosphorusBySource_kg_per_year=k['tp_load_parts_base'], lakeOutflow_m3_per_year=base['q_out'],
                      residenceTime_years=base['residence_yr'], equilibriumTP_ug_per_L=base['tp_ug_l'], equilibriumTSS_mg_per_L=base['tss_mg_l'],
                      landLostToRecession_ha_per_year=P['recession_m_yr'] * P['shoreline_m'] / 1e4),
        finalYear2036=dict(bankErosion_t_per_year=k['erosion_t'][-1], externalSediment_t_per_year=k['ext_ss_t'][-1],
                           externalPhosphorus_kg_per_year=k['ext_tp_kg'][-1], phosphorusBySource_kg_per_year=k['tp_load_parts_final'],
                           equilibriumTP_ug_per_L=k['tp_final'], equilibriumTSS_mg_per_L=k['tss_final']),
        capacities=[
            dict(asset=C.PFX + 'lake', quantity='Lake volume at normal water level', opening=base['V0'], closing=res['lake']['V'][-1], unit='m3'),
            dict(asset=C.PFX + 'shelf', quantity='Shelf width / length / edge depth', value=[g['W'], g['LA'], P['shelf_edge_depth_m']], unit='m'),
            dict(asset=C.PFX + 'pocket', quantity='Hydraulic loading at full build', value=k['pocket_q_m_yr'], unit='m/year'),
            dict(asset=C.PFX + 'slope', quantity='Regraded slope (horizontal : vertical) / footprint width', value=[P['slope_A'], g['wA']], unit='-, m'),
            dict(asset=C.PFX + 'shelf', quantity='Coir-log toe wave limit / estimated design wave', value=[P['coir_wave_limit_m'], Hs], unit='m')],
        billOfQuantities=dict(
            lengths_m=dict(typeA=g['LA'], typeB=g['LB'], typeC=g['LC']),
            areas_ha=g['area'], excavation_m3=g['excav_total'], shelfFill_m3=g['shelf_fill_total'], pocketFill_m3=g['pocket_fill'],
            topsoilToReuse_m3=g['top_surplus'], subsoilToReuse_m3=g['sub_surplus'], plants=res['counts']['plants'],
            seed_kg=res['counts']['seed_kg'], stone_t=res['counts']['stone_t'], coir_t=res['counts']['coir_t'],
            logClusters=res['counts']['log_clusters'], spawningBeds=res['counts']['spawning_beds']),
        kpis=checks,
        unresolved=[dict(id=i, asset=C.PFX + a, direction=d, system=s, quantity=q, unit=u, reason=r) for i, a, d, s, q, u, r in UNRESOLVED],
        incompleteBalances=['Lake phosphorus balance: waterfowl (U-01) and internal loading (U-02) are missing, so in-lake concentrations are indicative.',
                            'Lake water balance: groundwater exchange (U-04) is missing; the outlet flow is a closure term, not an independent check.',
                            'Corridor-land phosphorus: legacy soil P, fertiliser and mown-biomass P (U-05, U-06) are missing.'],
        schemaLimitations=SCHEMA_LIMITS,
    )
    json.dump(ledger, open(os.path.join(HERE, 'ledger.json'), 'w'), indent=1)
    print('wrote results.json, graph.json, ledger.json:', len(twins), 'twins,', len(rels), 'relationships,', len(book.stocks), 'stocks,', len(book.flows), 'flows,', len(book.exch), 'exchanges')
    nb = [b for b in bal if not b['passed']]
    print('balance rows:', len(bal), 'failed:', len(nb))
    for c in checks: print(' ', c['id'], c['name'], round(c['value'], 4), c['unit'], c['target'], c['passed'])

if __name__ == '__main__':
    main()
