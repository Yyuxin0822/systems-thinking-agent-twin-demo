# DTDL export instructions

## Model

Read [model.json](model.json) before exporting. Use these bundled definitions unless the user supplies another agreed model.

- Interfaces: `Twin;2`, `InputTwin;2`, `ProcessTwin;2`, `OutputTwin;2`, and `SpatiotemporalBoundary;2`, all in the `dtmi:com:example:` namespace. The three roles extend Twin. The boundary does not.
- DTDL language context: `dtmi:dtdl:context;2`.
- Twin properties: `name` string, `displayName` string, `system` string, and `stock` Map.
- Twin relationships: `spatiallyContains` targets Twin with no custom properties; `flowsTo` targets Twin with `name` string, `system` string, and `flow` Map; `boundedBy` targets SpatiotemporalBoundary with no custom properties.
- `stock` is keyed by `stockId`. Each entry holds `quantityName` string, `displayName` string, `opening` double, `closing` double, and `unit` string.
- `flow` is keyed by `flowId`. Each entry holds `quantityName` string, `displayName` string, `value` double, and `unit` string.
- `boundarySystemDefinition`, on SpatiotemporalBoundary, is keyed by `system`. Each entry holds `flowUnit` string, `stockUnit` string, and `flowToStockFactor` double.
- `displayName` is a short and intuitive diagram label of up to 30 characters, such as `Battery`. Label each `flow` entry separately, and keep `name` and `quantityName` in full.

Use stable IDs. Stock and flow IDs are unique across the whole graph. Each twin must represent a physical asset, existing or proposed, with an input, process, or output role. Use map entries for quantities and flows between physical source and receiving assets; do not create standalone twins for abstract resources, energy, heat, services, or system labels. Containment is decomposition, not an energy or material transfer. Existing instances of earlier models are not automatically migrated.

## Boundary

- Create one SpatiotemporalBoundary with `spaceExtent` (the site), `period` (the accounting period), and `isEnvironment: true`. It defines the scope of the analysis and is not an asset.
- Create a twin for the site itself, such as the city platform, and link it to the boundary with `boundedBy`. Place on-site assets under it with `spatiallyContains`. Leave off-site assets outside.
- Attach stocks and flows to the assets, not to the site twin or another container.
- In `stockIds` and `flowIds`, set to `true` every stock inside the boundary and every flow with at least one end inside. Omit all others.
- Use `boundaryExchange` for a transfer with no asset at the other end, such as heat loss, evaporation, or seawater intake. It runs from the boundary to the on-site asset, with `direction`, `system`, `quantityName`, `displayName`, `value`, and `unit`. `inflow` enters the asset and `outflow` leaves it. Values are nonnegative. Record each transfer once, as a flow or as an exchange.
- Leave an exchange of unknown size out of the graph. Record it under `unresolved` in `ledger.json` with an ID, asset, direction, system, quantity, unit, and reason.
- Use `boundarySystemDefinition` to record the most common definition of each system requested. A single-system design has one entry, for that system. An integrated design has one entry for each of its systems. Do not add entries for supporting systems.
- Key each entry by the `system` name on that system's twins. Give the flow unit and stock unit it uses most, and the `flowToStockFactor` that converts a flow total into the stock change over `period`, such as 1 for MWh/year and MWh over one year.
- Use one flow unit and one matching stock unit per `system`, such as MWh/year and MWh. Record them in `boundarySystemDefinition` for each requested system, and under `systemUnits` in `ledger.json` for any other `system` name. Give a substance measured in another unit its own `system` name and `flowsTo` link.

## Quantities

Record timing, capacities, assumptions, evidence, boundary status, and unknown quantities in `ledger.json`, identified by stock ID, flow ID, or exchange relationship ID. Omit unquantified map entries rather than substituting zero or text. Keep ledger values consistent with graph values.

Units are plain strings: validate dimensions and conversions in calculations. Keep different resources separate and document mappings such as electricity to stored energy. Do not add undeclared properties to twins, relationships, or quantity objects.

## Explorer files

Deliver `model.json` and `graph.json`, plus the ledger and calculations. Separate twin and relationship files are optional. Include only assets and relationships belonging to the requested design; do not copy unrelated test or example twins. The bundled model defines interfaces, not instance assets.

Each twin uses `$dtId`, `$metadata: { "$model": "<exact model ID>" }`, and declared properties. Each relationship uses `$relationshipId`, `$sourceId`, `$targetId`, `$relationshipName`, and its declared properties.

Use the Explorer JSON envelope with `digitalTwinsFileInfo: { "fileVersion": "1.0.0" }`, `digitalTwinsModels`, and `digitalTwinsGraph: { "digitalTwins": [...], "relationships": [...] }`. Leave `digitalTwinsModels` empty when the models are already loaded; otherwise include the definitions. Explain the prerequisite. Do not substitute Import Jobs API NDJSON.

Check JSON syntax, finite numeric values, boundary references, one `boundarySystemDefinition` entry per requested system, exact model references, inherited property types, map entry structure, `displayName` length, unique IDs, relationship names and endpoints, and containment cycles. Check ledger agreement and numerical balances separately. Distinguish these checks from official DTDL-parser validation and actual Azure import.

Verify the format against current [Explorer documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph) or a recent export. To import: upload models if needed, select Import Graph in Twin Graph, open `graph.json`, review and Save, then query `SELECT * FROM digitaltwins`.

Importing a graph does not clear unrelated twins already in the instance. `SELECT * FROM digitaltwins` includes those existing twins. Use a design-specific ID prefix and provide a query scoped to that prefix when needed; do not delete existing twins unless requested.
