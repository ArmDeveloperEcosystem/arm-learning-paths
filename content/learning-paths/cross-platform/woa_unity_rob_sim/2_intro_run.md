---
title: Run and understand the robot simulation
description: Operate the workcell and relate the visible transfer to waypoint control, inverse kinematics, and cargo physics.
weight: 3
draft: true
layout: learningpathall
---

## Run the default transfer

In the Unity Editor on your Windows on Arm device:

1. Press **Play** and select the **Game** tab if necessary.
2. Identify the blue cargo, green destination, orange arm, and white gripper fingers.
3. Keep the default positions for your first run and select **Run verification**.
4. Watch the arm approach, pick up, carry, and release the cargo. Wait until the transfer finishes before changing settings.

The source defines these defaults:

| Object | X | Z |
|---|---:|---:|
| Blue cargo start | 2.0 | 0.0 |
| Green destination | -2.0 | -1.5 |

X and Z are the horizontal floor axes. In the current layout, the green destination sits to the left of the base in the default camera view.

When the transfer finishes, the cargo rests inside the green destination and the interface shows **Success: cargo placed in green zone**.

![The Unity robot approaches the blue cargo, carries it to the green destination on the left, releases it and finishes with a success message. Follow the sequence to recognize the transfer stages.#center](images/robot-transfer-demo.gif "Reference Arm64 recording of the default transfer")

This Unity 6.6 recording illustrates the default transfer sequence.

## Connect the motion to the controller

The behavior is implemented in [Workcell.cs at the tutorial revision](https://github.com/odincodeshen/unity_woa_robot_workcell/blob/2f7c81faa8206083d75037162c432f1d2f240592/Assets/Workcell.cs). The following description comes from that source.

The transfer state machine selects a tool waypoint, then IK positions the visual arm. Releasing the cargo switches it to Unity physics, whose observations feed the verification report.

The controller advances through eight stages:

| Stage | Visible action |
|---|---|
| Approach cargo | Move above the pickup position |
| Lower to cargo | Bring the gripper down |
| Close gripper | Check proximity and attach the cargo by script |
| Lift cargo | Raise the carried cargo |
| Move to destination | Carry it above the green zone |
| Lower cargo | Move down while leaving room for a drop |
| Release cargo | Return the cargo to dynamic physics |
| Retract and verify | Move the tool away and evaluate the transfer |

At each stage, the tool moves toward a waypoint using [Vector3.MoveTowards](https://docs.unity.com/en-us/engine/6000.7/script-reference/unityengine/vector3/movetowards). The code then solves a two-link inverse-kinematics configuration: it derives the elbow position from the shoulder, tool position, and link lengths, and places the visual arm segments accordingly.

During carrying, the cargo is kinematic and its position follows the tool by script. On release, its [Rigidbody](https://docs.unity.com/en-us/engine/6000.7/script-reference/unityengine/rigidbody) becomes dynamic, allowing gravity and floor collisions to affect it. Watch that release transition: the carrying phase and the falling phase use different mechanisms.

This example uses visual arm positioning and scripted gripping. It does not model joint-motor torque or gripping through finger friction, and it does not use machine learning. Its controller is sufficient to exercise the scene, rendering, control loop, and cargo physics together.

## Understand the elbow-up IK solution

The waypoints and `MoveTowards` advance the tool. Inverse kinematics then finds a visual arm pose that reaches that tool position.

![In the selected bending plane, shoulder S and tool target T have midpoint M. Equal links of length L meet at the upper elbow E; height h and half the shoulder-to-target distance form a right triangle.#center](images/ik-geometry.svg "Equal-link IK geometry; the solid arm selects the elbow-up solution")

This example has two equal links of length `L = 1.8`. For a reachable, nondegenerate target, let `d` be the distance from shoulder `S` to target `T`. The elbow lies above the midpoint `M` in the chosen bending plane. Pythagoras gives its offset height:

\[
h = \sqrt{L^2 - (d/2)^2}
\]

The code uses `dir` along the shoulder-to-target line and `bend` perpendicular to it. It obtains `bend` by projecting world up onto the plane perpendicular to `dir`, selecting the upward-bending solution:

```csharp
Vector3 dir = delta.normalized;
Vector3 bend = Vector3.ProjectOnPlane(Vector3.up, dir).normalized;
Vector3 elbow = baseP + dir * dist * .5f
    + bend * Mathf.Sqrt(1.8f * 1.8f - dist * dist * .25f);
```

These expressions are from `Workcell.cs`; you do not need to edit them. The midpoint term plus the perpendicular height positions the elbow, and `Segment` places each visual link between its endpoints. The dashed arm shows the other solution in that same plane. A target directly along world up makes the projected bend direction degenerate; the example is not a general IK solver with complete joint-limit or singularity handling.

## Explore the position controls

The source provides separate X/Z sliders for **Green: destination** and **Blue: cargo start position**. Position controls are disabled during a transfer. **Reset** restores cargo to its configured starting position and preserves the coordinates; it does not restore the original slider defaults.

**Optional exercise:** After completing the default run, move only the green destination's X slider a small distance toward the base. Keep its Z coordinate and the blue cargo position unchanged. Record the displayed X/Z values, run another transfer, and compare the arm pose and final result with the default run. Restore the default layout by stopping and restarting Play Mode before continuing.

A coordinate within the slider range is not a guarantee of a valid transfer. The example does not perform collision-aware path planning or handle every reachability case.

## What you have learned

You can distinguish the state machine that selects actions, the IK that positions the visual arm, and the physics that acts after release. You can now package the same scene as a standalone Arm64 Windows application.
