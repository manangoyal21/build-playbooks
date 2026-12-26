"""10-question equal-weighted binary checklist judge for generated ontologies.

Implements checklist-judge:
- Rule 1 & 2: Human-defined dimensions split into checkable yes/no questions.
- Rule 3: Uniform weighting (score = yes_count / total_questions).
- Rule 6: Explicit reasoning step recorded before each yes/no verdict.
- Rule 8: Hard logical, structural, and grounding checks executed deterministically by tools.
"""
import re

from grounding import audit_and_prune
from verifier import run_invariants


def evaluate_ontology(ont, corpus):
    """Return per-question yes/no verdicts with reasoning steps and equal-weighted score."""
    inv = run_invariants(ont)
    _, ground = audit_and_prune(ont, corpus)
    classes = ont.get("classes", [])
    class_ids = [c["id"] for c in classes]

    pascal_ok = bool(class_ids) and all(re.match(r"^[A-Z][A-Za-z0-9]+$", cid) for cid in class_ids)
    # Check every class participates in at least one relation or subClassOf edge
    connected = set()
    for e in ont.get("subClassOf", []):
        connected.update((e["child"], e["parent"]))
    for r in ont.get("relations", []):
        connected.update((r["domain"], r["range"]))
    orphans = [cid for cid in class_ids if cid not in connected]
    defs_ok = bool(classes) and all(len(c.get("definition", "").split()) >= 4 for c in classes)

    checks = [
        ("Structure", "Q1_schema_valid",
         "JSON conforms strictly to the minimal ontology schema with zero parse/type errors?",
         f"Schema errors: {len(inv.get('T1_schema_valid', []))}",
         not inv.get("T1_schema_valid")),
        ("Structure", "Q2_unique_classes",
         "Are all class identifiers unique with zero normalized duplicates?",
         f"Duplicate errors: {len(inv.get('T2_unique_classes', []))}",
         not inv.get("T2_unique_classes")),
        ("Structure", "Q3_referential_integrity",
         "Do all subClassOf, relation, and disjointWith edges reference declared classes?",
         f"Referential errors: {len(inv.get('T3_referential_integrity', []))}",
         not inv.get("T3_referential_integrity")),
        ("Structure", "Q4_acyclic_dag",
         "Is the subClassOf taxonomy strictly acyclic (valid DAG)?",
         f"Cycle errors: {len(inv.get('T4_acyclic_dag', []))}",
         not inv.get("T4_acyclic_dag")),
        ("Structure", "Q5_disjointness_consistent",
         "Are all disjointWith axioms satisfied across the transitive hierarchy?",
         f"Disjointness errors: {len(inv.get('T5_disjointness_consistent', []))}",
         not inv.get("T5_disjointness_consistent")),
        ("Grounding", "Q6_citation_recall",
         "Are 100% of atomic ontology claims supported by their cited source passages?",
         f"Citation recall: {ground['citation_recall']*100:.1f}% ({ground['supported_claims']}/{ground['total_claims']})",
         ground["citation_recall"] == 1.0),
        ("Grounding", "Q7_citation_precision",
         "Are 100% of cited passages relevant to the claims they cite (no noisy citations)?",
         f"Citation precision: {ground['citation_precision']*100:.1f}%",
         ground["citation_precision"] == 1.0),
        ("Modeling", "Q8_clean_naming",
         "Do all classes follow consistent PascalCase naming without punctuation clutter?",
         f"Classes checked: {len(class_ids)}",
         pascal_ok),
        ("Modeling", "Q9_no_orphan_classes",
         "Is every declared class connected to at least one taxonomy edge or relation?",
         f"Orphan classes: {orphans}",
         len(orphans) == 0),
        ("Modeling", "Q10_clear_definitions",
         "Does every class carry a substantive definition (at least 4 words)?",
         f"Defined classes: {sum(1 for c in classes if len(c.get('definition', '').split()) >= 4)}/{len(classes)}",
         defs_ok),
    ]

    rows = [
        {"dimension": dim, "id": qid, "question": q, "reasoning": r, "verdict": bool(ok)}
        for dim, qid, q, r, ok in checks
    ]
    yes_count = sum(1 for r in rows if r["verdict"])
    return {
        "yes": yes_count,
        "total": len(rows),
        "score": round(yes_count / len(rows), 4),
        "rows": rows,
    }
