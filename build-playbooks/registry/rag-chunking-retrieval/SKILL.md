---
name: rag-chunking-retrieval
description: Design reliable RAG pipelines using hybrid BM25 plus dense retrieval, reranking, query classification, context repacking, and edge placement to avoid lost-in-the-middle degradation. Use when building retrieval-augmented generation, fixing missed or ignored retrieved chunks, choosing rerankers, or ordering long-context documents.
pitch: Combine hybrid BM25 plus dense retrieval with reranking, query routing, and edge-positioned repacking so models attend to top passages instead of burying them in the middle.
triggers: rag pipeline, retrieval-augmented generation, chunking, hybrid retrieval, reranking, lost in the middle, context ordering, bm25 dense search, document repacking, query classification, passage retrieval
papers:
  - 2307.03172 | Lost in the Middle: How Language Models Use Long Contexts
  - 2407.01219 | Searching for Best Practices in Retrieval-Augmented Generation
  - 2005.11401 | Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks
---

# RAG chunking and retrieval: get the right passages where the model reads them

Research-backed method for building high-precision, low-latency retrieval-augmented generation pipelines that keep knowledge fresh and place evidence where models attend.

## Rules
1. **Store volatile or domain-specific knowledge in an updatable non-parametric retrieval index.** Coupling a parametric generator with a non-parametric index produces more specific, factual outputs and lets you update knowledge at test time without retraining.
2. **Place the highest-relevance passages at the beginning or end of the context, never buried in the middle.** Model accuracy follows a U-shaped curve across context positions and degrades rapidly when key information sits in the middle, even in long-context models.
3. **Use hybrid search combining sparse (BM25) and dense embeddings for the best accuracy-to-latency tradeoff.** Hybrid search achieves strong retrieval performance at low latency compared to expensive query-expansion methods.
4. **Add a reranker after initial retrieval to filter top candidates before generation.** Reranking retrieved candidates significantly improves accuracy across diverse query types.
5. **Gate retrieval with a query classification module and compress or repack retrieved chunks.** Query classification cuts unnecessary retrieval latency, while reverse repacking and summarization keep the final prompt compact and focused.

## Steps
### 1. Index domain knowledge for test-time updates
Chunk your knowledge base into clean, self-contained passages inside an updatable hybrid (BM25 plus dense vector) index so facts can be updated without touching model weights (rule 1, rule 3).

### 2. Add a query classifier before retrieval
Classify incoming queries to decide whether external retrieval is needed and route accordingly, saving latency on queries that do not need lookup (rule 5).

### 3. Run hybrid retrieval followed by reranking
Retrieve a broad candidate set using BM25 plus dense embeddings (rule 3), then score and narrow to the top passages with a dedicated reranker (rule 4).

### 4. Repack and compress passages to avoid lost-in-the-middle
Order the top-ranked passages at the start or end of the context (for example reverse repacking so the best passage sits right next to the question, rule 2, rule 5), and summarize noisy chunks if context grows long.

### 5. Measure retrieval recall separately from generator quality
Audit whether the right passage reached top-k after reranking before tuning the generation prompt.

## Limits
This skill covers retrieval, reranking, and context placement in RAG. For auditing whether final generated claims are faithful to the retrieved passages, pair it with `hallucination-and-citation-grounding`.
