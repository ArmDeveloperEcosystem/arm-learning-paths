---
title: "Build llama.cpp for the Arm CPU"
description: "Build llama.cpp with the CPU backend and inspect its Arm64 executables and CPU library."
weight: 4
draft: true
layout: learningpathall
---

## Build llama.cpp for the Arm CPU


Build the CPU runtime once and reuse it for both command-line generation and the local model server. This gives your Windows application a native model-execution route using the Arm CPU.

## Step 1: Prepare a work directory

Use the Arm64 developer PowerShell from the previous section. The path below is an example for a new checkout. If you already have working binaries, use their source and output paths instead of creating another build.

```powershell
$workRoot = 'C:\llama-cpu'
$sourceDir = Join-Path $workRoot 'src\llama.cpp'
New-Item -ItemType Directory -Path (Join-Path $workRoot 'src') -Force | Out-Null
```

## Step 2: Download the source

The destination must not contain another checkout.

```powershell
git clone https://github.com/ggml-org/llama.cpp.git $sourceDir
```

Check the clone operation before running another native command:

```powershell
$LASTEXITCODE
```

Continue when the exit code is `0`.

## Step 3: Check out the master branch

Enter the source directory and select the upstream `master` branch:

```powershell
Set-Location $sourceDir
git checkout master
```

{{% notice Note %}}
The RTX Spark validation used llama.cpp commit `218c576c89c83293a58d2d6169a93c0ec39c8b1a`. A fresh clone may contain a newer commit, so the build and output values shown below describe the tested revision.
{{% /notice %}}

Check the checkout result before running another native command:

```powershell
$LASTEXITCODE
```

Then record the selected revision:

```powershell
git rev-parse HEAD
```

The recorded RTX Spark run returned:

```text
218c576c89c83293a58d2d6169a93c0ec39c8b1a
```

Your SHA may differ if `master` has advanced. Record it before building; the CMake and build output below are from the revision in the note.

## Step 4: Configure the CPU build

Run in the source directory:

```powershell
cmake --preset arm64-windows-llvm-release -B build-cpu `
    -DGGML_CUDA=OFF -DGGML_OPENMP=OFF
```

The recorded CMake configure output was:

```text
Preset CMake variables:

  CMAKE_BUILD_TYPE="RelWithDebInfo"
  CMAKE_EXPORT_COMPILE_COMMANDS="ON"
  CMAKE_INSTALL_RPATH="$ORIGIN;$ORIGIN/.."
  CMAKE_TOOLCHAIN_FILE="C:/llama-cpu/src/llama.cpp/cmake/arm64-windows-llvm.cmake"

-- The C compiler identification is Clang 19.1.5 with GNU-like command-line
-- The CXX compiler identification is Clang 19.1.5 with GNU-like command-line
-- Detecting C compiler ABI info
-- Detecting C compiler ABI info - done
-- Check for working C compiler: C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/VC/Tools/Llvm/ARM64/bin/clang.exe - skipped
-- Detecting C compile features
-- Detecting C compile features - done
-- Detecting CXX compiler ABI info
-- Detecting CXX compiler ABI info - done
-- Check for working CXX compiler: C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/VC/Tools/Llvm/ARM64/bin/clang++.exe - skipped
-- Detecting CXX compile features
-- Detecting CXX compile features - done
-- llama.cpp version: 1.1.1-dev
CMAKE_BUILD_TYPE=RelWithDebInfo
-- Found Git: C:/Program Files/Git/cmd/git.exe (found version "2.56.1.windows.1")
-- The ASM compiler identification is Clang with GNU-like command-line
-- Found assembler: C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/VC/Tools/Llvm/ARM64/bin/clang.exe
-- Setting GGML_NATIVE_DEFAULT to OFF
-- Performing Test CMAKE_HAVE_LIBC_PTHREAD
-- Performing Test CMAKE_HAVE_LIBC_PTHREAD - Failed
-- Check if compiler accepts -pthread
-- Check if compiler accepts -pthread - no
-- Looking for pthread_create in pthreads
-- Looking for pthread_create in pthreads - not found
-- Looking for pthread_create in pthread
-- Looking for pthread_create in pthread - not found
-- Found Threads: TRUE
-- Warning: ccache not found - consider installing it for faster compilation or disable this warning with GGML_CCACHE=OFF
-- CMAKE_SYSTEM_PROCESSOR: arm64
-- GGML_SYSTEM_ARCH: ARM
-- Including CPU backend
-- ARM detected
-- Performing Test GGML_COMPILER_SUPPORTS_FP16_FORMAT_I3E
-- Performing Test GGML_COMPILER_SUPPORTS_FP16_FORMAT_I3E - Failed
-- Checking for ARM features using flags:
-- Performing Test HAVE_DOTPROD
-- Performing Test HAVE_DOTPROD - Success
-- Performing Test HAVE_SVE
-- Performing Test HAVE_SVE - Failed
-- Performing Test HAVE_MATMUL_INT8
-- Performing Test HAVE_MATMUL_INT8 - Success
-- Performing Test HAVE_FMA
-- Performing Test HAVE_FMA - Success
-- Performing Test HAVE_FP16_VECTOR_ARITHMETIC
-- Performing Test HAVE_FP16_VECTOR_ARITHMETIC - Failed
-- Performing Test HAVE_SME
-- Performing Test HAVE_SME - Failed
-- Adding CPU backend variant ggml-cpu:
-- ggml version: 1.2.0
-- ggml commit:  218c576c8
-- Could NOT find OpenSSL, try to set the path to OpenSSL root folder in the system variable OPENSSL_ROOT_DIR (missing: OPENSSL_CRYPTO_LIBRARY OPENSSL_INCLUDE_DIR)
CMake Warning at vendor/cpp-httplib/CMakeLists.txt:154 (message):
  OpenSSL not found, HTTPS support disabled


-- Generating embedded license file for target: llama-app
-- Configuring done (13.1s)
-- Generating done (0.6s)
-- Build files have been written to: C:/llama-cpu/src/llama.cpp/build-cpu
```

Check the configure exit status before running another native command:

```powershell
$LASTEXITCODE
```

The recorded configure reached `Generating done` and wrote build files under `build-cpu`. The pasted output does not include the value of `$LASTEXITCODE`; confirm it was `0` before treating this configure as fully passed. The preset's actual build type is `RelWithDebInfo`, despite `release` appearing in its name.

Inspect the relevant cache entries in the same checkout:

```powershell
Select-String -Path '.\build-cpu\CMakeCache.txt' `
    -Pattern '^(CMAKE_BUILD_TYPE|GGML_CPU|GGML_CUDA|GGML_OPENMP|GGML_CPU_KLEIDIAI):' |
    ForEach-Object { $_.Line }
```

The tested RTX Spark cache at commit `218c576c89c83293a58d2d6169a93c0ec39c8b1a` returned:

```text
CMAKE_BUILD_TYPE:STRING=RelWithDebInfo
GGML_CPU:BOOL=ON
GGML_CPU_KLEIDIAI:BOOL=OFF
GGML_CUDA:BOOL=OFF
GGML_OPENMP:BOOL=OFF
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

At the tested revision, the Arm64 LLVM toolchain selects `-march=armv8.7-a`. Confirm that the CPU target selected by the toolchain is compatible with your device before using the resulting binary. An Arm64 PE header identifies the executable architecture; it does not establish compatibility with every Arm64 CPU. Changes to the CPU target or toolchain require their own build and runtime checks. The build and generation results in this path were obtained on RTX Spark.

## Step 5: Compile the CLI and server

```powershell
cmake --build build-cpu --target llama-cli llama-server --parallel 4
```

Selected lines from the recorded build output are shown below; the middle of the log was omitted:

```text
[11/193] Building C object ggml/src/CMakeFiles/ggml-base.dir/ggml-quants.c.obj
In file included from C:/llama-cpu/src/llama.cpp/ggml/src/ggml-quants.c:4:
In file included from C:/llama-cpu/src/llama.cpp/ggml/src\ggml-quants.h:4:
C:/llama-cpu/src/llama.cpp/ggml/src\ggml-common.h:79:9: warning: keyword is hidden by macro definition [-Wkeyword-macro]
   79 | #define static_assert(cond, msg) _Static_assert(cond, msg)
      |         ^
1 warning generated.
[16/193] Building CXX object ggml/src/CMakeFiles/ggml-cpu.dir/ggml-cpu/amx/mmq.cpp.obj
In file included from C:/llama-cpu/src/llama.cpp/ggml/src/ggml-cpu/amx/mmq.cpp:11:
In file included from C:/llama-cpu/src/llama.cpp/ggml/src/ggml-cpu\quants.h:4:
C:/llama-cpu/src/llama.cpp/ggml/src/.\ggml-common.h:204:9: warning: anonymous structs are a GNU extension [-Wgnu-anonymous-struct]
  204 |         struct {
      |         ^
C:/llama-cpu/src/llama.cpp/ggml/src/.\ggml-common.h:204:9: warning: anonymous types declared in an anonymous union are an extension [-Wnested-anon-types]
C:/llama-cpu/src/llama.cpp/ggml/src/.\ggml-common.h:240:9: warning: anonymous structs are a GNU extension [-Wgnu-anonymous-struct]
  240 |         struct {
      |         ^

...
...
...

1 warning generated.
[189/193] Building CXX object tools/server/CMakeFiles/llama-server-impl.dir/server-models.cpp.obj
In file included from C:/llama-cpu/src/llama.cpp/tools/server/server-models.cpp:2:
In file included from C:/llama-cpu/src/llama.cpp/common/.\http.h:5:
C:/llama-cpu/src/llama.cpp/vendor/nlohmann/..\cpp-httplib/httplib.h:333:17: warning: extension used [-Wlanguage-extension-token]
  333 | using ssize_t = __int64;
      |                 ^
1 warning generated.
[193/193] Linking CXX executable bin\llama-cli.exe

```

Check compilation separately:

```powershell
$LASTEXITCODE
```

The excerpt reaches `[193/193]`, but it does not show the build exit status or the complete log. Confirm that `$LASTEXITCODE` is `0` and that both `llama-cli.exe` and `llama-server.exe` exist under `build-cpu\bin`. Keep their DLLs alongside the executables.

## Step 6: Inspect the binary architecture

`C:\llama-cpu\tools\Test-Arm64Binaries.ps1` is a tutorial file that you create from the code block below; it is not included in the llama.cpp clone. Its `tools` folder is under `C:\llama-cpu`, separate from `C:\llama-cpu\src\llama.cpp\tools`. Create `C:\llama-cpu\tools` if needed, then save the script there.

The program checks the three native build outputs. It opens `llama-cli.exe`, `llama-server.exe` and `ggml-cpu.dll` as data, follows each DOS header's PE offset and checks that the PE machine field is `0xAA64` (Arm64). It does not execute the binaries or start a model. A missing file, invalid header or other architecture fails the check.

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

Then run the saved file from the same developer PowerShell. If PowerShell blocks the `.ps1` file, follow the execution policy step in the previous section. The script path and input directory are explicit:

```powershell
& 'C:\llama-cpu\tools\Test-Arm64Binaries.ps1' `
    -BinDir 'C:\llama-cpu\src\llama.cpp\build-cpu\bin'
```

The recorded RTX Spark result for commit `218c576c89c83293a58d2d6169a93c0ec39c8b1a` was:

```text
File             Machine Architecture
----             ------- ------------
llama-cli.exe    AA64    ARM64
llama-server.exe AA64    ARM64
ggml-cpu.dll     AA64    ARM64
```

Check the helper result separately:

```powershell
$LASTEXITCODE
```

Continue only when it returns `0` and lists all three files as `AA64` / `ARM64`. On the tested RTX Spark, the reader-saved helper reported these values for all three files and returned `0` under native Arm64 Windows PowerShell 5.1. The helper consolidates the repeated parsing; model loading and generation remain separate checks in the next section.

## Step 7: Check executable startup

```powershell
& '.\build-cpu\bin\llama-cli.exe' --version
```

The recorded CLI output was:

```text
version: 1.1.1-dev (build 13111, commit 218c576c8)
built with Clang 19.1.5 for Windows arm64
```

Then check the server:

```powershell
& '.\build-cpu\bin\llama-server.exe' --version
```

The recorded server output was:

```text
version: 1.1.1-dev (build 13111, commit 218c576c8)
built with Clang 19.1.5 for Windows arm64
```

## Understand the build messages

The tested configuration did not find OpenSSL, so built-in HTTPS support was disabled. Download the model separately in the next section and serve it through loopback HTTP.

Windows PowerShell 5.1 can display native stderr output as a red `NativeCommandError` entry even when the native program succeeds. Read the complete message; compiler errors and nonzero exit codes still require investigation.

## What you have learned

You have built and inspected an Arm64 CPU runtime. The same runtime can now perform model generation and expose that capability to a Windows application without adding a CUDA build.
