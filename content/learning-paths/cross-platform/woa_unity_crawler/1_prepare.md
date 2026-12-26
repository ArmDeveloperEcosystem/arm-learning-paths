---
title: Open the Crawler project on Windows on Arm
description: Check the Unity prerequisites, download a fixed revision of the Crawler sample, and open the supplied tutorial scene.
weight: 2
draft: true
layout: learningpathall
---

## See the task before you start

Watch the first green cube. As soon as a foot touches it, the cube moves to the next station. The robot has to turn while staying upright. What tells it which legs to move?

![The Crawler touches a green cube, turns toward its next location, and reaches all five targets. The overhead view tracks the blue path through each change of direction.#center](images/crawler-demo.gif "One continuous Arm64 run with 15 units between targets, shown at 1.6× speed")

In this Learning Path, you'll run a four-legged robot in [Unity](https://unity.com/) on [Windows on Arm](https://learn.microsoft.com/en-us/windows/arm/overview). Unity simulates the joints, gravity, and contact with the floor. A **policy** maps the robot's observations to commands for its joints.

The project includes a pretrained policy from the [Unity ML-Agents Toolkit](https://github.com/Unity-Technologies/ml-agents). During training, the Crawler learned to walk using reinforcement learning. In this simulation, the CPU runs the policy with fixed weights to choose joint commands. This step is called **inference**. You can start here without a training environment or a physical robot.

The recording combines two cameras and a progress counter for this demonstration. In the application, you switch between the two views. Later, you'll build a standalone application and use a fresh report to check which processor architecture and inference backend it used.

## Check your Unity installation

Use the **Unity 6000.7.1f1 ARM64 Editor** with **Windows ARM64 Mono Player support** and an activated license. Check the [project version file](https://github.com/odincodeshen/unity_woa_crawler_inference/blob/976467ec74489915aa17b7bb616d82140b3a1aab/ProjectSettings/ProjectVersion.txt) and the [Unity 6.7 system requirements](https://docs.unity.com/en-us/engine/6000.7/manual/get-started/install-and-upgrade/getting-started-installing-unity/system-requirements) before you start.

## Download the project

1. Download the [Crawler project ZIP at revision `976467e`](https://github.com/odincodeshen/unity_woa_crawler_inference/archive/976467ec74489915aa17b7bb616d82140b3a1aab.zip) on your Windows on Arm device.
2. Extract it to a writable folder. Find the directory that contains `Assets`, `Packages`, and `ProjectSettings`. This is the project root you'll use throughout the tutorial.

## Open the tutorial scene

**Manual verification pending for the Unity Hub steps.** Use the extracted project for these steps.

1. In [Unity Hub](https://unity.com/download), select **Projects > Add > Add project from disk** and choose the project root.
2. Open the project with **6000.7.1f1**. Wait for Unity to restore the packages and compile the scripts.
3. In the Editor, select **Tools > Crawler > Open Crawler**. The project menu opens `Assets/CrawlerDemo/CrawlerTutorial.unity`.

Look for **CrawlerTutorial** in the Hierarchy. If you see **Untitled**, open the scene file from the Project window before pressing **Play**. The project also contains the upstream example scene. The tutorial controls belong to **CrawlerTutorial**.

The [model and asset inventory](https://github.com/odincodeshen/unity_woa_crawler_inference/blob/976467ec74489915aa17b7bb616d82140b3a1aab/ThirdParty/UnityMLAgents/SOURCE.md) identifies the upstream Crawler example and the changes to the tutorial scene. The [third-party notices](https://github.com/odincodeshen/unity_woa_crawler_inference/blob/976467ec74489915aa17b7bb616d82140b3a1aab/THIRD_PARTY_NOTICES.md) cover the example assets, dependencies and trademarks. Unity software is licensed separately.

## What you've accomplished

You've located the tutorial scene and identified the policy that controls the legs. Next, follow the robot through a turn and connect its motion to the decisions the policy makes.
