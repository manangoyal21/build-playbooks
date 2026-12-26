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
