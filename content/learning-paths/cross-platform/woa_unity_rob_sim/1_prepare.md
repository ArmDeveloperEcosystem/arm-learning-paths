---
title: Prepare your environment and open the project
description: Check the Unity prerequisites and open a fixed revision of the supplied robot workcell on Windows on Arm.
weight: 2
draft: true
layout: learningpathall
---

## Run a robotics example on Windows on Arm

In this Learning Path, you will run a pick-and-place workcell using [Unity](https://unity.com/) on [Windows on Arm](https://learn.microsoft.com/en-us/windows/arm/overview). You will operate the supplied project in the Editor, build a native Arm64 Windows application, and inspect the result of a cargo transfer.

A game engine provides a scene, rendering, an update loop, and physics in one application. This example combines those facilities with a small robot controller. It gives you a concrete way to test a robotics simulation workflow on your Windows on Arm device.

The robot moves blue cargo into a green destination. You can preview the [recording of the complete transfer on an Arm64 Player](https://github.com/odincodeshen/unity_woa_robot_workcell/blob/2f7c81faa8206083d75037162c432f1d2f240592/docs/images/robot-transfer-demo.gif).

## Check your prerequisites

Use Unity **6000.7.1f1 LTS ARM64 Editor**, with **Windows ARM64 Mono Player support** installed and an appropriate Unity license activated. This fixed [Unity 6.7 LTS release](https://unity.com/releases/editor/whats-new/6000.7.1f1) was used for the revised project's native Arm64 build and self-test. LTS provides a longer maintenance baseline; use the exact tested patch for this exercise. Review Unity's [system requirements, including Windows on Arm limitations](https://docs.unity.com/en-us/engine/6000.7/manual/get-started/install-and-upgrade/getting-started-installing-unity/system-requirements) before preparing your device.

This tutorial starts with Unity installed. Installing or upgrading the Editor is a separate preparation task. Use the version specified by `ProjectSettings/ProjectVersion.txt` when opening the downloaded project.

The recorded reference run used Windows 11 build 28020 on an NVIDIA RTX Spark N1X. That is one tested configuration; results on other Windows on Arm devices remain unverified. This tutorial makes no performance comparison.

## Get the supplied project

The tutorial uses the fixed source revision associated with **Preview 2**, including the current project documentation and component notices. Its runtime scripts and dependency manifests match the tested `09d2183` build.

**Optional preview:** To try the workcell before opening Unity, download the [complete ARM64 Player ZIP](https://github.com/odincodeshen/unity_woa_robot_workcell/releases/download/v0.1.0-arm64-preview.2/RobotWorkcell-ARM64-preview.2.zip), extract all files, and launch `RobotWorkcell-ARM64-preview.2/RobotWorkcell.exe`. Select **Run verification** at the default coordinates. This packaged Player does not require Unity Editor; continue with the source project below to complete the Editor and build steps in this Learning Path.

In your browser on the Windows on Arm device:

1. Download the [project source ZIP for revision 2f7c81f](https://github.com/odincodeshen/unity_woa_robot_workcell/archive/2f7c81faa8206083d75037162c432f1d2f240592.zip).
2. In File Explorer, extract the archive into a location you can write to.
3. Find the extracted directory containing `Assets`, `Packages`, and `ProjectSettings`. This directory is the Unity project root.

The tutorial fixes the source revision so that later repository updates do not change the exercise. You will use the existing scene and scripts; no scene construction or C# coding is required.

The repository's [MIT License and third-party notices](https://github.com/odincodeshen/unity_woa_robot_workcell/blob/2f7c81faa8206083d75037162c432f1d2f240592/THIRD_PARTY_NOTICES.md) describe the source license scope. The [source provenance](https://github.com/odincodeshen/unity_woa_robot_workcell/blob/2f7c81faa8206083d75037162c432f1d2f240592/docs/SOURCE_PROVENANCE.md) identifies project and dependency origins. The original contributions use MIT; Unity and bundled components retain their own terms. Install and license Unity separately for the development steps.

## Open the project in Unity

In Unity Hub:

1. Select **Projects > Add > Add project from disk**.
2. Select the project root you identified above.
3. Open it with Unity **6000.7.1f1** and wait for package restoration and compilation.
4. Select **File > Open Scene...** and open `Assets/Workcell.unity`. You can also open the scene asset by double-clicking its scene icon in the Project window; the C# script has the same name but a different icon.

Confirm that the title bar and Hierarchy show **Workcell**, rather than **Untitled**. Selecting the asset in the Project window alone does not open the scene.

The workcell objects are created when the scene runs. A stopped scene does not yet show the complete arm, floor, and cargo in the Hierarchy. The scene's `Workstation` object holds the script that creates them.

![Unity 6.6 Editor with the Workcell scene active, Play Mode stopped, and Camera, Light and Workstation in the Hierarchy. The Project window shows the supplied Workcell scene asset to open.#center](images/editor-scene.png "Reference scene view from Unity 6.6; open Workcell before entering Play Mode")

The screenshot uses Unity 6000.6.11f1. Use it to identify the supplied scene and its stopped state; this tutorial uses Unity 6000.7.1f1 LTS.

## What you have learned

You have identified the required Unity version and the supplied scene that runs the workcell. The next task is to run the transfer and connect the visible actions to the controller and physics.
