---
title: "Serve the model through a local API"
description: "Start the native CPU model server and verify a local application request through its HTTP API."
weight: 6
draft: true
layout: learningpathall
---

## Serve the CPU model through a local API

A command-line response demonstrates that the CPU can execute the model. A local API makes that capability reusable: your application sends a request while the native server manages model execution. You can then develop the client independently from the inference runtime.

Reuse the same Nemotron file and CPU build. The server stays alive between requests, which also provides a stable process for the optional profiling section.

## Step 1: Start the CPU server

Open Windows PowerShell and keep it open until cleanup. Set the same work directory used in the previous sections:

```powershell
$workRoot = 'C:\llama-cpu'
$serverPath = Join-Path $workRoot 'src\llama.cpp\build-cpu\bin\llama-server.exe'
$modelPath = Join-Path $workRoot 'models\nemotron-3-nano-30b-a3b-q8_0\NVIDIA-Nemotron-3-Nano-30B-A3B-Q8_0.gguf'
$port = 8090
$runtimeDir = Join-Path $workRoot 'runtime-logs'
New-Item -ItemType Directory -Path $runtimeDir -Force | Out-Null
```

The runtime logs are ordinary stdout/stderr files used to inspect server startup. Use a new log directory if you want to retain logs from an earlier server session.

Check that the tutorial port is available before starting the server:

```powershell
Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue
```

Continue only if no listener is returned. This path uses port 8090 for the API. If another application already uses it, resolve that conflict before starting; do not stop an unidentified process.

Start the server in Terminal A:

```powershell
$serverArguments = '-m "{0}" -ngl 0 -t 4 -c 4096 --parallel 1 --jinja --reasoning off --host 127.0.0.1 --port {1}' -f $modelPath,$port
$serverProcess = Start-Process -FilePath $serverPath `
    -ArgumentList $serverArguments `
    -WorkingDirectory $workRoot `
    -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput (Join-Path $runtimeDir 'server-stdout.txt') `
    -RedirectStandardError (Join-Path $runtimeDir 'server-stderr.txt')
```

The server requests four inference threads, context 4096 and one parallel slot. It binds to `127.0.0.1`, so the example client connects on the same machine. Keep Terminal A open: `$serverProcess` identifies the server you started and is used during cleanup.

In Terminal A, inspect the process identity:

```powershell
$serverStartedAtUTC = $serverProcess.StartTime.ToUniversalTime()
$serverProcess | Select-Object Id,ProcessName,Path,StartTime
```

The process ID will vary between runs. Record the ID shown by your terminal for the optional Performix step. The profile illustrated later is from an earlier run that used PID `6936`.

Record the current `Id` if you plan to profile the process. Your process ID will differ each time.

Read the startup log separately:

```powershell
Get-Content -LiteralPath (Join-Path $runtimeDir 'server-stderr.txt') -Tail 30
```

The RTX Spark log after model loading was:

```text
warning: no usable GPU found, --gpu-layers option will be ignored
warning: one possible reason is that llama.cpp was compiled without GPU support
warning: consult docs/build.md for compilation instructions
0.00.004.823 I srv  llama_server: initializing ...
0.00.004.835 I cmn  common_param: common_params_print_info: verbosity = 3 (adjust with the `-lv N` CLI arg)
0.00.005.520 W srv  server_setup: security: no API key is set and CORS allows all origins (see https://github.com/ggml-org/llama.cpp/pull/25655)
0.00.017.578 I srv    load_model: loading model 'C:\llama-cpu\models\nemotron-3-nano-30b-a3b-q8_0\NVIDIA-Nemotron-3-Nano-30B-A3B-Q8_0.gguf'
0.39.098.157 I cmn          init: llama threadpool init, n_threads = 4
0.44.198.712 I srv    load_model: initializing, n_slots = 1, n_ctx_slot = 4096, kv_unified = 'false'
0.44.241.977 W srv          init: chat template supports preserving reasoning, it is enabled by default (may use more tokens, disable via --no-reasoning-preserve)
0.44.242.402 I srv  server_run_i: model loaded
0.44.243.200 I srv  server_on_li: listening on http://127.0.0.1:8090
```

The log confirms that the model loaded and the server began listening on loopback port `8090`. Check `/health` in Terminal B before sending a model request.

## Step 2: Check the local API in Terminal B

Open a second Windows PowerShell. Keep Terminal A open.

```powershell
$baseUrl = 'http://127.0.0.1:8090'
```

Then query health:

```powershell
Invoke-RestMethod -Uri "$baseUrl/health" -TimeoutSec 30
```

The recorded RTX Spark response was:

```text
status
------
ok
```

The `ok` status confirms that the loaded server is ready to accept requests.

Next, discover the model ID in Terminal B:

```powershell
$models = Invoke-RestMethod -Uri "$baseUrl/v1/models" -TimeoutSec 30
```

Inspect the returned model entries:

```powershell
$models.data | Select-Object id
```

The recorded RTX Spark response was:

```text
id
--
C:\llama-cpu\models\nemotron-3-nano-30b-a3b-q8_0\NVIDIA-Nemotron-3-Nano-30B-A3B-Q8_0.gguf
```

Select the first model from this single-model server:

```powershell
$modelId = @($models.data)[0].id
```

The tested API used the local GGUF path as its model ID. Use the value your server returns instead of copying another machine's path.

## Step 3: Send one bounded chat request

Prepare the request in Terminal B:

```powershell
$requestBody = @{
    model = $modelId
    messages = @(@{
        role = 'user'
        content = 'Briefly explain what a CPU does.'
    })
    max_tokens = 96
    stream = $false
} | ConvertTo-Json -Depth 5
```

Send the request:

```powershell
$response = Invoke-RestMethod -Uri "$baseUrl/v1/chat/completions" `
    -Method Post -ContentType 'application/json' `
    -Body $requestBody -TimeoutSec 180
```

Inspect the response:

```powershell
[pscustomobject]@{
    Answer = $response.choices[0].message.content
    FinishReason = $response.choices[0].finish_reason
    PromptTokens = $response.usage.prompt_tokens
    CompletionTokens = $response.usage.completion_tokens
    TotalTokens = $response.usage.total_tokens
} | Format-List
```

The recorded RTX Spark response was:

```text
Answer           : A CPU (Central Processing Unit) executes instructions to process data. It fetches commands from
                   memory, decodes them, performs calculations or logical operations (e.g., arithmetic, comparisons),
                   and manages data flow between components, enabling a computer to run programs and make decisions.
                   It’s the “brain” that coordinates all tasks.
FinishReason     : stop
PromptTokens     : 25
CompletionTokens : 66
TotalTokens      : 91
```

The response contains an answer and ended with `stop`. The 66 completion tokens are from this single request; wording and token counts can differ on another run. A successful HTTP response with no answer text is not the same functional result.

This API operation shows that a client can use the Arm CPU as its local inference service. The request did not validate tool calling or an agent framework; those are separate integration tasks.

## What you have learned

You have exposed the CPU model through a loopback API and used a separate client terminal to request an answer. Keep both terminals open for optional profiling, or continue to the cleanup section if you are finished.
