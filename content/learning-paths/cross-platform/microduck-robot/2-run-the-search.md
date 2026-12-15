---
title: Navigate obstacles and recognise seat numbers
description: Run a MuJoCo simulation and see how MicroDuck uses depth to avoid obstacles and digit templates to read seat numbers.
slug: run-the-search
weight: 3
layout: learningpathall
---

## Add perception capabilities to the application

You’ll now combine the walking policy with depth sensing, localization and number recognition. A Python controller uses these capabilities to navigate around obstacles and change MicroDuck’s viewpoint when a seat number is obscured. The application communicates with three MicroDuck daemons running in the same container:

- **Motion and localization.** `robotd` runs the motion policies and estimates MicroDuck’s position and heading from joint measurements and inertial sensors.
- **Depth sensing.** `tofd` is the **time-of-flight (ToF) daemon**. It supplies an 8 × 8 grid of distances, one for each zone in the sensor’s field of view. In this example, MuJoCo simulates those distances. The controller uses the grid to check whether anything blocks the aisle without having to identify the object.
- **Number recognition.** `mediad` supplies colour images from the simulated head camera. OpenCV and NumPy compare visible shapes with digit templates. If the reader can’t confirm a two-digit number, the controller asks MicroDuck to sit and look again.

## Scenario: finding the right seat at a concert

MicroDuck has a ticket for **seat 13**. It knows where the first chair is and how far apart the chairs are. The numbers are out of order, so it has to read each chair's plaque. A bag and an equipment case obstruct the aisle and MicroDuck does not know about them in advance. At the second chair, a spectator’s shoes hide the seat number. MicroDuck will use its capabilities to solve these various problems.

| Capability | How the application provides it |
| --- | --- |
| Walk and balance | The pretrained walking policy controls the joints. |
| Sit down and stand up | The pretrained sit/stand policy changes the robot’s posture. The controller requests a seated view when it cannot confirm both digits while standing. |
| Read a number | OpenCV and NumPy compare the visible digits with templates. |
| Detect an obstacle | Python checks distances from the time-of-flight sensor. |
| Estimate position and heading | `robotd` combines joint and inertial measurements. |
| Reach the next chair | Python calculates waypoints from the starting position and chair spacing. |
| Decide when to detour or sit | Python applies rules to the sensor readings. |
| Celebrate a match | Python requests a sequence of turns and head movements. |

The policies control **how** MicroDuck moves. The rules in `mission.py` decide **when** to request each movement.

## Run the seat search

Run the search from `/lp` in the same container you used for the walking exercise. When you see `Rendering`, the search has finished and the simulator is generating the replay. This can take several minutes.

```bash
python mission.py seat-13
```

Wait for the command to finish. On the last line of terminal output, check that `found`, `detour`, and `upright` are `True` and `obstacle_contact_s` is `None`.

Compare the readings in your terminal with the four views below. A reading of `None` means the application couldn’t confirm a two-digit number.

| View | Expected reading |
| --- | --- |
| First chair | `17` |
| Second chair, standing | `None` |
| Second chair, seated | `12` |
| Third chair | `13` |

The controller applies the same rules at every chair.

1. Try to read both digits while standing.
2. If the reader can’t confirm a number, sit at the same inspection point and look again. Stand back up after the check.
3. If the number matches the target, celebrate and end the search. If the number is unreadable or doesn’t match, continue to the next chair.

If MicroDuck reaches the end of the row without confirming the target, the search ends with `found` set to `False`.

If an obstacle blocks the aisle, the controller checks for a detour on the right. Depth readings determine where to turn right out of the aisle and when to rejoin it. MicroDuck checks the path every 45 cm. If the way forward on the right is also blocked, it stops.

Open `runs/robotd/seat-13/seat-search.mp4` in the project folder on your host computer. The replay shows the room and MicroDuck’s head camera side by side at simulation speed.

For later runs, add `--no-video` to save the readings and trajectory without updating the MP4.

![Overhead simulation view with three chairs spaced 1.8 m apart. MicroDuck starts at the first chair and follows the aisle around a bag and an equipment case.#center](assets/chair-row.png "The teal line illustrates the route. The exact turns can vary between runs.")

### Inspect the first chair and avoid the bag

![The digit reader confirms 17. The controller compares it with 13 and keeps searching. The 8 × 8 grid shows 21 nearby returns in the lower rows, so the controller sends MicroDuck to the right using the walking policy.#center](assets/decision-aisle-8x8.png)

MicroDuck reads 17 on the first chair and keeps looking for 13. The time-of-flight sensor provides an 8x8 depth estimation. The orange squares show nearby objects that count towards the obstacle check. In the shown frame, the bag triggers 21 zones, so MicroDuck checks the route to the right. The exact count can vary with the robot’s position and simulated sensor noise.

### Sit to read the second plaque

![A spectator’s shoes obscure the number while MicroDuck is standing. The controller requests a seated view, reads 12 and asks MicroDuck to stand again.#center](assets/decision-sit.png)

At the second chair, the spectator’s shoes block the standing view. When the reader can’t confirm two digits, the controller asks `robotd` to sit in place. From below the shoes, the camera gets five clear readings of 12. MicroDuck stands back up and continues because the seat does not match the target of 13.

### Reach seat 13

![The equipment case fills the central six rows and columns of the 8 × 8 depth grid. The controller checks each section of the right-hand detour. At the chair, five readings of 13 trigger the victory spin.#center](assets/decision-target-8x8.png)

In the frame shown, the taller equipment case triggers all 36 zones in the central 6 × 6 area that the controller checks. MicroDuck follows the same detour rule and passes on the right. At the third chair, five consecutive readings of 13 confirm the match and trigger a victory spin.

## What you've accomplished

You’ve combined motion, range measurements and number recognition in one application. Next, you'll look at the files involved and understand how this application works.
