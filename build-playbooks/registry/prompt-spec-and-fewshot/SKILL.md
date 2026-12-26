---
name: prompt-spec-and-fewshot
description: Reduce prompt brittleness by retrieving semantically similar few-shot examples, testing example ordering, and measuring performance spread across meaning-preserving prompt formats. Use when designing few-shot prompts, selecting in-context examples, stabilizing prompt sensitivity, or comparing prompt templates fairly.
pitch: Retrieve semantically similar in-context examples, probe few-shot ordering sensitivity, and report performance spread across equivalent prompt formats instead of trusting one lucky template.
triggers: few-shot prompting, in-context examples, prompt formatting, prompt sensitivity, example selection, example ordering, kate retrieval, prompt template, prompt variance, spurious prompt features
papers:
  - 2104.08786 | Fantastically Ordered Prompts and Where to Find Them: Overcoming Few-Shot Prompt Order Sensitivity
  - 2101.06804 | What Makes Good In-Context Examples for GPT-3?
  - 2310.11324 | Quantifying Language Models' Sensitivity to Spurious Features in Prompt Design or: How I learned to start worrying about prompt formatting
---

# Prompt specification and few-shot design: eliminate template and order noise

Research-backed method for selecting effective in-context examples and controlling for prompt-order and formatting sensitivity before shipping or benchmarking prompts.

## Rules
1. **Retrieve semantically similar in-context examples per input instead of picking examples at random.** Nearest-neighbor example selection (KATE) consistently outperforms random selection even with as few as five in-context examples.
2. **Treat few-shot example order as a critical hyperparameter, not an afterthought.** For the exact same examples, changing the permutation order alone can swing accuracy between near-chance and state-of-the-art performance.
3. **Use entropy-based probing to find strong example orderings without labeled validation data.** Generating a small probing set and picking permutations with high output entropy reliably surfaces strong prompt orderings across templates.
4. **Never trust a single prompt formatting template when evaluating or deploying models.** Subtle meaning-preserving prompt formatting tweaks can shift accuracy by up to 76 points on open-source models and introduce spurious biases.
5. **Report a performance spread across multiple equivalent prompt formats rather than a single point score.** Evaluating across a sample of plausible meaning-preserving formats prevents false conclusions caused by one lucky or unlucky template.

## Steps
### 1. Build a curated example bank and retrieve per query
Store clean, verified input-output examples and retrieve the nearest semantically similar examples (for example 5 or more) for each incoming query instead of hardcoding random examples (rule 1).

### 2. Test example order sensitivity
If you use fixed few-shot examples, test multiple orderings or run entropy-based probing over candidate permutations to avoid a bad ordering (rule 2, rule 3).

### 3. Define 3 to 5 meaning-preserving format variants
Create equivalent prompt templates varying benign formatting details (separators, casing, label style, whitespace) without changing task semantics (rule 4).

### 4. Measure accuracy spread across formats
Evaluate your prompt on a validation set across all format variants and report the min, median, and max spread rather than one single score (rule 4, rule 5).

### 5. Lock in the most stable template and example selector
Pick the template and dynamic example selection setup with high median accuracy and narrow spread before moving to production.

## Limits
This skill covers prompt formatting stability and few-shot example selection/ordering. For enforcing JSON schemas at decode time, use `structured-decoding-schemas`; for building an AI judge to score prompt outputs, use `llm-judge-evals`.
