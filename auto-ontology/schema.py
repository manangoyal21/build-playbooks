"""Minimal ontology JSON Schema validator and JSON-LD / Turtle exporter.

Implements structured-decoding-schemas:
- Rule 1: Two-step NL-to-Format separation (free-form reasoning first, strict schema serialization second).
- Rule 4: Minimal JSON Schema (only fields downstream graph/OWL consumers need; no over-constraining regexes).
- Rule 5: Deterministic schema compliance verification before accepting any model output.
"""
import json

ONTOLOGY_SCHEMA = {
    "type": "object",
    "required": ["domain", "classes", "subClassOf", "relations", "disjointWith"],
    "properties": {
        "domain": {"type": "string"},
        "classes": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["id", "definition", "citations"],
                "properties": {
                    "id": {"type": "string"},
                    "definition": {"type": "string"},
                    "citations": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "subClassOf": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["child", "parent", "citations"],
                "properties": {
                    "child": {"type": "string"},
                    "parent": {"type": "string"},
                    "citations": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "relations": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["name", "domain", "range", "citations"],
                "properties": {
                    "name": {"type": "string"},
                    "domain": {"type": "string"},
                    "range": {"type": "string"},
                    "citations": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "disjointWith": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["a", "b", "citations"],
                "properties": {
                    "a": {"type": "string"},
                    "b": {"type": "string"},
                    "citations": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
    },
}


def validate_schema(obj):
    """Return a list of schema compliance errors (empty list = 100% schema compliant)."""
    errors = []
    if not isinstance(obj, dict):
        return ["root must be a JSON object"]
    for key in ONTOLOGY_SCHEMA["required"]:
        if key not in obj:
            errors.append(f"missing required top-level key '{key}'")
    if errors:
        return errors
    if not isinstance(obj["domain"], str) or not obj["domain"].strip():
        errors.append("domain must be a non-empty string")

    def _check_list(field, req_str_keys):
        items = obj.get(field)
        if not isinstance(items, list):
            errors.append(f"'{field}' must be an array")
            return
        for idx, it in enumerate(items):
            if not isinstance(it, dict):
                errors.append(f"{field}[{idx}] must be an object")
                continue
            for rk in req_str_keys:
                if not isinstance(it.get(rk), str) or not it[rk].strip():
                    errors.append(f"{field}[{idx}].{rk} must be a non-empty string")
            cits = it.get("citations")
            if not isinstance(cits, list) or not all(isinstance(c, str) and c.strip() for c in cits):
                errors.append(f"{field}[{idx}].citations must be an array of non-empty strings")

    _check_list("classes", ("id", "definition"))
    _check_list("subClassOf", ("child", "parent"))
    _check_list("relations", ("name", "domain", "range"))
    _check_list("disjointWith", ("a", "b"))
    return errors


def to_jsonld(ont, base_iri="https://example.org/ontology#"):
    graph = []
    sub_map = {}
    for e in ont["subClassOf"]:
        sub_map.setdefault(e["child"], []).append(e["parent"])
    disj_map = {}
    for d in ont["disjointWith"]:
        disj_map.setdefault(d["a"], []).append(d["b"])
    for c in ont["classes"]:
        node = {
            "@id": f"ont:{c['id']}",
            "@type": "owl:Class",
            "rdfs:comment": c["definition"],
            "prov:wasDerivedFrom": c["citations"],
        }
        if c["id"] in sub_map:
            node["rdfs:subClassOf"] = [{"@id": f"ont:{p}"} for p in sorted(sub_map[c["id"]])]
        if c["id"] in disj_map:
            node["owl:disjointWith"] = [{"@id": f"ont:{b}"} for b in sorted(disj_map[c["id"]])]
        graph.append(node)
    for r in ont["relations"]:
        graph.append({
            "@id": f"ont:{r['name']}",
            "@type": "owl:ObjectProperty",
            "rdfs:domain": {"@id": f"ont:{r['domain']}"},
            "rdfs:range": {"@id": f"ont:{r['range']}"},
            "prov:wasDerivedFrom": r["citations"],
        })
    return {
        "@context": {
            "ont": base_iri,
            "owl": "http://www.w3.org/2002/07/owl#",
            "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
            "prov": "http://www.w3.org/ns/prov#",
        },
        "@graph": graph,
    }


def to_turtle(ont, base_iri="https://example.org/ontology#"):
    lines = [
        f"@prefix ont: <{base_iri}> .",
        "@prefix owl: <http://www.w3.org/2002/07/owl#> .",
        "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
        "",
    ]
    for c in ont["classes"]:
        defn = json.dumps(c["definition"])
        lines.append(f"ont:{c['id']} a owl:Class ; rdfs:comment {defn} .")
    for e in ont["subClassOf"]:
        lines.append(f"ont:{e['child']} rdfs:subClassOf ont:{e['parent']} .")
    for d in ont["disjointWith"]:
        lines.append(f"ont:{d['a']} owl:disjointWith ont:{d['b']} .")
    for r in ont["relations"]:
        lines.append(
            f"ont:{r['name']} a owl:ObjectProperty ; "
            f"rdfs:domain ont:{r['domain']} ; rdfs:range ont:{r['range']} ."
        )
    return "\n".join(lines) + "\n"
