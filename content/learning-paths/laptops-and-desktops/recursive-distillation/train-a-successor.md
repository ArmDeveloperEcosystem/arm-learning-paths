---
title: "Train a successor on your Mac"
description: "Train two LoRA adapters on Apple silicon and test them on the same held-out text and image prompts."
weight: 7
layout: "learningpathall"
---

## Prepare your checkpoints

If you’d like to watch the recursion happen, here’s a smaller exercise. Start with a stock 4-bit teacher and a stock 3-bit student. Train two adapters. Keep everything else fixed and see which answers change.

Start in the [example checkout](/learning-paths/laptops-and-desktops/recursive-distillation/validating-the-method/#try-the-first-question) you used for the first exercise. Check the space first. The two bases alone occupied about 3.15 GiB on our Mac. On an Apple silicon Mac, check that `uname -m` prints `arm64`. Create a Python environment from the root of the example repository and cache the two pinned checkpoints. If you already have those snapshots, you can skip the download block.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install mlx mlx-lm 'mlx-vlm==0.8.5' huggingface_hub pillow
```

```sh
python - <<'PY'
from huggingface_hub import snapshot_download

for bits, revision in [(4, "9c4f5209e57b31f4b9dfba735de3fb983739c9cc"),
                       (3, "8446e78c2ba4b453491e7507ea1cafd5cd678707")]:
    snapshot_download(f"mlx-community/Qwen3-VL-2B-Instruct-{bits}bit",
                      revision=revision)
PY
```

For reference, the [pilot log](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/evidence/vision-pilot-2026-12-17/summary.json) records two environments. Text scoring used MLX 0.32.3 and MLX-LM 0.32.0. Vision training used MLX 0.32.5, MLX-VLM 0.8.5 and Pillow 13.0.0.

## Set up a fair text comparison

Keep the virtual environment active for the following commands. Put training Markdown files directly in one directory and held-out files in another. Keep related versions of a document together. You’ll need at least 8,193 training tokens and 32,769 held-out tokens for this example. Set the two paths below. Choose the largest text regression you’ll tolerate before you see the scores. For example, require the second adapter to beat the first on held-out text and keep every image answer the first got right. The example uses the default Hugging Face cache unless you’ve set `HF_HUB_CACHE` or `HF_HOME`.

```sh
(
  set -eu
  train=/path/to/training
  heldout=/path/to/heldout
  export HF_HUB_OFFLINE=1
  hub=${HF_HUB_CACHE:-${HF_HOME:-$HOME/.cache/huggingface}/hub}
  base="$hub/models--mlx-community--Qwen3-VL-2B-Instruct"
  teacher="$base-4bit/snapshots/9c4f5209e57b31f4b9dfba735de3fb983739c9cc"
  student="$base-3bit/snapshots/8446e78c2ba4b453491e7507ea1cafd5cd678707"
  mkdir -p "$HOME/.cache"
  run=$(mktemp -d "$HOME/.cache/recursive-distillation.XXXXXX")
  echo "Keep this directory for comparison and rollback: $run"

  score_text() {
    python scripts/eval_perplexity.py --heldout-dir "$heldout" \
      --windows 64 --seq 512 "$@"
  }
  train_round() {
    python scripts/train_kd.py --train-dir "$train" --heldout-dir "$heldout" \
      --teacher-path "$teacher" --student-path "$student" \
      --layers 16 --iters 64 --seq 128 --lr 0.00001 "$@"
  }

  python - "$student" "$train" "$heldout" <<'PY'
from pathlib import Path
import hashlib, sys
from mlx_lm.utils import load_tokenizer

tokenizer = load_tokenizer(Path(sys.argv[1]))
seen = set()
for role, folder, minimum in zip(("train", "held-out"), sys.argv[2:], (8193, 32769)):
    docs = sorted(Path(folder).glob("*.md"))
    texts = [p.read_text(errors="ignore") for p in docs]
    fingerprints = {hashlib.sha256(t.encode()).digest() for t in texts}
    if seen & fingerprints:
        raise SystemExit("A document appears in both sets. Move the duplicate before training.")
    seen.update(fingerprints)
    corpus = "\n\n".join(texts)
    count = len(tokenizer.encode(corpus))
    print(role, len(docs), "files", count, "tokens", hashlib.sha256(corpus.encode()).hexdigest())
    if count < minimum:
        raise SystemExit(f"{role} needs at least {minimum} tokens.")
PY

  score_text --models "$teacher" "$student" > "$run/bases.txt"
  cat "$run/bases.txt"
  train_round --output "$run/first"
  train_round --previous-adapter "$run/first" --alpha 0.75 --output "$run/second"

  for round in first second; do
    score_text --models "$student" --adapter-path "$run/$round" \
      > "$run/$round-text.txt"
    cat "$run/$round-text.txt"
    python scripts/eval_vision.py --model "$student" --adapter-path "$run/$round" \
      --label "$round" --out "$run/$round-images.json"
  done
)
```

The check prints a fingerprint for each corpus and catches exact copies across the split. A revised edition can still leak the same material into both sets. Keep related files together when you make the split. Save both fingerprints with your results.

## Check what the next generation inherited

Open `second/run.json` in the directory printed at the start of the run. Look for `previous_adapter` and `teacher_anchor_alpha`. Now look at the status. It should say `completed_unvalidated`. The trainer knows that it finished. It has no idea whether you should use the result.

Compare the printed perplexities in `first-text.txt` and `second-text.txt`. The scorer rounds to three decimal places. Open `first-images.json` and `second-images.json` side by side and compare `reply`, `content_pass` and `exact_pass` for each ID. A shorter answer can improve the last column without getting you a single extra answer right. Keep the original adapter available until you’ve tried the winner in the application.

Expect your own numbers. This exercise starts from public bases, uses 64 updates per round and revisits the same training windows. Our recorded 15.469 run started with two already adapted models and used 88 updates. To isolate the value of the previous student’s advice, repeat the second round from the same first adapter with `--alpha 1` and a new output directory. Both successors then get the same head start and the same amount of practice. Only one gets yesterday’s predictions.

## What you've accomplished

You’ve kept the base weights intact, trained a successor and measured how each adapter changes the predictions on the same text and images. To estimate the deployable size, count one base checkpoint and the adapter you’ll actually load. A teacher and a frozen predecessor take up space while you train. The resulting adapter can run without them.

Check that the candidate loads offline in your application. If it misses your acceptance threshold, keep the previous selection. Save the run directory, input hashes and model revisions so you can repeat the comparison.

## Back to Disk SuperIntelligence

I went back to the two folders I’d selected. I kept both.

The 4-bit model still reads my documents. The 3-bit model finished the batch two seconds sooner, but it missed six more answers on those six pages. I’d spend the two seconds just opening the first one to check.
