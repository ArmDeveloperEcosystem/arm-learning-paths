---
title: Blaxel Sandbox API
description: Build the Blaxel Sandbox API on Arm Linux and run it in a local Python container.
minutes_to_complete: 30
official_docs: https://github.com/blaxel-ai/sandbox
author: Andrew Pickard
test_images:
test_maintenance: false
weight: 1
tool_install: true
multi_install: false
multitool_install_part: false
layout: installtoolsall
---

Blaxel provides isolated Linux sandboxes for AI agents and generated code. Build the Blaxel Sandbox API on Arm Linux and run it in a local Python container.

## Before you begin

Use a fresh Ubuntu 24.04 Arm64 system with Bash, sudo access and outbound HTTPS. Run the commands as the same user throughout.
Install core packages:

```bash
sudo apt-get update
sudo apt-get install -y git curl ca-certificates coreutils
```

## Install Docker Engine

If Docker isn't already installed, follow the [Docker Engine install guide](/install-guides/docker/docker-engine/):

```bash
curl -fsSL get.docker.com -o get-docker.sh && sh get-docker.sh
sudo usermod -aG docker "$USER"
newgrp docker
```

Verify docker installation:

```bash
docker version --format 'Docker Engine {{.Server.Version}}'
docker compose version
docker buildx version
```

The output is similar to:

```output
Docker Engine 29.10.2
Docker Compose version v5.8.1
github.com/docker/buildx v0.39.1 334b63fe2bb0f0e89a8fd067704a0d113f57ec25
```

## Build the sandbox image

You can optionally set PROJECT_ROOT to specify the installation directory. Leaving it unset defaults to your home directory.

```bash
# Choose a workspace for the source and Docker build context.
export PROJECT_ROOT="${PROJECT_ROOT:-$HOME}"
ctx="$PROJECT_ROOT/blaxel-sandbox/local-arm64"
mkdir -p "$ctx"
if [ ! -s "$ctx/Dockerfile" ]; then
  cat > "$ctx/Dockerfile" <<'DOCKERFILE'
FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       git curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY sandbox-api /usr/local/bin/sandbox-api

RUN chmod +x /usr/local/bin/sandbox-api \
    && mkdir -p /workspace

WORKDIR /workspace

ENV HOME=/workspace

EXPOSE 8080

ENTRYPOINT ["/usr/local/bin/sandbox-api"]
DOCKERFILE
fi
```

## Build the sandbox-api binary:

```bash
(
  set -e
  docker info >/dev/null
  src="$PROJECT_ROOT/blaxel-sandbox/upstream"
  if [ ! -d "$src/.git" ]; then
    git clone https://github.com/blaxel-ai/sandbox.git "$src"
  fi
  stage=$(mktemp -d)
  docker buildx build --platform linux/arm64 -f "$src/sandbox-api/Dockerfile" \
    --output "type=local,dest=$stage" "$src/sandbox-api"
  install -m 0755 "$stage/sandbox-api" "$ctx/sandbox-api"
)
```

## Build the Python image

Docker reads the Dockerfile and copies the binary from the directory named by `ctx`.

```bash
ls -l "$ctx/Dockerfile" "$ctx/sandbox-api" >/dev/null && \
docker build --platform linux/arm64 -t blaxel-python-arm64:local "$ctx"
```

## Verify the installation

Start the API on loopback and check the guest architecture.

```bash
docker run -d --name blaxel-test -p 127.0.0.1:8080:8080 blaxel-python-arm64:local
docker exec blaxel-test uname -m
```

Expected output:

```bash
aarch64
```

Access the filesystem and review the service startup logs.

```bash
curl -fsS --retry 10 --retry-connrefused http://127.0.0.1:8080/filesystem/~
docker logs blaxel-test
```

Terminate the sandbox.

```bash
docker rm -f blaxel-test
```
