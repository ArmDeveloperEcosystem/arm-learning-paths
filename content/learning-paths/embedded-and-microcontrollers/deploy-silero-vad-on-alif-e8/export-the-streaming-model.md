---
title: Export the streaming VAD model
description: Export a quantized Silero VAD model and matching recorded-audio probabilities for the board comparison.
weight: 4
layout: learningpathall
---

## Download the model and audio

Keep the Python environment from the previous section active. Use the model and recording from the same pinned Silero revision:

```bash
cd "$EXECUTORCH_ROOT"
curl --fail --location \
  --output "$SILERO_OUTPUT/silero_vad.jit" \
  https://raw.githubusercontent.com/snakers4/silero-vad/dbacf536adadf42210f37ae50fbaf75f6235b3cf/src/silero_vad/data/silero_vad.jit
curl --fail --location \
  --output "$SILERO_OUTPUT/test.wav" \
  https://raw.githubusercontent.com/snakers4/silero-vad/dbacf536adadf42210f37ae50fbaf75f6235b3cf/tests/data/test.wav
```

Keep the upstream license with any redistributed model or audio. Create the short clip that the validation firmware will embed:

```bash
python examples/arm/silero_vad_example_ethos_u/model_export/generate_smoke_audio.py \
  --source-wav "$SILERO_OUTPUT/test.wav" \
  --output "$SILERO_OUTPUT/validation.wav"
```

The output is similar to:

```output
Trimmed '.../test.wav' to '.../validation.wav' (40000 samples from 0.000s)
```

The clip contains 2.5 seconds of mono audio at 16 kHz.

## Export the model and reference together

The exporter quantizes the model for the E8 NPU and generates reference probabilities for the clip. It also preserves the model's initial streaming state. Use the full recording for calibration and the short clip for comparison:

```bash
set -o pipefail
python examples/arm/silero_vad_example_ethos_u/model_export/export_silero_vad_ethos_u.py \
  --jit-model "$SILERO_OUTPUT/silero_vad.jit" \
  --calibration-audio "$SILERO_OUTPUT/test.wav" \
  --validation-audio "$SILERO_OUTPUT/validation.wav" \
  --output-path "$SILERO_OUTPUT/silero_vad_ethos_u.pte" \
  --expected-output-path "$SILERO_OUTPUT/expected_probs.bin" \
  2>&1 | tee "$SILERO_OUTPUT/export.log"
```

After compiler diagnostics, the output ends with a line similar to:

```output
Exported model saved to /your/workspace/model-and-builds/silero_vad_ethos_u.pte
```

Keep these files together:

| File | Purpose |
| --- | --- |
| `silero_vad_ethos_u.pte` | Model used by both firmware configurations |
| `expected_probs.bin` | Matching host probabilities for the recorded clip |
| `validation.wav` | Audio embedded in the validation firmware |

If you re-export the model, regenerate the reference and rebuild the firmware with the matching files.

## Check the exported files

Use the helper to check the model interface, NPU delegates, streaming state, audio format, and reference length:

```bash
python "$MRAM_HELPER" check-model --output-dir "$SILERO_OUTPUT"
```

The expected output is:

```output
Model: float32 audio input; 2 Ethos-U delegates; CPU state operators present
Reference: 79 finite probabilities; validation audio: 40000 samples
```

CPU operators are expected: they handle state updates and conversions alongside the NPU. The live application uses this same model with microphone audio.

The reference checks agreement with the quantized model on this clip. Calibration and validation audio overlap here, so this comparison doesn't measure accuracy on unseen speech.

## What you've accomplished

You've exported one model for both firmware modes and checked its matching audio and reference. Next, build the recorded-audio and live microphone configurations.
