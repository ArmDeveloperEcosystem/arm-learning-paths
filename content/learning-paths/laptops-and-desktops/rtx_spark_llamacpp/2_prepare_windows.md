---
title: "Set up your Windows development environment"
description: "Identify the RTX Spark Arm CPU and prepare Windows PowerShell and native Arm64 development tools."
weight: 3
draft: true
layout: learningpathall
---

## Set up your Windows development environment

Your first task is to identify the platform and prepare tools that can build an Arm64 program. The resulting executable will run the model on the Arm CPU without requiring a GPU programming toolkit.

The environment and hardware details below were checked on NVIDIA RTX Spark running Windows on Arm. When adapting the workflow to another Windows on Arm device, inspect that device's own architecture, CPU and available resources rather than assuming it matches this system.

## Step 1: Check the operating system and process architecture

Open Windows PowerShell on the target machine and run this command. It displays the PowerShell version, Windows description, and operating system and process architectures together:

```powershell
[pscustomobject]@{
    PowerShellVersion = $PSVersionTable.PSVersion.ToString()
    OSDescription = [System.Runtime.InteropServices.RuntimeInformation]::OSDescription
    OSArchitecture = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture
    ProcessArchitecture = [System.Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture
} | Format-List
```

The tested RTX Spark returned the following values:

```text
PowerShellVersion   : 5.1.28000.2904
OSDescription       : Microsoft Windows 10.0.28020
OSArchitecture      : Arm64
ProcessArchitecture : Arm64
```

The result identifies Windows `10.0.28020` and PowerShell `5.1.28000.2904`. Both architecture fields are `Arm64`, so this PowerShell process is running natively on an Arm64 Windows system. Check these values on your machine before preparing the compiler environment.

## Step 2: Inspect the CPU information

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

## Step 3: Install the build tools

Use [Microsoft Visual Studio Build Tools](https://learn.microsoft.com/en-us/cpp/build/building-on-the-command-line?view=msvc-170) and [Git for Windows](https://git-scm.com/install/windows). The complete Visual Studio IDE is not required for this command-line workflow.

Prepare the following capabilities in the Visual Studio Installer: the C++ desktop build tools, an Arm64 MSVC toolset and libraries, a Windows SDK, the C++ Clang tools, and C++ CMake tools. The tested installation provided [CMake](/install-guides/cmake/) and [Ninja](https://ninja-build.org/) alongside the compiler tools. Use the tested versions in the overview as your reference, rather than assuming a newer installation is identical.

After installing Git, open a new Windows PowerShell so its updated PATH is available.

## Step 4: Load the Arm64 developer environment

Run this in Windows PowerShell. Set `$vsPath` to your actual Build Tools installation directory; the path below was used on the tested machine.

```powershell
$vsPath = 'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
Import-Module "$vsPath\Common7\Tools\Microsoft.VisualStudio.DevShell.dll"
Enter-VsDevShell -VsInstallPath $vsPath -SkipAutomaticLocation `
    -DevCmdArguments '-arch=arm64 -host_arch=arm64'
```

The tested developer shell displayed this banner:

```text
**********************************************************************
** Visual Studio 2022 Developer PowerShell v17.14.45
** Copyright (c) 2025 Microsoft Corporation
**********************************************************************
```

The banner shows that the Visual Studio Developer PowerShell loaded. It does not by itself confirm the selected host and target architectures; check those values next.

## Step 5: Check the compiler environment

First, check the host and target architecture selected by the developer shell:

```powershell
[pscustomobject]@{
    HostArchitecture = $env:VSCMD_ARG_HOST_ARCH
    TargetArchitecture = $env:VSCMD_ARG_TGT_ARCH
} | Format-List
```

On the tested developer shell:

```text
HostArchitecture   : arm64
TargetArchitecture : arm64
```

Both values are `arm64`: the developer shell selected Arm64 tools running on an Arm64 host and targeting Arm64. These environment variables describe the requested toolchain setup; the next page checks the built binaries separately.

Then list the paths of the tools that the shell can find:

```powershell
Get-Command cl,clang,clang-cl,cmake,ninja,git,dumpbin |
    Format-List Name,Source
```

The tested shell found all seven commands:

```text
Name   : cl.exe
Source : C:\Program Files (x86)\Microsoft Visual
         Studio\2022\BuildTools\VC\Tools\MSVC\14.42.34433\bin\HostARM64\ARM64\cl.exe

Name   : clang.exe
Source : C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\Llvm\ARM64\bin\clang.exe

Name   : clang-cl.exe
Source : C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\Llvm\ARM64\bin\clang-cl.exe

Name   : cmake.exe
Source : C:\Program Files (x86)\Microsoft Visual
         Studio\2022\BuildTools\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe

Name   : ninja.exe
Source : C:\Program Files (x86)\Microsoft Visual
         Studio\2022\BuildTools\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja\ninja.exe

Name   : git.exe
Source : C:\Program Files\Git\cmd\git.exe

Name   : dumpbin.exe
Source : C:\Program Files (x86)\Microsoft Visual
         Studio\2022\BuildTools\VC\Tools\MSVC\14.42.34433\bin\HostARM64\ARM64\dumpbin.exe
```

The paths show that PowerShell resolves MSVC tools under `HostARM64\ARM64`, Clang tools under `Llvm\ARM64\bin`, CMake and Ninja from Build Tools, and Git from its own installation. A `Source` path that wraps onto a second display line is still one path. If a command is missing on your machine, resolve the installation or developer-shell environment before proceeding.

Check the compiler version separately:

```powershell
clang-cl --version
```

The tested compiler reported:

```text
clang version 19.1.5
Target: aarch64-pc-windows-msvc
Thread model: posix
InstalledDir: C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\Llvm\ARM64\bin
```

Clang reports version `19.1.5` and target `aarch64-pc-windows-msvc`, consistent with an Arm64 Windows compiler selection. This version output does not verify the architecture of a compiled executable.

Check Git separately:

```powershell
git --version
```

The tested Git installation reported:

```text
git version 2.56.1.windows.1
```

Keep this developer PowerShell open for the build. A newly opened shell needs the developer environment loaded again.

## Step 6: Prepare to save the longer examples

Short operations appear as commands you run directly. For longer logic, each relevant section names a file, shows its complete contents in one code block, asks you to save it, then provides a separate execution command and result check. You do not need a script download or ZIP package.

In File Explorer, create the example work folder `C:\llama-cpu` and its `tools` subfolder if they do not already exist. When a section asks you to create a file, open a text editor, paste that section's complete program, and save it under the stated path. Use UTF-8 text and the exact extension shown, such as `.ps1` or `.json`; ensure the editor does not append `.txt`.

Before running a saved PowerShell script, check the effective policy in the PowerShell session you will use:

```powershell
Get-ExecutionPolicy
```

The tested Windows session returned:

```text
Restricted
```

The effective policy was `Restricted`, which prevents `.ps1` script files from running in this session.

If you are permitted to run the locally created tutorial scripts, set `RemoteSigned` for this PowerShell session before running a saved `.ps1` file:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
```

If PowerShell asks for confirmation, review the change before accepting it. Check the effective policy separately:

```powershell
Get-ExecutionPolicy
```

Continue with the saved scripts only if this check returns `RemoteSigned`. The `Process` scope applies only to the current PowerShell session and ends when you close it. Repeat this setup in a new session that needs to run a saved `.ps1` file. If a managed policy prevents the change, follow your organization's approved method instead. See Microsoft's [execution policy documentation](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_execution_policies?view=powershell-5.1) for scope and precedence details.

The examples use Windows PowerShell 5.1 and call `.ps1` files by path with explicit parameters. A successful script exits with code `0`; an error is reported with a nonzero exit code. Operation and result inspection remain separate steps.

## What you have learned

You can identify the Arm CPU, distinguish host and target architectures, and load a compiler environment for native Arm64 development. Next, build the runtime that will perform model inference on that CPU.
