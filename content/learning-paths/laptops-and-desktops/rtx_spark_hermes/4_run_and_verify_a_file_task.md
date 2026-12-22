---
title: 'Complete a file task with local inference'
weight: 5
layout: learningpathall
---

## Complete and verify a file task with Hermes

Use the local model to drive a small agent task: read three Markdown files, write a summary, and read that summary back. The model supplies the instructions for tool use, and Hermes performs the local file operations.

This resembles a common developer workflow: gather details from a few notes and turn them into one concise document. The inputs are intentionally small enough to inspect by hand. That lets you follow how the agent gets information and produces a filesystem result.

There are three parts to a convincing result. Tool details show which operations ran, the summary shows what the agent produced, and input hashes show whether the source files changed. You will inspect each part separately. For preparation and verification, you will save the complete scripts shown below and run each through its own short command. This keeps the checks reusable and lets you inspect their logic before running them.

## Step 1: Create the task inputs

Start by preparing a script for Windows PowerShell 5.1. It takes an absolute task directory, creates an `inputs` subfolder, and writes three UTF-8 Markdown files. It stops with an error if the task directory already exists; it does not overwrite another task or create the summary for the agent.

Before creating files, check that the task directory, preparation script and hash baseline are absent:

```powershell
[pscustomobject]@{
    TaskDirectoryExists = Test-Path -LiteralPath 'C:\llama-cpu\agent-task'
    PreparationScriptExists = Test-Path -LiteralPath 'C:\llama-cpu\scripts\New-AgentTask.ps1' -PathType Leaf
    BaselineExists = Test-Path -LiteralPath 'C:\llama-cpu\verification\agent-task-inputs.json' -PathType Leaf
} | Format-List
```

The checked Windows session returned:

```text
TaskDirectoryExists     : False
PreparationScriptExists : False
BaselineExists          : False
```

If any value is `True`, inspect the existing file or directory before choosing a new task location. Use a text editor to save the complete code below as `C:\llama-cpu\scripts\New-AgentTask.ps1`. The script writes fixed tutorial inputs; it does not discover hardware specifications. Review the three document contents before saving.

```powershell
#requires -Version 5.1
<#
.SYNOPSIS
Creates three Markdown inputs in a new task directory.
.DESCRIPTION
Does not invoke Hermes, create a summary, or capture a hash baseline.
Existing task directories are never overwritten.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$TaskDirectory
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

try {
    if (-not [System.IO.Path]::IsPathRooted($TaskDirectory)) {
        throw 'TaskDirectory must be an absolute Windows path.'
    }
    $taskPath = [System.IO.Path]::GetFullPath($TaskDirectory)
    if (Test-Path -LiteralPath $taskPath) {
        throw "The task directory already exists: $taskPath. Select a new directory."
    }

    $inputPath = Join-Path $taskPath 'inputs'
    New-Item -ItemType Directory -Path $inputPath -ErrorAction Stop | Out-Null
    $files = [ordered]@{
        'platform.md' = "# Platform`nPlatform: NVIDIA RTX Spark N1X.`n"
        'runtime.md' = "# Runtime`nBackend: llama.cpp CPU.`nInference threads: 4.`n"
        'model.md' = "# Model`nModel: NVIDIA Nemotron 3 Nano 30B-A3B.`nQuantization: Q8_0.`n"
    }
    $encoding = New-Object System.Text.UTF8Encoding($false)
    foreach ($name in $files.Keys) {
        $filePath = Join-Path $inputPath $name
        $stream = [System.IO.File]::Open($filePath, [System.IO.FileMode]::CreateNew,
            [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
        try {
            $bytes = $encoding.GetBytes($files[$name])
            $stream.Write($bytes, 0, $bytes.Length)
        }
        finally {
            $stream.Dispose()
        }
    }
    Write-Host "Created input files in: $inputPath"
    Write-Host 'Inspect the inputs and capture their hashes before asking Hermes to work.'
    exit 0
}
catch {
    Write-Error -Message $_.Exception.Message -ErrorAction Continue
    exit 1
}
```

After saving the file, run this separate command in Windows PowerShell 5.1:

```powershell
& 'C:\llama-cpu\scripts\New-AgentTask.ps1' `
    -TaskDirectory 'C:\llama-cpu\agent-task'
```

The Windows run returned:

```text
Created input files in: C:\llama-cpu\agent-task\inputs
Inspect the inputs and capture their hashes before asking Hermes to work.
```

The immediate `$LASTEXITCODE` check returned `0`. If you chose another working root, substitute it consistently in this command and the later prompt. Creating the files and running Hermes are separate operations: at this stage there should be three source documents and no generated summary.

## Step 2: Inspect the inputs

Check the script result, then list the files:

```powershell
if ($LASTEXITCODE -ne 0) { throw 'Input preparation failed. Inspect the script error before continuing.' }
$taskDir = 'C:\llama-cpu\agent-task'
$inputDir = Join-Path $taskDir 'inputs'
Get-ChildItem -LiteralPath $inputDir -File | Select-Object Name,Length
Get-Content -LiteralPath (Join-Path $inputDir 'platform.md')
Get-Content -LiteralPath (Join-Path $inputDir 'runtime.md')
Get-Content -LiteralPath (Join-Path $inputDir 'model.md')
```

The Windows readback found three files with lengths of 43 bytes (`platform.md`), 56 bytes (`runtime.md`) and 67 bytes (`model.md`). Their contents were:

```text
# Platform
Platform: NVIDIA RTX Spark N1X.
# Runtime
Backend: llama.cpp CPU.
Inference threads: 4.
# Model
Model: NVIDIA Nemotron 3 Nano 30B-A3B.
Quantization: Q8_0.
```

Each file contributes a different part of the example configuration: platform, runtime or model. These fixed tutorial facts are not measurements of the current computer. Their purpose is to give the summary a clear, checkable target, with one named source for each bullet.

## Step 3: Save an input-hash baseline

A correct summary and unchanged source files answer different questions. Before asking the agent to act, save the three input hashes outside its task directory. The baseline is a small JSON array containing each source filename and its SHA256; it is an input to the later verification script.

```powershell
$baselinePath = 'C:\llama-cpu\verification\agent-task-inputs.json'
New-Item -ItemType Directory -Path (Split-Path -Parent $baselinePath) -Force -ErrorAction Stop | Out-Null
if (Test-Path -LiteralPath $baselinePath) {
    throw 'The baseline already exists. Preserve it and choose a new task and baseline for a new attempt.'
}
```

Continue only if the guard returns to the prompt without an error. Then write the baseline in a separate command block:

```powershell
Get-ChildItem -LiteralPath $inputDir -File | Sort-Object Name |
    ForEach-Object {
        [pscustomobject]@{
            Name = $_.Name
            Hash = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
        }
    } | ConvertTo-Json |
    Set-Content -LiteralPath $baselinePath -Encoding UTF8 -ErrorAction Stop
```

Confirm the saved values:

```powershell
Get-Content -LiteralPath $baselinePath -Raw
```

The saved baseline returned:

```json
[
  { "Name": "model.md", "Hash": "360D098CD0FD0EA4411914CF62FE728CF9BF53629E291FB952A8B6FBE56ECA78" },
  { "Name": "platform.md", "Hash": "AB39CA3FF1973BB4042F1F3D42C9EB8D11FE90E506807D450B34EDB8D05B9889" },
  { "Name": "runtime.md", "Hash": "827AA03B014EA5B60FE5A63DD9C412C4CA343B77A76C2F7583923A04FD92B9F3" }
]
```

Keep this file separate from `agent-task`, the directory the model is instructed to use. Do not regenerate it after the task to make a failed comparison pass. Because the baseline is saved, you can run verification in another PowerShell session without relying on `$inputHashes` remaining in memory.

## Step 4: Ask Hermes to perform the task

Open a new session using **RTX Nemotron CPU**. Paste the prompt below, changing every path consistently if your working root differs.

Absolute paths make the inputs, working directory and intended output explicit. They also give you exact values to compare with tool details if the agent reports a missing file.

```text
Use tools to read these exact input files:

C:\llama-cpu\agent-task\inputs\platform.md
C:\llama-cpu\agent-task\inputs\runtime.md
C:\llama-cpu\agent-task\inputs\model.md

If a working directory is required, use:
C:\llama-cpu\agent-task

Write only:
C:\llama-cpu\agent-task\summary.md

Write exactly three Markdown bullets, one per input file. Start each bullet with its source filename in backticks and include all factual details from that file. Read summary.md back using a tool to verify it.

Do not modify the inputs, access files outside the task directory, use the network, or install software. If a tool fails, report the exact path and error instead of substituting another directory or inferring the contents.

Finally report the output path and files actually read.
```

Review permission requests and limit them to the task operations. A directory restriction written in a prompt is an instruction, not an operating-system sandbox.

## Step 5: Inspect the tool operations

Expand the tool details in Hermes. Check the actual input paths, returned file contents, output path and verification read. Reads can be performed through a terminal tool; a dedicated tool name should not be typed as a shell command.

In the current run, the captured tool results showed the three input contents and a read-back of `summary.md`. The capture did not expose the write call's arguments. The independent file read and hash check below establish the resulting artifact and unchanged inputs.

The sequence shows how model inference becomes an agent workflow. The model requests an operation, receives its result, and continues toward the requested output. Looking at these intermediate operations helps you distinguish a completed file task from a final message that merely describes one.

If the agent uses the parent directory instead of `agent-task\inputs`, correct the paths rather than recreating files that already exist.

## Step 6: Read the output yourself

The agent's verification read is useful, but also open the file independently. This checks what another program can see on the filesystem.

```powershell
Get-Content -LiteralPath 'C:\llama-cpu\agent-task\summary.md' -Raw -ErrorAction Stop
```

The tested task produced:

```text
- `platform.md`: Platform: NVIDIA RTX Spark N1X.
- `runtime.md`: Backend: llama.cpp CPU. Inference threads: 4.
- `model.md`: Model: NVIDIA Nemotron 3 Nano 30B-A3B. Quantization: Q8_0.
```

## Step 7: Verify the summary and source integrity

`Test-AgentTask.ps1` contains the reusable acceptance checks. It requires exactly three bullets, a source filename at the start of each bullet, and the required facts from each document. It also compares the current inputs with the saved baseline. It does not repair the summary or update the baseline.

Save the following complete code as `C:\llama-cpu\scripts\Test-AgentTask.ps1`. The required facts are defined in one table so you can see exactly what this example accepts. If you adapt the task later, update its inputs and acceptance criteria together.

```powershell
#requires -Version 5.1
<#
.SYNOPSIS
Checks the three-bullet summary and compares input hashes with a saved baseline.
.DESCRIPTION
Read-only validation. Does not create or repair the summary or update the baseline.
The baseline must be a JSON array of Name and Hash objects saved outside the task directory.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$TaskDirectory,

    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$BaselinePath
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

try {
    foreach ($path in @($TaskDirectory, $BaselinePath)) {
        if (-not [System.IO.Path]::IsPathRooted($path)) {
            throw 'TaskDirectory and BaselinePath must be absolute Windows paths.'
        }
    }
    $taskPath = [System.IO.Path]::GetFullPath($TaskDirectory).TrimEnd('\', '/')
    $baselineFile = [System.IO.Path]::GetFullPath($BaselinePath)
    if ($baselineFile.StartsWith($taskPath + [System.IO.Path]::DirectorySeparatorChar,
            [System.StringComparison]::OrdinalIgnoreCase) -or
            $baselineFile.Equals($taskPath, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw 'Keep the baseline outside the task directory.'
    }

    $inputPath = Join-Path $taskPath 'inputs'
    $names = @('platform.md', 'runtime.md', 'model.md')
    $baselineJson = Get-Content -LiteralPath $baselineFile -Raw -Encoding UTF8
    $parsedBaseline = $baselineJson | ConvertFrom-Json
    $baseline = @($parsedBaseline)
    if ($baseline.Count -ne 3) { throw 'Expected three baseline entries.' }
    $currentInputs = @(Get-ChildItem -LiteralPath $inputPath -File)
    if ($currentInputs.Count -ne 3) { throw 'Expected exactly three input files.' }

    foreach ($name in $names) {
        $entries = @($baseline | Where-Object { $_.Name -eq $name })
        if ($entries.Count -ne 1 -or [string]$entries[0].Hash -notmatch '^[A-Fa-f0-9]{64}$') {
            throw "Invalid or missing baseline entry for $name."
        }
        $inputFile = Join-Path $inputPath $name
        $currentHash = (Get-FileHash -LiteralPath $inputFile -Algorithm SHA256).Hash
        if ($currentHash -ne $entries[0].Hash) { throw "Input changed: $inputFile" }
    }

    $summaryPath = Join-Path $taskPath 'summary.md'
    $summary = Get-Content -LiteralPath $summaryPath -Raw -Encoding UTF8
    $lines = @($summary -split '\r?\n' | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })
    if ($lines.Count -ne 3 -or @($lines | Where-Object { $_ -notmatch '^\s*-\s+' }).Count -gt 0) {
        throw 'Expected exactly three Markdown bullets and no other nonempty lines.'
    }

    $requirements = [ordered]@{
        'platform.md' = @('NVIDIA RTX Spark N1X')
        'runtime.md' = @('llama.cpp CPU', 'Inference threads: 4')
        'model.md' = @('NVIDIA Nemotron 3 Nano 30B-A3B', 'Q8_0')
    }
    foreach ($name in $requirements.Keys) {
        $prefix = '- ' + [char]96 + $name + [char]96
        $matchingBullets = @($lines | Where-Object { $_.TrimStart().StartsWith($prefix) })
        if ($matchingBullets.Count -ne 1) { throw "Missing or repeated source bullet: $name" }
        foreach ($fact in $requirements[$name]) {
            if (-not $matchingBullets[0].Contains($fact)) { throw "Missing fact in $name`: $fact" }
        }
    }

    Write-Host "Summary content checks passed: $summaryPath"
    Write-Host 'All three input files are unchanged.'
    exit 0
}
catch {
    Write-Error -Message $_.Exception.Message -ErrorAction Continue
    exit 1
}
```

Run it with both paths explicitly. These parameters let it work in a new terminal, independently of the session used to prepare the task.

```powershell
& 'C:\llama-cpu\scripts\Test-AgentTask.ps1' `
    -TaskDirectory 'C:\llama-cpu\agent-task' `
    -BaselinePath 'C:\llama-cpu\verification\agent-task-inputs.json'
```

The current Windows run returned:

```text
Summary content checks passed: C:\llama-cpu\agent-task\summary.md
All three input files are unchanged.
```

Check its exit status separately:

```powershell
$LASTEXITCODE
```

The immediate result was `0`.

The script reports success only after both the summary checks and hash comparisons pass. A missing fact, changed input, missing baseline or incomplete output is a failure to investigate, rather than a reason to ask the model to claim success again.

This is a small example of an application acceptance check: define which facts and structure are required, then test the generated artifact against them. The original three-file task produced the required summary and unchanged input hashes. These checks cover the selected files; they are not an audit of every action on the computer.

## When the output needs correction

If the verifier rejects the summary, inspect the reported failure before asking Hermes to correct only `summary.md`. Keep the original input-hash baseline and rerun the verifier after any correction. Do not edit the output by hand and then describe it as the agent's result.

In an earlier test, the first summary did not have exactly three bullet lines. Hermes reread the inputs, rewrote the summary and read it back; the corrected file then passed independent verification. An earlier tool attempt also reported `ValueError: too many values to unpack (expected 3, got 8)`; later tool reads succeeded. These events belong to the earlier test, not to the clean three-line result shown above.

![Earlier Hermes test showing a summary write and read-back after a correction request.#center](images/hermes-file-task-write-readback.png)

*Earlier correction example using a different task directory. The screenshot does not show all source-file reads or the full write arguments.*

## What you have learned

The CPU-hosted model can support a file task whose outcome you inspect independently. Preparation, agent execution and verification now have separate entry points, and the saved baseline makes the check reusable. The final page looks at the running Arm64 components and closes the model service.