---
title: Understand the support triage workflow
description: Learn how the support agent combines exact, semantic, and filtered Elasticsearch searches before it resolves or escalates a ticket.
weight: 2
layout: learningpathall
---

## Understand the support triage workflow

The agent receives a ticket that contains a product, version, error message, and description. It doesn't answer from the language model's internal knowledge. Instead, it gathers evidence by calling two Python tools:

- `search_similar_cases()` searches previously resolved tickets
- `search_knowledge_base()` searches approved troubleshooting articles

Each tool combines two retrieval methods in one Elasticsearch request. A `multi_match` query finds exact terms such as `PAY-504`, while a k-nearest neighbor (kNN) query finds semantically similar descriptions. Product and version filters keep both result sets within the ticket's release context.

The following flow keeps the decision traceable:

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

The agent can return `RESOLVE` only when a resolved case and a knowledge-base article support the same fix for the product version. This rule limits unsupported suggestions and gives a support engineer two sources to inspect. If either source is absent or conflicts with the other, the agent returns `ESCALATE`.

The sample application uses these local models:

- `all-minilm:22m` creates 384-dimensional embeddings for documents and queries
- `qwen3:4b` selects tools and writes the final triage response

Elasticsearch remains the system of record. Ollama provides local inference, but the language model doesn't store the support knowledge.

## What you've learned and what's next

You've learned how exact search, vector search, metadata filters, and tool calling contribute to one support decision.

Next, you'll prepare the Arm AGI CPU system and download the application files.
