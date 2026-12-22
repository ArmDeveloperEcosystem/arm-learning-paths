---
title: Scan multi-architecture containers with Trivy on Azure Cobalt 100

minutes_to_complete: 45

who_is_this_for: This is an introductory topic for developers and DevOps engineers who want to integrate security scanning into CI/CD pipelines for multi-architecture container images.

learning_objectives:
    - Build and scan multi-architecture container images using Trivy on Azure Cobalt 100.
    - Configure self-hosted GitHub Actions Arm runners for CI/CD pipelines.
    - Enforce security gates in CI pipelines based on vulnerability severity.

prerequisites:
  - A [Microsoft Azure account](https://azure.microsoft.com/) with access to Cobalt 100-based instances (Dpsv6)
  - Docker installed and basic knowledge of containerization
  - Familiarity with CI/CD concepts
  - Basic knowledge of Linux command-line operations
  - Familiarity with GitHub Actions runners

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-07T22:33:34Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: af23aba89e3b724475df830223d65f9de2638f9466af8c73216c724a90f3023e
  summary_generated_at: '2026-12-07T22:33:34Z'
  summary_source_hash: af23aba89e3b724475df830223d65f9de2638f9466af8c73216c724a90f3023e
  faq_generated_at: '2026-12-07T22:33:34Z'
  faq_source_hash: af23aba89e3b724475df830223d65f9de2638f9466af8c73216c724a90f3023e
  summary: >-
    You'll build and scan a multi-architecture container image on an Arm64 Azure virtual machine (VM). You'll create
    the VM, install Docker, and configure Buildx for Arm64 and AMD64 targets. After pushing the image
    to Docker Hub, you'll install Trivy and scan the published image from your VM. You'll also save a JSON
    vulnerability report for later review.
  faqs:
  - question: Which Trivy package should I use?
    answer: >-
      Use the Linux ARM64 `.deb` package (`trivy_0.68.1_Linux-ARM64.deb`). Install
      it with `dpkg`, then run `trivy version` to verify the installation.
  - question: What do the Buildx setup commands do?
    answer: >-
      You create and select the builder with `docker buildx create --name multiarch-builder --use`.
      Then, you initialize it for multi-platform builds with `docker buildx inspect --bootstrap`.
  - question: How do I customize the NGINX image in the Dockerfile?
    answer: >-
      Start from `nginx:latest`. In the Dockerfile, copy your demo `index.html` to
      `/usr/share/nginx/html/index.html` in the image.
  - question: What does Trivy report when it scans the image?
    answer: >-
      When you scan the image, Trivy analyzes its container layers. It lists detected vulnerabilities by severity:
      LOW, MEDIUM, HIGH, and CRITICAL.
  - question: Why save the Trivy scan as JSON?
    answer: >-
      The JSON file gives you a machine-readable vulnerability report for audits and CI pipelines.
      Use `--format json` and `-o trivy-report.json` to save the scan.
# END generated_summary_faq

author: Pareena Verma

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
subjects: Containers and Virtualization
platforms:
  - Microsoft Azure Cobalt

armips:
    - Neoverse

tools_software_languages:
    - Trivy
    - Docker
    - GitHub Actions
    - YAML

operatingsystems:
    - Linux

further_reading:
  - resource:
      title: Trivy Official Website
      link: https://trivy.dev
      type: website
  - resource:
      title: Trivy GitHub Repository
      link: https://github.com/aquasecurity/trivy
      type: website
  - resource:
      title: Docker Official Documentation
      link: https://docs.docker.com/
      type: documentation
  - resource:
      title: GitHub Actions runners
      link: https://docs.github.com/en/actions/hosting-your-own-runners
      type: documentation
  - resource:
      title: Azure Cobalt 100 processors
      link: https://techcommunity.microsoft.com/blog/azurecompute/announcing-the-preview-of-new-azure-vms-based-on-the-azure-cobalt-100-processor/4146353
      type: documentation

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1
layout: "learningpathall"
learning_path_main_page: "yes"
---
