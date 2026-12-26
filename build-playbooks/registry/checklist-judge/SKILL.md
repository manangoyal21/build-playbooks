---
name: checklist-judge
description: Grade answers with an AI judge that answers a short list of yes/no questions instead of giving a 1-10 score. Use when writing a judge prompt, turning fuzzy criteria like "helpful" or "accurate" into checkable questions, building a rubric or checklist for grading, or when judge scores are noisy and disagree between runs or models.
pitch: Swap 1-10 scores for yes/no checklist questions so different judges agree more and every fail says what went wrong.
triggers: checklist, yes/no questions, binary questions, rubric, grading rubric, judge prompt, criteria, scoring guide, noisy scores, judge disagreement, likert scale, score variance
asks:
  - AI grader gives a different score each time for the same answer
  - scores from 1 to 10 are random and tell me nothing
  - turn vague quality criteria into yes or no questions
  - make a checklist to grade replies
  - define what a good answer means so it can be checked
  - two graders never agree on the score
  - grading is inconsistent between models
  - explain why an answer failed, not just a number
  - turn is it helpful or is it polite into something measurable
  - everything gets 8 out of 10
  - write a rubric for scoring AI replies
  - pass or fail checks for answer quality
  - Show which required parts each apology email leaves out
  - Define what counts as an encouraging reply from our tutor
  - Grade whether each lesson gives a hint without spoiling the answer
  - Our review score hides whether replies offer a next step
  - Tell me which parts of each product blurb need work
  - What should graders look for in a clear pickup message
  - Break a good handover note into things reviewers can spot
  - Separate warm tone from clear instructions when grading welcome emails
  - Show which safety reminders are missing from each generated flyer
  - A perfect grade should require both an apology and a remedy
  - I need graders to agree on what makes feedback actionable
  - Grade meeting recaps on whether each task has an owner
  - Tell me whether summaries miss the main point or the caveats
  - Check every tutoring reply for a question the student can try
  - What are concrete signs of a respectful rejection note
  - Show how often drafts omit an unsubscribe line or clear offer
  - Turn too pushy into something reviewers can spot in a pitch
  - Flag each missing instruction in the generated return messages
  - I want separate grades for plain language and useful examples
  - Check generated trip emails for pickup details and emergency contacts
  - Make clear what earns a pass on our intake reply review
  - The grade should say whether the story has a real ending
  - Break down why our appointment reminders are hard to follow
  - How do I grade each part of a helpful code explanation
papers:
  - 2403.18771 | CheckEval: A reliable LLM-as-a-Judge framework using checklists
  - 2303.16634 | G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment
  - 2501.10970 | The Alternative Annotator Test for LLM-as-a-Judge
  - 2410.12784 | JudgeBench: A Benchmark for Evaluating LLM-based Judges
---

# Checklist judge: yes/no questions instead of scores

A narrow method from the LLM judge papers. For the full eval workflow (test set, bias tests, report) use `llm-judge-evals`.

## Rules
1. **Turn each criterion into yes/no questions.** One thing per question. The judge answers each question with yes or no.
2. **People pick the dimensions and split them into sub-dimensions first.** The model writes and answers questions only after that.
3. **Score = share of yes answers, each question weighted the same.** No hidden weights.
4. **Expect more agreement between judges than with number scores.** Checklists raised average agreement across judge models by 0.45 and cut score variance.
5. **Put all questions for one answer in one prompt.** It is cheaper and is how the checklist paper ran it.
6. **Have the judge write its grading steps before it answers.** Steps first, answers last.
7. **Check the checklist judge against at least three people on 50-100 items before you trust it.**
8. **Do not ask the checklist judge whether maths, code or facts are correct.** Check those with a tool. Strong judges score just above random guessing on hard correctness pairs.

## Steps
### 1. Pick the dimensions
Ask what the grade is for. Name 2-5 dimensions (for example correct, complete, grounded in the data). The user approves them.

### 2. Split each dimension into sub-dimensions
Each sub-dimension is one distinct, checkable part. "Accurate" becomes "number matches the reference" and "names the time period used".

### 3. Write the yes/no questions
1-3 questions per sub-dimension, each about one answer, each phrased so "yes" means good. Cut duplicates. Keep the total under about 20.

### 4. Write the judge prompt
Task, the questions in order, then the answer to grade. Ask for short grading steps, then a yes or no per question, as JSON with fixed field names. A parse failure counts as a judge error, not a pass.

### 5. Score and validate
Score = yes count divided by question count. Label 50-100 items with 3+ people using the same questions, compare with the judge, and fix questions that people and the judge read differently.

### 6. Report per question
Report the yes rate per question as well as the total, so each fail says what went wrong.
