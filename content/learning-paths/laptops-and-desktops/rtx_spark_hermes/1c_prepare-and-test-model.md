---
title: "Run Nemotron on the CPU"
description: "Check the Nemotron GGUF size and checksum, then generate a bounded response with the Arm CPU."
weight: 5
draft: true
layout: learningpathall
---

<!-- VERIFY: LP2 adaptation of tested CPU reference operations. Reproduce the normalized paths and new reading sequence; reuse existing verified assets. -->

Use the CPU build to generate text with [NVIDIA Nemotron 3 Nano 30B-A3B](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16). The approximately 33.6 GB model file makes this a practical example of running a substantial open-weight model through the Arm CPU.

NVIDIA developed the original model. This path uses the Q8_0 GGUF conversion published by [ggml-org](https://huggingface.co/ggml-org/NVIDIA-Nemotron-3-Nano-30B-A3B-GGUF). Review the [NVIDIA Nemotron Open Model License](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-nemotron-open-model-license/) for the model's terms.

<!-- VERIFY: [B1] The reader-saved integrity checker and final bounded generation invocation have passed on target Windows PowerShell 5.1 using the existing model/build. Only the reorganized model-location and fresh-download sequence in steps 1-3 remains to be reproduced; the original download/hash result is retained. Do not redownload working weights merely to repeat the generation check. -->

## 1. Set the model location

Continue in Windows PowerShell. A developer shell is not needed for downloading or running the already-built program.

```powershell
$workRoot = 'C:\Workspace\arm-local-ai'
$fileName = 'NVIDIA-Nemotron-3-Nano-30B-A3B-Q8_0.gguf'
$modelDir = Join-Path $workRoot 'models\nemotron-3-nano-30b-a3b-q8_0'
$modelPath = Join-Path $modelDir $fileName
$revision = 'a0940f07fc24649639c421c637dd3759c6134819'
$url = "https://huggingface.co/ggml-org/NVIDIA-Nemotron-3-Nano-30B-A3B-GGUF/resolve/$revision/$fileName"
$curlPath = Join-Path $env:WINDIR 'System32\curl.exe'
New-Item -ItemType Directory -Path $modelDir -Force | Out-Null
```

The revision fixes which published file you download. This is one GGUF file; no shard merge is needed. Allow space beyond the model file for the operating system and build outputs, and leave memory available for runtime buffers and model state.

The selected model and context settings were tested on RTX Spark. On another Windows on Arm device, choose model and context settings that fit its available resources. If you select another model file, use that file's own published identity and checksum and validate its generation separately; the reference below applies only to this Nemotron GGUF.

## 2. Download the model

```powershell
& $curlPath --fail --location --retry 3 --retry-delay 5 `
    --continue-at - --output $modelPath $url
```

## 3. Check the download operation

Before invoking another native program, inspect curl's exit code:

```powershell
$LASTEXITCODE
```

The completed fresh download returned `0`. If curl returns a nonzero code, do not proceed to inference. The command requests continuation support, but an interrupted-download recovery was not part of the completed test.

## 4. Verify the model file

Create the model reference and checker as two separate files. The reference contains the known published identity; the checker reads that baseline independently from the downloaded model. The reference fixes the model revision, byte length and SHA256. The script checks size first, then hashes the file and compares the result; it never downloads, repairs or runs a model. Hashing a 33.6 GB file can take time.

In a text editor, create `C:\Workspace\arm-local-ai\tools\nemotron-model.json`, paste the complete reference below, and save it. Do not generate this baseline from the file you are checking or allow a workload to overwrite it.

```json
{
  "ModelDeveloper": "NVIDIA",
  "GgufPublisher": "ggml-org",
  "Repository": "ggml-org/NVIDIA-Nemotron-3-Nano-30B-A3B-GGUF",
  "Revision": "a0940f07fc24649639c421c637dd3759c6134819",
  "FileName": "NVIDIA-Nemotron-3-Nano-30B-A3B-Q8_0.gguf",
  "SizeBytes": 33585500064,
  "SHA256": "0d869d64174e82fcd6fc99fcc3c63449bb4064c4896da89ec8f0e3b7f2b58e02"
}
```

Next, create `C:\Workspace\arm-local-ai\tools\Test-ModelFile.ps1` in the editor, paste this complete program, and save it:

```powershell
# Requires Windows PowerShell 5.1 or PowerShell 7.
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$ModelPath,
    [Parameter(Mandatory = $true)]
    [string]$ReferencePath
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

try {
    $reference = Get-Content -LiteralPath $ReferencePath -Raw -Encoding UTF8 |
        ConvertFrom-Json
    if ($reference.SHA256 -notmatch '^[a-fA-F0-9]{64}$' -or
        [long]$reference.SizeBytes -le 0) {
        throw 'The reference must contain a positive SizeBytes and a SHA256 hash.'
    }
    $file = Get-Item -LiteralPath $ModelPath
    if ($file.PSIsContainer -or $file.Length -ne [long]$reference.SizeBytes) {
        throw "Model size mismatch. Expected $($reference.SizeBytes) bytes."
    }
    $actualHash = (Get-FileHash -LiteralPath $ModelPath -Algorithm SHA256).Hash
    if ($actualHash -ne $reference.SHA256) {
        throw 'Model SHA256 mismatch. Do not run this file as the selected model.'
    }
    [pscustomobject]@{
        File = $file.Name
        SizeBytes = $file.Length
        SHA256 = $actualHash
        Verified = $true
    }
    exit 0
}
catch {
    Write-Error -ErrorRecord $_ -ErrorAction Continue
    exit 1
}
```

The reader-saved reference and checker matched the complete examples above. On the tested RTX Spark, the checker completed under native Arm64 Windows PowerShell 5.1 with exit code `0`, confirming that the existing model matched the reference size and SHA256.

Run the saved checker in Windows PowerShell:

```powershell
& 'C:\Workspace\arm-local-ai\tools\Test-ModelFile.ps1' `
    -ModelPath $modelPath `
    -ReferencePath 'C:\Workspace\arm-local-ai\tools\nemotron-model.json'
```

## 5. Inspect the integrity result

```powershell
$LASTEXITCODE
```

Continue only when the script reports `Verified: True` and exit code `0`. Its size and hash fields must match the fixed reference:

| Field | Verified model value |
| --- | --- |
| Size in bytes | `33585500064` |
| SHA256 | `0d869d64174e82fcd6fc99fcc3c63449bb4064c4896da89ec8f0e3b7f2b58e02` |

A missing file, malformed reference, size mismatch or hash mismatch produces an error and a nonzero exit code. Preserve the file for investigation and do not proceed to inference. These checks establish file identity and integrity; generation is a separate operation below.

## 6. Select the executable

```powershell
$cliPath = Join-Path $workRoot 'llama.cpp\build-cpu\bin\llama-cli.exe'
```

## 7. Generate one CPU response

```powershell
& $cliPath `
    -m $modelPath `
    -ngl 0 `
    -t 4 `
    -c 2048 `
    -n 96 `
    --jinja `
    --reasoning off `
    --single-turn `
    --simple-io `
    -p 'Explain what a CPU does in two short sentences.'
```

Let the bounded turn finish naturally. The options have distinct purposes:

| Option | Purpose |
| --- | --- |
| `-m` | Select the verified GGUF |
| `-ngl 0` | Request zero GPU layers; the build also disables CUDA |
| `-t 4` | Select four inference threads |
| `-c 2048` | Set the context size for this functional check |
| `-n 96` | Limit generated output to at most 96 tokens |
| `--jinja --reasoning off` | Apply the chat template with reasoning disabled for this answer |
| `--single-turn --simple-io` | Complete one conversation turn with simple terminal input/output |

## 8. Check the result

First inspect the native exit code:

```powershell
$LASTEXITCODE
```

The tested run returned `0` and produced this answer:

```text
The CPU executes instructions that tell a computer how to perform tasks, acting as the main processor that handles calculations and decisions. It retrieves, decodes, and runs these instructions at high speed, coordinating the operation of all other hardware components.
```

Your wording can differ. A subsequent validation of the final reader command on RTX Spark also produced a nonempty answer and returned `0` under native Arm64 Windows PowerShell 5.1. The functional result is a nonempty answer from the intended model followed by a successful exit.

The CLI identified the Q8_0 model and the expected build. It also printed a warning that no usable GPU was found and that the GPU-layer option would be ignored. That warning was consistent with this CPU build; the model still generated an answer and exited successfully. A zero-layer request alone is not a substitute for the build and binary checks from the previous section.

The display reported **Prompt: 2.9 t/s** and **Generation: 5.2 t/s**. The first number describes prompt processing, not answer generation. These rounded values came from one functional run and are not a controlled benchmark.

## What the CPU result enables

You now have a working model-execution route on the Arm CPU, using a native Windows binary and local model weights. You can change a prompt, inspect the answer and develop an application client without introducing a CUDA dependency into this workflow. The next section exposes the same model through an API, separating application code from the runtime that executes inference.

## What you have learned

You have independently checked a large GGUF file and used the existing CPU runtime to generate a bounded answer. Next, make that CPU inference capability available to a local client.
