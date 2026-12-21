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


author: 
    - Elham Harirpoush
    - Jason Andrews

generate_summary_faq: true
rerun_summary: true
rerun_faqs: true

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

