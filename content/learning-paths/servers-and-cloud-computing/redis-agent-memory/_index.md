---
title: Resume an AI agent handoff with Redis on Arm

draft: true
cascade:
    draft: true

description: Use Redis and Ollama on an Arm server to resume a release handoff and look up approval rules across separate runs of a Python assistant.

minutes_to_complete: 60

who_is_this_for: This is an introductory topic for Python developers who want to add persistent state and searchable memory to AI agents on Arm servers.

learning_objectives:
  - Save a release handoff in Redis and resume it in a new agent run.
  - Ask who can approve a release and verify that the answer comes from the right repository.
  - Update the approval rule and verify that you can still find it after the handoff expires.
  - Benchmark and profile Redis vector search on Arm (optional).

prerequisites:
  - An [Arm-based cloud instance](/learning-paths/servers-and-cloud-computing/csp/) or server running Ubuntu 24.04 with `sudo` access
  - Familiarity with Python and the Linux command line

author: Jason Andrews

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

skilllevels: Introductory
subjects: Agentic AI
platforms:
  - AWS Graviton
  - Microsoft Azure Cobalt
  - Google Axion
  - Oracle Cloud Infrastructure (OCI) Ampere Compute
  - Arm AGI CPU
armips:
  - Neoverse
tools_software_languages:
  - Redis
  - Ollama
  - Python
  - Arm Performix
operatingsystems:
  - Linux

further_reading:
  - resource:
      title: Redis memory layer with redis-py
      link: https://redis.io/docs/latest/develop/use-cases/memory-layer/redis-py/
      type: documentation
  - resource:
      title: Redis key expiration
      link: https://redis.io/docs/latest/develop/using-commands/keyspace/#key-expiration
      type: documentation
  - resource:
      title: Ollama embedding API documentation
      link: https://docs.ollama.com/api/embed
      type: documentation
  - resource:
      title: Redis vector search concepts
      link: https://redis.io/docs/latest/develop/ai/search-and-query/vectors/
      type: documentation
  - resource:
      title: Redis FT.SEARCH command reference
      link: https://redis.io/docs/latest/commands/ft.search/
      type: documentation

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1
layout: "learningpathall"
learning_path_main_page: "yes"
---
