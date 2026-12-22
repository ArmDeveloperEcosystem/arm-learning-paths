---
title: Set up the development environment
weight: 3
description: Create a Python notebook environment and download the Gemma 4 model, vision projector, and example image.

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Prepare an Arm64 computer

The notebook runs the model locally and downloads approximately 4 GB of model data. Use an Arm64 computer with at least 16 GB of RAM and 8 GB of available storage. The steps and performance example were validated on a MacBook Pro with an M2 Pro, 16 GB of RAM, and macOS.

The commands include Linux and Windows variants. Build times and inference performance depend on your operating system, compiler, and hardware.

Use Terminal on macOS and Linux or PowerShell on Windows. You'll run all Python examples as cells in one Jupyter notebook.

## Create the Python environment

If `uv` isn't installed, follow the [uv installation instructions](https://docs.astral.sh/uv/getting-started/installation/).

Create the project directory and a Python 3.13 virtual environment:

{{< tabpane code=true >}}
  {{< tab header="macOS and Linux" language="bash" >}}
mkdir -p ~/self-consistency
cd ~/self-consistency
uv venv --python 3.13 .venv
  {{< /tab >}}
  {{< tab header="Windows" language="powershell" >}}
New-Item -ItemType Directory -Force -Path "$HOME\self-consistency"
Set-Location "$HOME\self-consistency"
uv venv --python 3.13 .venv
  {{< /tab >}}
{{< /tabpane >}}

Install the package versions used to validate this Learning Path:

{{< tabpane code=true >}}
  {{< tab header="macOS and Linux" language="bash" >}}
uv pip install --python .venv/bin/python jupyterlab==4.7.0 ipykernel==7.4.0 numpy==2.5.5 llama-cpp-python==0.3.38
  {{< /tab >}}
  {{< tab header="Windows" language="powershell" >}}
uv pip install --python .venv\Scripts\python.exe jupyterlab==4.7.0 ipykernel==7.4.0 numpy==2.5.5 llama-cpp-python==0.3.38
  {{< /tab >}}
{{< /tabpane >}}

PyPI publishes `llama-cpp-python` 0.3.38 as a source package. You therefore need a compatible C or C++ compiler and CMake:

- **macOS:** Run `xcode-select --install` in Terminal to install the Xcode Command Line Tools.
- **Ubuntu or Debian:** Run `sudo apt update` followed by `sudo apt install -y build-essential cmake`.
- **Windows:** Install the [Visual Studio Build Tools](https://visualstudio.microsoft.com/downloads/) and select the **Desktop development with C++** workload, including the C++ CMake tools for Windows. If the compiler isn't detected, run the remaining commands from Developer PowerShell for Visual Studio.

## Download the model files

Download the Q4_0 language model and its vision projector from a fixed revision of the [Unsloth Gemma 4 E2B model repository](https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF/tree/0314792d7f1f7e229411f620751375812bb9faf2):

{{< tabpane code=true >}}
  {{< tab header="macOS and Linux" language="bash" >}}
MODEL_REVISION=0314792d7f1f7e229411f620751375812bb9faf2
MODEL_URL=https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF/resolve/$MODEL_REVISION
curl -fL -o gemma-4-E2B-it-Q4_0.gguf $MODEL_URL/gemma-4-E2B-it-Q4_0.gguf
curl -fL -o mmproj-F16.gguf $MODEL_URL/mmproj-F16.gguf
  {{< /tab >}}
  {{< tab header="Windows" language="powershell" >}}
$modelRevision = "0314792d7f1f7e229411f620751375812bb9faf2"
$modelUrl = "https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF/resolve/$modelRevision"
curl.exe -fL -o gemma-4-E2B-it-Q4_0.gguf "$modelUrl/gemma-4-E2B-it-Q4_0.gguf"
curl.exe -fL -o mmproj-F16.gguf "$modelUrl/mmproj-F16.gguf"
  {{< /tab >}}
{{< /tabpane >}}

## Start JupyterLab

Register the virtual environment as a notebook kernel and start JupyterLab from the project directory:

{{< tabpane code=true >}}
  {{< tab header="macOS and Linux" language="bash" >}}
.venv/bin/python -m ipykernel install --sys-prefix --name self-consistency --display-name "Python (self-consistency)"
.venv/bin/jupyter lab
  {{< /tab >}}
  {{< tab header="Windows" language="powershell" >}}
.\.venv\Scripts\python.exe -m ipykernel install --sys-prefix --name self-consistency --display-name "Python (self-consistency)"
.\.venv\Scripts\jupyter.exe lab
  {{< /tab >}}
{{< /tabpane >}}

In the JupyterLab Launcher, create a notebook using the **Python (self-consistency)** kernel. Save it as `self-consistency.ipynb` alongside the model files.

Run this first cell to verify the kernel, imports, working directory, and model files:

```python
from pathlib import Path
import sys

import llama_cpp
import numpy
from llama_cpp.llama_chat_format import Gemma4ChatHandler

project_dir = Path.home() / "self-consistency"
assert Path.cwd() == project_dir.resolve(), "Open the notebook from the project directory."
assert Path(sys.prefix).resolve() == (project_dir / ".venv").resolve(), "Select the Python (self-consistency) kernel."
for filename in ("gemma-4-E2B-it-Q4_0.gguf", "mmproj-F16.gguf"):
    assert Path(filename).is_file(), f"Missing model file: {filename}"

print("Notebook setup verified.")
```

The expected output is:

```output
Notebook setup verified.
```

Use the same notebook and kernel for the remaining sections.

## Download the example image

The worked example asks the model to identify the extinguisher suitable for an electrical fire:

![Two fire extinguishers labeled WATER and CO2; the CO2 extinguisher is suitable for electrical fires#center](extinguisher-1.jpg "Water and CO2 fire extinguishers used in the example")

Download the image into the project directory:

{{< tabpane code=true >}}
  {{< tab header="macOS and Linux" language="bash" >}}
curl -fL -o extinguisher-1.jpg https://learn.arm.com/learning-paths/cross-platform/efficient-multimodal-reasoning/extinguisher-1.jpg
  {{< /tab >}}
  {{< tab header="Windows" language="powershell" >}}
curl.exe -fL -o extinguisher-1.jpg https://learn.arm.com/learning-paths/cross-platform/efficient-multimodal-reasoning/extinguisher-1.jpg
  {{< /tab >}}
{{< /tabpane >}}

The question used throughout the notebook is:

```text
Which extinguisher shown is suitable for electrical fires? Answer with the extinguisher type.
```

The known correct answer is the CO2 extinguisher. You'll use that fact to validate the final selection.

## What you've accomplished and what's next

You now have a notebook, an isolated Python environment, the pinned model files, and an example with a known answer. Next, you'll load the multimodal model and run a baseline response before adding self-consistency.
