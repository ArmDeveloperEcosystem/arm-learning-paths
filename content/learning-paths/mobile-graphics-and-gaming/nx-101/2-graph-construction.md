---
title: Construct the TOSA graph
description: Define an INT8 MatMul graph in TOSA, convert it to VGF with Model Converter, and identify the tensor bindings for the Android application.
weight: 4

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Define the MatMul graph

Mali G2-Ultra NX supports the [TOSA 1.0](https://www.mlplatform.org/tosa/tosa_spec_1_0_2.html) INT profile ([TOSA-1.0+INT](https://www.mlplatform.org/tosa/tosa_spec_1_0_2.html)).

You'll use the Tensor Operator Set Architecture (TOSA) dialect of Multi-Level Intermediate Representation (MLIR). MLIR has a textual syntax for defining operations, functions, and tensor types. You'll write a graph in that syntax and pass the file to Model Converter. This allows you to inspect the entire graph without a framework exporter. TOSA describes the tensor operations, and Model Converter packages them for execution through the ML Extensions for Vulkan.

For a larger model, start with a framework such as PyTorch or TensorFlow. Use a compatible exporter to lower its operations to TOSA. Exporter and target support determine which models can run.

## Create the graph file

Create and enter a working directory for the graph, input data, and application sources:

```bash
mkdir nx-101
cd nx-101
```

In this directory, create a file named `matmul.mlir` by using your editor. Copy and paste the following code in the file:

```text
module {
  func.func @main(%a: tensor<1x2x2xi8>, %b: tensor<1x2x2xi8>)-> tensor<1x2x2xi32> {
    %zero = "tosa.const"() {values = dense<0> : tensor<1xi8>} : () -> tensor<1xi8>
    %product = tosa.matmul %a, %b, %zero, %zero :
        (tensor<1x2x2xi8>, tensor<1x2x2xi8>, tensor<1xi8>, tensor<1xi8>) -> tensor<1x2x2xi32>
    return %product : tensor<1x2x2xi32>
  }
}
```

This is the complete graph definition that Model Converter will read during conversion.

The graph multiplies two tensors of shape `(1, 2, 2)`. The leading dimension is the batch size. Both inputs contain signed 8-bit integers, and matrix multiplication (MatMul) accumulates products into signed 32-bit integers. The two zero-point operands are zero, so this graph performs ordinary integer MatMul without a zero-point offset or output rescaling.

## Create the Python environment

Isolate the converter and NumPy packages from your system Python:

```bash
python3 -m venv .venv
```

## Install Model Converter

The model converter is a host-side Arm tool. It turns a model that's expressed in TOSA into a Vulkan Graph Format (VGF) file that the Vulkan ML runtime can load. The tool runs during model preparation, not during inference on the phone. For more information, see the [Model Converter documentation](https://github.com/arm/ai-ml-sdk-model-converter).

Install the tool:

```bash
.venv/bin/python -m pip install 'ai-ml-sdk-model-converter==0.10.0'
```

## Convert TOSA MLIR to a TOSA FlatBuffer

Create the output directory and save a binary representation of the TOSA graph as `build/matmul.tosa`:

```bash
mkdir -p build
.venv/bin/model-converter --tosa-flatbuffer --input matmul.mlir --output build/matmul.tosa
```

The FlatBuffer command completes without output on success. Confirm that it created a nonempty file:

```bash
test -s build/matmul.tosa && echo "TOSA FlatBuffer ready"
```

The expected output is:

```output
TOSA FlatBuffer ready
```

## Convert the TOSA FlatBuffer to VGF

Convert the TOSA MatMul graph into a SPIR-V data graph:

```bash
.venv/bin/model-converter --input build/matmul.tosa --output matmul.vgf --require-static-shape
```

The command packages the graph with the tensor shapes, element types, and binding information in `matmul.vgf`.

The final line of the output is similar to:

```output
Successfully saved vgf output to "matmul.vgf"
```

This confirms that the converter wrote the deployment asset. The `--require-static-shape` option checks that the graph has fixed tensor shapes.

## Understand the VGF tensor bindings

VGF packages the graph and its metadata in one deployable file. VGF can also store constants such as model weights and the execution order of multiple segments. For more information, see [Arm ML SDK architecture](https://arm.github.io/ai-ml-sdk-for-vulkan/architecture.html).

The example application has one graph segment and three tensor slots in descriptor set 0. A binding is the numbered slot where the application connects a tensor to the graph:

| Tensor | Binding | Shape | Element type |
| --- | --- | --- | --- |
| Input A | 0 | `(1, 2, 2)` | INT8 |
| Input B | 1 | `(1, 2, 2)` | INT8 |
| Output | 2 | `(1, 2, 2)` | INT32 |

NumPy files provide the input values. Scenario Runner uses the VGF metadata to check and bind the tensors. It then creates the Vulkan data graph pipeline from the packaged SPIR-V. An app using Vulkan can directly supply the SPIR-V module, pipeline layout, resource descriptions, and any constants. For more information, see the [Vulkan data graph specification](https://docs.vulkan.org/spec/latest/chapters/VK_ARM_data_graph/graphs.html).

## What you've accomplished and what's next

You've converted a TOSA MatMul graph into `matmul.vgf` and identified the three tensor bindings that the application needs to supply.

Next, you'll create the input files with matching shapes and element types.
