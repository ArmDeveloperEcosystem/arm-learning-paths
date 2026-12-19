---
title: Extend the MicroDuck search application
description: Explore how to plan detours from depth readings, recognise unfamiliar signs and add new movements to MicroDuck with a trained policy.
slug: extend-the-application
weight: 5
layout: learningpathall
---

## Give MicroDuck a choice of routes

MicroDuck can already decide when to leave the aisle and when to rejoin it. But currently, the controller always defaults to a detour on the right. If a crate blocks that route, MicroDuck stops even when there’s space on the left.

A useful first extension would be to let MicroDuck check both sides. You can keep the pretrained walking policy and change how `navigate` in `mission.py` selects waypoints.

1. **Create a gap.** In `venue.py`, position the equipment case so MicroDuck has room to pass between the case and the chairs. Place a crate on the right.
2. **Check both directions.** Replace the single `RIGHT_BYPASS` destination with two candidate routes. A negative offset from `AISLE` takes MicroDuck to the right and a positive offset takes it to the left. Use `check_path` before each move.
3. **Handle a blocked route.** If MicroDuck has already turned into the right-hand route, check the way back before returning to the aisle to try the left. Stop if a check is inconclusive or both routes are blocked.

## Plan a route from depth readings

Choosing between two fixed offsets still limits which gaps MicroDuck can use. A more flexible controller could build a map as it walks and calculate a route through the available space.

[Arm’s Robotics Capability Framework (RCF)](https://www.arm.com/markets/robotics/robotics-capability-framework) helps you break this extension into capabilities you can develop and test separately.

| RCF capability | What MicroDuck does now | What you could add |
| --- | --- | --- |
| Perception | Checks the depth grid while facing the next waypoint. | Combine readings from several head angles to detect obstacles outside the first view. |
| Localization & Mapping | Estimates its position relative to a known start. | Use the sensor’s position and orientation to plot depth readings on a floor grid. Mark cells as free, occupied or unknown. |
| Decision-Making | Checks a predefined route and a right-hand bypass. | Find a path through free cells with enough clearance for MicroDuck. Pass the resulting waypoints to `walk_to`. |
| Physical Action | Checks the path between movements. | Monitor depth while walking and interrupt the movement if the path becomes blocked. |

## Adapt perception to a new venue

### Read unfamiliar seat numbers

The plaques in the simulation share a typeface and contrast. Under these conditions, template matching is easy to inspect and requires little computation. You can examine `scores` in `match_digits` to see which shapes the reader confused.

For venues with different signs, compare the existing reader in `perception.py` with a **text recognition model** trained on similar images. An ONNX model can use the same ONNX Runtime installation on the Arm CPU.

### Wait for a person to pass

Depth tells MicroDuck whether the aisle is blocked. An **object detection model** could use the RGB image to distinguish a person from a bag.

You could change `mission.py` to wait when a person steps into the aisle, then check the depth grid again before moving. A useful test is a person who walks away but leaves a bag behind. MicroDuck should still detect the obstruction and look for a detour.

## Adapt the search to a new task

The same search strategy could help MicroDuck find a numbered object on a shelf. Retrieving that object would require a new movement. You could try using MicroDuck's beak to achieve this, with a new `pick_up` function.

## Try, train and share a MicroDuck policy

The victory spin in `navigation.py` combines turns and head movements. To replace it with a bow, you could train a policy that coordinates the joints while MicroDuck leans forwards and returns upright.

1. **Try a community policy.** Browse [Pollen Robotics’ policy gallery](https://pollen-robotics.com/microduck/policies/) and select **Try in the simulator**. You can explore different movements in the [MicroDuck Sandbox](https://huggingface.co/spaces/pollen-robotics/microduck-simulator) from your browser.
2. **Train your own movement.** Follow the [quick start in Pollen’s open-source training repository](https://github.com/pollen-robotics/microduck_rl#quickstart). For a bow, reward MicroDuck for leaning forward, keeping both feet planted and returning upright.
3. **Test and share it.** Export the policy to ONNX and try it in simulation. Check that MicroDuck can finish the bow and walk away without losing its balance. Follow [Pollen’s publishing guide](https://github.com/pollen-robotics/microduck_rl#publishing-a-policy) to share the policy, its manifest and instructions on the Hugging Face Hub.

## What changes on a physical robot?

The example uses Pollen’s MicroDuck services in simulation. To run the application on physical hardware, you would need to connect to the robot’s services, replace simulation-specific monitoring and validate sensor calibration, odometry and motion timing. The controller’s search rules and perception algorithms provide a starting point for that work.

## What you've accomplished

You’ve deployed pretrained motion policies on a CPU and traced how MicroDuck uses sensor readings to navigate a concert venue. You can now adapt and extend the example to support more capabilities and tasks.

To try another simulated Hugging Face robot, [build a Reachy Mini MuJoCo simulation on Raspberry Pi](/learning-paths/cross-platform/build-a-reachy-robot-app-on-pi/).
