---
title: Graph Construction
weight: 3

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Construct the simple neural network using TOSA
The [Mali G2 NX](https://www.arm.com/products/silicon-ip-multimedia/gpu/mali-g2-ultra-nx) is a [TOSA 1.0](https://www.mlplatform.org/tosa/tosa_spec_1_0_2.html) compatible AI accelerator with INT profile ([TOSA-1.0+INT](https://www.mlplatform.org/tosa/tosa_spec_1_0_2.html)).

For simplicity, we can simply construct neural network graph using textual TOSA MLIR.

For more complicated ML contents, it's recommended to use ML Frameworks like Pytorch, Tensorflow to construct the graph then legalize to TOSA.

```text { line_numbers = "true" }
// A and B are 1-batch 2x2 signed int8 matrices; MatMul accumulates to int32.
module {
  func.func @main(%a: tensor<1x2x2xi8>, %b: tensor<1x2x2xi8>)-> tensor<1x2x2xi32> {
    %zero = "tosa.const"() {values = dense<0> : tensor<1xi8>} : () -> tensor<1xi8>
    %product = tosa.matmul %a, %b, %zero, %zero :
        (tensor<1x2x2xi8>, tensor<1x2x2xi8>, tensor<1xi8>, tensor<1xi8>) -> tensor<1x2x2xi32>
    return %product : tensor<1x2x2xi32>
  }
}
```

## Create a directory for your experiment
```
mkdir nx-101
```

## Copy the TOSA MLIR text above into a file

```bash
cd nx-101
touch matmul.mlir
# Copy the text into matmul.mlir
```

## Create the venv
```
python3 -m venv .venv
```

## Install the model-converter

What's model-converter?
The model converter is Arm’s host-side tool that turns a model expressed in TOSA into a VGF file that the Vulkan ML runtime can load. It runs during model preparation, not during inference on the phone. [Source](https://github.com/arm/ai-ml-sdk-model-converter)

```bash
.venv/bin/python -m pip install 'ai-ml-sdk-model-converter==0.10.0'
```

## Convert TOSA MLIR to a TOSA FlatBuffer

Create the output directory and save a binary representation of the TOSA graph as `build/matmul.tosa`.

```bash
mkdir -p build
.venv/bin/model-converter --tosa-flatbuffer --input matmul.mlir --output build/matmul.tosa
```

## Convert the TOSA FlatBuffer to VGF

The second `model-converter` command converts the TOSA MatMul graph into a SPIR-V data graph and packages it with the tensor shapes, element types, and binding information in `matmul.vgf`.

```bash
.venv/bin/model-converter --input build/matmul.tosa --output matmul.vgf --require-static-shape
```

### Inspect the VGF metadata

Vulkan Graph Format (VGF) packages the graph and its metadata in one deployable file. VGF can also store constants such as model weights and the execution order of multiple segments. [Arm ML SDK architecture](https://arm.github.io/ai-ml-sdk-for-vulkan/architecture.html)

This example has one graph segment and three tensor slots in descriptor set 0. A binding is the numbered slot where the program connects a tensor to the graph.

| Tensor | Binding | Shape | Element type |
| --- | --- | --- | --- |
| Input A | 0 | `(1, 2, 2)` | INT8 |
| Input B | 1 | `(1, 2, 2)` | INT8 |
| Output | 2 | `(1, 2, 2)` | INT32 |

The NumPy files in the next step provide the input values. Scenario Runner uses the VGF metadata to check and bind the tensors, then creates the Vulkan data graph pipeline from the packaged SPIR-V. An app using Vulkan directly can supply the SPIR-V module, pipeline layout, resource descriptions, and any constants itself. [Vulkan data graph specification](https://docs.vulkan.org/spec/latest/chapters/VK_ARM_data_graph/graphs.html)

The JSON below shows the metadata from `vgf_dump`. The SPIR-V module is stored in the binary `matmul.vgf` file.

<details>
<summary>Show the VGF metadata (JSON)</summary>

```json
{
    "constants": [],
    "header": {
        "major": 0,
        "minor": 4,
        "patch": 3
    },
    "model_sequence": {
        "inputs": [
            {
                "binding": 0,
                "index": 0,
                "mrt_index": 0,
                "name": "tosa_deserialized_input_0:0"
            },
            {
                "binding": 1,
                "index": 1,
                "mrt_index": 1,
                "name": "tosa_deserialized_input_1:0"
            }
        ],
        "outputs": [
            {
                "binding": 2,
                "index": 0,
                "mrt_index": 2,
                "name": "tosa_deserialized_output_0:0"
            }
        ],
        "segments": [
            {
                "constants": [],
                "descriptor_set_infos": [
                    {
                        "bindings": [
                            {
                                "binding": 0,
                                "index": 0,
                                "mrt_index": 0
                            },
                            {
                                "binding": 1,
                                "index": 1,
                                "mrt_index": 1
                            },
                            {
                                "binding": 2,
                                "index": 2,
                                "mrt_index": 2
                            }
                        ],
                        "set_index": 0
                    }
                ],
                "dispatch_shape": [
                    0,
                    0,
                    0
                ],
                "index": 0,
                "inputs": [
                    {
                        "binding": 0,
                        "index": 0,
                        "mrt_index": 0
                    },
                    {
                        "binding": 1,
                        "index": 1,
                        "mrt_index": 1
                    }
                ],
                "module_index": 0,
                "name": "graph_segment_0",
                "outputs": [
                    {
                        "binding": 2,
                        "index": 0,
                        "mrt_index": 2
                    }
                ],
                "push_constant_ranges": [],
                "type": "GRAPH"
            }
        ]
    },
    "modules": [
        {
            "entry_point": "graph_partition_0",
            "index": 0,
            "name": "graph_partition_0",
            "shader_code_available": true,
            "shader_type": "SPIR-V",
            "type": "GRAPH"
        }
    ],
    "resources": [
        {
            "category": "INPUT",
            "index": 0,
            "shape": [
                1,
                2,
                2
            ],
            "stride": [],
            "vk_descriptor_type": "VK_DESCRIPTOR_TYPE_TENSOR_ARM",
            "vk_format": "VK_FORMAT_R8_SINT"
        },
        {
            "category": "INPUT",
            "index": 1,
            "shape": [
                1,
                2,
                2
            ],
            "stride": [],
            "vk_descriptor_type": "VK_DESCRIPTOR_TYPE_TENSOR_ARM",
            "vk_format": "VK_FORMAT_R8_SINT"
        },
        {
            "category": "OUTPUT",
            "index": 2,
            "shape": [
                1,
                2,
                2
            ],
            "stride": [],
            "vk_descriptor_type": "VK_DESCRIPTOR_TYPE_TENSOR_ARM",
            "vk_format": "VK_FORMAT_R32_SINT"
        }
    ]
}
```

</details>