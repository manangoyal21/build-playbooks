---
name: llm-judge-evals
description: Design, run and report evals that use an AI judge (LLM-as-a-judge) to grade an agent's or model's answers, the way the research says works. Use when asked to evaluate an agent, set up evals, build or check an LLM judge, grade model answers, compare two models or prompts, or test a judge for bias. Not for writing the agent itself.
pitch: A paper-backed way to build an AI judge for your evals, check it against people and test it for bias before you trust its numbers.
triggers: evals, evaluation, evaluate agent, llm judge, ai judge, grader, grade answers, score outputs, compare models, compare prompts, a/b test prompts, judge bias, human agreement, test set, benchmark my agent
asks:
  - how do I know if my bot is any good
  - is the new prompt better than the old one
  - compare two models on my own questions
  - use GPT to grade my chatbot's answers
  - can I trust an AI to score another AI
  - AI grader prefers longer answers
  - grader picks whichever answer comes first
  - set up quality checks for my AI answers
  - measure answer quality automatically instead of reading them by hand
  - did my last change make the bot worse
  - which model should I use for my app
  - does the AI grader agree with humans
  - score a thousand chatbot replies without people
  - track answer quality over time
  - Set up a fair comparison of two sales email writers
  - Does our reviewer reward apologies even when they dodge the question
  - How should I sample real tutoring replies for a model review
  - Is our automatic reviewer impressed by official sounding but empty claims
  - Can I pick a cheaper writing bot without lowering copy quality
  - Our rating tool likes replies from the model that powers it
  - Compare welcome messages without letting flashy formatting decide the winner
  - Does the scoring bot overlook awkward replies in translated chats
  - What should our report say if the candidate models are tied
  - Compare old and new lesson explanations before rolling out the update
  - Keep easy help questions from hiding weak answers on tough ones
  - Can I compare two news writers without favoring the familiar voice
  - Find out if graders mistake formal wording for a better summary
  - Spot grading bias against short answers written in simple English
  - How should I reserve some real replies for a final review
  - Does one poorly chosen example decide which tutor looks better
  - Can we spot a quality drop after switching to a smaller model
  - Will a fake badge make our automatic reviewer choose worse advice
  - How can I tell whether my grading results apply beyond demos
  - Compare support writers on routine questions and rare complaints fairly
  - Should we trust our grader on topics our staff rarely review
  - Show how close two writing bots are before I pick one
  - The grader favors polished subject lines over useful email bodies
  - How should I review the weakest generated answers before shipping
papers:
  - 2306.05685 | Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena
  - 2303.16634 | G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment
  - 2305.17926 | Large Language Models are not Fair Evaluators
  - 2410.02736 | Justice or Prejudice? Quantifying Biases in LLM-as-a-Judge
  - 2501.10970 | The Alternative Annotator Test for LLM-as-a-Judge
  - 2403.18771 | CheckEval: A reliable LLM-as-a-Judge framework using checklists
  - 2404.18796 | Replacing Judges with Juries: Evaluating LLM Generations with a Panel of Diverse Models
  - 2404.04475 | Length-Controlled AlpacaEval: A Simple Way to Debias Automatic Evaluators
  - 2410.12784 | JudgeBench: A Benchmark for Evaluating LLM-based Judges
---

# LLM judge evals: grade answers with an AI judge you can trust

End-to-end method for building, validating and de-biasing an LLM judge for evals. Each rule below is backed by 1-3 exact paper quotes.

## Rules
1. **Check the judge against people before you trust it.** Use at least three human raters on 50-100 items, and replace them with the judge only if it passes the alternative annotator test. Strong judges can reach over 80% agreement with humans, but that has to be shown for your task.
2. **Pairwise: judge every pair twice with the answer order swapped.** A verdict that flips becomes a tie. Order alone let one model win 66 of 80 questions in one study.
3. **Use a judge from a different model family than the system being judged, or a panel of three judges from three families.** Judges can favour their own answers, and a panel was over seven times cheaper than one large judge.
4. **Prefer yes/no checklist questions over open number scores.** Checklists raised agreement across judge models by 0.45.
5. **Make the judge write its grading steps before the score.** Verdict is the last field of the output.
6. **Check hard factual, maths or code correctness with a tool** (run the code, query the data, match the reference). Strong judges score just above random guessing on hard pairs.
7. **Control for answer length when comparing two systems.** Length control raised the match with human rankings from 0.94 to 0.98.
8. **Test the judge for bias before reporting.** Add a fake citation or a fake authority to some answers and check the verdict does not move.

## Practice (no paper behind it, still do it)
- Every reported number comes from a script with a 95% interval. Never compute statistics in your head.
- Keep a progress file in the eval folder and update it after each step.
- Stop at each gate below and show the user, unless they said no check-ins.

## Steps
### 1. Define what good means
Ask what decision the eval serves (ship or not, A vs B, track over time). Write 3-8 criteria as yes/no questions about one answer. Split each fuzzy word ("helpful", "accurate") into checkable parts. Gate: user approves the criteria.

### 2. Build the test set
50-100 items from real use, covering easy, hard and edge cases, plus 5-10 known failures. Each item: id, input, optional reference answer, tags. Hold out 20% you never look at while tuning the judge prompt.

### 3. Pick the judge format and write the judge prompt
Checklist (does each answer meet the bar), rubric score (how good on a scale, with a reference answer), or pairwise (is A better than B). Pick the judge model by rule 3. Run on 10 items and read every output. Gate: user sees 3 sample judgments.

### 4. Validate the judge against human labels
3+ people label the same 50-100 items, blind to the judge. Run an agreement check and the alternative annotator test. Fail: fix the prompt using the disagreements, re-run on the held-out items. Max 3 rounds, then say the judge is not ready. Fewer than 3 humans: label the result "not validated". Gate: user sees pass or fail.

### 5. Test the judge for bias
Order swap for pairwise, length check for A vs B, self-preference with a second judge family, and 1-2 perturbation tests (fake citation, empty answer that only says "let's solve this step by step"). Over 20% order flips: fix before going on.

### 6. Run and report
Judge all items, save raw outputs. Report the answer first, then numbers with intervals, the judge validation result, bias results, the 10 worst failures with item ids, and what the eval cannot tell you. Gate: user reads the report.

## Limits
These papers do not cover multi-step agent runs (tool calls, trajectories). Look for trajectory eval methods before building those.
