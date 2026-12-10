---
title: Run the MatMul application on Android
description: Deploy your MatMul application and tensors to Android with adb, run the graph, and compare its INT32 output with the expected result.
weight: 8

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Run the MatMul application on Android

To run the matrix multiplication (MatMul) application, connect [your phone](/learning-paths/mobile-graphics-and-gaming/nx-101/1-setup-developer-environment/#check-your-phone) to your host computer. Run the following commands from the project directory in the same terminal.

List connected devices and find the serial number of your phone:

```bash
adb devices -l
```

The expected status of your phone is `device`.

Select your phone by replacing `YOUR_DEVICE_SERIAL` with its serial number:

```bash
serial=YOUR_DEVICE_SERIAL
```

Set the working directory on the phone:

```bash
remote=/data/local/tmp/nx-101
```

Create the working directory on the phone:

```bash
adb -s "$serial" shell mkdir -p "$remote"
```

Copy the executable, both input tensors, and the Vulkan Graph Format (VGF) model to the phone:

```bash
adb -s "$serial" push build/nx-101 build/inputs/input_a.npy build/inputs/input_b.npy matmul.vgf "$remote/"
```

Remove any output file from an earlier run:

```bash
adb -s "$serial" shell "test ! -e '$remote/output.npy' || rm '$remote/output.npy'"
```

Mark the application as executable on the phone:

```bash
adb -s "$serial" shell "chmod 755 '$remote/nx-101'"
```

Run MatMul on the phone with the VGF model and both input files:

```bash
adb -s "$serial" shell "cd '$remote' && ./nx-101 matmul.vgf input_a.npy input_b.npy output.npy"
```

The application saves the result as `output.npy`. The test phone returned the following success message:

```output
Wrote output.npy
```

Driver diagnostics might appear before this line.

This message means that the application reached output readback and wrote the file. To check its contents, you'll perform a numerical comparison.

Copy the output tensor back to the host.

```bash
adb -s "$serial" pull "$remote/output.npy" build/inputs/output.npy
```

## Verify the output on the host

From the project directory, use the same virtual environment as for input generation. Compare the downloaded tensor with the expected MatMul result:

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

The expected output is:

```output
[[[21 11]
  [17 57]]]
```

The comparison should finish without assertion errors. This result was verified on a Mali G2-Ultra NX phone running Android 17, using the application built with NDK r29.

A passing check confirms the values, shape, and element type for this graph and these inputs. It doesn't measure accelerator utilization or inference performance. To investigate execution costs, continue with [NX profiling with MLIA for VS Code](/learning-paths/mobile-graphics-and-gaming/profile-nx-with-mlia-vscode/).

### Troubleshoot a failed run

If the executable fails, retain its error message before retrying. Check the device extensions, the selected phone serial, and that the VGF and input files come from this run.

A loader error about `libc++_shared.so` indicates a missing runtime dependency. Check the linked libraries of the executable and deploy the matching NDK runtime if needed. Don't verify a previously downloaded output after a failed device run.

## What you've accomplished

You've deployed the graph, executable, and input tensors to Android. You've compared the returned tensor with a known INT32 reference.

The Learning Path establishes a small graph-to-device workflow that you can extend to more complex models. When you're ready to start from a framework model, use the [model-preparation Learning Path](/learning-paths/mobile-graphics-and-gaming/preparing-models-for-nt/).
