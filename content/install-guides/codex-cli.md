---
title: Codex CLI

author: Joe Stech
minutes_to_complete: 10
description: Install Codex CLI on Arm Linux (aarch64) and macOS to use OpenAI's terminal-based coding agent for natural language code generation and codebase exploration.
official_docs: https://developers.openai.com/codex/cli/

test_maintenance: true
test_images:
- ubuntu:latest

layout: installtoolsall
multi_install: false
multitool_install_part: false
tool_install: true
weight: 1
---

Codex CLI is a local, terminal-based coding agent from OpenAI that helps developers explore codebases, generate changes, and run commands using natural language. It’s useful for tasks such as understanding unfamiliar projects, refactoring code, and accelerating development workflows directly from the command line.

Codex CLI supports multiple operating systems, including Arm-based Linux distributions and macOS. By integrating AI assistance directly into command-line workflows, it reduces context switching during development.

In this guide, you'll learn how to install Codex CLI on macOS and Arm Linux.

## Before you begin

You need an OpenAI account to use Codex CLI. You can either sign in with your [ChatGPT](https://chatgpt.com/) account (Plus, Pro, Team, Edu, or Enterprise plan) or use an OpenAI API key.

## Choose an installation method

Use one of the following methods:

| Method | Platforms | When to use it |
| --- | --- | --- |
| [npm (default)](#install-codex-cli-using-npm) | Arm Linux and macOS | You have or can install Node.js and npm. |
| [Homebrew](#install-codex-cli-using-homebrew-on-macos) | macOS | You manage command-line tools with Homebrew. |
| [Standalone installer](#install-codex-cli-with-the-standalone-installer) | Arm Linux and macOS | npm is unavailable or you need to run Codex without Node.js. |

## Install Codex CLI using npm

If you already have Node.js and npm, go to [Install the Codex CLI package](#install-the-codex-cli-package). On macOS, get Node.js and npm from the [Node.js downloads page](https://nodejs.org/en/download).

### Install Node.js on Ubuntu or Debian

These steps use the NodeSource repository to install Node.js 22 and npm on 64-bit Arm Ubuntu or Debian. For other Linux distributions, see the [NodeSource distribution instructions](https://github.com/nodesource/distributions/blob/master/DEV_README.md).

Install `curl`:

```bash
sudo apt update && sudo apt install -y curl
```

Set up the NodeSource repository for Node.js 22:

```bash
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
```

Install Node.js and npm:

```bash
sudo apt install -y nodejs
```

Check that Node.js and npm are available:

```bash
node --version
npm --version
```

The output is similar to:

```output
v22.23.5
10.9.9
```

### Install the Codex CLI package

Install Codex CLI for your user in `~/.local`. The `--prefix` option tells npm where to install the package, so the command works even when the system npm directory requires root access:

```bash
npm install -g --prefix "$HOME/.local" @openai/codex
```

If `~/.local/bin` is missing from your `PATH`, add it to your current shell:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

To make this change apply to new interactive shells, add the same line to your shell's startup file, such as `~/.bashrc` for Bash or `~/.zshrc` for Zsh.

{{% notice Note %}}
If you administer a Linux system with a system-wide Node.js installation and want to make Codex available to all users, run `sudo npm install -g @openai/codex`.
{{% /notice %}}

## Install Codex CLI using Homebrew on macOS

If you prefer Homebrew on macOS, install [Homebrew](https://brew.sh/) and run:

```console
brew install --cask codex
```

## Install Codex CLI with the standalone installer

OpenAI's standalone installer selects the release for your operating system and architecture and installs Codex and its supporting files.

### Arm Linux prerequisites

Install `curl`, `tar`, and the system CA certificates if needed. On Ubuntu or Debian, run:

```console
sudo apt update && sudo apt install -y curl tar ca-certificates
```

### Run the installer on Arm Linux or macOS

{{% notice Note %}}
The following commands install Codex CLI version 0.173.0. For another version, replace the version after `--release` with one from the [Codex CLI GitHub releases](https://github.com/openai/codex/releases).
{{% /notice %}}

Download and run the official installer as your current user:

```console
curl -fsSL https://chatgpt.com/codex/install.sh -o install-codex.sh
sh install-codex.sh --release 0.173.0
```

The installer places the `codex` command in `~/.local/bin` by default. If your current shell can't find `codex`, open a new terminal or add the directory to your current session:

```console
export PATH="$HOME/.local/bin:$PATH"
```

## Confirm Codex CLI is working

Check which executable your shell finds and print its version:

```bash { env="PATH=$HOME/.local/bin:$PATH" }
command -v codex
codex --version
```

The output is similar to:

```output
/home/ubuntu/.local/bin/codex
codex-cli 0.173.0
```

The path and version depend on your installation method. If you used the pinned standalone example, the version is `codex-cli 0.173.0`.

## Authenticate with OpenAI

There are two ways to authenticate with Codex CLI.

**Option 1: Sign in with ChatGPT**

Run the `codex` command and select **Sign in with ChatGPT** to authenticate:

```console
codex
```

This opens a browser window to complete authentication. This option is recommended if you have a ChatGPT Plus, Pro, Team, Edu, or Enterprise plan.

**Option 2: Use an OpenAI API key**

You can also use an OpenAI API key for authentication. This is useful for developers who prefer API-based access or need to use Codex in automated workflows.

Set the `OPENAI_API_KEY` environment variable:

```console
export OPENAI_API_KEY=your-api-key-here
```

Add this command to your shell configuration file (such as ~/.bashrc or ~/.zshrc) to make it permanent.

You can generate an API key from the [OpenAI Platform](https://platform.openai.com/api-keys).

{{% notice Note %}}
When using an API key, usage is billed to your OpenAI API account rather than being included in your ChatGPT subscription.
{{% /notice %}}

## Configure Codex CLI

Codex CLI stores preferences in `~/.codex/config.toml`.

You can configure various options including the default model, approval mode, and MCP servers.

To see all configuration options, see the [Configuration documentation](https://developers.openai.com/codex/cli/reference/).

## Install the Arm MCP server

{{% notice Note %}}
**Version compatibility**

These instructions require Arm MCP Server 4.0.0 or later. Starting with 4.0.0, `knowledge_base_search` is the only MCP tool. Image inspection, migration scans, and assembly analysis use Agent Skills that guide commands in your assistant's shell.

If you're upgrading, update the server image, keep only `knowledge_base_search` in any tool allowlist for this server, and remove the `/workspace` volume mount if you used it only for source access. Restart the server connection.
{{% /notice %}}

Use `knowledge_base_search` to find Arm documentation, intrinsics, and software compatibility information. The server also provides three skills as MCP resources and prompts.

- `arm-container-inspect` guides image inspection with Docker Buildx or Skopeo.
- `arm-migrate-ease-scan` guides source scans with migrate-ease.
- `arm-assembly-analyze` guides assembly analysis with LLVM MCA.

Open the project in your assistant and check that its shell has the command-line tools required by the skill. You don't need to mount the project in the server container.

First, pull the MCP server image to your local machine:

```console
docker pull armlimited/arm-mcp:latest
```

Ensure Docker is installed and running. For instructions, see the [Docker install guide](/install-guides/docker/).

### Configure the Arm MCP server

Choose one of the following methods to connect Codex CLI to the server.

##### **Option 1: Edit the Codex configuration file**

Add the following to your `~/.codex/config.toml` file:

```toml
[mcp_servers.arm-mcp]
command = "docker"
args = [
    "run",
    "--rm",
    "-i",
    "--pull=always",
    "armlimited/arm-mcp:latest"
]
startup_timeout_sec = 60
```

{{% notice Note %}}
The section must be named `mcp_servers` with an underscore. Using `mcp-servers` or `mcpservers` will cause Codex to ignore the configuration.
{{% /notice %}}

##### **Option 2: Add from the Codex CLI**

Run this command in your terminal before starting Codex.

```console
codex mcp add arm-mcp -- docker run --rm -i --pull=always armlimited/arm-mcp:latest
```

### Optional: Use a Docker replacement containerization tool

You can use other containerization tools besides Docker that are free and don't require licenses, such as Podman, Finch, Colima, and Rancher Desktop. Choose one of the following options and use its CLI in place of `docker`.

{{< tabpane-normal >}}
  {{< tab header="Podman" >}}
Install: [Podman](https://podman.io/docs/installation)

Pull the Arm MCP Server image:
```console
podman pull armlimited/arm-mcp:latest
```

Add the following configuration to the user-level `~/.codex/config.toml` file:
```toml
[mcp_servers.arm-mcp]
command = "podman"
args = [
    "run",
    "--rm",
    "-i",
  "--pull=always",
    "armlimited/arm-mcp:latest"
]
startup_timeout_sec = 60
```
  {{< /tab >}}
  {{< tab header="Finch" >}}
Install: [Finch](https://runfinch.com/docs/getting-started/installation/)

Pull the Arm MCP Server image:
```console
finch pull armlimited/arm-mcp:latest
```

Add the following configuration to the user-level `~/.codex/config.toml` file:
```toml
[mcp_servers.arm-mcp]
command = "finch"
args = [
    "run",
    "--rm",
    "-i",
  "--pull=always",
    "armlimited/arm-mcp:latest"
]
startup_timeout_sec = 60
```
  {{< /tab >}}
  {{< tab header="Colima" >}}
Install: [Colima](https://github.com/abiosoft/colima#installation)

Colima provides a Docker-compatible CLI via Docker contexts.

Pull the Arm MCP Server image:
```console
docker pull armlimited/arm-mcp:latest
```

Add the following configuration to the user-level `~/.codex/config.toml` file:
```toml
[mcp_servers.arm-mcp]
command = "docker"
args = [
    "run",
    "--rm",
    "-i",
  "--pull=always",
    "armlimited/arm-mcp:latest"
]
startup_timeout_sec = 60
```
  {{< /tab >}}
  {{< tab header="Rancher Desktop" >}}
Install: [Rancher Desktop](https://docs.rancherdesktop.io/getting-started/installation/)

Rancher Desktop uses the Docker container engine via Moby.

Pull the Arm MCP Server image:
```console
docker pull armlimited/arm-mcp:latest
```

Add the following configuration to the user-level `~/.codex/config.toml` file:
```toml
[mcp_servers.arm-mcp]
command = "docker"
args = [
    "run",
    "--rm",
    "-i",
  "--pull=always",
    "armlimited/arm-mcp:latest"
]
startup_timeout_sec = 60
```
  {{< /tab >}}
{{< /tabpane-normal >}}

### Verify the Arm MCP server is working

Start Codex CLI and list the tools from the MCP server to verify it is working:

```console
codex
```

At the Codex prompt, run the `/mcp` command to view active MCP servers and their status:

```console
/mcp
```

Look for `knowledge_base_search` as the only tool from the Arm MCP Server. Ask the assistant to use it to find Arm Neon intrinsics examples and check that it returns sources.

Ask Codex to list the resources from `arm-mcp` and read `skill://arm-migrate-ease-scan/SKILL.md` before scanning your project. If your client only shows tools, [install or attach the skill files locally](https://github.com/arm/mcp/blob/main/docs/skills.md#installing-the-same-skills-locally).

### Use Arm prompt files with the MCP Server

Use an optional migration prompt file to combine knowledge searches and skill-guided commands into a repeatable workflow.

#### Get the prompt files

Browse the [agent integrations directory for Codex](https://github.com/arm/mcp/tree/main/agent-integrations/codex) to find prompt files for specific use cases:

- **Arm migration** ([arm-migration.md](https://github.com/arm/mcp/blob/main/agent-integrations/codex/arm-migration.md)): Helps the agent systematically migrate applications from x86 to Arm, including dependency analysis, compatibility checks, and optimization recommendations.

Each prompt file is a Markdown configuration that you can reference in your Codex CLI sessions to enable more targeted, task-specific assistance.

If you're facing issues or have questions, reach out to mcpserver@arm.com.

You're now ready to use Codex CLI with the Arm MCP server for Arm-specific development assistance.
