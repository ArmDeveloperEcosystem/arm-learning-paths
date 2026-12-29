---
title: Verify native execution and the transfer result
description: Check native Arm64 execution and compare successful and cancelled transfers using fresh JSON reports.
weight: 5
draft: true
layout: learningpathall
---

## Understand why you are verifying the example

The transfer follows a scripted sequence, so a successful run at the default coordinates should be repeatable. The purpose of verification is to check that this supplied application completes its defined workflow on your Windows on Arm environment, and to retain evidence of what happened.

Check two separate outcomes. The architecture fields identify native Arm64 execution. The transfer result checks cargo placement and observations from the physics phase. **A `PASS` result alone does not prove native Arm64 execution**, and an Arm64 process alone does not prove that the transfer completed.

## Distinguish scripted movement from physics

| Phase | Cargo control | What to notice |
|---|---|---|
| Before pickup | Dynamic Rigidbody | Gravity and the floor can affect the cargo |
| Grip and carry | Kinematic Rigidbody; the script updates position | The cargo follows the tool; this is scripted gripping |
| After release | Dynamic Rigidbody | Gravity moves the cargo downward and collisions bring it to rest |

IK positions the visual arm. The report does not establish realistic joint-motor dynamics or friction-based gripping. Instead, it checks the supplied transfer and the physical drop after release.

## Collect a fresh report

On your Windows on Arm device, stop Editor Play Mode and close other copies of the Player to prevent concurrent writes. Launch the Player you built. Before starting a transfer, open PowerShell and record the current UTC time:

```powershell
$RunStartedUtc = [DateTimeOffset]::UtcNow
$RunStartedUtc.ToString('o')
```

Keep that session open. In the Player, select **Run verification** and wait for the final result. Return to PowerShell and display the report:

```powershell
$ReportPath = Join-Path $env:USERPROFILE 'AppData\LocalLow\DefaultCompany\UnitySmokeTest\verification-report.json'
Get-Content -LiteralPath $ReportPath -Raw
```

The path follows this project's identity and Unity's [Application.persistentDataPath](https://docs.unity.com/en-us/engine/6000.7/script-reference/unityengine/application/persistentdatapath). Your user profile path will differ.

The verifier initializes a new record in memory when verification starts. It writes the JSON file when verification ends in success, failure, cancellation, or timeout. It writes to the same path each time, replacing the previous report; it does not append a history or update the file every frame. The `utc` field records the **start** of verification, and `duration` measures its elapsed realtime in seconds.

Compare `utc` with the start time from your PowerShell session. A report left by a previous run is not evidence for this run. Closing the application before verification ends may leave the previous report unchanged. Copy reports you want to retain before running again.

## Interpret a successful result

| Field | Meaning and required value for this example |
|---|---|
| `processArchitecture` | `Arm64`: the running Player process architecture |
| `nativeHostArchitecture` | Native machine `0xAA64`, process machine `0x0000`: the Windows native-host query |
| `result` | `PASS`: placement and all physical checks passed |
| `released` | Cargo release was invoked |
| `fell` | Downward movement exceeded 0.015 world units after release |
| `groundContact` | A collision callback with Floor occurred after release |
| `settled` | Speed remained below 0.08 world units/second for more than 0.3 seconds after recorded contact |
| `reason` | Diagnostic explanation of the outcome |

The four physical flags must all be `true`. Placement also requires horizontal error below 0.4 world units and cargo height strictly between 0.1 and 0.4. These are source-defined functional tolerances, not performance measurements. `unity`, `os`, `cpu`, and `gpu` record the environment; their presence does not by itself establish success or a speedup.

**Known issue in command-line self-tests:** Preview 2 produced transfer `PASS` reports but exited with `0xC0000005` in two tests on the reference device. Windows identified `UnityPlayer.dll` as the faulting module; the cause remains unresolved. A transfer report does not establish a clean process exit.

Windows architecture information is obtained using [IsWow64Process2](https://learn.microsoft.com/en-us/windows/win32/api/wow64apiset/nf-wow64apiset-iswow64process2). Do not infer native execution from the EXE filename or from `osArchitecture` alone.

This selected excerpt is from the author's Unity 6000.7.1f1 LTS native Arm64 self-test on the reference device, not your current run:

```json
{
  "utc": "2026-12-24T15:24:03.5262333Z",
  "unity": "6000.7.1f1",
  "processArchitecture": "Arm64",
  "nativeHostArchitecture": "Windows native machine: 0xAA64, process machine: 0x0000",
  "result": "PASS",
  "released": true,
  "fell": true,
  "groundContact": true,
  "settled": true
}
```

## Compare success with a cancelled transfer

Save your successful report first. Start a new transfer with **Run verification**, then select **Reset** while the arm is still moving, before completion. Read the report again with the same command.

The existing cancellation handler records `result: FAIL` with `reason: Cancelled by reset`. This means you intentionally interrupted the transfer; it is not an indication that Windows on Arm failed. A Reset after a completed transfer does not cancel an active verification and does not produce this failure case.

| Observation | Completed default transfer | Reset before release |
|---|---|---|
| `result` | `PASS` | `FAIL` |
| `reason` | Transfer, gravity, floor contact and settling verified | Cancelled by reset |
| Physical flags | All true | Depend on the interruption stage; an early cancellation has not observed release or falling |
| `utc` | Start time of the successful run | Start time of the cancelled run |

Resetting before release can leave all four physical flags `false`, because the cargo has not yet been released or fallen. Use the flags to identify how far the transfer progressed.

Use the actual flags in your report to explain which observations were completed. A later normal run replaces the cancelled report. A 60-second timeout is another failure path; it ends report collection but can leave interactive movement running.

## What you have learned

You can distinguish native execution from transfer success, explain which phases use physics, and compare fresh success and cancellation reports. Together, the architecture fields and transfer checks provide evidence that this Unity example executes natively and completes its defined simulation workflow on your device.
