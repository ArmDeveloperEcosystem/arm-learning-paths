---
title: Build a support triage agent with Elasticsearch on Arm AGI
description: Build an AI agent on an Arm AGI CPU that uses Elasticsearch hybrid search to resolve supported tickets and prepare evidence-based escalations.

draft: true
cascade:
  draft: true

minutes_to_complete: 60

who_is_this_for: This is an introductory topic for Python developers who want to give an AI agent searchable operational knowledge on an Arm server.

learning_objectives:
  - Deploy Elasticsearch and local AI models on an Arm AGI CPU system
  - Index structured support cases and vectorized knowledge-base articles
  - Expose Elasticsearch hybrid searches as tools to an AI agent
  - Validate evidence-based resolve and escalate decisions

prerequisites:
  - An Arm AGI CPU system running Ubuntu 24.04 with at least 16 GB of RAM, 20 GB of available storage, sudo access, and internet connectivity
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

Support engineers often need both exact and conceptual matches. An error code can identify a known defect, while a differently worded ticket can describe the same underlying problem. An agent also needs product and version filters so it doesn't recommend a fix for the wrong release.

You'll build a command-line support triage agent that uses Elasticsearch for this evidence. The agent calls one tool to find resolved cases and another to search the knowledge base. It recommends a resolution only when both sources support the same fix. Otherwise, it prepares an escalation that records what was searched and what information is missing.

The application runs Elasticsearch, the embedding model, and the tool-calling model locally on an Arm AGI CPU system. The supplied dataset contains a supported PayFlow ticket and an unsupported ShipTrack ticket, so you can verify both decision paths without external services.
