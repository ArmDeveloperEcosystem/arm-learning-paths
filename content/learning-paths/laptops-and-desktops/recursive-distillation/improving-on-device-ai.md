---
title: "Improving Apple's on-device AI"
description: "Use measured depth, shape error and frame time to choose the last acceptable Depth Pro generation."
weight: 3
layout: "learningpathall"
---

## Decide how much error you can afford

I’d seen a smaller model make a difference before. [Apple’s Depth Pro 2 S](https://huggingface.co/apple/DepthPro2-S) estimates how far surfaces are from a camera. In the browser it took a median of 32 milliseconds a frame.

Try to draw 30 frames a second and you have 33⅓ milliseconds to do everything. At 32 milliseconds the model has left you little more than one. Get it down to 25 and you have room to draw something over the picture.

## Shrink one part at a time

Start with the original depth network. In our run we used 6,588 training images and kept 320 images aside by recording. Two adjacent frames can show almost exactly the same room. If one goes into training and the other into evaluation, you learn very little about a new room.

The first cut halved the width of the output head. Later cuts narrowed the decoder and reduced the hidden layer in the last encoder block from 1,536 units to 384. The float16 weights went from 48.7 MB to 42.2 MB. These figures cover the depth network alone, excluding the separate focal-length estimator.

How do you teach a smaller network to see the edge of a chair? Compare the predicted inverse depth at each pixel. Then compare the differences between neighbouring pixels. A student can get the average distance nearly right while smearing the seat into the wall. The second comparison penalises that blur.

Here’s the shared step in both experiments. This is pseudocode for one generation after the first.

```text
target = alpha * original_prediction + (1 - alpha) * previous_prediction
candidate = train(smaller_copy(previous), target)
if passes_on_held_out_recordings(candidate):
    previous = candidate
```

For Depth Pro we blended inverse-depth maps and intermediate features. We started with equal weights. For a failed cut we could retry with 80% of the target coming from the original model and 50% more training steps. For language you’ll apply the same blend to next-token probabilities.

We narrowed one part of the network, trained it to recover what it had lost and checked the result on recordings it hadn’t trained on. Each successful generation became the starting point for the next. We kept the original model around to remind each successor what the scene had looked like before we started.

![Depth Pro falls from 15.11 to 11.69 billion multiply-adds per frame. Generation six exceeds the 3% error limit, so generation five stays in use.#center](depth-pro-generations.svg)

We’d allowed a mean shape error of 3% of the depth range in each image, averaged over the test. Generation five came in at 2.86%. The next cut would have saved another 90 million multiply-adds a frame. Its error came back at 6.17%. We tried again and got 6.58%.

That’s how we knew which version to put back in the browser.

Then we did something slightly unfair. We told a fresh model exactly which five cuts had worked and gave it the training budget in one go. It reproduced the original model’s shapes **more closely** than the recursive version did.

We also had distances measured by LiDAR. On that check, the one-shot model’s mean absolute relative error rose 6.7% above the original’s. We’d allowed 5%. The recursive model came in 1.7% above. A convincing picture of a room can still put the far wall in the wrong place.

One run apiece leaves plenty of uncertainty. What I took from the Depth Pro experiment was a way of working. Keep the original, keep the last version that passed, and keep a measurement that can disagree with both.

## Decide which model passes

Suppose your application draws a floor plan over a live camera feed. Give the model 26 milliseconds per frame. Require its shape error to stay within 3% and its LiDAR error to rise by no more than 5% relative to the original.

| Candidate | Browser median | Shape error | Change in LiDAR error |
| --- | ---: | ---: | ---: |
| Original | 32 ms | Reference | Reference |
| Generation five | 25 ms | 2.86% | +1.7% |
| Generation six, first attempt | Not reported | 6.17% | +2.9% |

The original misses your time budget. Generation five meets all three limits. You can reject generation six on shape error alone. You don’t have to benchmark every rejected model in the browser.

Recalculate the changes using the original model as the denominator. The numbers below are the measurements from our run, so you can check the decision without the camera footage.

```sh
python3 - <<'PY'
for name, original, student in [
    ("Parameters (M)", 24.31, 21.07),
    ("Compute (GMAC)", 15.11, 11.69),
    ("Frame time (ms)", 32, 25),
    ("LiDAR relative error", 0.3636, 0.3696),
]:
    print(name, f"{100 * (student / original - 1):+.1f}%")
PY
```

```output
Parameters (M) -13.3%
Compute (GMAC) -22.6%
Frame time (ms) -21.9%
LiDAR relative error +1.7%
```

The 26 ms limit is an example for this exercise. The 32 and 25 ms medians came from WebGPU on the same Mac. The reduction from 15.11 to 11.69 billion multiply-adds per frame is a separate measurement of the work the network does. A 22.6% reduction in arithmetic doesn’t guarantee the same speedup on another device.

## What you've learned

Pruning changed the shape of the network. Now you’ll keep the shape fixed, compare two quantized checkpoints and measure what the smaller one lost.
