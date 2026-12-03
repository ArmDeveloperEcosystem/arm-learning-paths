---
title: "Prepare Windows and identify the Arm CPU"
description: "Identify the RTX Spark Arm CPU and prepare Windows PowerShell and native Arm64 development tools."
weight: 3
draft: true
layout: learningpathall
---

<!-- VERIFY: LP2 adaptation of tested CPU reference operations. Reproduce the normalized paths and new reading sequence; reuse existing verified assets. -->

Your first task is to identify the platform and prepare tools that can build an Arm64 program. The resulting executable will run the model on the Arm CPU without requiring a GPU programming toolkit.

The environment and hardware details below were checked on NVIDIA RTX Spark running Windows on Arm. When adapting the workflow to another Windows on Arm device, inspect that device's own architecture, CPU and available resources rather than assuming it matches this system.

## 1. Check the operating system and process architecture

Open Windows PowerShell on the target machine and run:

```powershell
$PSVersionTable
[System.Runtime.InteropServices.RuntimeInformation]::OSDescription
[System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture
[System.Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture
```

The tested PowerShell version was 5.1.28000.2904. Both architecture queries returned `Arm64`. Confirm that you are using an Arm64 process before preparing the native build environment.

## 2. Inspect the CPU information

Open **Task Manager → Performance → CPU**.

![Task Manager identifies NVIDIA RTX Spark N1X with one socket, 20 cores and 20 logical processors.#center](images/cpu-information.png)

*Windows reports the processor identity and topology. This screenshot is a system-information view; its activity graph is not a measurement of the model run described later.*

The tested screenshot displays:

| Field | Windows-reported value |
| --- | --- |
| Processor | NVIDIA RTX Spark N1X |
| Sockets | 1 |
| Cores | 20 |
| Logical processors | 20 |
| Base speed | 3.90 GHz |

The later commands select four inference threads. This is a tested functional configuration, not a claim that four threads use all available cores or provide the best performance. Core counts alone do not identify core types or supported instruction extensions.

The screenshot's Memory sidebar displays `29.2/63.9 GB (46%)`. It does not establish installed physical memory, model memory consumption or a minimum memory requirement for this path.

## 3. Install the build tools

Use [Microsoft Visual Studio Build Tools](https://learn.microsoft.com/en-us/cpp/build/building-on-the-command-line?view=msvc-170) and [Git for Windows](https://git-scm.com/install/windows). The complete Visual Studio IDE is not required for this command-line workflow.

Prepare the following capabilities in the Visual Studio Installer: the C++ desktop build tools, an Arm64 MSVC toolset and libraries, a Windows SDK, the C++ Clang tools, and C++ CMake tools. The tested installation provided [CMake](https://cmake.org/) and [Ninja](https://ninja-build.org/) alongside the compiler tools. Use the tested versions in the overview as your reference, rather than assuming a newer installation is identical.

<!-- VERIFY: [A1] Confirm exact installer component selections and labels when reproducing from a clean Windows installation. Installed-tool discovery and the subsequent native build have passed; the installer click sequence is not asserted as independently reproduced. -->

After installing Git, open a new Windows PowerShell so its updated PATH is available.

## 4. Load the Arm64 developer environment

Run this in Windows PowerShell. Set `$vsPath` to your actual Build Tools installation directory; the path below was used on the tested machine.

```powershell
$vsPath = 'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
Import-Module "$vsPath\Common7\Tools\Microsoft.VisualStudio.DevShell.dll"
Enter-VsDevShell -VsInstallPath $vsPath -SkipAutomaticLocation `
    -DevCmdArguments '-arch=arm64 -host_arch=arm64'
```

## 5. Check the compiler environment

<!-- VERIFY: [A2] These tool-discovery queries regroup the successful developer-shell checks; run the final grouped block during reader reproduction. -->

```powershell
$env:VSCMD_ARG_HOST_ARCH
$env:VSCMD_ARG_TGT_ARCH
Get-Command cl,clang,clang-cl,cmake,ninja,git,dumpbin |
    Select-Object Name,Source
```

Both architecture values were `arm64` in the tested shell. Compiler paths included `HostARM64\ARM64` for MSVC and `Llvm\ARM64\bin` for Clang. A missing command means this shell cannot find that tool; resolve the installation or environment before proceeding.

Check the compiler version separately:

```powershell
clang-cl --version
```

The tested output identified Clang 19.1.5 with target `aarch64-pc-windows-msvc`.

Check Git separately:

```powershell
git --version
```

The tested Git version was `2.56.1.windows.1`. Keep this developer PowerShell open for the build. A newly opened shell needs the developer environment loaded again.

## 6. Prepare to save the longer examples

Short operations appear as commands you run directly. For longer logic, each relevant section names a file, shows its complete contents in one code block, asks you to save it, then provides a separate execution command and result check. You do not need a script download or ZIP package.

In File Explorer, create the example work folder `C:\Workspace\arm-local-ai` and its `tools` subfolder if they do not already exist. When a section asks you to create a file, open a text editor, paste that section's complete program, and save it under the stated path. Use UTF-8 text and the exact extension shown, such as `.ps1` or `.json`; ensure the editor does not append `.txt`.

Before running a saved PowerShell script, inspect the applicable policy:

```powershell
Get-ExecutionPolicy -List
```

The examples use Windows PowerShell 5.1 and call `.ps1` files by path with explicit parameters. A successful script exits with code `0`; an error is reported with a nonzero exit code. Operation and result inspection remain separate steps. If policy blocks execution, review the script and use your organization's approved execution method; the tutorial does not require a bypass or permanently relaxing policy.

<!-- VERIFY: [A3] The reader-saved Test-Arm64Binaries.ps1 matched the complete MD program and passed on native Arm64 Windows PowerShell 5.1 with Process RemoteSigned. The exact editor, encoding selection and File Explorer creation sequence were not captured; validate these remaining save instructions during reader reproduction. Model and profiling helper invocations remain tracked separately as B2 and D2. -->

## What you have learned

You can identify the Arm CPU, distinguish host and target architectures, and load a compiler environment for native Arm64 development. Next, build the runtime that will perform model inference on that CPU.
