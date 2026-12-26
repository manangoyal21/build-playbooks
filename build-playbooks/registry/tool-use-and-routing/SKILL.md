---
name: tool-use-and-routing
description: Design reliable LLM function calling and API tool routing with dynamic tool retrieval, fresh documentation grounding, and explicit handling of state dependencies and missing inputs. Use when wiring large tool catalogs, fixing hallucinated API calls, routing between many tools, or handling stateful multi-tool workflows.
pitch: Ground API calls in live retrieved tool docs, dynamically shortlist relevant tools from large catalogs, and explicitly guard state dependencies and missing user arguments.
triggers: tool use, function calling, api routing, tool retrieval, api hallucination, tool catalog, gorilla api, toolbench, toolsandbox, state dependency, missing tool arguments, tool selection
asks:
  - my agent calls the wrong tool
  - agent uses functions that don't exist
  - too many tools and it picks the wrong one
  - agent makes up parameters when the user didn't give them
  - bot should ask for missing details before calling the API
  - agent calls the API with wrong arguments
  - agent calls tools in the wrong order
  - connect my bot to hundreds of APIs
  - agent uses an outdated version of the API
  - agent doesn't use the tool when it should
  - give an AI access to my app's functions
  - adding more tools made my agent worse
  - The help bot opens a new ticket when asked to reopen one
  - Travel booking asks for rates from the map service
  - Our sales bot looks up a buyer in the leads list
  - The calendar rejects time ranges my assistant sends for all day events
  - The invoice helper sends a display name instead of the vendor number
  - Our bot needs to look up a reservation before it can move it
  - My shop helper checks delivery status when shoppers ask about stock
  - The home assistant turns off the lights when asked to mute speakers
  - The bot tries to update a cart before creating it
  - The clinic assistant tries to check in without finding the appointment first
  - The scheduling helper checks the sales calendar for a repair visit
  - Our assistant treats a price lookup and a price change alike
  - The library bot tries to renew books using the title field
  - Deleting one app connection leaves the bot trying to use it
  - How should my helper choose between local pickup and shipping services
  - The tutor saves practice scores to the attendance sheet instead
  - The news assistant uses the article search for live weather
  - The booking app cannot accept the airport names my bot sends
  - Our bot attaches the receipt before it has the expense report number
  - The order bot uses the member lookup for guest orders
  - The hiring helper sends a resume where interview dates should go
  - The apartment finder skips looking up vacancies and lists old units
  - The HR bot tries to update benefits without knowing the employee number
  - The billing helper asks the payment service to issue store credit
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
