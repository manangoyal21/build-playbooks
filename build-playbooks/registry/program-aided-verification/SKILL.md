---
name: program-aided-verification
description: Offload arithmetic, logic, data calculations and code verification from LLM text guessing to deterministic runtimes, interpreters and test loops. Use when building reliable math or code pipelines, adding tool-verified self-correction, or replacing pure prompting with test-driven execution flows.
pitch: Let the LLM write executable programs and tests, then offload calculation and self-correction to a deterministic interpreter or test runner instead of guessing in text.
triggers: program-aided, code execution, python interpreter, tool-verified self-correction, deterministic verification, test-driven generation, math accuracy, code generation flow, critic loop, alphacodium, pal, execution feedback
asks:
  - the AI gets math wrong
  - model adds up the numbers incorrectly
  - wrong totals and percentages in AI answers
  - make the AI calculate with code instead of guessing
  - AI code doesn't run
  - have the model run tests and fix its own code until they pass
  - asking the model to check its own work doesn't help
  - dates and currency conversions come out wrong
  - AI makes arithmetic mistakes in financial reports
  - generated SQL or scripts fail when I run them
  - AI can't count or do percentages
  - verify AI generated code really works
  - The invoice helper rounds each line and the bill no longer balances
  - My tutoring app marks the right fraction wrong when written differently
  - Check that the generated spreadsheet formula works with blank cells
  - The booking helper charges for an extra night at month end
  - Make sure the code handles a folder with no files
  - The payroll answer counts the lunch break as paid time
  - The bot gives impossible savings after stacking two shop discounts
  - The sales report counts repeat buyers as new customers
  - The packing assistant gives a box size that cannot hold everything
  - Check whether the diet summary totals match the listed servings
  - Does the proposed database query return the rows I asked for
  - The lesson bot accepts equations that fail when I plug numbers in
  - Check the generated form works with names containing accented letters
  - Our travel helper gets arrival times wrong on overnight flights
  - Check that the code sample works without internet access
  - The rent splitter leaves a penny missing from the final shares
  - Find out whether the suggested fix handles the failing input
  - The stock recap doubles quantities when one item has two labels
  - Check that my generated schedule has no overlapping room bookings
  - The estimate does not add in the last half hour
  - Check if the generated code handles files larger than our examples
  - The budget helper subtracts a credit twice on refunds
  - The quote uses square feet even after I enter square meters
  - Check if generated search filters include results on the cutoff date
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
