---
title: "Compile the NSS checkpoint into an ExecuTorch program"
weight: 3
layout: learningpathall
---

## Fetch the checkpoint and captured frames

Review the terms for [Arm Neural Super Sampling](https://huggingface.co/Arm/neural-super-sampling), [Neural Graphics Model Gym](https://github.com/arm/neural-graphics-model-gym) and the [Arm Neural Graphics Dataset](https://huggingface.co/datasets/Arm/neural-graphics-dataset). The capture download is approximately 2.8 GB.

```bash
.aot/bin/python tools/prepare_nss_assets.py
.aot/bin/python tools/fetch_nss_dataset.py
.aot/bin/python tools/prepare_nss_accuracy_sequence.py --frames 3
```

The scripts verify the pinned model and Model Gym sources, check the dataset digest and extract three consecutive frames. The capture contains color, depth and motion. The sequence records jitter, exposure and history resets. Android performs the pixel conversion and reconstruction. Ground truth never enters inference.

## Lower the INT8 graph

Use a fresh output directory. The exporter preserves the quantization-aware training parameters and encodes 14 convolution biases as INT32 using the input and per-channel weight scales. It checks those constants against the published graph before compiling a fresh graph through TOSA 1.0 INT and Arm Model Converter.

```bash
.aot/bin/python tools/export_fresh.py --output artifacts/export --external-input --external-output
```

The two external flags leave graph input and output storage outside the ExecuTorch memory plan. The runtime will supply the allocations when it loads the Method. Inspect the exported program.

```bash
.aot/bin/python - <<'PY'
import json
from pathlib import Path
d = Path("artifacts/export")
m = json.loads((d / "manifest.json").read_text())
assert m["origin"] == "fresh_checkpoint_aot"
assert m["delegates"] == ["VgfBackend"] and not m["operators"]
assert m["external_input"] and m["external_output"]
assert len(m["bias_encoding"]) == 14
assert (d / "model.vgf").read_bytes() in (d / "model.pte").read_bytes()
for key in ("inputs", "outputs"):
    for t in m["contract"][key]:
        print(key, t["dtype"], t["shape"])
PY
```

```output
inputs int8 [1, 12, 544, 960]
outputs int8 [1, 36, 136, 240]
outputs int8 [1, 4, 544, 960]
```

The network uses a padded height of 544 for the 540-line render. The logical shapes use channels first, while the physical storage uses channels last. The outputs hold kernel prediction parameters and temporal data. A single VGF delegate and an empty operator list confirm that the exported plan has no portable operator fallback. The PTE container can differ across exports, so check the graph contract and output images.

## Compile the matching shaders

```bash
.aot/bin/python tools/build_shaders.py
```

Expect five `Validated` lines. The script reads the input scale from the export manifest, adjusts a local copy of the preprocessing shader, compiles SPIR-V and validates each module. Reusing a shader compiled with a different quantization scale can change the image even when the graph loads successfully.

## Inspect the export scripts

Follow the [dataset digest check](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/tools/fetch_nss_dataset.py) and the [graph validation](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/tools/export_fresh.py). The [shader build script](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/tools/build_shaders.py) uses the export manifest to match the input quantization scale.
