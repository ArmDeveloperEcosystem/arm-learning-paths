---
title: 'Check the native runtime and close the endpoint'
weight: 9
layout: learningpathall
---

The file task has answered a functional question: can this application use the local model and tools to produce the requested document? Architecture inspection answers a different question about the implementation running on the machine. A successful final answer does not identify the interpreter or compiled libraries underneath it.

You will follow the live application's Python processes to their executable files and inspect the binaries they loaded. This connects the native Arm64 discussion to the backend that carried out the task, rather than to a package filename alone. The inspection is read-only and does not launch the packaged Python executable separately.

## Step 1: Inspect the runtime with the Windows script

Keep Hermes Desktop open while preparing this check. The script below discovers the running bundled Python processes, collects their loaded Python binaries and reads the architecture field from each file. It returns a failure if inspection is incomplete, so a partial inventory cannot silently pass.

Use a text editor to save the complete code as `C:\Workspace\arm-local-ai\scripts\Test-HermesRuntime.ps1`:

<!-- VERIFY: Validate copying and running this complete inline script on the target Windows PowerShell 5.1 environment. -->

```powershell
#requires -Version 5.1
<#
.SYNOPSIS
Inspects the PE architecture of running bundled Hermes Python and its loaded Python binaries.
.DESCRIPTION
Windows-only, read-only inspection. Does not start Python, alter permissions or inspect
unloaded packages and unrelated helper executables. A complete inspected set is required.
#>
[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Get-PeArchitecture {
    param([Parameter(Mandatory = $true)][string]$Path)
    $stream = [System.IO.File]::Open($Path, [System.IO.FileMode]::Open,
        [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
    try {
        $reader = New-Object System.IO.BinaryReader($stream)
        if ($stream.Length -lt 64 -or $reader.ReadUInt16() -ne 0x5A4D) {
            throw "Missing MZ signature: $Path"
        }
        $stream.Position = 0x3c
        $offset = $reader.ReadInt32()
        if ($offset -lt 64 -or $offset -gt ($stream.Length - 6)) {
            throw "Invalid PE header offset: $Path"
        }
        $stream.Position = $offset
        if ($reader.ReadUInt32() -ne 0x00004550) { throw "Missing PE signature: $Path" }
        $machine = $reader.ReadUInt16()
        $architecture = switch ($machine) {
            0xAA64 { 'ARM64' }
            0x8664 { 'AMD64' }
            0x014c { 'I386' }
            0xA641 { 'ARM64EC' }
            default { 'Unknown' }
        }
        [pscustomobject]@{
            Path = $Path
            Machine = ('0x{0:X4}' -f $machine)
            Architecture = $architecture
        }
    }
    finally {
        $stream.Dispose()
    }
}

try {
    $pythonProcesses = @(Get-CimInstance Win32_Process |
        Where-Object {
            $_.Name -match '^python(w|3)?\.exe$' -and
            $_.ExecutablePath -like '*NousResearchInc.HermesAgent*'
        } |
        Select-Object Name, ProcessId, ParentProcessId, ExecutablePath)
    if ($pythonProcesses.Count -eq 0) {
        throw 'No inspectable bundled Hermes Python process was found. Keep Hermes open.'
    }
    $pythonProcesses | Format-List | Out-Host

    $moduleErrors = @()
    $modules = @(foreach ($pythonProcess in $pythonProcesses) {
        try {
            $processModules = @((Get-Process -Id $pythonProcess.ProcessId -ErrorAction Stop).Modules |
                Where-Object { $_.ModuleName -match '\.pyd$|^python\d+\.dll$' } |
                Select-Object ModuleName, FileName)
            if ($processModules.Count -eq 0) {
                throw 'No Python binaries were returned for this process.'
            }
            $processModules
        }
        catch {
            $moduleErrors += "PID $($pythonProcess.ProcessId): $($_.Exception.Message)"
        }
    })
    if ($moduleErrors.Count -gt 0) { throw ($moduleErrors -join '; ') }
    if ($modules.Count -eq 0) { throw 'No loaded Python binaries could be inspected.' }

    $pythonPaths = @($pythonProcesses.ExecutablePath | Sort-Object -Unique)
    $modulePaths = @($modules.FileName | Sort-Object -Unique)
    $paths = @(@($pythonPaths) + @($modulePaths) | Sort-Object -Unique)
    $results = @($paths | ForEach-Object { Get-PeArchitecture -Path $_ })
    $results | Format-Table -AutoSize | Out-Host
    if (@($results | Where-Object { $_.Architecture -ne 'ARM64' }).Count -gt 0) {
        throw 'Not every inspected binary is ARM64. Review the reported architecture values.'
    }
    Write-Host "ARM64 interpreter binaries: $($pythonPaths.Count)"
    Write-Host "ARM64 loaded Python binaries: $($modulePaths.Count)"
    Write-Host 'The inspected interpreter and loaded Python binaries are ARM64.'
    Write-Host 'This result does not cover unloaded packages or unrelated helper processes.'
    exit 0
}
catch {
    Write-Error -Message $_.Exception.Message -ErrorAction Continue
    exit 1
}
```

After saving, run this separate command from Windows PowerShell 5.1:

The packaged script was also run successfully with Windows PowerShell 5.1 on the installed Hermes package 2026.7946.591.0: one unique interpreter binary and 53 unique loaded Python binaries passed ARM64 checks. This later inspection used a newer package than the original file-task configuration. The first assistant-side attempt was blocked by its sandbox CIM permissions; a read-only run outside that sandbox passed. This is not evidence that ordinary readers need administrator privileges.

```powershell
& 'C:\Workspace\arm-local-ai\scripts\Test-HermesRuntime.ps1'
```

The script first locates Python processes belonging to the bundled Hermes package and displays their executable paths. It then obtains their loaded `.pyd` extensions and Python runtime DLLs. A process ID is temporary, so the script discovers the current processes rather than relying on a number copied from an example.

These two stages matter for different reasons. The process path identifies which Python installation is actually running Hermes. The loaded-module list extends inspection to compiled files present in that backend. Python packages that have not been imported, or tools running in separate processes, can remain outside this snapshot.

## Step 2: Understand the binary check

The script's `Get-PeArchitecture` helper reads Windows Portable Executable headers. It checks the MZ and PE signatures, finds the machine field, and reports the architecture without executing the inspected file.

| Machine value | Meaning |
| --- | --- |
| 0xAA64 | ARM64 |
| 0x8664 | AMD64 |
| 0x014C | I386 |
| 0xA641 | ARM64EC |

A directory or wheel name containing `arm64` can help you locate a file, but the machine field supplies the binary check. The script stops with an error if the selected inventory cannot be inspected completely or if an inspected binary has another architecture.

The tested application's interpreter and 53 distinct loaded binary files were ARM64: 51 `.pyd` extensions and two Python runtime DLLs. Your count can vary with the package version and features loaded. The purpose is to identify your observed components, not to force the number to match this example.

## Step 3: Check the script result and its scope

Check the script exit status:

```powershell
if ($LASTEXITCODE -ne 0) { throw 'Runtime inspection did not pass. Review the reported process, file or architecture error.' }
```

Review the paths and reported machine values as well. If inspection is denied or the application is no longer running, record the limitation and inspect its cause rather than changing WindowsApps permissions to make the command succeed.

A passing result supports native Arm64 for the observed interpreter and loaded Python binaries. It does not cover unimported packages, Git Bash, browsers or every helper process. Native architecture also does not measure efficiency or explain how much CPU time a component consumes; those questions require a separate workload measurement.

At this point you have two complementary results: an agent task that produced the right file and an inspection of the runtime components supporting the application. Keeping both results specific makes them useful when you later extend or investigate the application.

## Step 4: Stop the model server

After the agent task and runtime inspection have finished, return to the PowerShell window running llama-server. Press **Ctrl+C** and wait for the prompt. Leave other applications and processes alone.

The desktop agent and model server have separate lifetimes. Closing a conversation does not establish that the foreground model service has stopped. Returning to the terminal where you started it gives you a clear way to finish this exercise without disturbing unrelated processes.

Keep the model, task inputs, summary and hash baseline for later use. No uninstall or recursive deletion is required.

## Step 5: Verify endpoint closure

From another Windows PowerShell window, check the port:

```powershell
$portOpen = Test-NetConnection -ComputerName '127.0.0.1' -Port 8090 `
    -InformationLevel Quiet -WarningAction SilentlyContinue
$portOpen
```

The tested endpoint returned:

```text
False
```

A false result confirms that this TCP endpoint is closed. It does not describe how the application exited or imply that Hermes and its configuration were removed. If the port is still open, identify its owner rather than terminating an unrelated process.

## What you have learned

You have connected a CPU-hosted large open-weight model to a local agent, checked a real file-task result, and inspected native Arm64 Python components. The API makes the model reusable by applications without adding a CUDA inference dependency to this workflow.

The reusable result is a model service, an agent configuration, a file task and a verification script that can check its outcome again. You can adapt that pattern to another document task by defining its inputs and acceptance checks. If you later investigate performance, start from a working task and measure the CPU work separately.