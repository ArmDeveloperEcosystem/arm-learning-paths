---
title: Validate resolution and escalation decisions
description: Verify the PayFlow recommendation and ShipTrack escalation, then measure Elasticsearch search time and end-to-end agent time.
weight: 8
layout: learningpathall
---

## Escalate a ticket without enough evidence

The PayFlow ticket had two sources supporting a fix. The ShipTrack 5.0 ticket reports GPS drift that the demonstration data doesn't explain. Run this scenario to check that the agent flags the evidence gap and prepares a handoff for another support engineer. Save the trace to `escalate.txt` so you can inspect both decisions together.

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

Confirm that both search tools ran. Review whether the handoff explains what the agent searched and what information the next engineer needs. Check that any cited IDs are real results and that the draft treats weak matches as leads requiring review.

Check the last decision line in each saved run and the last evidence line in the resolution run. The model can repeat these labels before its final response.

```bash
for run in resolve.txt escalate.txt; do
  grep -H '^Decision:' "$run" | tail -n 1
done
grep '^Evidence:' resolve.txt | tail -n 1
```

The output is similar to:

```output
resolve.txt:Decision: RESOLVE
escalate.txt:Decision: ESCALATE
Evidence: CASE-101, KB-201
```

Confirm that the final evidence line contains both `CASE-101` and `KB-201`.

## Observe search and end-to-end time

Measure two parts of the PayFlow workflow. The `search_ms` field shows how long each query took inside Elasticsearch. End-to-end time shows how long someone using the command-line agent waits for the run to finish. Use search-only mode to retrieve the individual search times without running the tool-calling model.

```bash
python agent.py --scenario resolve --search-only | jq '{case_search_ms: .similar_cases.search_ms, knowledge_search_ms: .knowledge_articles.search_ms}'
```

The output is similar to:

```output
{
  "case_search_ms": 12,
  "knowledge_search_ms": 5
}
```

Measure the complete agent run with the system `time` utility.

```bash
/usr/bin/time -f 'elapsed=%e seconds' python agent.py --scenario resolve >/dev/null
```

The output is similar to:

```output
elapsed=53.15 seconds
```

Treat these values as observations for your current system. End-to-end time also includes generating query embeddings, loading models, selecting tools, and drafting the response.

For a repeatable workload study, keep the ticket text, model tags, Elasticsearch version, CPU count, and service configuration unchanged. Run several warm iterations before recording percentiles.

## What you've accomplished

You used Elasticsearch on an Arm AGI CPU system to index resolved support cases and approved knowledge-base articles alongside their embeddings. The agent's two search tools used full-text search to find terms such as `PAY-504` and vector search to find similar symptoms described in different words. Product and version filters kept the results relevant to the ticket's release.

For PayFlow, the agent used the retrieved case and article to draft a recommendation with citations. For ShipTrack, the available evidence didn't support a fix, so the agent drafted a handoff describing what information was missing. You also measured the time Elasticsearch spent on retrieval separately from the full agent run.

## Extend the evidence available to the agent

Use the ShipTrack ticket to see what changes when you add evidence. In `seed.py`, add a synthetic resolved case and an approved article for ShipTrack 5.0 that describe the GPS drift symptom and support the same fix. Reload the demonstration indices and run the ShipTrack ticket in `--search-only` mode. Confirm that Elasticsearch returns the two new records. Then run the full agent and check whether its recommendation cites both IDs.

To test the release filter, change only the version in the ticket and repeat the search. The new case and article should disappear from the results even though the symptom is identical. You can also compare full-text, vector, and hybrid search on a reworded ticket to see which approach ranks the relevant evidence highest.
