---
title: Create the input tensors
description: Generate and inspect signed INT8 NumPy input tensors with the shapes expected by your TOSA MatMul graph.
weight: 5

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Create the NumPy inputs

After creating the matrix multiplication graph, you need to create input tensors for it.

Save the following code as `generate-inputs.py` in the `nx-101` project directory:

```python
from pathlib import Path

import numpy as np

out = Path(__file__).resolve().parent / "build" / "inputs"
out.mkdir(parents=True, exist_ok=True)
np.save(out / "input_a.npy", np.array([[[1, 2], [-3, 4]]], dtype=np.int8))
np.save(out / "input_b.npy", np.array([[[5, -7], [8, 9]]], dtype=np.int8))
```

The code defines two matrices with signed INT8 elements.

From the project directory, install NumPy in the virtual environment and run the script:

```bash
.venv/bin/python -m pip install numpy
.venv/bin/python generate-inputs.py
```

The script creates `build/inputs/input_a.npy` and `build/inputs/input_b.npy`. Each file retains the `(1, 2, 2)` shape and `int8` data type that's expected by the graph. Negative values exercise signed input handling.

## Inspect the generated tensors

Load the files back on the host to check what the application will receive:

```bash
.venv/bin/python - <<'PYTHON'
from pathlib import Path
import numpy as np

for path in sorted(Path("build/inputs").glob("input_*.npy")):
    tensor = np.load(path)
    print(f"{path.name}: shape={tensor.shape}, dtype={tensor.dtype}")
    print(tensor)
PYTHON
```

The expected output is:

```output
input_a.npy: shape=(1, 2, 2), dtype=int8
[[[ 1  2]
  [-3  4]]]
input_b.npy: shape=(1, 2, 2), dtype=int8
[[[ 5 -7]
  [ 8  9]]]
```

These shapes and types need to match the Tensor Operator Set Architecture (TOSA) inputs. For the first output element, the dot product is `1 × 5 + 2 × 8 = 21`. The complete expected result is `[[[21, 11], [17, 57]]]`, stored as INT32. You'll compare this reference with the phone output after execution.

## What you've accomplished and what's next

You've generated and inspected the two signed INT8 input tensors.

Next, you'll write the C++ application that binds these inputs to the graph and saves its output.
