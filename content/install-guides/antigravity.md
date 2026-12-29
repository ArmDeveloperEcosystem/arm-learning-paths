---
title: Antigravity CLI
description: Install Antigravity CLI on macOS and Arm Linux to interact with the Antigravity 2.0 development platform, then integrate it with the Arm MCP Server for Arm-focused development.
author: Jason Andrews
minutes_to_complete: 15
official_docs: https://www.antigravity.google/docs/cli-overview

test_maintenance: true
test_images:
- ubuntu:latest

layout: installtoolsall
multi_install: false
multitool_install_part: false
tool_install: true
weight: 1
---

Antigravity CLI is Google's terminal-based interface for interacting with the Antigravity 2.0 agent-first development platform. You can use it to ask questions, perform multi-file code editing, and invoke AI agents directly from your terminal.

Antigravity CLI supports multiple operating systems, including Arm Linux distributions and macOS. It provides AI assistance for developers working on Arm platforms.

In this guide, you'll learn how to install Antigravity CLI on macOS and Arm Linux, then integrate it with the Arm MCP server for Arm architecture development. 

## Before you begin

You need a Google account to use Antigravity CLI. If you don't have one, visit [Google Account Creation](https://accounts.google.com/signup) to create an account.

After installation, running the tool (via the `agy` command) will initiate the authentication process:
- Local machine: It will automatically open your default browser for Google Sign-In.
- Remote/SSH sessions: It will detect the environment and print a secure authorization URL that you can copy and open in your local browser to complete the login.


## Install Antigravity CLI on macOS

You can install Antigravity CLI on macOS using either the official one-liner script or Homebrew.

### (Recommended) Install using the official installer script 

To install using the official installer script, first verify that `curl` is available on your system. Then, run the installer:

```console
curl -fsSL https://antigravity.google/cli/install.sh | bash
```

The installer detects your macOS environment and downloads the appropriate binary. By default, the binary is installed to `~/.local/bin`. 

To run the command globally, ensure this directory is included in your system's `PATH`. Add the following line to your shell configuration file (For example, `~/.zshrc` or `~/.bash_profile`):

```console
export PATH="$HOME/.local/bin:$PATH"
```

Apply the changes to your current terminal session:

```console
source ~/.zshrc
```

### Install using Homebrew

If you prefer using Homebrew for package management, you can install the CLI using the Homebrew cask:

```console
brew install --cask antigravity-cli
```

## Install Antigravity CLI on Arm Linux

You can install Antigravity CLI on Arm Linux distributions using the official installer script. This method works on all major Arm Linux distributions including Ubuntu, Debian, and CentOS.

### Prerequisite packages

Before running the installer, make sure you have `curl` installed on your system.

Install `curl` on Ubuntu/Debian systems:

```bash
sudo apt update && sudo apt install -y curl
```

If you are not using Ubuntu/Debian, use your distribution's package manager to install `curl`.

### Install using the installer script

With `curl` installed, run the installation script:

```bash
curl -fsSL https://antigravity.google/cli/install.sh | bash
```

The script automatically detects the CPU architecture (such as `aarch64` / `arm64`) and installs the compatible Arm Linux binary to `~/.local/bin`.

Ensure the installation directory is in your `PATH` by adding it to your shell configuration file (For example, `~/.bashrc` or `~/.zshrc`):

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Apply the changes:

```bash
source ~/.bashrc
```

## Confirm Antigravity CLI is working

Verify the installation is successful by checking the version of the `agy` binary:

```bash
agy --version
```

The output is similar to:

```output
1.1.10
```

Start an interactive session to authenticate and test basic functionality:

```console
agy
```

The command launches the terminal user interface (TUI). On your first run, follow the prompt to authenticate with your Google account. After you've authenticated, you can start asking questions.

### View the available command-line options

To print the available commands and options, use the `--help` flag:

```bash
agy --help
```

Inside the interactive TUI session, you can type `?` to list all available slash commands (For example, `/settings`, `/clear`, `/fork`, `/logout`).

If you are migrating from the older Gemini CLI, you can use the built-in migration command to import your existing settings, skills, and configuration:

```console
agy plugin import gemini
```

## Configure context for Arm development

You can use context configuration to provide the Antigravity agent with persistent information about your development environment, preferences, and project details. Context helps the agent generate relevant and tailored responses for Arm architecture development.

### Create a context file

Antigravity CLI respects both global and workspace-level context files to guide agent behavior:
- Global context: The CLI automatically loads and enforces user-wide rules located at `~/.gemini/GEMINI.md` across all workspaces.
- Workspace context: The CLI reads `.antigravity.md` (recommended for Antigravity CLI) or `GEMINI.md` (fully supported for backward compatibility), as well as `AGENTS.md` from your active project directory. If both `.antigravity.md` and `GEMINI.md` are present, `.antigravity.md` takes precedence.

Create the global configuration directory if it doesn't already exist:

```console
mkdir -p ~/.gemini
```

Create a global context file with your Arm development preferences. For example:

```console
cat > ~/.gemini/GEMINI.md << 'EOF'
I am an Arm Linux developer. I prefer Ubuntu and other Debian based distributions. I don't use any x86 computers so please provide all information assuming I'm working on Arm Linux. Sometimes I use macOS and Windows on Arm, but please only provide information about these operating systems when I ask for it.
EOF
```

### Manage settings

Antigravity CLI settings are stored in `~/.gemini/antigravity-cli/settings.json`. You can manage settings in two ways:
- Interactive menu: Run `agy` and type `/settings` or `/config` to open a full-screen overlay menu to browse and modify settings.
- Manual editing: Open `~/.gemini/antigravity-cli/settings.json` in a text editor to update your preferences manually.

---

## Integrate the Arm MCP Server with Antigravity CLI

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

Unlike the older Gemini CLI which stored MCP settings inline inside `settings.json`, Antigravity CLI uses a dedicated configuration file for managing MCP servers.

### Set up the Arm MCP Server with Docker

The Arm MCP Server runs as a Docker container that Antigravity CLI connects to using the Model Context Protocol. 

First, ensure Docker is installed and running on your system. If needed, follow the [Docker installation guide](/install-guides/docker/) to set up Docker.

After ensuring Docker is running, pull the Arm MCP server Docker image:

```console
docker pull armlimited/arm-mcp:latest
```

### Configure Antigravity CLI to use the Arm MCP Server

Create or update the dedicated global MCP configuration file at `~/.gemini/antigravity-cli/mcp_config.json` (or `.agents/mcp_config.json` inside your active workspace to enable it only for a specific project).

Add the following JSON configuration to `~/.gemini/antigravity-cli/mcp_config.json`:

```json
{
  "mcpServers": {
    "arm_mcp_server": {
      "command": "docker",
      "args": [
        "run",
        "--rm",
        "-i",
        "--pull=always",
        "armlimited/arm-mcp:latest"
      ],
      "env": {}
    }
  }
}
```

### (Optional) Use alternative container tools

If you prefer not to use Docker, you can run the Arm MCP Server using other compatible container tools such as Podman, Finch, Colima, or Rancher Desktop. 

Select your container tool from the following tabs to view setup instructions and configuration for `~/.gemini/antigravity-cli/mcp_config.json`:

{{< tabpane-normal >}}
  {{< tab header="Podman" >}}
Install [Podman](https://podman.io/docs/installation).

Pull the Arm MCP Server image:
```console
podman pull armlimited/arm-mcp:latest
```

Add the following configuration to `~/.gemini/antigravity-cli/mcp_config.json`:
```json
{
  "mcpServers": {
    "arm_mcp_server": {
      "command": "podman",
      "args": [
        "run",
        "--rm",
        "-i",
        "--pull=always",
        "armlimited/arm-mcp:latest"
      ],
      "env": {}
    }
  }
}
```
  {{< /tab >}}
  {{< tab header="Finch" >}}
Install [Finch](/install-guides/finch/).

Pull the Arm MCP Server image:
```console
finch pull armlimited/arm-mcp:latest
```

Add the following configuration to `~/.gemini/antigravity-cli/mcp_config.json`:
```json
{
  "mcpServers": {
    "arm_mcp_server": {
      "command": "finch",
      "args": [
        "run",
        "--rm",
        "-i",
        "--pull=always",
        "armlimited/arm-mcp:latest"
      ],
      "env": {}
    }
  }
}
```
  {{< /tab >}}
  {{< tab header="Colima" >}}
Install [Colima](https://github.com/abiosoft/colima#installation).

Colima is a lightweight, open-source command-line alternative to Docker Desktop (primarily for macOS). It runs a minimal virtual machine in the background, allowing you to use your standard `docker` command-line tool without installing Docker Desktop.

Pull the Arm MCP Server image:
```console
docker pull armlimited/arm-mcp:latest
```

Add the following configuration to `~/.gemini/antigravity-cli/mcp_config.json`:
```json
{
  "mcpServers": {
    "arm_mcp_server": {
      "command": "docker",
      "args": [
        "run",
        "--rm",
        "-i",
        "--pull=always",
        "armlimited/arm-mcp:latest"
      ],
      "env": {}
    }
  }
}
```
  {{< /tab >}}
  {{< tab header="Rancher Desktop" >}}
Install [Rancher Desktop](https://docs.rancherdesktop.io/getting-started/installation/).

Rancher Desktop uses Docker via Moby.

Pull the Arm MCP Server image:
```console
docker pull armlimited/arm-mcp:latest
```

Add the following configuration to `~/.gemini/antigravity-cli/mcp_config.json`:
```json
{
  "mcpServers": {
    "arm_mcp_server": {
      "command": "docker",
      "args": [
        "run",
        "--rm",
        "-i",
        "--pull=always",
        "armlimited/arm-mcp:latest"
      ],
      "env": {}
    }
  }
}
```
  {{< /tab >}}
{{< /tabpane-normal >}}

### Verify the Arm MCP Server is working

Start an interactive Antigravity CLI session:

```console
agy
```

Use the `/mcp` command to list the active MCP servers and verify that `arm_mcp_server` is running and ready:

```console
/mcp
```

Look for `knowledge_base_search` as the only tool from the Arm MCP Server. Ask the assistant to use it to find Arm Neon intrinsics examples and check that it returns sources.

If your client only shows tools, [install or attach the skill files locally](https://github.com/arm/mcp/blob/main/docs/skills.md#installing-the-same-skills-locally).

### Use Arm prompt files with the MCP server

Use an optional migration prompt file to combine knowledge searches and skill-guided commands into a repeatable workflow.

See the [Arm migration instructions for Antigravity](https://github.com/arm/mcp/blob/main/agent-integrations/antigravity/arm-migration.md).

If you are facing issues or have questions, reach out to mcpserver@arm.com.

## Next steps

You're now ready to use Antigravity CLI for Arm architecture development, migration, and optimization.

To test a workflow for migrating an application from x86 to Arm, see the Learning Path [Automate x86-to-Arm application migration using the Arm MCP server](/learning-paths/servers-and-cloud-computing/arm-mcp-server/).
