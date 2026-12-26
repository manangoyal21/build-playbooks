"""Deterministic ontology invariant verifier & bounded CRITIC repair loop.

Implements program-aided-verification:
- Rule 1: Offload all graph, logical, and referential checks to Python execution.
- Rule 2 & 3: External tool verification + concrete structured critique (never blind self-correction).
- Rule 5: Easy-to-hard ordered invariant tests with test anchors (reject regressions on passing tests).
- Rule 6: Hard iteration cap (MAX_ITERS = 3) to bound latency.
"""
from collections import defaultdict
import copy
import re

from schema import validate_schema

MAX_ITERS = 3


def _ancestors(node, parents_map):
    seen, stack = set(), list(parents_map.get(node, ()))
    while stack:
        cur = stack.pop()
        if cur not in seen:
            seen.add(cur)
            stack.extend(parents_map.get(cur, ()))
    return seen


def run_invariants(ont):
    """Run deterministic invariants sorted easy -> hard (rule 5 of program-aided-verification).

    Returns dict of {test_name: [list of concrete failure messages]}.
    """
    results = {}

    # 1. Schema compliance (easiest gate)
    results["T1_schema_valid"] = validate_schema(ont)
    if results["T1_schema_valid"]:
        return results

    class_ids = [c["id"] for c in ont["classes"]]
    class_set = set(class_ids)

    # 2. Duplicate / normalized-name collisions
    dup_errs = []
    seen_norm = {}
    for cid in class_ids:
        norm = re.sub(r"[^a-z0-9]", "", cid.lower())
        if norm in seen_norm:
            dup_errs.append(f"duplicate class '{cid}' collides with '{seen_norm[norm]}'")
        seen_norm[norm] = cid
    results["T2_unique_classes"] = dup_errs

    # 3. Referential integrity (no dangling classes or self-loops)
    ref_errs = []
    for e in ont["subClassOf"]:
        if e["child"] not in class_set:
            ref_errs.append(f"subClassOf child '{e['child']}' is not declared in classes")
        if e["parent"] not in class_set:
            ref_errs.append(f"subClassOf parent '{e['parent']}' is not declared in classes")
        if e["child"] == e["parent"]:
            ref_errs.append(f"self-loop subClassOf: '{e['child']}' -> '{e['parent']}'")
    for r in ont["relations"]:
        if r["domain"] not in class_set:
            ref_errs.append(f"relation '{r['name']}' domain '{r['domain']}' is undeclared")
        if r["range"] not in class_set:
            ref_errs.append(f"relation '{r['name']}' range '{r['range']}' is undeclared")
    for d in ont["disjointWith"]:
        if d["a"] not in class_set or d["b"] not in class_set:
            ref_errs.append(f"disjointWith ({d['a']}, {d['b']}) references undeclared class")
        if d["a"] == d["b"]:
            ref_errs.append(f"class '{d['a']}' cannot be disjointWith itself")
    results["T3_referential_integrity"] = ref_errs

    # 4. Taxonomy DAG acyclicity (DFS cycle detection)
    parents = defaultdict(list)
    for e in ont["subClassOf"]:
        if e["child"] in class_set and e["parent"] in class_set:
            parents[e["child"]].append(e["parent"])

    cycle_errs = []
    color = {}  # 0=unvisited, 1=visiting, 2=done

    def dfs(u, path):
        color[u] = 1
        for v in parents.get(u, ()):
            if color.get(v, 0) == 1:
                idx = path.index(v)
                cyc = " -> ".join(path[idx:] + [v])
                cycle_errs.append(f"taxonomy cycle detected: {cyc}")
            elif color.get(v, 0) == 0:
                dfs(v, path + [v])
        color[u] = 2

    for cid in class_ids:
        if color.get(cid, 0) == 0:
            dfs(cid, [cid])
    results["T4_acyclic_dag"] = cycle_errs

    # 5. Disjointness consistency across transitive hierarchy (hardest logical check)
    disj_errs = []
    if cycle_errs:
        disj_errs.append("blocked: resolve taxonomy cycle (T4) before checking disjointness")
    else:
        for d in ont["disjointWith"]:
            a, b = d["a"], d["b"]
            if a not in class_set or b not in class_set:
                continue
            for cid in class_ids:
                anc = _ancestors(cid, parents) | {cid}
                if a in anc and b in anc:
                    disj_errs.append(
                        f"disjointness violation: '{cid}' inherits from both disjoint classes '{a}' and '{b}'"
                    )
    results["T5_disjointness_consistent"] = disj_errs
    return results


def passing_anchors(results):
    return {name for name, errs in results.items() if not errs}


def verify_and_revise(draft_ont, reviser_fn, max_iters=MAX_ITERS):
    """CRITIC verify-and-revise loop with test anchors and hard iteration cap."""
    current = copy.deepcopy(draft_ont)
    history = []
    anchors = set()

    for step in range(1, max_iters + 1):
        res = run_invariants(current)
        failed = {k: v for k, v in res.items() if v}
        passed = passing_anchors(res)
        anchors |= passed
        history.append({"iter": step, "passed": sorted(passed), "failed": failed})
        if not failed:
            return current, history, True

        candidate = reviser_fn(copy.deepcopy(current), failed)
        cand_res = run_invariants(candidate)
        cand_passed = passing_anchors(cand_res)
        # Rule 5 test-anchor guard: reject revisions that break previously passing tests
        broken_anchors = anchors - cand_passed
        if broken_anchors:
            history[-1]["anchor_rejected"] = sorted(broken_anchors)
            continue
        current = candidate

    final_res = run_invariants(current)
    final_failed = {k: v for k, v in final_res.items() if v}
    history.append({"iter": max_iters + 1, "passed": sorted(passing_anchors(final_res)), "failed": final_failed})
    return current, history, not final_failed
