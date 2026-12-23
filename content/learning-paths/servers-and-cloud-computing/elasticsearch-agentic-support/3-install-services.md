---
title: Install Elasticsearch and Ollama
description: Install a loopback-only Elasticsearch service and local embedding and tool-calling models on the Arm AGI CPU system.
weight: 4
layout: learningpathall
---

## Install Elasticsearch for local development

After preparing your Arm AGI CPU system, install Elasticsearch. 

Elasticsearch stores the resolved cases and approved articles that the agent will cite. Set up a single node on the Arm AGI CPU system. Then, check its version and health before loading the support records.

Add the Elastic signing key and the Elasticsearch 9.x package repository:

```bash
curl -fsSL https://artifacts.elastic.co/GPG-KEY-elasticsearch |
  sudo gpg --dearmor --yes -o /usr/share/keyrings/elasticsearch-keyring.gpg

echo "deb [signed-by=/usr/share/keyrings/elasticsearch-keyring.gpg] https://artifacts.elastic.co/packages/9.x/apt stable main" |
  sudo tee /etc/apt/sources.list.d/elastic-9.x.list

sudo apt-get update
sudo apt-get install -y elasticsearch=9.6.0
```

Open the Elasticsearch configuration file to set up a single node for local development.

```bash
sudoedit /etc/elasticsearch/elasticsearch.yml
```

Remove any active `cluster.initial_master_nodes` entry, including its list if it spans multiple lines. Elasticsearch rejects this setting when `discovery.type` is `single-node`.

Set the following values, updating existing entries in place and adding any that are missing. Set `http.host` explicitly because the package configuration can set it to `0.0.0.0`, which overrides `network.host` for HTTP traffic:

```yaml
discovery.type: single-node
network.host: 127.0.0.1
http.host: 127.0.0.1
xpack.security.enabled: false
```

Save and close the file.

{{% notice Warning %}}
This configuration disables Elasticsearch authentication for a local learning environment. Keep port `9200` bound to `127.0.0.1`. Don't use this configuration for a shared or production system.
{{% /notice %}}

Start Elasticsearch and configure it to start after a reboot:

```bash
sudo systemctl enable --now elasticsearch
```

Check the HTTP listener:

```bash
sudo ss -ltnp 'sport = :9200'
```

The local address should be `127.0.0.1:9200`. 

Request the Elasticsearch version and cluster health:

```bash
curl -fsS http://127.0.0.1:9200 | jq '{version: .version.number}'
curl -fsS http://127.0.0.1:9200/_cluster/health | jq '{status, number_of_nodes}'
```

The output is similar to:

```output
{
  "version": "9.6.0"
}
{
  "status": "green",
  "number_of_nodes": 1
}
```

## Install Ollama and the local models

After installing Elasticsearch, install Ollama. 

The agent uses Ollama to run both models on the same Arm AGI CPU system as Elasticsearch.

Run the official Ollama Linux installer:

```bash
curl -fsSL https://ollama.com/install.sh | sh
```
On the Arm AGI CPU system, it installs the arm64 build and starts Ollama as a `systemd` service.

Confirm that the service is active and that its default loopback address has a listener:

```bash
systemctl is-active ollama
ss -ltn | grep '127.0.0.1:11434'
```

The output is similar to:

```output
active
LISTEN 0      4096            127.0.0.1:11434      0.0.0.0:*
```

Pull `all-minilm:22m` and `qwen3:4b`: 

```bash
ollama pull all-minilm:22m
ollama pull qwen3:4b
ollama list
```

`all-minilm:22m` is used to turn document text into numeric representations for similarity search. These representations are called embeddings. `qwen3:4b` is used to select search tools and draft the triage response. 

Confirm that `all-minilm:22m` and `qwen3:4b` both appear in the `NAME` column of the list output. 

Check that the embedding model returns 384 values so that its vectors will match the Elasticsearch mapping that you'll create:

```bash
curl -fsS http://127.0.0.1:11434/api/embed \
  -H 'Content-Type: application/json' \
  -d '{"model":"all-minilm:22m","input":"PAY-504 checkout timeout"}' |
  jq '.embeddings[0] | length'
```

The expected output is:

```output
384
```

## What you've accomplished and what's next

You've installed a loopback-only Elasticsearch node and two local Ollama models. Both services are ready for the Python application.

Next, you'll create the index mappings and load the support dataset.
