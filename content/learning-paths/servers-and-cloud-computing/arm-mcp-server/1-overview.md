---
title: Understand the Arm MCP Server for AI-driven x86-to-Arm migration
weight: 2

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## What is the Arm MCP Server?

The Arm MCP Server connects your coding assistant to Arm documentation and migration instructions through the Model Context Protocol (MCP). Use the search tool to find guidance and the skills to apply it to your project.

## How to interact with the Arm MCP Server

The Arm MCP Server supports different interaction styles depending on the complexity of the migration task, from quick checks to fully automated workflows:

- Direct AI chat: quick, exploratory checks
- Prompt files: repeatable, structured workflows
- Agentic workflows: fully autonomous multi-step migrations


## Direct AI chat

Ask your assistant to search the knowledge base for a specific topic.

```text
Use knowledge_base_search to find Arm Neon examples for porting AVX2 code.
```

## Prompt files

A prompt file can tell the assistant when to search Arm documentation, which skills to load, and how to validate a migration.

## Agentic workflows

Tools like GitHub Copilot Agent Mode, Claude Code, Kiro, and OpenAI Codex support autonomous agent workflows where the AI can execute multi-step migration tasks with minimal intervention. These fully agentic workflows can be combined with prompt files and direct chat to create an extremely powerful development system.

## Search Arm documentation and load skills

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

To load a skill, read its resource, such as `skill://arm-container-inspect/SKILL.md`, or select the MCP prompt with the same name as the skill. Loading it supplies instructions. The assistant needs shell access to run the commands. If your client only shows tools, [install or attach the skill files locally](https://github.com/arm/mcp/blob/main/docs/skills.md#installing-the-same-skills-locally).

## Setting up the Arm MCP Server

After connecting, verify that the server lists only `knowledge_base_search` under tools.

The required configuration steps vary by AI coding assistant. Refer to the installation guides below for step-by-step instructions on connecting the following AI coding assistants to the Arm MCP server:

- [GitHub Copilot](/install-guides/github-copilot/)
- [Claude Code](/install-guides/claude-code/)
- [Antigravity CLI](/install-guides/antigravity/)
- [Kiro CLI](/install-guides/kiro-cli/)
- [Codex CLI](/install-guides/codex-cli/)

In the next section, you'll use direct AI chat with the Arm MCP Server to check Docker base images for Arm compatibility.
