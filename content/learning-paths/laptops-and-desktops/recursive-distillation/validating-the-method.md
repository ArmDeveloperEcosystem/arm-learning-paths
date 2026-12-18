---
title: Validating the Method
description: Train a 3-bit successor on Apple silicon and compare its text and image answers with a 4-bit baseline.
weight: 2
layout: "learningpathall"
---

*From a right-click in `Disk SuperIntelligence` to a faster model on the Mac · About 25 minutes, plus an optional training exercise on Apple silicon*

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

### Try the first question

You can do the detective work in this article with **Python 3 and the [example repository](https://github.com/inspiredlabs/recursive-distillation)**. Run the shell blocks from its root directory. The saved answers are small enough to inspect without downloading a model. The [optional training exercise](#train-a-successor-on-your-mac) is the only part that needs Apple silicon and model weights.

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

## Improving Apple's on-device AI

I’d seen a smaller model make a difference before. Depth Pro 2 S estimates how far surfaces are from a camera. In the browser it took a median of 32 milliseconds a frame.

Try to draw 30 frames a second and you have 33⅓ milliseconds to do everything. At 32 milliseconds the model has left you little more than one. Get it down to 25 and you have room to draw something over the picture.

We narrowed one part of the network, trained it to recover what it had lost and checked the result on recordings it hadn’t trained on. Each successful generation became the starting point for the next. We kept the original model around to remind each successor what the scene had looked like before we started.

![Depth Pro falls from 15.11 to 11.69 billion multiply-adds per frame. Generation six exceeds the 3% error limit, so generation five stays in use.#center](depth-pro-generations.svg)

We’d allowed a mean shape error of 3% of the depth range in each image, averaged over the test. Generation five came in at 2.86%. The next cut would have saved another 90 million multiply-adds a frame. Its error came back at 6.17%. We tried again and got 6.58%.

That’s how we knew which version to put back in the browser.

Then we did something slightly unfair. We told a fresh model exactly which five cuts had worked and gave it the training budget in one go. It reproduced the original model’s shapes **more closely** than the recursive version did.

We also had distances measured by LiDAR. On that check, the one-shot model’s mean absolute relative error rose 6.7% above the original’s. We’d allowed 5%. The recursive model came in 1.7% above. A convincing picture of a room can still put the far wall in the wrong place.

One run apiece leaves plenty of uncertainty. What I took from the Depth Pro experiment was a way of working. Keep the original, keep the last version that passed, and keep a measurement that can disagree with both.

## What did we buy for 205 MiB?

On 17 December we tried the idea in `arm-bricks`. The larger folder held the 4-bit version of Qwen3-VL-2B. The smaller one held the 3-bit version. An early comparison suggested the smaller model could write 273 tokens a second against 236 for the larger one. We’d lost the timing log and the prompt settings. I wanted a number I could check.

The latency lab already had a script called `evals/llm_perplexity.py`. Give it a passage of text and it asks the model, at each position, how much probability it gave the token the author actually wrote next.

If the next token is “left” and the model gave it a probability of 0.5, the cost is −log(0.5), about 0.69. Give it 0.01 and the cost jumps to 4.61. An answer the model was certain couldn’t happen gets expensive very quickly. Average those costs and exponentiate the result and you have *perplexity*. Lower is better.

Here’s the part of the [portable scorer](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/scripts/eval_perplexity.py) worth looking at twice. This is an excerpt from its MLX loop.

```python
chunk = mx.array(ids[i * seq : (i + 1) * seq + 1])[None]
logits = model(chunk[:, :-1])
loss = nn.losses.cross_entropy(logits.astype(mx.float32), chunk[:, 1:], reduction="sum")
```

Set `seq` to 512. The slice takes **513** tokens. The first 512 go into the model. Slide the same strip of text one place to the left and you have the 512 answers. The last token becomes the first piece of context for the next window. We scored each target once.

![Of 14 design documents, only the first seven and part of the eighth contribute to the 32,768 predictions. Document four supplies nearly 43%.#center](held-out-text.svg)

I’d been describing this as a test on 14 design documents. When I counted the tokens, I found that the evaluator had indeed opened all 14. It had stopped scoring partway through the eighth. One file, `brick_manager.md`, supplied 13,953 of the 32,768 predictions.

So I’d keep that test exactly as it is for comparison with the [original results](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/docs/VALIDATION.md#compare-the-right-checkpoints). For the next one I’d also take windows from every file and report the score for each. Imagine discovering that your excellent average came mostly from reading the instructions for one printer.

The unmodified 4-bit model scored **13.468**. The 3-bit model scored **30.386**. That’s 2.26 times the perplexity on the same text. It tells us very little about how often you’d have to repeat yourself in conversation.

It did give us a gap we could try to close.

## How the student gets a vote

Imagine pausing the voice assistant just before it finishes “Leave the parcel at the …”. The model might favour “door”. It might also have considerable sympathy for “gate”.

If I train a smaller model solely on what I actually said, it gets “door”. If I let it see the larger model’s probabilities, it gets to learn something about “gate” too. That’s the idea behind knowledge distillation. The model providing the probabilities is the teacher. The one learning from them is the student.

We began with an 8-bit teacher and a 4-bit student. We froze the student’s base weights and trained a low-rank adapter, or LoRA. In a layer that ordinarily calculates `Wx`, the adapter adds a small correction of the form `B(Ax)`, scaled before addition. Here the intermediate vector has just eight entries. The optimizer can change the two small matrices while leaving the big quantized one alone.

We did that in the last 16 language layers, 12 through 27. After 64 updates the student’s perplexity fell from 13.468 to 12.841.

For round two we made **two copies of the first adapter**. One initialized the new student. The other stayed frozen so we could ask it, at any point during training, what it would have predicted yesterday.

![The second 4-bit student starts from the first adapter and learns equally from its predecessor and the 8-bit teacher. Perplexity falls to 12.703.#center](recursive-targets.svg)

The horizontal arrows carry what the student has learnt. The arrows from above carry advice. Here’s a small version of the calculation you can run with ordinary Python. The probabilities are invented so you can see the effect of moving one number.

```sh
python3 - <<'PY'
from math import log

words = ("door", "gate", "office")
teacher = (0.60, 0.30, 0.10)
previous = (0.30, 0.50, 0.20)
student = (0.40, 0.40, 0.20)

for alpha in (0.5, 0.75, 1.0):
    target = [alpha*t + (1-alpha)*p for t, p in zip(teacher, previous)]
    loss = -sum(q * log(p) for q, p in zip(target, student))
    print(alpha, {word: round(q, 3) for word, q in zip(words, target)}, round(loss, 4))
PY
```

At equal weight, “door” gets 45% and “gate” gets 40%. At 75% teacher weight the gap opens up to 52.5% against 35%. At 100% the previous student has lost its vote, even though its weights can still give the new one a head start.

You might be tempted to choose the last row because it prints the smallest loss. Look at what we changed. The student gave exactly the same answers each time. We moved the target. To choose between trained students we need to mark them against the same answers, which is why we kept the design documents aside.

In the [trainer](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/scripts/train_kd.py) the vocabulary is much larger. It converts each model’s scores to probabilities **before** averaging them. It stops the gradient through that target, then adjusts the student to reduce cross-entropy. A token ID has to mean the same thing to both models. The script compares the tokenizer files byte for byte before spending a training step.

The second round brought the 4-bit model to **12.703**, a 5.68% improvement over its base. We’d made a better 4-bit teacher. The adapter added about 19 MiB. The checkpoint was still 4-bit. With Depth Pro each accepted cut removed work from a frame. Here the smaller checkpoint already existed. We were trying to make it good enough to use.

### Give the smaller model a fair trial

An earlier adapter had brought the 3-bit student down to 16.485. We wanted another improvement of roughly the size we’d seen at 4 bits. We wrote down **15.55 or lower** before starting.

| Starting from the same 3-bit adapter | Updates | Text perplexity |
| --- | ---: | ---: |
| Leave it alone | 0 | 16.485 |
| Half adapted 4-bit teacher, half previous student | 64 | 15.732 |
| Three quarters teacher, one quarter previous student | 88 | **15.469** |

We changed the mixture **and** gave the student another 24 updates. To find out whether the stronger teacher weight helped, I’d run the missing comparison at 88 updates with equal weights. The result we had was enough to try the adapter in the app.

It loaded. I asked for a short readiness check.

```output
READY.
```

That seemed like a good place to begin this Learning Path. Then I looked at what we’d actually asked the model to do.

## Avoid this footgun!

Where was the image?

We’d trained on 11 how-to documents, evaluated on design notes and said hello through the language backend. We’d gone all the way from the model cache to a working application without sending a single photograph through the vision transformer.

We made eight pictures in pairs. A square changed colour. A red square moved from left to right. Two circles became four. Two more pictures showed printed codes. Within each pair we kept the wording of the question identical. This was our version of moving the handle.

The previous 3-bit adapter read `M4` as `N4` and `A7` as `AT`.

So did the new one.

One reply elsewhere got shorter. The formatting score went up. The number of correct answers stayed at six out of eight. The adapted 4-bit model read all eight. You can [inspect the replies](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/evidence/vision-smoke-2026-12-17.json) and see exactly what changed.

I’d wondered if the extra compression had damaged the part that sees. We compared all 315 tensors in the two vision encoders. They matched byte for byte. The language layers still had to turn the visual features into characters. We’d spent the evening improving their predictions about software documentation.

Now we had to give them some practice reading.

## A teacher we could check

Printed codes have one lovely property. You know the answer before you make the image.

We picked a letter and a digit, drew them and kept the label. We generated 64 training images and set aside 32 different combinations to choose an adapter. Half of those 32 used a typeface the student hadn’t seen in training. The question was always the same.

> Read the two-character code in the image. Answer with the code only.

The 3-bit student read ten of the 32. The adapted 4-bit teacher read 14. I could ask the teacher to help, but I already knew the answers to the 18 questions it had missed.

We gave two students the same starting adapter, the same 32 training images in the same order and the same learning rate. One learnt entirely from the generator’s answers. For the other we gave those answers 70% of the loss and the teacher’s probabilities 30%. Both models saw the actual image and question. The vision weights stayed frozen.

| How we taught the student | Correct on the 32 images used to choose a version | Text perplexity |
| --- | ---: | ---: |
| Known answers, 16 updates | 23 | 15.889 |
| Known answers, 32 updates at the lower learning rate of 0.000003 | 25 | 15.605 |
| Known answers and teacher, 32 updates at 0.00001 | 25 | 15.506 |
| Known answers alone, 32 updates at 0.00001 | **29** | 15.943 |

Compare the last two rows. Removing the teacher bought us four answers. This is an *ablation*. Take one ingredient out and see whether you miss it.

By now we’d used those 32 pictures to choose a winner. Even the original `M4` and `A7` were among them. I wanted to see the winner read something we’d never shown it.

We generated another 32 combinations in Courier and Times New Roman. The previous adapter got 14. The selected one got **29**. Replace the first set with white frames and it got zero. The [pilot record](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/docs/VISION_PILOT.md) keeps the image hashes, seeds and replies so you can tell which result came from which pictures.

There was a price. Text perplexity had risen from 15.469 to 15.943. We’d crossed back over the very threshold we’d spent the evening trying to meet.

If your assistant learns to read a parking ticket on Tuesday, you’d quite like it to remember how to tell you where you parked on Monday.

## Give it something to remember

Around midnight we added a little reading to every update. Alongside the image question the student got a 128-token passage from the original training documents. Predict the next tokens there too. This is *text replay*. The design documents stayed out of training.

The most important line in the [replay trainer](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/scripts/train_vision_replay.py) fits on a phone screen.

```python
return image_loss + args.text_replay_weight * text_loss
```

We set the weight to 0.3. Each loss is a **mean** over its own supervised positions. A mask selects just the completion tokens for the image loss. The student gets no credit for repeating the question. The passage teaches it to predict the next token at each position. If we simply added up every token’s loss, a long passage would get dozens of votes for every character in a short answer. Taking the means separately lets us choose the balance.

I still wanted to know if the 8-bit teacher knew something the 4-bit teacher had missed. We restored it to the cache and asked it to read all 64 training codes. The scorer accepted 29. Of the 32 images the student actually visited, 14 qualified for the extra advice. Every image kept its known answer. The teacher also contributed probabilities to the text exercise.

We ran the same lesson again with the teacher left out. Same starting weights, same pictures, same passages, same order, same 32 updates.

| What the student learnt from | Repeat check | Design text ↓ | Separate reference text ↓ | Peak MLX allocation |
| --- | ---: | ---: | ---: | ---: |
| Image answers, replay and 8-bit teacher | 28/32 | 14.869 | 9.968 | 6.316 GB |
| Image answers and replay alone | **29/32** | **14.664** | **9.784** | **3.340 GB** |

![Peak training memory falls from 6.316 GB to 3.340 GB when the 8-bit teacher is left out of text replay and image training.#center](training-memory.svg)

Leaving the teacher out saved **2.976 GB of peak training memory**. The training part of the [two runs](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/docs/VISION_REPLAY.md) took about 17 seconds against 22. Both text scores improved. We had used those 32 confirmation images in the pilot, so they were now a repeat check. One code separated the two students.

It was `M9`. With the teacher’s help the student called it `M0`.

One character seemed a rather slender basis for a theory about teachers. It was plenty of reason to ask why I was paying for nearly twice the memory.

## The difference between `t8` and `T8`

By morning we’d separated the teacher’s two jobs. We tried it on images only, text only, both and neither. Adding the teacher to text worsened both text scores with either image setting. Adding it to images brought back the `M9` error with either text setting. The [four runs](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/docs/VISION_GATE.md#separate-the-two-losses) used the same seed, 40217.

Then we found a disagreement between the scorer and the trainer.

Only ten of the teacher’s 64 training replies matched the label literally. The scorer stripped punctuation and converted the answer to uppercase. That’s how we got to 29. Eleven of the 14 accepted replies we trained on began with a lowercase letter.

For `T8` the teacher wrote `t8`. Give it a point. Now ask how much probability it gave the capital `T` the student was supposed to write.

**0.0041.**

Mix one part of that advice with four parts of the known answer and the correct token gets about 80% of the target. We wanted to keep at least 90%. You can work out how much advice to accept with three lines of arithmetic.

```sh
python3 - <<'PY'
for q in (0.0041, 0.7016, 1.0):
    weight = min(0.2, 0.1 / (1 - q)) if q < 1 else 0.2
    before = 0.8 + 0.2*q
    after = (1 - weight) + weight*q
    print(f"teacher {q:.4f}   before {before:.4f}   after {after:.4f}")
PY
```

The teacher gets weight `w`. It puts a fraction `1 − q` of that weight on answers other than the required character. We can afford to give away 0.1, so `w × (1 − q)` must stay at or below 0.1. That’s where the division comes from.

We also made the teacher audition for the job. Before training, it had to give **each** correct character more probability than the starting student did, with both models given the same correct prefix. Five pairs passed. We capped the weights for each character separately. The text passages kept their original answers.

The student read `M9` correctly again. On the 112 unused combinations it gained one answer, `Z7`. We’d agreed to require at least two gains and no losses. We kept the previous adapter.

### What if we gave the teacher credit for the right letter?

Combine the probabilities of `T` and `t` at the first position and 0.0041 becomes 0.7016. Move the lowercase probability into the uppercase slot and zero the lowercase slot so the probabilities still sum to one. Keep the digit just as it was. Eight pairs now qualified.

By this point we’d used every one of the generator’s 240 combinations. We drew the 112 evaluation codes again in Georgia and Verdana. We could test new renderings, but we’d run out of new identities.

Try comparing the replies yourself. This reads the [case experiment](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/docs/VISION_CASE.md) by image ID. It prints the answers that changed between right and wrong. On this set, literal and normalised scores agreed. Each ID ends in the code we drew.

```sh
python3 - <<'PY'
import json
from pathlib import Path

runs = json.loads(Path("evidence/vision-case-2026-12-18/summary.json").read_text())["results"]
def replies(name):
    return {key: reply for key, reply, _ in runs[name]["final"]["cases"]}

old, new = replies("control"), replies("aligned")
assert old.keys() == new.keys()
for key, before in old.items():
    expected = key.rsplit("-", 1)[1]
    after = new[key]
    if (before == expected) != (after == expected):
        print(expected, before, "->", after, "gain" if after == expected else "loss")
PY
```

We got `J1` back. We lost `R9`, `Q1` and `X9`. The score went from 92 to 90.

We’d changed how the model learnt the **first** character. Every changed answer involved the **second**.

Both positions use the same trainable language layers. Even when we supplied the right letter, some digit errors persisted. Then we went back and counted *all* the errors in the original 92-out-of-112 run. Seventeen of the 20 involved the letter.

We’d been looking so closely at what changed that we’d nearly missed where most of the mistakes were.

## Look at the space between the characters

There’s often a thin strip of white between a printed letter and a digit. I wondered what the vision encoder already knew about the ink on either side.

We drew the 64 training codes in six typefaces. For each image we took features from three intermediate stages of the frozen vision encoder and its final merged tokens. We found the gap from the pixels, then gave the cells with the most ink on each side the most say in the answer.

We fitted two sets of small linear classifiers. One saw 256 examples chosen to cover a variety of visual features. The other saw 256 chosen at random. Each learnt to read the left and right regions separately.

If both readers agreed and the average margin over their second choices was large enough, we gave the proposed character a bonus before the language model chose its next token. We required a margin of 0.20 for letters and 0.35 for digits. We fixed those numbers on development images. The training set happened to omit the letter `N`. If the language model had already chosen `N`, the readers had to leave it alone.

On 112 fresh renderings in Baskerville and Trebuchet MS the [spatial reader](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/docs/VISION_SPATIAL.md) took us from **94 to 98**. It fixed two letters and two digits. It lost no correct answers. The language adapter stayed byte-for-byte the same. Both text scores held. The extra weights occupied 2.20 MiB.

| What was on the page | Original answer | With the reader |
| --- | --- | --- |
| `Y5` | `V5` | `Y5` |
| `V1` | `V6` | `V1` |
| `G9` | `C9` | `G9` |
| `X4` | `X1` | `X4` |
| `G0` | `C0` | `G00` |

That last row disappears if all you count is wins and losses. Both answers were wrong. If I were designing a field that only accepts two characters, I’d want to know where the third one came from.

The random subset did better on its own than the carefully selected subset. Four gains on reused code identities give us a reason to try the combined reader again. They’re thin evidence for preferring one way of selecting examples.

On a white image both readers politely declined to intervene. The underlying model went ahead and answered `S11`.

If you’re building a scanner, make sure the **application** can decline to fill in the field. The reader’s decision to stay out of the way is invisible to the person who gets `S11`.

## What counts as a correct answer?

For the [application test](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/docs/VISION_REAL.md) we left that specialist reader switched off. We chose ten photographs and six document pages. We wrote down [38 questions and acceptable answers](https://github.com/inspiredlabs/recursive-distillation/blob/0ab25afb6b460cec774c54a9ccd35c74fc4126ce/scripts/real_vision.json) before asking either model. Each question started with a clean context. We used the same pixels, temperature zero and a limit of 128 generated tokens. Each model also got a white frame of the same dimensions. That made 152 replies.

The 3-bit model recognised a photographer’s camera. The 4-bit model called it a telescope. Both struggled to count 24 coins. One said 50, the other 28.

One of the document pages was about image segmentation. Both models read the heading correctly. At the bottom of the page was a piece of Python.

> What Python library alias appears after the equals sign at the bottom? Reply with the answer only, no explanation.

The 4-bit model answered `np`. The 3-bit model gave us `np.zeros_like(coins)`.

If I’d asked that question while helping someone learn Python, I’d have given them the point. If I’d wanted to paste the answer into `import numpy as ___`, only one reply would have worked. We’d agreed to accept `np` before we ran the test, so that’s how we scored it.

### How much time did we actually save?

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

## Train a successor on your Mac

If you’d like to watch the recursion happen, here’s a smaller exercise. Start with a stock 4-bit teacher and a stock 3-bit student. Train two adapters. Keep everything else fixed and see which answers change.

Check the space first. The two bases alone occupied about 3.15 GiB on our Mac. On an Apple silicon Mac, check that `uname -m` prints `arm64`. Create a Python environment from the root of the example repository and cache the two pinned checkpoints. If you already have those snapshots, you can skip the download block.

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

Keep the virtual environment active for the following commands. Put training Markdown files directly in one directory and held-out files in another. Keep related versions of a document together. You’ll need at least 8,193 training tokens and 32,769 held-out tokens for this example. Set the two paths below. The example uses the default Hugging Face cache unless you’ve set `HF_HUB_CACHE` or `HF_HOME`.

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

Open `second/run.json`. Look for `previous_adapter` and `teacher_anchor_alpha`. Now look at the status. It should say `completed_unvalidated`. The trainer knows that it finished. It has no idea whether you should use the result.

Compare the printed perplexities in `first-text.txt` and `second-text.txt`. The scorer rounds to three decimal places. Open `first-images.json` and `second-images.json` side by side and compare `reply`, `content_pass` and `exact_pass` for each ID. A shorter answer can improve the last column without getting you a single extra answer right. Keep the original adapter available until you’ve tried the winner in the application.

Expect your own numbers. This exercise starts from public bases, uses 64 updates per round and revisits the same training windows. Our recorded 15.469 run started with two already adapted models and used 88 updates. To isolate the value of the previous student’s advice, repeat the second round from the same first adapter with `--alpha 1` and a new output directory. Both successors then get the same head start and the same amount of practice. Only one gets yesterday’s predictions.

## Back to Disk SuperIntelligence

I went back to the two folders I’d selected. I kept both.

The 4-bit model still reads my documents. The 3-bit model finished the batch two seconds sooner, but it missed six more answers on those six pages. I’d spend the two seconds just opening the first one to check.
