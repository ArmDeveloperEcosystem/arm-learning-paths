---
title: Run the Matmul application on the Android Phone
weight: 7

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Run the Matmul application on the Android Phone

Connect the phone you checked in the [device setup](../1-overall-workflow/#check-your-phone). Run the following commands from the project directory in the same terminal.

List connected devices and find your phone's serial number. Its status should be `device`.

```bash
adb devices -l
```

Select your phone by replacing `YOUR_DEVICE_SERIAL` with its serial number.

```bash
serial=YOUR_DEVICE_SERIAL
```

Set the working directory on the phone.

```bash
remote=/data/local/tmp/nx-101
```

Create the working directory on the phone.

```bash
adb -s "$serial" shell mkdir -p "$remote"
```

Copy the executable, both input tensors, and the VGF model to the phone.

```bash
adb -s "$serial" push build/nx-101 build/inputs/input_a.npy build/inputs/input_b.npy matmul.vgf "$remote/"
```

Remove any output file from an earlier run.

```bash
adb -s "$serial" shell "test ! -e '$remote/output.npy' || rm '$remote/output.npy'"
```

Mark the program as executable on the phone.

```bash
adb -s "$serial" shell "chmod 755 '$remote/nx-101'"
```

Run MatMul on the phone with the VGF model and both input files. The program saves the result as `output.npy`.

```bash
adb -s "$serial" shell "cd '$remote' && ./nx-101 matmul.vgf input_a.npy input_b.npy output.npy"
```

Copy the output tensor back to the host.

```bash
adb -s "$serial" pull "$remote/output.npy" build/inputs/output.npy
```

### Verify the output on the host

From the project directory, use the same virtual environment as for input generation to compare the downloaded tensor with the expected MatMul result.

```bash
.venv/bin/python - <<'PYTHON'
import numpy as np

output = np.load("build/inputs/output.npy")
expected = np.array([[[21, 11], [17, 57]]], dtype=np.int32)

np.testing.assert_array_equal(output, expected)
assert output.dtype == expected.dtype, f"Expected {expected.dtype}, got {output.dtype}"
print(output)
PYTHON
```

When the check passes, Python prints the following matrix.

```output
[[[21 11]
  [17 57]]]
```
