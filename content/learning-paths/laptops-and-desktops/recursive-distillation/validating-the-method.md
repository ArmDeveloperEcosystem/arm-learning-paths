---
title: Validating the Method
description: Compare quantized Qwen3-VL-2B students on held-out text, train bounded MLX LoRA successors, and check the winning adapter in a local application.
weight: 2
layout: "learningpathall"
---

## Establish the control

Choose a stronger teacher and a quantized student with compatible tokenizers. This example used the public `mlx-community/Qwen3-VL-2B-Instruct` 8-bit, 4-bit, and 3-bit MLX checkpoints. Pin each revision before training. Keep the base weights read-only and write LoRA adapters to new directories outside your source repository.

Split the text **before** training. The example trained on 11 `arm-bricks/docs/howto` Markdown files and evaluated on 14 `arm-bricks/docs/design` files. The concatenated training text had SHA-256 `465029fca671da37a153e6dc504fe2345be43f26504af5609643e9b422a33816`. Use the same 64 × 512-token held-out windows for every candidate, and report perplexity as `exp(total_negative_log_likelihood / token_count)`. Lower is better.

The pinned base caches and the unmodified models compare as follows:

| Base checkpoint | Cache size (`du -sk`) | Held-out text perplexity | Generation speed | Peak inference memory |
| --- | ---: | ---: | ---: | ---: |
| 4-bit | 1,755,920 KiB (1.675 GiB) | 13.468 | 236 tokens/s | 1.07 GB |
| 3-bit | 1,545,920 KiB (1.474 GiB) | 30.386 | 273 tokens/s | 0.86 GB |

The 3-bit base cache occupies about 205 MiB less. The perplexities were scored on `arm-bricks/apps/latency_lab/evals/llm_perplexity.py` using the held-out text. The generation speed and inference memory come from a separately reported benchmark whose raw log and workload settings were not retained; treat them as indicative, not reproduced results or measurements of the trained adapters. The perplexity evaluator does not measure generation speed or inference memory. The 3.99 GB figure below is training memory.

Clone the [recursive-distillation example repository](https://github.com/inspiredlabs/recursive-distillation) and create a Python environment with `mlx` and `mlx-lm`. Prepare two different directories of Markdown files. For example, put task instructions in `train/` and design explanations in `heldout/`. Keep the held-out directory untouched during training.

```sh
git clone https://github.com/inspiredlabs/recursive-distillation.git
cd recursive-distillation
python3 -m venv .venv
source .venv/bin/activate
python -m pip install mlx mlx-lm huggingface_hub
```

Download the two pinned checkpoints into the Hugging Face cache. Their base weights stay outside Git. You need network access for this step; subsequent evaluations can run offline.

```sh
python - <<'PY'
from huggingface_hub import snapshot_download
snapshot_download("mlx-community/Qwen3-VL-2B-Instruct-4bit", revision="9c4f5209e57b31f4b9dfba735de3fb983739c9cc")
snapshot_download("mlx-community/Qwen3-VL-2B-Instruct-3bit", revision="8446e78c2ba4b453491e7507ea1cafd5cd678707")
PY
```

Before training, run the portable evaluator on the cached 4-bit and 3-bit checkpoints. Adjust the corpus path to your held-out directory. The command reports both perplexities on exactly the same windows.

```sh
HF_HUB_OFFLINE=1 python scripts/eval_perplexity.py \
  --heldout-dir /path/to/heldout --windows 64 --seq 512
```

The first control measured 8-bit teacher **11.958** and unmodified 4-bit student **13.468**. A rank-8 LoRA on the last 16 transformer layers used 64 training iterations with sequence length 128 and Adam learning rate `1e-5`. The second generation initialized from the first and targeted a 50:50 mix of 8-bit teacher and frozen first-generation student token probabilities. Perplexity fell to **12.841** after generation 1 and **12.703** after generation 2, a **5.68%** improvement over the unmodified 4-bit checkpoint.

To start a bounded 4-bit to 3-bit run with your own text, train a new adapter under `.cache`. The trainer checks tokenizer compatibility, refuses to overwrite an output directory, and records the training-source hash. It does not modify either base checkpoint.

```sh
python scripts/train_kd.py --train-dir /path/to/train \
  --heldout-dir /path/to/heldout --layers 16 --iters 64 --seq 128 \
  --output "$HOME/.cache/recursive-distillation/3bit-generation-1"
```

Score the adapter on the **same** held-out windows. Compare it with the unmodified 3-bit result, then set a numerical gate before trying a successor.

```sh
HF_HUB_OFFLINE=1 python scripts/eval_perplexity.py \
  --heldout-dir /path/to/heldout --windows 64 --seq 512 \
  --adapter-path "$HOME/.cache/recursive-distillation/3bit-generation-1"
```

## Test the next quantization step

Use the existing 3-bit second-generation student (**16.485**) as the uncut control. Before training, set a matching-gain gate: another 5.68% relative reduction requires perplexity **≤15.55**. The teacher is now the improved 4-bit checkpoint with its generation-2 adapter (**12.703**); the 3-bit base and prior adapter remain unchanged.

| New candidate | Teacher : previous-student probabilities | Iterations | Held-out perplexity | Relative gain |
| --- | ---: | ---: | ---: | ---: |
| First follow-up | 50:50 | 64 | 15.732 | 4.57% |
| Stronger-anchor retry | 75:25 | 88 | **15.469** | **6.16%** |

The first follow-up improved quality but missed the predeclared gate. One bounded retry passed. The winning 19 MiB adapter also loaded through the application's MLX backend and returned `READY` on a simple chat prompt. Its training peak was 3.99 GB of MLX memory. This is evidence for the text gate only: the 3-bit result still scores worse than the improved 4-bit teacher, and image input was not tested.

To attempt an anchored successor after you have validated a previous adapter, use `--previous-adapter`. Add `--teacher-adapter` when the teacher itself has a validated adapter. The mixing coefficient `--alpha 0.75` assigns 75% of the target probability to the teacher and 25% to the frozen previous student; it does not mix model weights. The [example workflow](https://github.com/inspiredlabs/recursive-distillation/blob/main/docs/WORKFLOW.md) records the exact command structure.

## Check storage and rollback

Keep the previous adapter, original checkpoints, pinned model revisions, and run manifest. Re-evaluate the chosen adapter **offline** before removing a temporary teacher cache. In the 8-bit to 4-bit run, that offline check still scored 12.703 after the isolated 8-bit cache was deleted, reclaiming 2.4896 GiB. The 4-bit base remained available; the quality improvement itself did not shrink its weights. Do not delete a better-quality model until all tasks that rely on it have passed their own gates.

The [validation record](https://github.com/inspiredlabs/recursive-distillation/blob/main/docs/VALIDATION.md) provides the pinned revisions, original measurements, and limits. Your own corpus may produce different perplexities. Keep your uncut control and acceptance threshold in the run manifest so a later candidate can be judged without moving the goalposts.
