---
name: prompt-spec-and-fewshot
description: Reduce prompt brittleness by retrieving semantically similar few-shot examples, testing example ordering, and measuring performance spread across meaning-preserving prompt formats. Use when designing few-shot prompts, selecting in-context examples, stabilizing prompt sensitivity, or comparing prompt templates fairly.
pitch: Retrieve semantically similar in-context examples, probe few-shot ordering sensitivity, and report performance spread across equivalent prompt formats instead of trusting one lucky template.
triggers: few-shot prompting, in-context examples, prompt formatting, prompt sensitivity, example selection, example ordering, kate retrieval, prompt template, prompt variance, spurious prompt features
asks:
  - how do I write a better prompt
  - small wording change gives completely different results
  - which examples should I put in my prompt
  - how many examples should the prompt have
  - changing the order of examples changes the output
  - prompt breaks when I move a line or add a space
  - prompt works on one model but not another
  - choose the best examples from my old data for the prompt
  - teach the model my style by showing samples
  - my prompt is fragile
  - compare two prompt templates fairly
  - model copies my examples too closely
  - does formatting of the prompt matter
  - My sales writer sounds formal despite the casual samples I give it
  - The tutor overlooks the rule when I put examples above it
  - Show my helper filled examples for the form it is reading
  - The hiring bot favors whichever type of resume I show first
  - How can I show the shop bot when to suggest a substitute
  - Our email instructions work on complaints but not on praise
  - The code helper follows the sample framework instead of the requested one
  - The news writer drops context when I replace headings with bullets
  - Need the intake bot to handle an empty line in instructions
  - Travel answers get worse when my sample trips are all expensive
  - The bot ignores the requested tone when examples all sound alike
  - Our tutor needs examples for beginners and advanced students separately
  - Can one set of instructions survive translation into simpler words
  - My invoice reader handles examples from one vendor but not others
  - The assistant treats an example name as part of the task
  - Why does numbering my rules change which ones get followed
  - The store bot learns size advice from the wrong kind of clothing
  - My summary prompt treats capitalized headings like higher priority rules
  - Show good ticket labels for complaints about both payment and delivery
  - The writing assistant picks up typos from the samples I chose
  - Example refund emails make all my shop replies sound like apologies
  - Give the feedback bot useful models for short and long reviews
  - Our translation prompt only works with the headings used in demos
  - Can the tutor learn how much detail to give from worked examples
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
