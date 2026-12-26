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
