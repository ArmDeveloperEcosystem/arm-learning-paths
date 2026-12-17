---
title: Index support cases and knowledge articles
description: Create Elasticsearch mappings and load vectorized support cases and knowledge-base articles for hybrid retrieval.
weight: 5
layout: learningpathall
---

## Review the support data model

The data loader creates two Elasticsearch indices:

- `support-cases` stores resolved ticket descriptions and their resolutions
- `knowledge-base` stores approved troubleshooting procedures

Both mappings contain a `dense_vector` field with 384 dimensions. The remaining fields support exact text search and product-version filters. The loader sends each document's combined title and body to `all-minilm:22m`, then stores the returned vector with the source document.

## Create and populate the indices

Return to the application directory and activate its virtual environment if needed:

```bash
cd ~/elastic-support-agent
source .venv/bin/activate
```

Run the data loader:

```bash
python seed.py
```

The expected output is:

```output
Connected to Elasticsearch 9.6.0
Embedding 8 resolved cases and 5 knowledge articles
Indexed 8 documents into support-cases
Indexed 5 documents into knowledge-base
Dataset ready
```

{{% notice Note %}}
Running `seed.py` again replaces only the two demonstration indices. This makes every run start from the same dataset.
{{% /notice %}}

Ask Elasticsearch for the document counts:

```bash
curl -fsS http://127.0.0.1:9200/support-cases/_count | jq '.count'
curl -fsS http://127.0.0.1:9200/knowledge-base/_count | jq '.count'
```

The expected output is:

```output
8
5
```

Inspect the mapping for the vector field:

```bash
curl -fsS http://127.0.0.1:9200/support-cases/_mapping |
  jq '.["support-cases"].mappings.properties.content_embedding'
```

The expected output includes the vector dimensions and similarity function:

```output
{
  "type": "dense_vector",
  "dims": 384,
  "index": true,
  "similarity": "cosine"
}
```

## What you've accomplished and what's next

You've created two filtered vector-search indices and loaded a deterministic support dataset.

Next, you'll inspect how the Python tools combine exact and semantic retrieval.
