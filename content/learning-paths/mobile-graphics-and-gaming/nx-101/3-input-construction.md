---
title: Inputs Construction
weight: 4

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Create the NumPy inputs

Save the following code as `generate-inputs.py` in the `nx-101` project directory. It defines two matrices with signed INT8 elements.

```python
"""Write the two signed int8 matrices used by the C++ MatMul example."""
from pathlib import Path

import numpy as np

out = Path(__file__).resolve().parent / "build" / "inputs"
out.mkdir(parents=True, exist_ok=True)
np.save(out / "input_a.npy", np.array([[[1, 2], [-3, 4]]], dtype=np.int8))
np.save(out / "input_b.npy", np.array([[[5, -7], [8, 9]]], dtype=np.int8))
```

From the project directory, install NumPy in the virtual environment and run the script.

```bash
.venv/bin/python -m pip install numpy
.venv/bin/python generate-inputs.py
```

The script creates `build/inputs/input_a.npy` and `build/inputs/input_b.npy`.
