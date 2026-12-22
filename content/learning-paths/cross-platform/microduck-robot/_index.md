---
title: Deploy pretrained MicroDuck policies for vision-guided navigation on Arm

description: Deploy pretrained walking and sitting policies on an Arm CPU using ONNX Runtime. Simulate MicroDuck in MuJoCo and combine depth sensing, localization and number recognition to navigate obstacles and find a seat at a concert.

minutes_to_complete: 60
who_is_this_for: Python developers who want to explore vision-guided robotics navigation on Arm.

learning_objectives:
  - Deploy MicroDuck’s pretrained motion policies with ONNX Runtime and MuJoCo on a CPU.
  - Explain how the walking policy turns a speed command and sensor readings into joint actions.
  - Explain how MicroDuck uses depth sensing, localization and number recognition to avoid obstacles and find a seat.

prerequisites:
  - Access to an Apple silicon Mac, Windows with WSL 2 machine, or Linux machine.
  - Basic familiarity with Python and the command line.
  - No physical MicroDuck required.

author: Matt Cossins

skilllevels: Introductory

subjects: AI/ML

armips:
  - Cortex-A

tools_software_languages:
  - Python
  - Docker
  - MuJoCo
  - ONNX Runtime
  - OpenCV
  - MicroDuck
  - Depth perception
  - Number recognition
  - Localization
  - Robotics

operatingsystems:
  - Linux
  - macOS
  - Windows

shared_path: true

shared_between:
  - embedded-and-microcontrollers

further_reading:
  - resource:
      title: Build a Reachy Mini MuJoCo simulation on Raspberry Pi
      link: /learning-paths/cross-platform/build-a-reachy-robot-app-on-pi/
      type: Learning Path
  - resource:
      title: Pollen Robotics MicroDuck model and policy inference code
      link: https://github.com/pollen-robotics/microduck_rl/tree/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf
      type: GitHub Repository
  - resource:
      title: Pretrained MicroDuck policies
      link: https://huggingface.co/pollen-robotics/microduck-policies
      type: website
  - resource:
      title: MuJoCo simulation documentation
      link: https://mujoco.readthedocs.io/
      type: documentation
  - resource:
      title: Simulate MicroDuck with Pollen’s robot services
      link: https://github.com/pollen-robotics/microduck/blob/main/docs/robot/simulation.md
      type: documentation

weight: 1
layout: learningpathall
learning_path_main_page: "yes"
---
