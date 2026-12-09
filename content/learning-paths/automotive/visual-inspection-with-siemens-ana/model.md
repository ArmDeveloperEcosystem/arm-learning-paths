---
title: Download the Arm-optimized model and vision projector
description: Prepare the Arm Zena CSS guest for inference by downloading the Qwen3.5-2B model and vision projector and verifying their checksums.
weight: 3
layout: learningpathall
---

## Download the Qwen model and vision projector

For gear inspection, use the [Arm CPU-optimized Qwen3.5-2B model](https://developer.arm.com/ai/models/hugging-face/Arm/qwen3-5-2b-q4-k-m-ggml-llama-cpp-vivo-x300/qwen3.5-2b-q4_k_m-gguf). Arm quantized the model to Q4_K_M GGUF for inference with llama.cpp on Arm CPUs. You'll run the model on the Zena virtual system-on-chip (vSoC) with its matching vision projector. The projector converts gear images into model input.

Arm AI Portal model cards help you compare throughput, memory use, and accuracy on tested hardware. The portal reports text-generation measurements for this model on a vivo X300.

This model is available under the Apache-2.0 license. For more information, see the [Qwen3.5-2B model card](https://huggingface.co/Arm/qwen3-5-2b-q4-k-m-ggml-llama-cpp-vivo-x300/blob/ef3036fe7fd026eb7b39493d950948d3c1caf19e/README.md).

Download both files in the Zena dashboard terminal:

```bash
model_dir=/root/qwen/models/arm-qwen3.5-2b
base=https://huggingface.co/Arm/qwen3-5-2b-q4-k-m-ggml-llama-cpp-vivo-x300/resolve/ef3036fe7fd026eb7b39493d950948d3c1caf19e

mkdir -p "$model_dir" &&
wget -c -P "$model_dir" "$base/Qwen__Qwen3.5-2B_llamacpp_optimized.gguf" &&
wget -c -P "$model_dir" "$base/mmproj-Qwen__Qwen3.5-2B_llamacpp_optimized.gguf"
```

Keep their filenames and directory so that the launcher can find them. You can rerun the commands to resume an interrupted download.

## Verify the downloads

Check both files against their SHA-256 checksums.

```bash
cd /root/qwen/models/arm-qwen3.5-2b
sha256sum -c <<'CHECKSUMS'
7c16a9ddfc8ad0928998a29691c49a7b882e512c6b4aad52bd6a344a7bc4f1ca  Qwen__Qwen3.5-2B_llamacpp_optimized.gguf
7a2220f894239140fa054dcee25f65759d9b9850fab932eaa13674d8c513169e  mmproj-Qwen__Qwen3.5-2B_llamacpp_optimized.gguf
CHECKSUMS
```

Both lines should end in `OK`.

## What you've accomplished and what's next

You've downloaded the Qwen model and vision projector, and verified both files.

Next, you'll build the inspection application.
