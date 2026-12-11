---
title: "Stop the server and clean up"
description: "Stop the temporary CPU model server, check endpoint closure, and review the completed workflow."
weight: 8
draft: true
layout: learningpathall
---

## Stop the server and review the CPU workflow

The CPU model server stays alive between requests. Stop the temporary workload when you finish so it no longer holds model resources or accepts requests on the tutorial port.

## Step 1: Stop the request client

If the optional request loop is still running in Terminal B, press **Ctrl+C** there. Wait for its PowerShell prompt to return. Do this before stopping the model server.

## Step 2: Check and stop the original server

Return to **Terminal A**, which retained `$serverProcess`, `$serverPath`, and `$serverStartedAtUTC` from the API section. Check whether the process still exists. If it does, verify its path and start time before stopping it:

```powershell
$currentServer = Get-Process -Id $serverProcess.Id -ErrorAction SilentlyContinue

if ($null -ne $currentServer) {
    $currentServer | Select-Object Id,ProcessName,Path,StartTime

    if ($currentServer.Path -ne $serverPath -or
        $currentServer.StartTime.ToUniversalTime() -ne $serverStartedAtUTC) {
        throw 'The PID does not match the original server. Do not stop this process.'
    }

    Stop-Process -Id $currentServer.Id
    [void]$currentServer.WaitForExit(10000)
}
```

The tested Windows run selected the original server before stopping it:

```text
  Id ProcessName  Path                                                      StartTime
  -- -----------  ----                                                      ---------
18876 llama-server C:\llama-cpu\src\llama.cpp\build-cpu\bin\llama-server.exe 12/9/2026 3:51:17 PM
```

If the original process has already exited, the conditional performs no stop operation; continue to the endpoint check. If the PID now identifies a different process, the identity check throws instead of stopping it. A PID may be reused after a process exits, so do not rely on the number alone. `Stop-Process` stops the matched temporary process; this is not a measurement of graceful model-server shutdown behavior. In a second Windows run after shutdown, the same conditional returned without output or an error, and the process lookup confirmed that the PID no longer identified a running process.

## Step 3: Check endpoint closure

```powershell
Test-NetConnection -ComputerName 127.0.0.1 -Port 8090 `
    -InformationLevel Quiet -WarningAction SilentlyContinue
```

The completed Windows cleanup returned:

```text
False
```

This confirms that the test endpoint was closed at the time of the check. If your result is `True`, identify the listener before taking further action; it might belong to another application.

Keep the source, model and working binaries if you plan to continue developing. There is no need to download the weights or rebuild the runtime for each client session.

## CPU capabilities demonstrated

The core steps establish model execution and application integration. If you completed the optional Performix section, you also inspected CPU function samples:

- **Model execution:** a native Windows binary loads the selected large GGUF and generates text locally without a CUDA build.
- **Application integration:** a loopback API allows a separate client to use that CPU inference runtime.
- **Developer visibility (optional):** function-level profiling connects requests to computation in the CPU backend.

The core result is a complete CPU inference workflow on this system: loading a large model, answering a local request and closing the temporary endpoint. Optional function sampling adds visibility into the CPU work behind that result.

Reference documentation for the tools used here includes the [llama.cpp project](https://github.com/ggml-org/llama.cpp), the [Nemotron model card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16) and the [Arm Performix installation guide](https://learn.arm.com/install-guides/performix/).

## What you have learned

You have completed the CPU workflow from native build through a large-model answer and local API, then closed the temporary endpoint. If you followed the optional profiling section, you also inspected CPU function samples. The functional result and its limitations can be understood and checked within this Learning Path.
