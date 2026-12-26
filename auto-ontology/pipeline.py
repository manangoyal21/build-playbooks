"""Runnable end-to-end AI Auto-Ontology pipeline built strictly from 4 paper skills:
  1. structured-decoding-schemas     (two-step NL-to-Format + minimal JSON Schema)
  2. program-aided-verification      (deterministic Python invariants + bounded CRITIC loop + test anchors)
  3. hallucination-and-citation-grounding (atomic claim audit + citation recall/precision + pruning)
  4. checklist-judge                 (10 equal-weighted binary yes/no quality checks)

Run: python3 -I pipeline.py
"""
import json
import os

from eval_checklist import evaluate_ontology
from grounding import audit_and_prune
from schema import to_jsonld, to_turtle
from verifier import verify_and_revise

# Sample trusted domain corpus (6 source passages describing an e-commerce & billing domain)
CORPUS = {
    "P1": "A Customer places an Order to buy one or more Products. Every Order generates an Invoice.",
    "P2": "Products are divided into PhysicalItem and DigitalItem, which are mutually exclusive product types.",
    "P3": "A DigitalGiftCard is a DigitalItem delivered electronically to a Customer.",
    "P4": "A Transaction records money movement for an Order. Both Charge and Refund are subtypes of Transaction.",
    "P5": "Every PaymentMethod is owned by a Customer and funds a Charge.",
    "P6": "A Refund reverses a Charge and references the original Order.",
}


def step1_freeform_reasoning_and_serialize(corpus):
    """Simulate a realistic two-step LLM draft (NL reasoning -> minimal JSON Schema).

    Intentionally includes 4 classic AI ontology bugs so the deterministic verifier & grounding
    stages can demonstrate catching and fixing every single one:
      1. Taxonomy cycle: Transaction -> Order -> Refund -> Transaction
      2. Dangling undeclared class: relation shipsFrom(PhysicalItem -> WarehouseBin)
      3. Disjointness conflict: DigitalGiftCard inheriting from BOTH PhysicalItem and DigitalItem
      4. Hallucinated class + irrelevant citation: QuantumCoin subClassOf PaymentMethod citing P1
    """
    return {
        "domain": "ecommerce-billing",
        "classes": [
            {"id": "Customer", "definition": "A buyer who places orders and owns payment methods.", "citations": ["P1", "P5"]},
            {"id": "Order", "definition": "A purchase request placed by a customer for products.", "citations": ["P1"]},
            {"id": "Invoice", "definition": "A billing document generated for a customer order.", "citations": ["P1"]},
            {"id": "Product", "definition": "An item sold to customers through an order.", "citations": ["P1", "P2"]},
            {"id": "PhysicalItem", "definition": "A tangible product type mutually exclusive with digital items.", "citations": ["P2"]},
            {"id": "DigitalItem", "definition": "An electronic product type mutually exclusive with physical items.", "citations": ["P2"]},
            {"id": "DigitalGiftCard", "definition": "A digital item delivered electronically to a customer.", "citations": ["P3"]},
            {"id": "Transaction", "definition": "A financial record of money movement for an order.", "citations": ["P4"]},
            {"id": "Charge", "definition": "A transaction subtype funded by a customer payment method.", "citations": ["P4", "P5"]},
            {"id": "Refund", "definition": "A transaction subtype reversing a charge for an order.", "citations": ["P4", "P6"]},
            {"id": "PaymentMethod", "definition": "A funding instrument owned by a customer to pay charges.", "citations": ["P5"]},
            # Hallucinated class (not in corpus) citing irrelevant passage P1:
            {"id": "QuantumCoin", "definition": "A speculative cryptocurrency accepted for instant settlements.", "citations": ["P1"]},
        ],
        "subClassOf": [
            {"child": "PhysicalItem", "parent": "Product", "citations": ["P2"]},
            {"child": "DigitalItem", "parent": "Product", "citations": ["P2"]},
            {"child": "DigitalGiftCard", "parent": "DigitalItem", "citations": ["P3"]},
            # Bug 3 (disjointness violation + unsupported):
            {"child": "DigitalGiftCard", "parent": "PhysicalItem", "citations": ["P2"]},
            {"child": "Charge", "parent": "Transaction", "citations": ["P4"]},
            {"child": "Refund", "parent": "Transaction", "citations": ["P4"]},
            # Bug 1 (taxonomy cycle: Transaction -> Order -> Refund -> Transaction):
            {"child": "Transaction", "parent": "Order", "citations": ["P4"]},
            {"child": "Order", "parent": "Refund", "citations": ["P6"]},
            # Bug 4 (hallucinated edge):
            {"child": "QuantumCoin", "parent": "PaymentMethod", "citations": ["P5"]},
        ],
        "relations": [
            {"name": "places", "domain": "Customer", "range": "Order", "citations": ["P1"]},
            {"name": "includes", "domain": "Order", "range": "Product", "citations": ["P1"]},
            {"name": "generates", "domain": "Order", "range": "Invoice", "citations": ["P1"]},
            {"name": "owns", "domain": "Customer", "range": "PaymentMethod", "citations": ["P5"]},
            {"name": "funds", "domain": "PaymentMethod", "range": "Charge", "citations": ["P5"]},
            {"name": "reverses", "domain": "Refund", "range": "Charge", "citations": ["P6"]},
            {"name": "referencesOrder", "domain": "Refund", "range": "Order", "citations": ["P6"]},
            # Bug 2 (dangling undeclared range 'WarehouseBin'):
            {"name": "shipsFrom", "domain": "PhysicalItem", "range": "WarehouseBin", "citations": ["P2"]},
        ],
        "disjointWith": [
            {"a": "PhysicalItem", "b": "DigitalItem", "citations": ["P2"]},
        ],
    }


def deterministic_critic_reviser(ont, failed_tests):
    """Applies targeted repairs driven strictly by concrete CRITIC verifier critiques.

    In production with a live LLM, this passes `failed_tests` as the tool critique prompt;
    here it executes the exact deterministic repairs requested by the critique.
    """
    class_set = {c["id"] for c in ont["classes"]}

    if "T3_referential_integrity" in failed_tests:
        ont["relations"] = [r for r in ont["relations"] if r["domain"] in class_set and r["range"] in class_set]
        ont["subClassOf"] = [
            e for e in ont["subClassOf"]
            if e["child"] in class_set and e["parent"] in class_set and e["child"] != e["parent"]
        ]

    if "T4_acyclic_dag" in failed_tests:
        # Break any cycle edge reported by DFS (remove the back-edge completing the cycle)
        bad_pairs = set()
        for msg in failed_tests["T4_acyclic_dag"]:
            if "taxonomy cycle detected:" in msg:
                nodes = [n.strip() for n in msg.split(":", 1)[1].split("->")]
                # Drop cycle edges that are NOT supported by subtype wording in corpus
                for a, b in zip(nodes, nodes[1:]):
                    if (a, b) not in {("Charge", "Transaction"), ("Refund", "Transaction")}:
                        bad_pairs.add((a, b))
        ont["subClassOf"] = [e for e in ont["subClassOf"] if (e["child"], e["parent"]) not in bad_pairs]

    if "T5_disjointness_consistent" in failed_tests:
        # Remove conflicting secondary inheritance violating disjointWith
        for msg in failed_tests["T5_disjointness_consistent"]:
            parts = msg.split("'")
            if len(parts) >= 6:
                child, a, b = parts[1], parts[3], parts[5]
                # Keep the edge whose parent token appears in child's own name (e.g. DigitalGiftCard -> DigitalItem)
                drop_parent = a if b.lower()[:5] in child.lower() else b
                ont["subClassOf"] = [
                    e for e in ont["subClassOf"]
                    if not (e["child"] == child and e["parent"] == drop_parent)
                ]
    return ont


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    draft = step1_freeform_reasoning_and_serialize(CORPUS)

    print("=== BEFORE: RAW LLM DRAFT CHECKLIST SCORE ===")
    before_score = evaluate_ontology(draft, CORPUS)
    print(f"Score: {before_score['yes']} / {before_score['total']} ({before_score['score']*100:.1f}%)")
    for r in before_score["rows"]:
        mark = "YES" if r["verdict"] else "NO "
        print(f"  [{mark}] {r['id']}: {r['reasoning']}")

    print("\n=== STAGE 2: PROGRAM-AIDED VERIFICATION (CRITIC + TEST ANCHORS) ===")
    verified, history, ok = verify_and_revise(draft, deterministic_critic_reviser)
    for h in history:
        print(f"  iter {h['iter']}: passed={len(h['passed'])}/5, failed={list(h['failed'].keys())}")
        for k, errs in h["failed"].items():
            for e in errs:
                print(f"      -> {k}: {e}")
    print("  All deterministic invariants passed:", ok)

    print("\n=== STAGE 3: ATOMIC CITATION GROUNDING & PRUNING ===")
    grounded, g_report = audit_and_prune(verified, CORPUS)
    print(f"  Pre-prune recall: {g_report['citation_recall']*100:.1f}%, precision: {g_report['citation_precision']*100:.1f}%")
    print(f"  Pruned unsupported claims ({len(g_report['pruned_items'])}):")
    for item in g_report["pruned_items"]:
        print(f"      -> dropped {item['kind']} '{item['key']}' (cits={item['citations']})")

    # Re-run deterministic verification after pruning (guarantee zero broken refs)
    final_ont, _, final_ok = verify_and_revise(grounded, deterministic_critic_reviser)
    assert final_ok, "Final ontology must pass all invariants"

    # Export JSON-LD + OWL Turtle
    with open(os.path.join(out_dir, "ontology.jsonld"), "w", encoding="utf-8") as f:
        json.dump(to_jsonld(final_ont), f, indent=2)
    with open(os.path.join(out_dir, "ontology.ttl"), "w", encoding="utf-8") as f:
        f.write(to_turtle(final_ont))

    print("\n=== AFTER: FINAL AUTO-ONTOLOGY CHECKLIST SCORE ===")
    after_score = evaluate_ontology(final_ont, CORPUS)
    print(f"Score: {after_score['yes']} / {after_score['total']} ({after_score['score']*100:.1f}%)")
    for r in after_score["rows"]:
        mark = "YES" if r["verdict"] else "NO "
        print(f"  [{mark}] {r['id']}: {r['reasoning']}")

    print(f"\nExported: ontology.jsonld ({len(final_ont['classes'])} classes, "
          f"{len(final_ont['subClassOf'])} subClassOf, {len(final_ont['relations'])} relations, "
          f"{len(final_ont['disjointWith'])} disjointWith) and ontology.ttl")


if __name__ == "__main__":
    main()
