---
title: Build Elasticsearch hybrid search tools
description: Examine and test the hybrid case and knowledge searches that the language model can invoke as agent tools.
weight: 6
layout: learningpathall
---

## Combine exact and semantic retrieval

Open `agent.py` and locate the `hybrid_search()` function. It generates an embedding for the current ticket, then sends a full-text query and a kNN query in the same Elasticsearch request.

The full-text branch boosts title matches and can find identifiers such as `PAY-504`. The kNN branch finds descriptions with similar meaning, even when they use different words. Elasticsearch combines the scores from both branches, while the filter restricts results to the requested product and version.

The central request has this shape:

```python
response = es.search(
    index=index,
    query={
        "bool": {
            "must": {
                "multi_match": {
                    "query": query_text,
                    "fields": ["title^3", "content", "resolution^2"],
                }
            },
            "filter": filters,
        }
    },
    knn={
        "field": "content_embedding",
        "query_vector": embed_text(query_text),
        "k": 5,
        "num_candidates": 50,
        "filter": {"bool": {"filter": filters}},
    },
    size=3,
    source_excludes=["content_embedding"],
)
```

The two agent tools add their own metadata filters:

- `search_similar_cases()` filters by `product`, `version`, and resolved status
- `search_knowledge_base()` filters by `product` and supported `versions`

Their docstrings describe the tools and arguments to Ollama. The `qwen3:4b` model uses those descriptions to form each tool call.

## Test the searches without the agent

Use the `--search-only` option to run both tools for the supported PayFlow ticket:

```bash
python agent.py --scenario resolve --search-only | tee payflow-search.json
```

Inspect the source identifiers returned by Elasticsearch:

```bash
jq '{cases: [.similar_cases.results[].case_id], articles: [.knowledge_articles.results[].article_id]}' \
  payflow-search.json
```

The output includes the evidence pair used by the supported resolution:

```output
{
  "cases": ["CASE-101", "CASE-102", "CASE-108"],
  "articles": ["KB-201", "KB-202"]
}
```

The order of the lower-ranked results can vary. Confirm that `CASE-101` and `KB-201` appear and that every result has `product` set to `PayFlow` and includes version `3.2`. The JSON also contains `search_ms`, which is Elasticsearch's server-side time for each request. It doesn't include embedding or language-model time.

## What you've accomplished and what's next

You've inspected the hybrid request and verified that the tools return product- and version-specific evidence.

Next, you'll let the local model select these tools and make the triage decision.
