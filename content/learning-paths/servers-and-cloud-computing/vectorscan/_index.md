---
title: Build Vectorscan and run Snort 3 on Arm

minutes_to_complete: 15

who_is_this_for: This is an introductory topic for software developers using Hyperscan who want to migrate to Arm.

learning_objectives:
    - Install and run Vectorscan on an Arm-based instance.
    - Install and run Snort 3 on your instance.
    - Run Snort 3 with Vectorscan on capture files and and measure performance.

prerequisites:
    - An [Arm based instance](/learning-paths/servers-and-cloud-computing/csp/) from a cloud service provider or an Arm server with Ubuntu 20.04 or Ubuntu 22.04 installed.

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-07T22:32:59Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 1c3250e0308030261b89216f9b8984deaebc84f977409859ba130700fd9f2560
  summary_generated_at: '2026-12-07T22:32:59Z'
  summary_source_hash: 1c3250e0308030261b89216f9b8984deaebc84f977409859ba130700fd9f2560
  faq_generated_at: '2026-12-07T22:32:59Z'
  faq_source_hash: 1c3250e0308030261b89216f9b8984deaebc84f977409859ba130700fd9f2560
  summary: >-
    You'll install Vectorscan on an Arm-based Ubuntu server and use it with Snort 3 for packet inspection.
    First, you'll build and run Vectorscan, then install Snort and its dependencies. After checking that
    Snort reports Hyperscan support, you'll process a capture file with the Hyperscan search method enabled.
    You can use the resulting packet statistics and runtime as a baseline for your environment.
  faqs:
  - question: Do I need to set up Vectorscan before installing Snort 3?
    answer: >-
      Yes. Build and run Vectorscan first, then install Snort 3 and configure it to use the Hyperscan
      search method.
  - question: Why use Vectorscan instead of Hyperscan on Arm?
    answer: >-
      Use Vectorscan because it extends Hyperscan support to Arm. It's a fork of Hyperscan,
      which targets x86_64, and lets you use the Snort 3 Hyperscan integration on your Arm server.
  - question: Does the Snort 3 test require live network traffic?
    answer: >-
      No. Download and decompress a packet capture file, then pass it to Snort with
      `-r maccdc2012_00001.pcap`. You process the saved packets in this test.
  - question: What should I measure when I run Snort 3 on a capture file with Vectorscan?
    answer: >-
      Record the time Snort takes to process the capture file, and review its packet statistics. Use
      the same file and settings when comparing runs.
  - question: Can I follow the same steps on different Arm-based cloud instances?
    answer: >-
      You can follow the Ubuntu-on-Arm steps on an Arm server or compatible cloud instance that meets
      the stated prerequisites. Check provider-specific package and network differences if you adapt
      them.
# END generated_summary_faq

author: Pareena Verma

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
subjects: Libraries
platforms:
  - AWS Graviton
  - Microsoft Azure Cobalt
  - Google Axion
  - Oracle Cloud Infrastructure (OCI) Ampere Compute
armips:
    - Neoverse
tools_software_languages:
    - Vectorscan
operatingsystems:
    - Linux

test_images:
- ubuntu:latest
test_link: https://github.com/armflorentlebeau/arm-learning-paths/actions/runs/4312122327
test_maintenance: true

further_reading:
    - resource:
        title: Snort documentation
        link: https://www.snort.org/documents
        type: documentation
    - resource:
        title: Accelerate Deep Packet Inspection with Neon on Arm
        link: https://developer.arm.com/community/arm-community-blogs/b/servers-and-cloud-computing-blog/posts/accelerating-deep-packet-inspection-with-neon-on-arm-neoverse
        type: blog

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
