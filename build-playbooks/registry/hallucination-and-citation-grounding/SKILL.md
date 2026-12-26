---
name: hallucination-and-citation-grounding
description: Detect and reduce hallucinations in long-form LLM outputs using atomic claim verification, factored chain-of-verification, and citation grounding checks. Use when fact-checking generated text, adding source citations, reducing hallucinations, or verifying claim support against retrieved passages.
pitch: Decompose drafts into atomic claims, run independent factored verification questions, and check both citation recall and precision against source passages.
triggers: hallucination, fact checking, citation grounding, atomic facts, factscore, chain of verification, cove, source attribution, verify claims, entailment, unsupported claims, citation precision, citation recall
asks:
  - my chatbot makes stuff up
  - AI invents facts that are not true
  - my RAG app makes up citations
  - sources it gives are fake or don't say that
  - links and references it gives do not exist
  - check every claim against the source document
  - show where each sentence came from
  - catch false statements in AI written reports
  - summary contains things that were not in the original
  - stop the AI lying
  - add references to AI answers so users can trust them
  - fact check what the model wrote
  - bot tells customers wrong information about our product that is not in our docs
  - The news recap turns a witness account into a confirmed fact
  - Our sales draft credits a customer with savings they never reported
  - The tutor gives a real textbook page that supports another answer
  - This insurance summary leaves out a condition on the claimed coverage
  - The property blurb claims parking is included but the lease disagrees
  - The medical intake recap adds a symptom the patient never mentioned
  - Our grant writer adds awards that are absent from our records
  - The release notes describe a feature not in the change log
  - A single footnote only backs half of what the paragraph says
  - My meeting recap attributes a decision to the wrong speaker
  - The assistant confuses a promised ship date with an actual delivery
  - Our match report lists a player who never took the field
  - The guide cites city rules that apply to a different district
  - The AI quotes a witness using words absent from the interview
  - The policy brief turns a proposal into a rule already in force
  - The hiring recap credits the applicant with work done by colleagues
  - The product comparison mixes facts from two versions of one device
  - The article links to data but leaves the main claim unsupported
  - The travel guide calls breakfast free but the listing says paid
  - The finance recap says an invoice was paid without a receipt
  - Mark the facts that only come from the press release
  - The study summary makes the results sound true for everyone
  - The shop description adds materials the supplier sheet never lists
  - The case recap cites the right file but the wrong paragraph
papers:
  - 2305.14251 | FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation
  - 2309.11495 | Chain-of-Verification Reduces Hallucination in Large Language Models
  - 2305.14627 | Enabling Large Language Models to Generate Text with Citations
---

# Hallucination and citation grounding: verify atomic claims against sources

Research-backed method for decomposing long-form responses into atomic claims, verifying them without draft bias, and auditing citation recall and precision.

## Rules
1. **Break long-form text into atomic facts before judging factual accuracy.** Scoring a whole paragraph hides mixed truth and errors; compute the share of individual atomic facts supported by a reliable knowledge source.
2. **Use retrieval over a trusted knowledge source to verify each atomic fact.** Automated atomic verification paired with retrieval estimates factual precision close to human ground truth at a fraction of human annotation cost.
3. **Run Chain-of-Verification in four explicit steps: draft, plan verification questions, answer independently, and revise.** Generating targeted verification questions catches specific factual errors before the final answer is emitted.
4. **Answer verification questions without conditioning on the original draft (factored verification).** Blocking attention to the initial draft stops the model from repeating and confirming its own hallucinations.
5. **Explicitly cross-check verification answers against the draft before revising.** Feed both the baseline draft and the independent verification Q&A into a dedicated cross-check step to flag inconsistencies cleanly.
6. **Measure citation quality on both recall and precision using entailment checks.** A grounded answer requires every claim to be fully supported by its cited passages (recall) and no irrelevant passages to be cited (precision).

## Steps
### 1. Generate the baseline draft with source passages
Produce an initial draft grounded in the retrieved passages, keeping inline citations linked to passage IDs (rule 6).

### 2. Decompose the draft into atomic claims
Split each sentence into independent, single-fact statements so no multi-claim sentence is graded as a single vague pass/fail (rule 1).

### 3. Plan and run factored verification questions
For each key claim, write a short verification question (rule 3). Answer each verification question in a clean context that does NOT see the baseline draft, using retrieval over the trusted knowledge source (rule 2, rule 4).

### 4. Cross-check inconsistencies and audit citations
Compare the independent verification answers against the draft claims (rule 5). For every cited statement, run an NLI or entailment check confirming the joint citations fully support the claim (citation recall) and each cited passage actually contributes support (citation precision, rule 6).

### 5. Revise, prune, or abstain on unsupported claims
Remove or correct any atomic claim that fails verification or lacks passage support, then emit the revised response with verified citations.

## Limits
This skill checks factual claims and passage attribution in text. For arithmetic, code execution, or symbolic logic, offload checks with `program-aided-verification`.
