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

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-10T20:04:53Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: b9167ef1f2a765cce8812d6a80349a884f9fa7947c7413dfabd567cfc39d0ab6
  summary_generated_at: '2026-12-10T20:04:53Z'
  summary_source_hash: b9167ef1f2a765cce8812d6a80349a884f9fa7947c7413dfabd567cfc39d0ab6
  faq_generated_at: '2026-12-10T20:04:53Z'
  faq_source_hash: b9167ef1f2a765cce8812d6a80349a884f9fa7947c7413dfabd567cfc39d0ab6
  summary: >-
    You'll build a ROS 2 camera application on Arm Zena CSS and verify its motion output
    after changing a threshold. First, you'll prepare a ROS 2 Jazzy container and publish
    virtual camera frames. Then, you'll inspect the image topic and develop a Python
    motion node. Finally, you'll inspect a saved frame, change the motion threshold, and
    compare logs before stopping the application and virtual platform.
  faqs:
  - question: Why do the publisher and motion containers share an IPC namespace?
    answer: >-
      The publisher and motion containers share an interprocess communication (IPC) namespace to
      exchange camera frames through Fast DDS shared memory.
  - question: How do I grant the camera publisher container access to the camera and network?
    answer: >-
      Use `--device=/dev/video0` to give your publisher container access to the guest
      camera. Use `--net=host` to let ROS 2 use the guest network. 
  - question: How should I compare logs when the video keeps playing?
    answer: >-
      Read `mean_delta` and `motion` together in each log to check individual decisions at
      the threshold of that run. You might receive frames from different positions in the video
      during each run. Don't assume that your before-and-after logs describe the same
      frames.
  - question: Where can I inspect the frame that's received by the motion node?
    answer: >-
      Find your saved frame at `/root/zena-ros-camera/results/ros-first-frame.ppm` in the
      guest. Access the same file inside the container at
      `/work/results/ros-first-frame.ppm`. Transfer it to your local computer by using the
      [file-transfer procedure](/learning-paths/automotive/innexis_ana_zena/5_share_and_verify/). Then,
      open it to inspect the traffic scene that's received by your motion node.
  - question: How do I rerun the motion node after editing its Python file?
    answer: >-
      Check your changes with `diff` and `python3 -m py_compile`. Remove the old
      `zena-motion-detector` container. Start a new container by using the edited guest file
      mounted at `/work/motion_event.py`. Keep `zena-camera-publisher` running, then
      check the new detector log for your updated threshold.
# END generated_summary_faq

author: Odin Shen

generate_summary_faq: false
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
