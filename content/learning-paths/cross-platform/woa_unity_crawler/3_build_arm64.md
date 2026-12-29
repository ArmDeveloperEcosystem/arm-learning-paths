---
title: Build and run a native Arm64 Crawler Player
description: Build the supplied Crawler scene for Windows on Arm and identify the process architecture and inference backend in the standalone application.
weight: 4
draft: true
layout: learningpathall
---

## Build the scene for Windows on Arm

Unity calls a standalone application a **Player**. Play Mode runs inside the Editor. To check how the simulation runs outside the Editor, build a Player and check that process separately.

The Editor and Player have separate architecture settings. The supplied [CrawlerTools.cs](https://github.com/odincodeshen/unity_woa_crawler_inference/blob/976467ec74489915aa17b7bb616d82140b3a1aab/Assets/Editor/CrawlerTools.cs) selects `OSArchitecture.ARM64` and builds `CrawlerTutorial.unity` when you choose the project's ARM64 command. See the [Unity Windows build settings](https://docs.unity.com/en-us/engine/6000.7/manual/platform-specific/windows/standalone-binaries) for the available architecture options.

1. Stop Play Mode.
2. Select **Tools > Crawler > Build ARM64**.
3. When the build finishes, use File Explorer to open the project's `Build-Crawler-ARM64` folder.

Keep `CrawlerTutorial.exe`, `UnityPlayer.dll`, `CrawlerTutorial_Data`, and the other build files together. The executable needs these files to run.

## Identify the Player architecture and inference backend

Double-click `CrawlerTutorial.exe`. In the upper-left corner, find **Pretrained policy**.

| Display | What it tells you |
|---|---|
| Model | `Crawler` or `Crawler.onnx` identifies the supplied policy. |
| Architecture | `Arm64` identifies the running Player process. |
| Inference backend | `CPU` identifies the worker evaluating the model. |

The project reads the worker in [CrawlerPolicyInfo.cs](https://github.com/odincodeshen/unity_woa_crawler_inference/blob/976467ec74489915aa17b7bb616d82140b3a1aab/Assets/CrawlerDemo/CrawlerPolicyInfo.cs). If it reports `Unknown`, the sample couldn't identify the worker. You still need evidence for CPU inference. The graphics device used to draw the scene answers a separate question.

![The upper-left policy panel shows Crawler.onnx, Arm64 and CPU while the robot approaches the first cube.#center](images/arm64-player.webp "The Unity 6.7 Player during an automated five-target run with AI Inspector open")

To try the interactive check, select **Walking check (I)** if the Inspector is open. Select **Validate episode (up to 20 s)**. This replaces your current course with a separate single-target attempt. During **VALIDATING**, the episode controls are locked. When the check ends, compare the episode number in the result with the one above it.

Press **Esc** to close the interactive Player. In the next step, the PowerShell script launches its own Player and records a fresh result.

## What you've accomplished

You can locate the standalone build and distinguish its process architecture from the worker that evaluates the policy. Next, use the verifier to record both in a report from your own run.
