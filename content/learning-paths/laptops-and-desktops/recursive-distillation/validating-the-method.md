---
title: Validating the Method
description: Train a 3-bit successor on Apple silicon and compare its text and image answers with a 4-bit baseline.
weight: 2
layout: "learningpathall"
---

## Find the error that a text score misses

Open the first page of the [2023 Form 1040](https://www.irs.gov/pub/irs-prior/f1040--2023.pdf). Find *Adjusted gross income* and check the line number. Now compare the replies to this question.

> What number labels the Adjusted gross income line? Reply with the answer only, no explanation.

The adapted 3-bit model answered **10**. The adapted 4-bit model answered **11**. Both read the year and form number correctly. A question about the year would have hidden the difference.

On an Apple M4 Mac, the 3-bit base occupied 1.474 GiB and the 4-bit base occupied 1.675 GiB. Before you trade accuracy for about 205 MiB of storage, find out how often the smaller model makes this kind of error.

## Score the saved replies

Clone the [example repository](https://github.com/inspiredlabs/recursive-distillation). You can check the answers with Python alone, even if you don't have the trained adapters.

```sh
git clone https://github.com/inspiredlabs/recursive-distillation.git
cd recursive-distillation
python3 - <<'PY'
import json, re
from pathlib import Path

record = json.loads(Path("evidence/vision-real-2026-12-18/summary.json").read_text())
rows = record["rows"]
def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())

for model in ("3bit", "4bit"):
    counts = {"photo": 0, "document": 0, "white": 0}
    for row in rows:
        allowed = [words(answer) for answer in row["expected"].split("|")]
        counts[row["category"]] += words(row[model]["reply"]) in allowed
        counts["white"] += words(row[model]["blank_reply"]) in allowed
    print(model, counts)
PY
```

You should see these counts.

```output
3bit {'photo': 15, 'document': 10, 'white': 8}
4bit {'photo': 16, 'document': 16, 'white': 9}
```

The test asks two questions about each of ten photographs and three questions about each of six document pages. The scorer ignores punctuation and case. It accepts only the listed answers. The [recorded replies](https://github.com/inspiredlabs/recursive-distillation/blob/main/evidence/vision-real-2026-12-18/summary.json) also include a control for each question. The control replaces the image with a white frame of the same size.

The 4-bit model answered 32 of 38 questions correctly. The 3-bit model answered 25. Six of the seven additional correct answers came from documents. The white frames produced nine and eight correct answers respectively. A plausible answer can come from the question alone.

These numbers compare two specific adapters. To understand how training changed the smaller model, start with a text baseline and change one thing at a time.

## Prepare two checkpoints on Apple silicon

Check that `uname -m` prints `arm64`. Use a Python virtual environment and download the two pinned revisions. Save the snapshot paths so training and evaluation use the same files.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install mlx mlx-lm 'mlx-vlm==0.8.5' huggingface_hub
python - <<'PY'
from pathlib import Path
from huggingface_hub import snapshot_download

for bits, revision in [(4, "9c4f5209e57b31f4b9dfba735de3fb983739c9cc"),
                       (3, "8446e78c2ba4b453491e7507ea1cafd5cd678707")]:
    path = snapshot_download(f"mlx-community/Qwen3-VL-2B-Instruct-{bits}bit",
                             revision=revision)
    Path(f".venv/{bits}bit.path").write_text(path)
PY
teacher=$(cat .venv/4bit.path)
student=$(cat .venv/3bit.path)
export HF_HUB_OFFLINE=1
```

Use two directories of Markdown files. Put at least 8,193 training tokens in one directory and 32,769 held-out tokens in the other. Keep the files directly in each directory. Replace the two paths with your own.

```sh
train=/path/to/training
heldout=/path/to/heldout
python scripts/eval_perplexity.py --heldout-dir "$heldout" \
  --models "$teacher" "$student" --windows 64 --seq 512
```

Record both scores. Lower perplexity means the model assigned more probability to the actual next tokens. On 14 held-out design documents, the original 4-bit model scored 13.468 and the 3-bit model scored 30.386. Expect different values on your own files.

## Train a successor and keep its predecessor

Low-rank adaptation (LoRA) lets you train a small set of parameters while keeping the base checkpoint fixed. In the first generation, train the student to match the 4-bit teacher's next-token probabilities. Choose a new output directory for each run.

```sh
mkdir -p "$HOME/.cache"
run=$(mktemp -d "$HOME/.cache/recursive-distillation.XXXXXX")
python scripts/train_kd.py --train-dir "$train" --heldout-dir "$heldout" \
  --teacher-path "$teacher" --student-path "$student" \
  --layers 16 --iters 64 --seq 128 --output "$run/first"
```

For the second generation, start from the first adapter and freeze a separate copy of it. At each token, give the teacher 75% of the target probability distribution and the previous student 25%. This is the recursive step. The previous student's predictions help define what its successor learns.

```sh
python scripts/train_kd.py --train-dir "$train" --heldout-dir "$heldout" \
  --teacher-path "$teacher" --student-path "$student" \
  --previous-adapter "$run/first" --alpha 0.75 \
  --layers 16 --iters 64 --seq 128 --output "$run/second"

for adapter in first second; do
  python scripts/eval_perplexity.py --heldout-dir "$heldout" \
    --models "$student" --adapter-path "$run/$adapter" --windows 64 --seq 512
done
```

Compare the two scores on the same 32,768 target tokens. The exercise uses the public base teacher. The [recorded experiment](https://github.com/inspiredlabs/recursive-distillation/blob/main/docs/VALIDATION.md) used a 4-bit teacher that had already learned from an 8-bit model. Its 3-bit successor moved from 16.485 to 15.469 in 88 steps, a 6.16% reduction. That met the target of 15.55 set before training.

## Avoid this footgun!

Neither text command sends an image through the vision transformer. Check both adapters with the same eight images. For each pair, the question stays fixed and the pixels change.

```sh
for adapter in first second; do
  python scripts/eval_vision.py --model "$student" \
    --adapter-path "$run/$adapter" --label "$adapter" \
    --out "$run/$adapter.json"
done
python scripts/eval_vision.py --model "$teacher" --label teacher \
  --out "$run/teacher.json"
```

Inspect the replies for `M4` and `A7`. In the recorded experiment, both 3-bit text adapters read them as `N4` and `AT`. One reply elsewhere became shorter, so the formatting score improved. The number of correct answers stayed at six out of eight.

All 315 vision-encoder tensors matched byte for byte in the two base checkpoints. The language layers still have to turn visual features into the right answer. The text exercise gives those layers no examples of reading a printed character.

## Check whether the teacher helps

The next experiment used images of printed codes with known answers. Adding a short passage of training text to every image update is called *text replay*. It gives the student practice at its earlier task while it learns the new one.

| 3-bit training method | Correct codes out of 32 | Held-out text perplexity |
| --- | ---: | ---: |
| Text distillation | 14 | 15.469 |
| Known image answers | 29 | 15.943 |
| Image answers and text replay with 8-bit teacher probabilities | 28 | 14.869 |
| Image answers and text replay alone | **29** | **14.664** |

The last two runs used the same starting adapter, images, text windows and 32 updates. Both reused a previously evaluated set of codes. The [matched comparison](https://github.com/inspiredlabs/recursive-distillation/blob/main/docs/VISION_REPLAY.md) gives you a reason to keep the cheaper replay model. Adding the teacher raised peak training allocation from 3.340 to 6.316 GB without improving either score.

Consider what happens when the correct label is `T8`. The teacher returned `t8`. The scorer accepted it, yet the teacher assigned uppercase `T` only about 0.0041 probability. A [token-level check](https://github.com/inspiredlabs/recursive-distillation/blob/main/docs/VISION_GATE.md) helped on one of 112 new codes. The rule called for two gains and no losses.

A separate reader that examined the letter and digit independently improved 94 correct answers to 98 on 112 new renderings. It assumes one letter and one digit. The application left it off for every photograph and document question.

## Decide which model to keep

Return to the tax form. The local arm-bricks application sent the page and question through its image worker. Switching **On-device LLM** while keeping the page attached reproduced the answers 11 and 10. Test the rest of the application separately. A greeting exercises speech synthesis even if the microphone is blocked. In the local lab, a synthetic voice asked about the weather. The Needle router selected `get_weather` and the assistant handled denied location access. **Mic test** previewed the same route without running the tool. Returning to **Chat** preserved the thread. The [application record](https://github.com/inspiredlabs/recursive-distillation/blob/main/docs/VISION_REAL.md) distinguishes these checks from a physical microphone test.

Keep the adapted 4-bit model for this document workload. If your application mostly processes photographs, the difference was one question in 20. Try more photographs before deciding. Choose your acceptance criteria before you train again, keep entire document families out of training, and save the previous adapter for rollback.

## What you've accomplished

You've trained a successor, compared it with its predecessor and checked which errors survived the improvement in text quality. You can now repeat the comparison on a task that matters to your application.
