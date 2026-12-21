---
title: "Recursive Distillation Lowers Perplexity"
description: "Calculate perplexity, examine token coverage and mix a frozen predecessor with a fixed teacher."
weight: 4
layout: "learningpathall"
---

## What did we buy for 205 MiB?

On 17 December we tried the idea in `arm-bricks`. The larger folder held the 4-bit version of Qwen3-VL-2B. The smaller one held the 3-bit version. An early comparison suggested the smaller model could write 273 tokens a second against 236 for the larger one. We’d lost the timing log and the prompt settings. I wanted a number I could check.

The latency lab already had a script called `evals/llm_perplexity.py`. Give it a passage of text and it asks the model, at each position, how much probability it gave the token the author actually wrote next.

If the next token is “left” and the model gave it a probability of 0.5, the cost is −log(0.5), about 0.69. Give it 0.01 and the cost jumps to 4.61. An answer the model was certain couldn’t happen gets expensive very quickly. Average those costs and exponentiate the result and you have *perplexity*. Lower is better.

## Calculate perplexity before you trust it

Try a passage with just three target tokens. Suppose your model assigned the correct tokens probabilities of 0.5, 0.25 and 0.125. The first token cost one bit of surprise, the second two and the third three. You’d expect an average of two bits, or a perplexity of four.

Run this from the [example repository](/learning-paths/laptops-and-desktops/recursive-distillation/validating-the-method/#try-the-first-question). First check that small example. Then use the saved mean negative log likelihood (NLL) for a real 3-bit adapter. The example uses natural logs, so the inverse operation is `exp`.

```sh
python3 - <<'PY'
import json
from math import exp, fsum, isclose, log
from pathlib import Path

p = [0.5, 0.25, 0.125]
losses = [-log(probability) for probability in p]
print("Toy perplexity", round(exp(fsum(losses) / len(losses)), 3))

path = Path("evidence/vision-gate-2026-12-18/summary.json")
record = json.loads(path.read_text())["results"]["control"]["design"]
score = exp(record["mean_nll"])
assert isclose(score, record["perplexity"], rel_tol=1e-9)
print(record["tokens"], "tokens", round(record["mean_nll"], 6), "nats", round(score, 3), "perplexity")
PY
```

```output
Toy perplexity 4.0
32768 tokens 2.685381 nats 14.664 perplexity
```

The second calculation checks the conversion from a recorded mean. It doesn’t run inference. Later, you’ll calculate the mean yourself from individual character losses and compare it with the number of correct answers.

## Check which tokens actually count

Here’s the part of the [portable scorer](https://github.com/inspiredlabs/recursive-distillation/blob/9853ec30a6b3e3250b0047caac1ff35422878f0e/scripts/eval_perplexity.py) worth looking at twice. This is an excerpt from its MLX loop.

```python
chunk = mx.array(ids[i * seq : (i + 1) * seq + 1])[None]
logits = model(chunk[:, :-1])
loss = nn.losses.cross_entropy(logits.astype(mx.float32), chunk[:, 1:], reduction="sum")
```

Set `seq` to 512. The slice takes **513** tokens. The first 512 go into the model. Slide the same strip of text one place to the left and you have the 512 answers. The last token becomes the first piece of context for the next window. We scored each target once.

![Of 14 design documents, only the first seven and part of the eighth contribute to the 32,768 predictions. Document four supplies nearly 43%.#center](held-out-text.svg)

If you score windows of different lengths, add their negative log likelihoods and divide by the total number of target tokens **before** exponentiating. Averaging the windows’ perplexities gives a different answer. For example, the first two tokens above have perplexity 2.83 together. The last has perplexity 8. Averaging those two scores gives 5.41 instead of 4.

Keep the tokenizer, file order, separator, window size and context resets identical. A different tokenizer can break one word into a different number of targets. A different file order can change which words you evaluate at all.

I’d been describing this as a test on 14 design documents. When I counted the tokens, I found that the evaluator had indeed opened all 14. It had stopped scoring partway through the eighth. One file, `brick_manager.md`, supplied 13,953 of the 32,768 predictions.

So I’d keep that test exactly as it is for comparison with the [original results](https://github.com/inspiredlabs/recursive-distillation/blob/9853ec30a6b3e3250b0047caac1ff35422878f0e/docs/VALIDATION.md#compare-the-right-checkpoints). For the next one I’d also take windows from every file and report the score for each. Imagine discovering that your excellent average came mostly from reading the instructions for one printer.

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

In the [trainer](https://github.com/inspiredlabs/recursive-distillation/blob/9853ec30a6b3e3250b0047caac1ff35422878f0e/scripts/train_kd.py) the vocabulary is much larger. It converts each model’s scores to probabilities **before** averaging them. It stops the gradient through that target, then adjusts the student to reduce cross-entropy. A token ID has to mean the same thing to both models. The script compares the tokenizer files byte for byte before spending a training step.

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

## When should the previous student get a vote?

Imagine hearing “Lend me your ear for ten minutes”. Would you insert a comma after “minutes”? Across 216 paired transcriptions, that comma was the only difference between two training methods. Both versions got every word of that sentence right.

We reduced [Cohere Transcribe 2 Nano](https://huggingface.co/inspiredlabs/Cohere-Transcribe-2-Nano-532MB-Comparison) from 912.15 MB to 532.06 MB of stored weights using INT8 quantization and a small learned correction. To test the correction, we started three runs from the same first student. Each got 64 more updates. Only the rule for choosing the training target changed.

* **Teacher only** gave the previous student no vote.
* **Fixed mixing** gave it a 25% vote on every token.
* **Selective mixing** gave it that vote only when it ranked the reference token first and assigned it a higher probability than the teacher did. The teacher supplied the whole target elsewhere.

Run this from your example checkout. It uses the saved scores and Python’s standard library.

```sh
python3 scripts/check_cohere.py
```

Look at the final four lines. The test covers 72 recordings from 12 new speakers. We repeated the comparison with three different orders of training examples.

```output
direct       1.6630 mean perplexity, word edits [12, 12, 12] / 849
fixed        1.6696 mean perplexity, word edits [12, 12, 14] / 849
gated        1.6562 mean perplexity, word edits [12, 12, 12] / 849
Perplexity reduction vs teacher-only 0.41%
```

Would you promise a user fewer corrections? On LibriSpeech, selective mixing improved perplexity in all three runs. Each run still had 12 edits in 849 words.

## Does the English result travel?

Suppose your customer dictates in Japanese and English. Which result would you use to decide whether to ship the second round? Check the same two students on [FLEURS](https://huggingface.co/datasets/google/fleurs), a collection of sentences read in many languages. We used the 14 languages supported by Cohere. Both students were frozen before the test.

Run the comparison from the same checkout. It reads the saved language totals.

```sh
python3 scripts/check_fleurs.py
```

```output
FLEURS: 9,911 recordings, 14 languages, 499,149 reference tokens
teacher: perplexity 1.22048, CER 2.168%, WER 3.654%, 17,183 character edits
nano: perplexity 1.27665, CER 2.998%, WER 5.285%, 24,533 character edits
int8: perplexity 1.27665, CER 2.997%, WER 5.275%, 24,524 character edits
first: perplexity 1.27637, CER 2.995%, WER 5.268%, 24,513 character edits
direct: perplexity 1.27843, CER 2.995%, WER 5.276%, 24,526 character edits
half: perplexity 1.27761, CER 2.996%, WER 5.275%, 24,530 character edits
fixed: perplexity 1.27812, CER 2.995%, WER 5.275%, 24,521 character edits
gated: perplexity 1.27852, CER 2.995%, WER 5.274%, 24,512 character edits
Lower gated perplexity in ja_jp, pl_pl
Primary error: 4 lower, 5 tied, 5 higher
```

The final two lines compare `gated` with `direct`. CER averages character error rates across 14 languages. WER averages word error rates across 11.

Start with the first two rows. The full teacher gives you a reference for accuracy. Original Nano tells you what the smaller download has to replace. The released checkpoint made 21 fewer character edits than original Nano over 32.73 hours of audio. That difference falls within sampling uncertainty. The clearest gain is the 380.09 MB saved on disk.

Now compare `first` with `gated`. Round one had the lowest perplexity of the six compressed variants. If reducing perplexity was your reason for training another round, this test gives you a reason to stop at round one.

Read the [Japanese and English rows](https://github.com/inspiredlabs/recursive-distillation/blob/954c0fe5e28578db68330d35d44d674654c88dd0/docs/COHERE_GATED.md#results-by-language). In Japanese, the gated model assigned more probability to the reference but made slightly more character errors. In English, perplexity rose and word error rate stayed at 4.632%. The choice of recording set matters even when you keep the language fixed.

The models returned identical text on 9,815 recordings. The remaining 96 accounted for 14 fewer character edits overall, a difference small enough that the paired confidence interval included zero. For Mandarin, Japanese and Korean we counted character errors as the primary measure. For the other languages we counted word errors.

The 41.67% storage saving came from quantization. Both students fit the same storage budget. Before you ship one, test the languages your customers use and set a limit on how much their error rate can rise.

## What you've learned

In the Qwen experiment, the stronger run reduced perplexity by 6.16% relative to 16.485. The 4-bit teacher still scored 12.703. Those are two different comparisons. Your student can improve and still fall short of the model you want it to replace.

We had one more problem. What had we actually asked the model to do?
