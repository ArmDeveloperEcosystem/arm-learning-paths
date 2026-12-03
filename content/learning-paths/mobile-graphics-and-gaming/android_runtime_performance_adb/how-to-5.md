---
title: Capture performance data
weight: 6

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Configure model backend
Now that you have all of the monitoring assets in place, you are ready to capture some real performance data.

On your target device, open PhotoTalk. Confirm that you have at least one non-sensitive image available to use during the benchmark.

![Screenshot of the chat UI which appears when you first open PhotoTalk with the Image selection and settings buttons highlighted#center](phototalk_chat.png "Figure 4. Screenshot of PhotoTalk chat screen")

You can access the settings menu by tapping the cog icon in the UI. Open the settings and verify that the application has detected the model you pushed. You should see the following path under **Model File Path (.litertlm)**: `/sdcard/Download/gemma-4-E2B-it.litertlm`.

{{% notice Tip%}}
The application will display a warning if it cannot find a model at the specified model path. If the warning appears, double check that you have pushed the model and that it is labelled correctly.
{{% /notice %}}

In this menu you can also select from the following hardware backends:
- CPU
- GPU
- NPU

Select **CPU** for the first run. You can repeat the workflow with **GPU** if your device supports it. NPU requires compatible hardware, a device-specific model, and additional runtime libraries, so do not select it for this Learning Path.

Tap **Initialize Engine** and wait for the status message `LiteRT-LM Ready (CPU). Select an image!`. If you chose GPU, check the status message carefully: PhotoTalk falls back to CPU when GPU initialization fails, and the message reports the backend that actually initialized.

![Screenshot of the settings menu in the PhotoTalk application with hardware backend, model path and initialisation confirmation highlighted#center](phototalk_config.png "Figure 5. Screenshot of PhotoTalk settings")

## Capture performance data
Update the duration inside your 'Runtime Monitoring' notebook section to five minutes as shown here:
```python
DURATION_SECONDS = 300
```

Run the cell and carry out the following benchmark manually for the five-minute duration:
1. Keep PhotoTalk open on your target device.
2. Tap **Select Image** and choose a picture. This starts the first inference automatically.
3. Ask the model a question about the image.
4. Repeat step 3 or upload a new picture to the chat and continue asking questions.

{{% notice %}}
This Learning Path uses a manual benchmark. For longer tests, automate application use with a script or by modifying the application source code.
{{% /notice %}}

After five minutes, the script saves the extracted data in `$WORK/data/`.

Keep the screen brightness, selected backend, network state, and foreground applications unchanged when comparing multiple runs. The power estimate includes the display, radios, operating system, and other device activity; it is not app-only power.

## What you've accomplished and what's next
You have captured performance data from a five-minute manual benchmark. The data describes how the hardware of your target device was performing during the benchmark. Next, you will visualise the data to interpret the results.
