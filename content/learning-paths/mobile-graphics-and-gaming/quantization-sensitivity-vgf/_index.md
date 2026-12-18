---
title: Analyze quantization error with ExecuTorch and Arm VGF

description: Use ExecuTorch, Google Model Explorer, and the Arm VGF quantizer to locate INT8 error, test FP32 fallbacks, and validate mixed-precision choices.

minutes_to_complete: 90

who_is_this_for: This is an advanced topic for machine learning developers familiar with Python and PyTorch who want to investigate accuracy loss after quantizing a model for the VGF backend on a Mali GPU with dedicated neural accelerators (NX), such as Arm Mali G2-Ultra NX.

learning_objectives:
    - Measure per-layer INT8 quantization error against an FP32 reference with the Arm Vulkan Graph Format (VGF) quantizer.
    - Locate layers with high quantization error in Google Model Explorer.
    - Measure how individual FP32 layers change model output and validate mixed precision on new inputs.
    - (Optional) Apply the workflow to DeiT-Tiny and compare numerical agreement with classification accuracy.

prerequisites:
    - A computer running Ubuntu 24.04 with at least 5 GB of free storage
    - Ability to read Python, follow data through PyTorch modules, and interpret numerical model outputs
    - (Optional) Access to additional storage and a Hugging Face account for the optional DeiT-Tiny investigation
    - (Optional) Acceptance of the ImageNet Terms of Access (non-commercial research and educational use) for the optional DeiT-Tiny investigation

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-18T20:36:35Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-6.2-sol
  prompt_template: summary-faq-v3
  source_hash: 2596c6ecd5c4356cbceee705a727b6d66e06e43000a8aea9d650c0c9385de029
  summary_generated_at: '2026-12-18T20:36:35Z'
  summary_source_hash: 2596c6ecd5c4356cbceee705a727b6d66e06e43000a8aea9d650c0c9385de029
  faq_generated_at: '2026-12-18T20:36:35Z'
  faq_source_hash: 2596c6ecd5c4356cbceee705a727b6d66e06e43000a8aea9d650c0c9385de029
  summary: >-
    You'll analyze INT8 quantization error with ExecuTorch and Arm VGF tools to evaluate
    mixed-precision choices. After setting up your environment, you'll measure per-layer error
    and inspect it in Google Model Explorer. You'll test one FP32 layer at a time, then
    validate your selection on fresh inputs. Optionally, you'll investigate DeiT-Tiny and
    compare numerical agreement with classification accuracy.
  faqs:
  - question: What should I look for in the JSON from the two-layer example?
    answer: >-
      Use the per-layer metrics to locate differences between INT8 outputs and the FP32
      reference. Compare the final-output metrics to assess the effect of keeping each layer
      in FP32.
  - question: Which script should I edit to add the Model Explorer visualization?
    answer: >-
      Copy the original example to `inspect_layers.py` and add the visualization call to your
      copy. You can then investigate the graph without editing the original example.
  - question: Can quantization error at one layer come from an earlier operation?
    answer: >-
      Yes. Follow the connections in Model Explorer to trace how error can carry through your
      model. For example, you can see error at `fc2` that includes differences carried forward
      from `fc1`. Test each candidate layer in FP32 to measure its effect on your final output.
  - question: Does selecting multiple candidates keep them all in FP32 together?
    answer: >-
      When you select multiple candidates, you run a separate experiment for each one. You
      keep only that candidate in FP32 while leaving the other layers quantized.
  - question: Why should I validate my precision choice on fresh inputs?
    answer: >-
      Validate your choice with inputs that you reserved before ranking layers. You can see a small
      gain on the assessment batches that doesn't hold on fresh inputs, as the [two-layer example shows](/learning-paths/mobile-graphics-and-gaming/quantization-sensitivity-vgf/evaluate-mixed-precision/#test-your-choice-on-new-inputs).
      Compare both configurations against the FP32 reference and keep INT8 if
      FP32 gives you no proven benefit.
# END generated_summary_faq

author: Elena Zhelezina

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

skilllevels: Advanced
subjects: AI/ML
armips:
    - Mali
tools_software_languages:
    - ExecuTorch
    - PyTorch
    - Python
    - VGF
    - Google Model Explorer
    - NX
operatingsystems:
    - Linux

further_reading:
    - resource:
        title: ExecuTorch VGF quantization sensitivity example
        link: https://github.com/pytorch/executorch/blob/v1.6.0/examples/arm/vgf_quantization_sensitivity_toy_example.py
        type: website
    - resource:
        title: Visualize Arm models in Model Explorer
        link: https://github.com/pytorch/executorch/blob/v1.6.0/examples/arm/model-explorer.md
        type: documentation
    - resource:
        title: Inspect Arm model artifacts with Google Model Explorer
        link: /learning-paths/cross-platform/explore-model-artifacts-with-model-explorer/
        type: learningpath
    - resource:
        title: Classify pet images with DeiT-Tiny and Arm VGF using ExecuTorch
        link: /learning-paths/mobile-graphics-and-gaming/deploy-deit-tiny-with-vgf/
        type: learningpath

### FIXED, DO NOT MODIFY
weight: 1
layout: "learningpathall"
learning_path_main_page: "yes"
---
