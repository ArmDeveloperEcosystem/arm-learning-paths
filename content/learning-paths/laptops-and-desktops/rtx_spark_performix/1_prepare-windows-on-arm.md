---
title: Prepare a measurable CPU inference workload
weight: 2
layout: learningpathall
---

## Run a repeatable CPU inference experiment

Run [Microsoft Phi-4-mini](https://huggingface.co/microsoft/Phi-4-mini-instruct-onnx) with [ONNX Runtime GenAI](https://github.com/microsoft/onnxruntime-genai) on an Arm CPU. Compare generation speed with 4, 8 and 16 intra-op threads, then use [Arm Performix](https://developer.arm.com/Tools%20and%20Software/Arm%20Performix) to inspect which runtime functions appear in a separate profile. The goal is to choose a thread setting for this fixed workload and identify what to investigate next.

This Learning Path was tested on an NVIDIA RTX Spark N1X running Windows on Arm. You can adapt the CPU inference and thread-measurement workflow to other Windows on Arm devices, subject to model memory requirements and compatible Arm64 packages. Profiling with Arm Performix additionally requires a supported platform, collector driver, and appropriate permissions.

Keep the measurements separate: an unprofiled test records decode throughput after model loading and warm-up; a profiling run samples a live four-thread workload. Compare repeated timing records before drawing a conclusion about speed. Use the function table and flame graph to recognize sampled work, not to assign a cause to the speed difference.

## Before you begin

Use a Windows Arm64 machine with enough available memory for the approximately 4.9 GB model assets and runtime allocations. Model download size is not a minimum RAM specification. Have Arm Performix available. The steps below prepare a workspace-local Arm64 Python 3.12.10 without changing PATH or installing a system Python. Use Windows PowerShell 5.1; author automation also used PowerShell 7.6.9, which is a separate environment.

Follow the [Arm Performix installation guide](https://learn.arm.com/install-guides/performix/) for application installation and host/target prerequisites. It lists Windows Arm64 targets as partially supported for the Code Hotspots recipe only. Confirm that your exact Windows build, firmware, collector and driver combination is suitable with the platform/tool maintainer before profiling. Profiling also requires an existing Performix target that can connect to this machine over SSH, the required collector/driver already prepared, and permission to inspect the workload. Administrator rights may be required for service and collector preparation. This article assumes those prerequisites; it does not install or reconfigure system services or drivers.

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

```powershell
$workRoot = 'C:\Workspace\phi-cpu-profile'
New-Item -ItemType Directory -Path $workRoot -Force -ErrorAction Stop | Out-Null
Set-Location -LiteralPath $workRoot -ErrorAction Stop
New-Item -ItemType Directory -Path '.\scripts','.\models','.\results' -Force -ErrorAction Stop | Out-Null

[pscustomobject]@{
    ProcessorName = (Get-CimInstance Win32_Processor | Select-Object -First 1).Name
    WorkRoot = (Get-Location).Path
    ScriptsExists = Test-Path -LiteralPath (Join-Path $workRoot 'scripts') -PathType Container
    ModelsExists = Test-Path -LiteralPath (Join-Path $workRoot 'models') -PathType Container
    ResultsExists = Test-Path -LiteralPath (Join-Path $workRoot 'results') -PathType Container
} | Format-List
```

On the tested NVIDIA RTX Spark, the output was:

```output
ProcessorName : NVIDIA RTX Spark N1X
WorkRoot      : C:\Workspace\phi-cpu-profile
ScriptsExists : True
ModelsExists  : True
ResultsExists : True
```

Your processor name and workspace path can differ. Confirm that all three directory checks report `True` before continuing.

## Prepare a workspace-local Python

The experiment uses the official Python 3.12.10 Arm64 embeddable distribution. It does not contain `venv`; this article therefore uses explicit paths to one dedicated interpreter. The embeddable distribution is normally intended for application bundling. The local pip arrangement below is the tested tutorial configuration, not a general-purpose system Python installation.

Download the archive from Python.org and expand it into a new directory. If the runtime directory already exists, stop and inspect it rather than merging a fresh archive into an existing installation.

```powershell
New-Item -ItemType Directory -Path '.\tools' -Force -ErrorAction Stop | Out-Null
if (Test-Path -LiteralPath '.\tools\python312') {
    throw 'Runtime directory already exists; preserve it before preparing another environment.'
}

Invoke-WebRequest 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embeddable-arm64.zip' `
    -OutFile '.\tools\python-arm64.zip' -ErrorAction Stop
Expand-Archive -LiteralPath '.\tools\python-arm64.zip' `
    -DestinationPath '.\tools\python312' -ErrorAction Stop

[pscustomobject]@{
    ArchiveBytes = (Get-Item -LiteralPath '.\tools\python-arm64.zip').Length
    PythonExists = Test-Path -LiteralPath '.\tools\python312\python.exe' -PathType Leaf
    PathConfigExists = Test-Path -LiteralPath '.\tools\python312\python312._pth' -PathType Leaf
} | Format-List
```

On the tested NVIDIA RTX Spark, the output was:

```output
ArchiveBytes     : 10408465
PythonExists     : True
PathConfigExists : True
```

Confirm that the archive is nonempty and both file checks report `True` before continuing.

Enable the distribution's site-package loading, then check the interpreter before installing packages. This edits only the new interpreter's text configuration; it does not patch a binary or alter a system Python.

```powershell
$pathConfig = '.\tools\python312\python312._pth'
(Get-Content -LiteralPath $pathConfig -ErrorAction Stop) -replace '^#import site$', 'import site' |
    Set-Content -LiteralPath $pathConfig -Encoding ASCII -ErrorAction Stop

if (-not (Select-String -LiteralPath $pathConfig -Pattern '^import site$' -Quiet)) {
    throw 'Python site-package loading is not enabled.'
}

& '.\tools\python312\python.exe' -c "import sys, platform; print(sys.version); print(platform.machine()); print(sys.executable)"
if ($LASTEXITCODE -ne 0) { throw 'Python startup check failed.' }
```

On the tested NVIDIA RTX Spark, the output was:

```output
3.12.10 (tags/v3.12.10:0cc8128, Apr  8 2025, 12:31:18) [MSC v.1943 64 bit (ARM64)]
ARM64
C:\Workspace\phi-cpu-profile\tools\python312\python.exe
```

Confirm Python 3.12.10 and ARM64. The executable path should be inside this workspace. A WindowsApps alias on PATH is not used by the remaining commands.

Download [pip's official bootstrap script](https://pip.pypa.io/en/stable/installation/) and record the file identity before executing it. The SHA-256 identifies this download; it is not a code review or a publisher-provided checksum.

```powershell
Invoke-WebRequest 'https://bootstrap.pypa.io/get-pip.py' `
    -OutFile '.\tools\get-pip.py' -ErrorAction Stop
$bootstrapFile = Get-Item -LiteralPath '.\tools\get-pip.py' -ErrorAction Stop

[pscustomobject]@{
    FileName = $bootstrapFile.Name
    Bytes = $bootstrapFile.Length
    SHA256 = (Get-FileHash -LiteralPath $bootstrapFile.FullName -Algorithm SHA256).Hash
} | Format-List
```

The tested download returned:

```output
FileName : get-pip.py
Bytes    : 2397416
SHA256   : 5E94C07A6EDD97B0253953E677990ADD4F01A9AE5A56EE3FF00FBFA17156985F
```

The URL can serve an updated script later, so your byte count and SHA-256 can differ. Keep your recorded hash with your experiment notes.

Run the downloaded script with the workspace-local interpreter and confirm that pip was installed into that interpreter:

```powershell
& '.\tools\python312\python.exe' '.\tools\get-pip.py' --no-warn-script-location
if ($LASTEXITCODE -ne 0) { throw 'pip bootstrap failed.' }

& '.\tools\python312\python.exe' -m pip --version
if ($LASTEXITCODE -ne 0) { throw 'pip version check failed.' }
```

The relevant lines from the tested output were:

```output
Successfully installed pip-26.3.1
pip 26.3.1 from C:\Workspace\phi-cpu-profile\tools\python312\Lib\site-packages\pip (python 3.12)
```

The pip version can change when the bootstrap script is updated. Confirm that the reported path belongs to your workspace-local interpreter.

Install the tested packages. `olefile` is used later to read official Python symbol packages without running an MSI installer. Check the installer exit code before continuing:

```powershell
& '.\tools\python312\python.exe' -m pip install onnxruntime==1.32.0 onnxruntime-genai==0.20.0 huggingface-hub==2.5.0 olefile==0.47 --no-warn-script-location
$pipExitCode = $LASTEXITCODE
$pipExitCode
if ($pipExitCode -ne 0) { throw 'Package installation failed.' }
```

The tested installation log reported all four requested versions as installed, and the final exit code was:

```output
0
```

These commands pin the four direct packages. Pip can select newer transitive dependencies in a later run, so preserve the complete installation log with your measurement evidence.

Check the four runtime imports and installed versions separately:

```powershell
& '.\tools\python312\python.exe' -c "import platform, importlib.metadata as m, onnxruntime as ort, onnxruntime_genai, huggingface_hub, olefile; print(platform.machine()); print({p: m.version(p) for p in ('onnxruntime', 'onnxruntime-genai', 'huggingface-hub', 'olefile')}); print(ort.get_available_providers())"
if ($LASTEXITCODE -ne 0) { throw 'Runtime import check failed.' }
```

On the tested NVIDIA RTX Spark, the output was:

```output
ARM64
{'onnxruntime': '1.32.0', 'onnxruntime-genai': '0.20.0', 'huggingface-hub': '2.5.0', 'olefile': '0.47'}
['AzureExecutionProvider', 'CPUExecutionProvider']
```

`CPUExecutionProvider` is available, but this import check does not show which provider a model will actually use. The inference scripts clear provider choices for the CPU workflow. Import success is a functionality check; inspect binary machine types separately if you need an inventory of every compiled dependency.

## What you have learned

You have separated the throughput experiment from the profiling experiment and prepared a workspace with explicit paths. Next, obtain a fixed model revision so changes in the model do not become an extra variable in the thread comparison.
