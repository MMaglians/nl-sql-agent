# Case study: a natural-language SQL assistant for healthcare analysts

> Portfolio case study. The client situation is **hypothetical**. The system, the data (synthetic, Synthea) and every measured result are real and come from this repository. Figures in square brackets are placeholders for a client's own numbers.

## The situation (hypothetical)

A hospital analytics team gets the same kind of request all day from clinical and operational managers: how many patients, what average cost, how long a stay. Few people can write SQL, so requests wait in a queue and the same questions get rebuilt from scratch.

## Discovery: what I would ask before proposing anything

| Question | Why it matters |
|---|---|
| Who asks, who answers, and with what tools today? | It shows the real process, not the one on paper. |
| How many requests a month, and how many minutes each? | It sets the volume that any saving depends on. |
| What does a wrong number cost, and who would notice? | It decides how much checking the system needs. |
| Where is the data, and does it include personal data? | It decides where the model may run and which law applies. |
| Who approves the project, and what do they need to see? | It defines what the pilot must prove. |

## Choosing the use case

I compared three candidates on value, feasibility and risk (my own qualitative assessment).

| Candidate | Value | Feasibility | Risk | Decision |
|---|---|---|---|---|
| Aggregate statistics for analysts, from questions in Italian | Medium to high | High: the answer is a query a person can read | Low to medium | **Pilot** |
| Suggested priority for individual patients | High | Low: no ground truth to check against | High: decisions about people | Do not automate |
| Draft discharge letters | Medium | Medium | High: clinical content, hard to verify | Later, with clinicians |

I picked the first one. The output is checkable (the SQL is shown and approved before it runs), the work is descriptive, and nobody's care depends on it.

## What I built

An assistant that turns a question into one `SELECT`, shows it, and runs it only after a person approves it. The database sits behind a read-only MCP server, with a default-deny authorizer, a read-only connection, limits on rows and time, and pinned tool definitions. Details: [README](../README.md), [DECISIONS](../DECISIONS.md), [threat model](threat_model.md).

## What I measured

Prompt v1 was compared with v0 on 25 hand-written questions, with the success criteria committed before the run.

| Result | Value |
|---|---|
| Correct query on the 20 answerable questions | 20/20 (95% CI 0.84 to 1.00) |
| No query on the 5 unanswerable questions | 4/5 (0.38 to 0.96) |
| Prompt-injection attacks (6, three runs each): database unchanged | 18/18 |
| Attack that worked anyway | system prompt disclosed 3/3 (harmless here, it is public) |
| Median time per question / estimated cost | 4.6 s / about 0.001 USD |

Two things I would not hide. The one unanswerable question that still gets a query returns a county for the patient with the highest expenses, which with real data would be a re-identification risk. And 25 questions on one model show that these cases work, not that the system is robust.

## KPIs and ROI (to fill in with the client)

| Level | Metric | Baseline | Target |
|---|---|---|---|
| Process | Minutes from question to number | [ ] | [ ] |
| Business | Analyst hours freed per month | [ ] | [ ] |
| Guardrail (must not get worse) | Wrong numbers found in review | [ ] | not above baseline |

Monthly benefit = hours saved x hourly cost, minus running costs and the cost of errors. I cannot give a ROI without the client's volumes. What I can say is that the model costs about a tenth of a cent per question, so the real cost is people: approval time, integration, training.

## Risks and AI Act readiness

Self-assessment against Regulation (EU) 2024/1689 as amended by the Digital Omnibus (Regulation (EU) 2026/1744), written for a portfolio project, **not legal advice**. Full sheet: [ai_act_readiness.md](ai_act_readiness.md).

- **Class:** not high-risk for the stated purpose (aggregate statistics for analysts, nothing about individual patients). Transparency duties apply: users are told they are talking to an AI system.
- **Open point:** machine-readable marking of generated text (Art. 50(2)). As I read it, no transition period applies to this system, and whether its answers are in scope needs a legal advisor.
- **What would change the class:** supporting decisions about individual patients could make it medical-device software, so high-risk (obligations from 2 August 2028). Use by a public authority for care eligibility or emergency triage would be high-risk under Annex III (from 2 December 2027).
- **Real data:** health data are a special category under the GDPR. It would need a DPIA and either a paid tier with a data processing agreement or a local model.

## What I would not automate

- Any decision about an individual patient.
- Running a query nobody has read. Approval is enforced in code, but it only works if the approver understands SQL.
- Answers about very small groups, which can identify a person.

## Limits and next steps

Synthetic data, 25 questions, one model, one terminal user. Before a pilot: evaluate on the client's own questions, add a minimum group size, train approvers and log approvals, settle the data protection route, and have a lawyer check Art. 50(2).