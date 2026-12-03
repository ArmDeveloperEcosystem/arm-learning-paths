---
title: "Build llama.cpp for the Arm CPU"
description: "Build llama.cpp with the CPU backend and inspect its Arm64 executables and CPU library."
weight: 4
draft: true
layout: learningpathall
---

<!-- VERIFY: LP2 adaptation of tested CPU reference operations. Reproduce the normalized paths and new reading sequence; reuse existing verified assets. -->

Build the CPU runtime once and reuse it for both command-line generation and the local model server. This gives your Windows application a native model-execution route using the Arm CPU.

<!-- VERIFY: [A4] The CPU configure/build and binary checks passed on the target. The following reader commands split the original operations and normalize paths to C:\Workspace\arm-local-ai; these reorganized blocks require a reader reproduction pass. Do not treat this editorial change as a requirement to rebuild existing working binaries. -->

## 1. Prepare a work directory

Use the Arm64 developer PowerShell from the previous section. The path below is an example for a new checkout. If you already have working binaries, use their source and output paths instead of creating another build.

```powershell
$workRoot = 'C:\Workspace\arm-local-ai'
$sourceDir = Join-Path $workRoot 'llama.cpp'
New-Item -ItemType Directory -Path $workRoot -Force | Out-Null
```

## 2. Download the source

The destination must not contain another checkout.

```powershell
git clone https://github.com/ggml-org/llama.cpp.git $sourceDir
```

Check the clone operation before running another native command:

```powershell
$LASTEXITCODE
```

Continue when the exit code is `0`.

## 3. Select the tested revision

```powershell
Set-Location $sourceDir
git checkout --detach 8e23278c7c36f4429fb237467d50e2935a91e655
```

Check the operation:

```powershell
$LASTEXITCODE
```

Then inspect the selected revision:

```powershell
git rev-parse HEAD
```

The returned SHA must match `8e23278c7c36f4429fb237467d50e2935a91e655`.

## 4. Configure the CPU build

Run in the source directory:

```powershell
cmake --preset arm64-windows-llvm-release -B build-cpu `
    -DGGML_CUDA=OFF -DGGML_OPENMP=OFF
```

Check the configure result in a separate block:

```powershell
$LASTEXITCODE
```

The tested configure returned `0`. The preset's actual build type is `RelWithDebInfo`, despite `release` appearing in its name.

Inspect the relevant cache entries:

```powershell
Select-String -Path '.\build-cpu\CMakeCache.txt' `
    -Pattern '^(CMAKE_BUILD_TYPE|GGML_CPU|GGML_CUDA|GGML_OPENMP|GGML_CPU_KLEIDIAI):'
```

| Setting in the tested build | Meaning |
| --- | --- |
| `GGML_CPU=ON` | CPU backend included |
| `GGML_CUDA=OFF` | CUDA backend disabled |
| `GGML_OPENMP=OFF` | OpenMP disabled for this tested toolchain configuration |
| `GGML_CPU_KLEIDIAI=OFF` | KleidiAI was not enabled in this build |
| `CMAKE_BUILD_TYPE=RelWithDebInfo` | Optimized build configuration with debug information |

This configuration enables the CPU inference route used below. It does not establish that a particular Arm instruction extension executed.

### Adapting the build to another Windows on Arm device

At the pinned revision, the Arm64 LLVM toolchain selects `-march=armv8.7-a`. Confirm that the CPU target selected by the toolchain is compatible with your device before using the resulting binary. An Arm64 PE header identifies the executable architecture; it does not establish compatibility with every Arm64 CPU. Changes to the CPU target or toolchain require their own build and runtime checks. The build and generation results in this path were obtained on RTX Spark.

## 5. Compile the CLI and server

```powershell
cmake --build build-cpu --target llama-cli llama-server --parallel 4
```

Check compilation separately:

```powershell
$LASTEXITCODE
```

The tested build completed with exit code `0`. The executables and their DLLs are in `build-cpu\bin`. Keep those DLLs alongside the executables.

## 6. Inspect the binary architecture

Create `C:\Workspace\arm-local-ai\tools\Test-Arm64Binaries.ps1` in a text editor. The program below checks the three native build outputs. It opens `llama-cli.exe`, `llama-server.exe` and `ggml-cpu.dll` as data, follows each DOS header's PE offset and checks that the PE machine field is `0xAA64` (Arm64). It does not execute the binaries or start a model. A missing file, invalid header or other architecture fails the check.

Paste the following complete program into that file and save it:

```powershell
# Requires Windows PowerShell 5.1 or PowerShell 7.
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$BinDir
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

try {
    foreach ($name in @('llama-cli.exe', 'llama-server.exe', 'ggml-cpu.dll')) {
        $path = Join-Path $BinDir $name
        $stream = [System.IO.File]::OpenRead($path)
        $reader = New-Object System.IO.BinaryReader($stream)
        try {
            if ($stream.Length -lt 64 -or $reader.ReadUInt16() -ne 0x5A4D) {
                throw "Not a DOS/PE image: $path"
            }
            $stream.Position = 0x3C
            $peOffset = $reader.ReadInt32()
            if ($peOffset -lt 64 -or [long]$peOffset + 6 -gt $stream.Length) {
                throw "Invalid PE header offset: $path"
            }
            $stream.Position = $peOffset
            if ($reader.ReadUInt32() -ne 0x00004550) {
                throw "Invalid PE signature: $path"
            }
            $machine = $reader.ReadUInt16()
            if ($machine -ne 0xAA64) {
                throw ('Expected ARM64 (AA64), found {0:X4}: {1}' -f $machine, $path)
            }
            [pscustomobject]@{
                File = $name
                Machine = '{0:X4}' -f $machine
                Architecture = 'ARM64'
            }
        }
        finally {
            $reader.Dispose()
        }
    }
    exit 0
}
catch {
    Write-Error -ErrorRecord $_ -ErrorAction Continue
    exit 1
}
```

Then run the saved file from the same developer PowerShell. The script path and input directory are explicit:

```powershell
& 'C:\Workspace\arm-local-ai\tools\Test-Arm64Binaries.ps1' `
    -BinDir 'C:\Workspace\arm-local-ai\llama.cpp\build-cpu\bin'
```

Check the helper result separately:

```powershell
$LASTEXITCODE
```

Continue only when it returns `0` and lists all three files as `AA64` / `ARM64`. On the tested RTX Spark, the reader-saved helper reported these values for all three files and returned `0` under native Arm64 Windows PowerShell 5.1. The helper consolidates the repeated parsing; model loading and generation remain separate checks in the next section.

## 7. Check executable startup

```powershell
& '.\build-cpu\bin\llama-cli.exe' --version
```

Check its exit status:

```powershell
$LASTEXITCODE
```

Then check the server:

```powershell
& '.\build-cpu\bin\llama-server.exe' --version
```

Check its exit status:

```powershell
$LASTEXITCODE
```

Both version checks returned `0`, identifying build 12826, commit `8e23278c7`, and Clang 19.1.5 for Windows Arm64.

## Understand the build messages

The tested configuration did not find OpenSSL, so built-in HTTPS support was disabled. Download the model separately in the next section and serve it through loopback HTTP.

The Web UI asset download fell back to `latest` during the tested build. The source SHA therefore does not fix the complete downloaded dependency set. This path exercises the CLI and API; it does not validate the browser UI or claim a fully pinned build.

Windows PowerShell 5.1 can display native stderr output as a red `NativeCommandError` entry even when the native program succeeds. Read the complete message and inspect the native exit status in the next step. Compiler errors and nonzero exit codes still require investigation.

## What you have learned

You have built and inspected an Arm64 CPU runtime. The same runtime can now perform model generation and expose that capability to a Windows application without adding a CUDA build.
