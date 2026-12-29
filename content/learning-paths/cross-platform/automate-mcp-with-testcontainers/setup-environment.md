---
title: Set up your testing environment
weight: 3

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Prerequisites for MCP testing with Docker and Python

Before you begin, ensure you have the following installed on your machine:

- Python 3.11 or later with the ability to create Python virtual environments
- Docker Engine or Docker Desktop
- Git

If you're on Linux, you need the Python virtual environment package.

For Debian or Ubuntu, run:

```bash
sudo apt install -y python3-venv
```

You can verify Docker is running by executing:

```bash
docker info
```

The output shows your Docker configuration. If Docker isn't running, start the Docker daemon before proceeding.

## Clone the Arm MCP repository

The examples use Arm MCP Server 4.0.0. To reproduce the release build, clone the repository at the matching Git tag and create a local branch for your tests.

```bash
git clone --branch v4.0.0 https://github.com/arm/mcp.git
cd mcp
git switch -c mcp-integration-tests
```

## Build the MCP server Docker image locally

Build the server image from the repository root so the tests and bundled skills come from the same checkout.

```bash
docker buildx build --pull \
  --file mcp-local/Dockerfile \
  --tag arm-mcp:local \
  --load .
```

The following examples use `arm-mcp:local` for this build. You can also run the finished test against the published image by setting `MCP_IMAGE` to `armlimited/arm-mcp:4.0.0`.

To verify the image was created successfully:

```bash
docker images arm-mcp
```

The output is similar to:

```output
REPOSITORY   TAG       IMAGE ID       CREATED         SIZE
arm-mcp      local    a1b2c3d4e5f6   2 minutes ago   3.3GB
```

## Create a Python virtual environment

Create an isolated Python environment for your test dependencies:

```bash
python3 -m venv venv
source venv/bin/activate
```

On Windows, activate the environment using:

```bash
venv\Scripts\activate
```

## Install test dependencies

The test framework requires Pytest and Testcontainers. Install them with `pip`:

```bash
pip install pytest testcontainers
```

## Verify your setup

Run a quick verification to ensure everything is configured correctly:

```bash
python -c "from testcontainers.core.container import DockerContainer; print('Testcontainers ready')"
```

The output confirms Testcontainers can interact with Docker:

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