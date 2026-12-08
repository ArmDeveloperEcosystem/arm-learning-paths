---
title: Run the MatMul application on Android
weight: 8

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Run the MatMul application on Android

Connect the phone you checked in the [device setup](../1-setup-developer-environment/#check-your-phone). Run the following commands from the project directory in the same terminal.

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

The output is similar to this final success message captured on the test phone. Driver diagnostics can appear before this line:

```output
Wrote output.npy
```

This message means the application reached output readback and wrote the file. The numerical comparison below checks its contents.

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

The expected output is the following matrix, with no assertion errors. This result was verified on a Mali G2-Ultra NX phone running Android 17, using the application built with NDK r29:

```output
[[[21 11]
  [17 57]]]
```

A passing check confirms the values, shape, and element type for this graph and these inputs. It does not measure accelerator utilization or inference performance. To investigate execution costs, continue with [NX profiling with MLIA for VS Code](/learning-paths/mobile-graphics-and-gaming/profile-nx-with-mlia-vscode/).

## Troubleshoot a failed run

If the executable fails, retain its error message before retrying. Check the device extensions, the selected phone serial, and that the VGF and input files come from this run. A loader error about `libc++_shared.so` indicates a missing runtime dependency; check the executable’s linked libraries and deploy the matching NDK runtime if needed. Do not verify a previously downloaded output after a failed device run.

## What you've accomplished

You've deployed the graph, executable, and input tensors to Android and compared the returned tensor with a known INT32 reference. This establishes a small graph-to-device workflow that you can extend to more complex models. Use the model-preparation Learning Path in **Further reading** when you are ready to start from a framework model.
