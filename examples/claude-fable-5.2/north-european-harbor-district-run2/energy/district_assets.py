"""Asset registry for the harbor district: key -> (role, name, displayName, primary system, on-site, parent)."""
SPACE = "New urban district on a former industrial harbor, North European harbor city: 200 ha (150 ha land, 50 ha water)"
PERIOD = "2035-01-01/2035-12-31 (one year at full build-out)"
POP, APTS, AREA_M2 = 25_000, 11_000, 1_000_000

ASSETS = {
    "site": ("Process", "Harbor district site (200 ha: 150 ha land, 50 ha water)", "Harbor district site", "shared", True, None),
    "apts": ("Process", "Apartment buildings (11,000 dwellings, 1,000,000 m² heated floor area, 25,000 residents)", "Apartment buildings", "shared", True, "site"),
    # energy
    "pv": ("Input", "Rooftop photovoltaic arrays (50,000 m², about 9 MWp)", "Rooftop PV arrays", "energy", True, "site"),
    "st": ("Input", "Rooftop solar thermal collectors (10,000 m²)", "Solar thermal collectors", "energy", True, "site"),
    "sub": ("Process", "District substation and low-voltage microgrid", "District substation", "energy", True, "site"),
    "batt": ("Process", "District battery storage (10 MWh)", "District battery", "energy", True, "site"),
    "dh": ("Process", "District heating network (low-temperature, 70/40 °C)", "District heating network", "energy", True, "site"),
    "ecentre": ("Process", "Harbor energy centre (heat pumps, peak boiler, heat storage; about 1 ha on the quay)", "Harbor energy centre", "energy", True, "site"),
    "tank": ("Process", "Hot-water accumulator tank (5,000 m³)", "Heat storage tank", "energy", True, "ecentre"),
    "wwhp": ("Process", "Treated-wastewater heat pump", "Wastewater heat pump", "energy", True, "ecentre"),
    "swhp": ("Process", "Seawater heat pump with harbor intake (7 MW heat)", "Seawater heat pump", "energy", True, "ecentre"),
    "boiler": ("Process", "Wood-pellet peak boiler with silo (12 MW)", "Pellet peak boiler", "energy", True, "ecentre"),
    "wte": ("Process", "City waste-to-energy combined heat and power plant (off-site)", "Waste-to-energy CHP plant", "energy", False, None),
    "wwtp": ("Process", "Wastewater treatment plant, dedicated district line (off-site, adjacent)", "Wastewater treatment plant", "water", False, None),
    "dig": ("Process", "Anaerobic digesters for sludge and food waste (at the treatment plant)", "Anaerobic digesters", "waste", False, None),
    "bchp": ("Process", "Biogas combined heat and power engine (at the treatment plant)", "Biogas CHP engine", "energy", False, None),
    "grid": ("Input", "Regional electricity grid with green-labelled supply contract", "Green-label grid supply", "energy", False, None),
    "pellets": ("Input", "Regional wood-pellet supplier depot", "Wood-pellet supplier", "energy", False, None),
    "citydh": ("Output", "City district heating network (off-site)", "City heating network", "energy", False, None),
    "farm": ("Output", "Regional farmland receiving digestate", "Farmland (digestate)", "waste", False, None),
    # water
    "waterworks": ("Input", "City waterworks and trunk main", "City waterworks", "water", False, None),
    "wnet": ("Process", "District drinking-water network", "Drinking-water network", "water", True, "site"),
    "gwu": ("Process", "Block greywater recycling units (serving 50% of apartments)", "Greywater recycling units", "water", True, "site"),
    "sewer": ("Process", "Separate sanitary sewer network with pumping stations", "Sanitary sewer", "water", True, "site"),
    "groofs": ("Input", "Green roofs (9 ha)", "Green roofs", "water", True, "site"),
    "hroofs": ("Input", "Hard roofs with downpipes (8 ha)", "Hard roofs", "water", True, "site"),
    "raing": ("Process", "Courtyard rain gardens (1.2 ha bioretention)", "Courtyard rain gardens", "water", True, "site"),
    "streets": ("Input", "Streets and paved areas (38 ha)", "Streets and paved areas", "water", True, "site"),
    "swales": ("Process", "Street bioswales and filter basins (2.5 ha)", "Bioswales and filter basins", "water", True, "site"),
    "parks": ("Input", "Parks and green spaces (80 ha)", "Parks and green spaces", "water", True, "site"),
    "quays": ("Input", "Permeable squares and quays (10 ha)", "Permeable squares and quays", "water", True, "site"),
    "canal": ("Process", "Stormwater canals and wetland ponds (5 ha)", "Stormwater canals and ponds", "water", True, "site"),
    "harbor": ("Output", "Harbor basin with outfalls (50 ha water area)", "Harbor basin", "water", True, "site"),
    # waste
    "vac": ("Process", "Stationary vacuum waste collection network and terminal", "Vacuum waste terminal", "waste", True, "site"),
    "recy": ("Process", "Block recycling rooms", "Block recycling rooms", "waste", True, "site"),
    "reuse": ("Process", "District reuse and recycling centre (0.5 ha)", "Reuse and recycling centre", "waste", True, "site"),
    "mrf": ("Process", "Regional material recovery facility (off-site)", "Material recovery facility", "waste", False, None),
    "weee": ("Process", "Electronics and hazardous-waste treatment facility (off-site)", "E-waste and hazardous plant", "waste", False, None),
    "recind": ("Output", "Regional recycling industries (paper, glass, metal, plastics, textiles)", "Recycling industries", "waste", False, None),
    "landfill": ("Output", "Regional landfill including hazardous-residue cell (off-site)", "Regional landfill", "waste", False, None),
    "aggr": ("Output", "Construction sites using sorted bottom-ash aggregate (off-site)", "Bottom-ash aggregate users", "waste", False, None),
}
