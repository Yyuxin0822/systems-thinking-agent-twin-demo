# Design inputs and provenance

Run: `garden-lake-shoreline/habitat`, prepared 2026-12-28. This is a fixed conceptual design record. Revisions belong in a new run directory; do not overwrite this published run.

## Exact user request

> @Environmental Metabolism Modeling
> Design a habitat system that restores native habitat along the lake shorelines of a public garden, reduces erosion and improves lake water quality. The garden has 24 hectares of lakes and 9.2 km of shoreline, in a humid continental climate. The banks are old turf grass, badly eroded, almost vertical and over 1.5 m high. The lakes have poor water quality and poor aquatic habitat. Save this to the repo https://github.com/Yyuxin0822/systems-thinking-agent-twin-demo/tree/c7c25882bc79f70e616f2da282bd63307a41a39a/examples/gpt-6-astra under garden-lake-shoreline/habitat on the gpt-6-astra branch and do not change it later.
> Use only this prompt and the skill as design inputs, not memory, past chats, Notion, or other cases in the repo. Supporting skills and tools may be used for calculations and presentation. Push the results to the gpt-6-astra branch.

## Permitted design sources

- This prompt: lake area, shoreline length, climate, minimum bank height and qualitative condition.
- Invoked Environmental Metabolism Modeling skill: `skill://user/6ae557603e308191b76b65ac53c68eb5/environmental-metabolism-modeling/SKILL.md` and its `references/dtdl-export.md` and `references/model.json`.
- Explicit design judgments A01-A08 in `ledger.json`. These are assumptions and selected targets, not observations, published performance rates, or measurements.

No memory, past conversation, Notion information, other case design, regional dataset or environmental reference was used to determine this design. The garden's location and native species range are unspecified. A humid continental climate alone cannot establish a native species list.

## Supporting implementation sources

Microsoft's [Azure Digital Twins Explorer documentation](https://learn.microsoft.com/en-us/azure/digital-twins/how-to-use-azure-digital-twins-explorer#importexport-graph), accessed 2026-12-28, was checked only for the model/graph import workflow. It confirms the JSON export/import workflow and DTDL v2 support; exact envelope and field schema follow the bundled skill. The official DTDL parser and an actual Azure import were not run.

Python performs dimensional takeoff and commissioning-inventory reconciliation. Independent local validation checks the exported model, graph and ledger. PDF production is presentation support. None supplies additional environmental design evidence.

## Accounting interpretation

`C0-C1` is before construction to commissioning of the entire proposed package. No real calendar start, duration, annual hydrology or plant establishment rate is invented. Native planting units are accepted live rooted units at commissioning, not biomass. Procurement includes only the accepted installation minimum; rejects and replacements are unresolved.

The cut-prism soil inventory uses original in-situ-equivalent cubic metres, even when tracked after excavation. It is a reference-volume ledger, not a dry-mass proof or truck-load estimate. It excludes unmeasured retained soil. The lake's 24 ha surface is not assigned a fabricated water volume. Existing soil, water, nutrients and biomass have unresolved stocks, not zero stocks.

Blanket units are gross product square metres, including overlap/edge returns. Site areas and blanket product areas must not be added. Toe modules are installed component counts; no mass, service life or anchoring capacity is inferred.

Sensitivity rows are alternative bank-height takeoffs, not simultaneous flows. They map to the same cut-prism and soil-transfer IDs as the base scenario; only the 2 m base scenario is in `graph.json`. The pilot is part of the 7.36 km target. It is not additional treatment or additional quantities.

## Azure inspection

`graph.json` embeds the unchanged five-interface `model.json`. Upload model definitions together if absent; models already present under these IDs must match. Import Graph, review its preview and Save. This does not delete or clear other twins.

Asset and boundary IDs in this run use `glh_`. A scoped query is:

```sql
SELECT * FROM digitaltwins T WHERE T.$dtId IN ['glh_garden','glh_bank','glh_bench','glh_buffer','glh_toe','glh_cut','glh_staging','glh_lakes','glh_deferred','glh_equipment','glh_nursery','glh_supplier','glh_receiver','glh_returns','glh_boundary']
```

The bundled boundary permits only the requested `habitat` definition. Supporting soil, blanket, module, water and nutrient units are linked in `ledger.json`. Stock records have no system field in the agreed model: resolve their system through their ledger IDs rather than summing all stocks on an asset.
