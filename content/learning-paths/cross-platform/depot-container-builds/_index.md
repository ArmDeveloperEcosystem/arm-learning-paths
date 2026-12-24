---
title: Build Arm and multi-architecture container images with Depot

description: Build Arm and multi-architecture container images on Arm hardware with Depot, then automate the builds with GitHub Actions.

minutes_to_complete: 30

who_is_this_for: This is an introductory topic for developers who build container images for Arm and want to avoid instruction emulation or managing their own Arm build machines.

learning_objectives:
    - Build an Arm container image on a remote Arm builder
    - Build a multi-architecture image for Arm and x86 with a single command
    - Verify that an image includes both architectures
    - Automate multi-architecture builds with GitHub Actions

prerequisites:
    - A computer running Linux or macOS with [Docker](/install-guides/docker/) installed. Any architecture can be used
    - A [Depot](https://depot.dev/sign-up) account. You can try Depot free for seven days without a credit card
    - A [GitHub](https://github.com/) account
    - Basic familiarity with Dockerfiles. If you're new to Docker, start with [Learn how to use Docker](/learning-paths/cross-platform/docker/)

author: Garrett Serviss

generate_summary_faq: true
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
subjects: Containers and Virtualization
armips:
    - Neoverse
operatingsystems:
    - Linux
    - macOS
tools_software_languages:
    - Depot
    - Docker
    - GitHub Actions

### Cross-platform metadata only
shared_path: true
shared_between:
    - servers-and-cloud-computing
    - laptops-and-desktops
    - embedded-and-microcontrollers

further_reading:
    - resource:
        title: Build Docker images for Arm with Depot
        link: https://depot.dev/docs/container-builds/how-to-guides/arm-containers
        type: documentation
    - resource:
        title: Use Depot container builds in GitHub Actions
        link: https://depot.dev/docs/container-builds/integrations/github-actions
        type: documentation
    - resource:
        title: Accelerating software builds using AWS Graviton4 with Depot
        link: https://aws.amazon.com/solutions/case-studies/depot-graviton-case-study/
        type: website
    - resource:
        title: Learn how to use Docker
        link: /learning-paths/cross-platform/docker/
        type: website

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
