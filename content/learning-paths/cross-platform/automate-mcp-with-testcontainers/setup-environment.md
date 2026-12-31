---
title: Set up your testing environment
weight: 3

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Prerequisites for MCP testing with Docker and Python

Before you begin, ensure you have the following installed on your machine:

- Python 3.11 or later with the ability to create Python virtual environments
- Docker Engine or Docker Desktop with Buildx and a Linux Arm64 daemon
- Git
- A GitHub fork of [arm/mcp](https://github.com/arm/mcp) with Actions enabled for the CI exercise

If you're on Linux, you need the Python virtual environment package.

For Debian or Ubuntu, run:

```bash
sudo apt install -y python3-venv
```

Run these commands in Bash. On Windows, use an Arm64 WSL 2 distribution with Docker Desktop integration.

```bash
docker info --format '{{.OSType}}/{{.Architecture}}'
docker buildx version
```

Check for `linux/aarch64` or `linux/arm64` and a Buildx version. The architecture example checks the container against an Arm64 host.

## Clone the Arm MCP repository

Start from the Arm MCP Server 4.0.0 source tag. Clone the upstream repository to get the release tag. You’ll add your fork as a separate remote in the CI exercise.

```bash
git clone --branch v4.0.0 https://github.com/arm/mcp.git
cd mcp
git switch -c mcp-integration-tests
```

## Build the MCP server Docker image locally

Use `mcp-local/Dockerfile.local` from the repository root. It copies the server code and skills from your checkout, reuses the Python environment and knowledge base from the public release image, and rebuilds the keyword cache.

```bash
docker buildx build --pull \
  --file mcp-local/Dockerfile.local \
  --build-arg BASE_IMAGE=armlimited/arm-mcp:4.0.0 \
  --tag arm-mcp:tutorial \
  --load .
```

Check that Docker loaded the image for the expected platform.

```bash
docker image inspect arm-mcp:tutorial --format '{{.Os}}/{{.Architecture}}'
```

The expected output is:

```output
linux/arm64
```

{{% notice Note %}}
The full release build uses `mcp-local/Dockerfile` and requires access to private GitHub Container Registry images for dependencies and embeddings. The tutorial build works for server and skill changes that use the release dependencies. For dependency changes, see the [Arm MCP build instructions](https://github.com/arm/mcp/blob/main/CONTRIBUTING.md#building-with-changed-python-dependencies).
{{% /notice %}}

## Create a Python virtual environment

Create an isolated Python environment for your test dependencies:

```bash
python3 -m venv venv
source venv/bin/activate
```

## Install test dependencies

The test framework requires Pytest and Testcontainers. Install them with `pip`:

```bash
python -m pip install pytest==9.2.0 testcontainers==4.16.0
```

## Verify your setup

Run a quick verification to ensure everything is configured correctly:

```bash
python -c "from testcontainers.core.container import DockerContainer; print('Testcontainers ready')"
```

A successful import produces the following output. The next example checks Docker connectivity.

```output
Testcontainers ready
```

## Understanding the MCP test directory structure

Start with these files in [mcp-local/tests](https://github.com/arm/mcp/tree/main/mcp-local/tests):

- `constants.py` defines the initialization and knowledge base requests and expected source URLs.
- `test_mcp.py` starts the container, checks tool discovery and search results, and verifies that the server returns the same skill instructions through resources and prompts.

## What you've learned and what's next

In this section:
- You cloned the Arm MCP repository and built the server Docker image
- You set up a Python virtual environment with Pytest and Testcontainers
- You explored the test directory structure

In the next section, you'll run basic Testcontainers examples to understand how containers are managed programmatically.