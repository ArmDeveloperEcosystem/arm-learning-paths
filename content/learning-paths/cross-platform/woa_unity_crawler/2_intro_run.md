---
title: Follow a turn from observation to motion
description: Inspect the Crawler's foot contacts and joint commands, then explain how a pretrained policy uses feedback to steer toward a new goal.
weight: 3
draft: true
layout: learningpathall
---

## Watch the first turn

When the Crawler touches the first cube, the distance to the goal suddenly increases. Did the robot move backward? Use the **Episode** panel and the overhead view to find out.

An **episode** is one attempt. The project starts a random single-target episode when you enter Play Mode. Starting the five-target course replaces that episode. The Crawler must touch all five targets in one attempt.

**Manual walkthrough pending verification.** In the Unity Editor on your Windows on Arm device, try the course shown in the recording.

### Set the direction of the first target

1. Press **Play** and select the **Game** tab. Find **Route setup** in the upper-right corner. If the sliders are hidden, select **Edit route**.
2. Drag the **Distance per leg** slider until it reads **15 units**. The preset buttons skip 15.
3. Check **Bearing** below the presets. If it already reads **0°**, leave it there. Otherwise, drag the second slider to the **left end**.

![The upper slider moves from 25 to 15 units. The lower slider moves left from 90° to 0°.#center](images/route-setup.gif "The recording starts at 90° to show the adjustment. The default is 0°.")

**Bearing** sets the direction from the starting point to the first cube. At **0°**, the cube is along the scene's **+Z** axis. At **90°**, it is along **+X**. Rotating the camera changes your view of these directions. The new settings take effect when you start a route.

Each new station lies another 60° around the starting point. At 15 units per section, the five straight sections add up to **75 units**. The distance the body travels depends on how the robot turns.

### Watch the feet at the first cube

1. Select **AI Inspector (I)** at the top left. Look for the **Foot** column in the lower-left panel. The button at the top now reads **Walking check (I)** because it names the panel you can switch to.
2. Select **Start 5 targets** in the upper-right corner. Check that **Reached** reads **0 / 5**. Watch the four feet switch between **Air** and **Ground** as the Crawler approaches the cube.
3. When **Reached** changes to **1 / 5**, press **P** to pause. Press **M** for the overhead view. Compare the solid blue trail with the dashed green route, then press **P** to resume.

![The AI Inspector shows foot contacts during the approach. The view switches overhead at the first cube and the Crawler completes all five targets.#center](images/ai-inspector.gif "Automated Arm64 Player recording with yellow outlines to highlight the controls and progress")

![Three overhead frames show the approach, the new target on the right and the curved path back toward it.#center](images/first-turn.png "The first change of direction on the 15-unit course")

### Read the change in distance

In two consecutive frames of the recording, **To goal** rose from **2.4** to **14.1 units** while **Path** increased from **13.3** to **13.8 units**. **Reached** changed from **0 / 5** to **1 / 5** and the episode number stayed at **2**. The [episode controller](https://github.com/odincodeshen/unity_woa_crawler_inference/blob/976467ec74489915aa17b7bb616d82140b3a1aab/Assets/CrawlerDemo/CrawlerEpisodeController.cs) had moved the cube to station two. Your readings can vary.

| Watch this field | What changes at the turn |
|---|---|
| **To goal** and **Path** | The first measures horizontal distance to the current cube. The second accumulates horizontal body travel across all five stations. |
| **Leg** and **Total** | The 30-second timer restarts for each section. Total simulated time continues. Here, **Leg** means one section of the route. |
| **Speed** and **Efficiency** | Speed shows smoothed horizontal motion and reads zero when paused. Efficiency divides the sum of the body's straight-line displacements on each section by the distance traveled. It includes the current section. A high percentage alone cannot tell you whether the robot touched the cube. |

The green dashes join target centers. The blue line traces the **body**. A foot can trigger the next target before the body reaches the corner. Momentum also carries the Crawler forward as it turns. Switch back to **Follow (M)** to watch the legs. Use **Reset view (V)** if you lose sight of the robot.

If the run ends before you can pause, press **N** to repeat the route. Press **P** when the robot approaches the first cube. With the simulation paused, right-drag in the 3D view to orbit the robot or scroll to zoom in.

## Trace one decision

![Unity supplies 32 observations to a CPU policy. Its 20 actions drive eight joints. Physics changes the state the policy observes next.#center](images/control-loop.svg "The control loop runs throughout the episode")

The camera gives you a view of the robot. The policy receives numbers from the simulation. Changing your viewing angle leaves those inputs unchanged.

### What can the Crawler sense?

Open [CrawlerAgent.cs](https://github.com/odincodeshen/unity_woa_crawler_inference/blob/976467ec74489915aa17b7bb616d82140b3a1aab/Assets/ML-Agents/Examples/Crawler/Scripts/CrawlerAgent.cs). Find `CollectObservations` and `CollectObservationBodyPart`. The 32 values arrive in a fixed order. A velocity vector occupies three slots and a quaternion, which describes a rotation, occupies four.

| Slots (starting at 0) | Count | What the policy receives |
|---|---:|---|
| 0 | 1 | Magnitude of the difference between the desired and average velocity vectors |
| 1–3 | 3 | Average velocity across the body and eight leg segments, expressed in the goal frame |
| 4–6 | 3 | Desired velocity in the same frame |
| 7–10 | 4 | Rotation from the body's forward direction to the direction of the goal |
| 11–13 | 3 | Target position relative to the goal frame |
| 14 | 1 | Downward ray distance divided by 10, or 1 if the ray misses |
| 15 | 1 | Body contact with the ground |
| 16–31 | 16 | Eight pairs of ground contact and normalized drive limit, upper then lower for each leg from 0 to 3 |

The **goal frame** is a reference object near the body that faces the target on the ground plane. When the cube moves, the frame turns. Even if the body still points in the old direction, the rotation needed to face the new goal changes. Find these two inputs in the source.

```csharp
sensor.AddObservation(Quaternion.FromToRotation(body.forward, cubeForward));
sensor.AddObservation(m_OrientationCube.transform.InverseTransformPoint(m_Target.transform.position));
```

At each decision, Unity ML-Agents supplies this observation vector to the pretrained `Crawler.onnx` policy. The inference worker on the Arm CPU calculates 20 continuous actions. The network weights stay fixed.

### How do 20 values control eight joints?

![Four legs each have an upper joint with two rotation inputs and a lower joint with one. Both joints also have a drive limit.#center](images/joint-map.svg "Follow one leg from the body to the foot")

Find **Rotation targets** and **Drive strengths** under **Pretrained policy**. The 12 green bars show the rotation commands in `OnActionReceived`. The eight blue bars show drive commands. Within each group, the four upper legs come first, followed by the four lower legs.

| Action indices | Controls | Leg 0 example |
|---|---|---|
| 0–7 | Two rotation values per upper joint | 0 and 1 |
| 8–11 | One rotation value per lower joint | 8 |
| 12–15 | Upper drive limits | 12 |
| 16–19 | Lower drive limits | 16 |

These two calls appear in different parts of the method. The index advances each time the controller reads a value.

```csharp
bpDict[leg0Upper].SetJointTargetRotation(continuousActions[++i], continuousActions[++i], 0);
// Other rotation commands consume the remaining rotation values.
bpDict[leg0Upper].SetJointStrength(continuousActions[++i]);
```

In [JointDriveController.cs](https://github.com/odincodeshen/unity_woa_crawler_inference/blob/976467ec74489915aa17b7bb616d82140b3a1aab/Assets/ML-Agents/Examples/SharedAssets/Scripts/JointDriveController.cs), the controller maps each rotation command into the joint's allowed range. Read the **Leg 0** row in **AI Inspector**. **Upper** and **Lower** show the limits set by actions 12 and 16. A strength command of −1 maps to 0%, 0 to 50%, and +1 to 100% of the configured maximum. These limits describe how strongly the drive can act. They cannot tell you the force at the foot.

## Connect the controls to the ground

A [joint drive](https://docs.unity.com/en-us/engine/6000.7/manual/physics-section/physics-overview/joints-section/create-configurable-joint/class-configurable-joint) tries to rotate a segment toward its target within the drive limit. When a planted foot pushes backward, friction can push the robot forward. The ground also supports its weight. A foot in the air cannot provide that same push against the floor.

Watch the **Foot** column for one leg. **Ground** means the lower segment is touching the floor. **Air** means it is clear. Compare the upper and lower limits while the leg changes contact. The simulation updates the velocities, orientation and contacts. Those values feed the next decision. This feedback lets the policy respond as the Crawler turns.

Select **Walking check (I)** to restore the verification controls. The inspector reads the simulated state without changing the policy.

## Read the outcome

**SUCCESS** at **5 / 5** means the Crawler touched all five cubes. Only the lower legs may touch the floor. Body or upper-leg contact ends the attempt with **FAILED**. Each target allows 30 simulated seconds before **TIMEOUT**. The scene freezes at the result.

Press **N** after the attempt ends to repeat the configured route. In random mode, **N** starts a new random episode. The same policy runs again with unchanged weights. See the [demo controls and camera guide](https://github.com/odincodeshen/unity_woa_crawler_inference/blob/976467ec74489915aa17b7bb616d82140b3a1aab/docs/DEMO.md) for the remaining controls.

**Optional exercise pending manual verification.** Select **Edit route**, set the distance to **25**, keep the bearing at **0°**, and start another five-target course. Compare **Path**, **Efficiency** and **Total** with the 15-unit run. The reference route now covers 125 units. Which corner shows the greatest separation between the blue trail and the green route?

![The overhead view shows the body path bending around corners on the 25-unit route.#center](images/five-target-route.png "A separate automated five-target run")

## What you've learned

You can trace a change of direction from the new target through the observation vector, CPU inference, joint drives and ground contact. Next, build a standalone Arm64 Player and verify how it runs outside the Editor.
