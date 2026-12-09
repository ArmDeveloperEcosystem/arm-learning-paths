---
title: Construct the TOSA graph
weight: 4

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Define the MatMul graph

Mali G2-Ultra NX supports the [TOSA 1.0](https://www.mlplatform.org/tosa/tosa_spec_1_0_2.html) INT profile ([TOSA-1.0+INT](https://www.mlplatform.org/tosa/tosa_spec_1_0_2.html)).

This example uses the TOSA dialect of MLIR (Multi-Level Intermediate Representation). MLIR has a textual syntax for defining operations, functions, and tensor types. You will write a graph in that syntax and pass the file to Model Converter, so you can inspect the entire graph without a framework exporter. TOSA describes the tensor operations; Model Converter packages them for execution through the ML Extensions for Vulkan.

For a larger model, start with a framework such as PyTorch or TensorFlow and use a compatible exporter to lower its operations to TOSA. Exporter and target support determine which models can run.

## Create the graph file

Create and enter a working directory for the graph, input data, and application sources:

```bash
mkdir nx-101
cd nx-101
```

In this directory, create a file named `matmul.mlir` using your editor and copy the following code into it. This is the complete graph definition that Model Converter will read in the conversion steps below.

The graph multiplies two tensors of shape `(1, 2, 2)`. The leading dimension is the batch size. Both inputs contain signed 8-bit integers, and MatMul accumulates products into signed 32-bit integers. The two zero-point operands are zero, so this example performs ordinary integer matrix multiplication without a zero-point offset or output rescaling.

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

## Create the Python environment

Isolate the converter and NumPy packages from your system Python:

```bash
python3 -m venv .venv
```

## Install Model Converter

The model converter is Arm’s host-side tool that turns a model expressed in TOSA into a VGF file that the Vulkan ML runtime can load. It runs during model preparation, not during inference on the phone. See the [Model Converter documentation](https://github.com/arm/ai-ml-sdk-model-converter).

```bash
.venv/bin/python -m pip install 'ai-ml-sdk-model-converter==0.10.0'
```

## Convert TOSA MLIR to a TOSA FlatBuffer

Create the output directory and save a binary representation of the TOSA graph as `build/matmul.tosa`.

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

The second `model-converter` command converts the TOSA MatMul graph into a SPIR-V data graph and packages it with the tensor shapes, element types, and binding information in `matmul.vgf`.

```bash
.venv/bin/model-converter --input build/matmul.tosa --output matmul.vgf --require-static-shape
```

The output is similar to this final line from Model Converter:

```output
Successfully saved vgf output to "matmul.vgf"
```

This confirms that the converter wrote the deployment asset. The `--require-static-shape` option checks that the graph has fixed tensor shapes; it does not validate execution on the phone.

## Understand the VGF tensor bindings

Vulkan Graph Format (VGF) packages the graph and its metadata in one deployable file. VGF can also store constants such as model weights and the execution order of multiple segments. [Arm ML SDK architecture](https://arm.github.io/ai-ml-sdk-for-vulkan/architecture.html)

This example has one graph segment and three tensor slots in descriptor set 0. A binding is the numbered slot where the program connects a tensor to the graph.

| Tensor | Binding | Shape | Element type |
| --- | --- | --- | --- |
| Input A | 0 | `(1, 2, 2)` | INT8 |
| Input B | 1 | `(1, 2, 2)` | INT8 |
| Output | 2 | `(1, 2, 2)` | INT32 |

The NumPy files in the next step provide the input values. Scenario Runner uses the VGF metadata to check and bind the tensors, then creates the Vulkan data graph pipeline from the packaged SPIR-V. An app using Vulkan directly can supply the SPIR-V module, pipeline layout, resource descriptions, and any constants itself. [Vulkan data graph specification](https://docs.vulkan.org/spec/latest/chapters/VK_ARM_data_graph/graphs.html)

## What you've accomplished and what's next

You've converted a TOSA MatMul graph into `matmul.vgf` and identified the three tensor bindings the application must supply. Next, create the input files with matching shapes and element types.
