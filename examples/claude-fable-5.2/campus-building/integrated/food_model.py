"""Integrated copy (energy feeds and irrigation are written by the energy and water modules; single-system version in ../food).
Food system for the campus building: reserved growing land, yields, compost loop, cafe demand.
All food-system quantities are kilograms of fresh mass. compute() returns numbers; populate() writes them to a Design."""
import campus as C

SYS, FU, SU = "food", "kg/year", "kg"
UNITS = {SYS: dict(flowUnit=FU, stockUnit=SU, flowToStockFactor=1.0)}
SUPPORT = {"water": dict(flowUnit="m3/year", stockUnit="m3", flowToStockFactor=1.0),
           "energy": dict(flowUnit="MWh/year", stockUnit="MWh", flowToStockFactor=1.0),
           "nitrogen": dict(flowUnit="kg N/year", stockUnit="kg N", flowToStockFactor=1.0)}

AREA = dict(market_garden=380.0, orchard=180.0, hoophouse=40.0, compost_yard=12.0, wash_pack=18.0)     # m2, total 630
BED_SHARE = 0.70                              # share of plot that is bed, the rest paths
YIELD = dict(market_garden=4.0, hoophouse=8.0, orchard=1.2)   # kg/m2.yr: per bed m2, per bed m2, per plot m2 (mature)
RESIDUE = dict(market_garden=0.6, hoophouse=0.5)              # kg residue per kg harvest
ORCHARD = dict(litter=1.0, growth=120.0, biomass_open=900.0)  # kg/m2.yr prunings and leaf fall; kg/yr wood growth
COMPOST_RATE = dict(market_garden=5.0, hoophouse=6.0, orchard=1.5)        # kg finished compost per m2 per year
SOIL_OPEN = dict(market_garden=20.0, hoophouse=20.0, orchard=10.0)        # kg/m2 compost dug in before the year
DECAY = 0.70                                  # share of a year's compost dressing lost as CO2 and water in that year
CULL = 0.10                                   # share of harvest not marketable
MEALS = dict(share=0.30, kg=0.55, produce_share=0.35, waste=0.18)
LANDSCAPE_BROWNS = 1400.0                     # kg/yr leaves and chipped prunings from campus planting
COMPOST = dict(loss=0.60, open=800.0)
SEEDLINGS, SUPPLIES = 40.0, 60.0              # kg/yr transplants to beds; seed and potting mix bought in
N = dict(compost_dm=0.5, compost_n=0.015, available=0.40, harvest_n=0.003)
ENERGY_MWH = dict(compost=1.2, wash_pack=2.5, hoophouse=0.8)
LABOUR_H = dict(beds=1.5, orchard=0.3, compost=150.0, wash_pack=150.0)


def compute(yield_scale=1.0, orchard_scale=1.0, wetland_cuttings=0.0, wood_chips=0.0):
    bed = {"market_garden": AREA["market_garden"] * BED_SHARE, "hoophouse": AREA["hoophouse"] * BED_SHARE, "orchard": AREA["orchard"]}
    h = {"market_garden": bed["market_garden"] * YIELD["market_garden"] * yield_scale,
         "hoophouse": bed["hoophouse"] * YIELD["hoophouse"] * yield_scale,
         "orchard": bed["orchard"] * YIELD["orchard"] * yield_scale * orchard_scale}
    res = {"market_garden": h["market_garden"] * RESIDUE["market_garden"], "hoophouse": h["hoophouse"] * RESIDUE["hoophouse"],
           "orchard": AREA["orchard"] * ORCHARD["litter"]}
    harvest = sum(h.values())
    culls = harvest * CULL
    market = harvest - culls
    pd = sum(C.PERSON_DAYS.values())
    meals = pd * MEALS["share"]
    food_in = meals * MEALS["kg"]
    produce = food_in * MEALS["produce_share"]
    scraps = food_in * MEALS["waste"]
    eaten = food_in - scraps
    bought = food_in - market
    comp_in = culls + sum(res.values()) + scraps + LANDSCAPE_BROWNS + wetland_cuttings + wood_chips
    comp_loss = comp_in * COMPOST["loss"]
    finished = comp_in - comp_loss
    app = {k: bed[k] * COMPOST_RATE[k] for k in bed}
    comp_close = COMPOST["open"] + finished - sum(app.values())
    soil_open = {k: bed[k] * SOIL_OPEN[k] for k in bed}
    decay = {k: app[k] * DECAY for k in bed}
    soil_close = {k: soil_open[k] + app[k] - decay[k] for k in bed}
    assim = {"market_garden": h["market_garden"] + res["market_garden"] - SEEDLINGS,
             "hoophouse": h["hoophouse"] + res["hoophouse"] + SEEDLINGS - SUPPLIES,
             "orchard": h["orchard"] + res["orchard"] + ORCHARD["growth"]}
    n_supply = (app["market_garden"] + app["hoophouse"]) * N["compost_dm"] * N["compost_n"]
    n_harvest = (h["market_garden"] + h["hoophouse"]) * N["harvest_n"]
    labour = (bed["market_garden"] + bed["hoophouse"]) * LABOUR_H["beds"] + AREA["orchard"] * LABOUR_H["orchard"] + LABOUR_H["compost"] + LABOUR_H["wash_pack"]
    return dict(bed=bed, harvest=h, harvest_total=harvest, residue=res, culls=culls, market=market, meals=meals, food_in=food_in,
                produce_demand=produce, scraps=scraps, eaten=eaten, bought=bought, compost_in=comp_in, compost_loss=comp_loss, finished=finished,
                application=app, compost_open=COMPOST["open"], compost_close=comp_close, soil_open=soil_open, soil_close=soil_close, decay=decay,
                assimilation=assim, produce_share=market / produce, food_share=market / food_in, land_m2=sum(AREA.values()),
                land_share=sum(AREA.values()) / C.SITE_M2, growing_m2=AREA["market_garden"] + AREA["orchard"] + AREA["hoophouse"],
                n_supply=n_supply, n_available=n_supply * N["available"], n_harvest=n_harvest, labour_h=labour,
                wetland_cuttings=wetland_cuttings, wood_chips=wood_chips, energy_MWh=sum(ENERGY_MWH.values()))


def populate(D, r, irrigation=None, support=True, energy=True):
    """irrigation: {'market_garden': m3, 'orchard': m3, 'hoophouse': m3} from the water design (supporting system)."""
    yr = "total over the operating year (mature planting, year 5 onward)"
    site = D.twin("site", "process", "Campus site, 0.5 ha parcel (container for on-site assets)", "Campus site 0.5 ha", SYS)
    bld = D.twin("building", "output", "Campus building, 3,400 m2 GFA (houses the cafe and teaching kitchen)", "Campus building", SYS, parent=site)
    mg = D.twin("market-garden", "input", "Market garden, 380 m2 plot with 266 m2 of raised and in-ground beds", "Market garden beds", SYS, parent=site)
    orc = D.twin("orchard", "input", "Orchard and food forest, 180 m2: about 12 fruit and nut trees over berries and herbs", "Orchard & food forest", SYS, parent=site)
    hoop = D.twin("hoophouse", "input", "Hoophouse, 40 m2 with 28 m2 of beds, for season extension and transplants", "Hoophouse", SYS, parent=site)
    wash = D.twin("wash-pack", "process", "Wash-pack station, cool store and tool shed, 18 m2", "Wash-pack & cool store", SYS, parent=site)
    comp = D.twin("compost", "process", "Compost yard, 12 m2: in-vessel rotary composter and three curing bays", "Compost yard", SYS, parent=site)
    cafe = D.twin("cafe", "output", "Campus cafe and teaching kitchen", "Cafe & teaching kitchen", SYS, parent=bld)
    land = D.twin("landscape", "input", "Native landscape and trees, 1,020 m2 (leaf litter and chipped prunings)", "Native landscape & trees", SYS, parent=site)
    sup = D.twin("food-suppliers", "input", "Regional food suppliers (off site)", "Regional food suppliers", SYS, onsite=False)
    seed = D.twin("garden-supplier", "input", "Seed and garden supplier (off site)", "Seed & garden supplier", SYS, onsite=False)
    D.set_site(site)
    tb = "opening 2027-01-01, closing 2027-12-31"
    grow = (("market_garden", mg, "mg", "market garden"), ("hoophouse", hoop, "hoop", "hoophouse"), ("orchard", orc, "orchard", "orchard"))
    for k, tw, key, nm in grow:
        D.stock(tw, f"soil_{key}", f"compost-derived organic matter in the {nm} soil (as-applied mass)", "Soil organic amendment", r["soil_open"][k], r["soil_close"][k], SU, SYS,
                basis="assumption", method=f"opening {SOIL_OPEN[k]:.0f} kg/m2 dug in before the year; closing = opening + dressing - 70 % decay", timeBasis=tb)
        D.flow(comp, tw, f"compost_{key}", f"finished compost spread on the {nm}", "Finished compost", r["application"][k], FU, SYS,
               basis="assumption", method=f"{COMPOST_RATE[k]:g} kg/m2 x {r['bed'][k]:.0f} m2", timeBasis=yr)
        D.exchange(tw, f"assim-{key}", "inflow", f"{nm}: plant mass built from air, water and soil (net assimilation)", "Net plant growth", r["assimilation"][k], FU, SYS,
                   basis="closure", method="harvest + residues + wood growth + transplants out - transplants and supplies in", timeBasis=yr)
        D.exchange(tw, f"decay-{key}", "outflow", f"{nm}: compost decomposed to CO2 and water in the soil", "Soil decomposition", r["decay"][k], FU, SYS,
                   basis="assumption", method="70 % of the year's compost dressing", timeBasis=yr)
        D.flow(tw, wash, f"harvest_{key}", f"harvest from the {nm}", "Harvest", r["harvest"][k], FU, SYS, basis="assumption",
               method={"market_garden": "4.0 kg per m2 of bed", "hoophouse": "8.0 kg per m2 of bed", "orchard": "1.2 kg per m2 of plot at maturity"}[k] + " (assumption from general horticultural ranges)", timeBasis=yr)
        D.flow(tw, comp, f"residue_{key}", f"crop residues, prunings and leaf fall from the {nm}", "Crop residues", r["residue"][k], FU, SYS, basis="assumption",
               method={"market_garden": "0.6 kg per kg harvest", "hoophouse": "0.5 kg per kg harvest", "orchard": "1.0 kg per m2"}[k], timeBasis=yr)
    D.stock(orc, "orchard_biomass", "standing woody biomass of trees and shrubs", "Tree & shrub biomass", ORCHARD["biomass_open"], ORCHARD["biomass_open"] + ORCHARD["growth"], SU, SYS,
            basis="assumption", method="about 12 trees and shrubs, 120 kg/yr growth", timeBasis=tb)
    D.flow(hoop, mg, "seedlings", "transplants raised in the hoophouse for the beds", "Transplants", SEEDLINGS, FU, SYS, basis="assumption", method="estimate", timeBasis=yr)
    D.flow(seed, hoop, "supplies", "seed and potting mix bought in", "Seed & potting mix", SUPPLIES, FU, SYS, basis="assumption", method="estimate", timeBasis=yr)
    D.flow(wash, cafe, "produce", "washed, packed produce to the cafe and teaching kitchen", "Campus-grown produce", r["market"], FU, SYS, basis="calculated", method="harvest less 10 % culls", timeBasis=yr)
    D.flow(wash, comp, "culls", "unmarketable produce and trimmings", "Culls & trimmings", r["culls"], FU, SYS, basis="assumption", method="10 % of harvest", timeBasis=yr)
    D.flow(sup, cafe, "bought_food", "food bought from regional suppliers", "Purchased food", r["bought"], FU, SYS, basis="calculated",
           method="food served (30 % of person-days x 0.55 kg per meal) minus campus-grown produce", timeBasis=yr)
    D.flow(cafe, comp, "scraps", "kitchen trimmings and plate waste", "Food scraps", r["scraps"], FU, SYS, basis="assumption", method="18 % of food served", timeBasis=yr)
    D.exchange(cafe, "eaten", "outflow", "food eaten by building occupants", "Food eaten", r["eaten"], FU, SYS, basis="closure", method="food served minus scraps", timeBasis=yr)
    D.flow(land, comp, "browns", "leaf litter and chipped prunings for compost carbon", "Leaves & wood chips", LANDSCAPE_BROWNS, FU, SYS, basis="assumption", method="estimate for 1,020 m2 of trees and planting", timeBasis=yr)
    D.exchange(land, "assim-landscape", "inflow", "landscape: plant mass shed as litter and prunings (net assimilation)", "Net plant growth", LANDSCAPE_BROWNS, FU, SYS,
               basis="closure", method="equals litter and prunings collected", timeBasis=yr)
    D.stock(comp, "compost_stock", "compost in the composter, curing bays and finished store", "Compost in process", r["compost_open"], r["compost_close"], SU, SYS,
            basis="calculated", method="opening 800 kg (assumption) + finished compost - compost spread", timeBasis=tb, capacity="three bays of about 2 m3 each")
    D.exchange(comp, "compost-loss", "outflow", "water vapour and CO2 released during composting", "Composting losses", r["compost_loss"], FU, SYS,
               basis="assumption", method="60 % of feedstock fresh mass", timeBasis=yr)
    D.unresolved("landscape-biomass", land, "inflow", SYS, "growth and standing biomass of the native landscape", SU, "not modelled; only the litter collected for compost is recorded",
                 "landscape balance closes only through a closure term")
    D.unresolved("wash-water", wash, "inflow", "water", "wash water for produce", "m3/year", "small and not estimated; it is part of the building's potable demand in the water design",
                 "water balance of the food assets is incomplete")
    if support:
        K = D.K
        # nitrogen check flows
        nm = "compost mass x 50 % dry matter x 1.5 % N"
        D.flow(comp, mg, "n_compost_mg", "nitrogen in compost spread on the market garden", "Compost nitrogen", r["application"]["market_garden"] * N["compost_dm"] * N["compost_n"], "kg N/year", "nitrogen", basis="assumption", method=nm, timeBasis=yr)
        D.flow(comp, hoop, "n_compost_hoop", "nitrogen in compost spread in the hoophouse", "Compost nitrogen", r["application"]["hoophouse"] * N["compost_dm"] * N["compost_n"], "kg N/year", "nitrogen", basis="assumption", method=nm, timeBasis=yr)
        D.flow(mg, wash, "n_harvest_mg", "nitrogen removed in market garden harvest", "Harvest nitrogen", r["harvest"]["market_garden"] * N["harvest_n"], "kg N/year", "nitrogen", basis="assumption", method="0.3 % N in fresh vegetables", timeBasis=yr)
        D.flow(hoop, wash, "n_harvest_hoop", "nitrogen removed in hoophouse harvest", "Harvest nitrogen", r["harvest"]["hoophouse"] * N["harvest_n"], "kg N/year", "nitrogen", basis="assumption", method="0.3 % N in fresh vegetables", timeBasis=yr)
        D.unresolved("n-losses", mg, "outflow", "nitrogen", "leaching, denitrification, fixation, residue return and soil nitrogen stock change", "kg N/year", "no nitrogen cycle model was built", "nitrogen balances are incomplete; only supply against harvest removal is checked")
        swb = D.twin("switchboard", "input", "Main switchboard (energy system) supplying the food assets", "Main switchboard", "energy", parent=bld) if energy else None
        for tw, key, k2, desc in () if not energy else ((comp, "compost", "compost", "in-vessel composter drive and fan"), (wash, "washpack", "wash_pack", "cool store and wash-pack station"), (hoop, "hoop", "hoophouse", "hoophouse fans and propagation mats")):
            D.flow(swb, tw, f"el_{key}", f"electricity for the {desc}", "Electricity", ENERGY_MWH[k2], "MWh/year", "energy", basis="assumption", method="estimate", timeBasis=yr)
            D.exchange(tw, f"heat-{key}", "outflow", f"{desc}: dissipated as heat", "Dissipated heat", ENERGY_MWH[k2], "MWh/year", "energy", basis="closure", method="all electricity ends as heat", timeBasis=yr)
        if irrigation:
            rec = D.twin("reclaim-plant", "input", "Reclaimed-water plant (water system): sand filter, UV and 20 m3 tank", "Reclaimed water tank & UV", "water", parent=site)
            for k, tw, key, nm_ in grow:
                D.flow(rec, tw, f"irrigation_{key}", f"reclaimed water for drip irrigation of the {nm_}", "Drip irrigation", irrigation[k], "m3/year", "water",
                       basis="calculated", method="daily water balance of the water design (water_model.py), split by area and crop need", timeBasis=yr)
        D.kpi(id="F2", name="share of cafe fruit and vegetables grown on site (own target: at least 25 %)", kind="own target",
              num=[f"{K}_f_produce"], denConst=round(r["produce_demand"], 6), op=">=", target=0.25, reported=round(r["produce_share"], 6), unit="ratio",
              definition="Campus-grown produce delivered to the cafe divided by the cafe's fruit and vegetable use (35 % of food served by mass).")
        D.kpi(id="F3", name="on-site organic residues composted on site (own target: 100 %, none sent off site)", kind="own target",
              num=[f"{K}_f_residue_mg", f"{K}_f_residue_hoop", f"{K}_f_residue_orchard", f"{K}_f_culls", f"{K}_f_scraps", f"{K}_f_browns"],
              denConst=round(r["compost_in"] - r["wetland_cuttings"] - r["wood_chips"], 6), op=">=", target=1.0, reported=1.0, unit="ratio",
              definition="Residues, culls, food scraps and leaf litter sent to the compost yard divided by the amounts generated; the graph has no organic-waste flow leaving the site.")
        D.kpi(id="F4", name="finished compost made / compost spread (own target: at least 1, no bought fertiliser)", kind="own target",
              num=[f"{K}_f_residue_mg", f"{K}_f_residue_hoop", f"{K}_f_residue_orchard", f"{K}_f_culls", f"{K}_f_scraps", f"{K}_f_browns"],
              numMinus=[f"{D.P}-x-compost-loss"], den=[f"{K}_f_compost_mg", f"{K}_f_compost_hoop", f"{K}_f_compost_orchard"], op=">=", target=1.0,
              reported=round(r["finished"] / sum(r["application"].values()), 6), unit="ratio")
        D.kpi(id="F5", name="compost nitrogen spread / nitrogen removed in vegetable harvest (own target: at least 2.5, since about 40 % is plant-available)", kind="own target",
              num=[f"{K}_f_n_compost_mg", f"{K}_f_n_compost_hoop"], den=[f"{K}_f_n_harvest_mg", f"{K}_f_n_harvest_hoop"], op=">=", target=1.0 / N["available"],
              reported=round(r["n_supply"] / r["n_harvest"], 6), unit="ratio")
    return dict(site=site, building=bld, market_garden=mg, orchard=orc, hoophouse=hoop, wash_pack=wash, compost=comp, cafe=cafe, landscape=land)
