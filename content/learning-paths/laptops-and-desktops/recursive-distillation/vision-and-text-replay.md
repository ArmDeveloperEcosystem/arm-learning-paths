---
title: "Vision and text replay"
description: "Compare image supervision with replay, then calculate conditional perplexity from 224 character losses."
weight: 5
layout: "learningpathall"
---

## Avoid this footgun!

Where was the image?

We’d just improved the 3-bit student’s text perplexity from 16.485 to 15.469. We’d trained on 11 how-to documents, evaluated on design notes and said hello through the language backend. We’d gone all the way from the model cache to a working application without sending a single photograph through the vision transformer.

We made eight pictures in pairs. A square changed colour. A red square moved from left to right. Two circles became four. Two more pictures showed printed codes. Within each pair we kept the wording of the question identical. This was our version of moving the handle.

The previous 3-bit adapter read `M4` as `N4` and `A7` as `AT`.

So did the new one.

One reply elsewhere got shorter. The formatting score went up. The number of correct answers stayed at six out of eight. The adapted 4-bit model read all eight. You can [inspect the replies](https://github.com/inspiredlabs/recursive-distillation/blob/9853ec30a6b3e3250b0047caac1ff35422878f0e/evidence/vision-smoke-2026-12-17.json) and see exactly what changed.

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

We generated another 32 combinations in Courier and Times New Roman. The previous adapter got 14. The selected one got **29**. Replace the first set with white frames and it got zero. The [pilot record](https://github.com/inspiredlabs/recursive-distillation/blob/9853ec30a6b3e3250b0047caac1ff35422878f0e/docs/VISION_PILOT.md) keeps the image hashes, seeds and replies so you can tell which result came from which pictures.

There was a price. Text perplexity had risen from 15.469 to 15.943. We’d crossed back over the very threshold we’d spent the evening trying to meet.

If your assistant learns to read a parking ticket on Tuesday, you’d quite like it to remember how to tell you where you parked on Monday.

## Give it something to remember

Around midnight we added a little reading to every update. Alongside the image question the student got a 128-token passage from the original training documents. Predict the next tokens there too. This is *text replay*. The design documents stayed out of training.

The most important line in the [replay trainer](https://github.com/inspiredlabs/recursive-distillation/blob/9853ec30a6b3e3250b0047caac1ff35422878f0e/scripts/train_vision_replay.py) fits on a phone screen.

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

Leaving the teacher out saved **2.976 GB of peak training memory**. The training part of the [two runs](https://github.com/inspiredlabs/recursive-distillation/blob/9853ec30a6b3e3250b0047caac1ff35422878f0e/docs/VISION_REPLAY.md) took about 17 seconds against 22. Both text scores improved. We had used those 32 confirmation images in the pilot, so they were now a repeat check. One code separated the two students.

It was `M9`. With the teacher’s help the student called it `M0`.

One character seemed a rather slender basis for a theory about teachers. It was plenty of reason to ask why I was paying for nearly twice the memory.

## The difference between `t8` and `T8`

By morning we’d separated the teacher’s two jobs. We tried it on images only, text only, both and neither. Adding the teacher to text worsened both text scores with either image setting. Adding it to images brought back the `M9` error with either text setting. The [four runs](https://github.com/inspiredlabs/recursive-distillation/blob/9853ec30a6b3e3250b0047caac1ff35422878f0e/docs/VISION_GATE.md#separate-the-two-losses) used the same seed, 40217.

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

### Calculate perplexity from individual predictions

The saved run gives you two losses per image. For the first character the model sees the picture and the question. For the digit it also sees the **correct** first letter, even when it guessed that letter incorrectly during generation. That’s called teacher forcing. It lets you compare the two models under identical conditions.

Run this from the example repository. You’ll score the same 112 images twice. The first run uses the replay adapter. The second limits the teacher’s influence using the rule you just calculated.

```sh
python3 - <<'PY'
import json
from math import exp, fsum
from pathlib import Path

runs = json.loads(Path("evidence/vision-gate-2026-12-18/summary.json").read_text())["results"]
baseline = runs["control"]["final"]
for name in ("control", "gated"):
    result = runs[name]["final"]
    assert result["manifest"] == baseline["manifest"]
    rows = result["cases"]
    hits = sum(reply == key.rsplit("-", 1)[1] for key, reply, _ in rows)
    losses = [loss for _, _, pair in rows for loss in pair]
    assert len(losses) == 2 * len(rows) == 224
    print(name, hits, "correct", round(exp(fsum(losses)/len(losses)), 4), "perplexity")
PY
```

```output
control 86 correct 1.3501 perplexity
gated 87 correct 1.3616 perplexity
```

A small change near a tie can flip the winning character. A large drop in the probability of a correct character can leave the winner untouched. Exact matches count only the first kind of change. Perplexity responds to both. Here one additional code was right while the average log loss got worse.

Compare 1.3501 with 1.3616 on these code images. Comparing either value with 14.664 on design documents would mix different tasks, contexts and target distributions.

### What if we gave the teacher credit for the right letter?

Combine the probabilities of `T` and `t` at the first position and 0.0041 becomes 0.7016. Move the lowercase probability into the uppercase slot and zero the lowercase slot so the probabilities still sum to one. Keep the digit just as it was. Eight pairs now qualified.

By this point we’d used every one of the generator’s 240 combinations. We drew the 112 evaluation codes again in Georgia and Verdana. We could test new renderings, but we’d run out of new identities.

Try comparing the replies yourself. This reads the [case experiment](https://github.com/inspiredlabs/recursive-distillation/blob/9853ec30a6b3e3250b0047caac1ff35422878f0e/docs/VISION_CASE.md) by image ID. It prints the answers that changed between right and wrong. On this set, literal and normalised scores agreed. Each ID ends in the code we drew.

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

On 112 fresh renderings in Baskerville and Trebuchet MS the [spatial reader](https://github.com/inspiredlabs/recursive-distillation/blob/9853ec30a6b3e3250b0047caac1ff35422878f0e/docs/VISION_SPATIAL.md) took us from **94 to 98**. It fixed two letters and two digits. It lost no correct answers. The language adapter stayed byte-for-byte the same. Both text scores held. The extra weights occupied 2.20 MiB.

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

## What you've accomplished

You’ve checked which characters changed, counted the correct answers you lost and measured the memory saved by removing the teacher. Now disable the specialist reader and test the questions people ask outside the experiment.
