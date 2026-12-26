---
name: structured-decoding-schemas
description: Enforce valid JSON schemas, grammars and structured outputs with constrained decoding without degrading LLM reasoning. Use when forcing JSON output, designing output schemas, choosing constrained decoding engines, fixing schema parse errors, or separating reasoning from structured formatting.
pitch: Guarantee schema-valid JSON with FSM or grammar-guided decoding while keeping reasoning free-form so format constraints do not hurt accuracy.
triggers: structured outputs, constrained decoding, json schema, json mode, grammar decoding, finite-state machine, format restrictions, schema validation, parse errors, outlines, xgrammar, structured generation
asks:
  - the JSON output keeps breaking
  - model returns invalid JSON and my app crashes
  - AI adds extra text before or after the JSON
  - force the AI to always answer in the same format
  - output is missing fields my code needs
  - parser fails on the model's reply
  - answers got worse when I force JSON
  - model wraps the output in markdown code fences
  - get clean data out of the AI every time
  - AI returns a number as text or the wrong type
  - fill a form or table from text with AI
  - model picks a category that is not on my list
  - The invoice reader puts all line items in one long note
  - Our trip screen expects separate records for each leg of the journey
  - The contact importer needs empty fields instead of little explanations
  - The lesson screen needs the question separate from the answer key
  - Our catalog uploader breaks when the model nests sizes under colors
  - Keep the units in their own box instead of beside the amount
  - Our app cannot load a schedule with two versions of the date field
  - The news card needs exactly one title and one link
  - My contact export puts home and work phones in the same slot
  - The form filler sends a list where I expect one address
  - I need every event in the feed to have its own record
  - The resume reader invents new column names our importer cannot map
  - The receipt reader sometimes sends dates without a year
  - Keep the opening hours in a list my store app can read
  - Each quiz choice needs its own slot for the buttons to work
  - The report builder chokes when a blank value becomes an empty list
  - My chart needs separate numeric values for each month
  - The map editor needs latitude and longitude in two fixed fields
  - The assistant keeps putting its explanation inside the status field
  - The booking form rejects replies with a different spelling of field names
  - Our reader needs the answer as a single record even with no matches
  - Detailed route advice gets worse when it must fit our trip fields
  - Get a plain true or false value for each checked setting
  - My app needs every generated product option to have the same slots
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
