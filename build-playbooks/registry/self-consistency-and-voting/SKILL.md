---
name: self-consistency-and-voting
description: Improve LLM reliability by sampling diverse reasoning paths, aggregating answers via majority voting or universal self-consistency, and allocating test-time compute by prompt difficulty. Use when replacing greedy decoding with multi-sample voting, picking best-of-N outputs, or scaling test-time compute efficiently.
pitch: Replace greedy single-path decoding with diverse multi-sample voting, universal consensus for free-form outputs, and difficulty-aware test-time compute allocation.
triggers: self-consistency, majority voting, best-of-n, test-time compute, consensus sampling, universal self-consistency, diverse reasoning paths, verifier search, inference scaling, sample aggregation
asks:
  - answers change every time I ask
  - ask the model several times and pick the most common answer
  - get one reliable answer from many tries
  - run it many times and choose the best one
  - spend more compute only on hard questions
  - model gets it right only some of the time, how to improve accuracy
  - combine several AI answers into one
  - is it worth calling the model more than once
  - let several answers vote
  - pick the best of ten drafts automatically
  - same input gives different output each run
  - The same essay gets labeled as praise or criticism on retries
  - The ad writer needs a good headline even when early ideas are weak
  - Our support bot lands on different ticket categories from identical notes
  - I want stronger puzzle answers without slowing down easy clues
  - The tutor sometimes finds the key idea and sometimes follows distractions
  - Can tricky customer complaints get more thought than simple greetings
  - The shortlist of similar products changes wildly even with identical needs
  - One take on a messy email often misses the real request
  - My story app needs a strong ending even when the opening is vague
  - The writing helper offers incompatible themes for the same story notes
  - I need consistent labels for slang in customer feedback
  - The news bot picks different lead stories from an unchanged feed
  - The recipe app can be slower for tricky ingredient swaps
  - Our assistant keeps flip flopping between two meanings of the same review
  - The translator sometimes nails the joke and sometimes misses it
  - Can unusual survey comments get a second look without slowing everything
  - I want one dependable topic for a note with several themes
  - Our store bot tends to miss the main tradeoff in tricky product comparisons
  - Can we improve tough interview question suggestions without paying more on simple ones
  - The bot latches onto a different detail whenever it titles this story
  - Reusing the same case notes changes the suggested department too often
  - Help my recipe writer settle on a practical idea from odd leftovers
  - How much extra waiting is worth it for better puzzle hints
  - The assistant should stick to one sensible reading of ambiguous product feedback
papers:
  - 2203.11171 | Self-Consistency Improves Chain of Thought Reasoning in Language Models
  - 2311.17311 | Universal Self-Consistency for Large Language Model Generation
  - 2408.03314 | Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters
---

# Self-consistency and voting: trade test-time compute for reliability

Research-backed method for replacing fragile greedy decoding with diverse multi-sample consensus, free-form universal voting, and compute-optimal test-time scaling.

## Rules
1. **Sample multiple diverse reasoning paths instead of relying on greedy decoding.** Marginalizing over sampled reasoning chains and selecting the most consistent final answer improves reasoning accuracy over single greedy paths.
2. **Scale the number of diverse samples when higher reasoning accuracy is needed.** Sampling more diverse reasoning paths consistently improves accuracy on hard reasoning tasks.
3. **Use exact-match majority voting only when final answers have a canonical extractable form.** Standard self-consistency requires exact-match answer extraction (such as a single number) and cannot directly aggregate open-ended text.
4. **Use Universal Self-Consistency (USC) for free-form or open-ended outputs.** When exact match is impossible, pass the sampled candidate responses to an LLM selector to pick the most mutually consistent response.
5. **Allocate test-time compute by prompt difficulty instead of using a flat best-of-N budget.** Difficulty-aware compute-optimal scaling can outperform uniform best-of-N while using up to 4x less test-time compute.
6. **Combine sequential revisions and parallel verifier search as complementary axes.** Sequential refinement and parallel search against verifiers excel on different prompts, so match the test-time strategy to prompt difficulty.

## Steps
### 1. Check whether the final answer is exact-matchable or free-form
Use canonical answer extraction plus majority vote when outputs normalize to a number, label, or ID (rule 1, rule 3). Use Universal Self-Consistency when outputs are free-form prose or code without exact-match equality (rule 4).

### 2. Estimate prompt difficulty to pick the compute budget
Spend a small sample count on easy prompts and reserve larger parallel sampling or verifier-guided search budgets for harder prompts so compute scales up to 4x more efficiently than flat best-of-N (rule 5).

### 3. Sample diverse reasoning paths
Decode N independent candidates with non-zero temperature so the model explores genuinely different reasoning paths rather than repeating one greedy trace (rule 1, rule 2).

### 4. Aggregate with majority voting, USC, or a verifier
Pick the consensus answer via exact majority vote (rule 3), Universal Self-Consistency selection (rule 4), or a deterministic/learned verifier combined with sequential revisions on hard items (rule 6).

### 5. Track accuracy versus sample cost
Plot accuracy across N (for example 1, 4, 8, 16) so you pick the smallest compute budget that meets your reliability bar.

## Limits
This skill improves reliability through multi-sample consensus and test-time compute allocation. If a task can be checked deterministically by running code or tests, pair voting with `program-aided-verification`.
