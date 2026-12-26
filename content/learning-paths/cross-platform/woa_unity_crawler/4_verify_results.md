---
title: Verify Arm64 execution, CPU inference, and walking
description: Run the supplied PowerShell verifier and use a fresh JSON report to distinguish stable walking from reaching a target.
weight: 5
draft: true
layout: learningpathall
---

## Collect evidence for one run

The five-target course asks whether the Crawler can reach each cube. The walking check asks whether a native Arm64 Player can use CPU inference to keep the Crawler moving and upright. It starts a **separate, single-target episode** and measures up to 20 simulated seconds. It can finish early on contact or failure.

Open [PowerShell](https://learn.microsoft.com/en-us/powershell/) in the project root on the Windows on Arm device. Confirm that you can see both `Scripts` and `Build-Crawler-ARM64`. The script uses the Player you just built.

**Verification pending for the Player built from `976467e`.** The command below was tested with an earlier Unity 6.7 build.

```powershell
.\Scripts\Verify-Crawler.ps1 -Mode walking -Capture
```

Look for the line beginning with `Evidence` and wait for the command to finish. The [verification script](https://github.com/odincodeshen/unity_woa_crawler_inference/blob/976467ec74489915aa17b7bb616d82140b3a1aab/Scripts/Verify-Crawler.ps1) starts a background Player, so you can follow the run in PowerShell. It checks the Arm64 executable header before launch and checks the exit code, run identifier, report time, and completion marker afterward.

Open the exact directory printed by the script. By default it creates a new subdirectory under `TestResults\Crawler` for each invocation. Open `crawler-report.json` in a text editor. Keep `player.log` and `trace.csv` for diagnosis. The optional `-Capture` switch also saves a scene image as `scene.png`.

## Check the report

Use the report from the directory just printed. Its `runId` should match the directory name. The following fields come from [one recorded Unity 6.7 run](https://github.com/odincodeshen/unity_woa_crawler_inference/blob/976467ec74489915aa17b7bb616d82140b3a1aab/docs/evidence/lts-6.7.json) on December 24, 2026, using an RTX Spark N1X device running Windows on Arm. The reference Player was built before the documentation and scene attribution update in `976467e`. Your identifier and outcome can differ.

```json
{
  "runId": "f331ca8c80c84ef1b6f62eaa2a1ca0b1",
  "unity": "6000.7.1f1",
  "processArchitecture": "Arm64",
  "actualBackend": "CPU",
  "result": "PASS",
  "inferenceObserved": true,
  "agents": 1,
  "walkingAgents": 1,
  "unexpectedResets": 0,
  "failuresDuringCheck": 0,
  "episodeOutcome": "SUCCESS"
}
```

Read the report in this order.

| Question | Evidence to look for |
|---|---|
| Did the Player run natively? | `processArchitecture` is `Arm64`. The file name alone cannot tell you this. |
| Did the policy produce actions on the CPU? | `actualBackend` is `CPU`, `inferenceObserved` is `true`, and `metrics[0].actionChanges` records changing commands. |
| Did the Crawler walk? | `result` is `PASS`, `agents` and `walkingAgents` are both 1, and `unexpectedResets` and `failuresDuringCheck` are both 0. |
| Did it reach this goal? | Read `episodeOutcome` for the result of this particular attempt. |

## Understand what counts as walking

A robot can move its legs while remaining in one spot. The [walking verifier](https://github.com/odincodeshen/unity_woa_crawler_inference/blob/976467ec74489915aa17b7bb616d82140b3a1aab/Assets/CrawlerDemo/CrawlerVerification.cs) requires both a horizontal path and a maximum displacement of at least three Unity units. It also requires an upright posture in at least 70% of samples, foot contact in at least 20%, at least 20 changes in the action values, and no episode reset during measurement.

## Distinguish walking from reaching the goal

Use **Walking check** to answer “Did the Crawler walk under CPU control?” Use **Episode** to answer “Did it touch the cube?” Here are three results you can encounter.

| Walking check | Episode outcome | Interpretation |
|---|---|---|
| `PASS` | `SUCCESS` | The Crawler met the walking criteria and touched the target, as in the recorded run. |
| `PASS` | `MEASURED` | The Crawler met the walking criteria when the measurement ended without a target contact. |
| `FAIL` | `FAILED` | Check `reason` and `episodeReason` for the failing condition, such as upper-leg contact with the floor. |

If the script stops before producing a report, keep the PowerShell error and any log it created. A previous report cannot establish the result of the current run.

See the [validation guide](https://github.com/odincodeshen/unity_woa_crawler_inference/blob/976467ec74489915aa17b7bb616d82140b3a1aab/docs/VALIDATION.md) for the separate five-target test and other reference runs.

## What you've accomplished

You can now use a fresh report to check native Arm64 execution, CPU inference, and simulated walking separately from reaching a target. The report describes one run on your device. To explore how the route affects motion, repeat the five-target course at a different distance and compare the blue trail at the first turn.
