---
title: "Run Nemotron on the CPU"
description: "Check the Nemotron GGUF size and checksum, then generate a bounded response with the Arm CPU."
weight: 5
draft: true
layout: learningpathall
---

## Run Nemotron on the CPU

Use the CPU build to generate text with [NVIDIA Nemotron 3 Nano 30B-A3B](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16). The approximately 33.6 GB model file makes this a practical example of running a substantial open-weight model through the Arm CPU.

NVIDIA developed the original model. This path uses the Q8_0 GGUF conversion published by [ggml-org](https://huggingface.co/ggml-org/NVIDIA-Nemotron-3-Nano-30B-A3B-GGUF). Review the [NVIDIA Nemotron Open Model License](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-nemotron-open-model-license/) for the model's terms.


## Step 1: Download the model

Continue in Windows PowerShell. A developer shell is not needed for downloading or running the already-built program.

```powershell
$workRoot = 'C:\llama-cpu'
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

```powershell
& $curlPath --fail --location --retry 3 --retry-delay 5 `
    --continue-at - --output $modelPath $url
```

The recorded RTX Spark download displayed this curl progress:

```text
  % Total    % Received % Xferd  Average Speed  Time    Time    Time   Current
                                 Dload  Upload  Total   Spent   Left   Speed
100   1156 100   1156   0      0   4261      0                              0
100 31.27G 100 31.27G   0      0 23.43M      0   22:46   22:46         24.98M
```

Before invoking another native program, inspect curl's exit code:

```powershell
$LASTEXITCODE
```

The original download returned `0`. The directory setup and download sequence shown above has not been reproduced from an empty model directory. If curl returns a nonzero code, do not proceed to inference. Interrupted-download recovery was not part of the completed test.

## Step 2: Verify the model file

Create the model reference and checker as two separate files. The reference contains the known published identity; the checker reads that baseline independently from the downloaded model. The reference fixes the model revision, byte length and SHA256. The script checks size first, then hashes the file and compares the result; it never downloads, repairs or runs a model. Hashing a 33.6 GB file can take time.

In a text editor, create `C:\llama-cpu\tools\nemotron-model.json`, paste the complete reference below, and save it. Do not generate this baseline from the file you are checking or allow a workload to overwrite it.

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

Next, create `C:\llama-cpu\tools\Test-ModelFile.ps1` in the editor, paste this complete program, and save it:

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

Run the saved checker in Windows PowerShell. If PowerShell blocks the `.ps1` file, follow the execution policy step in the previous section:

```powershell
& 'C:\llama-cpu\tools\Test-ModelFile.ps1' `
    -ModelPath $modelPath `
    -ReferencePath 'C:\llama-cpu\tools\nemotron-model.json'
```

The recorded RTX Spark integrity check returned:

```text
File                                       SizeBytes SHA256                                                           Verified
----                                       --------- ------                                                           --------
NVIDIA-Nemotron-3-Nano-30B-A3B-Q8_0.gguf 33585500064 0D869D64174E82FCD6FC99FCC3C63449BB4064C4896DA89EC8F0E3B7F2B58E02     True
```

The saved reference and checker were tested with the existing model on RTX Spark under native Arm64 Windows PowerShell 5.1. The checker reported a matching size and SHA256 and returned `0`.

```powershell
$LASTEXITCODE
```

Continue only when the script reports `Verified: True` and exit code `0`. Its size and hash fields must match the fixed reference:

| Field | Verified model value |
| --- | --- |
| Size in bytes | `33585500064` |
| SHA256 | `0d869d64174e82fcd6fc99fcc3c63449bb4064c4896da89ec8f0e3b7f2b58e02` |

A missing file, malformed reference, size mismatch or hash mismatch produces an error and a nonzero exit code. Preserve the file for investigation and do not proceed to inference. These checks establish file identity and integrity; generation is a separate operation below.

## Step 3: Generate one CPU response

```powershell
$cliPath = Join-Path $workRoot 'src\llama.cpp\build-cpu\bin\llama-cli.exe'
```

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

The recorded RTX Spark run produced this output:

```text
PS C:\> $cliPath = Join-Path $workRoot 'src\llama.cpp\build-cpu\bin\llama-cli.exe'
PS C:\> & $cliPath `
>>     -m $modelPath `
>>     -ngl 0 `
>>     -t 4 `
>>     -c 2048 `
>>     -n 96 `
>>     --jinja `
>>     --reasoning off `
>>     --single-turn `
>>     --simple-io `
>>     -p 'Explain what a CPU does in two short sentences.'
warning: no usable GPU found, --gpu-layers option will be ignored
warning: one possible reason is that llama.cpp was compiled without GPU support
warning: consult docs/build.md for compilation instructions


Loading model...

▄▄ ▄▄
██ ██
██ ██  ▀▀█▄ ███▄███▄  ▀▀█▄    ▄████ ████▄ ████▄
██ ██ ▄█▀██ ██ ██ ██ ▄█▀██    ██    ██ ██ ██ ██
██ ██ ▀█▄██ ██ ██ ██ ▀█▄██ ██ ▀████ ████▀ ████▀
                                    ██    ██
                                    ▀▀    ▀▀

build      : b13111-218c576c8
model      : C:\llama-cpu\models\nemotron-3-nano-30b-a3b-q8_0\NVIDIA-Nemotron-3-Nano-30B-A3B-Q8_0.gguf
ftype      : Q8_0
modalities : text

available commands:
  /exit or Ctrl+C     stop or exit
  /regen              regenerate the last response
  /clear              clear the chat history
  /read <file>        add a text file
  /glob <pattern>     add text files using globbing pattern



> Explain what a CPU does in two short sentences.
A CPU (Central Processing Unit) executes instructions and performs calculations that enable a computer to run programs and process data. It fetches, decodes, and carries out operations using its arithmetic, logic, and control components to manage the system’s overall processing tasks.

[ Prompt: 3.0 t/s | Generation: 6.4 t/s ]
```

The output identifies llama.cpp build `b13111-218c576c8` and the Q8_0 GGUF, and shows a nonempty response. The GPU warning is consistent with the CPU-only build. This functional run displayed **Prompt: 3.0 t/s** and **Generation: 6.4 t/s**; these are single-run values, not a controlled benchmark.

After the command completes, check its exit status before running another native program:

```powershell
$LASTEXITCODE
```

The recorded RTX Spark result was `0`.

This confirms that the bounded CPU generation command completed successfully.

## What the CPU result enables

You now have a working model-execution route on the Arm CPU, using a native Windows binary and local model weights. You can change a prompt, inspect the answer and develop an application client without introducing a CUDA dependency into this workflow. The next section exposes the same model through an API, separating application code from the runtime that executes inference.

## What you have learned

You have independently checked a large GGUF file and used the existing CPU runtime to generate a bounded answer. Next, make that CPU inference capability available to a local client.
