---
title: Validating the Method
description: Train a 3-bit successor on Apple silicon and compare its text and image answers with a 4-bit baseline.
weight: 2
layout: "learningpathall"
---

*From a right-click in `Disk SuperIntelligence` to a decision about which model to keep · About 25 minutes to read, 90 minutes with the exercises*

## Recursive Distillation — for smaller, faster edge inference.

What does predicting the next word have in common with working out how far away a wall is?

In both cases you can make a model smaller, teach it to recover what it lost and measure whether the saving was worth it. **Recursive distillation** repeats that lesson. Each new student learns from the original teacher and the last student that passed your checks. What changes from one application to the next is what you ask it to predict and how you catch a mistake.

| Task on Apple silicon | What got smaller | How we checked it |
| --- | --- | --- |
| Predict the next token with Qwen3-VL-2B | The 3-bit base took 205 MiB less disk space than the 4-bit base. | On the same 32,768 predictions, perplexity fell from 30.386 to 14.664 after adaptation and replay, a 51.7% reduction against the 3-bit base. |
| Read a printed code with the same 3-bit model | We kept the smaller language model and trained its response to visual input. | Image answers and text replay took the text-adapted student from 14 to 29 correct codes out of 32. The vision encoder stayed frozen. |
| Estimate depth with [Apple’s Depth Pro 2 S](https://huggingface.co/apple/DepthPro2-S) | We cut the depth network from 24.31 million parameters to 21.07 million. | Median browser time fell from 32 to 25 ms per frame, a 22% reduction. Relative distance error against LiDAR rose 1.7%, inside our 5% limit. |

The most useful part of the method is knowing when to stop. The sixth cut to the depth network failed. The smaller language model got much better at reading isolated codes and still lost to the larger model on documents. You’ll see how to catch both failures before switching a working application.

## Separate the size saving from the quality gain

For Qwen, quantization stores many of the weights with fewer bits. We started with two ready-made checkpoints. We trained a small adapter on the 3-bit base, then used a frozen copy of the adapter to help train its successor. The base stayed at 3 bits. For a fair disk comparison, count each base once and add its own adapter. Both adapters were about 19 MiB.

Depth Pro gave us a different way to shrink a model. We physically removed channels and hidden units, then taught the narrower network to recover the scene. The same training idea works with two very different kinds of output. A language model predicts a distribution over tokens. A depth model predicts a distance at each pixel.

How do you know whether the lesson stuck? Take a passage the student never trained on. At every position, give both models exactly the same preceding text and look up the probability each assigned to the token that actually came next. Take the negative natural log of each probability, average those values over all the scored tokens, then exponentiate. That number is **perplexity**. Lower is better on this fixed test. A model can get the next word right more often and still score worse if it puts very little probability on the words it misses.

Arm’s [guide to benchmarking quantized models](https://learn.arm.com/learning-paths/servers-and-cloud-computing/arcee-foundation-model-on-aws/07_evaluating_the_quantized_models/) shows you how to run a perplexity benchmark on WikiText-2. Here you’ll look inside the score. You’ll find out why six of our 14 documents contributed no predictions, calculate a score from the saved losses and decide whether a gain on text survives a change of photograph.

By the end, you’ll have three measurements to put beside each other. How many bytes would you save? How much of the original model’s predictive quality did you retain? How long did it take to get a correct answer?

## The folder I wanted to delete

We've all been there: a few GB left on your 1TB laptop drive... & the application I was using to find out where the space had gone was itself consuming about 15 GB of swap!

![Simulated Activity Monitor row showing Disk Inventory X at 15 GB. The original observation concerned swap usage.#center](activity-monitor-simulation.svg)

*This is a reconstruction. The 15 GB I reported was swap usage. Activity Monitor’s Memory column measures something different.*

I wanted a map of the disk that I could open again tomorrow without waiting ten minutes for it to redraw. I wanted to select something large, find out what depended on it and do something about it while I could still see where it belonged. That became `Disk SuperIntelligence`!

A rectangle on a disk map can tell you how much space a file occupies. It can’t tell you what you’ll miss when it’s gone.

Consider two folders in a model cache. Both contain versions of the same vision-language model. One takes up 1.675 GiB and the other 1.474 GiB. If I keep the smaller one, I stand to save about 205 MiB. If I delete the wrong one, the application will still launch. It might even answer my first question correctly.

How would I know I’d made a mistake?

That question gave us a menu item.

## What I wanted a right-click to do

![The Disk SuperIntelligence context menu highlights Distill Into… on the selected project folder. Choose it to review a plan before training.#center](distill-into.png)

In `Disk SuperIntelligence` I can select a project, a folder in `.cache` or a group of model files and choose **Distill Into…**. The [template](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/templates/distil-into.json) opens a chat with an editable request. Its first job is to find out what the application actually loads.

The distinction matters. An old directory can contain the base model and a much newer one can contain 19 MiB of corrections to it. Those corrections are called an *adapter*. Keep the adapter and delete the base and you’ve kept the part that can’t answer a question on its own.

The first reply is a plan. **Process selected models…** prepares a second message that I can change before sending it. Until I confirm, nothing gets trained or transferred. I wanted that pause because the first thing you might have to do to save disk space is download a larger model.

You can borrow the [workflow](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/docs/WORKFLOW.md) without installing `Disk SuperIntelligence`. Here’s what I’d ask before changing the model in my local voice assistant, `arm-bricks`.

> Find the checkpoint and adapter the app loads today. Keep both available. Compare the 3-bit and 4-bit versions of Qwen3-VL-2B on the same photographs and documents. Show me which answers change when you take the picture away. Estimate the disk space, memory and time you’ll need before you run anything.

## Try the first question

You can do the detective work in this article with **Python 3 and the [example repository](https://github.com/inspiredlabs/recursive-distillation)**. Run the shell blocks from its root directory. The saved answers are small enough to inspect without downloading a model. The [optional training exercise](/learning-paths/laptops-and-desktops/recursive-distillation/train-a-successor/) is the only part that needs Apple silicon and model weights.

Clone the example and select the revision used here. If you already have a checkout, use a fresh directory to keep your work separate.

```sh
git clone https://github.com/inspiredlabs/recursive-distillation.git
cd recursive-distillation
git switch --detach 0ab25afb6b460cec774c54a9ccd35c74fc4126ce
```

Here are two questions we asked about a photograph of a cup of coffee. Before you run this, decide which answer you’d be more inclined to trust.

```sh
python3 - <<'PY'
import json
from pathlib import Path

rows = json.loads(Path("evidence/vision-real-2026-12-18/summary.json").read_text())["rows"]
for row in rows:
    if row["source"] == "coffee.png":
        print(row["prompt"].split("?")[0] + "?")
        for model in ("3bit", "4bit"):
            answer = row[model]
            print(model, "photo", answer["reply"], " / white frame", answer["blank_reply"])
PY
```

Both models put a spoon on the saucer. Both put it there again when we replaced the photograph with a completely white image.

The handle was on the left. With the photograph in front of it the smaller model said “right”. When we took the picture away, it got the answer right.

I like this example because you can try it with almost any image assistant. Ask a question. Start a fresh conversation. Ask the same question about a white image of the same size. If the answer survives, you’ve learnt something about the question. You still don’t know whether the model needed the photograph to answer it.

There’s a better test. Move the handle.

## What you've accomplished

You’ve checked a prediction against the same question with the image removed. Keep that control. Next, you’ll see how to decide when one more cut to a model costs too much accuracy.
