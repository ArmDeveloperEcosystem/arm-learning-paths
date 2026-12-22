---
title: Prepare the Arm AGI CPU system
description: Verify the Arm AGI CPU environment and create a Python workspace for the Elasticsearch support agent.
weight: 3
layout: learningpathall
---

## Check the Arm AGI CPU system

You'll run Elasticsearch, both Ollama models, and the Python agent on the same system. Check the architecture and available capacity on the system. Install the Arm packages and leave room for the models and support indices.

Connect to the Ubuntu 24.04 system over Secure Shell (SSH). Confirm the kernel and package architectures:

```bash
uname -m
dpkg --print-architecture
```

The expected output is:

```output
aarch64
arm64
```

Check the available memory and storage:

```bash
free -h
df -h /
```

Continue when the system has at least 16 GB of random-access memory (RAM) and 20 GB of available storage. The two Ollama models use about 3 GB of storage. Elasticsearch also needs space for its packages and indices.

## Install the base packages

Install the utilities to verify Hypertext Transfer Protocol Secure (HTTPS) connections, download files, and add the Elastic package signing key. You'll also use `jq` to inspect JSON output and `python3-venv` to isolate the Python client dependencies:

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl gpg jq python3-venv
```

## Create the application workspace

Create a workspace for the three files that you'll use in this Learning Path:

```bash
mkdir -p ~/elastic-support-agent
cd ~/elastic-support-agent

BASE_URL=https://raw.githubusercontent.com/ArmDeveloperEcosystem/arm-learning-paths/main/content/learning-paths/servers-and-cloud-computing/elasticsearch-agentic-support/files
curl -fLO "$BASE_URL/requirements.txt"
curl -fLO "$BASE_URL/seed.py"
curl -fLO "$BASE_URL/agent.py"
```

You'll use `seed.py` to load the demonstration records and `agent.py` to run the triage workflow. The `requirements.txt` file pins the client versions that are used by both scripts.

Create and activate a virtual environment, then install the dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Print the client versions to confirm the environment:

```bash
python -c "from importlib.metadata import version; print(version('elasticsearch'), version('ollama'))"
```

The expected output is:

```output
9.6.2 0.6.5
```

Keep the virtual environment active for the remaining commands.

## What you've accomplished and what's next

You've verified the `aarch64` environment on your system, checked its capacity, and created the Python workspace.

Next, you'll set up Elasticsearch for local search and install the two Ollama models.
