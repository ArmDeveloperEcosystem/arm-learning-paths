---
title: Check live camera inference
description: Use the serial console to check camera capture and NPU inference, then assess what the segmentation results tell you.
weight: 7
layout: learningpathall
---

## Open the application console

The serial console lets you check camera capture and inference without a display. With board power disconnected, select **UART4 on SW4**, then reconnect **PRG USB**. The console uses 115200 baud, 8N1.

List the serial ports:

```bash
python -m serial.tools.list_ports
```

On macOS, the output is similar to:

```output
/dev/cu.usbmodem0012199679411
1 ports found
```

Set the port reported for your board and start capture:

```bash
export ALIF_CONSOLE=/dev/cu.replace-with-your-application-uart
python -u -m serial.tools.miniterm "$ALIF_CONSOLE" 115200 --raw \
  2>&1 | tee "$MOBILE_SAM_OUTPUT/mobilesam-uart.log"
```

Leave capture running. In your programming terminal, reset the board using the live application's prepared reset script:

```bash
"$JLINK_COMMANDER" -AutoConnect 0 -NoGui 1 -ExitOnError 1 \
  -CommandFile "$MRAM_RUN/03-reset-probe-only.jlink"
```

This pulses the reset pin so the board boots the newly signed application. Allow several seconds for camera startup.

## Look for advancing frames

The output is similar to this example with an OV5675 camera:

```output
Camera + NPU mode; on-board dashboard disabled
Camera ready: OV5675 to planar RGB 384x384
Mask proposals: 3 accepted, 3 distinct
Frame 1: 1240 ms, 3 objects
Mask proposals: 3 accepted, 3 distinct
Frame 2: 1240 ms, 3 objects
Mask proposals: 1 accepted, 1 distinct
Frame 3: 1240 ms, 1 objects
```

The reference DevKit prints `MT9M114` as its sensor name. Timing and mask count depend on your configuration and scene. Check that frame numbers keep increasing and the full log contains no camera, CSI, NPU, or execution errors. Watch at least three frames, then leave the application running for a few minutes to check continued progress. Reset and repeat if you want to check startup consistency. Exit capture with **Ctrl+]**.

An advancing frame means the application captured an image, completed inference, selected masks, and reached its reporting step. A model-load message alone doesn't show that the camera loop is working. A blank display is expected because this build leaves the dashboard disabled.

The milliseconds measure `method.execute()`, which runs inference. They exclude camera capture, preprocessing, mask selection, and serial output. Measure the whole loop separately if you need camera-to-result latency.

## Make sense of the mask count

The log calls the selected regions “objects,” but the model doesn't assign category labels. The four fixed prompts can land on the same region or miss an object. Quality, area, and overlap filters can reduce the count, and zero selected masks is a valid result.

When checking masks in an overlay or the optional dashboard, start with an object centered one-quarter across and one-quarter down the camera preview. This places it under one of the prompts. Move it slightly while keeping that point inside the object, and check whether the mask follows its outline. Repeat at the other quarter positions. An object between prompts can be missed even when capture and inference work correctly.

Move objects through the camera's view and check that capture continues. To judge whether the masks follow the intended regions, retain representative images and compare their masks with a reference or labeled examples. Frame numbers and mask counts establish progress; they don't measure segmentation accuracy.

The calibration image used during export is also used for its host comparison. That comparison doesn't test new scenes, and the supplied dog image has the padding limitation described in the export section. Use images representative of your application before drawing accuracy conclusions.

## Go further with numerical checks

If you're changing the model or runtime, capture an input tensor and its NPU outputs at the same completed frame. Compare them with the retained integer TOSA graph using identical preprocessing and prompts. Keep the model, metadata, firmware, and captured input together so the comparison refers to one configuration.

A floating-point quantized-host reference can round differently from an integer TOSA reference. Choose the reference and comparison limits before evaluating a change, and keep each result with the model and input it describes. Successful live inference alone doesn't establish numerical accuracy.

## What you've accomplished

Your board captures camera frames and runs MobileSAM repeatedly, and you know how to interpret its timing and mask counts. Next, use the troubleshooting section for any failures or choose a change to explore.
