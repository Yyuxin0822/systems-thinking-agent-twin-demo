"""Shared site description and climate assumptions for the brownfield garden research center.

GIVEN in the brief: 2,260 m2 education/research/office building; 1.2 ha site; new extension of a public
botanical garden and conservatory campus; humid continental climate; former public-works brownfield;
steep slopes; low ecological quality.

Everything else in this file is a DESIGN ASSUMPTION (no city, survey or weather file was supplied).
Climate values are a representative humid continental (Koppen Dfa/Dfb, ~40-41 deg N, inland
north-eastern North America) year and must be replaced with the local TMY / rainfall record.
"""
GFA = 2260.0            # m2 gross floor area (given)
SITE_AREA = 12000.0     # m2 (1.2 ha, given)
STOREYS = 3             # assumption: narrow three-storey bar stepped into the slope
FOOTPRINT = GFA / STOREYS          # 753.3 m2
FLOOR_TO_FLOOR = 4.2    # m
PLAN_DEPTH = 15.0       # m, shallow plan for daylight and natural ventilation, long axis east-west

DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
T_OUT = [-2.0, -0.5, 4.5, 10.5, 16.0, 20.5, 22.8, 22.0, 18.0, 11.5, 5.5, 0.5]          # deg C monthly mean
GHI = [1.6, 2.4, 3.4, 4.5, 5.4, 5.9, 5.8, 5.1, 4.0, 2.8, 1.7, 1.3]                     # kWh/m2/day horizontal
DAYLENGTH = [9.6, 10.7, 12.0, 13.3, 14.4, 15.0, 14.7, 13.7, 12.4, 11.1, 9.9, 9.3]      # h
PRECIP = [68, 60, 75, 80, 95, 105, 100, 88, 80, 65, 72, 62]                            # mm/month, 950 mm/yr
PET = [8, 12, 30, 60, 95, 120, 135, 115, 80, 45, 20, 10]                               # mm/month reference ET, 730 mm/yr
STORM_5YR_24H = 90.0    # mm, assumed design depth (typical humid continental range ~75-105 mm)

# Land allocation, m2 (sums to SITE_AREA). Fixed in the first (energy) design and reused by the others.
LAND = {
    "building footprint": FOOTPRINT,
    "solar slope array (meadow beneath)": 350.0,
    "permeable paving, paths and terraces": 900.0,
    "lagoon (open water and emergent shelf)": 400.0,
    "rain gardens / bioretention": 500.0,
    "constructed treatment wetland": 150.0,
    "demonstration gardens (irrigated)": 600.0,
    "native meadow on slopes": 3500.0,
    "oak-hickory woodland on steep slopes": 3600.0,
    "shrubland and woodland edge": SITE_AREA - FOOTPRINT - 350 - 900 - 400 - 500 - 150 - 600 - 3500 - 3600,
}
ROOF_PV_ZONE = 414.0    # m2 of roof given to PV (also the hard rainwater catchment)
ROOF_GREEN = FOOTPRINT - ROOF_PV_ZONE   # m2 green roof, skylight strips and roof terrace planting
assert abs(sum(LAND.values()) - SITE_AREA) < 1e-6
