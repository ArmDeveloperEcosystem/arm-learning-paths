---
title: 'Prepare Windows on Arm and Hermes Desktop'
weight: 2
layout: learningpathall
---

## Prepare a local AI agent on Windows on Arm

Connect [Hermes Agent](https://github.com/NousResearch/hermes-agent) to a language model running on your Arm CPU, then use that model to complete a local file task. The [llama.cpp](https://github.com/ggml-org/llama.cpp) API provides the connection between the model runtime and the desktop agent.

This Learning Path was tested on **NVIDIA RTX Spark N1X** running Windows on Arm. The same integration workflow can serve as a reference for other Windows on Arm devices. Before using another device, check software compatibility and choose a model and context size that fit its available memory. The tested results in this article apply to the RTX Spark configuration described below.

A useful first task for a local AI agent is to turn a folder of notes into a summary that you can open and check. The task is small, but it brings together the essential parts of an agent application: a model must interpret your request, tools must read the source documents, and the application must write a result back to your computer.

You will start with a simple text response, then ask Hermes to read three Markdown files and create `summary.md`. By the end, you will have both a working application result and a way to check that the source files stayed unchanged. Arm CPU inference supplies the model responses used by the application, so this example can run without a CUDA inference backend or a cloud model endpoint for those requests.

## How the model becomes part of an agent

The workflow has two cooperating parts. llama.cpp loads the Nemotron weights and processes model requests. Hermes maintains the conversation and makes tools available for the model to request. When the model requests a file operation, Hermes runs the tool and returns its result to the conversation, allowing the model to continue toward the requested output.

That division explains the order of the tutorial. First you will check the model service on its own, then connect Hermes to it, and finally inspect a task that changes the filesystem. If a later step fails, the earlier checks give you a starting point for deciding whether the problem is model availability, application configuration or tool behavior.

The practical Arm CPU contribution is visible throughout this sequence. The CPU hosts the large model used by the agent, and the Windows application runs its Python backend on the same Arm64 system. You will inspect that backend later, so the architecture discussion remains connected to the application you actually used.

## Before you begin

Start with the Windows Arm64 computer used for the CPU Learning Path and permission to install Hermes. Complete the [RTX Spark CPU Learning Path](/learning-paths/laptops-and-desktops/rtx_spark_llamacpp/) first. Reuse its working llama.cpp CPU build and verified Nemotron GGUF; do not rebuild or download them again for this agent workflow. You need:

- Windows on Arm and Windows PowerShell 5.1. The script workflow also requires an execution policy that permits running reviewed local scripts.
- Internet access to obtain the Arm64 Hermes desktop package.
- The existing model file, CPU build and working directory from the CPU Learning Path.
- Familiarity with PowerShell, local files and HTTP requests.
- Sufficient available memory for the model and a 64,000-token server context. The model file is approximately 33.6 GB; file size is not a minimum RAM requirement.

The [original NVIDIA model](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16) and the [ggml-org GGUF conversion](https://huggingface.co/ggml-org/NVIDIA-Nemotron-3-Nano-30B-A3B-GGUF/tree/a0940f07fc24649639c421c637dd3759c6134819) have different publishers. The example uses `NVIDIA-Nemotron-3-Nano-30B-A3B-Q8_0.gguf` from GGUF revision `a0940f07fc24649639c421c637dd3759c6134819`. Its verified SHA256 is `0d869d64174e82fcd6fc99fcc3c63449bb4064c4896da89ec8f0e3b7f2b58e02`.

The Hermes installation route and task scripts appear below.

## Follow the complete workflow

| Stage | What you do | Check before continuing |
| --- | --- | --- |
| Reuse the CPU runtime | Confirm the previous Learning Path's server binary and verified model are present | Both paths point to existing files |
| Start the API | Serve one model with a 64000-token context | Health, exact model ID and served context |
| Connect Hermes | Configure the custom endpoint and select it in a new session | A completed text-only reply |
| Complete the task | Read three inputs and write/read back a summary | Required facts, three bullets and unchanged hashes |
| Inspect and close | Check live Arm64 binaries and stop the temporary server | Scoped architecture result and closed endpoint |

The previous Learning Path prepares the reusable CPU runtime. The API page starts a fresh server PowerShell window and defines its paths there. CPU serving and local file operations do not require SSH, Performix or a CUDA toolkit. The selected bundled Hermes route and local provider are the focus here; optional integrations can have other prerequisites.

## Tested configuration

| Component | Version or setting |
| --- | --- |
| Windows build | 10.0.28020.2904; OS and PowerShell process Arm64 |
| Windows PowerShell | 5.1.28000.2904 |
| Processor | NVIDIA RTX Spark N1X, 20 cores and 20 logical processors |
| Hermes MSIX package | NousResearchInc.HermesAgent 2026.8192.2543.0, Arm64 |
| Bundled Python version metadata | CPython 3.14.9 |
| llama.cpp | 1.1.1-dev, build 13111, commit 218c576c89c83293a58d2d6169a93c0ec39c8b1a; built with Clang 19.1.5 for Windows arm64 |
| Model | NVIDIA Nemotron 3 Nano 30B-A3B, Q8_0 |
| CPU server | Four threads, one slot, 64,000-token context |

The source checkout was clean, and the server executable reported the same commit prefix as the full Git HEAD shown above. The observed Python interpreter and 51 loaded Python binaries were ARM64. You will learn how to inspect these files later. This result does not cover every external tool or child process.

## Step 1: Set your working paths

Keep the model runtime and the agent's task files in separate directories. The runtime is a reusable service; the task directory is the small workspace in which you will ask the agent to act. This makes it easier to see which files are inputs, which are model assets, and which result the agent created.

Use the following layout, or adjust the root to match where you placed the runtime and model. Your values will differ if you use another directory.

```text
C:\llama-cpu\
  src\llama.cpp\build-cpu\bin\llama-server.exe
  models\nemotron-3-nano-30b-a3b-q8_0\NVIDIA-Nemotron-3-Nano-30B-A3B-Q8_0.gguf
  scripts\
    New-AgentTask.ps1
    Test-AgentTask.ps1
    Test-HermesRuntime.ps1
  agent-task\inputs\
  verification\agent-task-inputs.json
```

Open Windows PowerShell and define the paths. You can close this preparation window before opening the server window on the API page; that page defines its variables again.

```powershell
$workRoot = 'C:\llama-cpu'
$serverPath = Join-Path $workRoot 'src\llama.cpp\build-cpu\bin\llama-server.exe'
$modelPath = Join-Path $workRoot 'models\nemotron-3-nano-30b-a3b-q8_0\NVIDIA-Nemotron-3-Nano-30B-A3B-Q8_0.gguf'
```

Check that the two assets from the CPU Learning Path exist at these locations:

```powershell
[pscustomobject]@{
    ServerExists = Test-Path -LiteralPath $serverPath -PathType Leaf
    ModelExists = Test-Path -LiteralPath $modelPath -PathType Leaf
} | Format-List
```

The checked Windows system returned:

```text
ServerExists : True
ModelExists  : True
```

Continue when both values are `True`. If your previous Learning Path used another root, update `$workRoot` and repeat the check.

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
Test-Path -LiteralPath $scriptDir -PathType Container
```

The checked Windows session returned `True`, confirming that the scripts directory exists.

When a later step asks you to save a script, use a text editor and copy the entire code block into the named file in this folder. Save it as UTF-8 with the `.ps1` extension, rather than `.ps1.txt`. Do not include the Markdown code fences. These scripts target Windows PowerShell 5.1 and use Windows process and path conventions. Run the separate execution blocks at a PowerShell prompt, which begins with `PS`, using the `&` call operator and explicit parameters.

## Step 3: Check the script execution environment

Confirm the PowerShell version and effective policy before using the scripts:

```powershell
[pscustomobject]@{
    PowerShellVersion = $PSVersionTable.PSVersion.ToString()
    ExecutionPolicy = Get-ExecutionPolicy
} | Format-List
```

The checked Windows session returned:

```text
PowerShellVersion : 5.1.28000.2904
ExecutionPolicy   : Restricted
```

The preparation, task-verification and runtime-inspection scripts completed in the tested Windows PowerShell 5.1 environment. If your environment blocks a script, it has not run; do not treat an earlier exit code as its result. Use your environment's approved signing or execution process before continuing. The tutorial does not require changing machine-wide policy or using an execution-policy bypass.

### If local scripts are blocked

When the effective policy is `Restricted`, inspect its scopes before changing the current process:

```powershell
Get-ExecutionPolicy -List
```

The checked Windows session returned:

```text
       Scope ExecutionPolicy
       ----- ---------------
MachinePolicy       Undefined
   UserPolicy       Undefined
      Process       Undefined
  CurrentUser       Undefined
 LocalMachine       Undefined
```

All scopes were `Undefined` and the effective policy was `Restricted`. After reviewing the scripts and checking that MachinePolicy and UserPolicy did not impose a policy, the user enabled RemoteSigned for that PowerShell session only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

Accept the confirmation only if this is permitted in your environment. Check the effective policy separately:

```powershell
Get-ExecutionPolicy
```

The checked session returned:

```text
RemoteSigned
```

`Set-ExecutionPolicy` itself produced no output. This verifies the effective policy for this session; the later scripts still need their own checks. Process scope ends when that PowerShell session closes; it does not change the persistent user or machine policy. Do not apply this as a fix for an organization-enforced policy or an unsigned downloaded-file error. See [Microsoft's execution-policy documentation](https://learn.microsoft.com/powershell/module/microsoft.powershell.security/set-executionpolicy?view=powershell-5.1).

Script parameters carry the paths needed by each operation. A script does not have to leave variables in your terminal for the next script to work. The hash baseline will be saved as a small verification file outside the agent's task directory, so the later check can run in another PowerShell session.

## Step 4: Install and open Hermes Desktop

The [official Windows installation instructions](https://hermes-agent.nousresearch.com/docs/getting-started/installation) describe a bundled desktop package for Windows 11 22H2 or later, including ARM64. The tested machine installed the bundled Windows application through the Microsoft Store. Use the installation page to reach the Store listing. Its bundled Python runtime and supported dependencies mean a separate Python installation is not a prerequisite for this route.

1. Follow the Microsoft Store link from the official Windows installation page.
2. Install the ARM64-compatible Hermes Agent package from the Microsoft Store.
3. Open Windows PowerShell and inspect the installed package:

```powershell
Get-AppxPackage -Name '*HermesAgent*' |
    Select-Object Name,Version,Architecture,InstallLocation
```

The current Windows package check returned:

```text
Name                        Version          Architecture InstallLocation
----                        -------          ------------ ---------------
NousResearchInc.HermesAgent 2026.8192.2543.0 Arm64        C:\Program Files\WindowsApps\NousResearchInc.HermesAgent_2026.8192.2543.0_arm64__sznbd6dv1j3v4
```

This package version was used for the local endpoint, file task and runtime inspection described in this Learning Path. Check that the bundled package is present and reports Arm64. A package architecture label identifies the installed package; the final page independently checks the running interpreter and loaded binaries. Do not upgrade an existing working installation merely to make its version match an example.

Open **Hermes Agent** from the Windows Start menu. In the observed package version, a **Set up your agent** dialog appeared over the main application. It showed **Your model is ready** and offered **Finish setup** and **Skip setup**. The displayed model path belonged to an earlier configuration, so this message does not verify the `C:\llama-cpu` model or the current API.

Leave the setup dialog and open **Settings → Providers**. The observed main application and provider settings opened successfully. Do not use the earlier displayed model path as the endpoint's model ID; the API page obtains the current ID from `/v1/models`.

## Step 5: Check desktop readiness

The observed package opened the main Chats interface and **Settings → Providers**. The **Backend ready** status label was not visible in this version. The later endpoint check and chat response verify the configured local model connection.

Use a second Windows PowerShell 5.1 window for API checks and the file task. Short command blocks are pasted directly into that terminal; longer checks are invoked through the saved `.ps1` files. Keep the server window running while using Hermes.

## What you have learned

You have brought together the two parts needed for a local agent: an installed desktop application and a CPU model runtime with known file paths. Continue to the API section using the server binary and model verified at the start of this path.
