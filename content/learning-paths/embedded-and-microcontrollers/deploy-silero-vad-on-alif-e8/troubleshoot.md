---
title: Troubleshoot the Silero VAD application
description: Resolve common environment, build, programming, microphone, and display problems in the E8 speech-detection workflow.
weight: 8
layout: learningpathall
---

## Start with the first failed check

Keep the export log, saved dependency lists, firmware ELF/map, programming manifest, and full UART capture. Match the symptom to the earliest failed step:

| Symptom | What to check |
| --- | --- |
| Import or native-library error during export | Activate this sample's Python 3.12 environment and use the pinned packages. A MobileSAM environment or general source installer can supply different versions. |
| Model or audio helper rejects an input | Use the pinned model and recording, regenerate `validation.wav`, then export the PTE and reference together. |
| Board qualifier or devicetree error | Check both vendor revisions and the full `ALIF_BOARD` value. Extract the complete application archive, including its board files. |
| Missing CPU operator or method-load failure | Rebuild from the exact PTE with the supplied application. CPU state updates and conversions are part of this model. Keep the full allocation or operator error. |
| Linker memory overflow | Inspect `zephyr.map`, the model copy, and allocator pools. Application RAM and the display's SRAM0 region have separate limits. |
| Probe or UART is missing | Use PRG USB with a data cable. With power disconnected, check JLOB enable and the UART4 switch against your board's user guide. |
| Helper rejects the board or device | Match `ALIF_BOARD`, `ALIF_DEVICE`, and the toolkit configuration to the DevKit settings in the setup section. Other parts need a separately checked configuration. |
| Signing or layout check fails | Use the correct board's DEVICE configuration and a signed HP application template. The helper supports one user-managed HP image; don't remove needed companion images merely to bypass the check. |
| Fresh debugger connection reports a DAP error after programming | Disconnect PRG USB for five seconds, reconnect, and repeat the independent readback and verification. Follow [the programming recovery steps](../program-the-board/#program-and-check-both-files). |
| Readback differs or an older application boots | Check the selected probe, build, and signed package. Both readbacks must match before using the probe-only reset script. |
| No `PROB` values, but `LIVE frame=...` advances | Live mode is installed. Build with `validation.conf` and program that image for the 79-value comparison. |
| Display says **PRERECORDED CLIP** and doesn't respond to speech | Install the live image with its own signed package. The recorded-result animation doesn't use the microphone. |
| Display stays blank | Check the DevKit target, display connection, and panel/DSI errors. Keep the supplied display configuration when using this sample. |
| Capture timeout or block/latency error | Keep the complete log and check execution rate and scheduling. Increasing buffers can hide a pipeline that falls behind. |
| Microphone level doesn't respond to sound | Confirm live mode, direct speech toward the on-board microphones, and check the default gain. Keep the supplied channel and PDM setup while investigating the input path. |
| Probability stays flat despite sound | Check the microphone level first, then test ordinary speech and quiet. VAD isn't a generic sound-level trigger; avoid changing the decision threshold to compensate for weak input. |
| Clipped count rises | Reduce excessive acoustic level and check microphone gain. A finite probability doesn't establish clean audio capture. |

## Check package versions

Print the versions from the active environment:

```bash
python - <<'PY'
from importlib.metadata import version
for package in ("torch", "torchao", "executorch", "ethos-u-vela", "west"):
    print(f"{package}=={version(package)}")
PY
```

The output for the checked environment is:

```output
torch==2.14.0
torchao==0.18.0
executorch==1.5.1
ethos-u-vela==5.1.0
west==1.5.0
```

Recreate the environment from the setup section if the pinned packages differ. Compare other resolved versions with your saved `python-requirements.txt`.

## Investigate a probability mismatch

Check that one complete log contains exactly 79 `PROB` entries from the matching clip. Extra entries can indicate multiple boots in one log; missing entries can indicate a truncated capture or runtime failure.

If errors grow across windows, check that the application keeps its audio history and reuses the loaded model method. The exported state buffer contains quantized initial values; clearing it to literal zero bytes changes the starting state. If only the last window differs, check the clip length and final padding. Keep the comparison limits while resolving input or state mismatches.

## Preserve the sample's driver settings

The live sample uses PDM channel 4, the supplied filtering, and 50× microphone gain. In this vendor driver, `PDM_MODE_HIGH_QUALITY_512_CLK_FRQ` selects the 16 kHz clock; setting `pcm_rate` alone doesn't. Compare frame progress with elapsed time if the rate changes.

The firmware places its model in aligned shared SRAM and cleans the CPU cache before NPU access. Its `NPU_QCONFIG=0` and `NPU_REGIONCFG_0=0` settings select the matching memory route. An NPU bus abort such as status `0x804` can indicate a placement/routing mismatch. Keep these settings with the supplied model instead of relaxing probability tolerances.
