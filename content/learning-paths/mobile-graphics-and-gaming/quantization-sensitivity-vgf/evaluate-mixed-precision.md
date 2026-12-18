---
title: Evaluate a mixed-precision configuration
description: Test your selected FP32 layer on fresh inputs to check whether your mixed-precision configuration reduces mean squared error.
weight: 7
layout: "learningpathall"
---

## Test your choice on new inputs

You've used the assessment batches to choose `fc1`. Now, check whether keeping it in FP32 also reduces error on batches that you haven't used.

Use a text editor to create `validate_precision.py` in the ExecuTorch repository root with the following code:

```python
import sys

import torch

from inspect_layers import ToyModel, _build_quantized

layer = sys.argv[1]
if layer not in ("fc1", "fc2"):
    raise ValueError("Choose fc1 or fc2")

torch.manual_seed(0)
model = ToyModel().eval()
calibration = [torch.randn(4, 8) for _ in range(8)]
example = calibration[0]
baseline = _build_quantized(model, example, calibration)
mixed = _build_quantized(model, example, calibration, (layer,))

generator = torch.Generator().manual_seed(42)
errors = {"INT8": [], "mixed": []}

with torch.no_grad():
    for _ in range(16):
        x = torch.randn(4, 8, generator=generator)
        reference = model(x)
        for name, candidate in (("INT8", baseline), ("mixed", mixed)):
            mse = (candidate(x) - reference).square().mean()
            errors[name].append(mse.item())

for name, values in errors.items():
    print(name, "mean squared error:", sum(values) / len(values))
```

The script imports the helpers from your working copy. It rebuilds the baseline INT8 and mixed-precision models with the same seed and calibration data. It then compares both on 16 new batches that are generated with a separate random seed.

Run the script with `fc1`:

```bash
python validate_precision.py fc1
```
You can also run it with `fc2` to compare.

The output for `fc1` is similar to:

```output
INT8 mean squared error: 6.986317171708833e-05
mixed mean squared error: 7.079600688086884e-05
```

Compare the two printed values. Mean squared error (MSE) measures the average squared difference between the quantized outputs and the FP32 reference, so a lower value means closer agreement. This is the opposite of signal-to-noise ratio (SNR), where higher is better. Here, the mixed model has a slightly higher MSE (`7.08e-05` versus `6.99e-05`). This shows that the small `+0.19 dB` gain on the four assessment batches doesn't hold up on fresh inputs. Keep INT8 instead of paying for FP32 without a proven benefit.

The generated inputs have no class labels. To find out whether a classifier makes better predictions, repeat the comparison with labeled data.

## What you've accomplished and what's next

You've completed the core quantization analysis workflow on the two-layer model. You measured per-layer error and located it in Google Model Explorer. You tested individual FP32 candidates and validated your mixed-precision configuration on fresh inputs.

When applying this workflow to your own model, reserve evaluation inputs before you start ranking layers. Verify both accuracy and latency on a NX-capable Mali GPU. Exported graph measurements don't include compiler or hardware effects.

You can now optionally apply the same workflow to a real image classifier. For more information, see the [optional DeiT-Tiny workflow](/learning-paths/mobile-graphics-and-gaming/quantization-sensitivity-vgf/investigate-deit-tiny/). By completing the workflow, you'll see how numerical agreement compares with Top-1 classification accuracy on labeled ImageNet images.
