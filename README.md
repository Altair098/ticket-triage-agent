# Agentic Support Ticket Triage

An agent pipeline that classifies inbound support tickets, retrieves relevant knowledge base
content, drafts a response, and routes the ticket to auto-resolution or human escalation based on
a confidence gate — with the goal of reducing time spent on manual first-touch triage rather than
just automating replies.

## Problem

Inbound support tickets sit unclassified for a variable amount of time before being routed to the
right team. Low-complexity tickets (password resets, plan questions, integration lookups) consume
roughly the same manual triage time as complex ones, because a human still has to read, classify,
and route every ticket before any of the actual resolution work happens. The constraint is at the
triage step, not at resolution capacity.

Before building anything, the relevant question is whether AI is the right intervention here at
all. It is, for a specific slice of the queue: categories where the correct answer is fully
determined by existing documentation (account access, general plan/policy questions) are
well-suited to retrieval-grounded automation with a confidence gate. Categories that require
account-specific judgment (billing disputes, live bugs, feature requests) are not, and this
pipeline does not attempt to auto-resolve them — it escalates them, but with classification and
retrieved context already attached, which removes the read-and-classify step from the human's
work without asking the model to make calls it isn't equipped to make.

## What this is and isn't

This is a working pipeline built and evaluated on a synthetic dataset, not a production
deployment against a live support desk. Honest limitations, stated up front:

- **Dataset**: the 46 base tickets are hand-authored to reflect realistic support queue phrasing
  and category distribution. Each is expanded into several phrasing variants (different openers
  and closers, e.g. "Hi, ..." vs. "Support request: ...") to reach 406 rows (324 train / 82 test),
  large enough that accuracy isn't a rounding artifact of a handful of examples. This is templated
  augmentation, not organic ticket diversity — it tests robustness to phrasing noise, not to
  genuinely novel ticket types. No live Zendesk export or Kaggle dataset was used, because the
  environment this was built in has no route to either at request time. The `n8n/` workflow shows
  the intended live integration (Zendesk REST API) with the actual API calls defined, ready to
  point at a real subdomain and credentials.
- **Baseline handling time**: the 4-minutes-per-ticket manual triage assumption is a stated
  assumption based on commonly cited support-ops benchmarks for first-touch triage of text tickets,
  not a measurement against this team's actual data. See `src/evaluate.py` for where it's used and
  how the reduction is calculated from it.

## Architecture

```
New ticket
    │
    ▼
Classify (category, urgency)
    │
    ├── not auto-resolvable (billing / technical / feature request)
    │       └── escalate with category + urgency pre-attached
    │
    └── auto-resolvable (account access / general inquiry)
            │
            ▼
        Retrieve (TF-IDF over knowledge base, top-2 docs)
            │
            ▼
        Draft response (grounded in retrieved docs only)
            │
            ▼
        Verify (confidence: is the draft actually supported by context?)
            │
            ├── confidence >= 0.7  → auto-resolve
            └── confidence <  0.7  → escalate with draft + context attached
```

This is a three-agent split (classifier, responder, verifier) rather than a single chained prompt.
The verifier is the guardrail: it checks the draft against retrieved context independently of the
agent that wrote the draft, so a fluent but ungrounded answer gets caught before it reaches a
customer. Auto-resolution is scoped to two categories only, on the reasoning that the cost of a
wrong auto-reply in "how do I add a team member" is low and recoverable, while it is not for
billing or account-suspension cases — that boundary is a deliberate risk decision, not a default.

`src/agents.py` calls a real LLM when a key is available and falls back to a deterministic
heuristic (keyword classifier, retrieval-score-based confidence) otherwise, so the pipeline is
fully runnable and testable without any account setup. Provider priority is `GEMINI_API_KEY` first
(Google AI Studio's free tier, no credit card required — get one at
[aistudio.google.com](https://aistudio.google.com)), then `ANTHROPIC_API_KEY` if set, then the
heuristic fallback. The interface is identical across all three paths. This project was evaluated
using `gemini-3.5-flash-lite`; Google's free-tier model availability shifts over time by account
age, so if a model name 404s, list what your key can access with a GET to
`https://generativelanguage.googleapis.com/v1beta/models` and update `GEMINI_MODEL` in
`src/agents.py` accordingly.

## Repository structure

```
data/
  generate_dataset.py       synthetic ticket generator (324 train / 82 test)
  tickets_train.csv
  tickets_test.csv
  knowledge_base/           17 markdown docs backing the RAG layer
src/
  retriever.py               TF-IDF retrieval over the knowledge base
  agents.py                   classify / draft / verify, Gemini + Anthropic + fallback
  pipeline.py                 orchestrates the full per-ticket flow
  evaluate.py                 accuracy, handling-time, and cost metrics
n8n/
  workflow.json                orchestration layer: webhook → classify → gate → Zendesk
results/
  pipeline_output.csv          per-ticket routing decisions (generated)
  evaluation_report.md         summary metrics (generated)
```

## Running it

```
pip install -r requirements.txt
cp .env.example .env        # optionally set GEMINI_API_KEY (free) or ANTHROPIC_API_KEY for live model calls
python3 data/generate_dataset.py
python3 src/pipeline.py
python3 src/evaluate.py
```

Without any API key, `pipeline.py` and `evaluate.py` still run end to end using the fallback logic
in `agents.py`.

## Results (synthetic test set, 82 tickets, live model: Gemini 3.5 Flash-Lite)

| Metric | Value |
|---|---|
| Classification accuracy | 79% |
| Auto-resolved | 17% of tickets |
| Escalated (with context pre-attached) | 83% of tickets |
| Handling time reduction vs. baseline | 56.4% |
| Estimated cost reduction vs. baseline | 56.2% |

For reference, a fallback (heuristic, no API key) run on the same 82 tickets scores 74% accuracy,
16% auto-resolved, 55.9% handling-time reduction, and 55.8% cost reduction — close to the live
numbers on this dataset because the keyword heuristic happens to work reasonably well on templated
phrasing; that gap would widen on more naturally varied, real-world tickets.

The handling-time reduction comes from two places, not one: tickets that clear the confidence gate
skip human triage almost entirely, and tickets that don't clear it are still escalated faster
because the human isn't starting from a blank ticket — they get category, urgency, and (where
applicable) a draft with its supporting context already attached.

Full numbers are in `results/evaluation_report.md` after running the pipeline; assumptions and
formulas are documented inline in `src/evaluate.py`.

## What I'd change for a production version

- Swap TF-IDF retrieval for an embedding-based vector store as the knowledge base grows past a
  few dozen documents; TF-IDF was a deliberate simplification for this scope, not a design choice
  I'd defend at scale.
- Track auto-resolve accuracy against actual customer follow-up (did the ticket reopen?), not just
  confidence at draft time, since confidence is a proxy and follow-up reopen rate is the real
  signal.
- Add per-category confidence thresholds instead of one global threshold — account access and
  general inquiry likely warrant different risk tolerances.
- Replace the assumed 4-minute baseline with a measured one from real ticket timestamps before
  citing the reduction number to anyone outside this project.
# ticket-triage-agent
