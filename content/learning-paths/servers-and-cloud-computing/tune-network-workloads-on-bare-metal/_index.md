---
title: Tune network workloads on Arm-based bare-metal instances

minutes_to_complete: 60

who_is_this_for: This is an advanced topic for engineers who want to tune the performance of network workloads on Arm Neoverse-based bare-metal instances.

learning_objectives: 
    - Set up Apache Tomcat and wrk2 to benchmark HTTP on an Arm Neoverse bare‑metal host.
    - Establish a reproducible baseline baseline (file‑descriptor limits, logging, thread counts, fixed core set).
    - Tune network interface controller (NIC) queue count to match available cores and measure impact.
    - Improve non-uniform memory access (NUMA) locality by placing Tomcat on the NIC NUMA node and aligning worker threads with cores.
    - Compare input–output memory management unit (IOMMU) strict mode and IOMMU passthrough mode.
    - Select the configuration that delivers the best performance for your workload.

prerequisites:
    - An Arm Neoverse-based bare-metal server running Ubuntu 24.04 to run Apache Tomcat
    - Access to an x86_64 bare-metal server running Ubuntu 24.04 to run `wrk2`
    - Basic familiarity with Java applications

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-07T22:34:18Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 25f01a715769fc9f0af34f6e84c7d9cad017023bc89ef9eb6b3a9b92514c02f2
  summary_generated_at: '2026-12-07T22:34:18Z'
  summary_source_hash: 25f01a715769fc9f0af34f6e84c7d9cad017023bc89ef9eb6b3a9b92514c02f2
  faq_generated_at: '2026-12-07T22:34:18Z'
  faq_source_hash: 25f01a715769fc9f0af34f6e84c7d9cad017023bc89ef9eb6b3a9b92514c02f2
  summary: >-
    You'll benchmark Apache Tomcat on an Arm Neoverse bare-metal server, then test network tuning changes
    against a baseline. First, you'll prepare Tomcat and wrk2, set file-descriptor limits, disable access logging,
    and adjust thread counts. Next, you'll vary NIC queue counts and NUMA placement before comparing IOMMU
    settings. You'll repeat the same HTTP load test to assess throughput and latency after each change.
  faqs:
  - question: How do I prevent “too many open files” errors during the test?
    answer: >-
      Increase the file-descriptor limit on both the Tomcat server and wrk2 client. Run `ulimit -n 65535`
      before the load test.
  - question: How do I know that my baseline is ready before tuning?
    answer: >-
      Use the baseline input–output memory management unit (IOMMU) settings, disable access logging, and record your CPU and Tomcat thread
      settings. Keep the load-test command and other conditions consistent while testing each change.
  - question: Which NIC queue count should I use when I reserve a subset of CPUs for Tomcat?
    answer: >-
      Start by matching the network interface controller (NIC) queue count to the CPUs that are allocated to Tomcat. Then, run the same load
      test and compare throughput and latency with your baseline.
  - question: How do I check NUMA topology and decide where to place Tomcat?
    answer: >-
      Run `numactl -H` to inspect the nodes. Place Tomcat on the NIC non-uniform memory access (NUMA) node. Align its worker
      threads with cores there.
  - question: How should I configure IOMMU for this benchmark?
    answer: >-
      Compare the baseline with the documented `iommu.strict=0` and `iommu.passthrough=1` kernel settings.
      Repeat the same load test after rebooting, and use your measurements to choose a setting.
# END generated_summary_faq

author:
    - Ying Yu
    - Ker Liu
    - Rui Chang

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Advanced
subjects: Performance and Architecture
armips:
    - Neoverse
tools_software_languages:
    - Apache Tomcat
    - wrk2
    - OpenJDK 21
operatingsystems:
    - Linux

further_reading:
  - resource:
      title: OpenJDK Wiki 
      link: https://wiki.openjdk.org/
      type: documentation

  - resource:
      title: Apache Tomcat documentation
      link: https://tomcat.apache.org/tomcat-11.0-doc/index.html
      type: documentation

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
