---
title: Export and inspect the live MobileSAM model
description: Export a four-prompt MobileSAM model for the NPU and check its masks and camera input configuration.
weight: 4
layout: learningpathall
---

## Prepare MobileSAM

Keep the Python environment from the previous section active. From your patched ExecuTorch checkout, prepare the MobileSAM source:

```bash
cd "$EXECUTORCH_ROOT"
python examples/arm/mobilesam_prompt_segmentation_example_ethos_u/model_export/prepare_mobilesam.py \
  --source-dir "$MOBILE_SAM_SOURCE"
```

The script downloads the model source and applies the image-size changes needed by the camera sample. It ends with a message similar to:

```output
Prepared patched MobileSAM source at /your/workspace/model-and-builds/mobile-sam/source
```

The exporter downloads and verifies the model checkpoint when you run the export.

## Choose a calibration image

Quantization needs an example image to estimate the ranges of values in the model. Use an RGB image representative of your camera scenes when possible. You can start with the public [Segment Anything example image](https://github.com/facebookresearch/segment-anything/tree/dca509fe793f601edb92606367a655c15ac00fdf/notebooks/images):

```bash
export MOBILE_SAM_CALIBRATION_IMAGE="$MOBILE_SAM_OUTPUT/sam-example-dog.jpg"
curl --fail --location \
  https://raw.githubusercontent.com/facebookresearch/segment-anything/dca509fe793f601edb92606367a655c15ac00fdf/notebooks/images/dog.jpg \
  --output "$MOBILE_SAM_CALIBRATION_IMAGE"
```

To use your own image, set `MOBILE_SAM_CALIBRATION_IMAGE` to its path instead. The exporter uses the image for both calibration and a host comparison of floating-point and quantized masks.

{{% notice Note %}}
The public dog image is a starting point for the export workflow. After resizing, its lower portion is padding, and the two lower prompts select masks entirely in that padding. Its high agreement score therefore doesn't demonstrate useful segmentation of the photograph. Inspect the overlays and use representative images to assess your application.
{{% /notice %}}

## Export the model

Export a model that accepts a 384 × 384 image and proposes masks around four independent points:

```bash
python examples/arm/mobilesam_prompt_segmentation_example_ethos_u/model_export/export_mobilesam.py \
  --output-path "$MOBILE_SAM_OUTPUT/mobilesam_live_384_grid4_multimask.pte" \
  --mobile-sam-source "$MOBILE_SAM_SOURCE" \
  --image "$MOBILE_SAM_CALIBRATION_IMAGE" \
  --input-size 384 \
  --point 96 96 \
  --point 288 96 \
  --point 96 288 \
  --point 288 288 \
  --multimask-output \
  --quantized-io
```

Each point requests three candidate masks. The points are independent, so they don't jointly describe one object. `--quantized-io` gives the firmware integer inputs and outputs, while the exporter prepares the model for the NPU. The camera application handles pixel preparation and mask selection.

The points become part of the exported model. Moving them or changing the resolution means exporting again and rebuilding the firmware.

## Inspect the masks and generated files

The export creates the model, matching JSON metadata, mask-comparison metrics, and a delegation summary. List them and inspect the two summaries:

```bash
ls -lh "$MOBILE_SAM_OUTPUT"/mobilesam_live_384_grid4_multimask*
cat "$MOBILE_SAM_OUTPUT/mobilesam_live_384_grid4_multimask_metrics.json"
cat "$MOBILE_SAM_OUTPUT/mobilesam_live_384_grid4_multimask_delegation.txt"
```

For the public image, the metrics include values similar to:

```output
"quality_gate_points": [
  2,
  3
],
...
"selected_fp32_quantized_iou": 0.9756321024560046,
"selected_fp32_quantized_pixel_agreement": 0.9919162326388888
```

The gate accepts selected-mask intersection over union (IoU) of at least 0.90 **or** pixel agreement of at least 0.96. It selects prompts with predicted quantized quality of at least 0.90, falling back to all prompts if none qualifies. These are agreement checks between two versions of the model, not accuracy against labeled objects.

Open the mask and overlay images under `$MOBILE_SAM_OUTPUT/debug/`. Check whether they cover useful regions in the original image. If export stops at the quality gate, inspect these images and choose a more suitable calibration image rather than lowering the threshold.

## Check the camera interface

The firmware expects an integer image input and two outputs:

| Tensor | Shape | Type |
| --- | --- | --- |
| Image | `[1,3,384,384]` | int8 |
| Candidate masks | `[4,3,96,96]` | int8 |
| Mask quality scores | `[4,3]` | int8 |

Use the helper to compare the actual model interface and its JSON with the camera configuration:

```bash
python "$MRAM_HELPER" check-model \
  --model "$MOBILE_SAM_OUTPUT/mobilesam_live_384_grid4_multimask.pte"
```

The expected output is:

```output
PTE tensor interface and JSON configuration checks passed
```

Keep the `.pte` and `.json` from the same export together. The check catches incompatible shapes and settings, but can't establish that separately copied quantization metadata belongs to a model.

The programming tool expects a `.bin` extension. Make an unchanged copy of the model:

```bash
cp "$MOBILE_SAM_OUTPUT/mobilesam_live_384_grid4_multimask.pte" \
  "$MOBILE_SAM_OUTPUT/mobilesam_live_384_grid4_multimask.bin"
cmp "$MOBILE_SAM_OUTPUT/mobilesam_live_384_grid4_multimask.pte" \
  "$MOBILE_SAM_OUTPUT/mobilesam_live_384_grid4_multimask.bin"
```

`cmp` produces no output when the files match.

## What you've accomplished

You've exported MobileSAM, inspected its proposed masks, and checked the interface the firmware needs. Next, build the application with this model and its metadata.
