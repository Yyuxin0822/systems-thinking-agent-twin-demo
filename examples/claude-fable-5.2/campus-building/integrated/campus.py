"""Shared site, climate and occupancy assumptions for all campus-building designs.
The brief gives only: 3,400 m2 campus building, 0.5 ha site, humid subtropical climate. Everything else here is an
assumption made for the benchmark and repeated in each README."""
import calendar

SITE_M2 = 5000.0
GFA_M2 = 3400.0
STOREYS = 2
FOOTPRINT_M2 = GFA_M2 / STOREYS           # 1,700 m2 roof
LAT_DEG = 35.8

# Land budget (m2), fixed across the five designs so they can be integrated without re-planning.
LAND = {
    "building footprint (roof 1,700 m2)": 1700.0,
    "parking and drive, permeable paving (160 m2 under PV canopy)": 600.0,
    "paths, plaza and service yard (cistern below plaza)": 500.0,
    "food-growing land (beds, orchard, hoophouse, compost, wash-pack)": 630.0,
    "treatment wetland": 250.0,
    "bioretention rain garden and infiltration": 300.0,
    "native landscape and trees": 1020.0,
}
assert abs(sum(LAND.values()) - SITE_M2) < 1e-9

# Representative humid subtropical (Koppen Cfa) station: Raleigh-Durham, NC. The brief names no location.
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
PRECIP_MM = [87, 71, 104, 90, 86, 99, 128, 120, 131, 86, 84, 86]            # KRDU monthly means, 1,172 mm/yr (looked up)
TMEAN_C = [5.5, 7.2, 11.0, 16.0, 20.4, 24.8, 26.9, 26.0, 22.6, 16.5, 10.8, 7.0]  # KRDU monthly means (looked up)
ET0_IN = [1.80, 2.23, 3.52, 4.88, 5.45, 5.87, 6.23, 5.41, 4.12, 2.89, 2.02, 1.62]  # NC State Extension, Raleigh area
ET0_MM = [x * 25.4 for x in ET0_IN]                                          # 1,169 mm/yr
# Global horizontal irradiation, kWh/m2/day: recalled from the NREL 30-year flat-plate data manual for Raleigh;
# NOT re-verified online in this run (treated as an assumption, +/-7 % tested in the energy sensitivity).
GHI_KWH_M2_DAY = [2.4, 3.2, 4.3, 5.4, 5.9, 6.2, 6.0, 5.4, 4.5, 3.6, 2.6, 2.1]

YEAR = 2027
DAYS = [calendar.monthrange(YEAR, m)[1] for m in range(1, 13)]
WEEKDAYS = [sum(1 for d in range(1, DAYS[m] + 1) if calendar.weekday(YEAR, m + 1, d) < 5) for m in range(12)]

# Academic calendar: share of full-term occupancy on weekdays in each month (assumption).
OCC = [0.90, 1.00, 0.95, 1.00, 0.70, 0.50, 0.50, 0.80, 1.00, 1.00, 0.95, 0.60]
STUDENTS, STAFF, VISITORS = 300, 40, 20          # people on a full-term weekday (assumption)
TERM_DAY_EQ = sum(w * o for w, o in zip(WEEKDAYS, OCC))   # full-term-equivalent days per year
PERSON_DAYS = {k: n * TERM_DAY_EQ for k, n in (("students", STUDENTS), ("staff", STAFF), ("visitors", VISITORS))}

PERIOD_OP = "2027-01-01/2027-12-31 (one representative operating year on climate normals)"
PERIOD_CON = "2025-07-01/2026-12-31 (18-month construction period)"
SPACE = "Campus building site, 0.5 ha (5,000 m2) parcel to the lot line, humid subtropical climate (Koppen Cfa); " \
        "representative station Raleigh-Durham, NC, 35.8 N"
MODEL_NAME = "Claude Fable 5.2 (claude-fable-5-2)"
RUN_DATE = "2026-12-28"
