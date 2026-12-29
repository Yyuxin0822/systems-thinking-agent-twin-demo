"""Shared city basis for the floating-city designs (stated in the prompts or assumed and labelled)."""
AREA_M2 = 63_000.0          # given: 6.3 ha platform
POP = 12_000                # given
DAYS = 365
# --- assumed setting (not given in the prompt) ---
GHI = 1650.0                # kWh/m2/yr global horizontal irradiation, sheltered subtropical coast
RAIN_M = 1.80               # m/yr rainfall
GFA_RES = 30.0 * POP        # m2 residential floor area (30 m2/person)
GFA_COM = 8.0 * POP         # m2 commercial + civic floor area (8 m2/person)
ROOF_M2 = 0.45 * AREA_M2    # 45 % building coverage -> roofs
DECK_M2 = AREA_M2 - ROOF_M2 # open deck, courts, lagoon basins
SPACE = ('Floating city platform, 6.3 ha (63,000 m2) deck footprint plus hull volume below it, moored in a sheltered '
         'subtropical coastal bay about 2 km from a mainland port (assumed setting)')
PERIOD = '2040-01-01/2040-12-31 (design operating year, 365 days, steady-state occupancy of 12,000 residents)'

SETTING = [
    'The prompt fixes two things: a floating city of <b>6.3 ha</b> and <b>12,000 people</b> (1,905 people/ha; 5.25 m2 of platform per person). '
    'Everything else is a design assumption and is listed in the table below with its basis. The city is assumed to float in a sheltered '
    'subtropical coastal bay about 2 km from a mainland port, in 25-30 m of water, with 1,650 kWh/m2/yr of solar irradiation, 1.8 m/yr of rain and '
    'a mean 100 m wind speed of about 7.2 m/s. Built form: 456,000 m2 of floor area (30 m2 residential + 8 m2 commercial/civic per person) on 45 % '
    'building coverage (28,350 m2 of roof, about 16 storeys average), leaving 34,650 m2 of open deck, courts and lagoon basins.',
    'The analysis boundary is the 6.3 ha platform for one design operating year. Assets the city would own or operate off the platform '
    '(moored arrays, sea leases, mainland connections) are modelled as twins <i>outside</i> the boundary; every transfer between them and the platform is a '
    'recorded flow. KPIs are reported both for the platform alone and for the city account that includes its dedicated off-platform assets, so the '
    'dependence on those assets is visible. Coefficients are typical engineering values from general literature knowledge; none were measured for a real site, '
    'and each is labelled as an assumption in ledger.json.']

EXPORT = [
    'Deliverables in this folder: <b>model.json</b> (bundled DTDL v2 interfaces, unchanged), <b>graph.json</b> (Azure Digital Twins Explorer import file with '
    'the model definitions embedded), <b>ledger.json</b> (basis, evidence type, capacities, balances, KPIs, unresolved items), <b>calculations.py / calculations.md</b> '
    '(reproducible numbers) and this report. Every stock and flow used in a calculation or check is a populated entry in graph.json; quantities that could not be '
    'estimated defensibly are left out of the graph and listed as unresolved in ledger.json.',
    'The checks in the table below were run locally on the exported file. The export has <b>not</b> been validated with the official DTDL parser and has '
    '<b>not</b> been imported into a live Azure Digital Twins instance. To import: upload model.json if the interfaces are not yet loaded, choose Import Graph in '
    'the Twin Graph panel, open graph.json, review and Save. All IDs carry a design-specific prefix so a scoped query returns only this design.']
