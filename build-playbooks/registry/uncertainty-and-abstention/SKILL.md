---
name: uncertainty-and-abstention
description: Estimate LLM uncertainty in meaning space, calibrate confidence scores, and abstain when answers are unreliable or unanswerable. Use when teaching a model to say I do not know, adding confidence thresholds, detecting confabulations via semantic entropy, or designing selective abstention gates.
pitch: Measure uncertainty in meaning space with semantic entropy, calibrate raw self-evaluation scores, and abstain whenever confidence drops below threshold.
triggers: uncertainty estimation, semantic entropy, abstention, selective prediction, confidence calibration, say i do not know, unanswerable queries, confabulation detection, p(true), confidence threshold, refuse when unsure
papers:
  - 2302.09664 | Semantic Uncertainty: Linguistic Invariances for Uncertainty Estimation in Natural Language Generation
  - 2207.05221 | Language Models (Mostly) Know What They Know
  - 2407.18418 | Know Your Limits: A Survey of Abstention in Large Language Models
---

# Uncertainty and abstention: know when not to answer

Research-backed method for estimating uncertainty over meanings rather than surface tokens, calibrating confidence, and abstaining when risk is high.

## Rules
1. **Compute uncertainty in meaning space (semantic entropy) instead of raw token entropy.** Cluster sampled outputs by semantic equivalence so paraphrasing the same answer does not look like high uncertainty.
2. **Do not trust raw zero-shot self-evaluation probabilities without calibration.** Model self-evaluation scores such as P(True) can separate correct from incorrect answers, yet their raw probability calibration is often poor.
3. **Use consistency across multiple sampled answers when confidence elicitation is unreliable.** Consistency-based aggregation gives a stronger uncertainty signal for triggering abstention than asking for a single verbal confidence score.
4. **Abstain strategically on high-uncertainty or unanswerable inputs to cut hallucinations.** Uncertainty-based abstention improves safety and reduces hallucinations when the model lacks reliable knowledge.
5. **Evaluate abstention separately for answerable and unanswerable ground-truth cases.** When ground truth requires abstention, only abstained or incorrect outcomes exist; when an answer exists, track correct, incorrect, and abstained rates together.
6. **Know when semantic clustering breaks down.** For very long or complex free-form generations, semantic equivalence clustering becomes unreliable, so fall back to claim-level verification or external checks.

## Steps
### 1. Define abstention policy and escalation path
Decide what happens when the system abstains (say "I do not know", ask a clarifying question, or route to a human) and classify which user queries are genuinely unanswerable (rule 4, rule 5).

### 2. Sample multiple candidate answers and cluster by meaning
Generate multiple candidate responses and group semantically equivalent answers into meaning clusters to compute semantic entropy (rule 1, rule 3).

### 3. Calibrate any P(True) or confidence scorer on a held-out set
If you also use model self-evaluation (P(True)), calibrate the score on labeled validation data before setting a numeric threshold (rule 2).

### 4. Set an abstention threshold and evaluate both error types
Sweep the uncertainty threshold on a test set containing both answerable and unanswerable queries, tracking accuracy on answered items, abstention rate on answerable items, and abstention recall on unanswerable items (rule 4, rule 5).

### 5. Guard long-form outputs with claim verification
When responses are too long for whole-answer semantic clustering (rule 6), switch to atomic claim verification instead of whole-response entropy.

## Limits
This skill covers confidence estimation and abstention thresholds. For decomposing and fact-checking long multi-claim answers against source passages, pair it with `hallucination-and-citation-grounding`.
