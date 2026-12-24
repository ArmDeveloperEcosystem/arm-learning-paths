---
title: Validate resolution and escalation decisions
description: Verify the PayFlow recommendation and ShipTrack escalation, then measure Elasticsearch search time and end-to-end agent time.
weight: 8
layout: learningpathall
---

## Escalate a ticket without enough evidence

The PayFlow ticket had two sources supporting a fix. The ShipTrack 5.0 ticket reports GPS drift that the support data doesn't explain, requiring escalation.

Run the following scenario to check that the agent flags the evidence gap and prepares a handoff for another support engineer. Save the trace to `escalate.txt` so that you can inspect both decisions together:

```bash
python agent.py --scenario escalate | tee escalate.txt
```

The tool arguments might vary, but the final response should contain the following fields:

```output
Decision: ESCALATE
Evidence searched: ...
Missing information: ...
Escalation summary: ...
```

Confirm that both search tools ran. Review whether the handoff describes what the agent searched and what information the next engineer needs. Check that any cited IDs are real results and that the draft treats weak matches as leads that require review.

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

Measure two parts of the PayFlow workflow. Use search-only mode to retrieve the individual search times without running the tool-calling model:

```bash
python agent.py --scenario resolve --search-only | jq '{case_search_ms: .similar_cases.search_ms, knowledge_search_ms: .knowledge_articles.search_ms}'
```

The `search_ms` field shows how long each query took inside Elasticsearch. End-to-end time shows how long you wait for the command-line agent to finish.

The output is similar to:

```output
{
  "case_search_ms": 12,
  "knowledge_search_ms": 5
}
```

Measure the complete agent run with the system `time` utility:

```bash
/usr/bin/time -f 'elapsed=%e seconds' python agent.py --scenario resolve >/dev/null
```

The output is similar to:

```output
elapsed=53.15 seconds
```

Treat these values as observations for your current system. End-to-end time also includes generating query embeddings, loading models, selecting tools, and drafting the response.

For a repeatable workload study, keep the following details unchanged:

- Ticket text
- Model tags
- Elasticsearch version
- CPU count
- Service configuration 

Run several warm iterations before recording percentiles.

## What you've accomplished

You've verified the PayFlow recommendation and ShipTrack escalation. For PayFlow, the agent used the retrieved case and article to draft a recommendation with citations. For ShipTrack, the available evidence didn't support a fix. The agent therefore drafted a handoff describing what information was missing.

You've also measured the time that Elasticsearch spent on retrieval separately from the full agent run.

To extend the agent, add a synthetic resolved case and an approved article for ShipTrack 5.0 to `seed.py`. Reload the indices and check that Elasticsearch retrieves both records. Check whether the agent recommendation cites both IDs. Then, change only the ticket version to test the release filter. You can also reword the ticket to compare full-text, vector, and hybrid search.


