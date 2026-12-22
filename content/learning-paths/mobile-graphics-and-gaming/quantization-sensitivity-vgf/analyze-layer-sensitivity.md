---
title: Test which layer benefits most from FP32
description: Rebuild the quantized model with one layer at a time in FP32 and compare the change in final-output SNR.
weight: 6
layout: "learningpathall"
---

## Keep one layer in FP32

After visualizing quantization metrics for the two-layer PyTorch model, evaluate which layer benefits most from FP32. 

When you pass multiple modules to `analyze_vgf_quantization_sensitivity()`, the tool tests each module in its own isolated experiment. It doesn't combine them into one model. Run `fc1` and `fc2` one at a time to see how the quantizer excludes a single layer. Verify that each result matches `baseline.json`.

In `inspect_layers.py`, find `candidate_module_fqns=("fc1", "fc2"),` in the call to `analyze_vgf_quantization_sensitivity()`. 

Use an editor to replace that argument with the following line to test only `fc1`:

```python
        candidate_module_fqns=("fc1",),
```

The comma after `"fc1"` makes this a tuple with one entry. Save the file and run the script:

```bash
python inspect_layers.py > fc1.json
```

Find `_build_quantized()` in the script. The following line tells the Arm Vulkan Graph Format (VGF) quantizer to leave the named module in floating point:

```python
quantizer.set_module_name(module_fqn, None)
```

The script applies this setting before it prepares and calibrates the graph. Each experiment starts from the same source model and uses the same calibration batches.

## Test the other layer

Change the argument to test `fc2` on its own:

```python
        candidate_module_fqns=("fc2",),
```

Run the script again and save the second report:

```bash
python inspect_layers.py > fc2.json
```

Compare the two runs with the original report. The original candidate list requested two independent experiments, so each result should match its single-layer run:

```bash
python - <<'PY'
import json
import math

def read_results(path):
    with open(path) as f:
        return {r["module_fqn"]: r for r in json.load(f)["interventions"]}

original = read_results("baseline.json")
for name in ("fc1", "fc2"):
    row = read_results(name + ".json")[name]
    print(name, "verified:", row["intervention_verified"])
    print("  Local SNR (dB):", row["local_snr_db"])
    print("  Output SNR change (dB):", row["snr_rescue_db"])
    print("  MSE reduction ratio:", row["mse_reduction_ratio"])
    print("  Matches original:", math.isclose(
        row["snr_rescue_db"], original[name]["snr_rescue_db"], abs_tol=1e-5))
PY
```

The output is similar to:

```output
fc1 verified: True
  Local SNR (dB): 36.55593302934315
  Output SNR change (dB): 0.1898169878723941
  MSE reduction ratio: 0.04276559160167372
  Matches original: True
fc2 verified: True
  Local SNR (dB): 28.51815573921625
  Output SNR change (dB): -0.13670641301781572
  MSE reduction ratio: -0.03197848076818369
  Matches original: True
```

## Choose a layer to keep in FP32

Review the output that's printed by the comparison script for `fc1` and `fc2`. 

First, check `intervention_verified` in the JSON report. Confirm that `verified:` is `True` for both layers. If it's `False`, the analyzer couldn't confirm that the exported graph kept that layer in FP32. Check the module name and the exclusion in `_build_quantized()` before trusting the numbers.

Next, compare the signal-to-noise ratio (SNR) change in `snr_rescue_db` (`Output SNR change (dB)`). A positive value means that keeping that layer in FP32 moved the final scores closer to the FP32 reference. A negative value means that agreement got worse.

Notice that `fc2` had the lower local SNR (`28.52 dB` versus `36.56 dB`), yet keeping `fc2` in FP32 made the final output worse (`-0.14 dB`). Keeping `fc1` in FP32 improved output SNR (`+0.19 dB`) and reduced MSE by about 4.3%. Choose `fc1` to validate on fresh inputs.

## What you've accomplished and what's next

You've tested each layer independently and selected `fc1` to keep in FP32. Keep `baseline.json` and `inspect_layers.py` for validation.

Next, you'll evaluate your mixed-precision configuration on fresh inputs. You'll check whether keeping `fc1` in FP32 reduces error on data that you haven't used.
