---
title: Deploy and secure Redis on an Arm server

description: Install Redis 8 on an Arm Linux server, configure secure remote access, and measure baseline latency and throughput.

minutes_to_complete: 45

who_is_this_for: This is an introductory topic for developers and system administrators who want to deploy Redis on an Arm server and configure secure remote access.

learning_objectives:
    - Install Redis 8 on an Arm server from the official Redis package repository.
    - Secure remote access with an SSH tunnel and Redis access control lists (ACLs).
    - Connect from a client, use common Redis data types, and confirm that data survives a restart.
    - Measure baseline latency and throughput with `redis-cli` and `memtier_benchmark`.

prerequisites:
    - An [Arm-based cloud instance](/learning-paths/servers-and-cloud-computing/csp/) or on-premises Arm server running Ubuntu 26.04 with a 4 KB kernel page size
    - A local Linux or macOS system to connect to the server as a client
    - Secure Shell (SSH) access to the server with local port forwarding enabled and port 6379 available on your client

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-21T22:25:38Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-6.2-sol
  prompt_template: summary-faq-v3
  source_hash: a6e4adfc72049858f236c3b5ed20609a48beb5bcdffc3b687e4669dd719c3f79
  summary_generated_at: '2026-12-21T22:25:38Z'
  summary_source_hash: a6e4adfc72049858f236c3b5ed20609a48beb5bcdffc3b687e4669dd719c3f79
  faq_generated_at: '2026-12-21T22:25:38Z'
  faq_source_hash: a6e4adfc72049858f236c3b5ed20609a48beb5bcdffc3b687e4669dd719c3f79
  summary: >-
    You'll deploy and secure Redis on an Arm server, then establish a performance
    baseline. After checking your server and installing Redis, you'll configure
    authentication and append-only persistence while keeping Redis bound to loopback
    addresses. You'll connect through an SSH tunnel, work with common data types, and
    verify that your data survives a restart. Finally, you'll measure server delays,
    client round-trip latency, and throughput under load.
  faqs:
  - question: Why doesn't Redis need to listen on the server network address?
    answer: >-
      You reach Redis through the SSH tunnel, which forwards your connection to a loopback
      address on the server. You don't need Redis to accept connections on the server
      network address or open port `6379` to inbound traffic.
  - question: Why can client latency be much higher than intrinsic latency?
    answer: >-
      You measure intrinsic latency on the Arm server without connecting to Redis. Your
      client round-trip measurement also includes the network, Redis processing, and SSH
      tunnel overhead. Keep your client location and network path fixed when comparing
      tuning changes.
  - question: Which Redis account should I use for application access?
    answer: >-
      Use `appuser` for application access and `admin` to manage Redis. With `appuser`,
      you can work with data but can't run commands that Redis classifies as dangerous, such as
      `CONFIG` and `FLUSHALL`.
  - question: Where do I run the client commands after opening the SSH tunnel?
    answer: >-
      Open a separate terminal on your local client and run `redis-cli` there. Connect to
      the local end of the tunnel at `127.0.0.1:6379`. Keep the SSH session open to
      forward your local connection to Redis on the Arm server.
  - question: Why does my data survive a Redis restart?
    answer: >-
      You enable append-only file (AOF) persistence to save writes to disk. After a
      restart, you can read back the data that Redis restores by replaying those writes. Check
      the greeting, user role, and job-list length to verify the restored values.
# END generated_summary_faq

author: 
    - Elham Harirpoush
    - Jason Andrews

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
subjects: Databases
platforms:
  - AWS Graviton
  - Microsoft Azure Cobalt
  - Google Axion
  - Oracle Cloud Infrastructure (OCI) Ampere Compute
  - Arm AGI CPU
armips:
    - Neoverse
operatingsystems:
    - Linux
tools_software_languages:
    - Redis
    - memtier_benchmark

further_reading:
    - resource:
        title: Redis documentation
        link: https://redis.io/docs/latest/
        type: documentation
    - resource:
        title: Redis ACL documentation
        link: https://redis.io/docs/latest/operate/oss_and_stack/management/security/acl/
        type: documentation
    - resource:
        title: Redis persistence
        link: https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/
        type: documentation
    - resource:
        title: memtier_benchmark
        link: https://github.com/redis/memtier_benchmark
        type: website
    - resource:
        title: Tune Redis performance on Arm
        link: /learning-paths/servers-and-cloud-computing/redis_tune/
        type: learningpath

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---

