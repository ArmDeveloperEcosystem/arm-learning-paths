---
title: Install Ubuntu on ChromeOS using Podman and Distrobox

description: Run Ubuntu 26.04 containers on an Arm-based Chromebook with Podman and Distrobox, including ChromeOS file sharing and Linux GUI apps.

minutes_to_complete: 30

who_is_this_for: This is for software developers who want to run Ubuntu and other Linux distributions on an Arm-based Chromebook with ChromeOS file sharing and desktop application support.

learning_objectives:
  - Verify or migrate your ChromeOS Linux development environment to Baguette, the containerless Debian 13 virtual machine.
  - Install Podman and Distrobox to create and run an Ubuntu 26.04 container.
  - Share ChromeOS and Google Drive folders and export Linux GUI apps to the ChromeOS launcher.
  - Manage container lifecycles, registries, and images with Distrobox and Podman.

prerequisites:
  - An Arm-based ChromeOS device, such as the Lenovo Chromebook Plus 14, running ChromeOS 147 or later
  - Basic knowledge of the Linux command line

author: Jason Andrews

generate_summary_faq: true
rerun_summary: true
rerun_faqs: true

### Tags
skilllevels: Introductory
subjects: Containers and Virtualization
armips:
  - Cortex-A
operatingsystems:
  - ChromeOS
tools_software_languages:
  - Ubuntu

further_reading:
  - resource:
      title: Official ChromeOS Linux Support
      link: https://chromeos.dev/en/linux
      type: documentation
  - resource:
      title: Podman Documentation
      link: https://docs.podman.io/
      type: documentation
  - resource:
      title: Distrobox Documentation
      link: https://distrobox.it/
      type: documentation
  - resource:
      title: Ubuntu Container Images
      link: https://hub.docker.com/_/ubuntu
      type: website

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
