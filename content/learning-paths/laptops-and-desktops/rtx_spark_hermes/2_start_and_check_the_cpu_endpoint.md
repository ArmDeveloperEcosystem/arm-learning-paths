---
title: 'Start the Arm CPU inference API'
weight: 3
layout: learningpathall
---

## Serve Nemotron from the Arm CPU

Hermes needs to request model responses repeatedly during a conversation, including after tools return their results. A running API service provides that connection: llama.cpp keeps the model loaded on the Arm CPU while the application sends requests as needed.

You will therefore leave llama-server running in one PowerShell window and use another window to inspect its API. This gives you a clear view of both sides of the interaction. The server window shows model loading and request processing, while the second window checks what a client can discover about the service.

## Choose a context window for the agent

An agent's model input includes more than the sentence you type. Conversation history, instructions, tool descriptions and tool results can also occupy the context window. This is why the small context used for a basic generation check is not automatically suitable for an agent application.

The tested Hermes build requires at least **64,000 tokens** of effective context for this local provider. You will use that value in both the server and Hermes settings. It defines the window available to the application; it does not mean every request contains 64,000 tokens or that every response should be that long. Available memory must accommodate the model and runtime state, so the model download size alone cannot determine whether the configuration will fit.

## Prepare the server terminal

Open a Windows PowerShell window as **Terminal A**. Keep it open for the foreground server. Define the paths even if an earlier preparation window was closed:

```powershell
$workRoot = 'C:\llama-cpu'
$serverPath = Join-Path $workRoot 'src\llama.cpp\build-cpu\bin\llama-server.exe'
$modelPath = Join-Path $workRoot 'models\nemotron-3-nano-30b-a3b-q8_0\NVIDIA-Nemotron-3-Nano-30B-A3B-Q8_0.gguf'
```

Use the real locations of existing verified assets if different. Check availability separately:

```powershell
foreach ($path in @($serverPath, $modelPath)) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        throw "Required file not found: $path"
    }
}
```

Open **Terminal B**, another Windows PowerShell window, for API checks and task preparation. Never paste another command into Terminal A while its server occupies the foreground.

## Step 1: Check the port

In the PowerShell window where you defined `$serverPath` and `$modelPath`, check that the loopback port is free:

The example uses port 8090 as a shared connection point between the two applications. Checking it first avoids accidentally testing a different service that happens to be listening at the address you plan to enter in Hermes.

```powershell
$port = 8090
if (Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue) {
    throw 'Port 8090 is already in use. Identify its owner before continuing.'
}
```

Before the server launch, a Windows listener query returned no entry for port `8090`. The exact conditional block above was also run after the server had stopped: it returned to the prompt without an error, and `$?` returned `True`. The occupied-port branch was not exercised.

## Step 2: Start the server

Run the model server:

```powershell
& $serverPath `
    -m $modelPath `
    -ngl 0 -t 4 -c 64000 --parallel 1 `
    --jinja --reasoning off `
    --host 127.0.0.1 --port $port
```

| Option | Purpose |
| --- | --- |
| `-m` | Select the verified local model file |
| `-ngl 0` | Request no GPU layer offload |
| `-t 4` | Use four inference threads |
| `-c 64000` | Allocate the context window required by this Hermes setup |
| `--parallel 1` | Serve one slot |
| `--jinja --reasoning off` | Use the tested chat-template configuration |
| `--host 127.0.0.1` | Keep the service on this computer's loopback interface |

The launch command combines the model location with the runtime choices that Hermes needs. Four threads are used for this functional example; the setting does not establish an optimal thread count or bind work to a particular core type. A single slot keeps this exercise focused on one application request at a time.

With the CPU-only build listed in the prerequisites, this invocation runs the example without a CUDA inference backend. The no usable GPU warning can appear in this CPU build; inspect readiness rather than treating that warning alone as startup failure. The useful question is whether the CPU-backed service loads the selected model and can serve the application.

Leave the server window open while using Hermes.

## Step 3: Check server startup

Wait for model loading to finish. The Windows run using the reused CPU build returned:

```text
0.39.291.736 I cmn          init: llama threadpool init, n_threads = 4
0.43.972.147 I srv    load_model: initializing, n_slots = 1, n_ctx_slot = 64000, kv_unified = 'false'
0.44.044.083 I srv  server_run_i: model loaded
0.44.045.575 I srv  server_on_li: listening on http://127.0.0.1:8090
```

Read these messages as a progression. The thread and context lines describe the initialized configuration, `model loaded` marks completion of loading, and the listening address tells you where a client can reach the service. Together they give you a reason to move on to an API check.

Model loading and initial prompt processing take time. Avoid starting a second server while the first is still loading. A listening message is a readiness signal, not a completed agent response.

## Step 4: Check API health

In the second PowerShell window, query the health endpoint:

```powershell
$baseUrl = 'http://127.0.0.1:8090'
$health = Invoke-RestMethod -Uri "$baseUrl/health" -TimeoutSec 30 -ErrorAction Stop
$health.status
```

The observed response status was:

```text
ok
```

The health request is deliberately simple. It checks that a client in another process can reach the service and receive a ready status before model selection or agent settings become involved. If the request fails, keep the server window visible and inspect its current output before continuing to Hermes.

## Step 5: Get the model ID and served context

Query model metadata separately:

```powershell
$models = Invoke-RestMethod -Uri "$baseUrl/v1/models" -TimeoutSec 30 -ErrorAction Stop
$models.data | Select-Object id,@{Name='Context';Expression={$_.meta.n_ctx}} | Format-List
```

The Windows run returned:

```text
id      : C:\llama-cpu\models\nemotron-3-nano-30b-a3b-q8_0\NVIDIA-Nemotron-3-Nano-30B-A3B-Q8_0.gguf
Context : 64000
```

Check the result:

```powershell
$data = @($models.data)
if ($health.status -ne 'ok' -or $data.Count -ne 1 -or $data[0].meta.n_ctx -ne 64000) {
    throw 'The endpoint must report one model and a 64000-token context.'
}
$modelId = $data[0].id
Write-Host "Model ID: $modelId"
Write-Host "Context: $($data[0].meta.n_ctx)"
```

The model metadata answers a different question from health: it tells the application which model to request and how much context the running service provides. A healthy endpoint can still be configured differently from what the client expects, so both checks are useful.

Use the returned model ID in Hermes. With this server it can be the full GGUF file path, rather than a short name. Treat it as an identifier supplied by the service and copy it exactly. Do not replace it with a label that the server has not reported.

The tested endpoint returned the intended Nemotron model and a context of **64000**. The model's training context limit is different from the context currently served; this check uses the running server's value.

## What you have learned

You now have more than a model process that appears to be running: a client can reach the service, identify the model and confirm the context it serves. This is the application-facing capability supplied by the Arm CPU. On the next page, you will give those same connection details to Hermes and check the first complete application response.
