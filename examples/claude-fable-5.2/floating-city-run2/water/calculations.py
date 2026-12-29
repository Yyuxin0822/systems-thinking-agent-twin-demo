"""Net-positive WATER system for a 6.3 ha / 12,000-person floating city.
Run: python3 calculations.py  -> graph.json, ledger.json, calculations.md, design-report.pdf, figures/
Water in m3 per year (stocks m3). Nitrogen (t N/yr) is tracked along the wastewater path as the water-quality check.
Electricity (MWh/yr) is a supporting dependency supplied by the city microgrid (designed in the energy model).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from emm_lib import Design, fmt
import city_basis as cb

D = Design('fc2w', 'Floating city - net-positive water system', {'water': ('m3/year', 'm3', 1.0)},
           other_units={'nitrogen': ('t N/year', 't N', 1.0), 'energy': ('MWh/year', 'MWh', 1.0)},
           space=cb.SPACE, period=cb.PERIOD, closure=[{'water': 1.0}, {'nitrogen': 1.0}], model_path=os.path.join(HERE, 'model.json'))
A = D.assume; calc = []; P = cb.POP; K = P * 365 / 1000   # m3/yr per L/person/day

A('A1', 'Platform area (given)', cb.AREA_M2, 'm2', 'prompt'); A('A2', 'Population (given)', P, 'people', 'prompt')
A('A3', 'Setting: sheltered subtropical coastal bay, 2 km from mainland port; seawater 35 g/L', None, '', 'assumed - no site given')
rain = A('A4', 'Annual rainfall', cb.RAIN_M, 'm/yr', 'assumed subtropical monsoon coast')
roof = A('A5', 'Roof area (45 % coverage), all plumbed to cisterns', cb.ROOF_M2, 'm2', 'assumed built form')
wet_m2 = A('A6', 'Polishing wetland in platform lagoon basins', 6000.0, 'm2', 'design choice; hydraulic loading about 0.1 m/day')
deck_pl = A('A7', 'Planted decks and bioretention planters draining to the reclaimed tank', 0.6 * cb.DECK_M2, 'm2', 'design choice, 60 % of open deck')
deck_un = cb.DECK_M2 - wet_m2 - deck_pl
rc_roof = A('A8', 'Roof runoff capture after first flush, evaporation and overflow', 0.85, 'fraction', 'assumed')
rc_deck = A('A9', 'Planted-deck runoff capture through bioretention', 0.75, 'fraction of rain', 'assumed')
pot_r = A('A10', 'Residential potable use (shower 35, taps 15, kitchen 12, dishwasher 8)', 70.0, 'L/person/day', 'assumed efficient fixtures')
np_r = A('A11', 'Residential non-potable use (toilets 18, laundry 17)', 35.0, 'L/person/day', 'assumed')
pot_c = A('A12', 'Commercial/civic potable use', 10.0, 'L/person/day', 'assumed'); np_c = A('A13', 'Commercial/civic non-potable use', 10.0, 'L/person/day', 'assumed')
irr = A('A14', 'Irrigation (12,000 m2 planting x 0.6 m) + deck washdown', 10200.0, 'm3/yr', 'assumed')
cons = A('A15', 'Consumptive loss in buildings (evaporation, drinking, cleaning)', 0.08, 'fraction of supply', 'assumed')
grey = A('A16', 'Greywater share of building wastewater (separate stacks)', 0.60, 'fraction', 'assumed')
leak = A('A17', 'Network leakage (potable and reclaimed)', 0.03, 'fraction of tank output', 'assumed; new pressure-managed network')
gw_rec = A('A18', 'Greywater membrane bioreactor recovery', 0.93, 'fraction', 'assumed'); bw_rec = A('A19', 'Blackwater anaerobic membrane bioreactor effluent share', 0.96, 'fraction', 'assumed')
cen = A('A20', 'Centrate share of sludge returned by dewatering', 0.85, 'fraction', 'assumed (3 % to 20 % dry solids)')
awp_rec = A('A21', 'Advanced purification (UF + RO + UV-AOP) recovery', 0.80, 'fraction', 'assumed')
ro_rec = A('A22', 'Seawater RO recovery', 0.45, 'fraction', 'assumed typical')
dpr = A('A23', 'Cap on purified recycled water in the potable blend', 0.40, 'fraction of reservoir inflow', 'design choice for public acceptance and regulation')
bwash = A('A24', 'Rainwater filter backwash', 0.05, 'fraction of roof water', 'assumed')
wet_et = A('A25', 'Wetland evapotranspiration', 1.3, 'm/yr', 'assumed')
d_cis = A('A26', 'Cistern level change over the year (end of year fuller than start)', 600.0, 'm3', 'assumed, to show stock accounting')
n_cap = A('A27', 'Nitrogen entering wastewater', 12.0, 'g N/person/day', 'assumed typical excretion + kitchen')
n_recov = A('A28', 'Nitrogen recovered as struvite and ammonium sulphate at the blackwater plant', 0.60, 'fraction', 'assumed')
n_wet = A('A29', 'Nitrogen removed in the wetland (denitrification, plant harvest)', 0.50, 'fraction', 'assumed')
kwh = dict(swro=3.2, awp=1.1, gw=0.6, bw=0.5, pot=0.3, rec=0.25)
A('A30', 'Specific electricity: seawater RO 3.2 kWh/m3 product; purification 1.1 and bioreactors 0.6/0.5 kWh/m3 feed; pumping 0.3/0.25 kWh/m3 delivered', None, 'kWh/m3', 'assumed typical')
A('A31', 'Indicative capital cost of plants, tanks, dual plumbing and export pipeline', 22.0, 'M$', 'order-of-magnitude assumption, not a quote')

# ---- demand
Pr, Nr, Pc, Nc = pot_r * K, np_r * K, pot_c * K, np_c * K
dem = Pr + Nr + Pc + Nc + irr
# ---- rain
rain_roof = roof * rain; roof_cap = rain_roof * rc_roof; roof_loss = rain_roof - roof_cap; roof_out = roof_cap - d_cis
rain_deck = (deck_pl + deck_un) * rain; deck_run = deck_pl * rain * rc_deck; deck_unc = deck_un * rain
deck_et = rain_deck + irr - deck_run - deck_unc
rain_wet = wet_m2 * rain; et_wet = wet_m2 * wet_et
# ---- buildings and treatment
ww_r = (Pr + Nr) * (1 - cons); ww_c = (Pc + Nc) * (1 - cons); ww = ww_r + ww_c
gw_in = grey * ww; gw_out = gw_in * gw_rec; gw_was = gw_in - gw_out
bw0 = (1 - grey) * ww + gw_was + bwash * roof_out
bw_in = bw0 / (1 - cen * (1 - bw_rec)); sludge = bw_in * (1 - bw_rec); eff = bw_in * bw_rec; centrate = sludge * cen; cake = sludge - centrate
wet_out = eff + rain_wet - et_wet
np_del = Nr + Nc + irr; rec_out = np_del / (1 - leak); rec_leak = rec_out - np_del
rec_surplus = gw_out + deck_run - rec_out
awp_in = rec_surplus + wet_out; awp_prod = awp_in * awp_rec; awp_conc = awp_in - awp_prod
pot_del = Pr + Pc; pot_out = pot_del / (1 - leak); pot_leak = pot_out - pot_del
res_in = pot_out + bwash * roof_out
P_dpr = dpr * res_in; S = res_in - roof_out - P_dpr; intake = S / ro_rec; brine = intake - S
export = awp_prod - P_dpr
assert rec_surplus > 0 and export > 0 and S > 0
N = n_cap * K / 1000; N_r = N * (Pr + Nr) / (Pr + Nr + Pc + Nc); N_c = N - N_r
N_rec = N * n_recov; N_wet_in = N - N_rec; N_den = N_wet_in * n_wet; N_sea = N_wet_in - N_den
E = dict(swro=kwh['swro'] * S, awp=kwh['awp'] * awp_in, gw=kwh['gw'] * gw_in, bw=kwh['bw'] * bw_in, pot=kwh['pot'] * pot_out, rec=kwh['rec'] * rec_out)
E = {k: v / 1000 for k, v in E.items()}; Etot = sum(E.values())
S0 = res_in - roof_out   # variant checked during design: no purification, blackwater effluent to outfall
sal_brine = 35 / (1 - ro_rec); sal_out = (brine * sal_brine + awp_conc * 3.0) / (brine + awp_conc)
calc += ['## Demand', '',
  f'- Potable: residential {pot_r} + commercial {pot_c} L/person/day -> {pot_del:,.0f} m3/yr; non-potable: {np_r} + {np_c} L/person/day -> {Nr + Nc:,.0f} m3/yr; irrigation/washdown {irr:,.0f}',
  f'- **Total demand {dem:,.0f} m3/yr = {dem / K:.0f} L/person/day**', '', '## Rain', '',
  f'- Rain on platform = {cb.AREA_M2:,.0f} m2 x {rain} m = {cb.AREA_M2 * rain:,.0f} m3/yr (roofs {rain_roof:,.0f}; decks {rain_deck:,.0f}; wetland {rain_wet:,.0f})',
  f'- Roof capture {roof_cap:,.0f} (x{rc_roof}); cistern rises {d_cis:,.0f}; to potable treatment {roof_out:,.0f}. Planted-deck runoff to reclaimed tank {deck_run:,.0f}; uncaptured deck runoff {deck_unc:,.0f}', '',
  '## Buildings and treatment', '',
  f'- Wastewater = supply x (1-{cons}) = {ww:,.0f}; greywater {gw_in:,.0f} -> reclaimed {gw_out:,.0f} + waste sludge stream {gw_was:,.0f}',
  f'- Blackwater plant inflow solves x = {bw0:,.0f} + {cen} x (1-{bw_rec}) x  ->  {bw_in:,.0f}; effluent {eff:,.0f}; sludge {sludge:,.0f} (centrate back {centrate:,.0f}, cake water out {cake:,.0f})',
  f'- Wetland: {eff:,.0f} + rain {rain_wet:,.0f} - evapotranspiration {et_wet:,.0f} = {wet_out:,.0f}',
  f'- Reclaimed tank: in {gw_out + deck_run:,.0f}; non-potable delivered {np_del:,.0f} + leakage {rec_leak:,.0f}; surplus to purification {rec_surplus:,.0f}',
  f'- Advanced purification: feed {awp_in:,.0f}; product {awp_prod:,.0f}; concentrate {awp_conc:,.0f}',
  f'- Potable reservoir inflow needed = {pot_del:,.0f}/(1-{leak}) + backwash {bwash * roof_out:,.0f} = {res_in:,.0f}: rain {roof_out:,.0f} + purified recycled {P_dpr:,.0f} (cap {dpr:.0%}) + seawater RO {S:,.0f}',
  f'- Seawater RO: intake {intake:,.0f}; brine {brine:,.0f} at {sal_brine:.1f} g/L',
  f'- **Purified water exported to mainland = {awp_prod:,.0f} - {P_dpr:,.0f} = {export:,.0f} m3/yr ({export / dem:.1%} of city demand); freshwater import = 0**', '',
  f'- Variant rejected during design (no purification; blackwater effluent to outfall): seawater RO {S0:,.0f} m3/yr = {S0 / (pot_out + rec_out):.0%} of supply, {N_wet_in:.1f} t N/yr to sea, no export', '',
  '## Water quality and energy', '',
  f'- Nitrogen: {N:.1f} t N/yr enters wastewater; {N_rec:.1f} recovered as fertiliser; wetland removes {N_den:.1f}; {N_sea:.1f} t N/yr leaves in purification concentrate to the outfall ({N_sea / N:.0%} of load)',
  f'- Outfall: {brine + awp_conc:,.0f} m3/yr at {sal_out:.1f} g/L end-of-pipe (ambient 35 g/L) before diffuser dilution',
  f'- Electricity dependency: ' + ', '.join(f'{k} {v:,.0f}' for k, v in E.items()) + f' = {Etot:,.0f} MWh/yr = {Etot * 1000 / dem:.2f} kWh per m3 of demand', '']

T = D.twin; W = 'water'
T('platform', 'process', 'Floating city platform (6.3 ha)', 'City platform', W, site=True, desc='The site. Container only; no stocks or flows attached.')
T('roofs', 'input', 'Roof catchments and rainwater cisterns', 'Roofs & rain cisterns', W, pos=(0, 0), desc=f'{roof:,.0f} m2 of roofs draining through first-flush diverters to 6,000 m3 of cisterns in the hull.')
T('decks', 'input', 'Planted decks, green roofs and bioretention planters', 'Planted decks & bioretention', W, pos=(0, 1.3), desc=f'Green infrastructure: {deck_pl:,.0f} m2 of planted, permeable deck that filters runoff to the reclaimed tank; also receives irrigation. Includes {deck_un:,.0f} m2 of unplumbed deck that sheds rain to the sea.')
T('swro', 'input', 'Seawater reverse-osmosis plant (2 x 600 m3/day)', 'Seawater RO plant', W, pos=(0, 2.7), desc='Screened subsurface intake, two RO trains with energy recovery; either train covers average desalinated demand.')
T('pot', 'process', 'Potable blend reservoir, treatment and network', 'Potable reservoir & network', W, pos=(1.1, 1), desc='Rain filtration/UV, remineralisation, 4,000 m3 engineered storage buffer, chlorination and potable distribution.')
T('rec', 'process', 'Reclaimed-water tank and non-potable network', 'Reclaimed tank & network', W, pos=(1.1, 3.6), desc='3,000 m3 tank and purple-pipe network for toilets, laundry, irrigation and washdown.')
T('awp', 'process', 'Advanced water purification plant', 'Advanced purification plant', W, pos=(1.1, 5), desc='Ultrafiltration, reverse osmosis and UV-advanced oxidation producing drinking-grade water from reclaimed water and wetland outflow.')
T('res', 'output', 'Residential buildings (dual-plumbed fixtures)', 'Residential buildings', W, pos=(2.2, -0.2), desc='Homes of 12,000 people with separate potable and non-potable supply and separate grey/black stacks.')
T('com', 'output', 'Commercial and civic buildings (dual-plumbed)', 'Commercial & civic bldgs', W, pos=(2.2, 1.0), desc='Shops, offices, schools, clinic.')
T('gw', 'process', 'Greywater membrane bioreactor', 'Greywater bioreactor', W, pos=(3.3, 0.3), desc='Aerobic membrane bioreactor + UV for shower, basin and laundry water.')
T('bw', 'process', 'Blackwater anaerobic membrane bioreactor with nutrient recovery', 'Blackwater bioreactor', W, pos=(3.3, 1.9), desc='Anaerobic membrane bioreactor for toilet and kitchen water; struvite and ammonia recovery; sends sludge to dewatering.')
T('dew', 'process', 'Sludge dewatering press', 'Sludge dewatering', W, pos=(4.4, 1.9), desc='Screw press; centrate returns to the blackwater plant, cake leaves by barge.')
T('wet', 'process', 'Polishing wetland in lagoon basins', 'Polishing wetland', W, pos=(3.3, 3.5), desc=f'Green infrastructure: {wet_m2:,.0f} m2 of planted free-water wetland polishing blackwater-plant effluent; habitat and public amenity.')
T('out', 'output', 'Sea outfall diffuser', 'Sea outfall diffuser', W, pos=(2.2, 5), desc='Multiport diffuser below the hull discharging RO brine and purification concentrate.')
T('main', 'output', 'Mainland water utility reservoir (via 2 km pipeline)', 'Mainland water utility', W, onsite=False, pos=(0, 5), desc='Receives the city surplus of purified water for industrial, irrigation or recharge use.')
T('comp', 'output', 'Mainland compost and fertiliser works', 'Mainland fertiliser works', W, onsite=False, pos=(4.4, 3.5), desc='Receives dewatered sludge cake and recovered nutrient products by barge.')
T('esup', 'input', 'City microgrid substation (energy model)', 'Microgrid substation', 'energy', pos=(4.4, 5), terminal=True, desc='Dependency: supplies electricity to the water plants. Designed in the energy model; not balanced here.')

D.stock('cistern', 'roofs', 'Rainwater held in cisterns', 'Cistern water', 2400.0, 2400.0 + d_cis, capacity='6,000 m3', basis='A26: assumed 40 % full at start, 50 % at end')
D.stock('potres', 'pot', 'Treated water in potable reservoir', 'Potable reservoir water', 3000.0, 3000.0, capacity='4,000 m3', basis='Operated at 75 % full; about 3 days of potable demand')
D.stock('rectank', 'rec', 'Reclaimed water in tank', 'Reclaimed tank water', 1800.0, 1800.0, capacity='3,000 m3', basis='Operated at 60 % full')
D.stock('wetvol', 'wet', 'Water standing in wetland basins', 'Wetland water volume', wet_m2 * 0.6, wet_m2 * 0.6, capacity=f'{wet_m2 * 0.6:,.0f} m3 at 0.6 m depth', basis='Constant operating depth')

F = D.flow
F('roofs_pot', 'roofs', 'pot', W, 'Harvested rainwater to potable treatment', 'Harvested rain', roof_out, 'roof rain x A8 - cistern change')
F('swro_pot', 'swro', 'pot', W, 'Desalinated water to potable reservoir', 'Desalinated water', S, 'closes potable reservoir after rain and recycled cap')
F('awp_pot', 'awp', 'pot', W, 'Purified recycled water to potable reservoir', 'Purified recycled water', P_dpr, 'A23 x reservoir inflow')
F('awp_main', 'awp', 'main', W, 'Purified water exported to mainland utility', 'Purified water export', export, 'purification product - recycled water used on platform')
F('pot_res', 'pot', 'res', W, 'Potable water to residential buildings', 'Residential potable', Pr, 'A10 x population')
F('pot_com', 'pot', 'com', W, 'Potable water to commercial buildings', 'Commercial potable', Pc, 'A12 x population')
F('pot_bw', 'pot', 'bw', W, 'Rain-filter backwash to blackwater plant', 'Filter backwash', bwash * roof_out, 'A24')
F('rec_res', 'rec', 'res', W, 'Reclaimed water to residential toilets and laundry', 'Residential non-potable', Nr, 'A11 x population')
F('rec_com', 'rec', 'com', W, 'Reclaimed water to commercial toilets and cleaning', 'Commercial non-potable', Nc, 'A13 x population')
F('rec_decks', 'rec', 'decks', W, 'Reclaimed water for irrigation and washdown', 'Irrigation & washdown', irr, 'A14', 'assumption')
F('rec_awp', 'rec', 'awp', W, 'Surplus reclaimed water to purification', 'Surplus reclaimed water', rec_surplus, 'tank inflow - non-potable supply')
F('decks_rec', 'decks', 'rec', W, 'Filtered deck runoff to reclaimed tank', 'Filtered deck runoff', deck_run, 'A7 x A4 x A9')
for k, w_ in (('res', ww_r), ('com', ww_c)):
    nm = 'residential' if k == 'res' else 'commercial'
    F(f'{k}_gw', k, 'gw', W, f'Greywater from {nm} buildings', 'Greywater', grey * w_, 'A16 x wastewater')
    F(f'{k}_bw', k, 'bw', W, f'Blackwater from {nm} buildings', 'Blackwater', (1 - grey) * w_, '(1 - A16) x wastewater')
F('gw_rec', 'gw', 'rec', W, 'Reclaimed greywater to tank', 'Reclaimed greywater', gw_out, 'A18')
F('gw_bw', 'gw', 'bw', W, 'Waste sludge stream from greywater plant', 'Greywater waste sludge', gw_was, '1 - A18')
F('bw_wet', 'bw', 'wet', W, 'Blackwater-plant effluent to wetland', 'Treated effluent', eff, 'A19')
F('bw_dew', 'bw', 'dew', W, 'Thickened sludge to dewatering', 'Sludge', sludge, '1 - A19')
F('dew_bw', 'dew', 'bw', W, 'Centrate returned to blackwater plant', 'Centrate', centrate, 'A20')
F('dew_comp', 'dew', 'comp', W, 'Water leaving in dewatered sludge cake', 'Sludge cake water', cake, '1 - A20; cake about 20 % dry solids')
F('wet_awp', 'wet', 'awp', W, 'Wetland outflow to purification', 'Polished effluent', wet_out, 'effluent + rain - evapotranspiration')
F('awp_out', 'awp', 'out', W, 'Purification concentrate to outfall', 'RO concentrate', awp_conc, '1 - A21')
F('swro_out', 'swro', 'out', W, 'Desalination brine to outfall', 'Desalination brine', brine, 'intake - product')
F('res_bw_n', 'res', 'bw', 'nitrogen', 'Nitrogen in residential wastewater', 'Residential wastewater N', N_r, 'A27, by water use; all assigned to the blackwater path')
F('com_bw_n', 'com', 'bw', 'nitrogen', 'Nitrogen in commercial wastewater', 'Commercial wastewater N', N_c, 'A27')
F('bw_comp_n', 'bw', 'comp', 'nitrogen', 'Nitrogen recovered as struvite and ammonium sulphate', 'Recovered fertiliser N', N_rec, 'A28', 'assumption')
F('bw_wet_n', 'bw', 'wet', 'nitrogen', 'Nitrogen in effluent to wetland', 'Effluent N', N_wet_in, '1 - A28')
F('wet_awp_n', 'wet', 'awp', 'nitrogen', 'Nitrogen in wetland outflow', 'Wetland outflow N', N_sea, '1 - A29')
F('awp_out_n', 'awp', 'out', 'nitrogen', 'Nitrogen in purification concentrate', 'Concentrate N', N_sea, 'RO rejection taken as 100 % (product N < 0.3 t/yr neglected)')
for k, nm in (('swro', 'seawater RO'), ('awp', 'advanced purification'), ('gw', 'greywater bioreactor'), ('bw', 'blackwater bioreactor'), ('pot', 'potable treatment and pumping'), ('rec', 'reclaimed-water pumping')):
    F(f'esup_{k}_e', 'esup', k, 'energy', f'Electricity to {nm}', 'Electricity', E[k], 'A30 x volume', 'assumption')

X = D.exch
X('roofs_rain', 'roofs', 'inflow', W, 'Rain falling on roofs', 'Rain on roofs', rain_roof, 'A5 x A4')
X('roofs_loss', 'roofs', 'outflow', W, 'First flush, evaporation and storm overflow from roofs', 'Roof losses & overflow', roof_loss, '1 - A8', 'assumption')
X('decks_rain', 'decks', 'inflow', W, 'Rain falling on open decks', 'Rain on decks', rain_deck, 'deck area x A4')
X('decks_et', 'decks', 'outflow', W, 'Evapotranspiration from planting and wet decks', 'Deck evapotranspiration', deck_et, 'rain + irrigation - runoff captured - uncaptured runoff', 'derived closing term')
X('decks_unc', 'decks', 'outflow', W, 'Uncaptured runoff from unplumbed deck to sea', 'Uncaptured deck runoff', deck_unc, 'unplumbed deck x A4')
X('swro_intake', 'swro', 'inflow', W, 'Seawater drawn into RO plant', 'Seawater intake', intake, 'product / A22')
X('pot_leak', 'pot', 'outflow', W, 'Potable network leakage to bilge and sea', 'Potable leakage', pot_leak, 'A17', 'assumption')
X('rec_leak', 'rec', 'outflow', W, 'Reclaimed network leakage', 'Reclaimed leakage', rec_leak, 'A17', 'assumption')
X('res_cons', 'res', 'outflow', W, 'Water evaporated or consumed in residential buildings', 'Consumptive use', (Pr + Nr) * cons, 'A15', 'assumption')
X('com_cons', 'com', 'outflow', W, 'Water evaporated or consumed in commercial buildings', 'Consumptive use', (Pc + Nc) * cons, 'A15', 'assumption')
X('wet_rain', 'wet', 'inflow', W, 'Rain falling on wetland', 'Rain on wetland', rain_wet, 'A6 x A4')
X('wet_et', 'wet', 'outflow', W, 'Wetland evapotranspiration', 'Wetland evapotranspiration', et_wet, 'A6 x A25', 'assumption')
X('out_sea', 'out', 'outflow', W, 'Brine and concentrate discharged to sea', 'Discharge to sea', brine + awp_conc, 'sum of outfall inflows')
X('res_n', 'res', 'inflow', 'nitrogen', 'Nitrogen excreted and washed to drain in homes', 'N entering wastewater', N_r, 'A27; originates in food, outside the water system')
X('com_n', 'com', 'inflow', 'nitrogen', 'Nitrogen excreted and washed to drain in commercial buildings', 'N entering wastewater', N_c, 'A27')
X('wet_n', 'wet', 'outflow', 'nitrogen', 'Nitrogen denitrified to air or removed in harvested plants', 'Wetland N removal', N_den, 'A29', 'assumption')
X('out_n', 'out', 'outflow', 'nitrogen', 'Nitrogen discharged to sea in concentrate', 'N discharged to sea', N_sea, 'sum of outfall inflows')

reuse = (roof_out + deck_run + (rec_out - deck_run) + P_dpr) / (pot_out + rec_out)
D.kpi('W1', 'Freshwater imported from the mainland or any freshwater body', 0.0, '= 0', 'm3/yr', True, 'No import pipeline or tanker flow exists in the model')
D.kpi('W2', 'Net freshwater balance with the mainland (drinking-grade export - import)', export, '> 0', 'm3/yr', export > 0, 'Net-positive headline; boundary-level flow awp > mainland utility')
D.kpi('W3', 'Export as share of city demand', round(export / dem * 100, 1), '>= 10', '%', export / dem >= 0.10, 'Margin chosen so the surplus is material to the neighbour')
D.kpi('W4', 'Share of water supplied to networks that is rain or recycled', round(reuse * 100, 1), '>= 60', '%', reuse >= 0.60, 'Desalination supplies the rest')
D.kpi('W5', 'Seawater RO share of water supplied to networks', round(S / (pot_out + rec_out) * 100, 1), 'report', '%', 'REPORTED', 'The export is smaller than desalination output: the surplus exists because seawater is desalinated')
D.kpi('W6', 'Total water use per person', round(dem / K, 0), '<= 130', 'L/person/day', dem / K <= 130, '')
D.kpi('W7', 'Nitrogen discharged to sea as share of wastewater nitrogen', round(N_sea / N * 100, 1), '<= 25', '%', N_sea / N <= 0.25, 'Depends on assumed recovery (A28) and wetland removal (A29)')
D.kpi('W8', 'Potable storage at average potable demand', round(3000 / (pot_del / 365), 1), '>= 3', 'days', 3000 / (pot_del / 365) >= 3, 'Engineered buffer; plus cistern rain')
D.kpi('W9', 'Electricity per m3 of demand (dependency on energy system)', round(Etot * 1000 / dem, 2), '<= 3.0', 'kWh/m3', Etot * 1000 / dem <= 3.0, f'{Etot:,.0f} MWh/yr requested from the microgrid')
D.kpi('W10', 'End-of-pipe outfall salinity (ambient 35 g/L)', round(sal_out, 1), 'report', 'g/L', 'REPORTED', 'Mixing-zone dilution not modelled; co-discharge with cooling seawater would dilute it')

sp = lambda item, req, av, unit, note, st=None: D.spatial.append(dict(item=item, required=fmt(req), available=fmt(av), unit=unit, status=st or ('PASS' if req <= av else 'FAIL'), note=note))
sp('Roof catchment', roof, cb.ROOF_M2, 'm2', 'Uses every roof as catchment; compatible with rooftop PV, competes with rooftop greenhouses or deep green roofs (integrated design).')
sp('Planted deck + bioretention', deck_pl, cb.DECK_M2 - wet_m2, 'm2', '60 % of open deck planted or permeable; shared with public space.')
sp('Polishing wetland', wet_m2, 8000, 'm2', f'Hydraulic loading {eff / 365 / wet_m2 * 1000:.0f} mm/day; 8,000 m2 of lagoon basins assumed in the deck plan.')
sp('Tanks in hull (cisterns, reservoir, reclaimed tank)', 13000, cb.AREA_M2 * 3 * 0.25, 'm3', 'Available = 25 % of a 3 m hull void (assumed). The energy model also places a 10,000 m3 chilled-water tank in the hull.')
sp('Treatment plant floor (RO, bioreactors, purification, dewatering)', 2200, 3000, 'm2', 'Assumed footprints: RO 300, bioreactors 1,100, purification 500, dewatering 300 m2; 3,000 m2 of hull plant floor assumed available.')
D.see += [
 dict(aspect='Economic', finding=f'Indicative capital cost about 22 M$ ({22e6 / P:,.0f} $/person) for plants, tanks, dual plumbing and a 2 km export pipeline (A31). Electricity {Etot:,.0f} MWh/yr. No tariff or life-cycle cost model was built; export value depends on a buyer on the mainland.', status='indicative'),
 dict(aspect='Social', finding='40 % of drinking water is purified recycled water. Direct potable reuse needs a regulatory pathway, continuous monitoring and public consent; the cap, the engineered storage buffer and the visible wetland are included for that reason. If consent is not given, desalination must rise by ' + f'{P_dpr:,.0f} m3/yr (about {P_dpr * 3.2 / 1000:,.0f} MWh) and the export rises equally.', status='needs engagement'),
 dict(aspect='Environmental', finding=f'{brine + awp_conc:,.0f} m3/yr of brine and concentrate at {sal_out:.0f} g/L and {N_sea:.1f} t N/yr go to the bay. Intake entrainment, diffuser dilution, antiscalant residues and micropollutants in concentrate were not assessed. The wetland adds {wet_m2:,.0f} m2 of habitat.', status='partly assessed'),
 dict(aspect='Resilience', finding='Three independent sources (rain, recycling, seawater). Either RO train (600 m3/day) covers the average desalinated share; both together (1,200 m3/day) exceed total potable demand of ' + f'{pot_out / 365:,.0f} m3/day. Drought-year rain was not tested.', status='partly assessed')]
fd = lambda c, r, n: D.findings.append(dict(check=c, result=r, note=n))
fd('Water balance at every on-platform asset', 'pass', 'Inflow - outflow - stock change = 0 for 13 assets, including the cistern stock rise of 600 m3 (table 4.1).')
fd('Nitrogen balance along the wastewater path', 'pass', 'Buildings, blackwater plant, wetland, purification, outfall all close (table 4.1).')
fd('Boundary water balance', 'pass', 'Rain + seawater intake = export + discharge + evaporation + leakage + cake water + stock rise (table 4.2).')
fd('Net-positive (W1-W3)', 'pass', f'Zero freshwater import; {export:,.0f} m3/yr of drinking-grade water exported ({export / dem:.0%} of demand).')
fd('Rain-only or reuse-only supply', 'fail (by physics)', f'Usable rain ({roof_out + deck_run:,.0f} m3) is {(roof_out + deck_run) / dem:.0%} of demand and less than unavoidable losses, so desalination is required.')
fd('Monthly/seasonal storage adequacy', 'untested', 'No rainfall time series; cistern (6,000 m3 = 118 mm of roof rain) and annual capture factor are assumptions.')
fd('Treatment performance', 'untested', 'Recoveries, nitrogen removal and product quality are assumed typical values; no process model or pilot data.')
fd('Marine discharge impact', 'untested', 'End-of-pipe salinity and nitrogen load calculated; plume dispersion not modelled.')
fd('Spatial fit on the platform', 'pass', 'Table 4.3; hull volume and plant floor are assumed availabilities.')
fd('Azure Digital Twins import', 'not performed', 'Structure checked locally only.')
D.unresolved('U1', 'esup', 'inflow', 'energy', 'Electricity generation feeding the substation', 'MWh/year', 'Dependency asset; generation is designed in the energy model and not quantified here.')
D.unresolved('U2', 'out', 'outflow', 'salt', 'Salt mass discharged at outfall', 't/year', 'No salt system in this model; only end-of-pipe salinity was calculated (in calculations.md).')
D.unresolved('U3', 'bw', 'outflow', 'energy', 'Biogas produced by the anaerobic bioreactor', 'MWh/year', 'Not estimated here; netted into the assumed 0.5 kWh/m3 plant electricity. Quantified in the waste model.')
D.unresolved('U4', 'dew', 'outflow', 'nitrogen', 'Nitrogen leaving in sludge cake', 't N/year', 'Not separated from the recovered-fertiliser flow (A28).')
D.limits += ['Capacities, recoveries and evidence types have no field in the schema; they are in ledger.json keyed by ID.',
             'Concentrations (salinity, nitrogen mg/L) cannot be attached to a flow record; salinity is kept in calculations.md and nitrogen is carried as its own system with separate flowsTo links.',
             'The site twin cannot carry the rain that falls on the platform; rain is attached to the three receiving assets as boundary exchanges.']

D.narr['goals'] = [
 '<b>Request.</b> Design a net-positive water system for the floating city (6.3 ha, 12,000 people). No KPIs were given, so success is defined here.',
 '<b>Interpretation of net-positive.</b> Resource: freshwater. Boundary: the 6.3 ha platform. Period: one operating year. Target: the city takes no freshwater from the mainland or any freshwater body, and it sends drinking-grade water to the mainland equal to at least 10 % of its own demand. '
 'Seawater is not counted as a freshwater withdrawal; its cost is counted as electricity, brine and intake impact. Water quality is part of the goal: the nitrogen that reaches the sea must be no more than 25 % of the wastewater load.',
 f'<b>What makes it possible.</b> Rain on the platform is {cb.AREA_M2 * rain:,.0f} m3/yr against a demand of {dem:,.0f} m3/yr, so rain alone covers at most a fifth. The design cuts demand, recycles nearly all wastewater, and desalinates the remainder. '
 'The export is therefore real freshwater added to the region, but it is produced with seawater and electricity, not by rain alone; this is stated in KPI W5.']
D.narr['setting'] = cb.SETTING
D.narr['design'] = [
 f'<b>Reduce and separate.</b> Efficient fixtures hold use to {dem / K:.0f} L/person/day. Buildings have two supplies (potable, reclaimed) and two drains (greywater, blackwater).',
 f'<b>Harvest.</b> All roofs drain to cisterns ({roof_out:,.0f} m3/yr to potable treatment). Planted decks and bioretention planters filter {deck_run:,.0f} m3/yr of runoff into the reclaimed tank.',
 f'<b>Recycle.</b> Greywater is treated in a membrane bioreactor and supplies all toilets, laundry and irrigation. Blackwater goes through an anaerobic membrane bioreactor with nutrient recovery, then a {wet_m2:,.0f} m2 polishing wetland in the lagoon basins. '
 f'Wetland outflow and surplus reclaimed water are purified to drinking grade ({awp_prod:,.0f} m3/yr). {P_dpr:,.0f} m3/yr returns to the potable reservoir (capped at 40 % of the blend); {export:,.0f} m3/yr is piped to the mainland.',
 f'<b>Desalinate the remainder.</b> A two-train seawater RO plant supplies {S:,.0f} m3/yr ({S / (pot_out + rec_out):.0%} of network supply). Brine and purification concentrate leave through a diffuser.']
D.narr['validation'] = [
 'Validation covers physical balance (water and nitrogen conserved at each asset and at the boundary), performance evidence (assumed typical recoveries; no process model), spatial fit and socio-economic-environmental constraints. '
 'Revision made during design: a first layout sent blackwater-plant effluent straight to the outfall. That left purification with only surplus greywater, needed {S0:,.0f} m3/yr of desalination ({S0 / (pot_out + rec_out):.0%} of supply), discharged {N_wet_in:.1f} t N/yr and exported nothing (variant computed in calculations.py). Routing the effluent through the wetland to purification cut desalination to '
 f'{S / (pot_out + rec_out):.0%} of supply, cut nitrogen discharge to {N_sea:.1f} t/yr and created the exportable surplus.']
D.narr['tradeoffs'] = [
 '<b>Trade-offs.</b> (1) The 40 % cap on recycled drinking water is a social choice; a higher cap would cut desalination and export together. (2) Exporting purified water while desalinating is deliberate: it is the net-positive dividend, at about 3.2 kWh per exported m3 of marginal desalination. '
 '(3) The wetland takes 6,000 m2 of lagoon but adds treatment, habitat and visibility. (4) Roof rain capture and rooftop PV coexist; rooftop greenhouses or deep green roofs would reduce yield. (5) Brine is the main environmental cost; co-discharge with district-cooling seawater is a likely remedy but belongs to the integrated design.',
 '<b>Unresolved quantities</b> (also in ledger.json):']
D.narr['export'] = cb.EXPORT
D.extra_tables.append(('Annual water budget (m3/yr)', ['Item', 'm3/yr', 'Note'],
 [['Total demand', fmt(dem), f'{dem / K:.0f} L/person/day'], ['Potable delivered', fmt(pot_del), 'residential + commercial'], ['Non-potable delivered', fmt(np_del), 'toilets, laundry, irrigation, washdown'],
  ['Rain to potable treatment', fmt(roof_out), f'{roof_out / res_in:.0%} of potable blend'], ['Purified recycled water to potable', fmt(P_dpr), '40 % cap'], ['Seawater RO product', fmt(S), f'intake {fmt(intake)}, brine {fmt(brine)}'],
  ['Reclaimed greywater + deck runoff', fmt(gw_out + deck_run), 'non-potable source'], ['Purification product', fmt(awp_prod), f'feed {fmt(awp_in)}'], ['Export to mainland', fmt(export), f'{export / dem:.1%} of demand'],
  ['Discharge to sea', fmt(brine + awp_conc), f'{sal_out:.0f} g/L end of pipe'], ['Electricity', f'{fmt(Etot)} MWh/yr', f'{Etot * 1000 / dem:.2f} kWh/m3 demand']], [40, 20, 40]))
fig = os.path.join(HERE, 'figures'); os.makedirs(fig, exist_ok=True)
D.diagram(os.path.join(fig, 'water-diagram.png'), systems=['water']); D.figs.append((os.path.join(fig, 'water-diagram.png'), 'Figure 1. Assets and annual water flows (m3/yr). "env" lines are boundary exchanges (rain, seawater, evaporation, discharge).'))
D.boundary_chart(os.path.join(fig, 'water-boundary.png')); D.figs.append((os.path.join(fig, 'water-boundary.png'), 'Figure 2. Water crossing the platform boundary over the year.'))
D.write(HERE, calc, readme_extra=(
 f'Net-positive water design for the 6.3 ha, 12,000-person floating city. Demand {dem:,.0f} m3/yr ({dem / K:.0f} L/person/day). No freshwater is imported; {export:,.0f} m3/yr of drinking-grade water '
 f'({export / dem:.0%} of demand) is exported to the mainland. Supply is rain ({(roof_out + deck_run) / (pot_out + rec_out):.0%}), recycled water and seawater RO ({S / (pot_out + rec_out):.0%}); the surplus exists because seawater is desalinated. '
 f'Nitrogen to sea is {N_sea / N:.0%} of the wastewater load. Electricity need {Etot:,.0f} MWh/yr is a dependency on the energy system. Site, climate and coefficients are labelled assumptions. See `design-report.pdf`.'))
