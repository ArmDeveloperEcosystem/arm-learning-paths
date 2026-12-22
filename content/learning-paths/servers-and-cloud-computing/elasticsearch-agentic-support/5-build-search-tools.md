---
title: Inspect and test Elasticsearch hybrid search tools
description: Test the supplied Elasticsearch search tools and verify that they retrieve the PayFlow case and article before the model drafts a response.
weight: 6
layout: learningpathall
---

## Combine exact and semantic retrieval

Now that the records are indexed, inspect the supplied Python tools to see how they find relevant evidence for a ticket. Then, run the searches directly to check the records that Elasticsearch returns before you introduce the model triage response.

Open `agent.py` and locate the `hybrid_search()` function. It generates an embedding for the current ticket. It then sends a full-text query and a k-nearest neighbor (kNN) query in the same Elasticsearch request.

The full-text branch boosts title matches and can find identifiers such as `PAY-504`. The kNN branch finds descriptions with similar meaning, even when they use different words. Elasticsearch combines the scores from both branches, while the filter restricts results to the requested product and version.

Both tools use the same request structure. The following example shows the text fields for a resolved case:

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

- `search_similar_cases()` filters by `product`, `version`, and resolved status.
- `search_knowledge_base()` filters by `product` and supported `versions`.

Their docstrings describe the tools and arguments to Ollama. The `qwen3:4b` model uses those descriptions to form each tool call.

## Test the searches without the agent

The PayFlow ticket gives you a known case and article to look for. Run retrieval on its own so that you can check Elasticsearch results independently of the model recommendation.

Use the `--search-only` option to run both tools for the supported PayFlow ticket:

```bash
python agent.py --scenario resolve --search-only | tee payflow-search.json
```

Inspect the source identifiers that are returned by Elasticsearch:

```bash
jq '{cases: [.similar_cases.results[].case_id], articles: [.knowledge_articles.results[].article_id]}' \
  payflow-search.json
```

The output includes the evidence pair that's used by the supported resolution:

```output
{
  "cases": ["CASE-101", "CASE-102", "CASE-108"],
  "articles": ["KB-201", "KB-202"]
}
```

The order of the lower-ranked results can vary. Confirm that `CASE-101` and `KB-201` appear and that every result has `product` set to `PayFlow` and includes version `3.2`. The JSON also contains `search_ms`, which is the Elasticsearch server-side time for each request. It doesn't include embedding or language-model time.

## What you've accomplished and what's next

You've inspected the hybrid request and verified that the tools return product and version-specific evidence.

Next, you'll let the local model select these tools and make the triage decision.
