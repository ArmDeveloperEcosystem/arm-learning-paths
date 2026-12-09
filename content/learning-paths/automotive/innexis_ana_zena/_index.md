---
title: Create an Arm Zena CSS virtual platform on Siemens Innexis ANA
description: With Siemens Innexis ANA 2026.2, start a Zena CSS virtual platform, boot EWAOL Linux, connect to the guest, and exchange a file.

minutes_to_complete: 60

who_is_this_for: Automotive and embedded Linux developers with access to an Innexis Architecture Native Acceleration (ANA) chamber.

learning_objectives:
    - Create and start an Arm Zena CSS virtual platform in Innexis ANA.
    - Identify the boot consoles, verify Edge Workload Abstraction and Orchestration Layer (EWAOL) Linux boot, and inspect the guest environment.
    - Connect to the Linux guest through the ANA authorized SSH tunnel.
    - Exchange a test file with the Linux guest and check its contents. 
prerequisites:
    - Access to an operating Siemens Innexis ANA chamber with the Arm-Zena-CSS vSoC and its EWAOL software stack
    - Permission to use the chamber and its supplied software assets
    - Basic familiarity with the Linux command line
    - A local SSH client and a public key that you can authorize for the selected virtual platform

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-01T15:24:16Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 002a3e08868adc771f2cbd588ae818f80ce2749a54dc5f75cc390012294dd953
  summary_generated_at: '2026-12-01T15:24:16Z'
  summary_source_hash: 002a3e08868adc771f2cbd588ae818f80ce2749a54dc5f75cc390012294dd953
  faq_generated_at: '2026-12-01T15:24:16Z'
  faq_source_hash: 002a3e08868adc771f2cbd588ae818f80ce2749a54dc5f75cc390012294dd953
  summary: >-
    You'll create an Arm Zena CSS virtual platform in Siemens Innexis ANA, boot its EWAOL Linux
    guest, and verify console, SSH, and file access. First, you'll create a project and configure
    Host Access before starting it. Then, you'll inspect the boot consoles and Linux environment, and
    use ANA port mapping to connect through an authorized SSH tunnel. Finally, you'll exchange a test file
    through a 9p share.
  faqs:
  - question: Which console should I use to run Linux commands?
    answer: >-
      Use the **Primary Compute** console after EWAOL Linux reaches its login prompt. You can
      inspect the **RSE**, **Safety Island**, and **Primary Compute Secure** consoles to follow
      the boot handoff, but run Linux commands only in **Primary Compute**.
  - question: How do I know which TCP port to SSH into?
    answer: >-
      In **Lab Manager > Networking > Port Mapping** (or **Device Access Ports**), select your
      virtual platform. Use the external TCP port whose **target port** is `22`. Read the current
      mapping in ANA each time because ports from another project might differ.
  - question: What should I check if SSH fails to connect?
    answer: >-
      Check `sshd.socket` and the authorized tunnel, then compare the ANA target IP with the guest
      address shown by `ip -4 -br addr`. If the mapped address is absent, add it to `eth0` using
      the guest subnet prefix. Confirm the external port maps
      to guest port `22`. If the tunnel still fails, give the chamber administrator the current
      mapping and a redacted error.
  - question: When do I set up Host Access for the 9p share?
    answer: >-
      Configure **Host Access** before you start the virtual platform. Select the intended project
      folder for **Host Filesystem - Access Path**. Set **Host Filesystem - Guest Mount ID** to
      **share**. ANA disables **Browse** while the platform is running.
  - question: How do I verify the shared file was transferred correctly?
    answer: >-
      Create `lp1-check.txt` on your local computer, then upload it to the ANA workspace folder
      selected for **Access Path**. Mount the 9p share in the guest and check the file contents
      with `cat`. To verify the return trip, create `lp1-return.txt` in the guest, then download
      it from the workspace and check its contents.
# END generated_summary_faq

author: Odin Shen

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
subjects: Containers and Virtualization
armips:
    - Cortex-A
    - Cortex-R
    - Cortex-M
tools_software_languages:
    - Arm Zena CSS
    - Siemens Innexis ANA
    - SSH
operatingsystems:
    - Linux

further_reading:
    - resource:
        title: Run local LLM inference with llama.cpp on Arm Zena CSS
        link: /learning-paths/automotive/innexis_zena_llamacpp/
        type: learning-path
    - resource:
        title: Build a camera-to-VLM pipeline on Arm Zena CSS
        link: /learning-paths/automotive/innexis_zena_camera_vlm/
        type: learning-path
    - resource:
        title: Run industrial AI visual inspection on Siemens Innexis ANA
        link: /learning-paths/automotive/visual-inspection-with-siemens-ana/
        type: learning-path

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
