---
title: Build a support triage agent with Elasticsearch on Arm
description: Build a Python support triage agent on an Arm AGI CPU that uses Elasticsearch evidence to draft resolutions and escalation handoffs for review.

draft: true
cascade:
  draft: true

minutes_to_complete: 60

who_is_this_for: This introductory Learning Path is for Python developers who want to learn how to use Elasticsearch on Arm to build a support triage agent that finds evidence for a fix or helps prepare an escalation.

learning_objectives:
  - Set up Elasticsearch and local Ollama models on an Arm AGI CPU system
  - Index resolved cases and approved articles and retrieve evidence for the ticket's product and version
  - Run a Python agent and verify that its PayFlow recommendation cites a resolved case and an approved article
  - Check that the agent escalates the ShipTrack ticket and identifies what information is missing

prerequisites:
  - '**An [Arm-based cloud instance](https://learn.arm.com/learning-paths/servers-and-cloud-computing/csp/) or server such as an Arm AGI CPU system running Ubuntu 24.04 with `sudo` access**'
  - Familiarity with Python, Linux commands, and basic large language model concepts

author: Pareena Verma

generate_summary_faq: true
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
      type: documentation

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1
layout: learningpathall
learning_path_main_page: "yes"
---
