---
title: Set up ExecuTorch and Google Model Explorer
description: Install the Arm VGF quantizer and check that you can import the assessment, sensitivity, and visualization tools on Linux.
weight: 3
layout: "learningpathall"
---

## Overview

You'll install ExecuTorch 1.6.0 with the Arm VGF quantizer and install the Google Model Explorer visualization adapters in a separate directory. You'll then verify that Python can import all of the quantization analysis tools.

## Prepare a Python environment

On Ubuntu 24.04, install Git and Python 3.12 virtual environment support:

```bash
sudo apt-get update
sudo apt-get install -y git python3.12-venv
```

Clone the ExecuTorch `v1.6.0` release so the two-layer example matches the Python package you'll install. The [optional DeiT-Tiny exercise](../investigate-deit-tiny/) includes a separate step to fetch its scripts.

```bash
cd $HOME
git clone --depth 1 --branch v1.6.0 https://github.com/pytorch/executorch.git
cd executorch
```

From the ExecuTorch repository root, create and activate a Python 3.12 virtual environment and upgrade `pip`:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

Keep the virtual environment active and run all remaining commands from the ExecuTorch repository root.

## Install the VGF and visualization dependencies

Install the prebuilt ExecuTorch `1.6.0` package with the Arm VGF dependencies, then install the Model Explorer adapters from the matching checkout:

```bash
python -m pip install 'executorch[vgf]==1.6.0' \
  --extra-index-url https://download.pytorch.org/whl/cpu
python -m pip install --target examples/arm/arm-scratch/model-explorer \
  -r backends/arm/requirements-arm-model-explorer.txt
export PYTHONPATH="$PWD/examples/arm/arm-scratch/model-explorer:${PYTHONPATH:-}"
```

The Model Explorer adapters and the Arm export tools use different versions of FlatBuffers. Installing the adapters in a separate directory keeps their dependencies out of your virtual environment. If you open a new shell, set the `PYTHONPATH` environment variable again so Python can locate the Model Explorer packages.

## Check the Python imports

Verify that Python can load the tools you'll use:

```bash
python - <<'PY'
import model_explorer
from executorch.backends.arm.quantizer import VgfQuantizer
from executorch.backends.arm.vgf.quantization_assessment import assess_vgf_quantization_across_graph
from executorch.backends.arm.vgf.quantization_sensitivity import analyze_vgf_quantization_sensitivity
from executorch.backends.arm.vgf.quantization_visualization import visualize_vgf_quantization_assessment
print("Quantization analysis tools are available")
PY
```

The expected output is:

```output
Quantization analysis tools are available
```

If an import fails, check that `.venv` is active and `PYTHONPATH` includes `examples/arm/arm-scratch/model-explorer`.

## What you've accomplished and what's next

You've checked that you can import the VGF quantizer and the quantization analysis tools. Next, you'll generate a report for a two-layer model.
