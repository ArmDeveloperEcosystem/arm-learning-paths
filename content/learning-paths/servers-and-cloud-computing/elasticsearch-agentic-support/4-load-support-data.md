---
title: Index support cases and knowledge articles
description: Create Elasticsearch mappings and load vectorized support cases and knowledge-base articles for hybrid retrieval.
weight: 5
layout: learningpathall
---

## Review the support data model

After installing Elasticsearch and Ollama, load the support cases and create index mappings. 

Give the agent two sources that it can compare before recommending a fix. The synthetic support dataset separates previous outcomes from approved guidance. The data loader creates two Elasticsearch indices:

- `support-cases` stores resolved ticket descriptions and their resolutions
- `knowledge-base` stores approved troubleshooting procedures

The loader uses `all-minilm:22m` to turn document text into numeric representations called embeddings for similarity search. Both mappings store 384-dimensional embeddings in a `dense_vector` field. Other fields support full-text search and filters for product and version.

## Create and populate the indices

Run the loader, then verify that Elasticsearch has the expected number of records in each index and the intended vector mapping. These checks establish that the data is ready before you test retrieval.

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

You've loaded a repeatable set of synthetic cases and articles and verified the document counts and vector mapping.

Next, you'll inspect how the Python tools combine exact and semantic retrieval.
