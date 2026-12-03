---
title: Prepare a measurable CPU inference workload
weight: 2
layout: learningpathall
---

A language model that produces an answer is a useful starting point. The next question is how its behavior changes when you adjust the CPU configuration, and which parts of the runtime appear in a profile. In this Learning Path, you will run [Microsoft Phi-4-mini](https://huggingface.co/microsoft/Phi-4-mini-instruct-onnx) with [ONNX Runtime GenAI](https://github.com/microsoft/onnxruntime-genai), compare three thread settings, and inspect the workload with [Arm Performix](https://developer.arm.com/Tools%20and%20Software/Arm%20Performix).

This Learning Path was tested on an NVIDIA RTX Spark N1X running Windows on Arm. You can adapt the CPU inference and thread-measurement workflow to other Windows on Arm devices, subject to model memory requirements and compatible Arm64 packages. Profiling with Arm Performix additionally requires a supported platform, collector driver, and appropriate permissions.

You will keep two kinds of experiment separate. An unprofiled test measures generation speed. A profiling session collects event samples that help you recognize runtime functions and call paths. Keeping these tasks separate avoids quietly including profiler overhead in the throughput measurement.

The outcome is a repeatable way to choose a setting for a particular workload. You do not need to prove that one setting is best for every model or that the widest bar in a flame graph is wasted work.

## What this workflow helps you decide

By the end, you will have three practical skills you can apply when evaluating a local inference configuration:

- **Measure the part of a request that matters.** Separate model loading, warm-up, first-output latency and subsequent generation. Check actual output token IDs so a completion call is not mistaken for another token.
- **Choose a thread setting using repeated observations.** Compare 4, 8 and 16 intra-op threads with the same model and prompt, then read the variation across runs before selecting a setting for that workload.
- **Recognize the runtime work behind a profile.** Use the Performix function table and flame graph to identify sampled thread-pool, attention and quantization routines, and distinguish a function's own samples from its calling context.

Your outputs are a set of comparable timing records and a saved profile that you can inspect. Together, they help you separate an observed speed difference from a hypothesis about its cause. That distinction is useful when you change a prompt, deploy to another supported Arm device, or decide which component to investigate next.

## Follow one question through the experiment

Imagine that you are choosing a CPU setting for an application that generates short answers locally. You could start by assigning more threads, but that choice only becomes useful when you can compare its effect on the same request. This tutorial keeps the model and prompt fixed so that the thread setting becomes the main deliberate change.

You will first establish that the runtime can produce a response, then measure repeated requests, and finally inspect a separate profiling session. Each stage answers a narrower question. A valid response checks basic functionality; repeated timing reveals an observed performance pattern; a profile adds names and calling context to sampled execution. These results complement one another, but none replaces the others.

On this Arm system, the CPU is both the inference target and the object of observation. You will work with the native Windows runtime and its CPU thread pool, rather than infer CPU behavior from the presence of an accelerator or from hardware specifications. This makes the lesson useful even when your next investigation uses a different model.

## Before you begin

Use a Windows Arm64 machine with enough available memory for the approximately 4.9 GB model assets and runtime allocations. Model download size is not a minimum RAM specification. Have Arm Performix available. The steps below prepare a workspace-local Arm64 Python 3.12.10 without changing PATH or installing a system Python. Use Windows PowerShell 5.1; author automation also used PowerShell 7.6.9, which is a separate environment.

Follow the [Arm Performix installation guide](https://learn.arm.com/install-guides/performix/) for application installation and host/target prerequisites. Check the current support information and confirm platform compatibility with the maintainer. Profiling also requires an existing Performix target that can connect to this machine over SSH, the required collector/driver already prepared, and permission to inspect the workload. Administrator rights may be required for service and collector preparation. This article assumes those prerequisites; it does not install or reconfigure system services or drivers.

<!-- VERIFY: Validate a documented clean-machine installation and target-preparation route before publication, including the supported OS/firmware/driver combination. -->

During testing, this platform experienced unexpected system crashes and some collector shutdown timeouts. Their cause remains unresolved. A successful short capture does not establish platform stability. Use a supported configuration confirmed by your platform/tool maintainer; stop if instability recurs rather than repeating captures.

## Tested configuration

| Component | Observed configuration |
| --- | --- |
| Processor | NVIDIA RTX Spark N1X, 20 cores / 20 logical processors |
| Windows | Windows 11 Pro Insider Preview, 10.0.28020.2904, Arm64 |
| Python | CPython 3.12.10, Arm64 |
| ONNX Runtime / GenAI | 1.32.0 / 0.20.0 |
| Model | Phi-4-mini-instruct ONNX, CPU INT4 RTN block-32 variant |
| Performix / engine | 2026.4.2 / 1.26.0 |
| WindowsPerf collector / driver | 5.8.0, f32cb5ef |
| Power plan during speed tests | Balanced |

These results apply to this configuration. The related [build ONNX Runtime Learning Path](https://learn.arm.com/learning-paths/laptops-and-desktops/win_on_arm_build_onnxruntime/) covers a source-build workflow. Here you use prebuilt packages and focus on measurement and profile interpretation; no source build or quantitative acceleration comparison is implied.

The version table gives you a reference point when your results differ. It is not a promise that matching the processor name alone reproduces the numbers. The operating system, runtime package, model conversion and power conditions all form part of the tested configuration. Keep their identities with your own results before changing any one of them.

## Create the reader workspace

Open Windows PowerShell on the machine that will run inference. The following path is an example; your values will differ. Use the same root throughout the article.

<!-- VERIFY: Validate the final reader-root substitutions and exact copied Windows PowerShell 5.1 command blocks end to end. The workspace-local embedded runtime route has been independently rebuilt in an author test directory. -->

```powershell
$workRoot = 'C:\Workspace\phi-cpu-profile'
New-Item -ItemType Directory -Path $workRoot -Force | Out-Null
Set-Location $workRoot
New-Item -ItemType Directory -Path '.\scripts','.\models','.\results' -Force | Out-Null
```

## Prepare a workspace-local Python

The experiment uses the official Python 3.12.10 Arm64 embeddable distribution. It does not contain `venv`; this article therefore uses explicit paths to one dedicated interpreter. The embeddable distribution is normally intended for application bundling. The local pip arrangement below is the tested tutorial configuration, not a general-purpose system Python installation.

Download the archive from Python.org and expand it into a new directory. If the runtime directory already exists, stop and inspect it rather than merging a fresh archive into an existing installation.

```powershell
New-Item -ItemType Directory -Path '.\tools' -Force | Out-Null
if (Test-Path '.\tools\python312') { throw 'Runtime directory already exists; preserve it before preparing another environment.' }
Invoke-WebRequest 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embeddable-arm64.zip' `
    -OutFile '.\tools\python-arm64.zip' -ErrorAction Stop
Expand-Archive '.\tools\python-arm64.zip' '.\tools\python312' -ErrorAction Stop
```

Enable the distribution's site-package loading. This edits only the new interpreter's text configuration; it does not patch a binary or alter a system Python.

```powershell
$pathConfig = '.\tools\python312\python312._pth'
(Get-Content -LiteralPath $pathConfig) -replace '^#import site$', 'import site' |
    Set-Content -LiteralPath $pathConfig -Encoding ASCII
```

Check the interpreter before installing packages:

```powershell
& '.\tools\python312\python.exe' -c "import sys, platform; print(sys.version); print(platform.machine()); print(sys.executable)"
if ($LASTEXITCODE -ne 0) { throw 'Python startup check failed.' }
```

Confirm Python 3.12.10 and ARM64. The executable path should be inside this workspace. A WindowsApps alias on PATH is not used by the remaining commands.

Download the pip bootstrap from the Python Packaging Authority, review the downloaded script, then run it with this interpreter:

```powershell
Invoke-WebRequest 'https://bootstrap.pypa.io/get-pip.py' -OutFile '.\tools\get-pip.py' -ErrorAction Stop
```

```powershell
& '.\tools\python312\python.exe' '.\tools\get-pip.py' --no-warn-script-location
```

Check bootstrap completion before installing the tested packages. `olefile` is used later to read official Python symbol packages without running an MSI installer.

```powershell
if ($LASTEXITCODE -ne 0) { throw 'pip bootstrap failed.' }
& '.\tools\python312\python.exe' -m pip install onnxruntime==1.32.0 onnxruntime-genai==0.20.0 huggingface-hub==2.5.0 olefile==0.47 --no-warn-script-location
```

Check package installation separately:

```powershell
if ($LASTEXITCODE -ne 0) { throw 'Package installation failed.' }
& '.\tools\python312\python.exe' -c "import platform, onnxruntime as ort, onnxruntime_genai, olefile; print(platform.machine()); print(ort.__version__); print(ort.get_available_providers())"
if ($LASTEXITCODE -ne 0) { throw 'Runtime import check failed.' }
```

The original runtime check reported ARM64, ONNX Runtime 1.32.0, and a provider list including `CPUExecutionProvider`. The scripts explicitly clear accelerator provider choices for this CPU workflow. Import success is a functionality check; inspect binary machine types separately if you need an inventory of every compiled dependency.

## What you have learned

You have separated the throughput experiment from the profiling experiment and prepared a workspace with explicit paths. Next, obtain a fixed model revision so changes in the model do not become an extra variable in the thread comparison.
