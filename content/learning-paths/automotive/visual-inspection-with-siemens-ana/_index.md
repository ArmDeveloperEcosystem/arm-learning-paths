---
title: Run industrial AI visual inspection on Siemens Innexis ANA
description: Use simulated conveyor footage to inspect gears on an Arm Zena CSS virtual platform and check a prediction against the batch manifest.

minutes_to_complete: 30

who_is_this_for: Industrial AI developers building camera-based inspection applications and engineers testing workload functionality before Arm-based hardware is available. 

learning_objectives:
    - Generate a conveyor video and use it as the Innexis virtual camera input.
    - Download and verify the Arm-optimized Qwen model and its vision projector.
    - Build the inspection application with CMake on an Arm Linux guest.
    - Run a gear inspection and compare the dashboard prediction with the batch manifest of the simulator.

prerequisites:
    - Completion of the [introductory Innexis Architecture Native Acceleration (ANA) Learning Path](/learning-paths/automotive/innexis_ana_zena)
    - Access to a Zena CSS virtual platform
    - A host workstation with OpenSSH, a shell, and a desktop browser

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-08T21:43:41Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: d314ff23504dabb3b66f9db0dde008ab966ea90b70f9f4cd4ac9f7efed05059a
  summary_generated_at: '2026-12-08T21:43:41Z'
  summary_source_hash: d314ff23504dabb3b66f9db0dde008ab966ea90b70f9f4cd4ac9f7efed05059a
  faq_generated_at: '2026-12-08T21:43:41Z'
  faq_source_hash: d314ff23504dabb3b66f9db0dde008ab966ea90b70f9f4cd4ac9f7efed05059a
  summary: >-
    You'll run a gear-inspection application on Arm Zena CSS with Siemens Innexis ANA and compare
    predictions with a batch manifest. First, you'll generate conveyor footage, connect the virtual
    camera, and forward dashboard ports. Then, you'll download and verify the Qwen model and vision
    projector before building the application with CMake. Finally, you'll inspect gears, compare
    predictions with the manifest, and read completed inspections through the results API.
  faqs:
  - question: Which Qwen model format should I use with llama.cpp?
    answer: >-
      Use the Arm CPU-optimized Qwen3.5-2B model quantized to Q4_K_M GGUF with its matching vision
      projector. Use the projector to convert gear images into model input. Keep both downloaded
      filenames and their directory so that the launcher can find them.
  - question: How do I compare a prediction with the simulator batch manifest?
    answer: >-
      Select **View image** for a completed inspection and compare its serial number, batch number,
      and tooth condition with **Ground-truth batch manifest** in the simulator. 
  - question: How can I read completed inspections without using the dashboard?
    answer: >-
      Query `http://127.0.0.1:8090/api/results` from the Zena dashboard terminal. You'll receive
      a JSON array with one entry per completed inspection. You might receive an empty array
      while the first result is pending.
  - question: How can I adapt the application to inspect a different defect?
    answer: >-
      Update the inspection prompt in `dashboard/qwen_worker.py` to describe your defect.
      If you introduce a new condition, update the accepted worker labels and the dashboard
      labels to match. For a different part or background, adapt the detection and cropping
      logic in `inspection/gear_capture.cpp`.
  - question: How do I save the results before stopping inspection?
    answer: >-
      Select **Stop** to stop capture and inference, then select **Reset** to archive your results
      under `/tmp/gear-inspection/history/`. You can then close the dashboard tab and stop
      the inspection services.
# END generated_summary_faq

author: 
    - Kieran Hejmadi
    - Pramod Mynampati

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false
skilllevels: Advanced
subjects: AI/ML
armips:
    - Zena CSS
tools_software_languages:
    - Siemens Innexis ANA
    - llama.cpp
    - GStreamer
operatingsystems:
    - Linux
further_reading:
    - resource:
        title: Create an Arm Zena CSS virtual platform on Siemens Innexis ANA
        link: /learning-paths/automotive/innexis_ana_zena/
        type: learning-path
    - resource:
        title: Run local LLM inference with llama.cpp on Arm Zena CSS
        link: /learning-paths/automotive/innexis_zena_llamacpp/
        type: learning-path
    - resource:
        title: Build a camera-to-VLM pipeline on Arm Zena CSS
        link: /learning-paths/automotive/innexis_zena_camera_vlm/
        type: learning-path
    - resource:
        title: Arm AI Portal
        link: https://developer.arm.com/ai
        type: website

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
