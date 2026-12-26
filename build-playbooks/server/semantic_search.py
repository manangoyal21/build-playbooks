"""Hybrid local semantic + lexical search for paper-skills.

Python 3.9 standard library only, zero network calls, zero hardcoded skill IDs.
Combines three local signals (plus an optional dense-embedding hook):
  1. Field-weighted BM25 over name, triggers, pitch, description, rules, steps, and paper titles
     (with small-corpus IDF smoothing and UK/US + morphological normalization).
  2. Concept-space semantic cosine similarity: maps both skills and queries into a shared
     weighted concept vector space so paraphrases and synonyms match even with zero word overlap.
  3. Character n-gram (3/4-gram) TF-IDF cosine similarity over skill names and triggers to catch
     typos, compound words, and unseen inflections.
  4. Optional dense vector cosine similarity when an external local `embed_fn` is provided.
"""
from collections import Counter
import math
import re

MIN_CORPUS_N = 5       # smooth IDF on tiny registries so shared domain terms keep weight
MIN_SCORE = 1.5        # hybrid score floor to return a hit
REL_SCORE = 0.32       # secondary hits must reach at least this share of top score
WORD_NGRAM_MIN = 0.58  # minimum per-word char 3/4-gram cosine for typo matching (scale-invariant)
CONCEPT_MIN_SIM = 0.20 # minimum concept cosine to count as a semantic match

STOP = set(
    "a an and are as at be by can do for from has have how i in is it its me my of on or our that "
    "the this to up was we what when where which who why will with you your set get make want need "
    "help please using use some any add write build create fix run show keep give take try see turn "
    "into about should could would between over across through without out off under more less "
    "very much many most also just only still than then when where while their them they there "
    "these those here been being does did done own way thing things".split()
)

# Umbrella nouns that boost ranking when paired with a method word, but never trigger a skill alone
BROAD = {
    "agent", "ai", "model", "llm", "bot", "chatbot", "system", "assistant",
    "pipeline", "workflow", "python", "error", "bug", "import", "variable", "function",
    "query", "plan", "mode", "mod", "valid",
}

# Morphological and UK/US spelling aliases applied after suffix stemming
ALIAS = {
    "evalu": "eval",
    "evaluat": "eval",
    "grad": "grade",
    "judg": "judge",
    "judgement": "judge",
    "judgem": "judge",
    "memor": "memory",
    "memoriz": "memory",
    "memoris": "memory",
    "rememb": "remember",
    "summariz": "summar",
    "summaris": "summar",
    "summari": "summar",
    "rubric": "rubric",
    "checklist": "checklist",
    "hallucinat": "hallucin",
    "inconsist": "consist",
    "disagre": "disagree",
    "agre": "agree",
    "agreem": "agree",
    "annotat": "annotat",
    "preferenc": "prefer",
    "persist": "persist",
    "conversat": "convers",
    "compar": "compar",
    "varianc": "varianc",
    "reliab": "reliab",
    "accurac": "accur",
    "accurat": "accur",
    "automat": "automat",
    "verif": "verif",
    "validat": "valid",
    "reflect": "reflect",
    "retriev": "retriev",
    "episod": "episod",
    "semant": "semant",
    "procedur": "procedur",
    "debia": "bias",
    "unbia": "bias",
    "fair": "bias",
    "prejudic": "bias",
    "favor": "favour",
    "favour": "favour",
    "rank": "rank",
    "scor": "score",
    "rat": "rate",
    "nois": "nois",
    "criteri": "criteri",
    "criterion": "criteri",
    "dimension": "dimens",
    "mistak": "mistak",
    "failur": "fail",
    "forget": "forget",
    "forgett": "forget",
    "forgot": "forget",
    "los": "lose",
    "longterm": "longterm",
    "bench": "benchmark",
    "pairwise": "pairwis",
    "pairwis": "pairwis",
    "posit": "posit",
    "order": "order",
    "swap": "swap",
    "swapp": "swap",
    "verbos": "length",
    "length": "length",
    "short": "length",
    "long": "long",
}

# Domain-agnostic concept groups: every word is stemmed at load time.
# A concept only attaches to a skill if that skill's own text contains terms from the group,
# so new user-added skills automatically participate without any hardcoded skill IDs.
CONCEPT_GROUPS = {
    "eval:judge": (
        "eval judge grade score rate benchmark grader evaluator assess assessment "
        "verdict critique jury panel"
    ),
    "eval:bias": (
        "bias unfair prejudice favour position swap verbosity self-enhancement "
        "perturbation sycophancy debias"
    ),
    "eval:human_alignment": (
        "human annotator rater agreement align alignment calibrate"
    ),
    "eval:pairwise": (
        "pairwise compare comparison versus arena battle winner tie ranking rank"
    ),
    "eval:checklist_binary": (
        "checklist binary boolean atomic checkable decomposition sub-dimension checkeval"
    ),
    "eval:scale_variance": (
        "likert scale rating noisy variance inconsistent disagree disagreement unreliable "
        "fluctuate rubrics rubric criteria criterion"
    ),
    "eval:fact_verify": (
        "factual hallucination grounded correctness"
    ),
    "memory:retention": (
        "memory remember forget forgetting forgot recall retain retention persist persistence "
        "longterm sessions history preference preferences"
    ),
    "memory:context_window": (
        "context window overflow evict summarize summary compaction conversations"
    ),
    "memory:retrieval": (
        "retrieve retrieval recency importance relevance"
    ),
    "memory:reflection_learning": (
        "reflect reflection lesson lessons feedback mistake mistakes episodic semantic "
        "procedural reflexion coala memgpt"
    ),
    "decoding:structured": (
        "json schema grammar constrained decoding fsm outlines xgrammar serialize "
        "serialization malformed syntax format"
    ),
    "verify:program_exec": (
        "interpreter runtime execute execution sandbox deterministic arithmetic "
        "calculation symbolic alphacodium critic pal"
    ),
    "grounding:hallucination_citation": (
        "hallucination hallucinations fabricate fabricated atomic claim claims citation "
        "citations cite attribution entailment nli factscore cove"
    ),
    "eval:agent_trajectory": (
        "trajectory trajectories episode policy taubench swebench agentbench trial "
        "trials consistency"
    ),
    "safety:guardrails": (
        "guardrail guardrails rail rails safeguard taxonomy colang nemo guardagent moderation"
    ),
    "uncertainty:abstention": (
        "uncertainty entropy abstain abstention unanswerable confabulation calibration "
        "calibrated unsure refuse refusal"
    ),
    "inference:consensus_voting": (
        "majority voting vote consensus sampling scaling"
    ),
    "security:prompt_injection": (
        "injection injections spotlighting datamarking struq camel exfiltration untrusted "
        "spoofed delimiter delimiters adversarial"
    ),
    "rag:retrieval_ordering": (
        "rag chunking chunk chunks rerank reranker reranking bm25 repacking passage passages"
    ),
    "tools:api_routing": (
        "toolbench toolsandbox gorilla toolllama canonicalization composable prerequisite catalog"
    ),
    "orchestration:planning": (
        "react orchestration subtask subtasks interleave misalignment mast handoff coordination"
    ),
    "prompting:fewshot_spec": (
        "fewshot permutation permutations probing kate template templates formatting spurious"
    ),
}

# Phrase-level semantic cues (normalized lowercase substrings -> concept boost)
PHRASE_CONCEPTS = {
    "pass fail": ("eval:checklist_binary", 1.8),
    "pass/fail": ("eval:checklist_binary", 1.8),
    "yes/no": ("eval:checklist_binary", 1.8),
    "yes no": ("eval:checklist_binary", 1.6),
    "1 to 5": ("eval:scale_variance", 1.8),
    "1-5": ("eval:scale_variance", 1.8),
    "1 to 10": ("eval:scale_variance", 1.8),
    "1-10": ("eval:scale_variance", 1.8),
    "rating scale": ("eval:scale_variance", 1.6),
    "scoring guide": ("eval:scale_variance", 1.5),
    "position bias": ("eval:bias", 1.8),
    "order bias": ("eval:bias", 1.8),
    "length bias": ("eval:bias", 1.8),
    "self preference": ("eval:bias", 1.8),
    "self-preference": ("eval:bias", 1.8),
    "a/b test": ("eval:pairwise", 1.6),
    "head-to-head": ("eval:pairwise", 1.6),
    "human annotator": ("eval:human_alignment", 1.6),
    "human alignment": ("eval:human_alignment", 1.6),
    "human agreement": ("eval:human_alignment", 1.6),
    "judge validation": ("eval:human_alignment", 1.6),
    "validate the judge": ("eval:human_alignment", 1.6),
    "long term": ("memory:retention", 1.6),
    "long-term": ("memory:retention", 1.6),
    "across sessions": ("memory:retention", 1.8),
    "across chats": ("memory:retention", 1.8),
    "between runs": ("memory:retention", 1.5),
    "losing context": ("memory:context_window", 1.8),
    "lose context": ("memory:context_window", 1.8),
    "context window": ("memory:context_window", 1.8),
    "token limit": ("memory:context_window", 1.6),
    "working memory": ("memory:context_window", 1.6),
    "user preferences": ("memory:retention", 1.6),
    "learned mistakes": ("memory:reflection_learning", 1.6),
    "memory store": ("memory:retention", 1.6),
    "memory stream": ("memory:retrieval", 1.6),
    "json schema": ("decoding:structured", 1.8),
    "json mode": ("decoding:structured", 1.8),
    "constrained decoding": ("decoding:structured", 1.8),
    "structured output": ("decoding:structured", 1.8),
    "structured outputs": ("decoding:structured", 1.8),
    "parse error": ("decoding:structured", 1.6),
    "invalid json": ("decoding:structured", 1.8),
    "finite-state": ("decoding:structured", 1.6),
    "python interpreter": ("verify:program_exec", 1.8),
    "code interpreter": ("verify:program_exec", 1.8),
    "code execution": ("verify:program_exec", 1.8),
    "self-correction": ("verify:program_exec", 1.6),
    "self correction": ("verify:program_exec", 1.6),
    "external tool": ("verify:program_exec", 1.6),
    "test-driven": ("verify:program_exec", 1.6),
    "fact check": ("grounding:hallucination_citation", 1.8),
    "fact-check": ("grounding:hallucination_citation", 1.8),
    "fact checking": ("grounding:hallucination_citation", 1.8),
    "chain of verification": ("grounding:hallucination_citation", 1.8),
    "chain-of-verification": ("grounding:hallucination_citation", 1.8),
    "citation grounding": ("grounding:hallucination_citation", 1.8),
    "source attribution": ("grounding:hallucination_citation", 1.8),
    "atomic facts": ("grounding:hallucination_citation", 1.8),
    "reduce hallucination": ("grounding:hallucination_citation", 1.8),
    "stop hallucinating": ("grounding:hallucination_citation", 1.8),
    "agent trajectory": ("eval:agent_trajectory", 1.8),
    "tool-calling eval": ("eval:agent_trajectory", 1.8),
    "tool-calling benchmark": ("eval:agent_trajectory", 1.8),
    "multi-step agent": ("eval:agent_trajectory", 1.8),
    "multi-turn agent": ("eval:agent_trajectory", 1.8),
    "database state": ("eval:agent_trajectory", 1.8),
    "end state": ("eval:agent_trajectory", 1.6),
    "end-state": ("eval:agent_trajectory", 1.6),
    "pass^k": ("eval:agent_trajectory", 1.8),
    "repeated trials": ("eval:agent_trajectory", 1.6),
    "programmable rail": ("safety:guardrails", 1.8),
    "safety classifier": ("safety:guardrails", 1.8),
    "input-output safeguard": ("safety:guardrails", 1.8),
    "policy enforcement": ("safety:guardrails", 1.6),
    "llama guard": ("safety:guardrails", 1.8),
    "nemo guardrails": ("safety:guardrails", 1.8),
    "semantic entropy": ("uncertainty:abstention", 1.8),
    "say i do not know": ("uncertainty:abstention", 1.8),
    "i don't know": ("uncertainty:abstention", 1.8),
    "confidence threshold": ("uncertainty:abstention", 1.8),
    "confidence calibration": ("uncertainty:abstention", 1.8),
    "selective prediction": ("uncertainty:abstention", 1.8),
    "p(true)": ("uncertainty:abstention", 1.8),
    "majority vote": ("inference:consensus_voting", 1.8),
    "majority voting": ("inference:consensus_voting", 1.8),
    "best-of-n": ("inference:consensus_voting", 1.8),
    "best of n": ("inference:consensus_voting", 1.8),
    "test-time compute": ("inference:consensus_voting", 1.8),
    "self-consistency": ("inference:consensus_voting", 1.8),
    "self consistency": ("inference:consensus_voting", 1.8),
    "diverse reasoning": ("inference:consensus_voting", 1.6),
    "prompt injection": ("security:prompt_injection", 2.0),
    "indirect prompt injection": ("security:prompt_injection", 2.0),
    "untrusted data": ("security:prompt_injection", 1.8),
    "data exfiltration": ("security:prompt_injection", 1.8),
    "control flow": ("security:prompt_injection", 1.6),
    "capability policy": ("security:prompt_injection", 1.8),
    "sanitize tool": ("security:prompt_injection", 1.8),
    "lost in the middle": ("rag:retrieval_ordering", 2.0),
    "hybrid retrieval": ("rag:retrieval_ordering", 1.8),
    "hybrid search": ("rag:retrieval_ordering", 1.8),
    "retrieval-augmented": ("rag:retrieval_ordering", 1.8),
    "context ordering": ("rag:retrieval_ordering", 1.8),
    "document repacking": ("rag:retrieval_ordering", 1.8),
    "query classification": ("rag:retrieval_ordering", 1.6),
    "function calling": ("tools:api_routing", 1.8),
    "tool routing": ("tools:api_routing", 1.8),
    "tool retrieval": ("tools:api_routing", 1.8),
    "tool catalog": ("tools:api_routing", 1.8),
    "api hallucination": ("tools:api_routing", 1.8),
    "api calls": ("tools:api_routing", 1.6),
    "state dependency": ("tools:api_routing", 1.8),
    "missing arguments": ("tools:api_routing", 1.6),
    "plan and solve": ("orchestration:planning", 1.8),
    "plan-and-solve": ("orchestration:planning", 1.8),
    "multi-agent": ("orchestration:planning", 1.8),
    "multi agent": ("orchestration:planning", 1.8),
    "reasoning trace": ("orchestration:planning", 1.6),
    "task decomposition": ("orchestration:planning", 1.6),
    "agent orchestration": ("orchestration:planning", 1.8),
    "react loop": ("orchestration:planning", 1.8),
    "few-shot": ("prompting:fewshot_spec", 1.8),
    "few shot": ("prompting:fewshot_spec", 1.8),
    "in-context example": ("prompting:fewshot_spec", 1.8),
    "example ordering": ("prompting:fewshot_spec", 1.8),
    "order sensitivity": ("prompting:fewshot_spec", 1.8),
    "prompt formatting": ("prompting:fewshot_spec", 1.8),
    "prompt sensitivity": ("prompting:fewshot_spec", 1.8),
    "prompt template": ("prompting:fewshot_spec", 1.6),
}

# Non-AI systems-programming contexts where "memory" means RAM, not agent memory
NEGATIVE_PHRASES = (
    "memory leak",
    "out of memory",
    "ram usage",
    "heap allocation",
    "segfault",
    "valgrind",
)


def _stem(w):
    w = w.lower()
    if w in ALIAS:
        return ALIAS[w]
    for suf, rep in (
        ("ies", "y"), ("ations", ""), ("ation", ""), ("ating", ""), ("ates", ""), ("ate", ""),
        ("ments", ""), ("ment", ""), ("ings", ""), ("ing", ""), ("ers", ""), ("er", ""),
        ("ed", ""), ("es", ""), ("s", ""), ("e", ""),
    ):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            w = w[: -len(suf)] + rep
            break
    return ALIAS.get(w, w)


def tokens(text):
    return [_stem(w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 1]


def _build_term_to_concepts():
    mapping = {}
    for cid, words in CONCEPT_GROUPS.items():
        for w in re.findall(r"[a-z0-9]+", words.lower()):
            if w in STOP or len(w) <= 1:
                continue
            st = _stem(w)
            mapping.setdefault(st, set()).add(cid)
    return mapping


TERM_CONCEPTS = _build_term_to_concepts()


def _word_ngrams(word):
    padded = f"^{word}$"
    counts = Counter()
    for n in (3, 4):
        for i in range(len(padded) - n + 1):
            counts[padded[i: i + n]] += 1.0
    return _normalize_sparse(counts)


def _normalize_sparse(vec):
    if not vec:
        return {}
    norm = math.sqrt(sum(v * v for v in vec.values()))
    return {k: v / norm for k, v in vec.items()} if norm else {}


def _normalize_dense(vec):
    if not vec:
        return None
    norm = math.sqrt(sum(x * x for x in vec))
    return [x / norm for x in vec] if norm else None


def _dot_sparse(vec_a, vec_b):
    if not vec_a or not vec_b:
        return 0.0
    if len(vec_a) > len(vec_b):
        vec_a, vec_b = vec_b, vec_a
    return sum(v * vec_b[k] for k, v in vec_a.items() if k in vec_b)


def _dot_dense(a, b):
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))


class HybridIndex:
    """Hybrid lexical (BM25) + semantic concept vector + char n-gram (+ optional dense) index.

    Precomputes term-frequency maps, L2-normalized vectors, and inverted postings at build time
    so query execution only touches candidate skills with fast sparse dot products.
    """

    def __init__(self, skills, embed_fn=None):
        self.skills = skills
        self.embed_fn = embed_fn
        self.doc_tf = {}
        self.doc_len = {}
        self.cores = {}
        self.concept_vecs = {}
        self.core_word_vecs = {}
        self.dense_vecs = {}
        self.term_postings = {}
        self.concept_postings = {}
        self.ngram_postings = {}

        raw_concepts = {}
        for sid, sk in skills.items():
            name_text = sk["name"].replace("-", " ")
            trig_text = " ".join(sk.get("triggers") or [])
            pitch_text = sk.get("pitch") or ""
            desc_text = sk.get("description") or ""
            rules_text = " ".join((sk.get("rules") or {}).values())
            steps_text = " ".join(sk.get("steps") or [])
            papers_text = " ".join(p.get("title", "") for p in (sk.get("papers") or []))

            core_text = " ".join([name_text] * 2 + [trig_text] * 2)
            full_text = " ".join([
                name_text, name_text,
                trig_text, trig_text,
                pitch_text, desc_text,
                rules_text, steps_text, papers_text,
            ])

            doc_tokens = tokens(full_text)
            tf = Counter(doc_tokens)
            self.doc_tf[sid] = tf
            self.doc_len[sid] = len(doc_tokens)
            for t in tf:
                self.term_postings.setdefault(t, set()).add(sid)
            self.cores[sid] = {t for t in tokens(core_text) if t not in BROAD}
            raw_concepts[sid] = self._extract_concepts(
                weighted_texts=[
                    (name_text, 2.5),
                    (trig_text, 2.0),
                    (pitch_text, 1.5),
                    (desc_text, 1.2),
                    (rules_text, 0.8),
                    (steps_text, 0.6),
                    (papers_text, 0.6),
                ]
            )
            core_raw_words = {
                w for w in re.findall(r"[a-z0-9]+", f"{name_text} {trig_text}".lower())
                if len(w) >= 5 and w not in STOP and _stem(w) not in BROAD
            }
            word_vecs = {}
            for cw in core_raw_words:
                wv = _word_ngrams(cw)
                word_vecs[cw] = wv
                for g in wv:
                    self.ngram_postings.setdefault(g, set()).add(sid)
            self.core_word_vecs[sid] = word_vecs

            if embed_fn is not None:
                emb_text = f"{name_text}. {pitch_text} {desc_text} {trig_text}".strip()
                self.dense_vecs[sid] = _normalize_dense(embed_fn(emb_text))

        n = len(self.doc_tf) or 1
        n_eff = max(n, MIN_CORPUS_N)
        self.avgdl = (sum(self.doc_len.values()) / n) or 1.0

        self.idf = {
            t: math.log(1 + (n_eff - len(sids) + 0.5) / (len(sids) + 0.5))
            for t, sids in self.term_postings.items()
        }

        cdf = Counter()
        for cvec in raw_concepts.values():
            for c in cvec:
                cdf[c] += 1
        self.concept_idf = {
            c: math.log(1 + (n_eff - cnt + 0.5) / (cnt + 0.5)) for c, cnt in cdf.items()
        }
        for sid, cvec in raw_concepts.items():
            weighted = {
                c: (1.0 + math.log(w)) * self.concept_idf.get(c, 1.0)
                for c, w in cvec.items() if w > 0
            }
            normed = _normalize_sparse(weighted)
            self.concept_vecs[sid] = normed
            for c in normed:
                self.concept_postings.setdefault(c, set()).add(sid)

    @staticmethod
    def _extract_concepts(weighted_texts):
        vec = Counter()
        for text, weight in weighted_texts:
            if not text:
                continue
            low = text.lower()
            for phrase, (cid, boost) in PHRASE_CONCEPTS.items():
                if phrase in low:
                    vec[cid] += weight * boost
            for t in tokens(low):
                if t in BROAD:
                    continue
                for cid in TERM_CONCEPTS.get(t, ()):
                    vec[cid] += weight
        return vec

    def search(self, query, k1=1.2, b=0.4):
        low = query.lower()
        if any(neg in low for neg in NEGATIVE_PHRASES):
            return []

        raw_words = [w for w in re.findall(r"[a-z0-9]+", low) if w not in STOP and len(w) > 1]
        q_words = {}
        for w in raw_words:
            q_words.setdefault(_stem(w), w)

        q_raw_concepts = self._extract_concepts([(low, 1.0)])
        q_concept_vec = _normalize_sparse({
            c: (1.0 + math.log(w)) * self.concept_idf.get(c, 1.0)
            for c, w in q_raw_concepts.items() if w > 0 and c in self.concept_idf
        })

        q_word_ngrams = [
            (w, _word_ngrams(w))
            for w in raw_words
            if len(w) >= 5 and _stem(w) not in BROAD and _stem(w) not in self.term_postings
        ]

        q_dense = _normalize_dense(self.embed_fn(query)) if self.embed_fn is not None else None

        # Candidate selection via inverted postings (full scan only when dense embedder is active)
        if q_dense is not None:
            candidates = self.doc_tf.keys()
        else:
            candidates = set()
            for t in q_words:
                candidates.update(self.term_postings.get(t, ()))
            for c in q_concept_vec:
                candidates.update(self.concept_postings.get(c, ()))
            for _, wv in q_word_ngrams:
                for g in wv:
                    candidates.update(self.ngram_postings.get(g, ()))

        out = []
        for sid in candidates:
            tf = self.doc_tf[sid]
            dl = self.doc_len[sid]
            denom_base = k1 * (1 - b + b * dl / self.avgdl)

            # 1. Lexical BM25 over precomputed term frequencies
            bm25, why, core_hits = 0.0, [], 0
            for t, orig in q_words.items():
                f = tf.get(t, 0)
                if not f:
                    continue
                if t in self.cores[sid]:
                    core_hits += 1
                w_mult = 0.35 if t in BROAD else 1.0
                bm25 += w_mult * self.idf[t] * f * (k1 + 1) / (f + denom_base)
                why.append(orig)
            core_hit = core_hits > 0

            # 2. Semantic concept cosine (unit-normalized sparse dot product)
            s_cvec = self.concept_vecs[sid]
            c_sim = _dot_sparse(q_concept_vec, s_cvec)
            shared_concepts = sorted(
                ((q_concept_vec[cid] * s_cvec[cid], cid) for cid in set(q_concept_vec) & set(s_cvec)),
                reverse=True,
            )

            # 3. Scale-invariant word-level char n-gram typo match against core words
            fuzzy_score = 0.0
            fuzzy_words = []
            s_wvecs = self.core_word_vecs[sid]
            for qw, qwv in q_word_ngrams:
                best = 0.0
                for cw, cwv in s_wvecs.items():
                    sim = _dot_sparse(qwv, cwv)
                    if sim > best:
                        best = sim
                if best >= WORD_NGRAM_MIN:
                    fuzzy_score += best
                    fuzzy_words.append(qw)

            # 4. Optional dense cosine (unit-normalized dense dot product)
            d_sim = _dot_dense(q_dense, self.dense_vecs.get(sid)) if q_dense is not None else 0.0

            # Specificity gate
            sem_hit = c_sim >= CONCEPT_MIN_SIM and bool(shared_concepts)
            ng_hit = fuzzy_score > 0.0
            dense_hit = d_sim >= 0.45
            if not (core_hit or sem_hit or ng_hit or dense_hit):
                continue

            score = (
                bm25
                + 0.6 * core_hits
                + (6.0 * c_sim if sem_hit else 0.0)
                + (3.5 * fuzzy_score if ng_hit else 0.0)
                + (6.0 * d_sim if dense_hit else 0.0)
            )
            if score <= 0:
                continue

            for _, cid in shared_concepts[:2]:
                label = "~" + cid.split(":", 1)[-1].replace("_", "-")
                if label not in why:
                    why.append(label)
            if ng_hit and "~fuzzy" not in why:
                why.append("~fuzzy")

            out.append((score, sid, why))

        out.sort(key=lambda x: (-x[0], x[1]))
        if not out:
            return []
        top = out[0][0]
        return [x for x in out if x[0] >= MIN_SCORE and x[0] >= REL_SCORE * top]
