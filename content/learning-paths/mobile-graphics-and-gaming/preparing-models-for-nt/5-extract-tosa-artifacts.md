---
title: Inspect TOSA artifacts
weight: 7

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Understand the role of TOSA

Tensor Operator Set Architecture (TOSA) provides a standardized intermediate representation (IR) for machine learning operations, independent of a specific ML framework or hardware backend.

Without a common intermediate representation, supporting multiple ML frameworks and hardware backends may require a dedicated conversion path for each combination. As the number of frameworks and backends grows, maintaining these conversion paths becomes increasingly complex.

TOSA addresses this problem by providing a common representation between ML frameworks and backend compilers. Frameworks can lower their operations to TOSA, while backend compilers can consume TOSA to generate their target-specific representations.

![Two illustrative conversion architectures: without a common intermediate representation, three frameworks connect directly to three generic backends through nine paths; with TOSA, three framework-to-TOSA and three TOSA-to-backend paths make six.](images/tosa-common-ir-comparison.svg "TOSA as a common intermediate representation")

By introducing a common intermediate representation, ML frameworks and backend compilers can evolve independently. Adding a new framework requires implementing a conversion to TOSA rather than developing a separate conversion path for every backend that supports it.

In our Learning Path, the ExecuTorch Arm VGF backend lowers the supported PyTorch operations to TOSA. The Arm ML SDK Model Converter then converts the TOSA representation into VGF.

Inspecting the generated TOSA artifact allows you to examine the intermediate graph, verify its operations and tensor properties, and better understand the model preparation process.

## Inspect the generated TOSA artifact

The TOSA artifact was generated during the VGF conversion step and saved in the `executorch-model/` directory.

Return to Model Explorer. If it is no longer running, launch it again using:

```bash
model-explorer --extensions=tosa_adapter_model_explorer,pte_adapter_model_explorer
```

The TOSA artifact was loaded in the previous step. Use the graph selector in the top toolbar to select `output_tag0_TOSA-1.0+FP+INT+int4+int16.tosa` → `main`.

If Model Explorer was restarted, reload the TOSA artifact from the `executorch-model/` directory before selecting the graph.

Expand the `main` layer to display the operations in the TOSA representation.

Verify that the graph contains the expected sequence:

**GraphInputs → ADD → SIGMOID → GraphOutputs**

The `ADD` operation combines the two input tensors, and `SIGMOID` applies the activation function to the result. This confirms that the expected operations are present in the intermediate TOSA representation.

![TOSA graph showing ADD and SIGMOID operations#center](images/model-explorer-tosa.webp "TOSA graph in Model Explorer")

### Inspect tensor properties

Select the `ADD` operation in the TOSA graph and examine the **Node Info** panel on the right.

Verify that both input tensors, `x` and `y`, have shape `[1, 1, 1, 1]` and data type `FP32`. The output tensor, `tosa_add_default`, should have the same shape and data type.

This confirms that the tensor shapes and data types are preserved during lowering from the exported PyTorch model to TOSA.

![TOSA ADD operation showing input and output tensor shapes and data types#center](images/model-explorer-tosa-tensors.webp "TOSA tensor properties in Model Explorer")

## What you've accomplished

You've completed the ahead-of-time model preparation workflow using ExecuTorch and the Arm ML SDK for Vulkan.

Starting with a simple PyTorch `AddSigmoid` model, you've:

- Exported the model using PyTorch.
- Lowered the model to the TOSA intermediate representation.
- Converted TOSA to VGF using the Arm ML SDK Model Converter.
- Generated a serialized ExecuTorch `.pte` program containing the VGF data.
- Inspected the generated VGF, `.pte`, and TOSA artifacts using Model Explorer.

You've also learned how TOSA provides a common intermediate representation that simplifies model preparation across different ML frameworks and hardware backends.

The generated artifacts can now be used for integration with a compatible runtime environment. Runtime execution and validation are outside the scope of this Learning Path.

