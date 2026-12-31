---
title: Set up Docker MCP Toolkit with Arm and GitHub servers
weight: 3

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Before you begin

Make sure the following tools are installed:

- Docker Desktop 4.59 or later
- VS Code with the GitHub Copilot extension
- A GitHub account with a Personal Access Token (PAT) that allows repository access
- A machine with at least 8 GB RAM (16 GB recommended)

You'll use Docker Desktop to host MCP servers locally, and VS Code with GitHub Copilot to invoke those servers through the MCP Gateway.

## Enable the Docker MCP Toolkit

The MCP Toolkit allows Docker Desktop to run and manage MCP (Model Context Protocol) servers, which expose structured tools that AI assistants can call.

- Open Docker Desktop
- Go to **Settings** > **Beta features**
- Toggle **Enable Docker MCP Toolkit** on
- Select **Apply**

The **MCP Toolkit** tab appears in the left sidebar.

## Add the required MCP servers

Open the **MCP Toolkit** in Docker Desktop and select the **Catalog** tab. Add the following three servers:

### Arm MCP Server

Search for **Arm** in the catalog and add the [Arm MCP Server](https://hub.docker.com/mcp/server/arm-mcp/overview).

Enable terminal access for Copilot in VS Code. The server requires no source directory mount. Copilot runs Docker Buildx or Skopeo and migrate-ease in its own environment. Check each skill for prerequisites before running commands.

### GitHub Official MCP Server

Search for **GitHub Official** in the catalog and add the [GitHub MCP Server](https://hub.docker.com/mcp/server/github-official/overview).

Configure authentication:

- Select the GitHub Official server
- Choose **Personal Access Token** as the authentication method
- Enter your GitHub token from **GitHub Settings** > **Developer Settings** > **Personal access tokens**

This server lets GitHub Copilot create pull requests, manage issues, and commit changes directly to your repositories.

### Sequential Thinking MCP Server

Search for **Sequential Thinking** in the catalog and add the [Sequential Thinking MCP Server](https://hub.docker.com/mcp/server/sequentialthinking/overview).

No configuration is needed. This server helps GitHub Copilot break down complex migration decisions into logical steps.

## Connect VS Code to the MCP Gateway

- In Docker Desktop, go to **MCP Toolkit** > **Clients** tab
- Scroll to **Visual Studio Code** and select **Connect**
- Open VS Code and select the **Extensions** icon in the left toolbar
- Find **MCP_DOCKER**, select the gear icon, and select **Start Server**

## Verify the connection

Open GitHub Copilot Chat in VS Code and ask:

```text
Use knowledge_base_search to find Arm Neon documentation. Show the sources.
```

Check the tool call and returned links. The Arm MCP Server exposes only `knowledge_base_search`. Check that the GitHub and Sequential Thinking servers also appear in the gateway.

Load `arm-container-inspect` and `arm-migrate-ease-scan` from **MCP: Browse Resources** or select the matching server prompts. If the gateway only forwards tools, attach the two [skill files](https://github.com/arm/mcp/tree/main/arm_mcp_definitions/skills) to the chat.

## What you've learned and what's next

You have:
- Enabled the Docker MCP Toolkit in Docker Desktop
- Configured three MCP servers: Arm MCP Server, GitHub MCP Server, and Sequential Thinking MCP Server
- Connected VS Code with GitHub Copilot to the MCP Gateway
- Checked that Copilot can search Arm documentation and read migration instructions

Next, you'll examine the demo application to identify x86-specific code that needs adaptation for Arm64.
