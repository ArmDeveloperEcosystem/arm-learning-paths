---
title: "Measuring inference performance"
description: "Rescore 38 paired image replies, measure correct answers per second and decide which configuration to keep."
weight: 6
layout: "learningpathall"
---

## What counts as a correct answer?

The 3-bit model used the image and text replay adapter. The 4-bit model used its second distillation generation. For the [application test](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/docs/VISION_REAL.md) we left that specialist reader switched off. We chose ten photographs and six document pages. We wrote down [38 questions and acceptable answers](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/scripts/real_vision.json) before asking either model. Each question started with a clean context. We used the same pixels, temperature zero and a limit of 128 generated tokens. Each model also got a white frame of the same dimensions. That made 152 replies.

The 3-bit model recognised a photographer’s camera. The 4-bit model called it a telescope. Both struggled to count 24 coins. One said 50, the other 28.

One of the document pages was about image segmentation. Both models read the heading correctly. At the bottom of the page was a piece of Python.

> What Python library alias appears after the equals sign at the bottom? Reply with the answer only, no explanation.

The 4-bit model answered `np`. The 3-bit model gave us `np.zeros_like(coins)`.

If I’d asked that question while helping someone learn Python, I’d have given them the point. If I’d wanted to paste the answer into `import numpy as ___`, only one reply would have worked. We’d agreed to accept `np` before we ran the test, so that’s how we scored it.

## How much time did we actually save?

This time, rescore the replies yourself. The code ignores the stored correctness flags. It checks that the two workers saw identical pixels, then uses the accepted alternatives in each row. Try removing the document pages after you’ve run it once.

```sh
python3 - <<'PY'
import json, re
from pathlib import Path
from statistics import median

rows = json.loads(Path("evidence/vision-real-2026-12-18/summary.json").read_text())["rows"]
assert all(r["3bit"]["pixels_sha256"] == r["4bit"]["pixels_sha256"] for r in rows)

def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())

def correct(row, model):
    return words(row[model]["reply"]) in [words(a) for a in row["expected"].split("|")]

totals = {}
for model in ("3bit", "4bit"):
    times = [r[model]["seconds"] for r in rows]
    hits = sum(correct(r, model) for r in rows)
    totals[model] = hits, sum(times)
    print(model, hits, "correct,", round(sum(times), 2), "s,",
          round(1000 * median(times)), "ms median,", round(hits / sum(times), 2), "correct/s")

hits3, time3 = totals["3bit"]
hits4, time4 = totals["4bit"]
if hits4 > hits3 and time4 > time3:
    print("Break-even seconds per extra mistake:", round((time4-time3)/(hits4-hits3), 3))
PY
```

```output
3bit 25 correct, 37.63 s, 443 ms median, 0.66 correct/s
4bit 32 correct, 39.79 s, 426 ms median, 0.8 correct/s
Break-even seconds per extra mistake: 0.308
```

| Same questions on the same M4 Mac | 3-bit with replay | 4-bit generation two |
| --- | ---: | ---: |
| Photographs | 15/20 | 16/20 |
| Documents | 10/18 | 16/18 |
| White frames | 8/38 | 9/38 |
| Peak MLX allocation during image inference | 3.07 GB | 3.26 GB |
| Generation time for the 38 real-image answers | 37.63 s | 39.79 s |
| Median time per answer | 443 ms | 426 ms |
| Correct answers per second of generation | 0.66 | 0.80 |

The smaller model finished 2.16 seconds sooner. The larger one got eight answers right that the smaller one missed. The camera went the other way. That leaves seven extra mistakes in exchange for 2.16 seconds.

**Could you check the original page and correct an answer in 0.308 seconds?**

That’s the break-even point if each mistake costs the same to fix and you catch them all. We didn’t time a person. We timed one pass through model generation, after the worker prepared the prompt and image. Two slow replies on a single document accounted for much of the gap. On the median request the larger model finished a little sooner.

Try the photographs alone. Then give credit for a longer answer that contains the right information. We did the latter by hand and got 28/38 against 33/38. We kept the original scoring rule in the results. The choice for documents survived.

Only 16 images supplied those 38 questions, and several answers came from the same page. The adapters also had different training histories. I’d keep **this 4-bit adapter for these documents**. I’d want more photographs before choosing a model for somebody’s photo library.

## The application had to work, too

The first browser demonstration let me upload an image and switch models. Then I tried to use my assistant.

The chat thread had gone. **Mic test** could end at a message about an unfinished registry. The image view had returned early, before the app registered the voice session that handled commands.

We put image input back into the existing thread. A synthetic voice asked about the weather. The Needle router selected `get_weather`. With location access denied, the assistant explained why it couldn’t fetch a forecast. We visited **Mic test** and **Details**, came back to the same conversation, switched models and asked the same question again with the page still attached.

The [application check](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/docs/VISION_REAL.md#test-the-local-application) explains how to repeat that in a configured `arm-bricks` lab. The image worker gets the current question and attachment. It can’t fire a Needle event. Keeping the thread visible doesn’t mean sending the whole conversation to every model.

We’d exercised the route a spoken command takes through the app. We still hadn’t recorded a person through the MacBook microphone or fetched a live forecast.

If you’re trying this in your own application, do the thing you opened it for yesterday before you try the new feature.

## What you've accomplished

You’ve compared the answers on the same pixels and worked out how long you could spend fixing a mistake before losing the speed advantage. Keep the 4-bit adapter for this document workload. The final exercise lets you repeat the training and comparison on your Mac.
