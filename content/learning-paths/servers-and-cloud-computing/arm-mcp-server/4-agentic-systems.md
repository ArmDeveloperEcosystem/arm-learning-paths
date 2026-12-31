---
title: Configure other AI agents to automate Arm migration workflows
weight: 5

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Set up other agent workflows

In the previous section, you configured an Arm Cloud Migration Agent in GitHub Copilot. Other AI coding tools provide their own mechanisms for defining persistent instructions, such as steering documents or prompt files. While the configuration details vary by tool, the goal remains the same: provide the AI with clear, structured instructions so it can use the Arm MCP Server effectively and carry out multi-step migration workflows autonomously.

This section shows how to set up the same Arm migration workflow in other popular agentic AI systems. The core migration logic stays consistent across platforms, but each tool has its own format for defining these instructions.

Before starting, connect the Arm MCP Server and check that your assistant can read the skill resources or prompts and run shell commands. If your client only shows tools, [install or attach the skill files locally](https://github.com/arm/mcp/blob/main/docs/skills.md#installing-the-same-skills-locally).

## Set up Kiro steering documents

[Kiro](https://kiro.dev/) uses "steering documents" - markdown files stored in `.kiro/steering/` that provide persistent context to the AI. You can configure steering documents with different inclusion modes to control when and how the instructions are applied.

### Create Arm migration steering document

To set up Arm migration in Kiro, create the following file at `.kiro/steering/arm-migration.md`:

```markdown
---
inclusion: manual
---

Migrate the local project from x86 to Arm. Identify the target CPU and build system.
Load each skill as needed from skill://<name>/SKILL.md, its same-named MCP prompt,
or a local skill file. Run the commands in your shell after checking prerequisites.

1. Use arm-container-inspect to verify linux/arm64 support for each base image tag.
2. Use arm-migrate-ease-scan with the appropriate language scanner. Keep reports
   outside the checkout and review the findings before changing files.
3. Use knowledge_base_search to check Arm guidance on dependencies and intrinsics.
   Verify versions and target CPU support before choosing replacements.
4. Update x86-specific flags and port AVX2 intrinsics to Neon for this example.
   Use compile-time constants for Neon lane indices.
5. Build and test on Arm if available. For assembly throughput estimates, load
   arm-assembly-analyze. Report changes, test results, and any unverified steps.
```

Reference this steering document in chat with `#arm-migration`.

## OpenAI Codex prompt files

[OpenAI Codex](https://openai.com/codex/) uses markdown prompt files stored in `~/.codex/prompts/` or `$CODEX_HOME/prompts/`. The filename determines the command name you'll use to invoke the prompt.

### Create Arm migration prompt

Create the following file at `~/.codex/prompts/arm-migrate.md`:

```markdown
---
description: Migrate codebase from x86 to Arm architecture
---

Migrate the local project from x86 to Arm. Identify the target CPU and build system.
Load each skill as needed from skill://<name>/SKILL.md, its same-named MCP prompt,
or a local skill file. Run the commands in your shell after checking prerequisites.

1. Use arm-container-inspect to verify linux/arm64 support for each base image tag.
2. Use arm-migrate-ease-scan with the appropriate language scanner. Keep reports
   outside the checkout and review the findings before changing files.
3. Use knowledge_base_search to check Arm guidance on dependencies and intrinsics.
   Verify versions and target CPU support before choosing replacements.
4. Update x86-specific flags and port AVX2 intrinsics to Neon for this example.
   Use compile-time constants for Neon lane indices.
5. Build and test on Arm if available. For assembly throughput estimates, load
   arm-assembly-analyze. Report changes, test results, and any unverified steps.
```

### Running the Codex prompt

Invoke the prompt with:

```bash
codex /prompts:arm-migrate
```

## Additional AI assistants

You now have a general understanding of how agentic systems support persistent migration instructions. For AI coding assistants beyond GitHub Copilot, Kiro, and OpenAI Codex, consult their documentation to learn how to define equivalent prompt files or configuration mechanisms and adapt the same Arm migration workflow.

## What you've accomplished and what's next

In this section, you've learned how to configure Arm migration workflows in other agentic AI systems beyond GitHub Copilot, including Kiro and OpenAI Codex. You've seen how the core migration logic remains consistent across platforms while each tool uses its own format for defining persistent instructions.

You're now equipped to use the Arm MCP Server with your preferred AI coding assistant to automate the migration of x86 applications to Arm-based cloud instances.
