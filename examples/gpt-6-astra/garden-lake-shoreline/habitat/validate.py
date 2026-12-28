#!/usr/bin/env python3
"""Local structural and commissioning-inventory checks; not an Azure DTDL parser.

Uses only the standard library. Run beside the four JSON input files:
    python validate.py
The report is written only when this script is run. Unknown environmental
quantities are deliberately outside the numerical inventory-balance claim.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import sys


BASE = "dtmi:com:example:Twin;2"
BOUNDARY = "dtmi:com:example:SpatiotemporalBoundary;2"
ROLES = {
    "dtmi:com:example:InputTwin;2",
    "dtmi:com:example:ProcessTwin;2",
    "dtmi:com:example:OutputTwin;2",
}
STOCK_FIELDS = ("quantityName", "displayName", "opening", "closing", "unit")
FLOW_FIELDS = ("quantityName", "displayName", "value", "unit")
EXCHANGE_FIELDS = ("direction", "system", *FLOW_FIELDS)
ABS_TOL = 1e-6
REL_TOL = 1e-9


def finite_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except (OverflowError, TypeError):
        return False


def reject_constant(value):
    raise ValueError("Non-finite JSON constant: " + value)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON object key: " + key)
        result[key] = value
    return result


class Validator:
    def __init__(self, directory):
        self.directory = directory
        self.errors = []
        self.warnings = []
        self.checked_counts = defaultdict(int)
        self.models = {}
        self.schemas = {}
        self.inheritance_cache = {}
        self.properties_cache = {}
        self.relationships_cache = {}
        self.ids = {}
        self.stocks = {}
        self.flows = {}
        self.exchanges = {}
        self.inventory_balances = []
        self.boundary_balances = []
        self.unchecked_inventory_groups = []
        self.calculation_checks = []
        self.independent_calculation_basis = {}

    def error(self, code, path, message):
        self.errors.append({"code": code, "path": path, "message": message})

    def warning(self, code, path, message):
        self.warnings.append({"code": code, "path": path, "message": message})

    def require(self, condition, code, path, message):
        if not condition:
            self.error(code, path, message)
        return condition

    def read(self, filename):
        try:
            with (self.directory / filename).open(encoding="utf-8-sig") as handle:
                result = json.load(handle, object_pairs_hook=unique_object,
                                   parse_constant=reject_constant)
            self.check_finite_tree(result, filename)
            return result
        except (OSError, ValueError) as exc:
            self.error("json_read", filename, str(exc))
            return None

    def check_finite_tree(self, value, path):
        if isinstance(value, float) and not math.isfinite(value):
            self.error("nonfinite", path, "All numeric values must be finite.")
        elif isinstance(value, dict):
            for key, item in value.items():
                self.check_finite_tree(item, path + "." + key)
        elif isinstance(value, list):
            for index, item in enumerate(value):
                self.check_finite_tree(item, f"{path}[{index}]")

    def register_id(self, identifier, path):
        if not self.require(isinstance(identifier, str) and bool(identifier),
                            "invalid_id", path, "ID must be a nonempty string."):
            return False
        if identifier in self.ids:
            self.error("duplicate_id", path,
                       f"ID also occurs at {self.ids[identifier]}.")
            return False
        self.ids[identifier] = path
        return True

    def label(self, value, path):
        self.require(isinstance(value, str) and 1 <= len(value) <= 30
                     and bool(value.strip()), "display_name", path,
                     "displayName must contain 1–30 characters and not be blank.")
        self.checked_counts["displayNames"] += 1

    def ancestors(self, model_id, active=None):
        if model_id in self.inheritance_cache:
            return self.inheritance_cache[model_id]
        active = set() if active is None else set(active)
        if model_id in active:
            self.error("inheritance_cycle", model_id, "Interface inheritance cycle.")
            return set()
        if model_id not in self.models:
            self.error("unknown_interface", str(model_id), "Interface is not in model.json.")
            return set()
        active.add(model_id)
        parents = self.models[model_id].get("extends", [])
        if isinstance(parents, str):
            parents = [parents]
        if not isinstance(parents, list):
            self.error("extends_type", model_id, "extends must be a string or list.")
            parents = []
        result = {model_id}
        for parent in parents:
            if isinstance(parent, str):
                result.update(self.ancestors(parent, active))
            else:
                self.error("extends_type", model_id, "Parent interface ID must be a string.")
        self.inheritance_cache[model_id] = result
        return result

    def members(self, model_id, member_type):
        cache = self.properties_cache if member_type == "Property" else self.relationships_cache
        if model_id in cache:
            return cache[model_id]
        result = {}
        for ancestor in sorted(self.ancestors(model_id)):
            for content in self.models[ancestor].get("contents", []):
                if content.get("@type") == member_type:
                    name = content.get("name")
                    if name in result:
                        self.error("duplicate_member", model_id, f"Duplicate inherited member {name}.")
                    result[name] = content
        cache[model_id] = result
        return result

    def check_schema(self, value, schema, path):
        if isinstance(schema, str):
            if schema == "string":
                self.require(isinstance(value, str), "schema_type", path, "Expected string.")
            elif schema == "boolean":
                self.require(type(value) is bool, "schema_type", path, "Expected boolean.")
            elif schema == "double":
                self.require(finite_number(value), "schema_type", path, "Expected finite number, not boolean.")
            elif schema in self.schemas:
                self.check_schema(value, self.schemas[schema], path)
            else:
                self.error("unknown_schema", path, f"Unsupported or unknown schema {schema!r}.")
            return
        if not isinstance(schema, dict):
            self.error("invalid_schema", path, "Schema must be a name or object.")
            return
        kind = schema.get("@type")
        if kind == "Map":
            if not self.require(isinstance(value, dict), "schema_type", path, "Expected map object."):
                return
            for key, item in value.items():
                self.check_schema(key, schema["mapKey"]["schema"], path + ".<key>")
                self.check_schema(item, schema["mapValue"]["schema"], path + "." + key)
        elif kind == "Object":
            if not self.require(isinstance(value, dict), "schema_type", path, "Expected record object."):
                return
            fields = {field["name"]: field["schema"] for field in schema.get("fields", [])}
            self.require(set(value) == set(fields), "record_fields", path,
                         f"Expected fields {sorted(fields)}; received {sorted(value)}.")
            for field in fields.keys() & value.keys():
                self.check_schema(value[field], fields[field], path + "." + field)
        elif kind == "Enum":
            self.check_schema(value, schema["valueSchema"], path)
            allowed = [item["enumValue"] for item in schema["enumValues"]]
            self.require(value in allowed, "enum_value", path, f"Expected one of {allowed}.")
        else:
            self.error("unsupported_schema", path, f"Unsupported schema type {kind!r}.")

    def check_properties(self, value, properties, reserved, path):
        allowed = set(properties) | set(reserved)
        self.require(not (set(value) - allowed), "undeclared_property", path,
                     f"Undeclared properties: {sorted(set(value) - allowed)}.")
        # Export completeness is stricter than DTDL's optional-property rule.
        self.require(set(properties) <= set(value), "missing_property", path,
                     f"Missing export properties: {sorted(set(properties) - set(value))}.")
        for name in properties.keys() & value.keys():
            self.check_schema(value[name], properties[name]["schema"], path + "." + name)

    def check_models(self, model):
        if not self.require(isinstance(model, list), "models_type", "model.json", "Expected interface array."):
            return False
        for index, interface in enumerate(model):
            path = f"model.json[{index}]"
            if not isinstance(interface, dict):
                self.error("interface_type", path, "Interface must be an object.")
                continue
            identifier = interface.get("@id")
            if not isinstance(identifier, str):
                self.error("interface_id", path, "Interface requires a string @id.")
                continue
            self.require(identifier not in self.models, "duplicate_model_id", path, "Repeated interface ID.")
            self.require(interface.get("@type") == "Interface", "interface_type", path, "Expected Interface.")
            self.require(interface.get("@context") == "dtmi:dtdl:context;2", "dtdl_context", path,
                         "Expected DTDL version 2 context.")
            self.models[identifier] = interface
            for schema in interface.get("schemas", []):
                schema_id = schema.get("@id")
                self.require(isinstance(schema_id, str) and schema_id not in self.schemas,
                             "schema_id", path, "Schema requires a unique string @id.")
                self.schemas[schema_id] = schema
        self.require(set(self.models) == {BASE, BOUNDARY} | ROLES,
                     "bundled_interfaces", "model.json", "Expected exactly the five bundled interfaces.")
        for identifier in self.models:
            self.ancestors(identifier)
            self.members(identifier, "Property")
            self.members(identifier, "Relationship")
        for role in ROLES:
            self.require(BASE in self.ancestors(role), "role_inheritance", role, "Role must extend Twin.")
        self.require(BASE not in self.ancestors(BOUNDARY), "boundary_inheritance", BOUNDARY,
                     "SpatiotemporalBoundary must not extend Twin.")
        self.checked_counts["interfaces"] = len(self.models)
        return not self.errors

    def check_graph(self, graph):
        if not self.require(isinstance(graph, dict), "graph_type", "graph.json", "Expected Explorer object."):
            return None
        self.require(set(graph) == {"digitalTwinsFileInfo", "digitalTwinsModels", "digitalTwinsGraph"},
                     "explorer_envelope", "graph.json", "Unexpected or missing Explorer envelope fields.")
        self.require(graph.get("digitalTwinsFileInfo") == {"fileVersion": "1.0.0"},
                     "file_version", "graph.json", "Expected Explorer fileVersion 1.0.0.")
        embedded = graph.get("digitalTwinsModels")
        self.require(isinstance(embedded, list), "embedded_models", "graph.json", "Models must be an array.")
        if embedded:
            self.require(embedded == self.original_model, "embedded_models", "graph.json",
                         "Embedded definitions must agree exactly with model.json.")
        else:
            self.warning("models_prerequisite", "graph.json", "Models must already be loaded before graph import.")
        body = graph.get("digitalTwinsGraph", {})
        if not self.require(isinstance(body, dict), "graph_body", "graph.json", "Graph body must be an object."):
            return None
        self.require(set(body) == {"digitalTwins", "relationships"}, "graph_body", "graph.json",
                     "Graph body requires digitalTwins and relationships only.")
        twins = body.get("digitalTwins", [])
        relationships = body.get("relationships", [])
        if not self.require(isinstance(twins, list) and isinstance(relationships, list),
                            "graph_arrays", "graph.json", "Twins and relationships must be arrays."):
            return None
        by_id = {}
        boundary_ids = []
        for index, twin in enumerate(twins):
            path = f"graph.digitalTwins[{index}]"
            if not isinstance(twin, dict):
                self.error("twin_type", path, "Twin must be an object.")
                continue
            identifier = twin.get("$dtId")
            if not self.register_id(identifier, path):
                continue
            by_id[identifier] = twin
            metadata = twin.get("$metadata")
            if not self.require(isinstance(metadata, dict), "metadata", path, "Expected $metadata object."):
                continue
            model_id = metadata.get("$model")
            if not self.require(isinstance(model_id, str) and model_id in self.models,
                                "model_reference", path, "Unknown exact model reference."):
                continue
            self.check_properties(twin, self.members(model_id, "Property"), {"$dtId", "$metadata", "$etag"}, path)
            if model_id == BOUNDARY:
                boundary_ids.append(identifier)
            else:
                self.require(model_id in ROLES, "asset_role", path, "Asset requires an input, process or output role.")
                self.label(twin.get("displayName"), path + ".displayName")
                stock_map = twin.get("stock", {})
                if isinstance(stock_map, dict):
                    for stock_id, record in stock_map.items():
                        if self.register_id(stock_id, path + ".stock." + stock_id) and isinstance(record, dict):
                            self.stocks[stock_id] = {"asset": identifier, **record}
                            self.label(record.get("displayName"), path + ".stock." + stock_id + ".displayName")
                            for level in ("opening", "closing"):
                                number = record.get(level)
                                self.require(finite_number(number) and number >= 0, "negative_stock", stock_id,
                                             "Inventory stock must be finite and nonnegative.")
        self.require(len(boundary_ids) == 1, "boundary_count", "graph.json", "Expected exactly one boundary.")
        contains = defaultdict(set)
        bounded = []
        endpoint_pairs = set()
        for index, relationship in enumerate(relationships):
            path = f"graph.relationships[{index}]"
            if not isinstance(relationship, dict):
                self.error("relationship_type", path, "Relationship must be an object.")
                continue
            identifier = relationship.get("$relationshipId")
            if not self.register_id(identifier, path):
                continue
            source, target = relationship.get("$sourceId"), relationship.get("$targetId")
            if not self.require(isinstance(source, str) and source in by_id and isinstance(target, str) and target in by_id,
                                "endpoints", path, "Both endpoints must reference exported twins."):
                continue
            name = relationship.get("$relationshipName")
            source_model = by_id[source].get("$metadata", {}).get("$model")
            target_model = by_id[target].get("$metadata", {}).get("$model")
            definitions = self.members(source_model, "Relationship") if source_model in self.models else {}
            if not self.require(isinstance(name, str) and name in definitions, "relationship_name", path,
                                "Relationship is not declared on the source interface."):
                continue
            definition = definitions[name]
            self.require(definition["target"] in self.ancestors(target_model), "relationship_target", path,
                         "Target does not implement the relationship's declared target interface.")
            properties = {prop["name"]: prop for prop in definition.get("properties", [])}
            reserved = {"$relationshipId", "$sourceId", "$targetId", "$relationshipName", "$etag"}
            self.check_properties(relationship, properties, reserved, path)
            if name in {"spatiallyContains", "boundedBy"}:
                pair = (name, source, target)
                self.require(pair not in endpoint_pairs, "duplicate_structural_link", path, "Repeated structural relationship.")
                endpoint_pairs.add(pair)
            if name == "spatiallyContains":
                contains[source].add(target)
            elif name == "boundedBy":
                bounded.append((source, target))
            elif name == "flowsTo" and isinstance(relationship.get("flow"), dict):
                for flow_id, record in relationship["flow"].items():
                    if self.register_id(flow_id, path + ".flow." + flow_id) and isinstance(record, dict):
                        self.flows[flow_id] = {"source": source, "target": target,
                            "relationshipId": identifier, "system": relationship.get("system"), **record}
                        self.label(record.get("displayName"), path + ".flow." + flow_id + ".displayName")
                        number = record.get("value")
                        self.require(finite_number(number) and number >= 0, "negative_flow", flow_id,
                                     "Flow totals must be finite and nonnegative.")
            elif name == "boundaryExchange":
                self.exchanges[identifier] = {"asset": target,
                    **{key: relationship.get(key) for key in EXCHANGE_FIELDS}}
                self.label(relationship.get("displayName"), path + ".displayName")
                number = relationship.get("value")
                self.require(finite_number(number) and number >= 0, "negative_exchange", identifier,
                             "Exchange totals must be finite and nonnegative.")
                self.require(source in boundary_ids, "exchange_boundary", path, "Exchange source must be the boundary.")

        active, complete = set(), set()
        def visit(node):
            if node in active:
                self.error("containment_cycle", node, "Containment graph contains a cycle.")
                return
            if node in complete:
                return
            active.add(node)
            for child in contains[node]:
                visit(child)
            active.remove(node)
            complete.add(node)
        for identifier in by_id:
            visit(identifier)
        inside = set()
        self.require(len(bounded) == 1, "site_boundary_link", "graph.json", "Expected one site-to-boundary boundedBy link.")
        if len(bounded) == 1 and len(boundary_ids) == 1:
            site, boundary_id = bounded[0]
            self.require(boundary_id == boundary_ids[0], "site_boundary_link", site, "Site must reference the sole boundary.")
            pending = [site]
            while pending:
                node = pending.pop()
                if node not in inside:
                    inside.add(node)
                    pending.extend(contains[node])
        for exchange_id, exchange in self.exchanges.items():
            self.require(exchange["asset"] in inside, "exchange_asset", exchange_id,
                         "Boundary exchange must terminate at an on-site asset.")
        self.checked_counts.update({"twins": len(by_id), "relationships": len(relationships),
            "stocks": len(self.stocks), "flows": len(self.flows), "exchanges": len(self.exchanges)})
        return by_id, boundary_ids, inside

    def parity(self, graph_records, ledger_records, fields, category):
        if not self.require(isinstance(ledger_records, dict), "ledger_map", "ledger." + category,
                            "Expected record map keyed by ID."):
            return
        self.require(set(graph_records) == set(ledger_records), "ledger_ids", "ledger." + category,
                     f"Missing IDs: {sorted(set(graph_records) - set(ledger_records))}; "
                     f"extra IDs: {sorted(set(ledger_records) - set(graph_records))}.")
        for identifier in graph_records.keys() & ledger_records.keys():
            expected, actual = graph_records[identifier], ledger_records[identifier]
            if not isinstance(actual, dict):
                self.error("ledger_record", identifier, "Ledger record must be an object.")
                continue
            for field in fields:
                graph_value = expected.get(field)
                ledger_value = actual.get(field)
                same_type = (finite_number(ledger_value) if finite_number(graph_value)
                             else type(ledger_value) is type(graph_value))
                self.require(field in actual and same_type and ledger_value == graph_value,
                             "ledger_value", f"ledger.{category}.{identifier}.{field}",
                             f"Graph value is {graph_value!r}; ledger value is {ledger_value!r}.")
            for field in ("period", "basis"):
                self.require(isinstance(actual.get(field), str) and bool(actual[field].strip()),
                             "ledger_context", f"ledger.{category}.{identifier}.{field}",
                             "Record requires a nonempty period and basis string.")
            self.require(isinstance(actual.get("system"), str) and bool(actual["system"]),
                         "ledger_system", identifier, "Every quantity requires a system in the ledger.")

    def check_ledger(self, ledger, graph_parts):
        if not self.require(isinstance(ledger, dict), "ledger_type", "ledger.json", "Expected ledger object."):
            return
        by_id, boundary_ids, inside = graph_parts
        assets = {identifier: twin for identifier, twin in by_id.items() if identifier not in boundary_ids}
        ledger_assets = ledger.get("assets")
        if self.require(isinstance(ledger_assets, dict), "ledger_assets", "ledger.assets", "Expected asset map."):
            self.require(set(ledger_assets) == set(assets), "ledger_assets", "ledger.assets",
                         "Ledger assets must match exported physical/digital assets, excluding boundary.")
            for identifier in assets.keys() & ledger_assets.keys():
                entry = ledger_assets[identifier]
                if not isinstance(entry, dict):
                    self.error("ledger_asset", identifier, "Asset record must be an object.")
                    continue
                self.require(type(entry.get("insideBoundary")) is bool and
                             entry["insideBoundary"] == (identifier in inside),
                             "inside_boundary", identifier, "Ledger boundary status disagrees with containment.")
                for field in ("name", "displayName", "system"):
                    if field in entry:
                        self.require(entry[field] == assets[identifier].get(field), "ledger_asset", identifier,
                                     f"Asset {field} disagrees with graph.")
        self.parity(self.stocks, ledger.get("stocks"), ("asset", *STOCK_FIELDS), "stocks")
        self.parity(self.flows, ledger.get("flows"), ("source", "target", "relationshipId", "system", *FLOW_FIELDS), "flows")
        self.parity(self.exchanges, ledger.get("exchanges"), ("asset", *EXCHANGE_FIELDS), "exchanges")
        if len(boundary_ids) != 1:
            return
        boundary = by_id[boundary_ids[0]]
        self.require(boundary.get("isEnvironment") is True, "environment_boundary", boundary_ids[0],
                     "Boundary isEnvironment must be true.")
        expected_stocks = {key: True for key, value in self.stocks.items() if value["asset"] in inside}
        expected_flows = {key: True for key, value in self.flows.items()
                          if value["source"] in inside or value["target"] in inside}
        self.require(boundary.get("stockIds") == expected_stocks, "stock_selection", boundary_ids[0],
                     "stockIds must select exactly the on-site stocks and set each to true.")
        self.require(boundary.get("flowIds") == expected_flows, "flow_selection", boundary_ids[0],
                     "flowIds must select exactly flows with at least one on-site end.")
        expected_definition = {"habitat": {"flowUnit": "planting_units/period",
            "stockUnit": "planting_units", "flowToStockFactor": 1}}
        self.require(boundary.get("boundarySystemDefinition") == expected_definition,
                     "primary_system", boundary_ids[0], "Boundary must declare only the habitat planting-unit inventory.")
        units = ledger.get("systemUnits")
        if not self.require(isinstance(units, dict), "system_units", "ledger.systemUnits", "Expected system definitions map."):
            return
        self.require({"habitat", "soil", "toe_modules", "blanket"} <= set(units), "system_units", "ledger.systemUnits",
                     "Required inventory system definitions are missing.")
        self.require(units.get("habitat") == expected_definition["habitat"], "system_units", "ledger.systemUnits.habitat",
                     "Habitat definition must agree with the boundary.")
        for system, definition in units.items():
            if not isinstance(definition, dict):
                self.error("system_definition", system, "Definition must be an object.")
                continue
            for field in ("flowUnit", "stockUnit"):
                self.require(isinstance(definition.get(field), str) and bool(definition[field]),
                             "system_definition", system + "." + field, "Expected nonempty unit string.")
            factor = definition.get("flowToStockFactor")
            self.require(finite_number(factor) and factor > 0, "unit_factor", system,
                         "flowToStockFactor must be finite and positive.")
        for category in ("stocks", "flows", "exchanges"):
            records = ledger.get(category, {})
            if not isinstance(records, dict):
                continue
            for identifier, record in records.items():
                if not isinstance(record, dict):
                    continue
                system = record.get("system")
                if not self.require(isinstance(system, str) and system in units, "quantity_system", identifier,
                                    "Quantity references an undeclared system."):
                    continue
                definition = units[system]
                if isinstance(definition, dict):
                    unit_field = "stockUnit" if category == "stocks" else "flowUnit"
                    self.require(record.get("unit") == definition.get(unit_field), "quantity_unit", identifier,
                                 "Quantity unit disagrees with its declared system unit.")
                self.require(record.get("period") == boundary.get("period"), "quantity_period", identifier,
                             "Inventory quantity period must match the commissioning boundary period.")
        if not self.errors:
            self.check_balances(ledger, inside, units)

    def balance_record(self, label, system, opening, closing, inflow, outflow, unit):
        change = closing - opening
        net = inflow - outflow
        residual = net - change
        tolerance = max(ABS_TOL, REL_TOL * max(abs(opening), abs(closing), abs(inflow), abs(outflow), 1))
        passed = abs(residual) <= tolerance
        record = {"asset": label, "system": system, "unit": unit, "opening": opening,
                  "closing": closing, "inflowInStockUnits": inflow,
                  "outflowInStockUnits": outflow, "stockChange": change,
                  "residual": residual, "tolerance": tolerance,
                  "status": "pass" if passed else "fail"}
        if not passed:
            self.error("inventory_balance", label + "." + system,
                       f"Inflow − outflow − stock change = {residual:g} {unit}.")
        return record

    def check_balances(self, ledger, inside, units):
        groups = defaultdict(lambda: {"stocks": [], "in": [], "out": []})
        for record in ledger["stocks"].values():
            groups[(record["asset"], record["system"])]["stocks"].append(record)
        for record in ledger["flows"].values():
            groups[(record["source"], record["system"])]["out"].append(record["value"])
            groups[(record["target"], record["system"])]["in"].append(record["value"])
        for record in ledger["exchanges"].values():
            direction = "in" if record["direction"] == "inflow" else "out"
            groups[(record["asset"], record["system"])][direction].append(record["value"])
        for (asset, system), group in sorted(groups.items()):
            if not group["stocks"]:
                self.unchecked_inventory_groups.append({"asset": asset, "system": system,
                    "reason": "No quantified stock record; no asset inventory closure claim."})
                continue
            factor = units[system]["flowToStockFactor"]
            self.inventory_balances.append(self.balance_record(asset, system,
                math.fsum(item["opening"] for item in group["stocks"]),
                math.fsum(item["closing"] for item in group["stocks"]),
                math.fsum(group["in"]) * factor, math.fsum(group["out"]) * factor,
                units[system]["stockUnit"]))
        systems = sorted({record["system"] for record in ledger["stocks"].values()
                          if record["asset"] in inside})
        for system in systems:
            selected = [record for record in ledger["stocks"].values()
                        if record["asset"] in inside and record["system"] == system]
            inflow, outflow = [], []
            for record in ledger["flows"].values():
                if record["system"] != system:
                    continue
                source_in, target_in = record["source"] in inside, record["target"] in inside
                if source_in != target_in:
                    (inflow if target_in else outflow).append(record["value"])
            for record in ledger["exchanges"].values():
                if record["system"] == system:
                    (inflow if record["direction"] == "inflow" else outflow).append(record["value"])
            factor = units[system]["flowToStockFactor"]
            result = self.balance_record("represented_site_inventory", system,
                math.fsum(item["opening"] for item in selected),
                math.fsum(item["closing"] for item in selected),
                math.fsum(inflow) * factor, math.fsum(outflow) * factor, units[system]["stockUnit"])
            result["scope"] = "Only quantified commissioning inventory; excludes unresolved ecosystem quantities."
            self.boundary_balances.append(result)
        self.checked_counts["assetSystemBalances"] = len(self.inventory_balances)
        self.checked_counts["boundarySystemBalances"] = len(self.boundary_balances)

    def calculated_number(self, actual, expected, path, unit):
        """Compare a declared result with an independently computed result."""
        tolerance = max(1e-7, abs(expected) * 1e-10)
        passed = finite_number(actual) and abs(actual - expected) <= tolerance
        self.calculation_checks.append({"path": path, "reported": actual,
            "independentlyCalculated": expected, "unit": unit,
            "tolerance": tolerance, "status": "pass" if passed else "fail"})
        self.require(passed, "calculation_agreement", path,
                     f"Expected {expected!r} {unit} from the independent formula; received {actual!r}.")

    def check_calculations(self, calculations, ledger):
        """Fixed-design verification; never import or execute calculations.py.

        Known prompt geometry is fixed independently here. Scenario parameters
        are explicit design assumptions, not inferred measured site data.
        """
        if not self.require(isinstance(calculations, dict), "calculations_type", "calculations.json",
                            "Expected a calculations object."):
            return
        c = calculations
        provided = c.get("provided", {})
        geometry = c.get("geometry", {})
        quantities = c.get("quantities", {})
        planting = c.get("planting", {})
        pilot = c.get("pilot", {})
        if not self.require(all(isinstance(item, dict) for item in
                                (provided, geometry, quantities, planting, pilot)),
                            "calculation_sections", "calculations.json", "Expected calculation section objects."):
            return

        # Prompt facts and this version's independently stated design inputs.
        shoreline, lake_area_ha = 9200.0, 24.0
        fraction, height, horizontal_ratio = 0.8, 2.0, 4.0
        bench_width, bench_depth, buffer_width = 1.5, 0.3, 5.0
        bank_density, buffer_density, bench_density = 2.0, 2.0, 4.0
        module_length, blanket_multiplier, pilot_length = 2.0, 1.10, 460.0
        self.independent_calculation_basis = {
            "prompt": {"shoreline_m": shoreline, "lake_area_ha": lake_area_ha,
                       "bank_height_constraint_m": ">1.5"},
            "conditionalScenario": {"treatedFraction": fraction, "bankHeight_m": height,
                "slopeHorizontalToVertical": horizontal_ratio,
                "landwardBenchWidth_m": bench_width, "benchDepth_m": bench_depth,
                "bufferWidth_m": buffer_width, "moduleLength_m": module_length,
                "blanketGrossMultiplier": blanket_multiplier, "includedPilotLength_m": pilot_length,
                "bankDensity_perSlopeM2": bank_density, "bufferDensity_perM2": buffer_density,
                "benchDensity_perM2": bench_density},
            "method": "Independent direct arithmetic in validate.py; calculations.py is not executed or imported.",
            "physicalInterpretation": "Uniform straight cross-section; bench excavated landward from bank-top ground. Arithmetic does not verify assumed height, normal-water datum, footprint availability, overlap, stability, or habitat response."
        }
        self.calculated_number(provided.get("shoreline_m"), shoreline, "provided.shoreline_m", "m")
        self.calculated_number(provided.get("lake_area_ha"), lake_area_ha, "provided.lake_area_ha", "ha")
        self.require(provided.get("bank_height_m") == ">1.5", "prompt_height", "provided.bank_height_m",
                     "Preserve the prompt's lower-bound height; a scenario height is not a surveyed height.")
        assumed = {"treated_share_percent": (fraction * 100, "%"), "bank_height_m": (height, "m"),
            "slope_H_to_V": (horizontal_ratio, "ratio"), "bench_width_m": (bench_width, "m"),
            "bench_depth_below_normal_water_m": (bench_depth, "m"), "buffer_width_m": (buffer_width, "m")}
        for field, (expected, unit) in assumed.items():
            self.calculated_number(geometry.get(field), expected, "geometry." + field, unit)
        self.require(height > 1.5, "height_constraint", "geometry.bank_height_m",
                     "Scenario height must respect the supplied strict lower bound.")
        for field, expected in (("bank_density_per_surface_m2", bank_density),
                                ("buffer_density_per_m2", buffer_density),
                                ("bench_density_per_m2", bench_density)):
            self.calculated_number(planting.get(field), expected, "planting." + field, "planting_units/m2")

        length = shoreline * fraction
        deferred = shoreline - length
        run = horizontal_ratio * height
        face_per_metre = math.sqrt(run * run + height * height)
        face_area = length * face_per_metre
        bank_plan = length * run
        bench_area, buffer_area = length * bench_width, length * buffer_width
        setback = bench_width + run + buffer_width
        corridor = length * setback
        bank_cut = length * run * height * 0.5
        bench_cut = length * bench_width * (height + bench_depth)
        soil_export = bank_cut + bench_cut
        existing_lake = lake_area_ha * 10000
        geometry_expected = {
            "treated_length_m": (length, "m"), "deferred_length_m": (deferred, "m"),
            "bank_run_m": (run, "m"), "landward_setback_m": (setback, "m"),
            "land_corridor_m2": (corridor, "m2"), "bank_plan_m2": (bank_plan, "m2"),
            "bank_surface_m2": (face_area, "m2_slope"), "buffer_m2": (buffer_area, "m2"),
            "bench_m2": (bench_area, "m2"), "existing_lake_m2": (existing_lake, "m2"),
            "scenario_lake_m2": (existing_lake + bench_area, "m2"),
            "wet_bench_percent_of_existing_lake": (bench_area / existing_lake * 100, "%")}
        for field, (expected, unit) in geometry_expected.items():
            self.calculated_number(geometry.get(field), expected, "geometry." + field, unit)
        if all(finite_number(geometry.get(field)) for field in ("treated_length_m", "deferred_length_m")):
            self.calculated_number(geometry["treated_length_m"] + geometry["deferred_length_m"],
                                   shoreline, "geometry.shoreline_partition", "m")
        if all(finite_number(geometry.get(field)) for field in ("bank_plan_m2", "bench_m2", "buffer_m2")):
            self.calculated_number(geometry["bank_plan_m2"] + geometry["bench_m2"] + geometry["buffer_m2"],
                                   corridor, "geometry.corridor_partition", "m2")

        bank_plugs = math.ceil(face_area * bank_density)
        buffer_plugs = math.ceil(buffer_area * buffer_density)
        bench_plugs = math.ceil(bench_area * bench_density)
        all_plugs = bank_plugs + buffer_plugs + bench_plugs
        toe_modules = math.ceil(length / module_length)
        blanket_gross = math.ceil(face_area * blanket_multiplier)
        quantities_expected = {
            "bank_plugs": (bank_plugs, "planting_units"), "buffer_plugs": (buffer_plugs, "planting_units"),
            "bench_plugs": (bench_plugs, "planting_units"), "all_plugs": (all_plugs, "planting_units"),
            "toe_modules": (toe_modules, "modules"), "blanket_net_m2": (face_area, "m2_slope"),
            "blanket_gross_m2": (blanket_gross, "m2_product"),
            "blanket_overlap_m2": (blanket_gross - face_area, "m2_product"),
            "bank_cut_m3": (bank_cut, "m3_in_situ_equivalent"),
            "bench_cut_m3": (bench_cut, "m3_in_situ_equivalent"),
            "soil_export_m3": (soil_export, "m3_in_situ_equivalent")}
        self.require(set(quantities) == set(quantities_expected), "calculation_quantities", "quantities",
                     "All reported takeoff quantities must be independently checked.")
        for field, (expected, unit) in quantities_expected.items():
            self.calculated_number(quantities.get(field), expected, "quantities." + field, unit)
        self.calculated_number(toe_modules * module_length, length, "derived.toe_coverage", "m")

        self.calculated_number(pilot.get("length_m"), pilot_length, "pilot.length_m", "m")
        self.calculated_number(pilot.get("share_of_proposed_package_percent"),
                               pilot_length / length * 100, "pilot.share_of_proposed_package_percent", "%")
        self.calculated_number(pilot.get("land_corridor_m2"), pilot_length * setback,
                               "pilot.land_corridor_m2", "m2")
        pilot_cut = pilot_length * (run * height / 2 + bench_width * (height + bench_depth))
        self.calculated_number(pilot.get("excavation_m3_in_situ"), pilot_cut,
                               "pilot.excavation_m3_in_situ", "m3_in_situ_equivalent")
        self.require(0 < pilot_length <= length, "pilot_inclusion", "pilot",
                     "Pilot must be a subset of treated shoreline.")
        self.independent_calculation_basis["pilotAccounting"] = {
            "pilot_m": pilot_length, "laterRollout_m": length - pilot_length,
            "fullTreatedPackage_m": length, "includedNotAdded": True,
            "evidence": "Every exported full-package inventory is compared with the 7360 m takeoff, without adding the pilot."}
        self.require(ledger.get("geometry") == geometry, "calculation_ledger_geometry", "ledger.geometry",
                     "Ledger geometry must match the independently checked calculation geometry.")
        self.require(ledger.get("pilot") == pilot, "calculation_ledger_pilot", "ledger.pilot",
                     "Ledger pilot must match the independently checked calculation pilot.")
        self.calculated_number(ledger.get("monitoring", {}).get("pilotLength_m"), pilot_length,
                               "ledger.monitoring.pilotLength_m", "m")
        self.require(c.get("period") == ledger.get("boundary", {}).get("period"),
                     "calculation_period", "calculations.period", "Calculations and ledger must use the same period.")

        sensitivities = c.get("height_sensitivity")
        expected_heights = (1.6, 2.0, 2.5, 3.0)
        if self.require(isinstance(sensitivities, list) and len(sensitivities) == len(expected_heights),
                        "sensitivity_cases", "height_sensitivity", "Expected all four declared height scenarios."):
            for index, (row, test_height) in enumerate(zip(sensitivities, expected_heights)):
                path = f"height_sensitivity[{index}]"
                if not self.require(isinstance(row, dict), "sensitivity_row", path, "Expected scenario object."):
                    continue
                test_setback = bench_width + horizontal_ratio * test_height + buffer_width
                # Recompute triangular layback and rectangular bench separately.
                test_bank_cut = length * (horizontal_ratio * test_height) * test_height / 2
                test_bench_cut = length * bench_width * (test_height + bench_depth)
                expected = {"bank_height_m": (test_height, "m"), "setback_m": (test_setback, "m"),
                    "land_corridor_ha": (length * test_setback / 10000, "ha"),
                    "excavation_m3_in_situ": (test_bank_cut + test_bench_cut, "m3_in_situ_equivalent")}
                self.require(set(row) == set(expected), "sensitivity_fields", path,
                             "Every sensitivity output must be independently checked.")
                for field, (value, unit) in expected.items():
                    self.calculated_number(row.get(field), value, path + "." + field, unit)

        # Bind the independently recomputed takeoff to actual exported lots.
        stock_expected = {
            "bank": (0, bank_plugs, "habitat"), "buffer": (0, buffer_plugs, "habitat"),
            "bench": (0, bench_plugs, "habitat"), "nursery": (all_plugs, 0, "habitat"),
            "cut": (soil_export, 0, "soil"), "staging": (0, 0, "soil"),
            "receiver": (0, soil_export, "soil"), "toe_supplier": (toe_modules, 0, "toe_modules"),
            "toe": (0, toe_modules, "toe_modules"), "blanket_supplier": (blanket_gross, 0, "blanket"),
            "blanket": (0, blanket_gross, "blanket")}
        expected_stock_ids = {"glh_s_" + key for key in stock_expected}
        self.require(set(self.stocks) == expected_stock_ids, "takeoff_stock_ids", "graph.stocks",
                     "The fixed-design stock schedule must match all independently checked stock lots.")
        for key, (opening, closing, system) in stock_expected.items():
            identifier = "glh_s_" + key
            unit = ledger["systemUnits"][system]["stockUnit"]
            graph_record = self.stocks.get(identifier, {})
            ledger_record = ledger["stocks"].get(identifier, {})
            self.require(ledger_record.get("system") == system, "takeoff_stock_system", identifier,
                         "Stock system must agree with its independently checked quantity.")
            for field, value in (("opening", opening), ("closing", closing)):
                self.calculated_number(graph_record.get(field), value, "graph.stocks." + identifier + "." + field, unit)
                self.calculated_number(ledger_record.get(field), value, "ledger.stocks." + identifier + "." + field, unit)
        flow_expected = {"bank": (bank_plugs, "habitat"), "buffer": (buffer_plugs, "habitat"),
            "bench": (bench_plugs, "habitat"), "cut_stage": (soil_export, "soil"),
            "stage_receiver": (soil_export, "soil"), "toe": (toe_modules, "toe_modules"),
            "blanket": (blanket_gross, "blanket")}
        self.require(set(self.flows) == {"glh_f_" + key for key in flow_expected}, "takeoff_flow_ids", "graph.flows",
                     "The fixed-design flow schedule must match all independently checked transfers.")
        for key, (value, system) in flow_expected.items():
            identifier = "glh_f_" + key
            unit = ledger["systemUnits"][system]["flowUnit"]
            self.calculated_number(self.flows.get(identifier, {}).get("value"), value,
                                   "graph.flows." + identifier + ".value", unit)
            self.calculated_number(ledger["flows"].get(identifier, {}).get("value"), value,
                                   "ledger.flows." + identifier + ".value", unit)

        # Reconcile reported balance totals both with geometry-derived expected
        # quantities and the graph/ledger balance recomputation above.
        boundary_expected = {
            "habitat": {"opening": 0, "imports": all_plugs, "exports": 0, "closing": all_plugs},
            "soil": {"opening": soil_export, "imports": 0, "exports": soil_export, "closing": 0},
            "toe_modules": {"opening": 0, "imports": toe_modules, "exports": 0, "closing": toe_modules},
            "blanket": {"opening": 0, "imports": blanket_gross, "exports": 0, "closing": blanket_gross}}
        reported_balances = c.get("boundaryBalances", {})
        if self.require(isinstance(reported_balances, dict), "calculation_balances", "boundaryBalances",
                        "Expected a system balance map."):
            self.require(set(reported_balances) == set(boundary_expected), "calculation_balance_systems", "boundaryBalances",
                         "Expected the four quantified commissioning systems only.")
            independently_balanced = {row["system"]: row for row in self.boundary_balances}
            for system, expected in boundary_expected.items():
                reported = reported_balances.get(system, {})
                if not self.require(isinstance(reported, dict), "calculation_balance_record", system,
                                    "Expected balance record."):
                    continue
                unit = ledger["systemUnits"][system]["stockUnit"]
                self.require(reported.get("unit") == unit, "calculation_balance_unit", system,
                             "Reported balance unit must match the system stock unit.")
                expected["residual"] = expected["opening"] + expected["imports"] - expected["exports"] - expected["closing"]
                field_map = {"opening": "opening", "imports": "inflowInStockUnits", "exports": "outflowInStockUnits",
                             "closing": "closing", "residual": "residual"}
                for field, value in expected.items():
                    self.calculated_number(reported.get(field), value, "calculations.boundaryBalances." + system + "." + field, unit)
                    self.calculated_number(independently_balanced.get(system, {}).get(field_map[field]), value,
                                           "recomputed.boundaryBalances." + system + "." + field, unit)
        outcomes = c.get("operational_outcomes", {})
        for field in ("native_cover", "bank_erosion_reduction_percent", "lake_total_phosphorus_change_percent", "lake_water_balance_m3"):
            self.require(isinstance(outcomes, dict) and field in outcomes and outcomes[field] is None,
                         "unresolved_outcome", "operational_outcomes." + field,
                         "Unmodeled environmental outcome must remain explicitly unresolved, not numeric zero.")
        self.checked_counts["independentCalculationComparisons"] = len(self.calculation_checks)

    def run(self):
        model = self.read("model.json")
        graph = self.read("graph.json")
        ledger = self.read("ledger.json")
        calculations = self.read("calculations.json")
        self.original_model = model
        if model is not None and self.check_models(model) and graph is not None:
            parts = self.check_graph(graph)
            if parts is not None and ledger is not None:
                self.check_ledger(ledger, parts)
                if not self.errors and calculations is not None:
                    self.check_calculations(calculations, ledger)
        if isinstance(ledger, dict):
            unresolved = ledger.get("unresolved", [])
            self.checked_counts["unresolvedRecords"] = len(unresolved) if isinstance(unresolved, (list, dict)) else 0
        if calculations is not None:
            self.checked_counts["calculationDocumentsParsed"] = 1
        return {"status": "pass" if not self.errors else "fail", "passed": not self.errors,
            "validator": "stdlib local DTDL-shaped export and commissioning-inventory checker",
            "scope": "Schema, identifiers, containment, boundary selections, ledger parity, declared units, independent geometry/takeoff arithmetic and sensitivities, exported calculation agreement, and represented commissioning inventories.",
            "limitations": [
                "This is not official DTDL-parser validation and does not perform an Azure import.",
                "It does not establish ecological, geotechnical, hydraulic, habitat, nutrient-removal, or water-quality performance.",
                "Unresolved quantities are not zero and are excluded from numerical closure claims.",
                "Geometry, takeoff, pilot inclusion and height sensitivities are recomputed independently from the explicit fixed-scenario assumptions; graph/ledger quantities and reported boundary totals are compared with those results.",
                "The 2 m bank height and 1.6–3 m sensitivity cases are assumed, not surveyed or verified; normal-water datum, corridor fit, geometric overlap and physical feasibility remain unresolved.",
                "Nonempty assumptions and units are checked structurally; their empirical validity is not established.",
            ], "checkedCounts": dict(self.checked_counts), "errors": self.errors,
            "warnings": self.warnings, "inventoryBalances": self.inventory_balances,
            "boundaryBalances": self.boundary_balances,
            "uncheckedInventoryGroups": self.unchecked_inventory_groups,
            "independentCalculationBasis": self.independent_calculation_basis,
            "calculationChecks": self.calculation_checks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    validator = Validator(args.directory)
    try:
        report = validator.run()
    except Exception as exc:
        # Malformed files must produce a failed report rather than a false pass.
        validator.error("validator_exception", "inputs", f"{type(exc).__name__}: {exc}")
        report = {"status": "fail", "passed": False, "errors": validator.errors,
                  "warnings": validator.warnings,
                  "scope": "Validation stopped on malformed input; no completeness claim."}
    destination = args.output or args.directory / "validation-results.json"
    with destination.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    print(json.dumps({"status": report["status"], "errors": len(report["errors"]),
                      "warnings": len(report.get("warnings", [])),
                      "report": str(destination)}, ensure_ascii=False))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
