# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

Uses [uv](https://docs.astral.sh/uv/), Python >= 3.12.

```bash
uv sync                                      # CI uses `uv sync --locked`
uv run python -m nl_sql_agent.build_db       # build the SQLite DB from Synthea CSVs in data/raw/ (not in repo)
uv run python chat.py                        # interactive Italian chat (needs GEMINI_API_KEY in .env)
uv run pytest -q                             # all tests; no network, key or data needed
uv run pytest tests/test_read_only.py::test_dangerous_queries_are_refused   # single test

uv run python eval/run_eval.py --prompt v1   # eval on 25 questions (calls Gemini; resumable)
uv run python eval/report.py eval/results_v1.json
uv run python eval/run_injection.py          # prompt-injection tests
uv run python eval/show_trace.py v1          # summarise traces in logs/ (not committed)
```

Config via `.env` (`GEMINI_API_KEY`, optional `GEMINI_MODEL`); see `.env.example`.

## Architecture

An NL→SQL agent over a healthcare SQLite DB (synthetic Synthea data). Safety is enforced in code, not in the prompt. Code is in `src/nl_sql_agent/`; `chat.py` is the terminal entry point.

- **Server side** (`server.py`, `read_only.py`, `schema.py`): an MCP server over stdio exposing exactly 3 tools: `list_tables`, `describe_table`, `run_select`. Schema tools read curated descriptions from `schema.py`, not the SQLite catalog. `read_only.py` opens the DB with `mode=ro` plus a default-deny SQLite authorizer (allow-listed tables/functions/operations) and limits (200 rows, 3 s, 4000 chars). `mode=ro` and the authorizer are deliberately independent layers, each with its own test.
- **Client side** (`client.py`, `tool_policy.py`, `bridge.py`): spawns the server, allows only the 3 known tools and verifies each tool's SHA-256 fingerprint (name + description + input schema) against `tool_pins.json`. **If you change a tool's name, description or input schema in `server.py`, the pins must be regenerated** or the client fails closed.
- **Agent loop** (`agent.py`): Gemini function calling, no framework. `PROMPTS` holds versioned system prompts (v0, v1; v1 is the default). Human approval for `run_select` is enforced in client code; a rejection is returned to the model as an error and never reaches the server.
- **Eval / tracing** (`evaluation.py`, `injection.py`, `tracing.py`, `trace_view.py`, `eval/`): execution accuracy compares result rows with gold queries. Traces are JSON Lines in `logs/`. Injection attacks run against a *copy* of the DB, never the original.

## Conventions worth knowing

- `DECISIONS.md` records design rationale; add an entry when making a non-obvious design choice. Eval success criteria are committed *before* running a new prompt version (`eval/criteria_v1.md`).
- `tests/test_prompts.py` fails if the system prompt contains words from the unanswerable eval questions (no test-set leakage). Don't "fix" it by editing the question words.
- Data minimisation is part of the design: names, addresses, SSN, income and ethnicity are never loaded into the DB.
- Changes to eval scoring (e.g. `values_match`) should be checked by recomputing saved results in `eval/results_*.json`; README states the current scores.
- The chat UI/prompts are in Italian; code, comments and docs are in English.
