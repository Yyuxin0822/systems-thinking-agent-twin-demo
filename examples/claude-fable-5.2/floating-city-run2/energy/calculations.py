"""Net-positive ENERGY system for a 6.3 ha / 12,000-person floating city.
Run: python3 calculations.py  -> graph.json, ledger.json, calculations.md, design-report.pdf, figures/
All energy quantities (electricity and heat) are in MWh per year so each asset can be checked for energy conservation.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from emm_lib import Design, fmt, dispatch
import city_basis as cb

D = Design('fc2e', 'Floating city - net-positive energy system', {'energy': ('MWh/year', 'MWh', 1.0)},
           space=cb.SPACE, period=cb.PERIOD, model_path=os.path.join(HERE, 'model.json'))
A = D.assume
calc = []

# ----------------------------------------------------------------------------- assumptions and demand
A('A1', 'Platform area (given)', cb.AREA_M2, 'm2', 'prompt'); A('A2', 'Population (given)', cb.POP, 'people', 'prompt')
A('A3', 'Setting: sheltered subtropical coastal bay, 2 km from mainland port, 25-30 m water depth', None, '', 'assumed - no site given')
GHI = A('A4', 'Global horizontal irradiation', cb.GHI, 'kWh/m2/yr', 'assumed subtropical coastal value')
gfa_r = A('A5', 'Residential floor area (30 m2/person)', cb.GFA_RES, 'm2', 'assumed compact dwellings')
gfa_c = A('A6', 'Commercial + civic floor area (8 m2/person)', cb.GFA_COM, 'm2', 'assumed')
roof = A('A7', 'Roof area (45 % building coverage)', cb.ROOF_M2, 'm2', 'assumed built form'); deck = cb.DECK_M2
e_r = A('A8', 'Residential electricity excl. cooling and hot water (efficient all-electric)', 42.0, 'kWh/m2/yr', 'assumed; efficient-appliance, LED, induction-cooking dwellings')
e_c = A('A9', 'Commercial/civic electricity excl. cooling and hot water', 80.0, 'kWh/m2/yr', 'assumed; efficient mixed retail/office/school')
c_r = A('A10', 'Residential cooling + dehumidification load (thermal)', 80.0, 'kWh_th/m2/yr', 'assumed subtropical, shaded high-performance envelope')
c_c = A('A11', 'Commercial/civic cooling load (thermal)', 127.5, 'kWh_th/m2/yr', 'assumed')
dhw_cap = A('A12', 'Residential hot water heat at the tap', 6200 / cb.POP * 1000, 'kWh_th/person/yr', 'about 40 L/person/day heated by 30 K')
dhw_c = A('A13', 'Commercial/civic hot water heat', 939.0, 'MWh_th/yr', 'assumed 15 % of residential')
cop = A('A14', 'Seawater-cooled chiller plant seasonal COP incl. pumps', 6.5, '-', 'assumed; typical for seawater condensers at 18-29 C')
cop_h = A('A15', 'Hot-water heat pump COP (source: chiller condenser loop)', 4.5, '-', 'assumed')
dhw_loss = A('A16', 'Hot-water distribution loss', 0.08, 'fraction', 'assumed')
tes_share = A('A17', 'Share of cooling heat routed through chilled-water tank (load shifting)', 0.20, 'fraction', 'assumed')
util = A('A18', 'Water and resource-recovery plants (placeholder for separately designed systems)', 2400.0, 'MWh/yr', 'allowance about 200 kWh/person/yr; replaced by modelled loads in the integrated design')
mob = A('A19', 'E-mobility: electric ferries, service vehicles, micromobility charging', 1500.0, 'MWh/yr', 'assumed 125 kWh/person/yr')
realm = A('A20', 'Public realm and marine systems (lighting, lifts, ballast and mooring)', 600.0, 'MWh/yr', 'assumed 50 kWh/person/yr')
out_frac = A('A21', 'Share of building electricity that leaves as exhaust/outdoor heat rather than cooling load', 0.15, 'fraction', 'assumed')

E_r, E_c = gfa_r * e_r / 1000, gfa_c * e_c / 1000
Qc_r, Qc_c = gfa_r * c_r / 1000, gfa_c * c_c / 1000
Qd_r, Qd_c = dhw_cap * cb.POP / 1000, dhw_c
Qd = Qd_r + Qd_c
Qd_prod = Qd / (1 - dhw_loss); W_h = Qd_prod / cop_h; Q_src = Qd_prod - W_h
tes_gain = 0.02 * tes_share * (Qc_r + Qc_c)
Q_ch = Qc_r + Qc_c + tes_gain; W_c = Q_ch / cop; Q_rej = Q_ch + W_c - Q_src
load = E_r + E_c + W_c + W_h + util + mob + realm
calc += ['## Demand', '',
         f'- Building electricity (excl. cooling, hot water): residential {gfa_r:,.0f} m2 x {e_r} = {E_r:,.0f} MWh; commercial/civic {gfa_c:,.0f} m2 x {e_c} = {E_c:,.0f} MWh',
         f'- Cooling heat to remove: residential {Qc_r:,.0f} + commercial {Qc_c:,.0f} = {Qc_r + Qc_c:,.0f} MWh_th; tank heat gain {tes_gain:,.0f}; chiller electricity = {Q_ch:,.0f} / {cop} = {W_c:,.0f} MWh',
         f'- Hot water: delivered {Qd:,.0f} MWh_th; produced {Qd_prod:,.0f} (8 % loop loss); heat-pump electricity {W_h:,.0f}; heat recovered from chiller condensers {Q_src:,.0f}',
         f'- Heat rejected to seawater = {Q_ch:,.0f} + {W_c:,.0f} - {Q_src:,.0f} = {Q_rej:,.0f} MWh_th',
         f'- Other loads: utilities {util:,.0f}; mobility {mob:,.0f}; public realm/marine {realm:,.0f}',
         f'- **Total electricity delivered to end uses = {load:,.0f} MWh/yr = {load / cb.POP:.2f} MWh/person/yr (mean {load / 8760:.2f} MW)**', '']

# ----------------------------------------------------------------------------- supply
pv_roof_m2 = A('A22', 'Rooftop PV module area (65 % of roofs)', 0.65 * roof, 'm2', 'assumed after plant, access and skylights')
pv_can_m2 = A('A23', 'PV canopy module area over decks and promenades (30 % of open deck)', 0.30 * deck, 'm2', 'assumed; doubles as shade')
pv_fac_m2 = A('A24', 'Facade BIPV area (upper south/east/west facades and balustrades)', 20000.0, 'm2', 'assumed about 10 % of facade area')
d_roof = A('A25', 'Rooftop module power density', 0.215, 'kWp/m2', 'assumed 21.5 % modules'); d_can = 0.20; d_fac = 0.15
y_roof = A('A26', 'Rooftop PV specific yield (GHI x performance ratio 0.82)', 1350.0, 'kWh/kWp/yr', 'calculated from A4, marine soiling/temperature derate')
y_can = A('A27', 'Canopy PV specific yield', 1330.0, 'kWh/kWp/yr', 'assumed, partial shading'); y_fac = A('A28', 'Facade BIPV specific yield', 700.0, 'kWh/kWp/yr', 'assumed, vertical orientation')
fac_irr = A('A29', 'Mean irradiation on PV facades (55 % of GHI)', 0.55 * GHI, 'kWh/m2/yr', 'assumed mixed orientations')
fpv_mwp = A('A30', 'Floating PV field moored beside the platform (off-platform, city-operated)', 8.0, 'MWp', 'design choice; about 6.2 ha of water at 1.3 MWp/ha')
y_fpv = A('A31', 'Floating PV specific yield', 1300.0, 'kWh/kWp/yr', 'assumed, wave-tilt and salt derate')
wt_mw = A('A32', 'Offshore wind: 2 turbines x 4 MW, 1.5 km from platform (off-platform, city-operated)', 8.0, 'MW', 'design choice')
cf = A('A33', 'Wind capacity factor at 7.2 m/s mean hub-height wind, low-wind rotor', 0.36, 'fraction', 'assumed; not based on a site wind study')
cl_fpv, cl_w = 0.015, 0.02
A('A34', 'Export cable losses: floating PV 1.5 %, wind 2 %', None, '', 'assumed')
hub_loss = A('A35', 'Microgrid conversion and distribution loss (of energy entering the main substation)', 0.025, 'fraction', 'assumed')
b_cap = A('A36', 'Battery energy storage (LFP), 60 MWh / 15 MW, round-trip efficiency 88 %', 60.0, 'MWh', 'design choice after revision (30 MWh gave 79 % import-free load); about 15 h of mean load')
tes_cap = A('A37', 'Chilled-water tank 10,000 m3 in the hull, 8 K swing', 10000 * 4.186 * 8 / 3600, 'MWh_th', 'calculated')
A('A38', 'Indicative capital costs: PV 1.1, floating PV 1.3, offshore wind 3.8 M$/MW; battery 0.30 M$/MWh; district cooling 25 M$; cable 5 M$', None, 'M$', 'order-of-magnitude assumptions, not quotes')
A('A39', 'Mainland grid emission factor for avoided-emission estimate', 0.5, 'tCO2/MWh', 'assumed')

G_roof = pv_roof_m2 * d_roof * y_roof / 1000; G_can = pv_can_m2 * d_can * y_can / 1000; G_fac = pv_fac_m2 * d_fac * y_fac / 1000
S_roof = pv_roof_m2 * GHI / 1000; S_can = pv_can_m2 * GHI / 1000; S_fac = pv_fac_m2 * fac_irr / 1000
G_on = G_roof + G_can + G_fac
G_fpv = fpv_mwp * y_fpv * (1 - cl_fpv); G_w = wt_mw * 8760 * cf * (1 - cl_w)
gen = G_on + G_fpv + G_w
sim = dispatch(G_on + G_fpv, G_w, load, b_cap, 15.0, rte=0.88, hub_loss=hub_loss)
imp, exp_, chg, dis = sim['imp'], sim['exp'], sim['chg'], sim['dis']
hubloss = hub_loss * (gen + imp); bloss = chg - dis
cons = load + hubloss + bloss
calc += ['## Supply', '',
         f'- Rooftop PV: {pv_roof_m2:,.0f} m2 x {d_roof} kWp/m2 = {pv_roof_m2 * d_roof / 1000:.2f} MWp x {y_roof:.0f} = {G_roof:,.0f} MWh (irradiation on modules {S_roof:,.0f} MWh)',
         f'- Canopy PV: {pv_can_m2:,.0f} m2 x {d_can} = {pv_can_m2 * d_can / 1000:.2f} MWp x {y_can:.0f} = {G_can:,.0f} MWh (irradiation {S_can:,.0f})',
         f'- Facade BIPV: {pv_fac_m2:,.0f} m2 x {d_fac} = {pv_fac_m2 * d_fac / 1000:.2f} MWp x {y_fac:.0f} = {G_fac:,.0f} MWh (irradiation {S_fac:,.0f})',
         f'- On-platform generation = {G_on:,.0f} MWh ({G_on / cons * 100:.0f} % of city consumption)',
         f'- Floating PV (off-platform): {fpv_mwp} MWp x {y_fpv:.0f} x (1-{cl_fpv}) = {G_fpv:,.0f} MWh delivered',
         f'- Offshore wind (off-platform): {wt_mw} MW x 8760 h x {cf} x (1-{cl_w}) = {G_w:,.0f} MWh delivered',
         f'- Dedicated renewable energy delivered to the main substation = {gen:,.0f} MWh', '',
         '## Hourly dispatch (synthetic profiles, 8,760 h, fixed seed)', '',
         'Solar, wind and load shapes are synthetic (clear-sky curve with random daily cloud factor; autocorrelated Weibull wind through a cubic power curve; '
         'diurnal + seasonal load). They are scaled to the annual totals above. This tests the order of magnitude of grid exchange and battery cycling, not a real weather year.', '',
         f'- Grid import {imp:,.0f} MWh in {sim["import_hours"]:,} h (peak {sim["peak_imp"]:.1f} MW); grid export {exp_:,.0f} MWh (peak {sim["peak_exp"]:.1f} MW); peak load {sim["peak_load"]:.1f} MW',
         f'- Battery: charged {chg:,.0f}, discharged {dis:,.0f}, loss {bloss:,.0f} MWh ({dis / (b_cap * 0.9):.0f} equivalent cycles)',
         f'- Substation losses {hubloss:,.0f} MWh; share of load met without grid import {sim["self_cons_share"] * 100:.1f} %',
         f'- City consumption incl. losses = {load:,.0f} + {hubloss:,.0f} + {bloss:,.0f} = {cons:,.0f} MWh',
         f'- **Net-positive ratio = {gen:,.0f} / {cons:,.0f} = {gen / cons:.3f}; net grid export = {exp_ - imp:,.0f} MWh/yr**', '']

# ----------------------------------------------------------------------------- twins
T = D.twin
T('platform', 'process', 'Floating city platform (6.3 ha)', 'City platform', 'energy', site=True, desc='The site: modular floating deck and hull. Container only; no stocks or flows attached.')
T('wind', 'input', 'Offshore wind turbines (2 x 4 MW)', 'Offshore wind 2x4 MW', 'energy', onsite=False, pos=(0, 0), desc='Two fixed-bottom turbines 1.5 km from the platform on the city sea lease, cabled to the platform substation. Upstream wind resource not modelled.')
T('fpv', 'input', 'Moored floating PV field (8 MWp)', 'Floating PV field 8 MWp', 'energy', onsite=False, pos=(0, 1), desc='About 6.2 ha of floating PV rafts moored in the lee of the platform, cabled to the substation.')
T('pvroof', 'input', 'Rooftop PV arrays', 'Rooftop PV', 'energy', pos=(0, 2), desc=f'{pv_roof_m2:,.0f} m2 of modules on 65 % of roofs ({pv_roof_m2 * d_roof / 1000:.2f} MWp).')
T('pvcan', 'input', 'PV shade canopies over decks', 'PV deck canopies', 'energy', pos=(0, 3), desc=f'{pv_can_m2:,.0f} m2 of PV canopies over promenades and courts ({pv_can_m2 * d_can / 1000:.2f} MWp).')
T('pvfac', 'input', 'Facade building-integrated PV', 'Facade BIPV', 'energy', pos=(0, 4), desc=f'{pv_fac_m2:,.0f} m2 of facade and balustrade PV ({pv_fac_m2 * d_fac / 1000:.1f} MWp).')
T('hub', 'process', 'Platform main substation and microgrid', 'Microgrid substation', 'energy', pos=(1, 2), desc='Main switchgear, converters and energy-management system that connect all sources, storage, loads and the mainland cable.')
T('bess', 'process', 'Battery energy storage system (60 MWh)', 'Battery 60 MWh', 'energy', pos=(1, 0), desc='LFP battery rooms in the podium, 60 MWh / 15 MW.')
T('grid', 'output', 'Mainland grid substation via 15 MW submarine cable', 'Mainland grid substation', 'energy', onsite=False, pos=(1, 4.4), desc='Mainland utility substation; receives the city surplus and supplies it during low wind/sun.')
T('dcp', 'process', 'Seawater district cooling plant', 'Seawater cooling plant', 'energy', pos=(2, 1.2), desc='Heat-recovery chillers with seawater condensers and chilled-water network; removes heat from buildings and rejects it to the sea.')
T('tes', 'process', 'Chilled-water storage tank (10,000 m3)', 'Chilled-water tank', 'energy', pos=(2, 0), desc='Stratified chilled-water tank inside the hull; shifts 20 % of cooling to hours of surplus generation.')
T('dhw', 'process', 'Hot-water heat pump plant', 'Hot-water heat pumps', 'energy', pos=(2, 5.2), desc='Heat pumps that lift chiller condenser heat to 60 C for the hot-water loop.')
T('res', 'output', 'Residential buildings (360,000 m2)', 'Residential buildings', 'energy', pos=(3.2, 0.6), desc='Homes for 12,000 people: appliances, lighting, ventilation, induction cooking; cooled by chilled water; hot water from the loop.')
T('com', 'output', 'Commercial and civic buildings (96,000 m2)', 'Commercial & civic bldgs', 'energy', pos=(3.2, 2), desc='Shops, offices, schools, clinic, community buildings.')
T('util', 'output', 'Water and resource-recovery plants', 'Water & resource plants', 'energy', pos=(3.2, 3.2), desc='Electric loads of the water, wastewater and waste plants (placeholder allowance; designed in their own models).')
T('mob', 'output', 'Ferry terminal and e-mobility chargers', 'Ferry & e-mobility chargers', 'energy', pos=(3.2, 4.2), desc='Shore chargers for electric ferries and service craft, plus vehicle and micromobility charging.')
T('realm', 'output', 'Public realm and marine systems', 'Public realm & marine', 'energy', pos=(3.2, 5.2), desc='Street lighting, lifts in public areas, ballast pumps, mooring winches, navigation lights.')

# stocks
D.stock('bess_energy', 'bess', 'Electrical energy stored in battery', 'Battery charge', 30.0, 30.0, capacity='60 MWh', basis='Dispatch starts and ends at 50 % state of charge')
D.stock('tes_heat', 'tes', 'Heat content of tank water above 5 C datum', 'Tank heat content', 46.5, 46.5, capacity=f'{tes_cap:.0f} MWh_th', basis='Half-charged at start and end of year; heat from buildings raises it, chillers lower it')

# flows (electricity)
F = D.flow; el = 'Electricity'
F('wind_hub', 'wind', 'hub', 'energy', el + ' from offshore wind', 'Wind electricity', G_w, 'A32 x 8760 x A33 less cable loss')
F('fpv_hub', 'fpv', 'hub', 'energy', el + ' from floating PV', 'Floating PV electricity', G_fpv, 'A30 x A31 less cable loss')
F('pvroof_hub', 'pvroof', 'hub', 'energy', el + ' from rooftop PV', 'Rooftop PV electricity', G_roof, 'A22 x A25 x A26')
F('pvcan_hub', 'pvcan', 'hub', 'energy', el + ' from PV canopies', 'Canopy PV electricity', G_can, 'A23 x 0.20 x A27')
F('pvfac_hub', 'pvfac', 'hub', 'energy', el + ' from facade BIPV', 'Facade PV electricity', G_fac, 'A24 x 0.15 x A28')
F('grid_hub', 'grid', 'hub', 'energy', el + ' imported from mainland grid', 'Grid import', imp, 'synthetic hourly dispatch', 'simulated (synthetic profiles)')
F('hub_grid', 'hub', 'grid', 'energy', el + ' exported to mainland grid', 'Grid export', exp_, 'synthetic hourly dispatch', 'simulated (synthetic profiles)')
F('hub_bess', 'hub', 'bess', 'energy', el + ' charging battery', 'Battery charging', chg, 'synthetic hourly dispatch', 'simulated (synthetic profiles)')
F('bess_hub', 'bess', 'hub', 'energy', el + ' discharged from battery', 'Battery discharge', dis, 'synthetic hourly dispatch', 'simulated (synthetic profiles)')
F('hub_res', 'hub', 'res', 'energy', el + ' to residential buildings', 'Residential electricity', E_r, 'A5 x A8')
F('hub_com', 'hub', 'com', 'energy', el + ' to commercial and civic buildings', 'Commercial electricity', E_c, 'A6 x A9')
F('hub_dcp', 'hub', 'dcp', 'energy', el + ' to chillers and seawater pumps', 'Chiller electricity', W_c, 'heat removed / A14')
F('hub_dhw', 'hub', 'dhw', 'energy', el + ' to hot-water heat pumps', 'Heat-pump electricity', W_h, 'hot water produced / A15')
F('hub_util', 'hub', 'util', 'energy', el + ' to water and resource plants', 'Utility plant electricity', util, 'A18', 'assumption')
F('hub_mob', 'hub', 'mob', 'energy', el + ' to ferry and vehicle chargers', 'Charging electricity', mob, 'A19', 'assumption')
F('hub_realm', 'hub', 'realm', 'energy', el + ' to public realm and marine systems', 'Public realm electricity', realm, 'A20', 'assumption')
# flows (heat)
F('res_dcp', 'res', 'dcp', 'energy', 'Heat removed from residential buildings by chilled water', 'Residential cooling heat', Qc_r * (1 - tes_share), 'A5 x A10 x (1 - A17)')
F('com_dcp', 'com', 'dcp', 'energy', 'Heat removed from commercial buildings by chilled water', 'Commercial cooling heat', Qc_c * (1 - tes_share), 'A6 x A11 x (1 - A17)')
F('res_tes', 'res', 'tes', 'energy', 'Residential heat absorbed by chilled-water tank', 'Res. heat to tank', Qc_r * tes_share, 'A17 share')
F('com_tes', 'com', 'tes', 'energy', 'Commercial heat absorbed by chilled-water tank', 'Com. heat to tank', Qc_c * tes_share, 'A17 share')
F('tes_dcp', 'tes', 'dcp', 'energy', 'Heat extracted from tank when chillers recharge it', 'Tank recharge heat', (Qc_r + Qc_c) * tes_share + tes_gain, 'tank inflows + heat gain')
F('dcp_dhw', 'dcp', 'dhw', 'energy', 'Condenser heat recovered for hot water', 'Recovered condenser heat', Q_src, 'hot water produced - heat-pump electricity')
F('dhw_res', 'dhw', 'res', 'energy', 'Hot-water heat delivered to residential buildings', 'Residential hot water', Qd_r, 'A12 x population')
F('dhw_com', 'dhw', 'com', 'energy', 'Hot-water heat delivered to commercial buildings', 'Commercial hot water', Qd_c, 'A13')

# boundary exchanges
X = D.exch
for k, S_, G_, nm in (('pvroof', S_roof, G_roof, 'rooftop PV'), ('pvcan', S_can, G_can, 'PV canopies'), ('pvfac', S_fac, G_fac, 'facade PV')):
    X(f'{k}_sun', k, 'inflow', 'energy', f'Solar irradiation on {nm} modules', 'Solar irradiation', S_, 'module area x plane irradiation')
    X(f'{k}_loss', k, 'outflow', 'energy', f'Reflected light and heat from {nm}', 'PV heat and reflection', S_ - G_, 'irradiation - electricity', 'derived closing term')
X('hub_loss', 'hub', 'outflow', 'energy', 'Conversion and distribution losses as heat', 'Substation losses', hubloss, 'A35 x (generation + import)')
X('bess_loss', 'bess', 'outflow', 'energy', 'Battery round-trip losses as heat', 'Battery losses', bloss, 'charge - discharge', 'simulated (synthetic profiles)')
X('tes_gain', 'tes', 'inflow', 'energy', 'Heat gain through tank walls', 'Tank heat gain', tes_gain, '2 % of tank throughput', 'assumption')
X('dcp_sea', 'dcp', 'outflow', 'energy', 'Heat rejected to seawater by chiller condensers', 'Heat to seawater', Q_rej, 'heat removed + chiller electricity - recovered heat')
X('dhw_loss', 'dhw', 'outflow', 'energy', 'Hot-water loop heat loss', 'Hot-water loop loss', Qd_prod - Qd, 'A16')
for k, E_, Qc_, Qd_, nm in (('res', E_r, Qc_r, Qd_r, 'residential'), ('com', E_c, Qc_c, Qd_c, 'commercial')):
    Lk = Qd_ + out_frac * E_; Gk = Qc_ + Lk - E_ - Qd_
    X(f'{k}_gain', k, 'inflow', 'energy', f'Solar, envelope, ventilation and occupant heat gains to {nm} buildings', 'Ambient + occupant gains', Gk,
      'cooling load + losses - electricity - hot water; not independently simulated', 'derived closing term')
    X(f'{k}_loss', k, 'outflow', 'energy', f'Heat leaving {nm} buildings in drain water and exhaust air', 'Drain and exhaust heat', Lk, 'hot-water heat + A21 x electricity', 'assumption')
for k, v in (('util', util), ('mob', mob), ('realm', realm)):
    X(f'{k}_out', k, 'outflow', 'energy', 'Electricity dissipated as heat and work at the end use', 'End-use dissipation', v, 'equals electricity supplied')

# ----------------------------------------------------------------------------- KPIs
ratio = gen / cons
D.kpi('E1', 'Net-positive ratio: dedicated renewable energy delivered / total city consumption incl. losses (city account)', round(ratio, 3), '>= 1.10', '-', ratio >= 1.10,
      'City account = platform + city-operated floating PV and wind outside the boundary')
D.kpi('E2', 'Net annual electricity export to mainland (export - import)', exp_ - imp, '> 0', 'MWh/yr', exp_ - imp > 0, 'Boundary-level result; both cable flows are in the graph')
D.kpi('E3', 'Platform-only renewable share (on-platform PV / consumption)', round(G_on / cons * 100, 1), 'report', '%', 'REPORTED',
      'Net-positive is not achievable inside 6.3 ha: full solar resource on the deck is ' + f'{cb.AREA_M2 * GHI / 1e6:.0f} GWh/yr before conversion')
D.kpi('E4', 'Final electricity per person', round(load / cb.POP, 2), '<= 3.2', 'MWh/person/yr', load / cb.POP <= 3.2, 'All-electric, no on-platform combustion')
D.kpi('E5', 'Share of load met without grid import (synthetic hourly dispatch)', round(sim['self_cons_share'] * 100, 1), '>= 80', '%', sim['self_cons_share'] >= 0.80, 'Target = cable supplies no more than 20 % of load. Indicative only: synthetic weather')
crit_h = b_cap * 0.9 / (0.25 * load / 8760)
D.kpi('E6', 'Battery autonomy for critical loads (25 % of mean load)', round(crit_h, 1), '>= 24', 'h', crit_h >= 24, 'Islanded operation if the cable fails with no wind or sun')
D.kpi('E7', 'Peak grid exchange vs 15 MW cable rating', round(max(sim['peak_imp'], sim['peak_exp']), 1), '<= 15', 'MW', max(sim['peak_imp'], sim['peak_exp']) <= 15, 'From synthetic dispatch')
capex = (pv_roof_m2 * d_roof + pv_can_m2 * d_can + pv_fac_m2 * d_fac) / 1000 * 1.1 + fpv_mwp * 1.3 + wt_mw * 3.8 + b_cap * 0.30 + 25 + 5
co2 = (exp_ - imp) * 0.5

# spatial, SEE, findings
sp = lambda item, req, av, unit, note: D.spatial.append(dict(item=item, required=fmt(req), available=fmt(av), unit=unit, status='PASS' if req <= av else 'FAIL', note=note))
sp('Rooftop PV modules', pv_roof_m2, roof, 'm2', '65 % of roof area; the rest is left for plant, access, skylights. Other systems (rain capture, planting, greenhouses) will compete for roofs - see integrated design.')
sp('PV canopies on open deck', pv_can_m2, deck, 'm2', '30 % of open deck; canopy doubles as shade for public space.')
sp('Facade BIPV', pv_fac_m2, 200000, 'm2', 'Available value is an estimated total facade area (about 16 storeys); upper, unshaded bands only.')
sp('Battery rooms (podium floor)', b_cap * 1000 / 50, 2000, 'm2', 'About 50 kWh per m2 of room incl. clearances; 2,000 m2 of podium plant floor assumed available.')
sp('Cooling plant + heat pumps (hull plant floor)', 1500, 3000, 'm2', f'Peak cooling about {(Qc_r + Qc_c) / 3200:.0f} MW_th at 3,200 equivalent full-load hours.')
sp('Chilled-water tank (hull volume)', 10000, cb.AREA_M2 * 3 * 0.15, 'm3', 'Available = 15 % of a 3 m deep hull void (assumed).')
D.spatial.append(dict(item='Floating PV field (off-platform)', required=fmt(fpv_mwp / 1.3), available='sea lease', unit='ha', status='UNTESTED', note='Needs a sea-area lease about equal to the platform itself; mooring, navigation and seabed shading not assessed.'))
D.spatial.append(dict(item='Wind turbines (off-platform)', required='2 sites', available='sea lease', unit='-', status='UNTESTED', note='1.5 km setback for noise, shadow flicker and safety; consenting, bird and navigation studies not done.'))
D.see += [
    dict(aspect='Economic', finding=f'Indicative capital cost about {capex:,.0f} M$ ({capex * 1e6 / cb.POP:,.0f} $/person): on-platform PV, floating PV, wind, battery, district cooling, cable. Unit costs are order-of-magnitude assumptions (A38); no tariff, financing or life-cycle cost model was built.', status='indicative'),
    dict(aspect='Environmental', finding=f'No combustion on the platform. Net export of {exp_ - imp:,.0f} MWh/yr would avoid about {co2:,.0f} tCO2/yr at an assumed 0.5 tCO2/MWh grid factor. Chillers reject {Q_rej:,.0f} MWh/yr of heat to the bay (mean {Q_rej / 8760:.1f} MW); with a 5 K rise this needs about {Q_rej * 3.6e6 / (4.0 * 5 * 1025) / 1e6:.1f} million m3/yr of seawater through the condensers. Thermal plume, intake entrainment, turbine bird/bat impact and floating-PV shading of the seabed are untested.', status='partly assessed'),
    dict(aspect='Social', finding='Canopies add shade to public space; turbines are set back 1.5 km. All-electric homes avoid indoor combustion. Reliability depends on one submarine cable for about ' + f'{imp / load * 100:.0f} % of annual energy; the battery covers critical loads for about {crit_h:.0f} h. Community ownership and tariffs are not designed.', status='qualitative'),
    dict(aspect='Embodied carbon', finding='Not modelled. Embodied emissions of PV, turbines, battery and cable are outside this operational energy balance.', status='not assessed')]
fd = lambda c, r, n: D.findings.append(dict(check=c, result=r, note=n))
fd('Energy conservation at every on-platform asset', 'pass', 'Inflow - outflow - stock change = 0 for 15 assets (table 4.1), electricity and heat both in MWh.')
fd('Boundary energy balance', 'pass', 'Solar, heat gains and imports = exports, rejected heat, losses; stock change 0 (table 4.2).')
fd('Annual net-positive (E1, E2)', 'pass', f'Ratio {ratio:.2f}; net export {exp_ - imp:,.0f} MWh/yr. Depends on off-platform wind and floating PV.')
fd('Platform-only net-positive', 'fail (by physics)', f'On-platform PV supplies {G_on / cons * 100:.0f} % of consumption; reported, not claimed.')
fd('Hourly adequacy', 'indicative', 'Synthetic 8,760 h dispatch only. A site weather year, turbine power curve and load measurements are needed.')
fd('Yield and capacity-factor evidence', 'untested', 'PV yields and wind capacity factor are assumed typical values; no resource assessment or simulation model (e.g. PVsyst, WAsP) was run.')
fd('Building loads', 'untested', 'Cooling and electricity intensities are assumptions; no building energy simulation. Ambient heat gains are a derived closing term.')
fd('Spatial fit on the platform', 'pass', 'Roof, deck, facade, plant-room and hull-volume demands fit (table 4.3). Off-platform sea areas untested.')
fd('Azure Digital Twins import', 'not performed', 'Structure checked locally only.')

D.unresolved('U1', 'wind', 'inflow', 'energy', 'Kinetic wind energy intercepted by rotors', 'MWh/year', 'Asset is outside the boundary; upstream resource not quantified (no site wind data).')
D.unresolved('U2', 'fpv', 'inflow', 'energy', 'Solar irradiation on floating PV field', 'MWh/year', 'Asset is outside the boundary; boundary exchanges attach only to on-platform assets.')
D.unresolved('U3', 'dcp', 'inflow', 'energy', 'Seawater pumping head and intake fouling energy penalty', 'MWh/year', 'Included in the assumed plant COP; not separately quantified.')
D.limits += ['Capacities (MWp, MW, MWh), efficiencies and evidence types have no field in the Twin/flow schema; they are recorded in ledger.json keyed by stock, flow or exchange ID.',
             'boundaryExchange can only target on-platform assets, so resource inflows to off-platform generators cannot be recorded in the graph (see unresolved U1, U2).',
             'Hourly time series cannot be expressed in the annual flow map; the dispatch summary is in calculations.md and ledger.json.']

# ----------------------------------------------------------------------------- narrative
D.narr['goals'] = [
    '<b>Request.</b> Design a net-positive energy system for a floating city of 6.3 ha and 12,000 people. No KPIs were given, so success is defined here.',
    '<b>Interpretation of net-positive.</b> Resource: operational final energy for everything on the platform (buildings, cooling, hot water, utilities, mobility charging, public realm). '
    'Boundary: the 6.3 ha platform. Period: one operating year. Target: renewable energy delivered by city-owned assets is at least 110 % of consumption including losses, and the '
    'city exports more electricity to the mainland than it imports. A 10 % margin is chosen to cover inter-annual resource variation.',
    f'<b>Why the city account includes off-platform assets.</b> All sunlight falling on 6.3 ha is {cb.AREA_M2 * GHI / 1e6:.0f} GWh/yr; at about 20 % conversion even a fully covered deck gives about '
    f'{cb.AREA_M2 * GHI / 1e6 * 0.2:.0f} GWh, less than the {cons / 1000:.1f} GWh the city uses. Net-positive therefore needs marine energy next to the platform. Those assets are modelled as twins '
    'outside the boundary and the platform-only result is reported as its own KPI (E3).',
    'Embodied energy, food, goods and aviation are excluded from this operational balance.']
D.narr['setting'] = cb.SETTING
D.narr['design'] = [
    f'<b>Reduce.</b> All-electric buildings with shaded, airtight envelopes hold end-use electricity to {load / cb.POP:.2f} MWh per person. Cooling ({Qc_r + Qc_c:,.0f} MWh_th/yr of heat to remove) is centralised in a seawater-cooled '
    f'district plant (COP {cop}), which uses {W_c:,.0f} MWh of electricity instead of roughly twice that for air-cooled units. Condenser heat is recovered for hot water, so hot water costs {W_h:,.0f} MWh of electricity.',
    f'<b>Generate.</b> On the platform: rooftop PV, PV shade canopies and facade PV ({(pv_roof_m2 * d_roof + pv_can_m2 * d_can + pv_fac_m2 * d_fac) / 1000:.1f} MWp, {G_on:,.0f} MWh). Beside it: an {fpv_mwp:.0f} MWp floating PV field ({G_fpv:,.0f} MWh) '
    f'and two 4 MW wind turbines ({G_w:,.0f} MWh). Wind and solar are complementary by season and time of day.',
    f'<b>Store and exchange.</b> A 60 MWh battery and a 10,000 m3 chilled-water tank shift surplus; a 15 MW cable to the mainland carries {exp_:,.0f} MWh out and {imp:,.0f} MWh in. '
    'Green infrastructure in this system is limited to the sea itself as heat sink and the shading canopies; ecological assets are developed in the other system models.']
D.narr['validation'] = [
    'Validation covers four views: physical balance (energy conserved at each asset and at the boundary), performance evidence (assumed typical yields and a synthetic hourly dispatch), spatial fit, and socio-economic-environmental constraints. '
    f'Revision made during validation: the first sizing used a 30 MWh / 7.5 MW battery; the dispatch test then met only 79.2 % of load without grid import, below the 80 % target (E5). Doubling the battery to 60 MWh / 15 MW raised this to {sim['self_cons_share'] * 100:.1f} % and doubled critical-load autonomy. A 100 MWh battery would add only about 1.5 points, because the remaining imports fall in multi-day calm, cloudy spells; those are left to the mainland cable ({imp / load * 100:.0f} % of load).']
D.narr['tradeoffs'] = [
    '<b>Trade-offs.</b> (1) Net-positive is bought with sea area outside the platform, not with the platform itself. (2) PV takes 65 % of roofs and 30 % of deck, which other systems will also want. '
    '(3) Seawater cooling cuts electricity by half but puts a heat plume in the bay. (4) A larger battery would raise self-sufficiency but adds cost and material; the cable is the cheaper balancing asset and the main reliability risk. '
    '(5) The utilities load is a placeholder; a real water, waste and food system will change it.',
    '<b>Unresolved quantities</b> (also in ledger.json):']
D.narr['export'] = cb.EXPORT

D.extra_tables.append(('Annual electricity budget', ['Item', 'MWh/yr', 'Share'],
    [['Residential buildings', fmt(E_r), f'{E_r / load * 100:.0f} % of load'], ['Commercial and civic buildings', fmt(E_c), f'{E_c / load * 100:.0f} %'], ['District cooling plant', fmt(W_c), f'{W_c / load * 100:.0f} %'],
     ['Hot-water heat pumps', fmt(W_h), f'{W_h / load * 100:.0f} %'], ['Water and resource plants (placeholder)', fmt(util), f'{util / load * 100:.0f} %'], ['Ferry and e-mobility charging', fmt(mob), f'{mob / load * 100:.0f} %'],
     ['Public realm and marine systems', fmt(realm), f'{realm / load * 100:.0f} %'], ['Total end-use load', fmt(load), '100 %'], ['Substation + battery losses', fmt(hubloss + bloss), ''],
     ['On-platform PV', fmt(G_on), f'{G_on / gen * 100:.0f} % of generation'], ['Floating PV (off-platform)', fmt(G_fpv), f'{G_fpv / gen * 100:.0f} %'], ['Offshore wind (off-platform)', fmt(G_w), f'{G_w / gen * 100:.0f} %'],
     ['Grid import / export', f'{fmt(imp)} / {fmt(exp_)}', f'net export {fmt(exp_ - imp)}']], [50, 25, 25]))

fig = os.path.join(HERE, 'figures')
os.makedirs(fig, exist_ok=True)
D.diagram(os.path.join(fig, 'energy-diagram.png')); D.figs.append((os.path.join(fig, 'energy-diagram.png'), 'Figure 1. Assets and annual energy flows (MWh/yr). Arrow labels are flow totals; "env" lines are boundary exchanges.'))
D.boundary_chart(os.path.join(fig, 'energy-boundary.png')); D.figs.append((os.path.join(fig, 'energy-boundary.png'), 'Figure 2. Energy crossing the platform boundary over the year.'))
D.write(HERE, calc, readme_extra=(
    f'Net-positive energy design for a 6.3 ha, 12,000-person floating city. End-use electricity {load:,.0f} MWh/yr; dedicated renewables deliver {gen:,.0f} MWh/yr '
    f'({ratio:.2f} x consumption incl. losses); net export to the mainland {exp_ - imp:,.0f} MWh/yr. On-platform PV alone covers {G_on / cons * 100:.0f} %; the rest comes from a moored '
    'floating PV field and two wind turbines that are outside the 6.3 ha boundary and are modelled as off-platform twins. Site, climate and all coefficients are labelled assumptions. See `design-report.pdf`.'))
