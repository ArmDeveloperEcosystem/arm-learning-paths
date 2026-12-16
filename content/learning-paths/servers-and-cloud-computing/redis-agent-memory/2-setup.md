---
title: Install Redis and Ollama on an Arm server
description: Install Redis 8, Ollama with the all-minilm:22m embedding model, and a Python virtual environment on an Ubuntu 24.04 Arm server.
weight: 3
layout: learningpathall
---

## Check the server and install base packages

Log in to your Ubuntu 24.04 Arm server. The kernel page size determines which Redis installation steps to follow.

Check the kernel architecture, package architecture, and page size in bytes.

```bash
uname -m
dpkg --print-architecture
getconf PAGESIZE
```

Confirm that `uname -m` prints `aarch64` and `dpkg --print-architecture` prints `arm64`.

If `getconf PAGESIZE` prints `65536` (64 KB), use the source build below. For `4096` (4 KB), use the packaged Redis service. Both options use the same Redis repository for the Search and JSON modules.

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
sudo apt-get update
```

Follow only the section for your page size, then continue to [Verify Redis](#verify-redis).

### Install the Redis service on systems with 4 KB pages

Install Redis and its command-line tools, then start the service.

```bash
sudo apt-get install -y redis-server redis-tools
sudo systemctl start redis-server
```

### Build Redis from source on systems with 64 KB pages

Build Redis with `MALLOC=libc` to use the system memory allocator with 64 KB pages. This option runs Redis as a background process under your account. It uses the same version of Redis for the server and the prebuilt Search and JSON modules.

Install the build tools. Download and unpack the Redis 8.12.2 package in a dedicated directory to get the modules without installing the system service.

```bash
sudo apt-get install -y build-essential
mkdir -p ~/redis-build
cd ~/redis-build
apt download redis-server=6:8.12.2-1rl1~noble1
dpkg-deb -x redis-server_*.deb package
```

Download the matching source release and build only the server and command-line client. This local setup uses loopback connections with TLS disabled.

```bash
curl -fLO https://download.redis.io/releases/redis-8.12.2.tar.gz
tar -xzf redis-8.12.2.tar.gz
make -C redis-8.12.2/src -j "$(nproc)" MALLOC=libc BUILD_TLS=no \
    redis-server redis-cli
redis-8.12.2/src/redis-server --version
```

Confirm that the output includes `v=8.12.2` and `malloc=libc`.

Add the new binaries to your shell's `PATH` and start Redis with both modules. Use this block again to restart Redis after you stop it.

```bash
cd ~/redis-build
export PATH="$HOME/redis-build/redis-8.12.2/src:$PATH"
modules="$PWD/package/usr/lib/redis/modules"
redis-server --bind 127.0.0.1 --port 6379 --daemonize yes \
    --dir "$PWD" --logfile "$PWD/redis.log" --pidfile "$PWD/redis.pid" \
    --loadmodule "$modules/rejson.so" --loadmodule "$modules/redisearch.so"
```

Redis writes its log and process ID to `~/redis-build/redis.log` and `~/redis-build/redis.pid`. If you open a new shell, repeat the `export PATH` command so that `redis-cli` is available.

### Verify Redis

Query the running Redis server for its version. Check that it responds to `PING` and inspect its loaded modules and listening addresses:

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

Check that the Ollama service is running and print the CLI version:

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

Send a sample sentence to the Ollama embedding API and print the number of values that it returns:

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

You've installed and verified Redis 8 with the `search` and `ReJSON` modules. You've set up Ollama as a background service with `all-minilm:22m` and prepared a Python virtual environment.

Next, you'll download the release assistant scripts, save a release handoff in Redis, and resume it in a new process.
