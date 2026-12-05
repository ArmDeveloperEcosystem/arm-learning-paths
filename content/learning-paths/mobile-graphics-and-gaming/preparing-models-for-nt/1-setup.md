---
title: Set up your environment 
weight: 3

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Prepare your host system

Use a Linux machine or a macOS machine with Apple Silicon. The prebuilt package workflow in this Learning Path was tested on Ubuntu 24.04 x86_64 and macOS Apple Silicon.

Use **Python 3.12 or 3.13**. Python 3.12 is recommended. Both versions have been validated with the package versions in this Learning Path.

Verify your installation:

```bash
python3 --version
```

### Create a Python virtual environment

Create a working directory and a Python virtual environment to isolate the required packages.

```bash
mkdir preparing-models-for-nt
cd preparing-models-for-nt

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```
Verify that the virtual environment is using the expected Python version:

```bash
python --version
which python
```
The Python version should be 3.12 or 3.13, and the executable path should point to the `.venv` directory.

### Install the prebuilt toolchain

Install ExecuTorch with its Arm VGF backend dependencies:

```bash
python -m pip install "executorch[vgf]==1.6.0"
```

ExecuTorch installs PyTorch as a dependency. Confirm that PyTorch is available:

```bash
python -c "import torch; print(torch.__version__)"
```

Check that the Python packages have no conflicting requirements:

```bash
python -m pip check
```
The expected result is `No broken requirements found.`

## Validate the VGF environment

Verify that the Arm VGF backend and its dependencies are installed:

```bash
python - <<'PY'
from executorch.backends.arm.vgf import VgfCompileSpec

print(VgfCompileSpec().validate_environment())
PY
```
Confirm that all four checks report `PASS`:

- **Python version:** The interpreter meets the VGF backend’s version requirement.
- **TOSA serializer:** The serializer can be imported.
- **ML SDK Model Converter:** The converter is installed and runs successfully.
- **`MODEL_CONVERTER_LIB_DIR`:** The converter’s libraries can be found without extra configuration. This is an environment variable that can specify where the Model Converter’s native shared libraries are located.

A successful validation confirms that Python and the TOSA serializer are available, the ML SDK Model Converter can run, and its required libraries can be located without additional configuration.

You might see non-fatal PyTorch warnings during validation. If all four checks report PASS, the environment is ready for offline VGF model conversion.

**Troubleshooting macOS:** If the Model Converter fails to start because `libzstd.1.dylib` is missing, install the `zstd` library using Homebrew:

```bash
brew install zstd
```


## What you've accomplished and what's next

You've created a Python virtual environment, installed the prebuilt ExecuTorch VGF toolchain, and confirmed that its TOSA serializer and ML SDK Model Converter are available.

Next, you'll create and export a small PyTorch reference model to use in the VGF conversion workflow.
