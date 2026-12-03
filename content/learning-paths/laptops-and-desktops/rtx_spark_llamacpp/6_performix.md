---
title: "Optional: inspect CPU hotspots with Arm Performix"
description: "Optionally attach Arm Performix to a CPU inference server and interpret recorded function hotspots."
weight: 7
draft: true
layout: learningpathall
---

The CPU is doing the model's native computation, not just accepting API requests. Use [Arm Performix](https://learn.arm.com/install-guides/performix/) to inspect which functions receive samples while the model serves requests. This connects a working local application to the CPU kernels underneath it.

This section uses **Code Hotspots**. Arm's installation guide lists this recipe as the supported profiling option for Windows Arm64 targets. The tested Windows target did not support the System Utilization recipe. Function sample shares below are not whole-system CPU utilization or an instruction mix.

This capture was completed on RTX Spark. When adapting the workflow to another Windows on Arm device, check the profiling tool, driver, hardware-counter and recipe support on that device before collecting samples. Windows Arm64 software support alone does not establish that every profiling capability is available on every device.

Keep the CPU server from the previous section running. Complete the one-request API test before starting repeated requests.

<!-- VERIFY: [D1] The API workload and Code Hotspots Attach capture passed with the recorded settings. The GUI sequence, generalized target setup and separated request blocks below still require a reader reproduction pass. The supplied result screenshots have been reviewed; the recorded success and High settings are also supported by the saved run metadata, although they are not visible in the Run Details crop. -->

## 1. Check the prerequisites and connect your target

This optional section starts with **Performix already installed** and **an existing, working loopback SSH connection to the same Windows system**. Prepare these before starting the profiling workflow. The tested GUI was 2026.4.2, with engine 1.26.0.

Before continuing, confirm that:

- Performix opens on the Windows host and can use the Windows Arm64 Code Hotspots recipe with the required profiling permissions.
- Windows OpenSSH Server is already configured and running, with the tutorial target listening on `127.0.0.1:22`.
- You can sign in to `127.0.0.1` with your own Windows account using a known working authentication method, and you have checked the local server's host-key fingerprint.
- The CPU model server from the API section is running, and its single-request API test has returned a nonempty answer.

If either application or SSH is not ready, complete the [Performix installation guide](https://learn.arm.com/install-guides/performix/) and Microsoft's [OpenSSH preparation instructions](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh_install_firstuse) before entering this optional workflow. Use the [Windows OpenSSH configuration reference](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh-server-configuration) for configuration changes. This section assumes those prerequisites are available; it does not install components or change an existing SSH configuration.

Run the PowerShell commands below locally on Windows, in the terminals identified in the API section. Performix manages its own SSH transport to that same host. SSH is needed for this profiling route, not for the CPU CLI or local model API.

In Performix, select **Targets → Add Target**, choose **SSH**, and enter:

| Field | Value |
| --- | --- |
| Host | `127.0.0.1` |
| Name | A descriptive name of your choice |
| Port | `22`, matching your local SSH listener |
| User | Your Windows SSH account |
| Authentication | The method verified for your account; username/password was used in this test |

Connect the target and wait for **Target ready**. This shows target connectivity; it does not yet show that a recipe has collected samples.

If the target cannot connect, resolve its SSH prerequisite before collecting a profile. You can finish the CPU inference and API workflow without completing this optional section; stop the model server using the cleanup section when finished.

## 2. Identify your live server process

In **Terminal A**, which still holds `$serverProcess` from server startup:

```powershell
Get-Process -Id $serverProcess.Id | Select-Object Id,ProcessName,Path,StartTime
```

Use this current server ID in the recipe. Do not copy a PID from a screenshot or an earlier terminal session. A persistent server avoids the manual-attachment problem of a short CLI run ending before profiling begins.

## 3. Configure Code Hotspots

In Performix, open **Recipes → Code Hotspots** and select your ready target. Choose the workload option that attaches to an existing process and enter the current server PID.

Use the settings below, then leave the recipe ready without starting collection yet:

| Setting | Value used in the completed capture |
| --- | --- |
| Workload | Attach to the existing CPU model server |
| Sampling frequency | High |
| Configured time limit | 30 seconds |
| Managed code stacks | Disabled for this native workload |


## 4. Prepare the request workload

Create `C:\llama-cpu\tools\Invoke-ProfileLoad.ps1` in a text editor. It builds the CPU-explanation prompt, sends serial requests with up to 256 completion tokens, and prints one progress line after each HTTP request completes. It does not start a server, check model answers or launch Performix. Keep the successful single-request API test as the separate functional check.

Paste the following complete program into that file and save it:

```powershell
# Requires Windows PowerShell 5.1 or PowerShell 7.
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [uri]$BaseUrl,
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$ModelId,
    [ValidateRange(1, 600)]
    [int]$WindowSeconds = 600,
    [ValidateRange(1, 100)]
    [int]$MaximumRequests = 100,
    [ValidateRange(1, 256)]
    [int]$MaxTokens = 256,
    [ValidateRange(1, 180)]
    [int]$TimeoutSeconds = 180
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

try {
    if (-not $BaseUrl.IsAbsoluteUri -or $BaseUrl.Scheme -ne 'http' -or
        -not $BaseUrl.IsLoopback -or $BaseUrl.AbsolutePath -ne '/' -or
        $BaseUrl.Query -or $BaseUrl.Fragment -or $BaseUrl.UserInfo) {
        throw 'BaseUrl must be a loopback HTTP origin, such as http://127.0.0.1:8090.'
    }
    $endpoint = $BaseUrl.AbsoluteUri.TrimEnd('/') + '/v1/chat/completions'
    $body = @{
        model = $ModelId
        messages = @(@{
            role = 'user'
            content = 'Write a detailed explanation of the CPU fetch-decode-execute cycle, arithmetic, memory access, and operating system scheduling.'
        })
        max_tokens = $MaxTokens
        stream = $false
    } | ConvertTo-Json -Depth 5
    $deadline = [datetime]::UtcNow.AddSeconds($WindowSeconds)
    $completed = 0
    while ([datetime]::UtcNow -lt $deadline -and $completed -lt $MaximumRequests) {
        Invoke-RestMethod -Uri $endpoint -Method Post `
            -ContentType 'application/json' -Body $body `
            -TimeoutSec $TimeoutSeconds -ErrorAction Stop | Out-Null
        $completed++
        Write-Host "Completed request $completed"
    }
    Write-Host "Request workload finished; completed requests: $completed"
    exit 0
}
catch {
    Write-Error -ErrorRecord $_ -ErrorAction Continue
    exit 1
}
```

In **Terminal B**, discover the model ID from the server and inspect it:

```powershell
$models = Invoke-RestMethod -Uri 'http://127.0.0.1:8090/v1/models' -TimeoutSec 30
$models.data | Select-Object id
```

Select the first entry from this single-model server for the explicit script parameter:

```powershell
$modelId = @($models.data)[0].id
```

The script receives its endpoint and model ID as arguments; it does not rely on another script leaving local variables in your terminal. Its loopback HTTP check rejects a nonlocal endpoint. Request failures stop the script with a nonzero exit code.

## 5. Run the request workload

<!-- VERIFY: [D2] The new parameterized helper has offline request-mock checks only. The original repeated API workload passed; validate the reader-saved script on the target before publication. -->

In Terminal B:

```powershell
& 'C:\llama-cpu\tools\Invoke-ProfileLoad.ps1' `
    -BaseUrl 'http://127.0.0.1:8090' `
    -ModelId $modelId `
    -WindowSeconds 600 -MaximumRequests 100 `
    -MaxTokens 256 -TimeoutSeconds 180
```

The script starts at most 100 serial requests and starts no new request after its 600-second window. An in-flight request may continue until its response or 180-second timeout, so the window is not a strict total-duration bound. The deadline starts inside the script, not during earlier GUI preparation.

This invocation occupies Terminal B. Once progress reports completed requests, switch to Performix and start collection as described next. A progress line counts completed HTTP requests; it does not verify answer text or a sample total. The server remains alive independently of this client script.

## 6. Collect the CPU profile

Switch to Performix while Terminal B is sending requests. Start the configured Code Hotspots recipe. Let it complete collection and analysis and open its result page. Confirm the finished run reports success.

Only after Performix has finished collection, return to Terminal B and press **Ctrl+C** if the request script is still running. This stops the client workload; the model server remains available until you explicitly stop it in the cleanup section.

If the helper finishes by itself, check its exit code separately:

```powershell
$LASTEXITCODE
```

A natural completion returns `0`; a request error returns a nonzero code. After **Ctrl+C**, do not treat a previous exit-code value as proof that the script completed normally. Inspect the finished Performix result separately from the client workload.

### Inspect Run Details

Open **Run Details** in the completed result. Read **Profiling time limit** and **Total run duration** as separate fields: the former is the configured limit, while the latter includes the full run. The screenshot below shows a 30-second limit and 44-second total duration for the recorded process.

![Performix Run Details showing Code Hotspots, engine 1.26.0, a 30-second profiling limit and a 44-second total run duration.#center](images/nemotron-performix-run.png)

*Run Details distinguishes the configured profiling limit from total run duration. This crop does not show the success status or High sampling setting; neither should be inferred from the duration fields.*

## 7. Inspect the function table

Open **Functions** in the completed Performix result. Sort **Periodic Samples (self)** in descending order and read **Periodic Samples (self) - percentage** for the corresponding shares. Confirm any active filters before interpreting the table.

The completed capture exported 18,511 self samples. The main named functions were:

| Function | Self samples | Share of exported self samples |
| --- | ---: | ---: |
| `ggml_gemv_q8_0_4x8_q8_0` | 13,782 | 74.45% |
| `ggml_graph_compute_thread` | 2,276 | 12.30% |
| `ggml_graph_compute_secondary_thread` | 799 | 4.32% |
| `ggml_compute_forward_ssm_scan` | 544 | 2.94% |

![Performix Functions table showing ggml_gemv_q8_0_4x8_q8_0 with 13,782 periodic self samples and a 74.45% self-sample share.#center](images/nemotron-performix-hotspots.png)

*The Q8 GEMV function received 13,782 of 18,511 exported self samples in this capture. The percentage describes recorded samples, not total system CPU utilization.*

The CPU backend module, `ggml-cpu.dll`, accounted for 18,465 samples, or 99.75% of the exported self-sample total. This is direct function-level observation of native CPU work while the model served requests. Together with the CPU build configuration and successful answers, it makes the CPU execution route visible beyond an API response alone.

Your sample counts will differ. A hotspot identifies a useful place to investigate; it does not establish a bottleneck's cause or prove that changing that function will improve the application.

## 8. Follow the call paths

Open the same capture's flame graph and locate `ggml_gemv_q8_0_4x8_q8_0`. Expand the relevant branch until its labels are readable. Read the selected metric and legend before interpreting width or color.

![Performix Flame Graph in Hottest function color mode showing Q8 GEMV frames above ggml compute thread call paths.#center](images/nemotron-performix-flame-graph.png)

*Follow recorded call paths to connect the model request to computation in the CPU backend. Function names alone do not identify executed instruction extensions.*

Some long labels are truncated in this view; use **Functions** for full function names and exact self-sample counts. The selected color mode is **Hottest function**, and the legend is collapsed in this screenshot. The **No label found** root label remains visible, so the image should not be read as complete symbol resolution.

## Understand the capture's limits

The configured limit was 30 seconds; the complete run lasted 44 seconds, and the collection helper's start/stop messages spanned approximately 37 seconds. These are different intervals. None should be substituted for an independently measured exact active-sampling duration.

The capture also contained a fallback-stop warning and 126 invalid-address warnings. Function data was available, but complete address resolution and GUI source mapping were not established. Source paths referred to the earlier checkout location; moving a source folder does not by itself justify recompilation.

The API workload returned 18 complete nonempty responses, each limited to 256 completion tokens. The next request was canceled when the client was stopped. Repeated requests reused prompt cache, and this context/output configuration differs from the short CLI test. Do not use their displayed rates to calculate a speedup.

## What you have learned

You have used an application workload to observe where native CPU work was sampled. The CPU provides both the local model execution route and functions you can inspect with development tools. Continue to cleanup before closing your terminals.
