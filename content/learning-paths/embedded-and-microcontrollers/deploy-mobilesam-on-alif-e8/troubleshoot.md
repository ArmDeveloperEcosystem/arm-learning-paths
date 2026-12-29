---
title: Troubleshoot and extend the application
description: Resolve common setup, programming, and camera problems, then choose a focused MobileSAM experiment.
weight: 8
layout: learningpathall
---

## Start with the last working step

Check where progress stops: export, build, programming, model loading, camera startup, or repeated inference. Keep the full error message and the files from that build while you investigate.

## Resolve setup and export problems

| Symptom | What to check |
| --- | --- |
| ExecuTorch installation asks for a Metal compiler | Use the setup section's `EXECUTORCH_BUILD_MLX=OFF` option to skip the unrelated GPU backend |
| A source patch doesn't apply | Check the repository revision and whether the patch is already applied |
| Export stops at the quality gate | Inspect masks and overlays, then choose a representative calibration image; keep the existing thresholds |
| A high agreement score accompanies poor masks | Check whether the selected prompts cover real image content or padding; agreement doesn't measure scene accuracy |
| CMake rejects CPU operators | Re-export with the supplied exporter and `--quantized-io`, then inspect delegation |
| CMake or the linker reports insufficient memory | Check the model's scratch requirement and the complete linker report before enlarging allocator pools |

## Resolve programming problems

| Symptom | What to check |
| --- | --- |
| Neither J-Link nor the serial port appears | Use a USB data cable on **PRG USB**, check the board's J-Link enable switch, and try a direct host connection |
| The toolkit can't open its serial port | Close terminal applications holding the port; select **SEUART** with power disconnected |
| MRAM programming succeeds but the previous application starts | Verify both payloads in a fresh J-Link process, then use the prepared reset-pin script |
| Model erase is silent for several minutes | Allow it to finish; the writer prints transfer progress after erasing the model region |
| Model programming times out or flash reads fail | Match the writer's flash driver to the board; AppKit Macronix flash and DevKit ISSI flash need different configurations |
| A model read faults despite successful programming | Check memory-mapped flash initialization, the compiled model address and size, and the matching firmware metadata |

The UART selector doesn't control J-Link SWD. Use **UART4** for application logs and **SEUART** for toolkit ISP programming. Disconnect board power before changing the selector.

## Resolve camera and inference problems

| Symptom | What to check |
| --- | --- |
| Sensor initialization fails | Match the sensor, I2C address, power/reset pins, and overlay to the physical camera |
| The sensor is detected but no frames arrive | Check the full startup sequence and camera routing; identification alone doesn't establish capture |
| The first frame takes several seconds | Allow the sample's camera stabilization delay to complete |
| AppKit/OV5675 reports `Empty IN-FIFO` while frames advance | Use INFO-level video logging with errors enabled; immediate DEBUG logging triggered a capture-shutdown timing issue during porting |
| The display stays blank | This build disables the dashboard; look for advancing frames in the console |
| DSI errors appear | Check that dashboard and display options are disabled in the installed build |
| Firmware rejects tensor dimensions or types | Repeat the model-interface check, rebuild with its matching JSON, and program the matching model |
| Fewer masks appear than expected | Check prompt positions, filtering, and duplicate regions before changing model precision |

The optional dashboard has unresolved DSI link errors. Investigate it in a separate build rather than suppressing peripheral errors. Similarly, an AppKit logging change removes the observed FIFO errors in bounded tests; it isn't proof that the camera driver is free of timing issues under other loads.

## Choose your next experiment

After capture and inference work, change one part of the application and compare the result:

- Move the prompt grid and compare coverage on representative scenes
- Change the input resolution and repeat the quality and memory checks
- Measure capture, preprocessing, inference, and mask selection separately
- Adapt the camera and flash configuration for another E8 board

Keep the model and its metadata together, rebuild after model changes, and retain the logs that explain the result.

## What you've accomplished

You can trace common failures to the relevant setup or runtime stage and plan a focused change. You now have the pieces to develop an embedded segmentation application around your own camera scenes.
