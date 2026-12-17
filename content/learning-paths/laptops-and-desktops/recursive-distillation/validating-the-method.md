---
title: Validating the Method
description: Measure held-out text loss and image-conditioned answers before replacing a quantized Qwen3-VL-2B model.
weight: 2
layout: "learningpathall"
---

## Set a gate before changing the model

The original 3-bit Qwen3-VL-2B checkpoint uses about 205 MiB less cache space than the 4-bit checkpoint, but its held-out text perplexity was 30.386 instead of 13.468. A smaller file is useful only if the model still performs the tasks you need. In this example, check text and image input separately before changing the application model.

The recorded run used 11 `arm-bricks/docs/howto` Markdown files for training and held out 14 `arm-bricks/docs/design` files. Every text score used the same 64 windows of 512 tokens. The model revisions, training-source hash, and raw image answers are in the [validation record](https://github.com/inspiredlabs/recursive-distillation/blob/main/docs/VALIDATION.md).

| Check | Uncut control | Required result |
| --- | --- | --- |
| Text | Previous 3-bit adapter: 16.485 perplexity | At most 15.55, set before training |
| Image | Same 3-bit adapter on eight paired images | Compare with the control and 4-bit teacher; no image gate was predeclared |
| Application | Existing model selection | Adapter loads and completes a text reply |

Perplexity measures text prediction; lower is better. It cannot tell you whether the vision tower reads an image correctly.

## Prepare the checkpoints

Clone the [example repository](https://github.com/inspiredlabs/recursive-distillation), create a Python environment, and install the text and vision inference packages:

```sh
git clone https://github.com/inspiredlabs/recursive-distillation.git
cd recursive-distillation
python3 -m venv .venv
source .venv/bin/activate
python -m pip install mlx mlx-lm 'mlx-vlm==0.8.5' huggingface_hub
```

Download the pinned 4-bit and 3-bit checkpoints once. Their weights stay in the Hugging Face cache, outside Git. After this step, the example evaluations can run offline.

```sh
python - <<'PY'
from huggingface_hub import snapshot_download
snapshot_download("mlx-community/Qwen3-VL-2B-Instruct-4bit", revision="9c4f5209e57b31f4b9dfba735de3fb983739c9cc")
snapshot_download("mlx-community/Qwen3-VL-2B-Instruct-3bit", revision="8446e78c2ba4b453491e7507ea1cafd5cd678707")
PY
```

The pinned base caches occupied 1,755,920 KiB (1.675 GiB) and 1,545,920 KiB (1.474 GiB) on the test Mac. An earlier, separately reported generation benchmark gave 236 versus 273 tokens/s and peak inference memory of 1.07 versus 0.86 GB. Its raw log and workload settings were not retained, so those speed and memory figures are indicative; they are not measurements of the trained adapters.

## Measure text quality on a holdout

Put training and evaluation Markdown files in **different** directories. Keep the evaluation files untouched while you train. Run the same scorer on both cached bases:

```sh
HF_HUB_OFFLINE=1 python scripts/eval_perplexity.py \
  --heldout-dir /path/to/heldout --windows 64 --seq 512
```

On the recorded 14-file holdout, the unmodified 4-bit model scored **13.468** and the unmodified 3-bit model **30.386**. Your files may give different scores; retain your own control before training.

The recorded 8-bit-to-4-bit step used an 8-bit teacher with 11.958 perplexity. Two bounded LoRA generations lowered the 4-bit student's score from 13.468 to **12.703**, a **5.68%** reduction. The next step used that improved 4-bit adapter as teacher. A previous 3-bit adapter scored **16.485**; the new 3-bit adapter scored **15.469**, a **6.16%** reduction that passed the predeclared 15.55 gate.

To start your own first 4-bit-to-3-bit generation, write a new adapter under `.cache`. This command does not recreate the recorded final result, which also used prior 4-bit and 3-bit adapters. It checks tokenizer compatibility and refuses to overwrite an output directory.

```sh
python scripts/train_kd.py --train-dir /path/to/train \
  --heldout-dir /path/to/heldout --layers 16 --iters 64 --seq 128 \
  --output "$HOME/.cache/recursive-distillation/3bit-generation-1"
```

Score that adapter against your unchanged control with the same held-out files and window settings:

```sh
HF_HUB_OFFLINE=1 python scripts/eval_perplexity.py \
  --heldout-dir /path/to/heldout --windows 64 --seq 512 \
  --adapter-path "$HOME/.cache/recursive-distillation/3bit-generation-1"
```

## Ask the model about images

The text evaluator and the application's current `mlx_lm` backend do not send images through the vision tower. Use `mlx-vlm` for this separate check. The example script creates eight images in matched pairs: red versus blue, a red square on the left versus right, two printed codes, and two versus four circles. Each pair keeps the prompt fixed while changing the pixels.

Run the image check on your candidate. Replace the adapter path with the directory you trained; omit `--adapter-path` to test the base checkpoint.

```sh
HF_HUB_OFFLINE=1 python scripts/eval_vision.py \
  --model mlx-community/Qwen3-VL-2B-Instruct-3bit \
  --revision 8446e78c2ba4b453491e7507ea1cafd5cd678707 \
  --adapter-path "$HOME/.cache/recursive-distillation/3bit-generation-1" \
  --label 3bit-generation-1
```

The command prints every expected answer, actual reply, image hash, and two scores. **Content** accepts the sole correct choice in a longer sentence; **exact format** requires only the requested word or code. In the recorded run, all variants handled the color, position, and counting pairs, but the 3-bit variants misread `M4` as `N4` and `A7` as `AT`:

| Model | Correct image answers | Exact format |
| --- | ---: | ---: |
| Original 3-bit | 6/8 | 4/8 |
| Previous 3-bit adapter | 6/8 | 4/8 |
| New 3-bit adapter | **6/8** | 5/8 |
| Original 4-bit | 7/8 | 7/8 |
| Improved 4-bit teacher | 8/8 | 8/8 |

The new 3-bit adapter answered image-conditioned questions, but **did not improve image correctness** over its uncut control. Its extra exact-format point was a shorter location reply. The original 4-bit checkpoint read one code correctly; its adapted version read both. Both checkpoints have byte-identical vision-tower weights, so the observed difference is downstream of those unchanged weights, but this small test does not identify a single cause. The image check was added after the text experiment, so it must not be presented as a predeclared acceptance gate. It does not measure performance on photographs or the full application.

### Avoid this footgun!

The tempting mistake was to treat the 3-bit adapter's **6.16% lower text perplexity** as proof that the vision-language model could replace 4-bit. The trainer read Markdown text, called the language model on token IDs, and saved 224 LoRA tensors in language layers 12–27. Neither the teacher nor the student saw an image during training. The 3-bit image score remained **6/8**, with the same `M4` → `N4` and `A7` → `AT` errors as its previous adapter.

The 3-bit and 4-bit checkpoints contain the same 315 vision-tower tensors, byte for byte. This is **not evidence that the ViT was damaged**. The quantized language path still has to turn visual features into answer tokens; a text-only loss does not directly test or optimize that step. The 4-bit text-trained adapter did change one image answer (7/8 → 8/8), so text tuning can affect visual output indirectly, but that change is not a reliable vision-training method. [Qwen3-VL's technical report](https://arxiv.org/abs/2511.21631) describes how ViT features feed the language model.

For a production decision, set separate text and image acceptance thresholds **before** training. Send the same image and question to teacher, uncut student, and candidate through a vision-capable path; train on image-conditioned answers if visual quality is the goal. Keep the 4-bit model until held-out OCR, representative photographs, and the complete application path meet those thresholds.

## Train on image answers

The [Switch-KD paper](https://arxiv.org/html/2604.14629v1) first compares a standard image-conditioned teacher–student path with its proposed visual switch. Here, the 3-bit and 4-bit vision towers have identical weights, so we tested the cheaper language-side path before attempting a trainable vision switch. This is **not** an implementation of Switch-KD or its DBiLD loss.

We generated 64 printed-code images for training and 32 different code combinations for model selection. All questions used the same words; only the image could supply the answer. Starting from the previous 3-bit adapter, we compared 32 steps of gold-answer supervision with 32 steps of image-conditioned teacher distillation. Then we generated a new 32-image confirmation split that had not influenced training or candidate selection.

| Candidate | Model-selection OCR | Text perplexity ↓ |
| --- | ---: | ---: |
| Previous 3-bit adapter | 10/32 | 15.469 |
| Adapted 4-bit teacher | 14/32 | 12.703 from the earlier text run |
| 3-bit image-conditioned KD | 25/32 | 15.506 |
| **3-bit image-supervised adapter** | **29/32** | **15.943** |

The supervised adapter repeated **29/32** on the untouched confirmation set, versus **14/32** for the previous 3-bit adapter. Replacing its images with white frames gave **0/32**. It also read both `M4` and `A7` in the earlier eight-image check, where the text-only 3-bit adapter missed both. The adapted 4-bit teacher's weak 14/32 on the harder OCR set is one reason to compare KD against verified answers rather than assume that teacher probabilities are enough. [The script and raw replies](https://github.com/inspiredlabs/recursive-distillation/blob/main/docs/VISION_PILOT.md) document this bounded pilot.

These codes are synthetic. Text perplexity rose **3.06%** for the strongest OCR adapter, and we have not tested real photographs, documents, or the application's image path. The confirmation run supports an OCR gain on new codes; it does not license a general model swap.

## Keep text quality with replay

We restored the pinned 8-bit checkpoint and checked its answers before using it as a teacher. It read **29/64** training codes and **12/32** model-selection codes exactly. We trained the 3-bit student with correct image answers, adding 8-bit image probabilities only for teacher-correct pairs, and replayed training-set text on every update. A matched control used the same images and text without teacher probabilities.

| 3-bit adapter | OCR selection | OCR confirmation | Held-out text perplexity ↓ |
| --- | ---: | ---: | ---: |
| Previous text adapter | 10/32 | 14/32 | 15.469 |
| Image-only supervised | 29/32 | 29/32 | 15.943 |
| 8-bit teacher + text replay | 29/32 | 28/32 | 14.869 |
| **Correct image answers + text replay** | **29/32** | **29/32** | **14.664** |

The no-teacher control also did better on a separate reference-text corpus, scoring **9.784** perplexity versus **9.968** with the teacher and **10.299** before this follow-up. Both replay adapters failed all 32 OCR questions when given white images and passed the original eight-image content check. The 8-bit teacher was used, but its logits **did not improve this task** over verified answers and text replay. [The follow-up record](https://github.com/inspiredlabs/recursive-distillation/blob/main/docs/VISION_REPLAY.md) retains the exact replies and hashes.

The confirmation images were held out from training but had been evaluated in the previous pilot. This is a useful repeat check, not a fresh blind benchmark. The text corpora also come from one project. Keep the application model unchanged until representative photographs, documents, and the actual image-input path pass separate gates.

## Decide what to keep

The text-only candidate passed its text gate but did not close the original image gap. Image supervision improved synthetic OCR; adding text replay restored text quality. The checked 8-bit teacher did not beat the no-teacher replay control. Keep the 4-bit model for general visual tasks and retain the original checkpoints and previous adapters. Each 3-bit adapter is about 19 MiB and its base remains 1.474 GiB; training did not shrink the base weights. A complete application test and task-representative images are still needed before a runtime switch.

An isolated 8-bit teacher cache used for the earlier step was removed only after the adapted 4-bit student reproduced its score offline, reclaiming 2.4896 GiB. Keep the model revisions, run manifest, and rollback adapter so you can repeat the comparison or restore the previous choice. The [workflow](https://github.com/inspiredlabs/recursive-distillation/blob/main/docs/WORKFLOW.md) shows how to plan a new generation before training.

## What you've learned and what's next

You established text and image controls, trained bounded adapters, and checked whether an 8-bit teacher actually helped. Text-only tuning did not improve OCR; correct image answers plus text replay improved both local measures. Next, test representative photographs and the complete application path with the same uncut control before changing the default model.
