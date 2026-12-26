# Build Playbooks (`build-playbooks` v0.3.3) - Complete 15-Skill Compendium

All 15 verified research-backed skills (159 verbatim arXiv quotes, 0 check_registry failures, 62/62 offline evals, Claude Marketplace directory validated).


---

## 1. `agent-memory-design`

---
name: agent-memory-design
description: Design the memory of an AI agent so it remembers facts, past runs and lessons across sessions without overflowing its context window. Use when building agent memory, long-term memory, a memory store, context management for long chats, deciding what to keep in the prompt, retrieving past memories, or letting an agent learn from feedback between runs.
pitch: Split agent memory into working, facts, past runs and rules, keep a small core in the prompt, retrieve the rest by recency, importance and relevance, and turn feedback into short written lessons.
triggers: agent memory, long-term memory, memory store, context window, context management, remember across sessions, retrieval, memory stream, reflection, lessons, learn from feedback, episodic, semantic, procedural, working memory, summarize history
papers:
  - 2309.02427 | Cognitive Architectures for Language Agents (CoALA)
  - 2310.08560 | MemGPT: Towards LLMs as Operating Systems
  - 2304.03442 | Generative Agents: Interactive Simulacra of Human Behavior
  - 2303.11366 | Reflexion: Language Agents with Verbal Reinforcement Learning
---

# Agent memory design: what to keep, where, and how to get it back

## Rules
1. **Split memory into four kinds.** Working memory is what the agent holds right now. Long-term memory has three parts: semantic (facts about the world), episodic (what the agent did before) and procedural (the rules and code that drive it).
2. **Name every memory action as a read or a write.** Retrieval reads long-term memory, reasoning updates working memory, learning writes to long-term memory.
3. **Keep a small core in the prompt and the rest outside, moved in on demand.** Data outside the prompt has to be fetched in by an explicit call before the model can use it.
4. **When the prompt fills up, evict old messages into a running summary and warn the agent.** Tell the agent how close it is to the limit so it can manage its own memory.
5. **Retrieve by recency, importance and relevance together.** Min-max scale each score before combining them.
6. **Reflect now and then.** Turn many raw memories into a few higher-level conclusions and store them back as memories.
7. **Turn feedback into a short written lesson the next run reads.** Keep only the last 1-3 lessons in the prompt. This took one agent to 91% on a coding benchmark.
8. **Guard writes to procedural memory.** Changing the agent's own rules or code is the riskiest kind of learning. Have a person or a test approve it.

## Steps
### 1. Map what the agent must remember
List what it needs right now (working), facts it should know (semantic), past runs it should recall (episodic) and rules it follows (procedural).

### 2. Decide what stays in the prompt
Keep the system rules, a short working context and recent messages in the prompt. Everything else goes to outside storage with a search call.

### 3. Add the read and write calls
Give the agent tools to search outside storage, load a result into the prompt, and write a new fact or lesson. Log every write.

### 4. Set the overflow rule
Pick a token limit. When it is reached, move the oldest messages out, fold them into a running summary and warn the agent.

### 5. Score memories for retrieval
Score each memory on recency (decays over time), importance (ask the model for a number when it is stored) and relevance (similarity to the current query). Scale each to 0-1 and add them.

### 6. Add reflection and lessons
On a trigger (enough important new events, or a failed run), have the model write a few conclusions or a lesson. Store them as memories. Keep the lesson buffer small.

### 7. Gate rule changes
Changes to procedural memory (prompts, rules, code) go through a review or a test before they take effect.


---

## 2. `agent-trajectory-evals`

---
name: agent-trajectory-evals
description: Evaluate multi-step tool-calling AI agents using deterministic end-state checks, execution tests, multi-trial pass^k consistency, and failure-mode taxonomies. Use when testing multi-turn agents, evaluating tool trajectories, measuring agent reliability across trials, or building execution-based agent benchmarks.
pitch: Grade multi-step agents by final environment state and unit tests rather than chat transcripts, and track pass^k consistency across repeated trials.
triggers: agent trajectory, multi-step agent, tool-calling agent, pass^k, agent reliability, tau-bench, swe-bench, agentbench, end-state verification, database state check, multi-turn benchmark, execution-based benchmark, repeated trials
papers:
  - 2406.12045 | tau-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains
  - 2310.06770 | SWE-bench: Can Language Models Resolve Real-World GitHub Issues?
  - 2308.03688 | AgentBench: Evaluating LLMs as Agents
---

# Agent trajectory evals: test end states and multi-trial consistency

Research-backed method for evaluating multi-turn tool-using agents deterministically by environment state, execution tests, and reliability across repeated trials.

## Rules
1. **Evaluate agents by objective final environment state instead of subjective transcript ratings.** Design tasks with a single unambiguous expected database or system outcome so noisy human or LLM transcript grading is replaced by deterministic state comparison.
2. **Measure multi-trial consistency with pass^k, not just single-run pass^1 success.** High average single-run success hides stochastic instability; track the pass^k trend across repeated trials to verify the agent stays reliable under dialogue variations.
3. **Verify both fail-to-pass goals and pass-to-pass regression checks.** For code or state-mutating agents, confirm the target issue passes without breaking existing working behavior; passing new checks while breaking old ones is a breaking resolution, not a clean pass.
4. **Test agents across dynamic multi-turn user and tool interactions with explicit domain policies.** Include the domain policy in the agent's prompt and audit tool calls against policy rules, since wrong decision-making on domain rules accounted for 25% of failures.
5. **Track structured execution failure categories such as task limit exceeded and context limit exceeded.** Logging distinct failure outcomes across environments reveals whether failures stem from step loops, context overflow, or bad tool decisions.
6. **Evaluate across multiple distinct environments before claiming general agent capability.** Single-domain scores hide weaknesses in long-term reasoning, decision-making, and instruction following that surface across 8 distinct interactive environments.

## Steps
### 1. Define deterministic end-state or test-suite oracles
Specify the exact final database state, file diff, or fail-to-pass plus pass-to-pass unit test suite that proves task completion (rule 1, rule 3). Avoid grading polite conversation alone.

### 2. Build realistic multi-turn scenarios with explicit policies
Include simulated or scripted multi-turn user requests, real API/tool schemas, and explicit domain policy constraints (rule 4). Ensure every scenario has one unambiguous valid final state (rule 1).

### 3. Run repeated independent trials and compute pass^k
Execute each task for k independent trials (for example k=4 or k=8) and report both pass@1 and pass^k so stochastic instability is visible before shipping (rule 2).

### 4. Classify every failure by execution outcome
Tag non-passing runs into explicit buckets: Breaking Resolved, Regression, No-Op, wrong tool/policy decision, Task Limit Exceeded, or Context Limit Exceeded (rule 3, rule 4, rule 5).

### 5. Stress-test across diverse environments before launch
Validate improvements across distinct tool and environment profiles rather than overfitting to one workflow (rule 6).

## Limits
This skill covers multi-turn tool-calling and state-mutating agents. For grading single-turn free-text quality with an AI judge, use `llm-judge-evals` or `checklist-judge`.


---

## 3. `checklist-judge`

---
name: checklist-judge
description: Grade answers with an AI judge that answers a short list of yes/no questions instead of giving a 1-10 score. Use when writing a judge prompt, turning fuzzy criteria like "helpful" or "accurate" into checkable questions, building a rubric or checklist for grading, or when judge scores are noisy and disagree between runs or models.
pitch: Swap 1-10 scores for yes/no checklist questions so different judges agree more and every fail says what went wrong.
triggers: checklist, yes/no questions, binary questions, rubric, grading rubric, judge prompt, criteria, scoring guide, noisy scores, judge disagreement, likert scale, score variance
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


---

## 4. `guardrails-and-deterministic-gates`

---
name: guardrails-and-deterministic-gates
description: Enforce input and output safety policies, programmable dialogue rails, and executable guardrail code checks around LLM agents. Use when adding runtime safety filters, enforcing policy rails on prompts and responses, or building deterministic guardrail checks before an agent executes actions.
pitch: Combine separate input-output safety classifiers, programmable dialogue rails, and executable guardrail code checks so agent actions follow policy deterministically.
triggers: guardrails, programmable rails, input-output safeguard, safety classifier, policy enforcement, runtime guard, nemo guardrails, llama guard, guardagent, action safeguard, safety taxonomy, deterministic gate
papers:
  - 2310.10501 | NeMo Guardrails: A Toolkit for Controllable and Safe LLM Applications with Programmable Rails
  - 2312.06674 | Llama Guard: LLM-based Input-Output Safeguard for Human-AI Conversations
  - 2406.09187 | GuardAgent: Safeguard LLM Agents by a Guard Agent via Knowledge-Enabled Reasoning
---

# Guardrails and deterministic gates: enforce policy around every call

Research-backed method for combining programmable dialogue rails, input-output safety classifiers, and executable guardrail code to keep LLM apps and agents within policy.

## Rules
1. **Enforce programmable rails through a runtime dialogue manager instead of relying on system prompts alone.** Map user inputs to canonical forms so the runtime deterministically triggers approved flows and rules.
2. **Use separate classification instructions for human prompts (input) and AI responses (output).** Input risk and output risk require distinct criteria under an explicit safety risk taxonomy.
3. **Define an explicit risk taxonomy that your input-output safeguard model classifies against.** Zero-shot classification against a clear target taxonomy lets you adapt guardrails to domain-specific policies without retraining from scratch.
4. **Translate agent safety policies into executable guardrail code rather than relying solely on LLM judgment.** Running generated guardrail code checks proposed target-agent actions deterministically and avoids mistakes caused by autonomous LLM drift.
5. **Plan before generating guardrail checks.** First analyze the safety guard requests together with the target agent's inputs and proposed outputs to form a task plan, then compile that plan into executable guardrail code.

## Steps
### 1. Write an explicit safety and policy taxonomy
List exact allowed and disallowed input/output categories and action constraints for your domain (rule 2, rule 3).

### 2. Add separate input and output safeguard gates
Screen incoming user prompts before the model runs and screen model responses before returning them to the user, using separate prompt-side and response-side classification rules (rule 2, rule 3).

### 3. Define programmable rails for sensitive workflows
Represent high-stakes conversational or operational boundaries as canonical intents and explicit runtime flows so the runtime controls transitions rather than leaving them to free-form generation (rule 1).

### 4. Gate agent actions with executable guardrail code
Before any side-effecting tool call runs, map the policy request and proposed action into a concrete check plan and execute deterministic guardrail code to allow or block the action (rule 4, rule 5).

### 5. Log gate blocks and test edge cases
Record every blocked input, output, or tool action with the triggered taxonomy category or code check so false positives and misses can be audited cleanly.

## Limits
This skill covers runtime policy enforcement and input-output/action gating. For defending against adversarial instructions hidden inside untrusted data, pair it with `prompt-injection-defense`.


---

## 5. `hallucination-and-citation-grounding`

---
name: hallucination-and-citation-grounding
description: Detect and reduce hallucinations in long-form LLM outputs using atomic claim verification, factored chain-of-verification, and citation grounding checks. Use when fact-checking generated text, adding source citations, reducing hallucinations, or verifying claim support against retrieved passages.
pitch: Decompose drafts into atomic claims, run independent factored verification questions, and check both citation recall and precision against source passages.
triggers: hallucination, fact checking, citation grounding, atomic facts, factscore, chain of verification, cove, source attribution, verify claims, entailment, unsupported claims, citation precision, citation recall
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


---

## 6. `llm-judge-evals`

---
name: llm-judge-evals
description: Design, run and report evals that use an AI judge (LLM-as-a-judge) to grade an agent's or model's answers, the way the research says works. Use when asked to evaluate an agent, set up evals, build or check an LLM judge, grade model answers, compare two models or prompts, or test a judge for bias. Not for writing the agent itself.
pitch: A paper-backed way to build an AI judge for your evals, check it against people and test it for bias before you trust its numbers.
triggers: evals, evaluation, evaluate agent, llm judge, ai judge, grader, grade answers, score outputs, compare models, compare prompts, a/b test prompts, judge bias, human agreement, test set, benchmark my agent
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


---

## 7. `multi-step-planning-routing`

---
name: multi-step-planning-routing
description: Choose and structure reliable multi-step agent planning patterns including Plan-and-Solve, interleaved ReAct traces, and multi-agent coordination safeguards. Use when designing agent orchestration, preventing missing-step or loop errors, choosing between planning and ReAct, or diagnosing multi-agent system failures.
pitch: Match planning structure to task needs by pairing explicit upfront plans with grounded ReAct observations and explicit role, handoff, and verification contracts for multi-agent systems.
triggers: multi-step planning, agent orchestration, react loop, plan and solve, multi-agent failure, agent coordination, task decomposition, reasoning traces, role specification, inter-agent misalignment, workflow architecture
papers:
  - 2210.03629 | ReAct: Synergizing Reasoning and Acting in Language Models
  - 2305.04091 | Plan-and-Solve Prompting: Improving Zero-Shot Chain-of-Thought Reasoning by Large Language Models
  - 2503.13657 | Why Do Multi-Agent LLM Systems Fail?
---

# Multi-step planning and orchestration: structure before autonomy

Research-backed method for choosing between plan-and-solve, interleaved reasoning-acting (ReAct), and multi-agent coordination while avoiding common orchestration failure modes.

## Rules
1. **Have the model devise an explicit subtask plan before executing multi-step work.** Zero-shot chain-of-thought suffers from missing-step and calculation errors; explicit Plan-and-Solve prompting divides the task into subtasks first and cuts calculation errors to 5% and missing-step errors to 7%.
2. **Interleave verbal reasoning traces with external actions and observations when tasks depend on live environment feedback.** ReAct grounds reasoning in real observations, reducing fact hallucination and error propagation compared to blind open-loop reasoning.
3. **Know ReAct's tradeoff: rigid thought-action-observation loops can increase pure reasoning errors.** When a task needs deep internal reasoning without external lookup, avoid forcing rigid ReAct turns and let reasoning run freely or follow an explicit plan.
4. **Support human inspection and editing of intermediate reasoning traces on high-stakes workflows.** Exposing explicit reasoning traces lets people catch and steer bad plans before downstream actions execute.
5. **In multi-agent systems, guard explicitly against specification failures, inter-agent misalignment, and missing verification.** Multi-agent systems fail systematically from system design issues (disobeying task or role specs), coordination/communication misalignment, and weak verification rather than base model intelligence alone.

## Steps
### 1. Pick the simplest control topology that fits the task
Start with Plan-and-Solve for structured multi-step problems where steps are known upfront (rule 1). Use interleaved ReAct when next steps depend on live external observations (rule 2, rule 3). Add multiple agents only when distinct roles genuinely need isolation.

### 2. Write an explicit plan and subtask checklist first
Before executing actions, instruct the model to extract key variables, decompose the goal into ordered subtasks, and state clear completion conditions for each subtask (rule 1).

### 3. Keep reasoning traces visible and bounded
Log each thought, action, and observation trace clearly so humans or automated gates can inspect or interrupt stuck loops early (rule 2, rule 4).

### 4. Define strict role contracts, handoff formats, and verifier gates for multi-agent runs
Whenever multiple agents collaborate, specify exact role boundaries, structured handoff messages, and a dedicated verification step to prevent specification drift and inter-agent misalignment (rule 5).

### 5. Audit orchestration failures by taxonomy category
Classify failed runs into missing-step errors, grounded-action errors, role-specification breaches, coordination misalignment, or missing verification so you fix the orchestration structure rather than just swapping models (rule 1, rule 5).

## Limits
This skill covers multi-step planning patterns and multi-agent orchestration structure. For deterministic code/math checking inside a step, pair it with `program-aided-verification`; for benchmarking completed trajectories, use `agent-trajectory-evals`.


---

## 8. `program-aided-verification`

---
name: program-aided-verification
description: Offload arithmetic, logic, data calculations and code verification from LLM text guessing to deterministic runtimes, interpreters and test loops. Use when building reliable math or code pipelines, adding tool-verified self-correction, or replacing pure prompting with test-driven execution flows.
pitch: Let the LLM write executable programs and tests, then offload calculation and self-correction to a deterministic interpreter or test runner instead of guessing in text.
triggers: program-aided, code execution, python interpreter, tool-verified self-correction, deterministic verification, test-driven generation, math accuracy, code generation flow, critic loop, alphacodium, pal, execution feedback
papers:
  - 2211.10435 | PAL: Program-aided Language Models
  - 2305.11738 | CRITIC: Large Language Models Can Self-Correct with Tool-Interactive Critiquing
  - 2401.08500 | Code Generation with AlphaCodium: From Prompt Engineering to Flow Engineering
---

# Program-aided verification: deterministic execution over LLM guessing

Research-backed method for pairing LLMs with interpreters, external tools, and iterative test suites so numerical, logical, and code outputs are verified deterministically.

## Rules
1. **Offload calculation and deterministic execution to a runtime such as a Python interpreter.** Let the model translate the problem into a program, then execute the program to compute the answer rather than computing in free text.
2. **Do not rely on intrinsic self-correction without external tool feedback.** Asking an LLM to critique and revise its own answer without external verification yields modest gains or even deteriorates accuracy.
3. **Use a two-step tool-interactive verify-and-revise loop.** Generate an initial output, check it with an external tool (interpreter, test runner, or search), and amend the answer using the concrete critique from that tool.
4. **Reason about the problem before generating code, then iterate against tests.** Splitting work into a natural-language pre-processing phase and an iterative run-and-fix code phase lifted GPT-4 pass@5 from 19% to 44% on hard coding problems.
5. **Enrich public tests with AI-generated edge-case tests and protect passing tests with test anchors.** Sort generated tests from easy to hard so each fix stays grounded and does not break earlier passing cases.
6. **Bound the number of verify-and-revise iterations.** Each external tool verification round adds linear latency overhead in the number of iterations, so cap retries and escalate when errors repeat.

## Steps
### 1. Identify deterministic sub-problems
Separate problem understanding (where the LLM excels) from arithmetic, date logic, symbolic manipulation, data aggregation, or code correctness (where a deterministic runtime belongs, rule 1).

### 2. Pre-process and specify tests first
Have the model reflect on constraints, edge cases, and expected input-output behavior in natural language before writing code (rule 4). Collect public tests and generate additional edge-case tests sorted from easy to hard (rule 5).

### 3. Generate executable code or checkable artifacts
Emit modular, self-contained code that a sandboxed interpreter or test runner can execute cleanly (rule 1, rule 4).

### 4. Run external tool verification and revise with concrete feedback
Execute the code against the runtime and test suite (rule 2, rule 3). Feed exact stdout, stderr, and failing test cases back to the model; reject any revision that breaks previously passing test anchors (rule 5).

### 5. Enforce an iteration cap
Stop once all tests pass or the iteration cap is reached (rule 6). If the cap hits with failing tests, return the failure trace rather than an unverified answer.

## Limits
This skill verifies computable, testable, and code-checkable properties. For open-ended prose claims or source attribution, pair it with `hallucination-and-citation-grounding`.


---

## 9. `prompt-injection-defense`

---
name: prompt-injection-defense
description: Defend LLM apps and tool-using agents against indirect prompt injection by separating trusted instructions from untrusted data, spotlighting external text, filtering spoofed delimiters, and enforcing control-flow and capability policies. Use when hardening an agent against prompt injection, sanitizing untrusted tool outputs, or preventing data exfiltration.
pitch: Separate trusted control flow from untrusted data using spotlighting, filtered delimiters, and capability-based tool policies so injected text cannot hijack actions.
triggers: prompt injection, indirect prompt injection, untrusted data, spotlighting, datamarking, struq, camel defense, data exfiltration, delimiter spoofing, control flow security, capability policy, sanitize tool output
papers:
  - 2403.14720 | Defending Against Indirect Prompt Injection Attacks With Spotlighting
  - 2402.06363 | StruQ: Defending Against Prompt Injection with Structured Queries
  - 2503.18813 | Defeating Prompt Injections by Design
---

# Prompt injection defense: isolate untrusted data from control flow

Research-backed method for defending LLM apps and agents against indirect prompt injections embedded in emails, web pages, documents, and tool outputs.

## Rules
1. **Treat every external text source as untrusted data, never as an instruction channel.** Indirect prompt injections succeed whenever adversarial text embedded inside data is executed as a command instead of processed as data.
2. **Apply spotlighting (delimiting, datamarking, or encoding) to mark untrusted inputs.** Spotlighting reduced indirect prompt injection attack success rates from greater than 50% to below 2% with minimal impact on task quality.
3. **Supply prompts and data through separate structured channels and strip spoofed delimiters.** Reserve special delimiter tokens for instruction-data boundaries and filter any occurrence of those delimiters from user or external data so attackers cannot forge boundaries.
4. **Isolate trusted control flow from untrusted data by design in tool-using agents.** Extract the control and data flows from the trusted user query before reading untrusted tool outputs so untrusted data can never alter program flow.
5. **Enforce capability-based security policies on tool calls to prevent data exfiltration.** Track data provenance through a data flow graph and check security policies before executing or blocking each tool call.

## Steps
### 1. Map all trusted instructions versus untrusted data boundaries
List every input channel (system prompt, user prompt, retrieved documents, web pages, emails, tool outputs) and mark every external channel as untrusted data (rule 1).

### 2. Separate channels and filter delimiter tokens at the boundary
Pass instructions and untrusted data in distinct structured fields, and sanitize/strip any reserved delimiter tokens found inside untrusted text before it reaches the model (rule 3).

### 3. Apply spotlighting to untrusted text blocks
Wrap or transform untrusted data using delimiting, datamarking, or encoding and tell the model to treat spotlighted content strictly as passive data (rule 2).

### 4. Enforce control-flow isolation and capability policies on tool calls
For agents with side-effecting tools (sending emails, calling APIs, writing files), derive the allowed execution plan from the trusted user query and enforce capability policies on every tool invocation so untrusted data cannot trigger unauthorized calls or exfiltrate private data (rule 4, rule 5).

### 5. Red-team with indirect injection suites
Test against completion attacks, spoofed delimiters, and hidden instructions inside retrieved documents, measuring attack success rate before and after defenses (rule 2, rule 3).

## Limits
This skill defends against adversarial instructions hidden in untrusted data. For enforcing general content safety taxonomies and conversational policy rails, pair it with `guardrails-and-deterministic-gates`.


---

## 10. `prompt-spec-and-fewshot`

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


---

## 11. `rag-chunking-retrieval`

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


---

## 12. `self-consistency-and-voting`

---
name: self-consistency-and-voting
description: Improve LLM reliability by sampling diverse reasoning paths, aggregating answers via majority voting or universal self-consistency, and allocating test-time compute by prompt difficulty. Use when replacing greedy decoding with multi-sample voting, picking best-of-N outputs, or scaling test-time compute efficiently.
pitch: Replace greedy single-path decoding with diverse multi-sample voting, universal consensus for free-form outputs, and difficulty-aware test-time compute allocation.
triggers: self-consistency, majority voting, best-of-n, test-time compute, consensus sampling, universal self-consistency, diverse reasoning paths, verifier search, inference scaling, sample aggregation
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


---

## 13. `structured-decoding-schemas`

---
name: structured-decoding-schemas
description: Enforce valid JSON schemas, grammars and structured outputs with constrained decoding without degrading LLM reasoning. Use when forcing JSON output, designing output schemas, choosing constrained decoding engines, fixing schema parse errors, or separating reasoning from structured formatting.
pitch: Guarantee schema-valid JSON with FSM or grammar-guided decoding while keeping reasoning free-form so format constraints do not hurt accuracy.
triggers: structured outputs, constrained decoding, json schema, json mode, grammar decoding, finite-state machine, format restrictions, schema validation, parse errors, outlines, xgrammar, structured generation
papers:
  - 2408.02442 | Let Me Speak Freely? A Study on the Impact of Format Restrictions on Performance of Large Language Models
  - 2501.10868 | Generating Structured Outputs from Language Models: Benchmark and Studies
  - 2411.15100 | XGrammar: Flexible and Efficient Structured Generation Engine for Large Language Models
  - 2307.09702 | Efficient Guided Generation for Large Language Models
---

# Structured decoding and schemas: valid outputs without hurting reasoning

Research-backed method for producing guaranteed schema-compliant JSON and structured outputs while preserving reasoning quality and low latency.

## Rules
1. **Separate free-form reasoning from strict format constraints on reasoning tasks.** Strict format restrictions degrade reasoning performance, whereas looser formatting improves accuracy and lowers variance.
2. **Use strict format constraints directly on classification and extraction tasks.** Format restrictions can enhance accuracy on classification tasks that naturally fit structured outputs.
3. **Use FSM or grammar-indexed constrained decoding to guarantee structural validity.** Indexing the model vocabulary against a finite-state machine or grammar guarantees valid structure with low runtime overhead.
4. **Do not over-constrain schemas beyond what downstream consumers need.** Over-constrained grammar engines can block valid tokens and push the model out of distribution, hurting downstream task accuracy.
5. **Test your target decoding engine against your actual schemas before deploying.** Frameworks differ in JSON Schema feature coverage and compliance rates, so verify compliance on your real schemas rather than assuming full support.
6. **Precompute context-independent token masks when serving CFG constraints at scale.** Splitting vocabulary tokens into prechecked context-independent tokens and runtime context-dependent tokens cuts per-token CFG overhead by up to 100x.

## Steps
### 1. Classify the task as reasoning-heavy or direct extraction
Decide whether the task needs multi-step reasoning (rule 1) or direct classification/extraction (rule 2). For reasoning-heavy tasks, plan a two-step or reasoning-first schema so reasoning runs free-form before final serialization.

### 2. Design a minimal JSON Schema
Keep only required fields, types, and enums that downstream code actually consumes (rule 4). Avoid redundant regexes, deep nesting, or arbitrary length bounds that force the model out of distribution.

### 3. Pick and verify the constrained decoding engine
Select an FSM or CFG-based engine (rule 3, rule 6) and run a compliance test suite over your real production schemas to verify feature support and zero invalid JSON outputs (rule 5).

### 4. Benchmark task accuracy with and without format constraints
Compare downstream accuracy across free-form plus conversion (NL-to-Format) versus single-pass JSON-mode on a sample of real inputs (rule 1). Keep single-pass constrained decoding only if accuracy matches or beats the two-step baseline.

### 5. Monitor latency and fallback behavior
Track grammar compilation time, per-token mask overhead (rule 6), and any schema-rejection or truncation events in production.

## Limits
This skill covers syntactic structure and schema compliance. For verifying factual accuracy, math, or code correctness inside the fields, pair it with `program-aided-verification` or `hallucination-and-citation-grounding`.


---

## 14. `tool-use-and-routing`

---
name: tool-use-and-routing
description: Design reliable LLM function calling and API tool routing with dynamic tool retrieval, fresh documentation grounding, and explicit handling of state dependencies and missing inputs. Use when wiring large tool catalogs, fixing hallucinated API calls, routing between many tools, or handling stateful multi-tool workflows.
pitch: Ground API calls in live retrieved tool docs, dynamically shortlist relevant tools from large catalogs, and explicitly guard state dependencies and missing user arguments.
triggers: tool use, function calling, api routing, tool retrieval, api hallucination, tool catalog, gorilla api, toolbench, toolsandbox, state dependency, missing tool arguments, tool selection
papers:
  - 2307.16789 | ToolLLM: Facilitating Large Language Models to Master 16000+ Real-world APIs
  - 2305.15334 | Gorilla: Large Language Model Connected with Massive APIs
  - 2408.04682 | ToolSandbox: A Stateful, Conversational, Interactive Evaluation Benchmark for LLM Tool Use Capabilities
---

# Tool use and routing: accurate API calls across large, stateful catalogs

Research-backed method for preventing hallucinated API calls, dynamically routing large tool catalogs, and handling stateful dependencies and underspecified requests.

## Rules
1. **Do not rely on zero-shot memorization for API calls; ground every call in retrieved documentation.** Zero-shot prompting to call APIs causes severe hallucination errors, whereas retrieval-aware grounding generates accurate calls and adapts to test-time API doc changes.
2. **Add a dedicated API/tool retriever when your tool catalog is large.** Recommending only the relevant subset of tools per user instruction keeps the context focused and enables multi-round API execution across large catalogs.
3. **Group related tools coherently and keep tool surfaces composable.** Coherent tool collections make multi-tool instructions natural to compose, whereas unrelated tool bundles hurt selection accuracy.
4. **Explicitly handle state dependencies, argument canonicalization, and insufficient user information.** Even frontier models struggle when a tool depends on prior state changes, requires canonicalized argument formats, or lacks required parameters; 85% of complex stateful scenarios involve at least one of these challenges.
5. **Model the execution environment as a first-class stateful participant alongside user and agent.** Track execution state explicitly across turns so prerequisite tool calls run before dependent actions.

## Steps
### 1. Organize and document every tool cleanly
Group related APIs into composable collections with exact up-to-date parameter schemas, types, and canonical format rules (rule 1, rule 3, rule 4).

### 2. Add dynamic tool retrieval for large catalogs
When you expose more than a handful of tools, retrieve the top relevant API definitions for each user request at runtime rather than stuffing the full catalog into every prompt (rule 1, rule 2).

### 3. Guard prerequisite state dependencies and missing parameters
Define prerequisite checks in tool handlers and instruct the agent to ask the user for missing information instead of guessing arguments when inputs are insufficient (rule 4, rule 5).

### 4. Canonicalize arguments before execution
Normalize dates, IDs, enums, and units deterministically at the tool boundary so minor surface variations do not break API calls (rule 4).

### 5. Test stateful multi-tool scenarios before rollout
Run multi-turn scenarios covering state dependencies, canonicalization, and insufficient information to verify the agent calls prerequisite tools and asks clarifying questions cleanly (rule 4, rule 5).

## Limits
This skill covers API/tool schema design, tool retrieval, and stateful tool invocation. For evaluating end-to-end multi-turn agent trajectories and `pass^k` reliability, pair it with `agent-trajectory-evals`.


---

## 15. `uncertainty-and-abstention`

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
