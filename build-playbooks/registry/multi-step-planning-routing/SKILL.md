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
