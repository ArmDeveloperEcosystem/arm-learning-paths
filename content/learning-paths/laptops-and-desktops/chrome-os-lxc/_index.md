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

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-01T16:37:58Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 9dac32652e463f026f411217481cbbe2c7cda180a43433f4715a03cc9a4cc8d2
  summary_generated_at: '2026-12-01T16:37:58Z'
  summary_source_hash: 9dac32652e463f026f411217481cbbe2c7cda180a43433f4715a03cc9a4cc8d2
  faq_generated_at: '2026-12-01T16:37:58Z'
  faq_source_hash: 9dac32652e463f026f411217481cbbe2c7cda180a43433f4715a03cc9a4cc8d2
  summary: >-
    You'll set up an Ubuntu 26.04 development container on an Arm-based Chromebook. You'll
    check that your Linux environment uses Baguette and install Podman and Distrobox to create
    the container. From Ubuntu, you'll access shared ChromeOS and Google Drive folders and
    export graphical applications to the ChromeOS launcher. You'll then manage your containers,
    search for image tags, and clean up unused images.
  faqs:
  - question: How do I enter and exit the Ubuntu 26.04 container?
    answer: >-
      Run `distrobox enter u26` on the Debian 13 host. To return to the host, run `exit`
      from inside Ubuntu.
  - question: Where do my ChromeOS and Google Drive files appear inside the Ubuntu container?
    answer: >-
      After you select **Share with Linux** for a folder in the ChromeOS **Files** app, you can
      access it from Ubuntu. Look under `/mnt/chromeos/shared/MyFiles/` for local folders and
      `/mnt/chromeos/shared/GoogleDrive/MyDrive/` for Google Drive folders.
  - question: Do I need to configure Wayland, X11, or Sommelier to run Linux GUI apps?
    answer: >-
      You can launch graphical apps directly from your Ubuntu shell because Distrobox forwards
      the Wayland and X11 sockets from your Baguette host automatically.
  - question: How do I list, stop, and remove a Distrobox container?
    answer: >-
      From your Debian host, run `distrobox list` to see your containers. Run
      `distrobox stop u26` to stop the Ubuntu container and `distrobox rm u26` to remove it.
  - question: What happens to my files if I remove the Ubuntu container?
    answer: >-
      When you remove the container, you delete its root filesystem and installed packages.
      You keep the personal files in your home directory on the Baguette host.
# END generated_summary_faq

author: Jason Andrews

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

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
