---
title: Understand live speech detection on the Alif E8
description: See how Silero VAD, ExecuTorch, and Zephyr turn microphone audio into live speech probabilities on an E8 board.
weight: 2
layout: learningpathall
---

## Detect speech before processing it

An embedded voice interface needs to distinguish speech from pauses and background sound. Voice activity detection (VAD) gives it that signal, so an application can decide when to record audio or start further processing. You'll run Silero VAD on the Alif Ensemble E8 and watch speech probability change on its display.

VAD estimates whether a short audio window contains speech. It doesn't transcribe words or identify the speaker. A clap or another loud sound can raise the microphone level without producing a speech decision.

## Connect the building blocks

The application combines a model, runtime, operating system, and board peripherals:

| Building block | Role |
| --- | --- |
| Silero VAD | Estimates speech probability from consecutive audio windows |
| ExecuTorch and the Arm backend | Export a compact model and run supported computation on the Arm® Ethos™ NPU |
| Zephyr on the Arm® Cortex®-M processor | Captures microphone audio, runs the model, and updates the display |
| E8 microphones and display | Provide live input and show speech probability, audio level, and recent history |

The model remembers information between windows. The application also keeps a short audio history, so each prediction has context. Keep both across consecutive windows; restarting the application starts a new stream. Some state updates and tensor conversions run on the CPU alongside NPU computation.

## Check a recording before using the microphone

You'll build two configurations from the same source and exported model:

| Configuration | What you'll see | What it checks |
| --- | --- | --- |
| Validation | A prerecorded clip, followed by a labeled replay of its results | Every board probability agrees with the matching host reference |
| Live microphone | A continuously updating dashboard that responds to nearby speech | Microphone input, speech response, display updates, and sustained capture |

Start with the recording. Its known input lets you check model deployment before introducing room acoustics and microphone levels. After that comparison passes, install the live configuration.

## Read the live dashboard

The live display shows **LIVE VOICE ACTIVITY** and **ON-BOARD MICROPHONE**. Use its microphone level to check that sound reaches the board, then watch the **SPEECH** or **QUIET** indicator and recent-probability graph:

![Silero dashboard showing speech probability, a QUIET indicator, recent probability history, and microphone level. Look for the live microphone labels to distinguish this view from prerecorded replay.#center](silero-live-dashboard.png "Silero live microphone dashboard")

A probability above `0.5` means speech; a value at or below `0.5` means quiet. The activity card shows the proportion of processed windows labeled speech, and the segment count increases when a quiet window is followed by speech. These are raw decisions, so brief changes are expected.

The validation display instead says **PRERECORDED CLIP** and **LOOPING RESULTS / NO MICROPHONE**. Its replay uses cached results and won't respond to your voice.

## What you've learned

You know how the model, runtime, and board peripherals work together, and why the recorded test comes first. Next, prepare the tools and select your board configuration.
