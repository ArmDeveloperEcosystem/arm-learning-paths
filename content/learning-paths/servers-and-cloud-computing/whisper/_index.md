---
title: Accelerate Whisper on Arm with Hugging Face Transformers

minutes_to_complete: 15

who_is_this_for: This Learning Path is for software developers familiar with basic machine learning concepts and looking to run the OpenAI Whisper Automatic Speech Recognition (ASR) model efficiently, using an Arm-based cloud instance.

learning_objectives:
    - Install the dependencies for the Whisper ASR Model.
    - Run the Whisper model using Hugging Face Transformers.
    - Enable performance-enhancing features for running the model on Arm CPUs.
    - Evaluate transcript generation times using Whisper.

prerequisites:
    - An [Arm-based compute instance](/learning-paths/servers-and-cloud-computing/intro/) running Ubuntu with 32 cores, 8GB of RAM, and 32GB of disk space
    - Basic knowledge of Python
    - Familiarity with machine learning concepts
    - Familiarity with the fundamentals of the Whisper ASR Model

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-07T22:35:47Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 37c7410b4adc5d8327a770f5bdb426c9f70d2585438ded892385a30898e17c0d
  summary_generated_at: '2026-12-07T22:35:47Z'
  summary_source_hash: 37c7410b4adc5d8327a770f5bdb426c9f70d2585438ded892385a30898e17c0d
  faq_generated_at: '2026-12-07T22:35:47Z'
  faq_source_hash: 37c7410b4adc5d8327a770f5bdb426c9f70d2585438ded892385a30898e17c0d
  summary: >-
    You'll run Whisper speech recognition through Hugging Face Transformers on an Arm server. First, you'll prepare
    an Ubuntu environment, install the Python dependencies, and use the `whisper-large-v3-turbo` model
    to transcribe an audio file. Next, you'll set the performance-related environment variables and run
    the application again. You'll compare transcript generation times to see how the settings affect your
    system.
  faqs:
  - question: Which Whisper model variant should I use?
    answer: >-
      Use `whisper-large-v3-turbo` through Hugging Face Transformers to transcribe an audio file.
  - question: What result should I expect after running the application?
    answer: >-
      You should see a text transcript for your audio input. You can also compare
      transcript generation times.
  - question: How do I enable the Arm-focused performance optimizations?
    answer: >-
      Set environment variables before running the application to configure BF16 math, memory allocation, cache capacity, and thread count.
  - question: How do I confirm that the optimization settings are active?
    answer: >-
      Check that the variables are set in the same shell where you run Whisper, then compare transcript
      generation times before and after. 
  - question: Which platform and OS should I use?
    answer: >-
      You can follow these steps on an Arm server running Ubuntu 24.04. The Learning Path was tested on
      on an AWS `c8g.8xlarge` instance.
# END generated_summary_faq

author: Nobel Chowdary Mandepudi

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
armips:
    - Neoverse
subjects: AI/ML
platforms:
  - AWS Graviton
  - Microsoft Azure Cobalt
  - Google Axion
  - Oracle Cloud Infrastructure (OCI) Ampere Compute
operatingsystems:
    - Linux
tools_software_languages:
    - Python
    - Whisper
    - Demo
    - Hugging Face

further_reading:
    - resource:
        title: Hugging Face Transformers documentation
        link: https://huggingface.co/transformers/v4.11.3/index.html
        type: documentation

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
