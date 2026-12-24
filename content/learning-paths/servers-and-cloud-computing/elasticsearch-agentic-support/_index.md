---
title: Build a support triage agent with Elasticsearch on Arm
description: Build a Python support triage agent on an Arm AGI CPU that uses Elasticsearch evidence to draft resolutions and escalation handoffs for review.

minutes_to_complete: 60

who_is_this_for: This introductory Learning Path is for Python developers who want to learn how to use Elasticsearch on Arm to build a support triage agent that finds evidence for a fix or helps prepare an escalation.

learning_objectives:
  - Set up Elasticsearch and local Ollama models on an Arm AGI CPU system.
  - Index resolved cases and approved articles and retrieve evidence for the ticket product and version.
  - Run a Python agent and verify that its recommendation for the PayFlow product cites a resolved case and an approved article.
  - Check that the agent escalates the ticket for the ShipTrack product and identifies what information is missing.
prerequisites:
  - An [Arm-based cloud instance](https://learn.arm.com/learning-paths/servers-and-cloud-computing/csp/) or server such as an Arm AGI CPU system running Ubuntu 24.04 with `sudo` access
  - Familiarity with Python, Linux commands, and basic large language model concepts

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-22T20:55:12Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-6.2-sol
  prompt_template: summary-faq-v3
  source_hash: da5b6ee6308da50a75260f39977355c4522c0bb5d25b18edc0d0389d0619a357
  summary_generated_at: '2026-12-22T20:55:12Z'
  summary_source_hash: da5b6ee6308da50a75260f39977355c4522c0bb5d25b18edc0d0389d0619a357
  faq_generated_at: '2026-12-22T20:55:12Z'
  faq_source_hash: da5b6ee6308da50a75260f39977355c4522c0bb5d25b18edc0d0389d0619a357
  summary: >-
    You'll build a support triage agent on Arm that uses Elasticsearch evidence to draft
    recommendations and escalation handoffs. After preparing your system, you'll install
    Elasticsearch and local Ollama models, then index synthetic cases and articles. You'll
    test hybrid retrieval before running the agent. Finally, you'll review citations and
    escalation decisions, then measure search time separately from the full agent run.
  faqs:
  - question: Why does a recommendation need both a resolved case and an approved article?
    answer: >-
      You need both because a past resolution shows what worked, while an approved
      article confirms the supported action for the product and release. Check that
      both support the same fix before using the draft recommendation.
  - question: How can I inspect the evidence before running the triage model?
    answer: >-
      Use `--search-only` to run both search tools without running the tool-calling model.
      Check the returned records for the product and version of the ticket. For the PayFlow
      example, confirm that you retrieve `CASE-101` and `KB-201`.
  - question: What should an escalation include when search finds only weak matches?
    answer: >-
      Check that the handoff states what you searched and what information the next
      engineer needs. Verify that any cited IDs appear in the search results. Treat weak
      matches as leads for review rather than evidence for a fix.
  - question: Does a resolution decision mean that the customer issue is fixed?
    answer: >-
      No. You receive a draft recommendation for an operator to carry out. Check the cited
      records and the current configuration before acting. The issue isn't resolved until you've applied and verified the change.
  - question: Why can the full agent run take longer than the Elasticsearch searches?
    answer: >-
      You measure only the time spent inside Elasticsearch with `search_ms`. Your full
      agent time also includes generating query embeddings, loading models, selecting
      tools, and drafting the response. Measure both separately to distinguish retrieval
      time from the time that you wait for the complete run.
# END generated_summary_faq

author: Pareena Verma

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
subjects: Agentic AI
platforms:
  - Arm AGI CPU
armips:
  - Neoverse
tools_software_languages:
  - Elasticsearch
  - Ollama
  - Python
operatingsystems:
  - Linux

test_maintenance: false

further_reading:
  - resource:
      title: Elasticsearch hybrid search
      link: https://www.elastic.co/docs/solutions/search/hybrid-search
      type: documentation
  - resource:
      title: Elasticsearch k-nearest neighbor search
      link: https://www.elastic.co/docs/solutions/search/vector/knn
      type: documentation
  - resource:
      title: Ollama tool calling
      link: https://docs.ollama.com/capabilities/tool-calling
      type: documentation
  - resource:
      title: Elasticsearch on Arm Neoverse-based AWS Graviton5 processors
      link: https://developer.arm.com/community/arm-community-blogs/b/servers-and-cloud-computing-blog/posts/elasticsearch-on-arm-based-graviton5-better-performance-and-higher-cost-efficiency-for-agentic-ai
      type: blog
  - resource:
      title: Deploy Elasticsearch on Azure Cobalt 100 Arm virtual machines
      link: /learning-paths/servers-and-cloud-computing/elasticsearch-on-azure/
      type: learningpath

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1
layout: learningpathall
learning_path_main_page: "yes"
---
