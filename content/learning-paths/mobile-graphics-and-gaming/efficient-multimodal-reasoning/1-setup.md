---
title: Set Up Your Environment
weight: 2
description: Setting up the working environment in python `.ipynb` notebook.

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Set up a Jupyter notebook

Use Terminal (macOS and Linux) or PowerShell (Windows) to create an isolated Python environment and launch JupyterLab. Then run the Learning Path's Python examples as code cells in one notebook.

### Create the Python environment

If you need uv, follow the [uv installation instructions](https://docs.astral.sh/uv/getting-started/installation/). 

In Terminal (macOS and Linux) or PowerShell (Windows), create the workspace and install the notebook and inference dependencies into the same virtual environment:
{{< tabpane code=true >}}
  {{< tab header="macOS and Linux" language="bash"  >}}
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

Install the required python libraries:
{{< tabpane code=true >}}
  {{< tab header="macOS and Linux" language="bash" >}}
uv pip install --python .venv/bin/python jupyterlab ipykernel numpy llama-cpp-python==0.3.38
  {{< /tab >}}
  {{< tab header="Windows" language="powershell" >}}
uv pip install --python .venv\Scripts\python.exe jupyterlab ipykernel numpy llama-cpp-python==0.3.38
  {{< /tab >}}
{{< /tabpane >}}

If `llama-cpp-python` builds from source, you need a compatible C/C++ compiler and the necessary build tools. Install the build tools for your operating system:

- **macOS:** Install the Xcode Command Line Tools by running the following command in Terminal:

  ```bash
  xcode-select --install
  ```

- **Linux:** Install the C/C++ compiler and build tools using your distribution's package manager. For Ubuntu or Debian, run:

  ```bash
  sudo apt update
  sudo apt install -y build-essential cmake
  ```

- **Windows:** Install the [Visual Studio Build Tools](https://visualstudio.microsoft.com/downloads/) and select the **Desktop development with C++** workload, including the C++ CMake tools for Windows. If the compiler is not detected during installation, run the subsequent commands from Developer PowerShell for Visual Studio.

These build tools are required when a compatible pre-built wheel is unavailable for your operating system, CPU architecture or Python version.

### Download the model files

From the same directory, download the Q4_0 language model and its vision projector from the [Unsloth Gemma 4 E2B model repository](https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF):

{{< tabpane code=true >}}
  {{< tab header="macOS and Linux" language="bash"  >}}
curl -fL -o gemma-4-E2B-it-Q4_0.gguf https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF/resolve/main/gemma-4-E2B-it-Q4_0.gguf
curl -fL -o mmproj-F16.gguf https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF/resolve/main/mmproj-F16.gguf
  {{< /tab >}}
  {{< tab header="Windows" language="powershell" >}}
curl.exe -fL -o gemma-4-E2B-it-Q4_0.gguf https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF/resolve/main/gemma-4-E2B-it-Q4_0.gguf
curl.exe -fL -o mmproj-F16.gguf https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF/resolve/main/mmproj-F16.gguf
  {{< /tab >}}
{{< /tabpane >}}

### Start JupyterLab and select the kernel

Register the virtual environment as a notebook kernel and start JupyterLab from the project directory:

{{< tabpane code=true >}}
  {{< tab header="macOS and Linux" language="bash"  >}}
.venv/bin/python -m ipykernel install --sys-prefix --name self-consistency --display-name "Python (self-consistency)"
.venv/bin/jupyter lab
  {{< /tab >}}
  {{< tab header="Windows" language="powershell" >}}
.\.venv\Scripts\python.exe -m ipykernel install --sys-prefix --name self-consistency --display-name "Python (self-consistency)"
.\.venv\Scripts\jupyter.exe lab
  {{< /tab >}}
{{< /tabpane >}}

In the JupyterLab Launcher, create a notebook using the **Python (self-consistency)** kernel and save it as `self-consistency.ipynb` alongside the model files. Run this first code cell to verify the kernel, imports, and working directory:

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

The expected output is `Notebook setup verified.` Use the same notebook and kernel for the remaining sections.

## Inputs used in this project
The image used in this demo is the following:
![Input image used this learning path example: Fire extinguishers#center](extinguisher-1.jpg "Input image used this learning path example: Fire extinguishers")

You may save it to the same project folder under `~/self-consistency/extinguisher-1.jpg`, by right clicking this image and choose "Save As"
Image should be saved as:
{{< tabpane code=true >}}
  {{< tab header="macOS and Linux" language="output" >}}
~/self-consistency/extinguisher-1.jpg
  {{< /tab >}}
  {{< tab header="Windows" language="output">}}
C:\Users\<username>\self-consistency\extinguisher-1.jpg
  {{< /tab >}}
{{< /tabpane >}}

The user prompt we will be using is:
```text
Which one is suitable for electrical fires?
```

Feel free to play around with these inputs.

## What you've accomplished and what's next

You now have a project notebook, a Python environment with `llama-cpp-python` and NumPy, and the two GGUF files the model loader needs. In the next section, you'll load Gemma 4 and its multimodal projector from that workspace and run your first image-and-text query.
