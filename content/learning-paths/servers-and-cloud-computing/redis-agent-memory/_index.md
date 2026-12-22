---
title: Resume agent handoffs and find approval rules with Redis on Arm

description: Use Redis and Ollama on an Arm server to resume a release handoff and look up approval rules across separate runs of a Python assistant.

minutes_to_complete: 60

who_is_this_for: This is an introductory topic for Python developers who want to add persistent state and searchable memory to AI agents on Arm servers.

learning_objectives:
  - Save a release handoff in Redis and resume it in a new agent run.
  - Ask who can approve a release and verify that the answer comes from the right repository.
  - Update the approval rule and verify that you can still find it after the handoff expires.
  - (Optional) Benchmark and profile Redis vector search on Arm.

prerequisites:
  - An [Arm-based cloud instance](/learning-paths/servers-and-cloud-computing/csp/) or server running Ubuntu 24.04 with `sudo` access
  - Familiarity with Python and the Linux command line

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-07T19:23:05Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 49f0f92a8699fff9b0350f2a9c942393e0fafb788253af379e44c2bb014fc70a
  summary_generated_at: '2026-12-07T19:23:05Z'
  summary_source_hash: 49f0f92a8699fff9b0350f2a9c942393e0fafb788253af379e44c2bb014fc70a
  faq_generated_at: '2026-12-07T19:23:05Z'
  faq_source_hash: 49f0f92a8699fff9b0350f2a9c942393e0fafb788253af379e44c2bb014fc70a
  summary: >-
    You'll build a Python release assistant on an Arm server with Redis-backed handoffs and
    repository-scoped approval rules. After installing Redis and Ollama, you'll save a pending check
    and resume it in a separate process. You'll then find a rule from a new conversation and verify
    repository filtering. Finally, you'll replace the rule and confirm it remains searchable after
    the handoff expires. Optionally, you can benchmark and profile Redis vector search.
  faqs:
  - question: What architecture should my server report?
    answer: >-
      Run `uname -m` and `dpkg --print-architecture`. You should see `aarch64` and `arm64`,
      respectively.
  - question: How do I confirm the handoff survived a new agent process?
    answer: >-
      Run `python agent.py handoff session-one build-240 arm64-release-test --ttl 1800`, then
      `python agent.py resume session-one`. You should see a different `worker_pid` with the same
      `thread_key`, `release_id`, and `pending_check`. You supply `session-one` as the conversation ID.
  - question: What if the handoff expires before I resume it?
    answer: >-
      If `resume` reports `ttl_seconds: -2`, run the `handoff` command again, then retry `resume`.
      The expired handoff has no saved state.
  - question: How can I verify repository filtering?
    answer: >-
      Ask the same `recall` question with the default profile and `--profile collision`. You should
      see `repo: "release-agent"` with `source_id: "REL-237"` in the first result and `repo:
      "release-tools"` with `source_id: "TOOLS-119"` in the second.
  - question: How do I confirm that the updated rule survives handoff expiry?
    answer: >-
      After `python agent.py replace replacement`, recall in `session-two`. Check that
      `decision.source_id` is `REL-241` while `decision.memory_key` stays the same. After the
      handoff expires, `resume session-one` shows `ttl_seconds: -2` and null state, while recall
      still returns `REL-241`.
# END generated_summary_faq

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
