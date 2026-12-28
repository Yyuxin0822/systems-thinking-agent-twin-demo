"""Independent local checks of the run2 environmental-metabolism export.

Uses only Python's standard library and the four JSON files beside this script.
It does not run the generator, contact Azure, or certify physical performance.
On failure it exits nonzero and does not create/replace validation.json.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path


BASE = Path(__file__).resolve().parent
TWIN = "dtmi:com:example:Twin;2"
BOUNDARY = "dtmi:com:example:SpatiotemporalBoundary;2"
ROLES = {
    "input": "dtmi:com:example:InputTwin;2",
    "process": "dtmi:com:example:ProcessTwin;2",
    "output": "dtmi:com:example:OutputTwin;2",
}
TOLERANCE_T = 1e-7
# Canonical JSON digest of the model bundled with the authorized skill.
# This pins the agreed definitions independently of embedded graph definitions.
AGREED_MODEL_SHA256 = "2716264c5deac4a8d6183ccfdedef9eea0568acfb207e4794b12b2712827758a"


class ValidationError(Exception):
    pass


def require(condition, message):
    if not condition:
        raise ValidationError(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValidationError(f"Nonfinite JSON numeric constant: {value}")


def finite_tree(value, where):
    if isinstance(value, float):
        require(math.isfinite(value), f"{where}: nonfinite numeric value")
    elif isinstance(value, dict):
        for key, child in value.items():
            finite_tree(child, f"{where}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            finite_tree(child, f"{where}[{index}]")


def read_json(name):
    data = json.loads(
        (BASE / name).read_text(encoding="utf-8-sig"),
        object_pairs_hook=unique_object,
        parse_constant=reject_constant,
    )
    finite_tree(data, name)
    return data


def exact_keys(value, expected, where):
    require(isinstance(value, dict), f"{where}: expected an object")
    expected = set(expected)
    require(set(value) == expected,
            f"{where}: missing={sorted(expected - set(value))}; "
            f"undeclared={sorted(set(value) - expected)}")


def label(value, where):
    require(isinstance(value, str) and 1 <= len(value) <= 30,
            f"{where}: displayName must contain 1..30 characters")


def close(actual, expected, where):
    require(not isinstance(actual, bool) and isinstance(actual, (int, float)),
            f"{where}: expected a numeric value")
    require(math.isclose(actual, expected, abs_tol=TOLERANCE_T, rel_tol=1e-12),
            f"{where}: {actual!r} disagrees with independently derived {expected!r}")


def main():
    model = read_json("model.json")
    graph = read_json("graph.json")
    ledger = read_json("ledger.json")
    calculations = read_json("calculations.json")
    checks = []

    require(isinstance(model, list), "model.json must contain an interface array")
    canonical_model = json.dumps(model, sort_keys=True, separators=(",", ":")).encode()
    require(hashlib.sha256(canonical_model).hexdigest() == AGREED_MODEL_SHA256,
            "model.json differs from the exact agreed bundled model definitions")
    interfaces = {}
    schemas = {}
    for interface in model:
        mid = interface.get("@id")
        require(mid not in interfaces, f"Duplicate model ID: {mid}")
        require(interface.get("@type") == "Interface", f"{mid}: not an Interface")
        require(interface.get("@context") == "dtmi:dtdl:context;2",
                f"{mid}: incorrect DTDL context")
        interfaces[mid] = interface
        for schema in interface.get("schemas", []):
            sid = schema["@id"]
            require(sid not in schemas, f"Duplicate named schema: {sid}")
            schemas[sid] = schema
    require(set(interfaces) == {TWIN, BOUNDARY, *ROLES.values()},
            "The exact five bundled interface IDs are required")
    for rid in ROLES.values():
        require(interfaces[rid].get("extends") == TWIN,
                f"{rid}: must extend the bundled Twin model")
    require("extends" not in interfaces[BOUNDARY], "Boundary must not extend Twin")

    def ancestors(mid, active=None):
        active = set() if active is None else active
        require(mid in interfaces, f"Unknown model reference: {mid}")
        require(mid not in active, f"Model inheritance cycle at {mid}")
        parents = interfaces[mid].get("extends", [])
        parents = [parents] if isinstance(parents, str) else parents
        result = {mid}
        for parent in parents:
            result |= ancestors(parent, active | {mid})
        return result

    def contents(mid):
        found = {}
        for aid in sorted(ancestors(mid)):
            for item in interfaces[aid].get("contents", []):
                require(item["name"] not in found,
                        f"Duplicate inherited content: {mid}.{item['name']}")
                found[item["name"]] = item
        return found

    def schema_check(value, schema, where):
        if isinstance(schema, str):
            if schema in schemas:
                return schema_check(value, schemas[schema], where)
            if schema == "string":
                require(isinstance(value, str), f"{where}: expected string")
            elif schema == "boolean":
                require(type(value) is bool, f"{where}: expected boolean")
            elif schema == "double":
                require(type(value) in (int, float) and math.isfinite(value),
                        f"{where}: expected finite number, excluding booleans")
            else:
                raise ValidationError(f"Unsupported schema: {schema}")
            return
        kind = schema.get("@type")
        if kind == "Object":
            fields = {f["name"]: f["schema"] for f in schema["fields"]}
            exact_keys(value, fields, where)
            for key, field_schema in fields.items():
                schema_check(value[key], field_schema, f"{where}.{key}")
            if "displayName" in fields:
                label(value["displayName"], f"{where}.displayName")
        elif kind == "Map":
            require(isinstance(value, dict), f"{where}: expected map object")
            for key, item in value.items():
                schema_check(key, schema["mapKey"]["schema"], f"{where} key")
                require(bool(key), f"{where}: empty map key")
                schema_check(item, schema["mapValue"]["schema"], f"{where}.{key}")
        elif kind == "Enum":
            schema_check(value, schema["valueSchema"], where)
            require(value in {x["enumValue"] for x in schema["enumValues"]},
                    f"{where}: invalid enum value {value!r}")
        else:
            raise ValidationError(f"{where}: unsupported schema kind {kind}")

    exact_keys(graph, {"digitalTwinsFileInfo", "digitalTwinsModels", "digitalTwinsGraph"},
               "graph.json")
    require(graph["digitalTwinsFileInfo"] == {"fileVersion": "1.0.0"},
            "Incorrect Explorer file version envelope")
    require(graph["digitalTwinsModels"] == model,
            "Embedded model definitions differ from model.json")
    exact_keys(graph["digitalTwinsGraph"], {"digitalTwins", "relationships"},
               "digitalTwinsGraph")
    twin_list = graph["digitalTwinsGraph"]["digitalTwins"]
    rel_list = graph["digitalTwinsGraph"]["relationships"]
    require(isinstance(twin_list, list) and isinstance(rel_list, list),
            "Twins and relationships must be arrays")

    twins = {}
    stock_records = {}
    all_ids = set()

    def claim(identifier, category):
        require(isinstance(identifier, str) and identifier.startswith("ftp2_"),
                f"{category}: expected nonempty run2-prefixed ID: {identifier!r}")
        require(identifier not in all_ids, f"Duplicate global ID: {identifier}")
        all_ids.add(identifier)

    for twin in twin_list:
        tid = twin.get("$dtId")
        claim(tid, "twin")
        exact_keys(twin.get("$metadata"), {"$model"}, f"{tid}.$metadata")
        mid = twin["$metadata"]["$model"]
        require(mid in {BOUNDARY, *ROLES.values()}, f"{tid}: exact role/boundary model required")
        properties = {key: item for key, item in contents(mid).items()
                      if item["@type"] == "Property"}
        exact_keys(twin, {"$dtId", "$metadata", *properties}, tid)
        for key, prop in properties.items():
            schema_check(twin[key], prop["schema"], f"{tid}.{key}")
        if mid != BOUNDARY:
            label(twin["displayName"], f"{tid}.displayName")
            for sid, record in twin["stock"].items():
                claim(sid, "stock")
                require(record["opening"] >= 0 and record["closing"] >= 0,
                        f"{sid}: stock levels must be nonnegative")
                stock_records[sid] = {"asset": tid, **record}
        twins[tid] = twin
    checks.append("Exact model references, inherited properties, map schemas, and no undeclared twin properties")

    boundaries = [t for t in twins.values() if t["$metadata"]["$model"] == BOUNDARY]
    require(len(boundaries) == 1, "Exactly one spatiotemporal boundary is required")
    boundary = boundaries[0]
    bid = boundary["$dtId"]
    require(boundary["isEnvironment"] is True, "Boundary isEnvironment must be true")
    require(boundary["spaceExtent"].strip() and boundary["period"].strip(),
            "Boundary space extent and period must be nonempty")
    assets = {tid: t for tid, t in twins.items() if tid != bid}
    rels = {}
    flow_records = {}
    exchange_records = {}
    children = defaultdict(set)
    bounded_roots = set()
    edge_keys = set()
    for rel in rel_list:
        rid = rel.get("$relationshipId")
        claim(rid, "relationship")
        src, dst, name = rel.get("$sourceId"), rel.get("$targetId"), rel.get("$relationshipName")
        require(src in twins and dst in twins, f"{rid}: relationship endpoint does not exist")
        require(src != dst, f"{rid}: self relationship is not meaningful in this design")
        source_model = twins[src]["$metadata"]["$model"]
        declared = contents(source_model).get(name)
        require(declared is not None and declared["@type"] == "Relationship",
                f"{rid}: relationship {name!r} is not declared on source model")
        require(declared["target"] in ancestors(twins[dst]["$metadata"]["$model"]),
                f"{rid}: target model does not match relationship target")
        props = {p["name"]: p for p in declared.get("properties", [])}
        exact_keys(rel, {"$relationshipId", "$sourceId", "$targetId", "$relationshipName", *props}, rid)
        for key, prop in props.items():
            schema_check(rel[key], prop["schema"], f"{rid}.{key}")
        if name in {"boundedBy", "spatiallyContains"}:
            edge = (src, dst, name)
            require(edge not in edge_keys, f"Duplicate hierarchy/boundary link: {edge}")
            edge_keys.add(edge)
        if name == "spatiallyContains":
            children[src].add(dst)
        elif name == "boundedBy":
            require(dst == bid, f"{rid}: wrong boundary")
            bounded_roots.add(src)
        elif name == "flowsTo":
            require(bool(rel["flow"]), f"{rid}: empty flow map")
            for fid, record in rel["flow"].items():
                claim(fid, "flow")
                require(record["value"] >= 0, f"{fid}: negative flow magnitude")
                flow_records[fid] = {"source": src, "target": dst,
                                     "relationshipId": rid, "system": rel["system"], **record}
        elif name == "boundaryExchange":
            require(src == bid, f"{rid}: exchange must originate from boundary")
            label(rel["displayName"], f"{rid}.displayName")
            require(rel["value"] >= 0, f"{rid}: negative boundary exchange")
            exchange_records[rid] = {"asset": dst, **{key: rel[key] for key in props}}
        rels[rid] = rel
    checks.append("Declared relationship names, inherited endpoints, properties, enum values, and global ID uniqueness")

    visited, active = set(), set()

    def visit(tid):
        require(tid not in active, f"Containment cycle at {tid}")
        if tid in visited:
            return
        active.add(tid)
        for child in children[tid]:
            visit(child)
        active.remove(tid)
        visited.add(tid)

    for tid in assets:
        visit(tid)
    require(len(bounded_roots) == 1, "The site asset must be the single boundedBy root")
    inside = set()

    def collect(tid):
        if tid not in inside:
            inside.add(tid)
            for child in children[tid]:
                collect(child)

    for root in bounded_roots:
        collect(root)
    require(set(ledger["assets"]) == set(assets), "Ledger assets disagree with graph assets")
    for tid, asset in ledger["assets"].items():
        require(asset["role"].lower() in ROLES, f"{tid}: invalid ledger role")
        require(ROLES[asset["role"].lower()] == assets[tid]["$metadata"]["$model"],
                f"{tid}: ledger role differs from graph model")
        require(asset["name"] == assets[tid]["name"], f"{tid}: ledger name differs")
        if "displayName" in asset:
            require(asset["displayName"] == assets[tid]["displayName"], f"{tid}: ledger displayName differs")
        if "system" in asset:
            require(asset["system"] == assets[tid]["system"], f"{tid}: ledger system differs")
        expected_location = "inside" if tid in inside else "outside"
        require(asset["location"] == expected_location,
                f"{tid}: ledger boundary location conflicts with containment")
    for xid, exchange in exchange_records.items():
        require(exchange["asset"] in inside, f"{xid}: exchange target is outside")
    wanted_stocks = {sid for sid, s in stock_records.items() if s["asset"] in inside}
    wanted_flows = {fid for fid, f in flow_records.items()
                    if f["source"] in inside or f["target"] in inside}
    require(boundary["stockIds"] == dict.fromkeys(wanted_stocks, True),
            "Boundary stockIds does not exactly select on-site stocks")
    require(boundary["flowIds"] == dict.fromkeys(wanted_flows, True),
            "Boundary flowIds does not exactly select transfers with at least one on-site end")
    checks.append("Acyclic containment, site root, ledger asset locations, and exact boundary map membership")

    lb = ledger["boundary"]
    for key, graph_value in (("id", bid), ("spaceExtent", boundary["spaceExtent"]),
                             ("period", boundary["period"])):
        require(lb[key] == graph_value, f"Ledger boundary {key} differs from graph")
    require(lb["system"] == "materials", "This run's requested system must be materials")
    exact_keys(boundary["boundarySystemDefinition"], {"materials"}, "boundarySystemDefinition")
    definition = boundary["boundarySystemDefinition"]["materials"]
    require(definition == {"flowUnit": "t", "stockUnit": "t", "flowToStockFactor": 1},
            "Construction material totals require t stocks, t period totals, factor 1")
    for key, value in definition.items():
        require(lb[key] == value, f"Ledger boundary unit definition {key} differs")
    require(isinstance(lb.get("balanceScope"), str) and bool(lb["balanceScope"].strip()),
            "Ledger must state the limited balance scope")
    require(ledger["systemUnits"]["materials"] == definition,
            "Ledger systemUnits materials definition differs from boundary")
    evidence_ids = set()
    for evidence in ledger["evidence"]:
        evidence_id = evidence.get("id")
        require(isinstance(evidence_id, str) and evidence_id and evidence_id not in evidence_ids,
                "Evidence records require unique nonempty IDs")
        require(isinstance(evidence.get("statement"), str) and evidence["statement"].strip(),
                f"Evidence {evidence_id}: missing statement")
        evidence_ids.add(evidence_id)

    def check_evidence_references(value, where):
        if isinstance(value, dict):
            for key, child in value.items():
                if key == "evidenceIds":
                    require(isinstance(child, list) and bool(child), f"{where}: empty evidenceIds")
                    require(len(child) == len(set(child)), f"{where}: duplicate evidence reference")
                    require(set(child) <= evidence_ids, f"{where}: unknown evidence reference")
                else:
                    check_evidence_references(child, f"{where}.{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                check_evidence_references(child, f"{where}[{index}]")

    check_evidence_references(ledger, "ledger")
    check_evidence_references(calculations, "calculations")

    def ledger_agreement(category, graph_records):
        records = ledger[category]
        require(set(records) == set(graph_records), f"{category}: graph and ledger ID sets differ")
        for identifier, record in graph_records.items():
            entry = records[identifier]
            for key, value in record.items():
                if type(value) in (int, float):
                    require(type(entry.get(key)) in (int, float),
                            f"{category}.{identifier}.{key}: ledger numeric value has wrong type")
                require(entry.get(key) == value,
                        f"{category}.{identifier}.{key}: graph and ledger disagree")
            require(entry.get("period") == boundary["period"],
                    f"{identifier}: missing/inconsistent accounting period")
            require(isinstance(entry.get("evidenceIds"), list) and entry["evidenceIds"],
                    f"{identifier}: no evidence/assumption reference")
            require(record["unit"] == "t", f"{identifier}: unlike units cannot be balanced")
            require(entry.get("system") == "materials", f"{identifier}: ledger system differs")
            if category == "stocks":
                require(assets[record["asset"]]["system"] == "materials",
                        f"{identifier}: stock owner has wrong system")
            else:
                require(record["system"] == "materials", f"{identifier}: wrong flow/exchange system")

    ledger_agreement("stocks", stock_records)
    ledger_agreement("flows", flow_records)
    ledger_agreement("boundaryExchanges", exchange_records)
    checks.append("Exact graph-ledger quantity values, units, periods, asset ownership, and flow endpoints")
    checks.append("Finite numbers, nonnegative magnitudes, and 1..30-character displayName labels")

    unresolved = ledger.get("unresolved")
    require(isinstance(unresolved, list), "Ledger unresolved must be a list")
    unresolved_ids = set()
    for item in unresolved:
        require(isinstance(item, dict), "Unresolved entries must be structured objects")
        identifier = item.get("id")
        require(isinstance(identifier, str) and identifier and identifier not in unresolved_ids,
                "Unresolved entries require unique nonempty IDs")
        unresolved_ids.add(identifier)
        require(identifier not in all_ids, f"{identifier}: unresolved quantity is also exported")
        for key in ("asset", "direction", "system", "quantity", "unit", "reason"):
            require(isinstance(item.get(key), str) and item[key].strip(),
                    f"{identifier}: unresolved record lacks {key}")
        require(item["asset"] in assets, f"{identifier}: unknown affected asset")
        require(item["direction"] in {"stock", "inflow", "outflow"},
                f"{identifier}: unsupported unresolved direction")
        require(item.get("period") == boundary["period"], f"{identifier}: unresolved period differs")
        require(item["system"] in ledger["systemUnits"],
                f"{identifier}: supporting system units not documented")
        unit_key = "stockUnit" if item["direction"] == "stock" else "flowUnit"
        require(item["unit"] == ledger["systemUnits"][item["system"]][unit_key],
                f"{identifier}: unresolved unit conflicts with system definition")
        require("value" not in item or item["value"] is None,
                f"{identifier}: unresolved must not contain a substituted numeric value")
    checks.append("Unknown quantities explicitly recorded and excluded from quantified graph maps")

    balances = {tid: {"opening_t": 0.0, "closing_t": 0.0,
                      "inflow_t": 0.0, "outflow_t": 0.0, "stock_ids": [], "flow_ids": []}
                for tid in assets}
    for sid, stock in stock_records.items():
        entry = balances[stock["asset"]]
        entry["opening_t"] += stock["opening"]
        entry["closing_t"] += stock["closing"]
        entry["stock_ids"].append(sid)
    for fid, flow in flow_records.items():
        balances[flow["source"]]["outflow_t"] += flow["value"]
        balances[flow["target"]]["inflow_t"] += flow["value"]
        balances[flow["source"]]["flow_ids"].append(fid)
        balances[flow["target"]]["flow_ids"].append(fid)
    for xid, exchange in exchange_records.items():
        key = "inflow_t" if exchange["direction"] == "inflow" else "outflow_t"
        balances[exchange["asset"]][key] += exchange["value"]
        balances[exchange["asset"]]["flow_ids"].append(xid)
    quantified_count = 0
    for tid, entry in balances.items():
        entry["location"] = "inside" if tid in inside else "outside"
        entry["unresolved_ids"] = [item["id"] for item in unresolved if item["asset"] == tid]
        entry["whole_asset_balance"] = ("incomplete: unresolved quantities" if entry["unresolved_ids"]
                                        else "not assessed beyond tracked project quantities")
        if not entry["stock_ids"] and not entry["flow_ids"]:
            entry["status"] = "unquantified; balance not assessed"
            continue
        require(entry["stock_ids"], f"{tid}: quantified transfers lack a tracked stock")
        entry["stock_change_t"] = entry["closing_t"] - entry["opening_t"]
        entry["residual_t"] = entry["inflow_t"] - entry["outflow_t"] - entry["stock_change_t"]
        close(entry["residual_t"], 0, f"Per-asset tracked package balance: {tid}")
        entry["status"] = "pass for quantified construction material package"
        quantified_count += 1

    opening = sum(s["opening"] for s in stock_records.values() if s["asset"] in inside)
    closing = sum(s["closing"] for s in stock_records.values() if s["asset"] in inside)
    imports = sum(f["value"] for f in flow_records.values()
                  if f["source"] not in inside and f["target"] in inside)
    exports = sum(f["value"] for f in flow_records.values()
                  if f["source"] in inside and f["target"] not in inside)
    imports += sum(x["value"] for x in exchange_records.values() if x["direction"] == "inflow")
    exports += sum(x["value"] for x in exchange_records.values() if x["direction"] == "outflow")
    boundary_balance = {"opening_t": opening, "imports_t": imports, "exports_t": exports,
                        "closing_t": closing, "stock_change_t": closing - opening,
                        "residual_t": opening + imports - exports - closing}
    close(boundary_balance["residual_t"], 0, "Boundary quantified package balance")
    reported_boundary = calculations.get("boundary")
    require(isinstance(reported_boundary, dict), "calculations.json requires a boundary results object")
    for key, value in boundary_balance.items():
        require(key in reported_boundary, f"Calculations omit boundary result {key}")
        close(reported_boundary[key], value, f"calculations.boundary.{key}")
    checks.append("Independently recomputed per-asset and boundary tracked construction material balances")
    checks.append("Independent boundary totals agree with calculations.json")

    require(calculations["period"] == boundary["period"], "Calculations use a different accounting period")
    require(calculations["takeoff"] == ledger["takeoff"], "Ledger and calculations takeoff differ")
    takeoff_ids = set()
    for row in calculations["takeoff"]:
        item_id = row["id"]
        require(item_id not in takeoff_ids, f"Duplicate takeoff item {item_id}")
        takeoff_ids.add(item_id)
        for dim in ("area_m2", "depth_m", "density_t_m3"):
            require(type(row[dim]) in (int, float) and row[dim] > 0,
                    f"{item_id}: {dim} must be positive")
        volume = row["area_m2"] * row["depth_m"]
        mass = volume * row["density_t_m3"]
        close(row["volume_m3"], volume, f"{item_id} takeoff volume")
        close(row["mass_t"], mass, f"{item_id} takeoff mass")
        asset_id = "ftp2_" + item_id
        require(asset_id in balances and asset_id in inside, f"{item_id}: missing on-site installation asset")
        close(balances[asset_id]["closing_t"], mass, f"{item_id} graph installed closing stock")
    require(takeoff_ids == {"subbase", "bedding", "pavers", "planting"},
            "Quantified package must contain the four modeled takeoff assemblies")
    close(sum(calculations["final_surface_allocation_m2"].values()), calculations["site_area_m2"],
          "Final surface allocation")
    close(calculations["installed_package_t"], closing, "Installed package total")
    close(calculations["imports_t"], imports, "Reported total imports")
    close(calculations["rubble_t"], balances["ftp2_rubble"]["opening_t"], "Opening rubble")
    reuse = sum(f["value"] for f in flow_records.values()
                if f["source"] == "ftp2_pad" and f["target"] == "ftp2_subbase")
    close(calculations["onsite_reuse_t"], reuse, "Reported on-site reuse")
    close(calculations["rejected_export_t"], exports, "Reported rejected export")
    close(calculations["imported_subbase_t"], balances["ftp2_subbase"]["closing_t"] - reuse,
          "Reported imported subbase")
    close(calculations["qualified_product_fraction"], reuse / calculations["rubble_t"],
          "Base scenario qualified product fraction")
    close(calculations["kpis"]["rubble_reuse_percent"], 100 * reuse / calculations["rubble_t"],
          "Rubble reuse KPI")
    close(calculations["kpis"]["onsite_supply_percent"], 100 * reuse / closing, "On-site supply KPI")
    require(calculations["kpis"]["whole_park_recycled_actual_percent"] is None,
            "Whole-park recycled content must remain unresolved")
    require(calculations["kpis"]["whole_park_target_status"] == "unresolved",
            "Whole-park recycled-content target cannot be marked achieved")
    for scenario in calculations["sensitivity"]:
        yield_fraction = scenario["qualified_product_fraction"]
        require(0 <= yield_fraction <= 1, "Sensitivity product fraction outside 0..1")
        qualified = calculations["rubble_t"] * yield_fraction
        installed = min(qualified, balances["ftp2_subbase"]["closing_t"])
        rejected = calculations["rubble_t"] - qualified
        surplus = qualified - installed
        import_subbase = balances["ftp2_subbase"]["closing_t"] - installed
        expected = {"qualified_t": qualified, "installed_onsite_t": installed,
                    "rejected_t": rejected, "qualified_surplus_t": surplus,
                    "exported_t": rejected + surplus, "imported_subbase_t": import_subbase,
                    "total_imports_t": closing - installed, "installed_package_t": closing,
                    "rubble_reuse_percent": 100 * installed / calculations["rubble_t"],
                    "onsite_share_percent": 100 * installed / closing,
                    "residual_t": calculations["rubble_t"] + closing - installed - rejected - surplus - closing}
        for key, expected_value in expected.items():
            close(scenario[key], expected_value, f"Sensitivity {yield_fraction}.{key}")
    checks.append("Takeoff dimensions and installation stocks, base-scenario reuse KPIs, surface allocation, and sensitivity arithmetic")
    checks.append("Evidence references resolve to explicit prompt records or labeled design assumptions")

    warnings = [
        "Whole-site material closure is incomplete: unresolved quantities are excluded from the quantified construction package.",
        "Balanced assumed quantities establish arithmetic consistency only; they do not validate real material yields, constructability, contamination, safety, ecological performance, or physical site conditions.",
        "These are local schema and arithmetic checks, not official DTDL parser validation or a successful Azure Digital Twins import.",
    ]
    result = {
        "status": "local_checks_pass_with_unresolved_scope",
        "scope": lb["balanceScope"],
        "checks": [{"check": item, "status": "pass"} for item in checks],
        "counts": {"interfaces": len(model), "twins_including_boundary": len(twins),
                   "assets_inside": len(inside), "assets_outside": len(assets) - len(inside),
                   "relationships": len(rels), "stocks": len(stock_records),
                   "flows": len(flow_records), "boundary_exchanges": len(exchange_records),
                   "quantified_assets_checked": quantified_count, "unresolved": len(unresolved)},
        "tolerance_t": TOLERANCE_T,
        "boundary": boundary_balance,
        "per_asset": balances,
        "whole_site_closure": "incomplete",
        "official_dtdl_parser": "not_run",
        "azure_import": "not_performed",
        "physical_performance_validation": "not_performed",
        "warnings": warnings,
        "input_sha256": {name: hashlib.sha256((BASE / name).read_bytes()).hexdigest()
                         for name in ("model.json", "graph.json", "ledger.json", "calculations.json")},
    }
    # The successful report is written only after every required local check passes.
    (BASE / "validation.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "counts": result["counts"],
                      "boundary": boundary_balance, "warnings": warnings}, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValidationError, KeyError, TypeError, ValueError, OSError) as exc:
        print(f"VALIDATION FAILED: {exc}", file=sys.stderr)
        sys.exit(1)
