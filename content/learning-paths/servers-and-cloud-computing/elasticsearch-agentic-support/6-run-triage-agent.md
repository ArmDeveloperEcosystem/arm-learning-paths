---
title: Run the Elasticsearch support agent
description: Run the local tool-calling agent and trace how it gathers Elasticsearch evidence for a supported ticket.
weight: 7
layout: learningpathall
---

## Resolve a supported ticket

Run the supplied PayFlow scenario:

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

The wording of the query and response can vary. Confirm these stable properties:

- Both search tools run
- The case evidence includes `CASE-101`
- The knowledge evidence includes `KB-201`
- The final decision is `RESOLVE`
- The response doesn't claim that it changed a customer system

The tool-calling loop appends every Elasticsearch result to the model conversation. The model can call another tool or produce the final response. A guard prevents it from finishing before it has called both evidence tools.

## Triage your own ticket

Pass a ticket directly with `--ticket`. Include the product and version so Elasticsearch can apply the metadata filters:

```bash
python agent.py --ticket "Product: PayFlow; Version: 3.2; PAY-504 appears during checkout and retries do not help."
```

The demonstration indices contain only a small synthetic dataset. A ticket for another product should normally be escalated rather than answered from general model knowledge.

## What you've accomplished and what's next

You've run a local agent that selected two Elasticsearch tools and produced a resolution with traceable evidence.

Next, you'll test the escalation boundary and inspect the workflow's timing data.
