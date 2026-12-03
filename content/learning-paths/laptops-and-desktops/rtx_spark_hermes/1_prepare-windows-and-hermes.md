---
title: 'Prepare Windows on Arm and Hermes Desktop'
weight: 2
layout: learningpathall
---

Connect [Hermes Agent](https://github.com/NousResearch/hermes-agent) to a language model running on your Arm CPU, then use that model to complete a local file task. The [llama.cpp](https://github.com/ggml-org/llama.cpp) API provides the connection between the model runtime and the desktop agent.

This Learning Path was tested on **NVIDIA RTX Spark N1X** running Windows on Arm. The same integration workflow can serve as a reference for other Windows on Arm devices. Before using another device, check software compatibility and choose a model and context size that fit its available memory. The tested results in this article apply to the RTX Spark configuration described below.

A useful first task for a local AI agent is to turn a folder of notes into a summary that you can open and check. The task is small, but it brings together the essential parts of an agent application: a model must interpret your request, tools must read the source documents, and the application must write a result back to your computer.

You will start with a simple text response, then ask Hermes to read three Markdown files and create `summary.md`. By the end, you will have both a working application result and a way to check that the source files stayed unchanged. Arm CPU inference supplies the model responses used by the application, so this example can run without a CUDA inference backend or a cloud model endpoint for those requests.

## How the model becomes part of an agent

The workflow has two cooperating parts. llama.cpp loads the Nemotron weights and processes model requests. Hermes maintains the conversation and makes tools available for the model to request. When the model requests a file operation, Hermes runs the tool and returns its result to the conversation, allowing the model to continue toward the requested output.

That division explains the order of the tutorial. First you will check the model service on its own, then connect Hermes to it, and finally inspect a task that changes the filesystem. If a later step fails, the earlier checks give you a starting point for deciding whether the problem is model availability, application configuration or tool behavior.

The practical Arm CPU contribution is visible throughout this sequence. The CPU hosts the large model used by the agent, and the Windows application runs its Python backend on the same Arm64 system. You will inspect that backend later, so the architecture discussion remains connected to the application you actually used.

## Before you begin

Start with a Windows Arm64 computer and permission to prepare the required tools. This article includes the development-tool preparation, CPU build and model download/checks before starting the agent endpoint. If you already have the tested runtime and verified weights, reuse them and skip those preparation operations. You need:

- Windows on Arm and Windows PowerShell 5.1. The script workflow also requires an execution policy that permits running reviewed local scripts.
- Internet access to obtain the Arm64 Hermes desktop package, development tools, source and model weights.
- Disk space for the 33,585,500,064-byte model plus tools and build outputs; the preparation pages show how to create the CPU-only runtime.
- Familiarity with PowerShell, local files and HTTP requests.
- Sufficient available memory for the model and a 64,000-token server context. The model file is approximately 33.6 GB; file size is not a minimum RAM requirement.

The [original NVIDIA model](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16) and the [ggml-org GGUF conversion](https://huggingface.co/ggml-org/NVIDIA-Nemotron-3-Nano-30B-A3B-GGUF/tree/a0940f07fc24649639c421c637dd3759c6134819) have different publishers. The example uses `NVIDIA-Nemotron-3-Nano-30B-A3B-Q8_0.gguf` from GGUF revision `a0940f07fc24649639c421c637dd3759c6134819`. Its verified SHA256 is `0d869d64174e82fcd6fc99fcc3c63449bb4064c4896da89ec8f0e3b7f2b58e02`.

The application installation route is described below. All code and reference data needed for the tutorial appear in the pages; no helper downloads or completion of another Learning Path are required.

## Follow the complete workflow

| Stage | What you do | Check before continuing |
| --- | --- | --- |
| Prepare development tools | Identify Windows/CPU architecture and load the Arm64 compiler environment | Native tool paths and compiler target |
| Build the CPU runtime | Pin the source, configure and compile llama.cpp | Successful build and ARM64 PE checks |
| Prepare the model | Download the fixed GGUF revision and generate a bounded response | Independent size/hash match and successful generation |
| Start the API | Serve one model with a 64000-token context | Health, exact model ID and served context |
| Connect Hermes | Configure the custom endpoint and select it in a new session | A completed text-only reply |
| Complete the task | Read three inputs and write/read back a summary | Required facts, three bullets and unchanged hashes |
| Inspect and close | Check live Arm64 binaries and stop the temporary server | Scoped architecture result and closed endpoint |

The first three stages prepare a runtime you can reuse. Keep the developer PowerShell open while building; when later steps open a fresh server window, they redefine the runtime paths explicitly. CPU serving and local file operations do not require SSH, Performix or a CUDA toolkit. The selected bundled Hermes route and local provider are the focus here; optional integrations can have other prerequisites.

## Tested configuration

| Component | Version or setting |
| --- | --- |
| Windows build | 10.0.28020.2904; OS and PowerShell process Arm64 |
| Windows PowerShell | 5.1.28000.2904 |
| Processor | NVIDIA RTX Spark N1X, 20 cores and 20 logical processors |
| Hermes MSIX package | NousResearchInc.HermesAgent 2026.7855.419.0, Arm64 |
| Hermes UI version label | v0.23.4 |
| Bundled Python version metadata | CPython 3.14.9 |
| llama.cpp | b12826, commit 8e23278c7c36f4429fb237467d50e2935a91e655 |
| Model | NVIDIA Nemotron 3 Nano 30B-A3B, Q8_0 |
| CPU server | Four threads, one slot, 64,000-token context |

The observed Python interpreter and 53 loaded binary files were ARM64. You will learn how to inspect these files later. This result does not cover every external tool or child process.

## Step 1: Set your working paths

Keep the model runtime and the agent's task files in separate directories. The runtime is a reusable service; the task directory is the small workspace in which you will ask the agent to act. This makes it easier to see which files are inputs, which are model assets, and which result the agent created.

Use the following layout, or adjust the root to match where you placed the runtime and model. Your values will differ if you use another directory.

```text
C:\Workspace\arm-local-ai\
  llama.cpp\build-cpu\bin\llama-server.exe
  models\nemotron-3-nano-30b-a3b-q8_0\NVIDIA-Nemotron-3-Nano-30B-A3B-Q8_0.gguf
  scripts\
    New-AgentTask.ps1
    Test-AgentTask.ps1
    Test-HermesRuntime.ps1
  agent-task\inputs\
  verification\agent-task-inputs.json
```

Open Windows PowerShell and define the paths. Keep this window for the foreground model server.

<!-- VERIFY: Validate the consolidated reader layout and path substitutions before publication. These are adapted reader commands. -->

```powershell
$workRoot = 'C:\Workspace\arm-local-ai'
$serverPath = Join-Path $workRoot 'llama.cpp\build-cpu\bin\llama-server.exe'
$modelPath = Join-Path $workRoot 'models\nemotron-3-nano-30b-a3b-q8_0\NVIDIA-Nemotron-3-Nano-30B-A3B-Q8_0.gguf'
```

## Step 2: Prepare a folder for the reusable Windows scripts

Keep short operations such as starting the server and querying its API visible in the terminal. For the longer operations, the relevant page provides a filename and the complete PowerShell code. Save each file when you reach that step, then run it using the separate execution block. This gives you a reusable script while keeping its implementation available to read:

| Script | Purpose |
| --- | --- |
| `New-AgentTask.ps1` | Create the three input documents in a new task directory |
| `Test-AgentTask.ps1` | Check the summary and compare input hashes with a saved baseline |
| `Test-HermesRuntime.ps1` | Inspect the running bundled Python interpreter and its loaded binary modules |

Create a folder for them:

```powershell
$scriptDir = Join-Path $workRoot 'scripts'
New-Item -ItemType Directory -Path $scriptDir -Force -ErrorAction Stop | Out-Null
```

When a later step asks you to save a script, use a text editor and copy the entire code block into the named file in this folder. Save it as UTF-8 with the `.ps1` extension, rather than `.ps1.txt`. Do not include the Markdown code fences. These scripts target Windows PowerShell 5.1 and use Windows process and path conventions. Run the separate execution blocks at a PowerShell prompt, which begins with `PS`, using the `&` call operator and explicit parameters.

<!-- VERIFY: Validate the exact reader save-and-run sequence and consolidated reader paths. The preparation and corrected task verifier have run in Windows PowerShell 5.1 using the original test paths. -->

## Step 3: Check the script execution environment

Confirm the PowerShell version and effective policy before using the scripts:

```powershell
$PSVersionTable.PSVersion
Get-ExecutionPolicy -List
```

The tested interactive workflow used Windows PowerShell 5.1. This article's new scripts require that version or later, but their complete execution is still pending validation on the target. If your environment blocks local scripts, the script has not run; do not treat an earlier exit code as a result. Use your environment's approved signing or execution process before continuing. The tutorial does not require changing machine-wide policy or using an execution-policy bypass.

### If local scripts are blocked

In the tested session, all execution-policy scopes were Undefined and the effective policy was Restricted. After reviewing the scripts and checking that MachinePolicy and UserPolicy did not impose a policy, the user enabled RemoteSigned for that PowerShell session only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

Accept the confirmation only if this is permitted in your environment. Check the effective policy separately:

```powershell
Get-ExecutionPolicy
```

The observed result was `RemoteSigned`, and the preparation script then ran successfully. Process scope ends when that PowerShell session closes; it does not change the persistent user or machine policy. Do not apply this as a fix for an organization-enforced policy or an unsigned downloaded-file error. See [Microsoft's execution-policy documentation](https://learn.microsoft.com/powershell/module/microsoft.powershell.security/set-executionpolicy?view=powershell-5.1).

Script parameters carry the paths needed by each operation. A script does not have to leave variables in your terminal for the next script to work. The hash baseline will be saved as a small verification file outside the agent's task directory, so the later check can run in another PowerShell session.

## Step 4: Install and open Hermes Desktop

The [official Windows installation instructions](https://hermes-agent.nousresearch.com/docs/getting-started/installation) describe a bundled desktop package for Windows 11 22H2 or later, including ARM64. Use its link to the Hermes website to reach the Microsoft Store listing or signed appinstaller. This tutorial uses the bundled Windows application, whose Python runtime and supported dependencies are included; a separate Python installation is not a prerequisite for that route.

<!-- VERIFY: The installed Store package and desktop startup were observed; reproduce the current clean-install click sequence and onboarding route before release. Current documentation is not a substitute for that test. -->

1. Follow the Windows desktop package link from the official installation page.
2. Install the ARM64-compatible Hermes Agent package using the Store or Windows App Installer route provided there.
3. Open Windows PowerShell and inspect the installed package:

```powershell
Get-AppxPackage -Name '*HermesAgent*' |
    Select-Object Name,Version,Architecture,InstallLocation
```

Check that the bundled package is present and reports Arm64. A package architecture label identifies the installed package; the final page independently checks the running interpreter and loaded binaries. Do not upgrade an existing working installation merely to make its version match an example.

Open **Hermes Agent** from the Windows Start menu. If Getting started asks for a layout, select **Elite** and click **Continue**. Finish or skip the setup conversation before starting the file task. In the follow-up test, continuing in Getting started caused the agent to return to appearance and connector setup after writing the file. Open the settings gear when the application is ready.

<!-- VERIFY: Confirm the complete onboarding-to-normal-session route in the installed UI version. -->

At this point, opening Hermes only prepares the application side of the workflow. You will explicitly choose its model service after the CPU endpoint is ready, so an existing welcome conversation does not need to be part of your test.

## Step 5: Check desktop readiness

Look for **Backend ready** in the status bar. This confirms desktop backend availability. You still need to select the local model endpoint and test a response.

A screenshot is not required for this readiness check; use the status text in your running application.

Use a second Windows PowerShell 5.1 window for API checks and the file task. Short command blocks are pasted directly into that terminal; longer checks are invoked through the saved `.ps1` files. Keep the server window running while using Hermes.

## What you have learned

You have brought together the two parts needed for a local agent: an installed desktop application and a CPU model runtime with known file paths. Continue by preparing the native tools, building the CPU runtime and checking the model. If those assets are already verified, continue to the API section using their actual paths.
