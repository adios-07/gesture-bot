# Gesture-Controlled Robot

No remote, no gamepad, no keyboard. Just wave at it. ✋

Hold your hand up to a webcam and the robot does what your fingers say: spread them to zoom
forward, pinch them to scoot back, tilt your hand to swing left or right. It's a bit like being
a Jedi, if the Force only worked on one small orange robot.

Built on ROS 2 Jazzy and Gazebo. A little four-wheeled robot rolls around a simulated world
while a webcam keeps an eye on your hand and turns your waving into driving.

---

## Demo

<!-- Demo video goes here, e.g. ![Driving the robot by hand](media/demo.gif) -->
> 🎥 *Demo video coming soon.*

---

## How it works

Out of everything your hand is doing, the robot only cares about two fingertips: your
**thumb** and your **middle finger**. That's the whole steering wheel.

- **Say hi first.** For the first three seconds, hold your hand up nice and relaxed and keep it
  still. The robot is getting to know you: how far apart your fingertips usually sit, what angle
  they rest at, and how shaky your hand naturally is (everyone's a little shaky, no judgement).
- **Spread to go, pinch to back up.** Open your fingers wider than your relaxed pose and the
  robot rolls forward. Pinch them together and it reverses. The bigger the gesture, the faster
  it goes.
- **Tilt to turn.** Rotate your hand like you're turning a tiny invisible steering wheel, and the
  robot turns with you.
- **Hide your hand to stop.** Pull your hand out of view and the robot stops right where it is.
  No hand, no driving.

Because everything is measured against *your* relaxed hand and *your* natural wobble, it doesn't
matter whether you're right up against the camera or leaning back in your chair, and a little
twitch won't send the robot flying across the room.

---

## Pipeline

```mermaid
flowchart TD
    W[Webcam] --> H[Hand Tracking<br/>MediaPipe]
    H --> P[Thumb + Middle<br/>Fingertips]
    P --> CAL[Calibration<br/>first 3 s]
    CAL --> G[Gesture to Speed]
    P --> G
    G --> V[/cmd_vel/]
    J[Joystick<br/>optional] --> V
    V --> DD[Wheel Controller]
    DD --> R([Robot in Gazebo])

    R -.wheel speeds.-> EKF[Position Estimate]
    R -.IMU.-> EKF

    classDef sense fill:#e3f2fd,stroke:#1565c0,color:#0d1b2a
    classDef think fill:#fff3e0,stroke:#ef6c00,color:#0d1b2a
    classDef act fill:#fce4ec,stroke:#c2185b,color:#0d1b2a
    class W,H,P sense
    class CAL,G,J think
    class V,DD,R,EKF act
```

Everything that wants to move the robot just talks to one place, `/cmd_vel`. That means the
gesture node and a joystick are interchangeable: the robot doesn't know or care which one is
driving.

---

## The blocks

| Block | What it does |
|---|---|
| **Hand Tracking** | MediaPipe finds the hand in each webcam frame and gives back 21 points on it. Only two of them are used here. |
| **Calibration** | Watches your relaxed hand for three seconds and remembers its usual fingertip spacing, angle, and how much they naturally shake. |
| **Gesture to Speed** | Compares each new frame to that neutral pose. Spacing becomes forward/backward speed, tilt becomes turning speed, and both are capped so a wild gesture can't send the robot flying. |
| **Joystick (optional)** | A gamepad can drive the same robot through the same channel. Hold the enable button to take over. |
| **Wheel Controller** | Turns "go this fast, turn this much" into individual speeds for the four wheels, like a tank: both sides forward to drive, opposite directions to spin. |
| **Robot in Gazebo** | A 30 cm, four-wheeled skid-steer robot with an IMU, running in a simulated empty world. |
| **Position Estimate** | Combines wheel speeds with the IMU to keep track of where the robot is and which way it's facing. |

---

## Running it

You'll need ROS 2 Jazzy, Gazebo (Harmonic) and a webcam.

```bash
# 1. Get the code into a ROS 2 workspace
cd ~/ros2_ws/src
git clone https://github.com/adios-07/gesture-bot.git gesture_bot

# 2. Install ROS dependencies
cd ~/ros2_ws
rosdep install --from-paths src --ignore-src -y

# 3. Put the hand-tracking packages in a virtual environment
#    (Ubuntu 24.04 won't let pip install into the system Python)
python3 -m venv myenv
./myenv/bin/pip install -r src/gesture_bot/requirements.txt

# 4. Build, then let ROS see the virtual environment's packages
colcon build --packages-select gesture_bot
source install/setup.bash
export PYTHONPATH=$PWD/myenv/lib/python3.12/site-packages:$PYTHONPATH

# 5. Launch the simulator and the gesture controller together
ros2 launch gesture_bot gesture_bringup.launch.py
```

If the gesture node dies with `No module named 'mediapipe'`, the `PYTHONPATH` line from step 4
wasn't run in this terminal.

A window showing your webcam feed will open. Hold your hand up, keep it still until the
"Calibrating" message disappears, then start driving.

Want to just drive with a gamepad? Launch the simulator on its own:

```bash
ros2 launch gesture_bot launch_sim.launch.py
```

---

## Repository layout

```
gesture_bot/
├── gesture_bot/ges_controller.py   # the webcam → driving commands node
├── launch/
│   ├── gesture_bringup.launch.py   # simulator + gesture control (start here)
│   ├── launch_sim.launch.py        # Gazebo, robot, controllers, joystick
│   ├── rsp.launch.py               # publishes the robot model
│   └── joystick.launch.py          # gamepad teleop
├── description/                    # robot model (body, wheels, IMU, ros2_control)
├── config/                         # wheel controller, position filter, joystick, Gazebo bridge
├── worlds/empty.world              # the simulated world
└── media/                          # demo footage
```

---

## Built with

ROS 2 Jazzy · Gazebo · `ros2_control` · `robot_localization` · MediaPipe Hands · OpenCV ·
Python and NumPy for the gesture node.

---

## Status

**Working in simulation:** hand tracking from a webcam, three-second calibration, driving and
turning by gesture, automatic stop when your hand leaves the frame, and joystick control as a
fallback.

**Rough edges / next up:**
- If you hold the joystick's enable button while a hand is in view, the two will fight over the
  robot. Proper priority between them isn't wired up yet.
- Calibration only happens once at startup. To recalibrate, restart the node.
- Real hardware: the code doesn't care whether the robot is simulated, but it hasn't been tried on
  a physical base yet.

---

## References

- F. Zhang et al., *MediaPipe Hands: On-device Real-time Hand Tracking*, CVPR Workshop on
  Computer Vision for AR/VR, 2020 — the hand tracker this project is built on.
- T. Moore, D. Stouch, *A Generalized Extended Kalman Filter Implementation for the Robot
  Operating System*, IAS-13, 2014 — the `robot_localization` package used for the position
  estimate.
- [ros2_control](https://control.ros.org/) and its `diff_drive_controller`, which handles the
  wheels.
- [Gazebo](https://gazebosim.org/) — the simulator.
