# Floating city run 2: food (Claude Fable 5.2)

Brief: *Design a net-positive food system for this city* (the floating city of run 2: 6.3 hectares, 12,000 people).

Generated on 2026-12-25 with the `environmental-metabolism-modeling` skill (`AgentTwin/skills_v2`, model `dtmi:com:example:Twin;2` with a spatiotemporal boundary). The setting follows the energy, water and waste designs in `../energy`, `../water` and `../waste`, which were read and not changed. This is a concept model on stated assumptions, not a construction design.

## Result

The design is net-positive by **+5,109 Gcal/yr of food energy (+52 % of the city's supply)** in a typical year and +166 Gcal (+1.6 %) in a hard year, but **only through a 1,225 ha leased sea mustard farm, 194 times the platform area**, whose harvest is sold on the mainland. The city does not feed itself: it still buys 99 % of its food energy. The platforms themselves grow 0.4 % of the city's food energy and 24 % of its vegetables.

| Asset | Size | Year |
|---|---|---|
| Rooftop greenhouses | 8,000 m2 | 272 t vegetables |
| Vertical farm | 250 m2 of lit shelves | 15 t leafy greens |
| Market hall with cold store | 16.6 t/day | 6,071 t supplied to the city |
| Sea mustard rope farm off Gijang (off-platform) | 1,225 ha | 32,953 t: 88 t to the city, 32,865 t sold on the mainland |
| Busan wholesale markets (off-platform) | | 5,697 t and 9,680 Gcal bought |

The city eats 4,818 t/yr (2,000 kcal per person per day) and wastes 1,253 t, the figure the waste design uses. Growing takes 229 MWh of electricity, 800 MWh of heat and 4,326 m3 of reclaimed water, all from surpluses of the other designs.

## How "net-positive" is defined

Food energy the city and its sea farm sell to the mainland, minus food energy the city buys from the mainland, over one year, in Gcal (million kcal). The two sides are different foods: sea mustard out, a whole diet in. The analysis boundary is the 6.3 ha of platforms; the sea farm, the wholesale markets and the seaweed buyers are outside it. Counting a dedicated off-platform farm follows the energy design, which counted an offshore wind turbine.

## What the checks found

- All balances close: fresh mass and food energy on the market hall and buildings and for the city as a whole, water on both growers, electricity and heat. See `checks.txt` (58 passes, no unexpected failure).
- Two goals fail and are reported as failing: net-positive inside the 6.3 ha (0.4 %), and a sea farm within the 12.6 ha of water the energy design allowed itself (inside that limit the balance is -98 %).
- Sizing: 20 on-platform options were scanned (greenhouses 0 to 11,000 m2, vertical farm 0 to 2,000 m2). The first pass took a 500 m2 vertical farm, which needed more electricity than the waste engine has spare in its hard year, so it was cut to 250 m2. The sea farm is the smallest, in 25 ha steps, that stays positive in the hard year; a typical year alone would need 900 ha.
- Fits the other designs: electricity 229 of 338 MWh spare (hard year of the waste design), heat 800 of 1,063 MWh, reclaimed water 4,326 of 144,938 m3, greenhouses 8,000 of 11,025 m2 of roof without solar panels.
- Fragile points: everything rests on the sea farm yield, a 1980s national figure of 26.9 t/ha. Halve it and the balance is -24 %. The vertical farm uses 65 % of the growing electricity for 5 % of the platform harvest.
- Untested: whether 12 km2 of sea can be leased, effects on existing seaweed growers, a market for 32,865 t/yr of sea mustard, food safety of reclaimed-water irrigation, roof loading, protein and nutrient adequacy.
- Not done: DTDL parser validation, Azure import, crop and seaweed growth models, nutrient balance, cost. Diet mass and energy, food energy per tonne, greenhouse heat and electricity are assumptions; greenhouse yield is for Dutch lettuce (see `ledger.json`).

## Files

- `graph.json`: 13 twins and 37 relationships for Azure Digital Twins Explorer, with the model definitions included.
- `model.json`: the agreed model, copied unchanged from the skill.
- `ledger.json`: KPIs, capacities, every stock, flow and boundary exchange with its basis, assumptions and sources, unresolved quantities, schema limitations, and the links to the other three designs.
- `results.json`: simulation output, including the option scan, monthly table, hard year and sensitivities.
- `simulate.py`, `build.py`, `check.py`: the calculation, the graph and ledger builder, and the checks. `checks.txt` is the check log.

Rebuild: `python3 simulate.py && python3 build.py && python3 check.py` (Python 3 standard library).

Import: in Azure Digital Twins Explorer choose Twin Graph, Import Graph, open `graph.json`, review and Save. Twin IDs start with `FC2F-`: `SELECT * FROM digitaltwins WHERE STARTSWITH($dtId, 'FC2F-')`. `FC2F-switchgear`, `FC2F-reclaimed-tanks`, `FC2F-biogas-engine` and `FC2F-waste-rooms` repeat assets of the other designs so this graph imports on its own.
