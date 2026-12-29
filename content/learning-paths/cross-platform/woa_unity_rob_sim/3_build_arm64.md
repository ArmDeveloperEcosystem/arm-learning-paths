---
title: Build and run a native Arm64 application
description: Use the project's build command to create a native Arm64 Windows Player and run it outside the Editor.
weight: 4
draft: true
layout: learningpathall
---

## Build the supplied scene

Unity calls the built application a **Player**. Its target architecture is a build setting, separate from the architecture of the Editor you used to open the project. Unity documents the available targets in its [Windows build settings reference](https://docs.unity.com/en-us/engine/6000.7/manual/platform-specific/windows/standalone-binaries).

In the Unity Editor on the Windows on Arm device:

1. Stop Play Mode.
2. Save any custom scene changes under a different scene name. The project's build command regenerates and overwrites `Assets/Workcell.unity`.
3. Select **Tools > Robot > Build ARM64**.
4. Wait for the build to complete. Check the Console for errors if it does not complete successfully.

![Unity Editor with Tools > Robot open and Build ARM64 visible below Build. Select Build ARM64 to use the project's native ARM64 build command.#center](images/build-arm64-menu.png "Build ARM64 menu in Unity 6.6; the reference capture uses the earlier RobotWorkcell project name")

The project's [BuildWorkcell.cs](https://github.com/odincodeshen/unity_woa_robot_workcell/blob/2f7c81faa8206083d75037162c432f1d2f240592/Assets/Editor/BuildWorkcell.cs) explicitly selects `OSArchitecture.ARM64` for this command, generates the scene, and calls Unity's build pipeline. Use this named ARM64 command for the tutorial.

## Find and launch the Player

In File Explorer, open the project root and locate:

```text
Build-ARM64/RobotWorkcell.exe
```

This is the output location defined by the build source. Keep the entire `Build-ARM64` directory together: the application also needs its data directory and runtime files. The source ZIP contains the project. A separately packaged Player is available in [Preview 2](https://github.com/odincodeshen/unity_woa_robot_workcell/releases/tag/v0.1.0-arm64-preview.2); the executable you build here is in your own `Build-ARM64` directory.

Double-click `RobotWorkcell.exe`. Leave the default coordinates unchanged and select **Run verification** in the application window. Observe the transfer, then leave the Player open for the report check in the next section.

The standalone application displays the same workcell and completes a transfer. The window title may still say `UnitySmokeTest`, and the interface label is `Robot Transfer Workcell V4`; these names come from the supplied project.

![The Arm64 Player recording shows Success: cargo placed in green zone, with the blue cargo resting in the green destination to the left of the arm. The displayed green coordinates are X -2.00 and Z -1.50.#center](images/arm64-player.png "Recorded Arm64 Player result at the default left-side destination")

This Unity 6.6 reference frame shows the completed transfer in the Player.

A visible transfer shows that the application runs. The next task is to verify that this run is native Arm64 and that the result report belongs to a completed transfer.

## What you have learned

You have identified the build command and output directory for the native Arm64 Player. You are ready to connect the visible behavior to the runtime architecture and physical checks recorded by the verifier.
