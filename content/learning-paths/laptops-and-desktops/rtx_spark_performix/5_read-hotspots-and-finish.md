---
title: Read the hotspots and finish the experiment
weight: 6
layout: learningpathall
---

Open the successful baseline Run. Start with **Functions** to identify names, then use **Flame Graph** to place them in their calling context. Both views describe this captured workload and event; they are not a system-wide CPU utilization meter.

Read the profile in two passes. First identify recognizable runtime components without deciding whether they are good or bad. Then place those functions in their calling context and ask what further information you would need to explain their role. This prevents a familiar name or a large percentage from becoming a premature diagnosis.

The supplied screenshots come from the same selected baseline. They are examples of what the application displayed, not target values that your machine must reproduce. Your own function list can change with the request phase, collector settings and package version.

## Read the function table

Sort **Periodic Samples (self)** in descending order. Self samples are attributed to the function itself rather than its descendants. A **Columns with data** filter can remain enabled. Remove a self-percentage threshold if you want to see lower-count rows; otherwise a function can be hidden simply because of the filter.

![Performix function table showing self samples for ONNX Runtime thread-pool, attention and quantization functions.#center](images/phi4mini-cpu-4t-normal-10s-functions.png)

The example uses Normal frequency, a configured ten-second collection and four inference threads. It reports 1,779 GUI samples with a low-sample-count warning. Selected rows are:

| Function or displayed family | Self samples | Displayed share |
| --- | ---: | ---: |
| Thread-pool function, name truncated in screenshot | 540 | 30.35% |
| RunQueue function, name truncated in screenshot | 528 | 29.68% |
| `MlasGQADecodeQK` | 132 | 7.42% |
| `kai_run_lhs_quant_pack_qai8dxp_f32` | 81 | 4.55% |
| `MlasGQADecodeSV` | 49 | 2.75% |

These names provide starting points: thread-pool work coordination, attention-related computation, and quantization packing. Expand or hover over truncated names in your own Run before identifying a particular function. A thread-pool frame can participate in useful work as well as coordination; its presence is not proof of wasted execution or a scheduling bottleneck.

The percentages above use the GUI's displayed sample denominator. Do not convert them into seconds or claim they are percentages of CPU utilization. Driver generated/dropped counters use a different counting path and are not used here to derive sample-loss rates or throughput conclusions.

For a concrete reading exercise, locate `MlasGQADecodeQK` and the quantization-packing row. Their presence tells you that those named routines received samples during the capture. It does not tell you how much faster the model would become if either routine disappeared, because changing an operation also changes its callers, data dependencies and available parallel work.

## Follow the flame graph

Switch to **Flame Graph**. Each vertical stack follows a call path; width reflects the samples attributed to that path in this view. A parent includes its descendants, so do not add a parent's inclusive percentage to the percentages of its children.

![Performix flame graph showing ONNX Runtime thread-pool and inference call paths during Phi CPU inference.#center](images/phi4mini-cpu-4t-normal-10s-flame-graph.png)

Follow the thread entry through the thread-pool frames to the shorter operation names above it. This connects the function list to the runtime's execution structure. Use a tooltip to distinguish inclusive samples from **Self** samples. A wide ancestor can mean that many operations are called beneath it, rather than that all of the work happens directly in that function.

The vertical direction expresses calling context rather than elapsed chronology: the graph is not a timeline of requests from left to right. Start from a thread entry and follow a branch upward to see which functions are represented beneath that entry. Then return to the function table when you need the selected function’s self-sample count. Switching views in this way helps you avoid confusing a busy calling path with one expensive function.

## Handle incomplete symbols honestly

An unnamed frame is a limit of the available attribution, not an operation you can safely discard. The example can identify several ORT functions, but some frames can remain unnamed. Keep those frames visible and record the limitation; do not treat a guessed function name as a name resolved by Performix.

Similarly, a message that debug symbols are present but the source location is unavailable means function analysis and source-line analysis are different capabilities. This tutorial reads functions and call paths; it does not require source-line profiling. Do not edit a DLL or PDB to make a display look more complete.

## Connect the observations to the speed comparison

The practical value of the profile is that it gives you concrete functions and call paths to investigate after measuring a workload. A speed table alone cannot show whether a named attention routine or a thread-pool path appeared in the capture. The function table and flame graph add that execution context, while the unprofiled timing records remain the basis for comparing generation speed.

The unprofiled experiment found that eight threads generated this fixed response faster than four or sixteen threads. The profile shows runtime components that appear during inference. Together they support a practical workflow: measure a configuration, observe its execution, then decide what to investigate next.

They do not establish why the speed curve has that shape. The illustrative profile is a single short four-thread capture with limited samples; it is not a matched statistical comparison of four-thread and eight-thread function proportions. Do not infer memory-bandwidth saturation, scheduler contention or a quantitative KleidiAI speedup from it.

A useful record of this exercise contains two separate conclusions. The timing experiment identifies the fastest setting among the tested configurations for the fixed prompt. The illustrative profile identifies named runtime components and documents what remains unattributed. Preserving that distinction gives you a sound starting point for a later investigation without requiring this first tutorial to solve every performance question.

## Stop the workload

After collection has finished, return to the terminal running `profile-phi.py`. Press **Ctrl+C** and wait for the prompt, or let its ten-minute limit expire. Stop only your dedicated workload; do not terminate every Python process on the machine.

To check a PID, replace the example value with the process you actually started:

<!-- VERIFY: Validate this cleanup check in the final reader workflow; final SSH/collector state restoration remains a separate requirement. -->

```powershell
$workloadPid = 12345
Get-Process -Id $workloadPid -ErrorAction SilentlyContinue
```

No returned process means that PID is no longer present; it does not describe how it exited. Keep the model, measurement results and saved Run for later inspection. If you changed services, power settings or collector preparation outside this article, restore them according to your recorded starting state.

## What you have learned

You have run Phi inference on an Arm CPU, compared thread settings using explicit token/timing boundaries, and read a real Performix profile. The useful result is a repeatable measurement process and an evidence-bounded interpretation: you can select a setting for this workload and recognize which runtime functions warrant further investigation.
