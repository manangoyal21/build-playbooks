# AI Auto-Ontology System — Architecture Blueprint

*Structured using 7 verified research-backed skills from the `paper-skills` plugin (`rag-chunking-retrieval`, `structured-decoding-schemas`, `self-consistency-and-voting`, `program-aided-verification`, `hallucination-and-citation-grounding`, `uncertainty-and-abstention`, and `checklist-judge`).*

---

## 1. End-to-End System Architecture

```text
  SOURCES (Docs, DB Schemas, Specs, Policies, APIs)
                         │
                         ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 1. INGESTION & HYBRID EVIDENCE INDEX  (rag-chunking-retrieval)       │
│    Chunk w/ stable passage IDs → Hybrid BM25+Dense → Rerank →        │
│    Edge-position repacking (avoid lost-in-the-middle)                │
└──────────────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 2. TWO-STEP INDUCTION & CONSENSUS                                    │
│    (structured-decoding-schemas + self-consistency-and-voting)       │
│    2a. Free-form taxonomy & relation reasoning (N diverse samples)   │
│    2b. Minimal JSON Schema serialization (FSM/CFG constrained)       │
│    2c. Majority vote on canonical triples / USC on definitions       │
└──────────────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 3. DETERMINISTIC VERIFICATION LAYER  (program-aided-verification)    │
│    Python/OWL reasoner runs easy→hard checks (Schema → Uniqueness →  │
│    Ref Integrity → DAG Acyclicity → Disjointness/Domain-Range)       │
│    CRITIC verify-and-revise loop (max 3 iters + test-anchor guard)   │
└──────────────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 4. ATOMIC GROUNDING & HUMAN ESCALATION                               │
│    (hallucination-and-citation-grounding + uncertainty-and-abstention)│
│    • Split every class/edge/axiom into atomic claims                 │
│    • Factored verification against source passages (no draft bias)   │
│    • Citation Recall + Precision audit → prune unsupported claims    │
│    • Semantic entropy / agreement < threshold → Abstain & route to   │
│      Human Review Queue (never silently guess ambiguous merges)      │
└──────────────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 5. RELEASE QUALITY GATE & EXPORT  (checklist-judge)                  │
│    10–15 uniform yes/no checks (hard logic via tools, semantics via  │
│    single-prompt checklist judge, steps before verdict)              │
│    → Publish versioned OWL Turtle / JSON-LD / Graph DB diff          │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 2. Layer-by-Layer Design (Backed by Paper-Skills Rules)

### Layer 1: Ingestion & Retrieval (`rag-chunking-retrieval`)
- **Non-parametric evidence store (rule 1):** Keep raw domain docs, schemas, and policies in an updatable hybrid index with immutable `passage_id`s so ontology updates track source changes without model retraining (`arXiv 2005.11401`).
- **Hybrid BM25 + dense + reranker (rule 3 & rule 4):** When inducing a subdomain or checking whether a new concept already exists, retrieve candidates via BM25 + dense vectors and narrow with a reranker (`arXiv 2407.01219`).
- **Edge placement (rule 2 & rule 5):** Reverse-repack retrieved passages so the highest-signal definitions sit at the beginning or end of the prompt rather than buried in the middle (`arXiv 2307.03172`).

### Layer 2: Two-Step Schema Extraction (`structured-decoding-schemas`)
- **Reasoning-first, schema-second (rule 1):** Never force rigid JSON during conceptual taxonomy design (strict format constraints degrade reasoning). Run free-form concept/hierarchy analysis first, then serialize via NL-to-Format (`arXiv 2408.02442`).
- **Minimal JSON Schema (rule 4):** Keep only fields downstream consumers actually need (`classes`, `subClassOf`, `relations`, `disjointWith`, `citations`) — avoid heavy regexes or deep nesting that push decoding out of distribution (`arXiv 2501.10868`).
- **Direct constrained decoding for classification/extraction steps (rule 2, rule 3, rule 5, rule 6):** Use FSM/CFG decoding (e.g., XGrammar / Outlines) on the serialization and entity-typing steps, and benchmark compliance rate on your actual schema first (`arXiv 2307.09702`, `arXiv 2411.15100`).

### Layer 3: Multi-Sample Consensus (`self-consistency-and-voting`)
- **Sample diverse paths on hard taxonomy merges (rule 1 & rule 2):** Instead of greedy single-pass extraction, sample `N` diverse candidates for ambiguous edges (`subClassOf`, `disjointWith`, synonym merges) (`arXiv 2203.11171`).
- **Exact majority vote vs. USC (rule 3 & rule 4):** Aggregate canonical triples `(child, parent)` via exact-match majority vote; use Universal Self-Consistency (USC) when aggregating free-form class definitions (`arXiv 2311.17311`).
- **Difficulty-aware compute allocation (rule 5 & rule 6):** Spend `N=1` on straightforward explicit definitions and reserve `N=5–8` + verifier search for ambiguous cross-document hierarchy edges (saves up to 4x compute over flat best-of-N, `arXiv 2408.03314`).

### Layer 4: Deterministic Verification Engine (`program-aided-verification`)
- **Offload all graph & formal logic checks to code (rule 1):** Never ask an LLM whether a taxonomy is cyclic or disjoint-consistent. Run deterministic Python / OWL reasoner checks (`arXiv 2211.10435`):
  1. `T1`: JSON Schema compliance
  2. `T2`: Normalized ID uniqueness / near-duplicate detection
  3. `T3`: Referential integrity (zero undeclared classes, zero self-loops)
  4. `T4`: Strict DAG acyclicity (DFS cycle paths)
  5. `T5`: Transitive `disjointWith` and `domain`/`range` consistency
- **Bounded CRITIC loop + test anchors (rule 2, rule 3, rule 5, rule 6):** Feed exact deterministic error messages back to the reviser (never blind self-correction, `arXiv 2305.11738`), run tests easy to hard, reject any revision that breaks a previously passing test anchor (`arXiv 2401.08500`), and cap retries at **3 iterations**.

### Layer 5: Atomic Citation Grounding (`hallucination-and-citation-grounding`)
- **Atomic decomposition (rule 1):** Treat every class, `subClassOf` edge, relation, and `disjointWith` axiom as a standalone atomic claim with explicit `passage_id` citations (`arXiv 2305.14251`).
- **Factored verification (rule 3, rule 4, rule 5):** Verify each claim against retrieved passages in a clean context that cannot see the extraction draft, then cross-check inconsistencies (`arXiv 2309.11495`).
- **Dual citation metric (rule 6):** Enforce both Citation Recall (every claim supported by cited passages) and Citation Precision (no irrelevant citations attached); automatically prune unsupported claims and re-run Layer 4 (`arXiv 2305.14627`).

### Layer 6: Uncertainty & Human Review Queue (`uncertainty-and-abstention`)
- **Meaning-space uncertainty (rule 1 & rule 3):** Do not trust raw verbal confidence or uncalibrated `P(True)` (rule 2, `arXiv 2207.05221`). Measure semantic disagreement across Layer 3 samples via semantic entropy / vote split (`arXiv 2302.09664`).
- **Strategic abstention (rule 4 & rule 5):** Any edge/merge whose sample agreement falls below threshold is abstained and routed to a human domain-expert review queue (`approve / edit / reject`). Track answered precision and unanswerable abstention recall separately (`arXiv 2407.18418`).

### Layer 7: Release Gate & Evaluation (`checklist-judge`)
- **Equal-weighted binary checklist (rule 1, rule 2, rule 3):** Replace vague 1–10 ontology ratings with 10–15 yes/no questions across 3 dimensions (`Structure`, `Grounding`, `Modeling`), scored as `yes / total` (`arXiv 2403.18771`).
- **Tool checks for hard facts, single-prompt checklist for semantics (rule 5, rule 6, rule 8):** Keep Layers 4 & 5 deterministic (`arXiv 2410.12784`); use a single-prompt checklist judge (reasoning steps before verdict, `arXiv 2303.16634`) only for subjective modeling criteria.
- **Validate against domain experts before trusting auto-scores (rule 7):** Calibrate the semantic checklist against 3+ human reviewers on 50–100 ontology nodes/edges (`arXiv 2501.10970`).

---

## 3. Reference Project Layout

```text
auto-ontology/
├── ingestion/
│   ├── chunker.py           # Stable passage IDs + source provenance (docs, SQL, APIs)
│   └── hybrid_index.py      # BM25 + dense + reranker + edge repacking (Layer 1)
├── extraction/
│   ├── schema.py            # Minimal JSON Schema + JSON-LD/Turtle export (Layer 2)
│   ├── extractor.py         # Two-step NL reasoning -> constrained JSON serialization
│   └── consensus.py         # Multi-sample voting + USC + difficulty router (Layer 3)
├── verification/
│   ├── verifier.py          # T1–T5 invariants + CRITIC loop + test anchors (Layer 4)
│   ├── grounding.py         # Atomic claim audit + recall/precision pruning (Layer 5)
│   └── abstention.py        # Semantic entropy / vote-split -> Human Review Queue (Layer 6)
├── evals/
│   └── eval_checklist.py    # 10-question equal-weighted checklist judge (Layer 7)
└── pipeline.py              # End-to-end orchestrator + diff/version exporter
```
