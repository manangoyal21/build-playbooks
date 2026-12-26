"""Atomic claim decomposition, factored verification, and citation grounding audit.

Implements hallucination-and-citation-grounding:
- Rule 1: Decompose ontology into atomic claims (class, subClassOf, relation, disjointWith).
- Rule 2, 3, 4: Factored verification of each atomic claim independently against source passages.
- Rule 5: Explicit cross-check flagging unsupported claims for pruning/revision.
- Rule 6: Compute both Citation Recall (all claims supported) and Citation Precision (no irrelevant citations).
"""
import copy
import re

STOP = set("a an and are as at be by for from has have in is it of on or that the to with via must can may".split())


def _split_camel(name):
    return re.sub(r"([a-z])([A-Z])", r"\1 \2", name).replace("_", " ").lower()


def _terms(text):
    expanded = _split_camel(text)
    words = re.findall(r"[a-z0-9]+", expanded)
    out = set()
    for w in words:
        if len(w) <= 2 or w in STOP:
            continue
        if w.endswith("ies") and len(w) > 4:
            w = w[:-3] + "y"
        elif w.endswith("es") and len(w) > 4:
            w = w[:-2]
        elif w.endswith("s") and len(w) > 3:
            w = w[:-1]
        out.add(w)
    return out


def decompose_atomic_claims(ont):
    """Break ontology into atomic verifiable claims (rule 1)."""
    claims = []
    for c in ont["classes"]:
        claims.append({
            "kind": "class",
            "key": c["id"],
            "question": f"Does the source corpus define or mention the concept '{_split_camel(c['id'])}'?",
            "anchors": [_split_camel(c["id"])],
            "citations": c["citations"],
        })
    for e in ont["subClassOf"]:
        claims.append({
            "kind": "subClassOf",
            "key": f"{e['child']} -> {e['parent']}",
            "question": f"Does the source support that '{_split_camel(e['child'])}' is a subtype of '{_split_camel(e['parent'])}'?",
            "anchors": [_split_camel(e["child"]), _split_camel(e["parent"])],
            "citations": e["citations"],
        })
    for r in ont["relations"]:
        claims.append({
            "kind": "relation",
            "key": f"{r['domain']} --{r['name']}--> {r['range']}",
            "question": f"Does the source link '{_split_camel(r['domain'])}' to '{_split_camel(r['range'])}' via '{_split_camel(r['name'])}'?",
            "anchors": [_split_camel(r["domain"]), _split_camel(r["range"])],
            "citations": r["citations"],
        })
    for d in ont["disjointWith"]:
        claims.append({
            "kind": "disjointWith",
            "key": f"{d['a']} != {d['b']}",
            "question": f"Does the source state '{_split_camel(d['a'])}' and '{_split_camel(d['b'])}' are mutually exclusive?",
            "anchors": [_split_camel(d["a"]), _split_camel(d["b"])],
            "citations": d["citations"],
        })
    return claims


def _passage_supports_anchor(passage_terms, anchor_text):
    a_terms = _terms(anchor_text)
    if not a_terms:
        return False
    overlap = len(a_terms & passage_terms)
    return overlap >= max(1, (len(a_terms) + 1) // 2)


def audit_and_prune(ont, corpus):
    """Run factored citation audit (recall + precision) and prune unsupported claims.

    corpus: dict of {passage_id: passage_text}
    """
    passage_terms = {pid: _terms(txt) for pid, txt in corpus.items()}
    claims = decompose_atomic_claims(ont)

    supported_claims = 0
    total_citations = 0
    relevant_citations = 0
    report = []

    for cl in claims:
        valid_cits = [cid for cid in cl["citations"] if cid in passage_terms]
        # Factored verification: check cited passages independently against claim anchors
        joint_terms = set()
        cit_hits = 0
        for cid in valid_cits:
            pt = passage_terms[cid]
            joint_terms |= pt
            total_citations += 1
            if any(_passage_supports_anchor(pt, anc) for anc in cl["anchors"]):
                relevant_citations += 1
                cit_hits += 1
        # Missing/non-existent citations count against precision
        total_citations += len(cl["citations"]) - len(valid_cits)

        recalled = bool(valid_cits) and all(_passage_supports_anchor(joint_terms, anc) for anc in cl["anchors"])
        if recalled:
            supported_claims += 1
        report.append({
            "kind": cl["kind"],
            "key": cl["key"],
            "citations": cl["citations"],
            "supported": recalled,
            "relevant_cits": cit_hits,
        })

    recall = supported_claims / len(claims) if claims else 1.0
    precision = relevant_citations / total_citations if total_citations else 1.0

    # Prune unsupported claims cleanly (step 5 of hallucination-and-citation-grounding)
    supported_by_kind = {(r["kind"], r["key"]) for r in report if r["supported"]}
    pruned = copy.deepcopy(ont)
    pruned["classes"] = [c for c in pruned["classes"] if ("class", c["id"]) in supported_by_kind]
    kept_ids = {c["id"] for c in pruned["classes"]}
    pruned["subClassOf"] = [
        e for e in pruned["subClassOf"]
        if ("subClassOf", f"{e['child']} -> {e['parent']}") in supported_by_kind
        and e["child"] in kept_ids and e["parent"] in kept_ids
    ]
    pruned["relations"] = [
        r for r in pruned["relations"]
        if ("relation", f"{r['domain']} --{r['name']}--> {r['range']}") in supported_by_kind
        and r["domain"] in kept_ids and r["range"] in kept_ids
    ]
    pruned["disjointWith"] = [
        d for d in pruned["disjointWith"]
        if ("disjointWith", f"{d['a']} != {d['b']}") in supported_by_kind
        and d["a"] in kept_ids and d["b"] in kept_ids
    ]
    # Also drop irrelevant citations from kept items so citation precision reaches 100%
    for section, anchor_fn in (
        ("classes", lambda x: [_split_camel(x["id"])]),
        ("subClassOf", lambda x: [_split_camel(x["child"]), _split_camel(x["parent"])]),
        ("relations", lambda x: [_split_camel(x["domain"]), _split_camel(x["range"])]),
        ("disjointWith", lambda x: [_split_camel(x["a"]), _split_camel(x["b"])]),
    ):
        for item in pruned[section]:
            anchors = anchor_fn(item)
            item["citations"] = [
                cid for cid in item["citations"]
                if cid in passage_terms and any(_passage_supports_anchor(passage_terms[cid], a) for a in anchors)
            ]

    return pruned, {
        "total_claims": len(claims),
        "supported_claims": supported_claims,
        "citation_recall": round(recall, 4),
        "citation_precision": round(precision, 4),
        "pruned_items": [r for r in report if not r["supported"]],
        "claims": report,
    }
