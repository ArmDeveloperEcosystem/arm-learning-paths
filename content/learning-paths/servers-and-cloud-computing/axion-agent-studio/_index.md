---
title: Run AI coding agents with GKE Agent Sandbox on Google Axion
description: Use hosted Gemini planning and local Gemma inference on Arm-based Axion CPUs to implement, test, and preview an e-commerce checkout change.
lastmod: 2026-12-07
minutes_to_complete: 120
who_is_this_for: This is an advanced topic for developers familiar with Python, containers, and Kubernetes who want to run and validate a bounded coding-agent workflow on Arm-based cloud infrastructure.
learning_objectives:
  - Deploy a manager, three local model workers, and an isolated validator on an existing compatible Google Kubernetes Engine (GKE) cluster.
  - Submit a checkout change and inspect the plan, generated files, and independent test results.
  - Verify Arm virtual machine (VM) placement and distinguish workload CPU usage from VM capacity.
  - Compare the original and validated checkout, then remove the workloads.
prerequisites:
  - A GKE Standard cluster with Dataplane V2, Workload Identity Federation, enforced NetworkPolicy, and the compatible Agent Sandbox API described in [Prepare your environment](/learning-paths/servers-and-cloud-computing/axion-agent-studio/02-prepare/)
  - C4A and N4A node capacity, Artifact Registry access, and a Google Cloud project with billing and Vertex AI model access
  - A Linux or macOS workstation with Bash, Git, Python 3.12, Node.js 22, Google Cloud CLI, the GKE authentication plugin, and `kubectl`
  - Docker Buildx on an approved workstation or build host
  - Kubernetes deployment permissions and administrator support for node pools and IAM configuration
  - The versioned companion source linked in [Prepare your environment](/learning-paths/servers-and-cloud-computing/axion-agent-studio/02-prepare/) and permission to use its model and application code under their respective licenses

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-15T18:23:21Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-4.1-mini
  prompt_template: summary-faq-v3
  source_hash: 21ce240e40cc1b8649d10a04fe1e56d64f04f3a193be9e1cdb3c1933503d6e88
  summary_generated_at: '2026-12-15T18:23:21Z'
  summary_source_hash: 21ce240e40cc1b8649d10a04fe1e56d64f04f3a193be9e1cdb3c1933503d6e88
  faq_generated_at: '2026-12-15T18:23:21Z'
  faq_source_hash: 21ce240e40cc1b8649d10a04fe1e56d64f04f3a193be9e1cdb3c1933503d6e88
  summary: >-
    You'll deploy AI coding agents on Google Axion and validate a checkout change using
    hosted Gemini planning and local Gemma inference. First, you'll prepare your GKE
    environment, configure the model, and build and deploy the application images.
    You'll then compare the original and updated checkout against independent checks.
    Finally, you'll interpret CPU usage and isolation boundaries, save your run
    evidence, and remove the workloads.
  faqs:
  - question: Why isn't an installed Sandbox API enough to confirm readiness?
    answer: >-
      You need a running controller as well as the required API schema. Check that your
      installed schema includes `spec.operatingMode` and `spec.podTemplate`. Then,
      confirm that your controller rollout completes and its image matches the pinned
      digest. Also confirm that its Pod runs on the intended regular system node.
  - question: Why pin both the model checksum and runtime image digest?
    answer: >-
      Use the model checksum to identify the weights that you're running. Use the image
      digest to pin your llama.cpp runtime. Keep both with your build output and run
      evidence so that you can record the model and runtime that were used for your checks.
  - question: Which checkout cases expose threshold and rounding errors?
    answer: >-
      Inspect the independent checks for subtotals one cent less than, equal to, and one
      cent more than $80 and $120. Use the original subtotal for both thresholds. Check
      that your discount rounds down to whole cents. After validation passes, compare
      the updated checkout totals with the documented expectations. Empty your basket
      and confirm that all monetary values return to zero.
  - question: What does an engineer worker CPU percentage represent?
    answer: >-
      Interpret the percentage against the combined 6.5-CPU limit of your engineer Pod. To
      reproduce the calculation, divide sampled workload cores by 6.5 and multiply by
      100. For example, you'll get approximately 51.8% for 3.37 sampled cores. Don't
      interpret this as a percentage of your shared 16-vCPU VM or the 4.25-CPU
      scheduling request.
  - question: Can charges continue after I delete the workloads?
    answer: >-
      Yes, you can still incur fixed-size node-pool charges after deleting Pods or the
      Namespace. Have your cluster owner scale down or remove dedicated Learning Path
      pools when you no longer need them. Preserve shared infrastructure, and don't
      stop individual managed VMs as a substitute for changing the GKE node pool.
# END generated_summary_faq

author: Rani Chowdary Mandepudi
generate_summary_faq: false
rerun_summary: false
rerun_faqs: false
skilllevels: Advanced
subjects: Containers and Virtualization
armips:
  - Neoverse
platforms:
  - Google Axion
tools_software_languages:
  - Google Kubernetes Engine
  - gVisor
  - Python
  - Gemma
  - llama.cpp
operatingsystems:
  - Linux
  - macOS
further_reading:
  - resource:
      title: Install Agent Sandbox on GKE
      link: https://docs.cloud.google.com/kubernetes-engine/docs/how-to/how-install-agent-sandbox
      type: documentation
  - resource:
      title: GKE Sandbox isolation model
      link: https://docs.cloud.google.com/kubernetes-engine/docs/concepts/sandbox-pods
      type: documentation
  - resource:
      title: Arm workloads on GKE
      link: https://docs.cloud.google.com/kubernetes-engine/docs/concepts/arm-on-gke
      type: documentation
  - resource:
      title: Authenticate to Google Cloud APIs from GKE workloads
      link: https://docs.cloud.google.com/kubernetes-engine/docs/how-to/workload-identity
      type: documentation
  - resource:
      title: Gemma E4B GGUF model files at the recorded revision
      link: https://huggingface.co/ggml-org/gemma-4-E4B-it-GGUF/tree/b8093469224f83f5c38f691eb906c380e9e63114
      type: website
weight: 1
layout: learningpathall
learning_path_main_page: "yes"
---
