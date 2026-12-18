---
title: (Optional) Investigate LayerNorm sensitivity in DeiT-Tiny
description: Apply the quantization analysis workflow to DeiT-Tiny on ImageNet-1K and compare local SNR with held-out Top-1 classification accuracy.
weight: 8
layout: "learningpathall"
---

## Prepare DeiT-Tiny and ImageNet-1K

{{% notice Note %}}
This optional workflow involves completing the same steps with a real image classifier. This involves using `.tar` files from the [ImageNet-1K WebDataset on Hugging Face](https://huggingface.co/datasets/timm/imagenet-1k-wds). If you don't want to download the files, you can review the screenshots and held-out accuracy results without running the commands.
{{% /notice %}}

DeiT-Tiny is an image classifier that uses a sequence of transformer blocks. Each block contains two layer normalization (LayerNorm) modules, `norm1` and `norm2`. You'll test four of these modules.

### Add the DeiT-Tiny examples

ExecuTorch `v1.6.0` includes the two-layer example but omits the DeiT-Tiny scripts. The following commands leave your checkout on `v1.6.0` and preserve existing files. From the ExecuTorch repository root, fetch the two scripts and their shared Python modules from a specific upstream commit:

```bash
git fetch --depth 1 origin 7cd0becb676ed945ad65ed5ae567383ad94a2862
git archive FETCH_HEAD \
  examples/arm/vgf_quantization_sensitivity_deit_tiny_visualize.py \
  examples/arm/vgf_quantization_sensitivity_deit_tiny.py \
  examples/arm/deit_tiny_quantization | tar -x --skip-old-files
```

The DeiT-Tiny scripts need a newer sensitivity analyzer. It assesses the graph on a small sample and measures classification accuracy on a larger set. The two-layer example continues to use the analyzer from ExecuTorch `v1.6.0`. Copy the newer analyzer from the same commit and update the DeiT-Tiny example to import it locally:

```bash
git show 7cd0becb676ed945ad65ed5ae567383ad94a2862:backends/arm/vgf/quantization_sensitivity.py \
  > examples/arm/deit_tiny_quantization/quantization_sensitivity.py
sed -i 's/^from executorch\.backends\.arm\.vgf\.quantization_sensitivity import /from .quantization_sensitivity import /' \
  examples/arm/deit_tiny_quantization/sensitivity.py
```

With `.venv` active, install the model and dataset libraries. For the CPU build of PyTorch 2.15.0, install the matching CPU build of TorchVision to avoid the error `operator torchvision::nms does not exist`:

```bash
python -m pip install timm datasets pillow
python -m pip install --no-deps --index-url https://download.pytorch.org/whl/cpu 'torchvision==0.29.2+cpu'
```

Check the optional environment before downloading ImageNet files:

```bash
python - <<'PY'
import datasets
import timm
import torch
import torchvision

assert torch.__version__.startswith("2.15.0")
assert torchvision.__version__.startswith("0.29.2")
print("PyTorch", torch.__version__)
print("TorchVision", torchvision.__version__)
print("timm", timm.__version__)
print("datasets", datasets.__version__)
PY
hf --version
df -h "$HOME"
```

Confirm that every import succeeds and the PyTorch and TorchVision versions match the pinned ExecuTorch release. Check that the Hugging Face command-line interface (CLI) prints a version. Confirm that the home filesystem has enough free space for the three ImageNet `.tar` files. This exercise requires substantially more storage than the 5 GB core Learning Path workflow.

### Download the ImageNet samples

After accepting the dataset terms on Hugging Face, sign in with the Hugging Face CLI to download files from the repository:

```bash
hf auth login
```

The training filename uses four digits, and the validation filenames use two. Download one training file for the 256 calibration images and two validation files for the 1,024-image sensitivity comparison:

```bash
export IMAGENET_DIR="$HOME/datasets/imagenet-small"
hf download timm/imagenet-1k-wds \
  imagenet1k-train-0000.tar \
  imagenet1k-validation-00.tar \
  imagenet1k-validation-01.tar \
  --repo-type dataset \
  --local-dir "$IMAGENET_DIR"
```

Keep the `.tar` files intact. The scripts read images directly from the archives. Check that all three files are present:

```bash
ls -lh "$IMAGENET_DIR"/imagenet1k-train-0000.tar \
  "$IMAGENET_DIR"/imagenet1k-validation-00.tar \
  "$IMAGENET_DIR"/imagenet1k-validation-01.tar
```

## Inspect a transformer block

The first run downloads the pretrained weights. Start with eight validation images to limit the memory that's needed to capture intermediate tensors:

```bash
python -m examples.arm.vgf_quantization_sensitivity_deit_tiny_visualize \
  --imagenet-dir "$IMAGENET_DIR" \
  --calibration-samples 256 \
  --assessment-samples 8
```

Calibration can take several minutes on a CPU. The script reports progress every 64 images. After calibration, it assesses the graph and starts Model Explorer. The following excerpt shows the key messages:

```output
Loading pretrained DeiT-Tiny ...
...
Exporting FP32 graph ...

Building and calibrating all-INT8 PT2E graph ...
    calibrated 64/256
    calibrated 128/256
    calibrated 192/256
    calibrated 256/256

Assessing graph-wide FP32-vs-INT8 error on 8 validation samples ...

Launching Model Explorer ...
...
Starting Model Explorer server at:
http://localhost:8080/?data=...

Press Ctrl+C to stop.
```

If you run the script on a remote machine, use the [Model Explorer port forwarding instructions](/learning-paths/mobile-graphics-and-gaming/quantization-sensitivity-vgf/visualize-quantization-error/#open-the-assessment-in-model-explorer). Open the full URL that's printed by this run.

Locate regions with low signal-to-noise ratio (SNR) by selecting **SNR (dB)** in Model Explorer and expanding the transformer blocks.

![DeiT-Tiny graph with the SNR overlay enabled. Red groups show where the INT8 activations differ most relative to the FP32 signal.#center](images/deit-graph.webp "DeiT-Tiny in Model Explorer")

Expand `blocks.6` and compare `norm1` with `norm2`. Repeat the comparison in `blocks.3`. Record which of the four modules has the lowest SNR.

![Expanded transformer block with per-operation error measurements. Compare the normalization operations with adjacent operations to trace where SNR falls.#center](images/deit-block.webp "Inspect individual operations in a transformer block")

Stop the visualization server with **Ctrl+C** before running the sensitivity analysis.

## Test four LayerNorm modules independently

Keep the graph assessment at eight images. Use 1,024 validation images to measure changes in the final class scores, or logits, and classification accuracy:

```bash
python -m examples.arm.vgf_quantization_sensitivity_deit_tiny \
  --imagenet-dir "$IMAGENET_DIR" \
  --calibration-samples 256 \
  --assessment-samples 1024 \
  --graph-assessment-samples 8 \
  --module blocks.3.norm1 \
  --module blocks.3.norm2 \
  --module blocks.6.norm1 \
  --module blocks.6.norm2 \
  --report-json deit-sensitivity.json
```

Open `deit-sensitivity.json` and compare the changes in logit SNR and Top-1 accuracy. Top-1 accuracy is the percentage of images for which the highest-scoring class matches the label.

## Compare your ranking with the example

The following results come from one ImageNet subset:

![Of four LayerNorm modules, blocks.6.norm1 has the lowest local SNR, but keeping blocks.3.norm1 in FP32 improves output SNR and accuracy the most.#center](images/sensitivity.webp "Local error and the effect of keeping one module in FP32")

Your ranking can change with the images that you use.

In this run, `blocks.6.norm1` had the lowest local SNR at 3.721 dB. Keeping it in FP32 improved Top-1 accuracy by 0.98 percentage points. Keeping `blocks.3.norm1` in FP32 gave the largest improvement, 1.27 percentage points. This is despite its local SNR being the highest of the four.

## Check accuracy on held-out images

Consider two mixed-precision choices for DeiT-Tiny. You can either keep only the two most promising modules in FP32, or keep every LayerNorm module in FP32.

To identify all the LayerNorm modules in a PyTorch model, use `named_modules()`. The following example shows where to apply the exclusions after setting the global INT8 configuration and before preparing the graph for calibration:

```python
for name, module in model.named_modules():
    if isinstance(module, torch.nn.LayerNorm):
        quantizer.set_module_name(name, None)
```

The following results come from a separate evaluation of 2,048 ImageNet validation images reserved before selecting candidates:

| DeiT-Tiny configuration | Final-logit SNR | Top-1 accuracy |
| --- | ---: | ---: |
| FP32 reference | Reference | 71.729% |
| INT8 baseline | 4.916 dB | 68.701% |
| Keep `blocks.3.norm1` and `blocks.6.norm1` in FP32 | 5.448 dB | 68.408% |
| Keep all LayerNorm modules in FP32 | 10.798 dB | 71.387% | 

![Accuracy differences relative to INT8. The confidence interval crosses zero for two modules and stays positive when all LayerNorm modules use FP32.#center](images/accuracy.webp "Top-1 accuracy on 2,048 held-out images")

The earlier sensitivity command tests individual modules. It doesn't generate this table.

Keeping two modules in FP32 improved logit SNR, but the accuracy difference was too small to establish a gain or loss. Even when scores move closer to the reference, the two highest scores can change order.

Keeping all LayerNorm modules in FP32 improved accuracy by 2.686 percentage points. That recovered about 89% of the 3.028 percentage points that were lost to INT8 quantization on this subset.

## What you've accomplished 

You've applied the quantization analysis workflow to DeiT-Tiny. You've seen why improving numerical agreement (SNR) doesn't guarantee higher classification accuracy without a held-out evaluation.
