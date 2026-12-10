---
title: Construct the MatMul application with Scenario Runner
description: Create a C++ application with Scenario Runner to load a VGF graph, bind its tensors, submit it through Vulkan, and save the output.
weight: 6

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Understand the C++ application

You'll save a [C++ application](/learning-paths/mobile-graphics-and-gaming/nx-101/4-run-the-vfg-through-vulkan/#save-the-full-source-code) as `main.cpp` in the `nx-101` project directory. The application uses the [Scenario Runner C++ library](https://github.com/arm/ai-ml-sdk-scenario-runner) to set up Vulkan, load the Vulkan Graph Format (VGF) model, and run the graph.

The C++ application defines resource setup, graph bindings, dispatch, and output readback as follows:

### Execution context

The following section of the application creates a Vulkan compute context, a resource manager, and a graph executor:

```cpp
ScenarioOptions options;
Context ctx(options, FamilyQueue::Compute);
DataManager data;
Compute graph(ctx);
```

These classes are declared in `scenario.hpp`.

The objects have the following responsibilities:

| Class | Role |
|---|---|
| `Context` | Sets up and holds the Vulkan device environment. This includes instance, device, and selected queue family. The phone driver is the underlying runtime. |
| `DataManager` | Keeps input and output tensors, buffers, images, and the VGF view of the data graph by ID. |
| `Compute` | Creates the graph pipeline and session, binds resources, records commands, submits them, and handles synchronization. |

`DataManager` holds the graph description through the VGF view. `Compute` prepares and runs the graph.

### Tensor creation and population

The application creates two input tensors and one output tensor with the `(1, 2, 2)` shape from the graph. `eR8Sint` represents the signed INT8 inputs. `eR32Sint` represents the INT32 result. Only the inputs are populated from files because the graph writes the output.

`setup` creates the Vulkan tensor handle, and `allocateMemory` allocates and binds its storage. `fillFromDescription` reads the corresponding NumPy file from `argv[2]` or `argv[3]` and uploads the input:

```cpp
const char *names[] = {"a", "b", "result"};
for (int i = 0; i < 3; ++i) {
    TensorInfo info;
    info.debugName = names[i];
    info.shape = {1, 2, 2};
    info.format = i == 2 ? vk::Format::eR32Sint : vk::Format::eR8Sint;

    data.createTensor(Guid(names[i]), info);
    auto &tensor = data.getTensorMut(Guid(names[i]));
    tensor.setup(ctx);
    tensor.allocateMemory(ctx);
    if (i < 2) {
        TensorDesc input(Guid(names[i]), names[i], info.shape, ShaderAccessType::ReadOnly);
        input.src = argv[i + 2];
        tensor.fillFromDescription(ctx, input);
    }
}
```

### VGF view

The VGF view loads the `matmul.vgf` file from `argv[1]`. It exposes the graph information that's needed to bind tensors and create the Vulkan pipeline:

```cpp
data.createVgfView(Guid("matmul"), argv[1]);
const auto &vgf = data.getVgfView(Guid("matmul"));
```

### Tensor graph binding

The application connects the input tensors `a` and `b` and the output tensor `result` to descriptor set 0. It uses bindings 0, 1, and 2, respectively. These slots need to match the VGF graph metadata. `std::nullopt` leaves the optional level-of-detail value unspecified, and `resolveBindings` resolves the mapping for segment 0:

```cpp
const std::vector<TypedBinding> tensors = {
    {0, 0, Guid("a"), std::nullopt, vk::DescriptorType::eTensorARM},
    {0, 1, Guid("b"), std::nullopt, vk::DescriptorType::eTensorARM},
    {0, 2, Guid("result"), std::nullopt, vk::DescriptorType::eTensorARM},
};
auto bindings = vgf.resolveBindings(0, data, tensors);
```

### Pipeline creation and graph submission

The application creates the pipeline and session for VGF segment 0. The `false` argument disables optional neural statistics collection. It records one dispatch with implicit barriers enabled, then submits the dispatch and waits for its fence before accessing the result:

```cpp
graph.createPipeline(Compute::PipelineCreateArguments{"matmul", bindings, nullptr}, 0, vgf, data, false, {});

graph.registerPipelineFenced(data, bindings, nullptr, 0, true);
graph.submitAndWaitOnFence();
```

### Result storage

The application downloads the output tensor and writes it to the NumPy file named by `argv[4]`. Waiting for the fence ensures that graph execution finishes before this readback:

```cpp
data.getTensor(Guid("result")).store(ctx, argv[4]);
```

### Save the full source code

Save the complete application as `main.cpp`:

```cpp
#include "scenario.hpp"

#include <iostream>
#include <optional>
#include <stdexcept>
#include <vector>

using namespace mlsdk::scenariorunner;

int main(int argc, char **argv) {
    if (argc != 5) {
        std::cerr << "usage: nx-101 matmul.vgf input_a.npy input_b.npy output.npy\n";
        return 2;
    }

    try {
        ScenarioOptions options;
        Context ctx(options, FamilyQueue::Compute);
        DataManager data;
        Compute graph(ctx);

        const char *names[] = {"a", "b", "result"};
        for (int i = 0; i < 3; ++i) {
            TensorInfo info;
            info.debugName = names[i];
            info.shape = {1, 2, 2};
            info.format = i == 2 ? vk::Format::eR32Sint : vk::Format::eR8Sint;

            data.createTensor(Guid(names[i]), info);
            auto &tensor = data.getTensorMut(Guid(names[i]));
            tensor.setup(ctx);
            tensor.allocateMemory(ctx);
            if (i < 2) {
                TensorDesc input(Guid(names[i]), names[i], info.shape, ShaderAccessType::ReadOnly);
                input.src = argv[i + 2];
                tensor.fillFromDescription(ctx, input);
            }
        }

        data.createVgfView(Guid("matmul"), argv[1]);
        const auto &vgf = data.getVgfView(Guid("matmul"));

        if (vgf.getNumSegments() != 1 || vgf.getSegmentType(0) != ModuleType::GRAPH)
            throw std::runtime_error("expected one VGF graph segment");

        const std::vector<TypedBinding> tensors = {
            {0, 0, Guid("a"), std::nullopt, vk::DescriptorType::eTensorARM},
            {0, 1, Guid("b"), std::nullopt, vk::DescriptorType::eTensorARM},
            {0, 2, Guid("result"), std::nullopt, vk::DescriptorType::eTensorARM},
        };
        auto bindings = vgf.resolveBindings(0, data, tensors);

        graph.createPipeline(Compute::PipelineCreateArguments{"matmul", bindings, nullptr}, 0, vgf, data, false, {});

        graph.registerPipelineFenced(data, bindings, nullptr, 0, true);
        graph.submitAndWaitOnFence();

        data.getTensor(Guid("result")).store(ctx, argv[4]);
        std::cout << "Wrote " << argv[4] << '\n';
        return 0;
    } catch (const std::exception &error) {
        std::cerr << "nx-101: " << error.what() << '\n';
        return 1;
    }
}
```

The application accepts the VGF file, the two input files, and the output file as arguments. It rejects graphs that don't contain exactly one native data-graph segment. The application reports setup or execution exceptions on standard error.

## What you've accomplished and what's next

You've saved the application and learned how it defines resource setup, graph bindings, dispatch, and output readback.

Next, you'll fetch the pinned libraries and cross-compile the application for Android.
