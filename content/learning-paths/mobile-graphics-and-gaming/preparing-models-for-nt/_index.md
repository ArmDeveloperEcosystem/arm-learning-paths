---
title: Prepare models for neural graphics with Arm neural technology
description: Learn how to prepare PyTorch models ahead of time using the ExecuTorch VGF backend, generate TOSA and VGF artifacts, and inspect the results for neural graphics workflows.

minutes_to_complete: 45

who_is_this_for: This Learning Path is for developers who want to prepare PyTorch models for use with Arm neural technology in neural graphics applications. You’ll learn how to convert and inspect models using prebuilt tools on Linux and macOS.

learning_objectives:
    - Build and export a PyTorch model for ExecuTorch
    - Generate `.vgf` artifacts with the ExecuTorch VGF backend
    - Visualize model structure and generated artifacts using Model Explorer
    - Inspect Tensor Operator Set Architecture (TOSA) intermediate representation when you need to debug operator lowering
    - Generate a serialized ExecuTorch `.pte` program containing the VGF data

prerequisites:
    - Basic PyTorch and Python experience
    - A Linux machine or macOS machine with Apple Silicon
    - Python 3.12 or 3.13 (Python 3.12 recommended)

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-04T20:34:06Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: df66b24a57a7fe852d4bebb48bc0865cd235c4a699fbfba1200b30721a42b9fa
  summary_generated_at: '2026-12-04T20:34:06Z'
  summary_source_hash: df66b24a57a7fe852d4bebb48bc0865cd235c4a699fbfba1200b30721a42b9fa
  faq_generated_at: '2026-12-04T20:34:06Z'
  faq_source_hash: df66b24a57a7fe852d4bebb48bc0865cd235c4a699fbfba1200b30721a42b9fa
  summary: >-
    You’ll prepare a PyTorch model for neural graphics using the ExecuTorch VGF backend. Starting
    with a simple `AddSigmoid` model, you’ll export the graph, lower it to TOSA, and generate VGF
    using the Arm ML SDK Model Converter. You’ll also create a serialized ExecuTorch `.pte` program
    and use Model Explorer to inspect the generated artifacts, including the intermediate TOSA
    representation.
  faqs:
  - question: What result should I expect after exporting the reference PyTorch model?
    answer: >-
      You should see an exported file named `add_sigmoid.pt2` in your working directory. This file
      is the starting point for the ExecuTorch conversion step.
  - question: After running the ExecuTorch VGF backend conversion, what artifacts are generated?
    answer: >-
      You'll generate a serialized ExecuTorch `as-vgf.pte` program containing
      the VGF data, along with intermediate TOSA and `.vgf` files saved in the
      `executorch-model/` directory for inspection.
  - question: How do I verify that Model Explorer and its adapters installed correctly?
    answer: >-
      Run `python -m pip check` in your active virtual environment to verify
      that the installed packages have no conflicting dependencies.
      Then launch Model Explorer using the command provided in the Learning Path
      to confirm that it starts successfully with the required adapters.
  - question: Which files do I open in Model Explorer to inspect the converted outputs?
    answer: >-
      Open the generated `.vgf` file, the serialized `as-vgf.pte` program,
      and the intermediate `.tosa` file in Model Explorer. Launch Model Explorer
      with the TOSA and PTE extensions; the VGF adapter loads automatically.
      Use the graph selector to switch between the artifacts.
  - question: Does this Learning Path execute the model at runtime?
    answer: >-
      No. You'll generate and inspect the TOSA, VGF, and `.pte` artifacts.
      You'll execute the model later, outside the scope of this Learning Path.
# END generated_summary_faq

author:
    - Joshua Marshall-Law
    - Barbara Corriero

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
subjects: AI/ML
armips:
    - Mali
tools_software_languages:
    - ExecuTorch
    - PyTorch
    - Model Explorer
    - Vulkan
    - TOSA
    - VGF
    - NX
operatingsystems:
    - Linux
    - macOS

further_reading:
    - resource:
        title: Fine-tune neural graphics models using Model Gym
        link: /learning-paths/mobile-graphics-and-gaming/model-training-gym/
        type: learningpath
    - resource:
        title: Quantize neural upscaling models with ExecuTorch
        link: /learning-paths/mobile-graphics-and-gaming/quantize-neural-upscaling-models/
        type: learningpath
    - resource:
      title: Classify pet images with DeiT-Tiny and Arm VGF using ExecuTorch
      link: /learning-paths/mobile-graphics-and-gaming/deploy-deit-tiny-with-vgf/
      type: learningpath
    - resource:
        title: Enable neural graphics using ML Extensions for Vulkan
        link: /learning-paths/mobile-graphics-and-gaming/vulkan-ml-sample/
        type: learningpath
    - resource:
        title: Enable Neural Super Sampling for Unreal Engine with ML Extensions
        link: /learning-paths/mobile-graphics-and-gaming/nss-unreal/
        type: learningpath
    - resource:
        title: Running a test with the Scenario Runner
        link: /learning-paths/mobile-graphics-and-gaming/vulkan-ml-sample/4-scenario-runner/
        type: learningpath
    - resource:
        title: Neural Graphics Development Kit
        link: https://developer.arm.com/mobile-graphics-and-gaming/neural-graphics
        type: website
    - resource:
        title: VGF library (GitHub)
        link: https://github.com/arm/ai-ml-sdk-vgf-library
        type: code

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
