---
title: "Serve the CPU model through a local API"
description: "Start the native CPU model server and verify a local application request through its HTTP API."
weight: 6
draft: true
layout: learningpathall
---

A command-line response demonstrates that the CPU can execute the model. A local API makes that capability reusable: your application sends a request while the native server manages model execution. You can then develop the client independently from the inference runtime.

Reuse the same Nemotron file and CPU build. The server stays alive between requests, which also provides a stable process for the optional profiling section.

<!-- VERIFY: [C1] The persistent server, health/models calls and bounded chat request passed with these model/runtime settings. Reader commands below remove experiment logging and normalize paths. Reproduce this reorganized sequence before publication. -->

## 1. Prepare Terminal A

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

## 2. Check the port before starting

```powershell
Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue
```

Continue only if no listener is returned. This path uses port 8090 for the API. If another application already uses it, resolve that conflict before starting; do not stop an unidentified process.

## 3. Start the CPU server

In Terminal A:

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

## 4. Inspect startup

In Terminal A, inspect the process identity:

```powershell
$serverStartedAtUTC = $serverProcess.StartTime.ToUniversalTime()
$serverProcess | Select-Object Id,ProcessName,Path,StartTime
```

Record the current `Id` if you plan to profile the process. Your process ID will differ each time.

Read the startup log separately:

```powershell
Get-Content -LiteralPath (Join-Path $runtimeDir 'server-stderr.txt') -Tail 30
```

Wait for model loading to complete and the server to report that it is listening. A live process alone does not establish API readiness. If loading fails, inspect the startup message before sending a request.

## 5. Check API health in Terminal B

Open a second Windows PowerShell. Keep Terminal A open.

```powershell
$baseUrl = 'http://127.0.0.1:8090'
```

Then query health:

```powershell
Invoke-RestMethod -Uri "$baseUrl/health" -TimeoutSec 30
```

The tested server returned `status: ok` after loading the model. Continue once your server is ready.

## 6. Discover the model ID

In Terminal B:

```powershell
$models = Invoke-RestMethod -Uri "$baseUrl/v1/models" -TimeoutSec 30
```

Inspect the returned model entries:

```powershell
$models.data | Select-Object id
```

Select the first model from this single-model server:

```powershell
$modelId = @($models.data)[0].id
```

The tested API used the local GGUF path as its model ID. Use the value your server returns instead of copying another machine's path.

## 7. Prepare one bounded chat request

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

## 8. Send the request

```powershell
$response = Invoke-RestMethod -Uri "$baseUrl/v1/chat/completions" `
    -Method Post -ContentType 'application/json' `
    -Body $requestBody -TimeoutSec 180
```

## 9. Inspect the response

```powershell
$response.choices[0].message.content
$response.choices[0].finish_reason
$response.usage
```

The tested Nemotron request returned nonempty answer text, `finish_reason: stop` and 80 completion tokens. Output text and token counts can differ. A successful HTTP response with no answer text is not the same functional result.

This API operation shows that a client can use the Arm CPU as its local inference service. The request did not validate tool calling or an agent framework; those are separate integration tasks.

## What you have learned

You have exposed the CPU model through a loopback API and used a separate client terminal to request an answer. Keep both terminals open for optional profiling, or continue to the cleanup section if you are finished.
