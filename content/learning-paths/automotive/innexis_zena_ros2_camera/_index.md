---
title: Develop a ROS 2 camera application on Arm Zena CSS

description: On Arm Zena CSS with Siemens Innexis ANA, publish virtual camera frames and verify a ROS 2 motion node before and after changing its threshold.

minutes_to_complete: 60

who_is_this_for: Robotics and automotive application developers with access to a running Arm Zena CSS virtual platform in Siemens Innexis Architecture Native Acceleration (ANA).

learning_objectives:
    - Publish frames from the Zena CSS guest camera as a standard ROS 2 image topic.
    - Check ROS 2 topic discovery, message content, and received image rate.
    - Develop an image-processing node that publishes a motion event.
    - Change the motion threshold, verify it in the log, and check that the updated node publishes motion results.

prerequisites:
    - A running Zena CSS virtual platform in Siemens Innexis ANA with terminal or authorized SSH access to its EWAOL Linux guest
    - Completion of [Create an Arm Zena CSS virtual platform on Siemens Innexis ANA](/learning-paths/automotive/innexis_ana_zena/)
    - Completion of the virtual camera setup and moving-traffic video steps in [Build a camera-to-VLM pipeline on Arm Zena CSS](/learning-paths/automotive/innexis_zena_camera_vlm/)
    - Basic understanding of Linux, containers, Python, and ROS 2
    - Internet access from the guest to obtain the ROS 2 container base image and packages, with enough guest storage for the build

author: Odin Shen

generate_summary_faq: true
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Advanced
subjects: Containers and Virtualization
armips:
    - Cortex-A
tools_software_languages:
    - Arm Zena CSS
    - Siemens Innexis ANA
    - ROS 2
    - Podman
    - Python
operatingsystems:
    - Linux

further_reading:
    - resource:
        title: Create an Arm Zena CSS virtual platform on Siemens Innexis ANA
        link: /learning-paths/automotive/innexis_ana_zena/
        type: learningpath
    - resource:
        title: Run local LLM inference with llama.cpp on Arm Zena CSS
        link: /learning-paths/automotive/innexis_zena_llamacpp/
        type: learningpath
    - resource:
        title: Build a camera-to-VLM pipeline on Arm Zena CSS
        link: /learning-paths/automotive/innexis_zena_camera_vlm/
        type: learningpath
    - resource:
        title: Run industrial AI visual inspection on Siemens Innexis ANA
        link: /learning-paths/automotive/visual-inspection-with-siemens-ana/
        type: learningpath
    - resource:
        title: Siemens Innexis Architecture Native Acceleration
        link: https://www.siemens.com/en-us/products/ic/hav/innexis/architecture-native-acceleration/
        type: documentation
    - resource:
        title: ROS 2 Jazzy documentation
        link: https://docs.ros.org/en/jazzy/
        type: documentation

### FIXED, DO NOT MODIFY
weight: 1
layout: learningpathall
learning_path_main_page: "yes"
---
