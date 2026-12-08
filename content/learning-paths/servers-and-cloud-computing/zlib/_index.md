---
title: Improve data compression performance on Arm servers with zlib-ng

description: Learn how to build and use zlib-ng on Arm servers, using its Neon SIMD and ARMv8 CRC32 optimizations to improve compression performance compared to the system default zlib.

minutes_to_complete: 30

who_is_this_for: This is an introductory topic for software developers who want to improve data compression performance on Arm servers by replacing the default zlib with zlib-ng, an actively maintained fork that includes Neon SIMD and ARMv8 CRC32 optimizations.

learning_objectives:
- Build zlib-ng in zlib-compatible mode on an Arm server.
- Run example applications using zlib-ng as a drop-in replacement.
- Measure and analyze performance improvements with zlib-ng.

prerequisites:
- An Arm Linux computer or an [Arm based instance](/learning-paths/servers-and-cloud-computing/csp/) from a cloud service provider running Ubuntu 22.04 or Ubuntu 24.04

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-07T22:32:11Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: b9111ed3f866fc574a5cbb11c8c49e39ad957994e78b943da09308f708130f9d
  summary_generated_at: '2026-12-07T22:32:11Z'
  summary_source_hash: b9111ed3f866fc574a5cbb11c8c49e39ad957994e78b943da09308f708130f9d
  faq_generated_at: '2026-12-07T22:32:11Z'
  faq_source_hash: b9111ed3f866fc574a5cbb11c8c49e39ad957994e78b943da09308f708130f9d
  summary: >-
    You'll build zlib-ng on an Arm Linux server and compare it with the system zlib. First, you'll compile zlib-ng in
    compatible mode, then run the same Python compression script with each library. You'll compare elapsed
    times for a large input file and use `perf` to inspect where the application spends time. You can
    use the measurements to assess the change on your own system.
  faqs:
  - question: Do I need to change my Python script to use zlib-ng?
    answer: >-
      No. Use the same Python compression script with the system zlib and with zlib-ng in compatible
      mode, then compare elapsed times.
  - question: Where do I create the example files, and which file should I compress?
    answer: >-
      Create the example files in your home directory. Compress the same generated large input
      file in both runs.
  - question: How should I compare performance between the system zlib and zlib-ng?
    answer: >-
      Run the same compression command once with the system zlib and once with zlib-ng. Compare elapsed
      time while keeping the input and environment consistent.
  - question: How do I select zlib-ng for a single compression run?
    answer: >-
      Run `time LD_PRELOAD=/usr/local/lib/libz.so.1 python ./zip.py`. Use `LD_PRELOAD` to load
      the zlib-compatible build of zlib-ng before the system library for that command.
  - question: Can I compare compression speed by using flame graph widths?
    answer: >-
      No. Use flame graph widths to compare the share of time spent in functions within each run.
      Compare elapsed time and `perf stat` cycle counts to assess speed differences between runs.
# END generated_summary_faq

author: Pareena Verma

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

test_images:
- ubuntu:latest
test_link:
test_maintenance: true

### Tags
armips:
- Neoverse
skilllevels: Introductory
subjects: Libraries
operatingsystems:
- Linux
tools_software_languages:
- zlib

further_reading:
    - resource:
        title: zlib-ng on GitHub
        link: https://github.com/zlib-ng/zlib-ng
        type: documentation
    - resource:
        title: Improving zlib-cloudflare and comparing performance with other zlib forks
        link: https://aws.amazon.com/blogs/opensource/improving-zlib-cloudflare-and-comparing-performance-with-other-zlib-forks/
        type: blog

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
