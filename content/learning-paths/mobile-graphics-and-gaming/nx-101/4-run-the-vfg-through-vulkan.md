---
title: Construct the MatMul application with Scenario Runner
weight: 5

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Prepare the C++ program

Save the [full C++ example](#full-source-code) as `main.cpp` in the `nx-101` project directory. The example uses the [Scenario Runner C++ library](https://github.com/arm/ai-ml-sdk-scenario-runner) to set up Vulkan, load the VGF model, and run the graph.

## Walk through the program

### Create Context, DataManager, and Compute

```cpp {{ line_numbers = "true" line_start = "23" }}
        // Below are all included from "scenario.hpp"
        ScenarioOptions options; // Default Scenario Runner runtime settings.
        Context ctx(options, FamilyQueue::Compute); // Vulkan instance/device and compute queue family.
        DataManager data; // Owns the named tensors and the VGF view.
        Compute graph(ctx); // Records and submits graph commands on ctx's device.
```

Notes:
| Class | Role |
|---|---|
| Context | Sets up and holds the Vulkan device environment: instance, device, and selected queue family. The phone’s driver is the underlying runtime. |
| DataManager | Keeps resources by ID: input and output tensors, buffers, images, and the VGF view of the data graph. |
| Compute | Creates the graph pipeline and session, binds resources, records commands, submits them, and handles synchronization. |

So DataManager holds the graph description through the VGF view; Compute prepares and runs the graph.

### Tensor Construction
Tensor Construction creates the two input tensors and the output tensor for MatMul, then loads the input data from NumPy files.
```cpp {{ line_numbers = "true" line_start = "28" }}
        // Create A, B, and the result. The VGF expects these three shapes/types.
        const char *names[] = {"a", "b", "result"};
        for (int i = 0; i < 3; ++i) {
            TensorInfo info; // Description used to create a Vulkan tensor.
            info.debugName = names[i]; // Human-readable name for diagnostics.
            info.shape = {1, 2, 2}; // Batch 1, two rows, two columns.
            info.format = i == 2 ? vk::Format::eR32Sint : vk::Format::eR8Sint;
            // i=0,1: signed int8 inputs; i=2: signed int32 result.
            data.createTensor(Guid(names[i]), info); // Register by Scenario Runner ID.
            auto &tensor = data.getTensorMut(Guid(names[i])); // Reference to that tensor. Mut stands for mutable
            tensor.setup(ctx); // Create the VkTensorARM handle and get memory requirements.
            tensor.allocateMemory(ctx); // Allocate/bind device memory and create its tensor view.
            if (i < 2) { // Only A and B have initial data; the graph writes result.
                TensorDesc input(Guid(names[i]), names[i], info.shape, ShaderAccessType::ReadOnly);
                input.src = argv[i + 2]; // i=0 -> argv[2] (A); i=1 -> argv[3] (B).
                tensor.fillFromDescription(ctx, input); // Parse .npy and upload to the tensor.
            }
        }
```

### VGF View Construction
VGF View Construction loads the **matmul.vgf** file and exposes the graph information needed to bind tensors and create the Vulkan pipeline.
```cpp {{ line_numbers = "true" line_start = "47" }}
        data.createVgfView(Guid("matmul"), argv[1]); // Read the compiled VGF file.
        const auto &vgf = data.getVgfView(Guid("matmul")); // Reference, not a copy.
```

### Bindings
Bindings maps the input tensors `a` and `b` and the output tensor `result` to their corresponding slots in the VGF graph.
```cpp {{ line_numbers = "true" line_start = "53" }}
        // Map the VGF descriptor set 0, slots 0/1/2, to our named tensors.
        // std::nullopt means no optional level-of-detail value is supplied.
        const std::vector<TypedBinding> tensors = {
            {0, 0, Guid("a"), std::nullopt, vk::DescriptorType::eTensorARM},      // Input A.
            {0, 1, Guid("b"), std::nullopt, vk::DescriptorType::eTensorARM},      // Input B.
            {0, 2, Guid("result"), std::nullopt, vk::DescriptorType::eTensorARM}, // Output.
        };
        auto bindings = vgf.resolveBindings(0 /*segmentIndex*/, data, tensors); // Validate and complete the mapping.
```

### Create Pipeline and then Submit

```cpp {{ line_numbers = "true" line_start = "61" }}
        // Build the Vulkan data-graph pipeline/session from VGF segment 0.
        // false disables optional neural statistics; {} uses its default mode.
        graph.createPipeline(Compute::PipelineCreateArguments{"matmul", bindings, /*pipelineCache*/nullptr}, 0, vgf, data, false, {});
        // Record one graph dispatch. true asks the library for implicit barriers.
        graph.registerPipelineFenced(data, bindings, nullptr, 0, true);
        graph.submitAndWaitOnFence(); // Submit to Vulkan and wait for completion.
```

### Get the result
```cpp {{ line_numbers = "true" line_start = "68" }}
data.getTensor(Guid("result")).store(ctx, argv[4]); // Download and write .npy.
```

## Full Source Code

<details>
<summary>Show full C++ source</summary>

```cpp {{ line_numbers = "true" }}
// Run one INT8 MatMul graph with the Scenario Runner C++ library.
// Lines beginning with // are comments: they explain the code and are ignored by C++.
#include "scenario.hpp" // Context, DataManager, Compute, and ScenarioOptions.

#include <iostream>  // std::cout and std::cerr.
#include <optional>  // std::nullopt in the tensor bindings.
#include <stdexcept> // std::runtime_error and std::exception.
#include <vector>    // std::vector of tensor bindings.

// Let us write Context instead of mlsdk::scenariorunner::Context below.
// This changes name lookup only; it does not create an object or run code.
using namespace mlsdk::scenariorunner;

// The OS calls main. argc counts all arguments, including the program name.
// argv[0] is the program; argv[1..4] are VGF, A.npy, B.npy, and output.npy.
int main(int argc, char **argv) {
    if (argc != 5) {
        std::cerr << "usage: nx-101 matmul.vgf input_a.npy input_b.npy output.npy\n";
        return 2; // Invalid command line.
    }

    try { // Report library or Vulkan errors in the catch block below.
        ScenarioOptions options; // Default Scenario Runner runtime settings.
        Context ctx(options, FamilyQueue::Compute); // Vulkan instance/device and compute queue family.
        DataManager data; // Owns the named tensors and the VGF view.
        Compute graph(ctx); // Records and submits graph commands on ctx's device.

        // Create A, B, and the result. The VGF expects these three shapes/types.
        const char *names[] = {"a", "b", "result"};
        for (int i = 0; i < 3; ++i) {
            TensorInfo info; // Description used to create a Vulkan tensor.
            info.debugName = names[i]; // Human-readable name for diagnostics.
            info.shape = {1, 2, 2}; // Batch 1, two rows, two columns.
            info.format = i == 2 ? vk::Format::eR32Sint : vk::Format::eR8Sint;
            // i=0,1: signed int8 inputs; i=2: signed int32 result.
            data.createTensor(Guid(names[i]), info); // Register by Scenario Runner ID.
            auto &tensor = data.getTensorMut(Guid(names[i])); // Reference to that tensor.
            tensor.setup(ctx); // Create the VkTensorARM handle and get memory requirements.
            tensor.allocateMemory(ctx); // Allocate/bind device memory and create its tensor view.
            if (i < 2) { // Only A and B have initial data; the graph writes result.
                TensorDesc input(Guid(names[i]), names[i], info.shape, ShaderAccessType::ReadOnly);
                input.src = argv[i + 2]; // i=0 -> argv[2] (A); i=1 -> argv[3] (B).
                tensor.fillFromDescription(ctx, input); // Parse .npy and upload to the tensor.
            }
        }

        data.createVgfView(Guid("matmul"), argv[1]); // Read the compiled VGF file.
        const auto &vgf = data.getVgfView(Guid("matmul")); // Reference, not a copy.
        // This demo supports exactly one native data-graph segment.
        if (vgf.getNumSegments() != 1 || vgf.getSegmentType(0) != ModuleType::GRAPH)
            throw std::runtime_error("expected one VGF graph segment");

        // Map the VGF descriptor set 0, slots 0/1/2, to our named tensors.
        // std::nullopt means no optional level-of-detail value is supplied.
        const std::vector<TypedBinding> tensors = {
            {0, 0, Guid("a"), std::nullopt, vk::DescriptorType::eTensorARM},      // Input A.
            {0, 1, Guid("b"), std::nullopt, vk::DescriptorType::eTensorARM},      // Input B.
            {0, 2, Guid("result"), std::nullopt, vk::DescriptorType::eTensorARM}, // Output.
        };
        auto bindings = vgf.resolveBindings(0, data, tensors); // Validate and complete the mapping.
        // Build the Vulkan data-graph pipeline/session from VGF segment 0.
        // false disables optional neural statistics; {} uses its default mode.
        graph.createPipeline(Compute::PipelineCreateArguments{"matmul", bindings, nullptr}, 0, vgf, data, false, {});
        // Record one graph dispatch. true asks the library for implicit barriers.
        graph.registerPipelineFenced(data, bindings, nullptr, 0, true);
        graph.submitAndWaitOnFence(); // Submit to Vulkan and wait for completion.

        data.getTensor(Guid("result")).store(ctx, argv[4]); // Download and write .npy.
        std::cout << "Wrote " << argv[4] << '\n';
        return 0; // Success.
    } catch (const std::exception &error) {
        std::cerr << "nx-101: " << error.what() << '\n';
        return 1; // Setup, Vulkan, file, or execution failure.
    }
}

```

</details>