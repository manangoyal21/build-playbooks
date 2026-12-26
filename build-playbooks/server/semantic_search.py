"""Hybrid local semantic + lexical search for paper-skills.

Python 3.9 standard library only, zero network calls, zero hardcoded skill IDs.
Combines three local signals (plus an optional dense-embedding hook):
  1. Field-weighted BM25 over name, triggers, pitch, description, rules, steps, and paper titles
     (with small-corpus IDF smoothing and UK/US + morphological normalization).
  2. Concept-space semantic cosine similarity: maps both skills and queries into a shared
     weighted concept vector space so paraphrases and synonyms match even with zero word overlap.
  3. Character n-gram (3/4-gram) TF-IDF cosine similarity over skill names and triggers to catch
     typos, compound words, and unseen inflections.
  4. Everyday-question matching: compares the query with the plain-language `asks` each skill lists,
     so "my bot makes stuff up" finds the right skill without any technical word.
  5. Optional dense vector cosine similarity when an external local `embed_fn` is provided.
"""
from collections import Counter
import math
import os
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

# Method words that also have an everyday meaning ("court judge", "database schema"). On their own they
# match a skill only when the query is also about an AI system.
AMBIGUOUS_WORDS = (
    "memory context window retrieval reflection lesson lessons feedback history management procedural working "
    "store session sessions remember judge judgment grade grader score scores scoring compare comparison test tests "
    "testing set human bias agreement evaluate evaluation criteria guide scale rating question questions yes no binary "
    "variance prompt prompts format formatting template example examples selection order ordering features "
    "injection data policy capability security control flow delimiter output outputs input tool tools use "
    "api call calls routing catalog schema json parse parsing validation grammar structured structure generation "
    "state machine finite restriction restrictions error errors fact facts checking check citation citations "
    "source sources claim claims verify verification precision recall attribution support unsupported "
    "vote voting majority best consensus sampling sample path paths verifier inference compute "
    "code execution interpreter program math accuracy loop critic runtime driven aided deterministic "
    "step steps multi planning coordination task tasks role roles failure trace traces architecture solve react "
    "document documents passage pipeline query classification middle lost search rail rails safety safeguard "
    "action gate guard classifier confidence threshold estimation unsure refuse answer answers know say "
    "not note notes time times few small old last next each two three summarize calculate history "
    "database trial trials turn repeated reliability benchmark end pal cove camel outlines"
)

# The query is about an AI system
AI_CONTEXT = re.compile(
    r"\b(ai|a\.i\.|llms?|gpt\S*|chatgpt|claude|gemini|llama|mistral|grok|copilot|openai|anthropic|chat ?bots?|bots?|"
    r"agents?|agentic|assistants?|rag|language models?|fine-?tun\w*|embeddings?|tokens?|hallucinat\w*|"
    r"answers|replies|outputs?|system prompts?|prompt(?:s|ed|ing)?(?! (?:for|the user|users?) )|(?:the|a|my|our|this|any|each|which|two|new|same) models?|"
    r"models?(?='s| (?:to|is|says?|gives?|returns?|gets?|keeps?|makes?|answers?|outputs?|replies|picks?|ignores?|sometimes|calls?)))\b", re.I)

# Everyday synonyms, applied only when comparing a query with a skill's `asks`
EVERYDAY = {w: group for group, words in {
    "@ai": "ai bot bots chatbot chatbots assistant llm llms gpt chatgpt claude gemini model models agent agents copilot it",
    "@fake": "invent invents invented fabricate fabricates fabricated fake false lie lies lying untrue bogus imaginary hallucinate "
             "hallucinates hallucinating hallucination hallucinations nonexistent",
    "@wrong": "wrong bad incorrect incorrectly mistake mistakes error errors broken breaks break breaking fails fail failed "
              "failing invalid crash crashes messed messy worse",
    "@reply": "answer answers answered reply replies response responses output outputs result results",
    "@source": "source sources citation citations cite cites cited reference references link links",
    "@doc": "doc docs document documents pdf pdfs file files page pages article articles wiki manual manuals",
    "@user": "user users customer customers client clients people person visitor visitors",
    "@differ": "different differently differs changes change changed vary varies inconsistent random randomly",
    "@again": "again repeat repeats repeating repeatedly loop loops looping circles stuck",
    "@check": "check checks checking verify verifies verified confirm validate",
    "@grade": "grade grades grading grader score scores scoring rate rates rating judge judges judging evaluate evals eval",
    "@sure": "sure certain confident confidence unsure uncertain certainty",
    "@guess": "guess guesses guessing guessed",
    "@remember": "remember remembers forget forgets forgot forgotten forgetting memory memorize recall",
    "@block": "block blocks blocking stop stops stopping prevent prevents avoid forbid never",
    "@trick": "trick tricks tricked fool fooled hijack hijacks hacked hack hackers attacker attackers jailbreak jailbreaking "
              "jailbreaks manipulate malicious sneaky hidden hid",
    "@math": "math maths arithmetic calculation calculations calculate calculates numbers totals total sum sums percentages "
             "percentage count",
    "@tool": "tool tools function functions api apis endpoint endpoints",
    "@many": "many several multiple hundreds thousands lots",
    "@split": "split splits chunk chunks cut pieces piece divide",
    "@find": "find finds search searches searching lookup retrieve retrieves",
    "@skip": "skip skips skipped misses miss missing missed ignores ignore ignored",
    "@chat": "chat chats conversation conversations session sessions messages message",
    "@sample": "example examples sample samples",
}.items() for w in words.split()}

ASK_STOP = set("a an the is are am was were be been to of my our your his her i me we you he she they them this that these those "
               "and or but so in on at for with from as do does did doesn don didn how what why can could should would will "
               "just really very please help need want get gets got have has had im ive its lol now then when if there "
               "here some any about into out up t s re ve ll".split())
ASK_MIN_SIM = 0.6          # everyday-question similarity needed for a match
ASK_ROW_MIN = 0.25         # how close the single closest question must be when the task does not mention AI
ASK_MARGIN = 0.0           # the closest question must beat the closest unrelated request by this much
NOTHING = "~unrelated"     # stands in for the unrelated requests among the skill ids
ASK_WEIGHT = 10.0
BAG_WEIGHT = 1.2
BAG_PAIR = 0.6             # weight of a word pair against a single word
BAG_NEW = 1.5              # weight of a query word that no question uses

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
    "sql injection",
    "dependency injection",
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


AMBIGUOUS = {_stem(w) for w in AMBIGUOUS_WORDS.split()}


def _ask_terms(text):
    """Everyday words and word pairs of one question, with synonyms folded together."""
    low = re.sub(r"\b(mak(?:e|es|ing)|made)\s+((?:\w+\s+){0,3}?)up\b", r"invent \2", text.lower().replace("’", "'"))
    low = re.sub(r"\b(?:do(?:es)? ?n'?o?t|dont|not) (?:know|exist)\b", lambda m: "unknowing" if "know" in m.group(0) else "nonexistent", low)
    out, prev = [], None
    for w in re.findall(r"[a-z0-9]+", low):
        if w in ASK_STOP and w != "it":
            continue
        t = EVERYDAY.get(w) or _stem(w)
        if t != prev:
            out.append(t)
            if prev and prev != "@ai" and t != "@ai":
                out.append(prev + " " + t)
        prev = t
    return Counter(out)


def _load_unrelated():
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "unrelated_requests.txt"), encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip() and not line.startswith("#")]
    except OSError:
        return []


UNRELATED = _load_unrelated()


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

        ask_tf = {sid: [_ask_terms(a) for a in sk.get("asks") or []] for sid, sk in skills.items()}
        if any(ask_tf.values()):
            ask_tf[NOTHING] = [_ask_terms(a) for a in UNRELATED]
        ask_df = Counter(t for rows in ask_tf.values() for tf in rows for t in tf)
        n_asks = sum(len(rows) for rows in ask_tf.values())
        self.ask_idf = {t: math.log(1 + n_asks / (1.0 + d)) for t, d in ask_df.items()}
        self.ask_idf_new = math.log(1 + max(n_asks, 1) / 2.0)
        # words that also turn up in unrelated requests say little on their own
        self.common_words = AMBIGUOUS | {t for u in UNRELATED for t in tokens(u)}
        self.ask_postings = {}
        # all of a skill's questions together: which everyday words are typical of this skill
        self.ask_bags = {sid: sum(rows, Counter()) for sid, rows in ask_tf.items() if rows}
        bag_df = Counter(t for bag in self.ask_bags.values() for t in bag)
        n_bags = len(self.ask_bags)
        self.bag_idf = {t: math.log(1 + (n_bags - d + 0.5) / (d + 0.5)) for t, d in bag_df.items()}
        for sid, rows in ask_tf.items():
            for tf in rows:
                vec = self._ask_vec(tf)
                for t in vec:
                    self.ask_postings.setdefault(t, []).append((sid, vec))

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

    def _ask_vec(self, tf):
        # a word pair is a bonus on top of its two words, so it weighs less; so does the word "bot" or "AI"
        return _normalize_sparse({t: self.ask_idf.get(t, self.ask_idf_new) * (0.5 if " " in t or t == "@ai" else 1.0)
                                  for t in tf})

    def _ask_similarity(self, query):
        """{skill id: (score, closest)}. `closest` is the best single question, 0 to about 1.3. `score` adds how much
        of the query the skill's questions cover together."""
        terms = _ask_terms(query)
        q = self._ask_vec(terms)
        rows = {}
        for t in q:
            if t == "@ai":
                continue
            for sid, vec in self.ask_postings.get(t, ()):
                rows.setdefault(sid, {})[id(vec)] = vec
        out = {}
        for sid, vecs in rows.items():
            sims = sorted((_dot_sparse(q, v) for v in vecs.values()), reverse=True)
            row = sims[0] + 0.15 * sum(sims[1:3])
            out[sid] = (row, row)
        weights = {t: self.bag_idf.get(t, BAG_NEW) * (BAG_PAIR if " " in t else 1.0) for t in terms if t != "@ai"}
        total = sum(w for t, w in weights.items() if " " not in t or t in self.bag_idf) or 1.0
        for sid, bag in self.ask_bags.items():
            cover = sum(w * bag[t] / (bag[t] + 0.6) for t, w in weights.items() if t in bag) / total
            if cover:
                score, row = out.get(sid, (0.0, 0.0))
                out[sid] = (score + BAG_WEIGHT * cover, row)
        return out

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

        phrase_hit = any(p in low for p in PHRASE_CONCEPTS)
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

        about_ai = bool(AI_CONTEXT.search(low))
        ask_sims = self._ask_similarity(query)
        row_needed = ask_sims.pop(NOTHING, (0.0, 0.0))[1] + ASK_MARGIN
        if not about_ai:
            row_needed = max(row_needed, ASK_ROW_MIN)

        # Candidate selection via inverted postings (full scan only when dense embedder is active)
        if q_dense is not None:
            candidates = self.doc_tf.keys()
        else:
            candidates = set(ask_sims)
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
            bm25, why, core_hits, clear_hits = 0.0, [], 0, 0
            for t, orig in q_words.items():
                f = tf.get(t, 0)
                if not f:
                    continue
                if t in self.cores[sid]:
                    core_hits += 1
                if t not in self.common_words and (t in self.cores[sid] or t in TERM_CONCEPTS):
                    clear_hits += 1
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
            ask_sim, ask_row = ask_sims.get(sid, (0.0, 0.0))
            ask_hit = ask_sim >= ASK_MIN_SIM and ask_row >= row_needed
            if not (core_hit or sem_hit or ng_hit or dense_hit or ask_hit):
                continue
            if not (about_ai or clear_hits or ask_hit or dense_hit or phrase_hit):
                continue

            score = (
                bm25
                + 0.6 * core_hits
                + (6.0 * c_sim if sem_hit else 0.0)
                + (3.5 * fuzzy_score if ng_hit else 0.0)
                + (6.0 * d_sim if dense_hit else 0.0)
                + (ASK_WEIGHT * ask_sim if ask_hit else 0.0)
            )
            if score <= 0:
                continue

            if ask_hit:
                why.append("~everyday-question")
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
