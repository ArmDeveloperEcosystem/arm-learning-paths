---
title: Introduction to MCP server testing
weight: 2

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## What is MCP?

The Model Context Protocol (MCP) is an open standard that enables AI assistants to securely connect to external data sources and tools. MCP servers provide AI models with context-aware capabilities, such as code analysis, knowledge base lookups, and system introspection.

The Arm MCP Server exposes one tool, `knowledge_base_search`, for searching Arm documentation and learning resources. It also serves skills as MCP resources and prompts. You can test that the server returns image inspection instructions without running any image inspection commands.

## Why automate MCP server testing?

As an MCP server evolves, use automated tests to check its interface and behavior.

- Verify that each tool responds correctly to valid requests
- Catch regressions when updating server code or dependencies
- Validate container startup and communication protocols
- Ensure compatibility across different environments

## Understanding Testcontainers for Python

Testcontainers is a Python library that provides lightweight, throwaway instances of Docker containers for testing. Instead of mocking your MCP server, you can spin up the actual Docker container, run tests against it, and tear it down automatically.

![Diagram showing Testcontainers workflow: test code creates a Docker container, runs tests against it, and automatically tears it down after completion#center](testcontainers.png "Testcontainers flow")

This approach offers several benefits:

- Realistic testing: tests run against the actual server implementation
- Isolation: each test run gets a fresh container instance
- Reproducibility: tests behave consistently across development machines and CI environments
- No external dependencies: tests don't require a pre-deployed server

## What you will build

In this Learning Path, you'll create an integration test suite that:

- Starts the Arm MCP server in a Docker container using Testcontainers
- Communicates with the server using the MCP stdio transport protocol
- Verifies tool discovery, searches the Arm knowledge base, and reads a skill resource
- Integrates with GitHub Actions for continuous testing

## What you've learned and what's next

In this section:
- You learned what MCP servers are and why automated testing matters
- You discovered how Testcontainers enable realistic integration testing

In the next section, you'll set up your development environment and install the required dependencies.
