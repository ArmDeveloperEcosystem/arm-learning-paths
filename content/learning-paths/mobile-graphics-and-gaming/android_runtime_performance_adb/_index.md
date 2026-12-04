---
title: Analyze Android runtime performance on Arm using adb
description: Use adb and Perfetto to collect PhotoTalk runtime measurements on an Arm-based Android device, then plot and interpret the results.
    
minutes_to_complete: 90

who_is_this_for: This is an introductory topic for Android developers who want to collect and interpret LiteRT-LM runtime measurements on an Arm-based device.

learning_objectives: 
    - Connect to an Android device over wireless ADB and install a reference application.
    - Extract key runtime performance metrics from an application.
    - Visualise performance by plotting graphs from collected data.
    - Create a consolidated analysis pipeline using Jupyter Notebook.

prerequisites:
    - A macOS development host with Python 3.10 or later, Git, curl, and Homebrew installed
    - An Arm-based Android device with Android 11 or later, at least 6 GB of RAM, and at least 8 GB of free storage
    - The host and Android device connected to the same Wi-Fi network
    - Basic understanding of how to create and run Jupyter Notebooks

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-11-16T14:03:08Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: e37c08b32761ed7070a526ef01709ed90b65020241fdbea1440c54866be8748f
  summary_generated_at: '2026-11-16T14:03:08Z'
  summary_source_hash: e37c08b32761ed7070a526ef01709ed90b65020241fdbea1440c54866be8748f
  faq_generated_at: '2026-11-16T14:03:08Z'
  faq_source_hash: e37c08b32761ed7070a526ef01709ed90b65020241fdbea1440c54866be8748f
  summary: >-
    You'll build a repeatable workflow to measure and interpret LiteRT-LM runtime
    performance on an Arm-based Android device. After setting up a macOS host and wireless `adb`,
    you'll instrument and install an app called PhotoTalk. You'll then use Perfetto and a Jupyter Notebook to capture
    inference, memory, temperature, and available battery measurements. Finally, you'll plot the
    results and interpret runtime behavior while accounting for whole-device power estimates.
  faqs:
  - question: How do I know that the device is ready for wireless adb?
    answer: >-
      After enabling **Wireless debugging** in **Developer options**, pair and connect your host
      by using the addresses that are shown on the device. Run `adb devices` and confirm that the connection
      address appears with the `device` state. Pairing alone doesn't confirm an active connection.
  - question: Should I keep the USB cable connected while collecting data?
    answer: >-
      No. Use wireless `adb` and disconnect the USB cable before monitoring. This avoids USB
      charging, which can distort power measurements.
  - question: Which parts of PhotoTalk do I modify to log LiteRT-LM metrics?
    answer: >-
      In `LiteRtLmHelper.kt`, set `ExperimentalFlags.enableBenchmark = true` before
      `newEngine.initialize()`. Record the start time before `conv.sendMessageAsync(...)`, then
      call `conv.getBenchmarkInfo()` in `onDone()` and log the metrics.
  - question: What should I do in PhotoTalk before starting a capture?
    answer: >-
      Check that **Model File Path (.litertlm)** shows `/sdcard/Download/gemma-4-E2B-it.litertlm`.
      Select **CPU** for your first run, tap **Initialize Engine**, and wait for
      `LiteRT-LM Ready (CPU). Select an image!`. Have a non-sensitive image ready, then tap
      **Select Image** after monitoring starts so the inference is captured.
  - question: What result should I expect after running the monitoring script?
    answer: >-
      You should find a timestamped `runtime-perf-TIMESTAMP/` directory under `$WORK/data/` with
      a Perfetto trace, logs, CSV measurements, and `summary.txt`. The short smoke test has no
      inference data unless you use PhotoTalk during it. After the full capture, check that
      `inference_count=` is greater than zero, then plot the available measurements in JupyterLab.
# END generated_summary_faq

author: Dylan Rees

# New Learning Paths are opted in for the next manual generated summary/FAQ run.
# The generator resets this to false after a successful write.
generate_summary_faq: false

# Optional one-shot controls: set either field to true to regenerate just that
# generated section the next time the summary/FAQ tool runs. The tool resets
# them to false after a successful write.
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
subjects: Performance and Architecture
armips:
    - Cortex-A
tools_software_languages:
    - Bash
    - Python
    - Jupyter Notebook
    - ADB
    - Perfetto
operatingsystems:
    - Android
    - macOS

further_reading:
    - resource:
        title: Run apps on a hardware device
        link: https://developer.android.com/studio/run/device
        type: documentation
    - resource:
        title: LiteRT for Android
        link: https://ai.google.dev/edge/litert/android
        type: documentation
    - resource:
        title: perfetto
        link: https://developer.android.com/tools/perfetto
        type: documentation
    - resource:
        title: Overview of measuring app performance
        link: https://developer.android.com/topic/performance/measuring-performance
        type: documentation

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---

