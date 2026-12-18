---
title: Measure quantization error in a small PyTorch model
description: Generate a JSON report and compare the per-layer signal-to-noise ratios of two linear layers after INT8 quantization.
weight: 4
layout: "learningpathall"
---

## Run the two-layer example

After setting up ExecuTorch and Google Model Explorer, analyze quantization on a small PyTorch model.

ExecuTorch includes a self-contained script, [`vgf_quantization_sensitivity_toy_example.py`](https://github.com/pytorch/executorch/blob/main/examples/arm/vgf_quantization_sensitivity_toy_example.py), that runs the quantization analysis workflow on a small two-layer PyTorch model. The script exports an FP32 reference model and creates an INT8 PT2E graph with the Arm Vulkan Graph Format (VGF) quantizer. It compares both models on identical synthetic inputs to measure how much the output of each layer differs from the reference. It then tests keeping each layer in FP32 independently and prints the per-layer and final-output metrics as JSON.

The script doesn't lower the model to Tensor Operator Set Architecture (TOSA) or create a VGF binary. 
It doesn't run inference through the VGF runtime. The purpose of the script is to test quantization choices on the host before you export and benchmark a deployment model.

Run the script from the ExecuTorch repository root. Redirect the output to `baseline.json` so that you can inspect the metrics and compare them with later runs:

```bash
python -m examples.arm.vgf_quantization_sensitivity_toy_example > baseline.json
```

Open `examples/arm/vgf_quantization_sensitivity_toy_example.py`. Review `ToyModel.forward()` to see how data flows between the layers that you'll measure:

```python
def forward(self, x: torch.Tensor) -> torch.Tensor:
    """Run the toy classifier."""
    return self.fc2(self.relu(self.fc1(x)))
```

The input tensor `x` passes through three operations in sequence. The first linear layer, `fc1`, produces 8 values per input. The rectified linear unit (`relu`) sets negative values to zero, and the second linear layer, `fc2`, produces four output scores. Notice that `fc2` depends directly on the output of `fc1`, so quantization error introduced at `fc1` can carry forward into `fc2`.

## Check which inputs the model uses

Find `torch.manual_seed(0)` in `main()`. The fixed seed lets you repeat the experiment with the same weights and inputs.

The example uses 8 batches for calibration. During calibration, the quantizer observes the range of values in the model. It uses those ranges to map floating-point values to integers.

The example then runs both models on four separate assessment batches. The assessment matches intermediate tensors by source module so that you can compare the values at `fc1` and `fc2`.

## Compare the two layers

Measure how closely the INT8 output of each layer matches the FP32 reference by using the local signal-to-noise ratio (SNR). This ratio is expressed in decibels (dB). Think of the FP32 output as the clean signal and the rounding difference introduced by INT8 as noise. "Local" means that the ratio is measured right at the output of that layer rather than at the end of the model. Higher dB means closer agreement with FP32, while lower dB means more quantization distortion relative to the original values.

Print `local_snr_db` for `fc1` and `fc2` from `baseline.json`:

```bash
python - <<'PY'
import json

with open("baseline.json") as f:
    results = json.load(f)["interventions"]
for row in results:
    print(row["module_fqn"], row["local_snr_db"], "dB")
PY
```

The output is similar to:

```output
fc1 36.55593302934315 dB
fc2 28.51815573921625 dB
```

Record the layer with the lower SNR and predict which layer you'd keep in FP32.

On larger models, a layer might have no reported metric. This happens if the tool can't match an intermediate tensor between the FP32 and INT8 graphs. A missing value means that tensor was skipped, not that its error is zero.

## What you've accomplished and what's next

You've measured how much the output of each layer differs from the FP32 reference.

Next, you'll locate those differences in the model graph.
