---
title: Install Elasticsearch and Ollama on Arm AGI
description: Install a loopback-only Elasticsearch service and local embedding and tool-calling models on the Arm AGI CPU system.
weight: 4
layout: learningpathall
---

## Install Elasticsearch for local development

Add the Elastic signing key and the Elasticsearch 9.x package repository:

```bash
curl -fsSL https://artifacts.elastic.co/GPG-KEY-elasticsearch |
  sudo gpg --dearmor --yes -o /usr/share/keyrings/elasticsearch-keyring.gpg

echo "deb [signed-by=/usr/share/keyrings/elasticsearch-keyring.gpg] https://artifacts.elastic.co/packages/9.x/apt stable main" |
  sudo tee /etc/apt/sources.list.d/elastic-9.x.list

sudo apt-get update
sudo apt-get install -y elasticsearch=9.6.0
```

Configure a single node that listens only on the loopback interface. Remove any existing values for these settings before appending the development configuration:

```bash
sudo sed -i -E '/^(discovery\.type|network\.host|xpack\.security\.enabled):/d' \
  /etc/elasticsearch/elasticsearch.yml

sudo tee -a /etc/elasticsearch/elasticsearch.yml >/dev/null <<'EOF'

# Local Learning Path configuration
discovery.type: single-node
network.host: 127.0.0.1
xpack.security.enabled: false
EOF
```

{{% notice Warning %}}
This configuration disables Elasticsearch authentication for a local learning environment. Keep port `9200` bound to `127.0.0.1`. Don't use this configuration for a shared or production system.
{{% /notice %}}

Start Elasticsearch and configure it to start after a reboot:

```bash
sudo systemctl enable --now elasticsearch
```

Wait for the service to become available, then request its version and cluster health:

```bash
until curl -fsS http://127.0.0.1:9200 >/dev/null; do sleep 2; done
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

Install Ollama with its official Linux installation script:

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

Confirm that the service is active and listens only on its default loopback address:

```bash
systemctl is-active ollama
ss -ltn | grep '127.0.0.1:11434'
```

Pull the embedding model and the tool-calling model:

```bash
ollama pull all-minilm:22m
ollama pull qwen3:4b
ollama list
```

The model list should contain both names. Confirm that the embedding model returns 384 values:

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
