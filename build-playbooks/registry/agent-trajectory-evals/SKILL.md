---
name: agent-trajectory-evals
description: Evaluate multi-step tool-calling AI agents using deterministic end-state checks, execution tests, multi-trial pass^k consistency, and failure-mode taxonomies. Use when testing multi-turn agents, evaluating tool trajectories, measuring agent reliability across trials, or building execution-based agent benchmarks.
pitch: Grade multi-step agents by final environment state and unit tests rather than chat transcripts, and track pass^k consistency across repeated trials.
triggers: agent trajectory, multi-step agent, tool-calling agent, pass^k, agent reliability, tau-bench, swe-bench, agentbench, end-state verification, database state check, multi-turn benchmark, execution-based benchmark, repeated trials
asks:
  - test my agent end to end
  - agent works sometimes and fails other times, measure its success rate
  - check the agent really finished the task and didn't just claim it did
  - how do I know the agent did the right actions
  - run the same agent task many times and count passes
  - regression tests for an AI agent that uses tools
  - benchmark my agent on real tasks before launch
  - agent says done but nothing changed in the database
  - measure how often my bot completes a booking correctly
  - test a multi turn support bot with fake users
  - coding agent fixes one thing and breaks another, how to test
  - is my agent reliable enough for production
  - see where and why agent runs fail
  - Test whether the return bot puts the item back in stock
  - Can I replay a whole password reset conversation before launch
  - Check that revised appointments disappear from the old calendar slots
  - How often does our assistant finish when customers change their minds
  - Test if the invoice assistant leaves unrelated bills untouched
  - Check that trial bookings reserve seats without charging twice
  - Which test runs got stuck waiting for a user reply
  - Can I test a conversation where the shipping service goes down
  - Check whether the onboarding bot creates every required account
  - I need test cases where customers change addresses mid request
  - Our test report counts friendly replies as successful order changes
  - Check if the travel bot leaves stray reservations after cancellation tests
  - Can we measure successful transfers without trusting the chat log
  - Are our practice runs passing only with one kind of customer
  - How many practice orders end up packed for the correct address
  - Test whether the rental bot restores availability after a declined payment
  - How do I separate stuck runs from wrong updates in tests
  - Check that our sample intake chats create no duplicate patient records
  - Run the same exchange test with impatient and patient shoppers
  - Our scheduling bot passes one test but fails the rest of the flow
  - Do practice hiring chats leave candidates in the expected stage
  - Test whether a changed meal order reaches the kitchen correctly
  - Can trial runs catch policy mistakes even when the booking exists
  - Check that simulated donation chats leave the right receipts on file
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
