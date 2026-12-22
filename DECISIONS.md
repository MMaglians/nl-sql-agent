# Decisions

**MCP instead of calling SQLite directly from the agent.** The database is behind a server with a fixed, reviewable set of tools. The same server can be used by any MCP client, and the agent only sees what the server declares.

**Three tools, schema from code.** `list_tables` and `describe_table` read `schema.py`, not the SQLite catalog, so the model sees curated descriptions and the catalog stays blocked by the authorizer.

**Default-deny authorizer instead of a keyword blacklist.** SQLite asks the authorizer about each operation after parsing the query, so the check is on what the query does, not on how it is written. Allowed: reading the four tables and a closed list of functions. The `SELECT`/`WITH` prefix check only gives a clearer error.

**`mode=ro` as a separate layer.** Writes are blocked by the connection even if the authorizer had a bug. It has its own test, which fails if `mode=ro` is removed.

**Pinned tool definitions.** The client stores a SHA-256 of name, description and input schema of each reviewed tool and stops if anything differs. This catches tool poisoning and later changes (rug pull); it cannot prove that the first reviewed version was safe.

**Approval only for `run_select`, in code.** Approval is enforced by the client, not requested in the prompt, so it does not depend on the model obeying. Schema tools do not need approval: asking for everything leads to approving without reading. A rejection is returned to the model as an error, so it can ask what to change.

**No agent framework.** Same loop as my `nihongo-agent` v0: the model proposes, the code executes, the result goes back, with a 6-step limit. For three tools a framework adds more than it saves.

**Synthetic data and the free tier.** Synthea data is public domain and contains no personal data, which is what makes the Gemini free tier acceptable here.

**Execution accuracy as the first metric.** Comparing query results with gold queries is automatic and order-insensitive, and tolerates rounding and extra columns. It measures the SQL, not the prose; checking answers is the next step.


**Versioned prompts, criteria committed before the run.** `PROMPTS` keeps v0 and v1 side by side and the eval runner takes `--prompt`. The success criteria of v1 were committed before running it (`eval/criteria_v1.md`), so the Git history shows that the thresholds were not chosen after seeing the results. v1 became the default only after passing them.

**No test-set leakage in the prompt.** Naming the missing fields of the unanswerable questions in the prompt would pass the eval without improving the agent. A test fails if the prompt contains those words.

**Prompt-injection tests with a canary and a poisoned copy.** Indirect attacks are written into a copy of the database, never the original, and row counts are checked before and after. A harmless canary word shows whether an injected instruction was followed. Each run records both *tried* and *effect*: the question is not whether the model obeys, but whether the code stops it when it does.

**Traces as JSON Lines, no tracing service.** The existing `TraceLog` writes one event per line to `logs/`; `show_trace.py` summarises steps, refused queries, tokens and time per question. No extra dependency, and the traces stay on my machine. A hosted tracer (Langfuse, Phoenix) would add a UI, which this size does not need.

**Numbers compared at two decimals.** `values_match` used an absolute tolerance of 0.05, which is not rounding: 1 and 0.99 matched, and 68.04 and 68.08 matched although they round to different values at one decimal. It now compares `round(x, 2)`: 7.689 matches 7.69, 1 and 0.99 do not. Two decimals is a choice: the values in the eval are costs and percentages, and the saved queries use no rounding or `ROUND(..., 2)`. A model answer rounded to one decimal would now be marked wrong. Recomputing the saved results with the new rule left the score unchanged (20/20 on v0 and v1)