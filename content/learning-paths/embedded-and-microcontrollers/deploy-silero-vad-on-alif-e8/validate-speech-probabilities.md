---
title: Check recorded results and live speech response
description: Compare every recorded-audio probability with the host reference, then check microphone response, display updates, and capture progress.
weight: 7
layout: learningpathall
---

## Compare the recorded-audio results

The validation app runs the embedded clip once, prints 79 probabilities, then replays the results on screen. The end of a complete log looks like:

```output
I [executorch:main.cpp:312 main()] PROB 2.496 0.094074 silence
I [executorch:main.cpp:331 main()] 2 segments, 79 frames, 2.5s
I [executorch:main.cpp:337 main()] Speech: 56/79 frames (70.9%)
I [executorch:main.cpp:343 main()] Model executed successfully.
I [executorch:main.cpp:344 main()] Display: looping visual replay of prerecorded results; no new inference
```

Capture one complete run without allocation, operator, NPU, or display errors. Then compare the saved log with the reference from your export:

```bash
python "$EXECUTORCH_ROOT/examples/arm/silero_vad_example_ethos_u/runtime/compare_vad_probs.py" \
  --expected "$SILERO_OUTPUT/expected_probs.bin" \
  --actual-log "$SILERO_OUTPUT/validation/alif-silero.log" \
  --threshold 0.5 \
  --atol 0.25 \
  --mean-atol 0.02 \
  --max-threshold-mismatches 0
```

The output is similar to:

```output
Compared 79 probability values
Max abs error: 0.000000 at frame 69
Mean abs error: 0.000000
Threshold mismatches at 0.500: 0
Validation passed
```

The command checks every probability, enforces the maximum and mean error limits, and allows no changed speech/quiet decisions at `0.5`. Your measured errors can differ. Missing or extra values, non-finite values, or exceeded limits make it fail. Check matching model, reference, audio, and firmware inputs before changing tolerances.

This confirms deployment agreement on the recorded input. It doesn't measure accuracy on unseen speech.

## Switch to the live microphone app

In the programming terminal, use the function saved in `$ALIF_WORK/programming-functions.sh`:

```bash
source "$ALIF_WORK/programming-functions.sh"
prepare_silero_package live "$SILERO_LIVE_BUILD"
```

Repeat [Program and check both files](../program-the-board/#program-and-check-both-files) with this new `MRAM_RUN`. Both live payloads need their own matching readbacks.

In the capture terminal, stop the previous capture and select the live log:

```bash
export SILERO_MODE=live
export SILERO_RUN_DIR="$SILERO_OUTPUT/$SILERO_MODE"
python -u -m serial.tools.miniterm "$ALIF_CONSOLE" 115200 --raw \
  2>&1 | tee "$SILERO_RUN_DIR/alif-silero.log"
```

With capture running, boot from the programming terminal:

```bash
"$JLINK_COMMANDER" -AutoConnect 0 -NoGui 1 -ExitOnError 1 \
  -CommandFile "$MRAM_RUN/03-reset-probe-only.jlink"
```

The live app identifies its microphone input, then prints `LIVE frame=...` diagnostics about once per second. Live mode runs continuously, so it has no final completion message.

## Check the display and speech response

Compare your screen with the [live dashboard image](../understand-the-system/#read-the-live-dashboard). Keep capture running for at least one minute while you perform these checks:

1. Look for **SILERO**, **LIVE VOICE ACTIVITY**, and **ON-BOARD MICROPHONE**, with an advancing frame count and graph. **PRERECORDED CLIP** means the validation image is still installed.
2. Alternate about five seconds of quiet with five seconds of ordinary speech near the board. Repeat a few times. The microphone level should rise with your voice, and speech should produce a **SPEECH** indication before returning to **QUIET** during pauses.
3. Check that the graph changes and segment count increases as speech starts. The display shows raw window decisions, so brief changes near pauses are expected.
4. Check that `gain=50x` appears in the log. Watch `clipped`, the cumulative count of samples at the PCM limit. An increasing count means the input is saturating; reduce the sound level or investigate gain before assessing speech quality.

Direct sound toward the microphones shown in your board's user guide. VAD detects speech patterns, so loud non-speech sounds aren't a reliable test. Keep any capture, display, or NPU errors in the saved log.

## Check sustained audio capture

Stop the capture with **Ctrl+]**, then summarize the log:

```bash
python "$MRAM_HELPER" check-live \
  --log "$SILERO_OUTPUT/live/alif-silero.log"
```

A healthy capture gives output similar to:

```output
Capture progress: 31.250 windows/s; expected about 31.25
Processed audio / wall time: 1.0000
Maximum reported buffered blocks: 2 / 8
Hardware gain: [50]x
Clipped PCM samples since boot: 38
New clips between first and last diagnostic: 0
Reported inference range: 1..2 ms
```

Each window represents 32 ms of audio. A sustained rate near 31.25 windows per second and an audio/wall-time ratio near one show that processing keeps up. A lower rate, growing backlog, or reported errors need investigation. The helper rejects malformed data, counter resets, and near-exhausted buffers; inspect the reported rate and clipping counts as well.

A nonzero clipping count includes earlier samples; compare its change during your test. The sample output has no new clips during the measured interval, despite a nonzero total. Timing and counts vary with your board and acoustic conditions.

Reported inference time covers model execution and output retrieval, including CPU work. It excludes microphone waiting and display rendering. The vendor driver doesn't expose a complete overflow count, so these checks establish capture health rather than proving every audio sample was preserved. UART samples only one window per 32 model calls; use the physical display and microphone level as well when checking response.

## What you've accomplished

You've checked all recorded-audio probabilities, then verified live microphone response, visible display updates, and sustained capture. You can now use VAD as an input to a larger audio application. Use separate labeled recordings to evaluate speech accuracy; the [troubleshooting section](../troubleshoot/) covers failures in this deployment flow.
