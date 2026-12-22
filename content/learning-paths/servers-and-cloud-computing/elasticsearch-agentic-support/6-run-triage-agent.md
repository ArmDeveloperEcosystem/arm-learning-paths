---
title: Run the Elasticsearch support agent
description: Run the local tool-calling agent and trace how it gathers Elasticsearch evidence for a supported ticket.
weight: 7
layout: learningpathall
---

## Resolve a supported ticket

You've checked that Elasticsearch returns a case and an article for the PayFlow 3.2 checkout timeout. Now, run the full agent. Check whether the model calls both tools and cites those records in its draft recommendation. Save the trace to `resolve.txt` so you can compare it with the escalation run later:

```bash
python agent.py --scenario resolve | tee resolve.txt
```

The application prints each tool call before the final response. The trace is similar to:

```output
Ticket: Product: PayFlow; Version: 3.2; Checkout requests fail with PAY-504 after the upgrade. Increasing the client retry count did not help.

[tool] search_similar_cases(query='PAY-504 checkout requests fail after upgrade; retries do not help', product='PayFlow', version='3.2')
[tool] search_knowledge_base(query='PAY-504 checkout timeout configuration for PayFlow 3.2', product='PayFlow', version='3.2')

Decision: RESOLVE
Evidence: CASE-101 and KB-201
Likely cause: ...
Recommended action: ...
Customer response: ...
```

The wording of the query and response might vary. Confirm the following stable properties:

- Both search tools run
- The case evidence includes `CASE-101`
- The knowledge evidence includes `KB-201`
- The final decision is `RESOLVE`
- The response doesn't claim that it changed a customer system

The tool-calling loop appends every Elasticsearch result to the model conversation. The model can call another tool or produce the final response. A guard prevents it from finishing before it has called both evidence tools.

## Triage your own ticket

Use `--ticket` to try your own wording for a support request. Keep the product and version labels so the search tools can filter to the right release. 

The following PayFlow example describes the same checkout symptom and leaves the upgrade history open:

```bash
python agent.py --ticket "Product: PayFlow; Version: 3.2; PAY-504 appears during checkout and retries do not help."
```

The following excerpt shows the decision, evidence IDs, and recommended action from one run:

```output
Decision: RESOLVE
Evidence: CASE-101, KB-201
Recommended action: Set payment_gateway_timeout_ms to 10000 in server configuration, restart PayFlow API service, and verify with one test checkout
```

Use the evidence IDs to check the recommendation against the indexed records:

- `CASE-101` describes a resolved PayFlow 3.2 checkout timeout. Increasing client retries didn't help. The case records that setting `payment_gateway_timeout_ms` to `10000` and restarting the application programming interface (API) service resolved the issue.
- `KB-201` explains that a 3.1-to-3.2 migration can leave `payment_gateway_timeout_ms` at `3000`. It recommends setting `payment_gateway_timeout_ms` to `10000`, restarting the API service, and running one test checkout.

The ticket gives the version but leaves the upgrade history unspecified. Treat the migration as a possible cause and check the current timeout value. The agent recommends steps for an operator to take. Flag customer-facing wording such as “We've resolved PAY-504 timeouts” if the change and test checkout are still pending.

The demonstration indices contain only a small synthetic dataset. A ticket for another product should normally be escalated rather than answered from general model knowledge.

## What you've accomplished and what's next

You've run a local agent that selected both Elasticsearch tools and drafted a recommendation. You can check the recommendation against the cited records.

Next, you'll test the escalation boundary and inspect the timing data of the workflow.
