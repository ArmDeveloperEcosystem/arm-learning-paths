---
title: Overall workflow
weight: 2

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Check your phone

Enable Developer options and USB debugging on your phone. Connect it to your host over USB, accept the debugging prompt, and list the connected devices.

```bash
adb devices -l
```

Find your phone's serial number on a line with the status `device`. Replace `YOUR_DEVICE_SERIAL` in the following command to check the Vulkan ML extensions exposed by its driver.

```bash
serial=YOUR_DEVICE_SERIAL
adb -s "$serial" shell cmd gpu vkjson |
  grep -E '"extensionName".*"VK_ARM_(tensors|data_graph|data_graph_instruction_set_tosa)"'
```

The tested phone reports `VK_ARM_tensors`, `VK_ARM_data_graph`, and `VK_ARM_data_graph_instruction_set_tosa`.

## Overall workflow

1. Define an INT8 MatMul graph in TOSA and convert it to VGF.
2. Generate two NumPy files with the input matrices.
3. Build an Android command-line program with the Scenario Runner C++ library. The program loads the VGF and submits the graph to Vulkan.
4. Run the program on your phone and verify the INT32 result on your host.

## What is Arm Mali GPU NX?
[Mali G2-Ultra NX](https://www.arm.com/products/silicon-ip-multimedia/gpu/mali-g2-ultra-nx) integrates dedicated neural accelerators (NX) into the GPU and shares its memory system, caches, and control structures with the shader cores. This lets neural workloads use graphics data within the same GPU pipeline, reducing data movement and external memory traffic. For developers, it makes techniques such as neural upscaling, frame generation, and denoising more practical within a mobile device’s bandwidth and power limits.

NX also supports non-graphics AI workloads. In this Learning Path, you'll run a single matrix multiplication (MatMul) on NX as a standalone example.

<div style="max-width: 640px; margin-inline: auto;">

![The Neural Accelerator and Execution Engine share the memory system and control structures within a Mali G2-Ultra NX shader core.#center](mali-g2-ultra-nx-architecture.png)

</div>

For more details, you can check out this page: [Link](https://newsroom.arm.com/blog/arm-mali-g2-ultra-nx-ai-native-mobile-graphics)
