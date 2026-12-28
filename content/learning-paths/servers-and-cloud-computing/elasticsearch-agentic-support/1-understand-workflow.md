---
title: Understand the support triage workflow with Elasticsearch
description: Learn how Elasticsearch retrieves support evidence for a local AI agent on an Arm AGI CPU system.
weight: 2
layout: learningpathall
---

## What Elasticsearch is

Elasticsearch is a search and analytics engine that stores JSON documents in searchable collections called indices. A document can hold text, structured fields, and a vector representation of the text. Elasticsearch can match words or error codes with full-text search and find records with similar meaning through vector search. Hybrid search combines the two, and filters restrict which records are eligible. For more information, see the [Elasticsearch search overview](https://www.elastic.co/docs/solutions/search).

## Use case: triage customer support tickets

You'll use an Elasticsearch-backed agent to triage two customer support tickets. You'll check whether the evidence supports a fix or calls for escalation.

Assume that you're a support engineer. You need to decide whether the evidence supports recommending a fix or whether another engineer needs to investigate. A past case shows what worked before. An approved knowledge-base article tells you which action is supported for the product and release in the ticket. You'll test both outcomes with synthetic tickets for two fictional products called PayFlow and ShipTrack. PayFlow is used to purchase items, while ShipTrack is used to track shipments. 

A PayFlow 3.2 customer reports that checkout fails with `PAY-504` even after increasing client retries. You'll check whether the agent cites a resolved case and an approved article that support the same fix. 

A ShipTrack 5.0 customer reports GPS drift. The support data has no approved fix for that symptom. You'll check that the agent drafts a handoff that lists what it searched and what information is missing.

## How Elasticsearch supports local triage on Arm

You'll run Elasticsearch, Ollama, and the Python agent on an Arm AGI CPU system that runs Ubuntu 24.04. Elasticsearch runs as a single local node with separate indices for resolved cases and approved articles. It retrieves the evidence the agent cites, combining terms such as `PAY-504` with vector similarity and product and version filters.

Ollama serves two local models. `all-minilm:22m` converts documents and queries into 384-dimensional numeric representations called embeddings. Elasticsearch stores and compares those embeddings during vector search. `qwen3:4b` selects the search tools and uses the retrieved records to draft the triage response.

You'll run the searches on their own first to see which records Elasticsearch returns. Then, you'll run the full workflow to check how the agent uses those records in its recommendation or escalation. You'll measure Elasticsearch search time and full agent time separately.

## How the agent finds and compares the two sources

The agent takes a ticket with a product, a version, and a description of the symptoms. It calls `search_similar_cases()` to find what worked on previous tickets and `search_knowledge_base()` to check the approved guidance.

Both tools use hybrid search in Elasticsearch. A full-text `multi_match` query picks up terms such as `PAY-504`. A k-nearest neighbor (kNN) query matches similar symptoms when customers describe them in different words. Product and version filters keep both searches focused on the release in the ticket.

The following flowchart shows how the Ollama model calls the two Python tools:

```text
New ticket
    |
    v
Ollama tool-calling model
    |
    +--> search_similar_cases() ----+
    |                               |
    +--> search_knowledge_base() ---+--> Elasticsearch
    |
    v
RESOLVE with case and article IDs
or
ESCALATE with missing information
```

The tools query Elasticsearch and pass the evidence back to the model, which drafts a recommendation or an escalation for review.

The application asks the model to return `RESOLVE` when a resolved case and an approved article support the same fix for the product version. When the evidence is missing or conflicting, it asks for `ESCALATE` and a summary of the missing information. You'll check the decision and its evidence before using the draft response.

## What you've learned and what's next

You've learned how Elasticsearch finds release-specific support evidence in the Learning Path workflow. You've seen how the local agent uses the evidence to draft a recommendation or escalation for review.

Next, you'll prepare the Arm AGI CPU system and download the application files.
