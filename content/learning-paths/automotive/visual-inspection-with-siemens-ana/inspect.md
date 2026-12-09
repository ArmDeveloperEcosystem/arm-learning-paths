---
title: Run a gear inspection and check the result
description: Run the inspection services on Arm Zena CSS, compare a prediction with the batch manifest, and read results through the API.
weight: 5
layout: learningpathall
---

## Start the inspection services

In the Zena dashboard terminal, start the services from the demo directory:

```bash
cd /root/code-examples/learning-paths/automotive/visual-inspection-with-siemens-ana
./scripts/manage-services.sh start
./scripts/manage-services.sh status
```

Look for a `RUNNING` status beside each service. If startup fails, check the corresponding log under `scripts/logs/`.

In the same terminal, you can also check the inspection session through its HTTP API:

```bash
wget -qO- http://127.0.0.1:8091/api/status
```

The output of a fresh session is similar to:

```output
{"status":"READY","captured":0,"pending":0}
```

## Inspect a gear

To inspect a gear, complete the following steps:

1. On your host workstation, open the [inspection dashboard](http://127.0.0.1:8090).
2. Confirm that gears move across the preview, then select **Start inspection**. The application calibrates against the exposed belt before capturing gears.
3. Run the status command again to see the session enter `RUNNING`. The `captured` count shows how many gear images have been saved. The `pending` count shows how many are waiting for a result.
4. Wait for a completed entry in the inspection log. Select **View image** and compare the engraved serial, batch number, and tooth condition with the simulator **Ground-truth batch manifest**. The worker maps an intact gear to **Pass** and a broken tooth to **Discard**. A prediction can differ from the manifest.

![Inspection dashboard with a camera preview and a log entry showing Intact and Pass for gear SG-1JRIA from batch 26017#center](dashboard.png "Gear inspection on the Zena virtual system-on-chip (vSoC)")

The example log entry shows an incorrect pass. The simulator shows broken teeth on gear `SG-1JRIA` from batch `26017`.

## Read completed inspections through the results API

You can also read the predictions from the Zena dashboard terminal:

```bash
wget -qO- http://127.0.0.1:8090/api/results | python3 -m json.tool
```

The results endpoint on port `8090` returns a JSON array with one entry per completed inspection. Alternatively, the endpoint can return an empty array while the first result is pending.

The following example response represents one completed inspection:

```output
[
  {
    "id": "1795784452299148",
    "serial": "SG-1JRHZ",
    "batch": "26017",
    "condition": "intact",
    "disposition": "pass",
    "duplicate": false,
    "conflict": false,
    "error": null,
    "seconds": 8.92
  }
]
```

In this inspection, the model classified the teeth as `intact`, which the worker mapped to `pass`. Compare the prediction for your serial number with the manifest.

## Finish the session

Select **Stop** to stop capture and inference.

To keep the results, select **Reset** while stopped to archive them under `/tmp/gear-inspection/history/`. Close the inspection dashboard tab.

In the Zena dashboard terminal, shut down the services and check their status:

```bash
./scripts/manage-services.sh stop
./scripts/manage-services.sh status
```

Press **Ctrl+C** in both host workstation terminals to stop SSH port forwarding and close the Innexis tunnel.

## What you've accomplished

You've generated a conveyor video, run a vision-language model on the Zena vSoC, and checked its gear inspections against the batch manifest.

You can adapt the Learning Path to your own use case under the [BSD-3-Clause-Clear license](https://gitlab.arm.com/learning-code-examples/code-examples/-/blob/main/learning-paths/automotive/visual-inspection-with-siemens-ana/LICENSE.txt) by making the following changes:

- Change the conveyor speed, export a new MP4, and check which gears the application captures.
- Try another vision-language model from the [Arm AI Portal](https://developer.arm.com/ai/models/). Choose a model that's compatible with llama.cpp, and update the model and projector paths in `scripts/manage-services.sh`.
- Update the inspection prompt in `dashboard/qwen_worker.py` to describe the defect that you want to detect. If you introduce a new condition, update the accepted worker labels and the dashboard labels to match.
- Try a live video feed in Innexis by selecting **Camera** under **Audio/Video Inputs**. For a different part or background, adapt the detection and cropping logic in `inspection/gear_capture.cpp`.
