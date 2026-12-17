---
title: Validate resolution and escalation decisions
description: Confirm that the support agent resolves an evidenced case, escalates an unsupported case, and reports useful timing boundaries.
weight: 8
layout: learningpathall
---

## Escalate a ticket without enough evidence

Run the ShipTrack scenario, which describes a new GPS drift symptom that isn't covered by the demonstration data:

```bash
python agent.py --scenario escalate | tee escalate.txt
```

The tool arguments can vary, but the final response should contain these fields:

```output
Decision: ESCALATE
Evidence searched: ...
Missing information: ...
Escalation summary: ...
```

Confirm that both search tools ran and that the response doesn't invent a case or article ID. The agent can mention weak results, but it must not present them as an approved fix.

Check the two saved decisions:

```bash
grep '^Decision:' resolve.txt escalate.txt
grep -E 'CASE-101|KB-201' resolve.txt
```

The expected decision lines are:

```output
resolve.txt:Decision: RESOLVE
escalate.txt:Decision: ESCALATE
```

The second command should find both `CASE-101` and `KB-201` in the supported response.

## Observe search and end-to-end time

Each tool result contains Elasticsearch's `search_ms` value. To see the search times without language-model generation, repeat the supported retrieval:

```bash
python agent.py --scenario resolve --search-only | jq '{case_search_ms: .similar_cases.search_ms, knowledge_search_ms: .knowledge_articles.search_ms}'
```

Measure the complete agent run with the shell's `time` command:

```bash
/usr/bin/time -f 'elapsed=%e seconds' python agent.py --scenario resolve >/dev/null
```

Treat these values as observations for your current system, not as cross-platform benchmark results. Elasticsearch's value covers server-side search. The elapsed time also includes two embedding requests, model loading, tool selection, and response generation.

For a repeatable workload study, keep the ticket text, model tags, Elasticsearch version, CPU count, and service configuration unchanged. Run several warm iterations before recording percentiles.

## What you've accomplished

You've built and validated a support triage agent on an Arm AGI CPU system. Elasticsearch combines exact terms, semantic similarity, and metadata filters for each tool call. The local model resolves a ticket only when a previous case and an approved article support the same action, and it escalates when that evidence is missing.
