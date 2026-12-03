---
title: "Stop the server and review the CPU workflow"
description: "Stop the temporary CPU model server, check endpoint closure, and review the completed workflow."
weight: 8
draft: true
layout: learningpathall
---

The CPU model server stays alive between requests. Stop the temporary workload when you finish so it no longer holds model resources or accepts requests on the tutorial port.

<!-- VERIFY: [C2] The user stopped the original server after checking process identity, and the loopback endpoint check returned false. The following blocks separate identity checking, stopping and endpoint checking, using the retained Terminal A process object. Reproduce this reader sequence before publication. -->

## 1. Stop the request client

If the optional request loop is still running in Terminal B, press **Ctrl+C** there. Wait for its PowerShell prompt to return. Do this before stopping the model server.

## 2. Check the server identity

Return to **Terminal A**, which retained `$serverProcess` from the API section. Inspect the current process:

```powershell
$currentServer = Get-Process -Id $serverProcess.Id -ErrorAction SilentlyContinue
$currentServer | Select-Object Id,ProcessName,Path,StartTime
```

If no process is returned, skip the stop operation and check the endpoint. If a process exists, validate it against the process you started:

```powershell
if ($currentServer.Path -ne $serverPath -or
    $currentServer.StartTime.ToUniversalTime() -ne $serverStartedAtUTC) {
    throw 'The PID does not match the original server. Do not stop this process.'
}
```

Continue only if this check completes without an error. A PID may be reused after a process exits; do not stop a process solely because its number matches an old screenshot.

## 3. Stop the matched server

```powershell
Stop-Process -Id $currentServer.Id
[void]$currentServer.WaitForExit(10000)
```

This explicitly stops the temporary process. It is not a measurement of graceful model-server shutdown behavior.

## 4. Check endpoint closure

```powershell
Test-NetConnection -ComputerName 127.0.0.1 -Port 8090 `
    -InformationLevel Quiet -WarningAction SilentlyContinue
```

The completed cleanup returned `False`, confirming that the test endpoint was closed at the time of the check. If your result is `True`, identify the listener before taking further action; it might belong to another application.

Keep the source, model and working binaries if you plan to continue developing. There is no need to download the weights or rebuild the runtime for each client session. The optional profiling section uses an existing SSH configuration and makes no SSH service changes. This cleanup stops the model server started here; manage any separately prepared SSH service according to the machine's administration policy.

## CPU capabilities demonstrated

The core steps establish model execution and application integration. If you completed the optional Performix section, you also inspected CPU function samples:

- **Model execution:** a native Windows binary loads the selected large GGUF and generates text locally without a CUDA build.
- **Application integration:** a loopback API allows a separate client to use that CPU inference runtime.
- **Developer visibility (optional):** function-level profiling connects requests to computation in the CPU backend.

The core result is a complete CPU inference workflow on this system: loading a large model, answering a local request and closing the temporary endpoint. Optional function sampling adds visibility into the CPU work behind that result.

Reference documentation for the tools used here includes the [llama.cpp project](https://github.com/ggml-org/llama.cpp), the [Nemotron model card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16) and the [Arm Performix installation guide](https://learn.arm.com/install-guides/performix/).

## What you have learned

You have completed the CPU workflow from native build through a large-model answer and local API, then closed the temporary endpoint. If you followed the optional profiling section, you also inspected CPU function samples. The functional result and its limitations can be understood and checked within this Learning Path.
