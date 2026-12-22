---
title: Run local LLM inference with llama.cpp on Arm Zena CSS
    
description: Build llama.cpp in a Zena CSS Linux guest, verify a text model, and run two recorded CPU inference requests.

minutes_to_complete: 15

who_is_this_for: AI and application developers who can access a Zena CSS virtual platform in Siemens Innexis Architecture Native Acceleration (ANA).

learning_objectives:
    - Check that the Zena CSS Linux guest has the tools and storage that are needed for a CPU AI workload.
    - Build and identify a fixed llama.cpp revision in the guest.
    - Verify the identity of one GGUF text model before using it.
    - Run two controlled inference requests and compare their results.

prerequisites:
    - Access to a running Arm Zena CSS virtual platform
    - Access to the Edge Workload Abstraction and Orchestration Layer (EWAOL) Linux guest of the virtual platform in Siemens Innexis ANA
    - A C or C++ compiler, Make, Git, and a SHA-256 utility
    - A working guest console or authorized SSH connection, plus a way to transfer files to and from the guest
    - Outbound HTTPS access from the guest to GitHub and Hugging Face for the download and build workflow
    - Permission to obtain the selected llama.cpp source and text model
    - Basic Linux command-line knowledge
    - Completion of [Create an Arm Zena CSS virtual platform on Siemens Innexis ANA](/learning-paths/automotive/innexis_ana_zena/)

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-11-30T20:42:10Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 0abe4ae31c071180287f6626c4f1495482e7c84e91c201b40623b5b1f8759fed
  summary_generated_at: '2026-11-30T20:42:10Z'
  summary_source_hash: 0abe4ae31c071180287f6626c4f1495482e7c84e91c201b40623b5b1f8759fed
  faq_generated_at: '2026-11-30T20:42:10Z'
  faq_source_hash: 0abe4ae31c071180287f6626c4f1495482e7c84e91c201b40623b5b1f8759fed
  summary: >-
    You'll build llama.cpp in a Zena CSS Linux guest, verify a GGUF model, and run CPU text
    inference. First, you'll check guest tools and storage, and prepare a work directory.
    You'll then make CMake available, build llama.cpp, and verify the checksum of the model file.
    Finally, you'll run two prompts with the same model and settings, then compare the
    generated responses.
  faqs:
  - question: How do I check the guest before building?
    answer: >-
      Run the environment checks to confirm the guest architecture. Use checks to inspect available memory
      and filesystem space, and identify missing build or transfer tools. Use a work directory
      on a filesystem with enough capacity.
  - question: What should I do if CMake isn't found in the guest?
    answer: >-
      Use Kitware CMake 3.28.6 commands to extract CMake under `/opt` and link
      `cmake` under `/usr/local/bin`. Run `cmake --version` to confirm it is available.
  - question: Why does the llama.cpp build need network access?
    answer: >-
      You need network access to clone the source from GitHub. Also, the full build downloads UI assets from
      Hugging Face during compilation. 
  - question: Where should I place the GGUF model, and how do I verify it before use?
    answer: >-
      Set `LP2_MODEL_DIR` under `LP2_WORK_DIR` and check free space. Then, compare `LP2_MODEL_FILE`
      with the expected SHA-256 using `sha256sum -c -`. Continue only when the check reports `OK`.
  - question: What do the two inference requests demonstrate?
    answer: >-
      You run the same CPU command with two prompts. If each request generates text, you've
      confirmed functional text generation in the tested guest. The wording of responses can vary from the examples. These
      requests and responses don't establish answer quality or provide a controlled performance comparison.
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
tools_software_languages:
    - Arm Zena CSS
    - Siemens Innexis ANA
    - llama.cpp
operatingsystems:
    - Linux

further_reading:
    - resource:
        title: Create an Arm Zena CSS virtual platform on Siemens Innexis ANA
        link: /learning-paths/automotive/innexis_ana_zena/
        type: learningpath
    - resource:
        title: Arm Zena Compute Subsystem
        link: https://www.arm.com/products/autonomous-machines/zena-compute-subsystems
        type: documentation
    - resource:
        title: llama.cpp
        link: https://github.com/ggml-org/llama.cpp
        type: documentation
    - resource:
        title: Build a camera-to-VLM pipeline on Arm Zena CSS
        link: /learning-paths/automotive/innexis_zena_camera_vlm/
        type: learningpath
    - resource:
        title: Run industrial AI visual inspection on Siemens Innexis ANA
        link: /learning-paths/automotive/visual-inspection-with-siemens-ana/
        type: learningpath

### FIXED, DO NOT MODIFY
weight: 1
layout: learningpathall
learning_path_main_page: "yes"
---
