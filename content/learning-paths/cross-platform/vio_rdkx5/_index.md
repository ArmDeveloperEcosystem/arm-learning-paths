---
title: Run and profile stereo visual-inertial odometry with VIMS on the D-Robotics RDK X5

description: Run VIMS stereo visual-inertial odometry on the RDK X5 with a prepared ROS 2 bag. View the trajectory in Foxglove, check its accuracy, and profile and tune CPU use.

minutes_to_complete: 90

who_is_this_for: This is an advanced topic for robotics software engineers who have ROS 2 experience, and want to run and measure a visual-inertial odometry workload on the D-Robotics RDK X5.

learning_objectives:
    - Set up VIMS on an existing RDK X5 installation and run stereo VIO from a prepared ROS 2 bag.
    - Visualize the estimated trajectory in Foxglove and compare with motion-capture ground truth.
    - Measure CPU use, memory, and pose output rate on the Arm Cortex-A55.
    - Measure how reducing the input frame rate and feature count affects CPU use, dropped frames, and trajectory error.

prerequisites:
    - A D-Robotics RDK X5 with 8 GB of memory, RDK OS 3.5.0, and TogetheROS.Bot 2.5.2. You can use an existing compatible installation.
    - At least 5 GB of free storage on the RDK X5 and `sudo` access to set the CPU governor.
    - A Linux, macOS, or Windows workstation that can run Foxglove Desktop, with Python 3.9 or later.
    - Internet access on both systems and SSH access from the workstation to the RDK X5.
    - Basic familiarity with Linux and ROS 2 nodes, topics, and bags.

author:
    - Odin Shen
    - Kwashie Andoh
    - Habib Ogunbanwo

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

shared_path: true
shared_between:
    - automotive
    - embedded-and-microcontrollers

### Tags
skilllevels: Advanced
subjects: Performance and Architecture
armips:
    - Cortex-A
tools_software_languages:
    - ROS 2
    - TogetheROS.Bot
    - VIMS
    - OpenVINS
    - perf
    - Python
operatingsystems:
    - Linux

further_reading:
    - resource:
        title: VIMS user manual
        link: https://d-robotics.github.io/tros_vims_doc/
        type: documentation
    - resource:
        title: VIMS documentation source
        link: https://github.com/D-Robotics/tros_vims_doc
        type: website
    - resource:
        title: TogetheROS.Bot introduction
        link: https://developer.d-robotics.cc/rdk_doc/en/Robot_development/tros/
        type: documentation
    - resource:
        title: TUM visual-inertial dataset
        link: https://cvg.cit.tum.de/data/datasets/visual-inertial-dataset
        type: website
    - resource:
        title: OpenVINS documentation
        link: https://docs.openvins.com/
        type: documentation

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
