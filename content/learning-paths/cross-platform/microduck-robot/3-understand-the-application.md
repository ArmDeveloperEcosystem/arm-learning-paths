---
title: Understand the MicroDuck search application
description: Trace how the controller uses RGB images and range measurements to choose a viewpoint, select a route and command the motion policies.
slug: inspect-the-readings
weight: 4
layout: learningpathall
---

## Inspection and number recognition at the first chair

The `search` loop in `~/microduck/mission.py` compares each seat number with the target, 13. MicroDuck starts at the first inspection point, so the loop calls `inspect` immediately. For each subsequent chair, it calls `navigate` before `inspect`.

```python
number = inspect(chair)
found = number == target
if found or robot.stopped:
    break
```

The `inspect` function calls `observe(chair)` while MicroDuck is standing. The `depth` flag determines whether `observe` checks the route ahead or reads the plaque.

```python
frame = robot.capture(label, depth=depth, **view)
if depth:
    value = route_blocked(frame, waypoint)
else:
    value = read_number(frame.rgb)
```

At the first chair, `depth` is `False`. The `else` branch passes the head camera’s RGB image to `read_number`.

The `Robot` interface in `robot.py` defines what `capture` returns. Its implementation, `ServiceRobot.capture` in `daemon.py`, calls `camera_frame` in `sensors.py`. This function requests an image from MicroDuck’s `mediad` service using the `media.frame` API method. The request uses JSON-RPC, a protocol for calling a named operation in another program. OpenCV converts the camera pixels to RGB and the application stores the image in `frame.rgb`.

In `perception.py`, OpenCV groups neighbouring bright pixels into shapes and resizes them to a common height. NumPy measures how closely each shape overlaps templates for 0–9. The reader needs two adjacent digits to return a seat number.

The `observe` function stores each reading in `samples` and accepts a number when the last five readings agree.

```python
if len(samples) >= 5 and value is not None and len(set(samples[-5:])) == 1:
    stable = value
    break
```

For seat 17, `set(samples[-5:])` contains just one value, `17`. The check for `value is not None` prevents five unreadable images from counting as a match. Repeated readings filter out occasional errors, although an unfamiliar typeface could still cause the same mistake five times.

## Navigating towards the second chair

The first plaque reads 17, so `navigate` calculates the route to the second chair. The `row_point` function in `row.py` returns the coordinates of a **waypoint**, a position along the route, in metres.

```python
START = (-1.80, 0.0)  # First inspection point, facing along the positive x-axis.
SPACING = 1.80
AISLE = -0.48  # Lateral offset from the inspection points.


def row_point(index, dx=0.0, dy=0.0):
    """Offset from the inspection point of a zero-based chair index."""
    x, y = START
    return x + index * SPACING + dx, y + dy
```

The first inspection point is `row_point(0)` at `(-1.8, 0)`. The next is `row_point(1)` at `(0, 0)`. To enter the aisle, MicroDuck first heads towards `row_point(0, dy=AISLE)`, 48 cm to its right. It then follows the row in four 45 cm sections.

### Check the path for obstacles

Before entering the aisle and before each section, `check_path` turns MicroDuck towards the proposed waypoint. For route checks, `depth` is `True`. In `sensors.py`, `depth_frame` subscribes to `tof.stream` on the time-of-flight service, `tofd`. It waits for a fresh `tof.frame`, checks the status of each zone and converts millimetres to metres.

In `perception.py`, `tof_blocked` checks the central 6 × 6 zones of the 8 × 8 grid. The lower rows point towards the floor, so their distance limits are shorter. The following lines count nearby returns up to 2 cm beyond the waypoint, subject to those limits.

```python
near = (samples > 0) & (samples < np.minimum(limits, distance + 0.02))
return bool(np.count_nonzero(near) >= 3)
```

Three or more nearby returns mean the path is blocked. The same five-reading rule now compares decisions. Five `False` values clear the way and five `True` values confirm a blockage. If the checks disagree or a measurement fails in the central area, MicroDuck stops.

### Navigate to a waypoint

If the path into the aisle is clear, `navigate` calls `robot.walk_to(*start, "Enter aisle")`.

In `daemon.py`, `ServiceRobot.walk_to` uses MicroDuck’s estimated position and heading to steer towards the waypoint. At each update, it calculates the remaining distance and the heading error, the angle between the direction MicroDuck faces and the direction of the waypoint.

If MicroDuck faces more than about 30° away from the waypoint, it turns in place. Once the heading error falls below that threshold, it walks forwards while correcting its heading. It slows down as it approaches the waypoint and stops when its estimated position is within about 5 cm of the destination.

`ServiceRobot.move` sends the movement and head commands through the MicroDuck API, then reads the next state update.

```python
self.api.send("move", vx=v, vy=lateral, vyaw=w)
self.api.send("head", head_pitch=pitch, head_yaw=yaw)
state = self.api.state()
```

The Python client adds the `robot.` prefix to each method name. `robot.move` sends forward speed, sideways speed and turn rate to `robotd`. For waypoint navigation, sideways speed stays at zero. The walking policy converts the commands and robot state into joint actions. `robot.head` sets the head angles.

At startup, the client calls `robot.subscribe` to receive `robot.state` updates at 50 Hz. The `odom` field in each update contains the position and heading estimated from joint and inertial measurements. `walk_to` uses that estimate to recalculate the distance and heading error for the next command.

## Detour around the bag

The first two sections are clear. At the third, the depth checks return `True`. The `navigate` function in `mission.py` checks whether the route to the right is clear.

```python
blocked = check_path(f"{label} ahead", (x, AISLE))
if blocked is None:
    return "inconclusive"
if blocked and allow_detour:
    right = (previous_x, RIGHT_BYPASS)
    blocked = check_path(f"{label} right", right)
    if blocked is not False:
        return "blocked" if blocked else "inconclusive"
    robot.walk_to(*right, "Detour to the right")
    outside = True
    detour = True
    route = "bypass"
```

`RIGHT_BYPASS` sets a fixed detour about 30 cm to the right of the aisle. Using `previous_x` keeps MicroDuck level with the last waypoint it reached. MicroDuck turns to check the route and only walks towards it if the depth check returns `False` (clear).

Once `outside` is `True`, MicroDuck checks the next section of the bypass, walks forward if it’s clear and turns to look back towards the aisle.

```python
if outside:
    forward = (x, RIGHT_BYPASS)
    blocked = check_path(f"{label} pass", forward)
    if blocked is not False:
        return "blocked" if blocked else "inconclusive"
    robot.walk_to(*forward, "Pass obstruction")
    blocked = check_path(f"{label} rejoin", (x, AISLE))
    if blocked is None:
        return "inconclusive"
    if blocked:
        continue
    outside = False
robot.walk_to(x, AISLE, "Follow aisle")
```

If the bag still blocks the return path, `continue` keeps MicroDuck on the bypass for another section. Once the path clears, it rejoins the aisle and checks the approach to the second chair. These checks happen between movements, so an obstacle that appears mid-step could go undetected.

### (Optional) Try moving the box and compare the routes

For an optional experiment, run these three scenes from `/lp` inside the container. Each places the same box in a different position. All three runs use the same controller and walking policy.

```bash
python mission.py box-early box off-path --no-video
```

In the terminal output, the first `ahead True` marks the section where MicroDuck detects the box. The next `rejoin False` means the path back to the aisle is clear. Neither message appears in the `off-path` scene because the box is outside the walking corridor.

![Recorded paths for three box placements. MicroDuck leaves the aisle at section 1 for box-early and section 3 for box. It stays in the aisle when the box is off the path.#center](assets/box-routes.png)

Compare your results with this run. The section numbers refer to the four 45 cm sections between inspection points.

| Scene | First blocked section | First clear return to the aisle | Route to the second chair |
| --- | --- | --- | --- |
| `box-early` | 1 | 2 | `bypass` |
| `box` | 3 | 4 | `bypass` |
| `off-path` | None | No detour needed | `direct` |

These scenes have two chairs and target seat 12. Check `routes["Second chair"]` in each result. The separate `route` field describes the trip to the third chair and shows `unused` here.

## Sit to read the second plaque

At the second chair, `inspect` repeats the standing check. The spectator’s shoes block the camera’s view of the digits.

![Two head-camera images from the same inspection point. The spectator’s shoes obscure the plaque while MicroDuck is standing. Both digits of 12 are visible when seated.#center](assets/standing-and-seated.png)

Five unreadable frames leave `number` set to `None`. With `TRY_SEATED_VIEW` enabled, `inspect` requests a lower viewpoint at any chair where it can’t confirm the number.

```python
if TRY_SEATED_VIEW:
    heights = postures[chair] = {"before_sit_m": robot.height}
    robot.sit(pitch=0.16, yaw=0.0)
    try:
        heights["seated_m"] = robot.height
        number = observe(f"{chair} - seated", pitch=0.16, yaw=0.0)
    finally:
        robot.stand()
```

Python decides when to sit. The sit/stand policy controls the movement. In `daemon.py`, `ServiceRobot.sit` sends a `robot.do` request to `robotd`.

```python
self.api.send("do", skill="sit_toggle")
```

The `sit_toggle` skill activates the sit/stand policy configured in `robotd.toml`. From the lower angle, the same reader confirms 12. The `finally` block calls `robot.stand()` even if the camera check raises an error. This sends the same toggle to get MicroDuck back on its feet.

If the seated view is also unreadable, `inspect` returns `None` and the search skips that chair. In this run, `inspect` returns 12. The target is 13, so MicroDuck continues to the third chair.

## Reach the third chair and celebrate

The equipment case triggers the same detour logic as the bag. MicroDuck checks the right-hand route and uses depth readings to decide when to rejoin the aisle. At the third chair, five readings of 13 make `found` true. The loop ends and `search` calls `robot.celebrate()`.

The `celebrate` method in `navigation.py` starts the spin by setting four successive headings in radians.

```python
for heading in (np.pi / 2, np.pi, -np.pi / 2, 0.0):
    self.turn(heading, "Victory spin!")
```

Each heading turns MicroDuck another quarter turn. After the spin, the controller moves the head from side to side. The celebration reuses the walking policy and head commands.

## Compare the estimated route with the simulation

The simulator records the actual trajectory alongside the estimates for evaluation. Small errors accumulate when a planted foot slips or when the robot turns.

![The solid turquoise line tracks MicroDuck’s position in MuJoCo. The dashed orange line tracks its estimate. A close-up shows the two paths separating around the equipment case.#center](assets/odometry.png)

The close-up shows the two paths separating as MicroDuck turns towards the third chair. The controller steers using the orange odometry estimate. The turquoise line shows the actual path recorded by MuJoCo.

From `/lp`, check the largest errors during your search, including the celebration.

```bash
python - <<'PYTHON'
import json
from pathlib import Path

result = json.loads(Path("runs/robotd/seat-13/result.json").read_text())
print("Maximum horizontal error (cm)", round(100 * result["max_position_error_m"], 1))
print("Maximum heading error (degrees)", round(result["max_heading_error_deg"], 3))
PYTHON
```

In one run, the largest horizontal error was 7.6 cm and the largest heading error was 0.036°. Your values can vary. A few centimetres can change which digits the camera sees when a shoe partly covers the plaque.

## Application files

Use this table to find the right files, when you want to change a particular part of the example.

| File | What it controls |
| --- | --- |
| `walk.py` | The introductory walking exercise and its speed command. |
| `mission.py` | The search rules, route selection and inspection sequence. |
| `robot.py` | The operations and sensor data the search expects from a robot. |
| `daemon.py` | Service startup, motion commands and position estimates. |
| `sensors.py` | Camera and depth requests through the MicroDuck API. |
| `perception.py` | Digit matching and obstacle detection. |
| `navigation.py` | Heading calculations, turns towards waypoints and the celebration. |
| `row.py` | Starting position, chair spacing and aisle coordinates. |
| `venue.py` | The simulated chairs, plaques, spectator and obstacles. |
| `simulation.py` | Scene execution, recorded observations and position errors. |
| `replay.py` | Rendering recorded poses and encoding MP4 replays. |

## Built-in options for comparison

The example already supports a few variations you can use as a starting point.

- **Seat search.** Use `--target` to change the seat number or set `TRY_SEATED_VIEW` to `False` in `mission.py` to skip sitting.
- **Visibility.** The `seat-18` and `hidden-final` scenes distinguish a different number from an unreadable one.
- **Navigation.** The `case-clear`, `seat-13` and `case-blocked` scenes give you a direct route, a detour and a blocked bypass on the way to the third chair.

## What you've learned

You’ve followed a camera reading through the MicroDuck API to a Python decision and a movement request. Next, you’ll consider options for extending and changing the example.
