---
title: Install Redis and Ollama on an Arm server
description: Install Redis 8, Ollama with the all-minilm:22m embedding model, and a Python virtual environment on an Ubuntu 24.04 Arm server.
weight: 3
layout: learningpathall
---

## Check the server and install base packages

Log in to your Ubuntu 24.04 Arm server and confirm the host architecture before installing anything. Redis and Ollama run as system services. The agent commands run in a Python virtual environment.

Check the architecture reported by the Linux kernel and by the package manager:

```bash
uname -m
dpkg --print-architecture
```

Confirm that `uname -m` prints `aarch64` and `dpkg --print-architecture` prints `arm64`.

Install the tools for adding the Redis repository and creating a Python virtual environment:

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl gpg python3-venv
```

## Install and verify Redis

Ubuntu 24.04 ships an older Redis package by default that doesn't bundle the search and JSON modules. The official Redis APT repository provides Redis 8 with both modules.

Download and convert the Redis signing key, make it readable by APT, and add the repository for Ubuntu 24.04 (`noble`):

```bash
curl -fsSL https://packages.redis.io/gpg | sudo gpg --dearmor --yes -o /usr/share/keyrings/redis-archive-keyring.gpg
sudo chmod 644 /usr/share/keyrings/redis-archive-keyring.gpg
echo "deb [arch=arm64 signed-by=/usr/share/keyrings/redis-archive-keyring.gpg] https://packages.redis.io/deb noble main" | sudo tee /etc/apt/sources.list.d/redis.list
```

Refresh the package lists to include the Redis repository, install Redis and its command-line tools, and start the Redis service:

```bash
sudo apt-get update
sudo apt-get install -y redis-server redis-tools
sudo systemctl start redis-server
```

Query the running Redis server for its version. Check that it responds to `PING`, and inspect its loaded modules and listening addresses:

```bash
redis-cli INFO server | grep '^redis_version:'
redis-cli PING
redis-cli MODULE LIST
redis-cli CONFIG GET bind
```

Confirm four details in the output:

- The `redis_version` line reports version 8 or later.
- `redis-cli PING` returns `PONG`.
- `redis-cli MODULE LIST` includes entries for `search` and `ReJSON`.
- `redis-cli CONFIG GET bind` lists only loopback addresses such as `127.0.0.1` and `::1`.

Keeping Redis bound to loopback ensures that the database accepts only local connections on your server.

## Install Ollama and pull the embedding model

Install Ollama by using its official Linux install script. On Ubuntu 24.04, the script installs the `arm64` binary, registers `ollama` as a `systemd` service, and starts it on `127.0.0.1:11434`:

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

Check that the Ollama service is running, and print the CLI version:

```bash
systemctl is-active ollama
ollama --version
```

The output is similar to:

```output
active
ollama version is 0.40.20
```

Pull the `all-minilm:22m` embedding model and confirm that Ollama lists it:

```bash
ollama pull all-minilm:22m
ollama list
```

The output is similar to:

```output
NAME              ID              SIZE     MODIFIED
all-minilm:22m    1b226e2802db    45 MB    Less than a second ago
```

The model converts short English text into 384-dimensional numeric vectors on the CPU without needing a GPU.

Send a sample sentence to the Ollama embedding API, and print the number of values that it returns:

```bash
curl -fsS http://127.0.0.1:11434/api/embed \
  -H 'Content-Type: application/json' \
  -d '{"model":"all-minilm:22m","input":"The build is ready for review."}' |
  python3 -c 'import json, sys; print(len(json.load(sys.stdin)["embeddings"][0]))'
```

Expect `384`, the number of values that the assistant needs for each embedding.

## Create the Python virtual environment

Create a working directory for your release assistant and switch to it. Create and activate a Python virtual environment, then install the `redis` client and `numpy` for optional benchmarking:

```bash
mkdir -p ~/redis-agent-memory
cd ~/redis-agent-memory
python3 -m venv .venv
source .venv/bin/activate
python -m pip install redis numpy
```

Import both packages and print their versions to verify the installation:

```bash
python -c "import redis, numpy; print(redis.__version__, numpy.__version__)"
```

The output is similar to:

```output
8.2.0 2.5.5
```

Keep this virtual environment active in your terminal while you build and test the assistant.

## What you've accomplished and what's next

You've installed and verified Redis 8 with the `search` and `ReJSON` modules. You've set up Ollama as a background service with `all-minilm:22m`, and prepared a Python virtual environment.

Next, you'll download the release assistant scripts, save a release handoff in Redis, and resume it in a new process.
