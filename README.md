# ned-template

[![Doc Status](https://github.com/theeimer/ned_template/actions/workflows/docs.yaml/badge.svg)](https://github.com/theeimer/ned_template/actions/workflows/docs.yaml)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)


Starter code for our helful Neds

- Free software: BSD license
- Documentation: https://ned-template.readthedocs.io.


Template for projects with the [Niryo Ned2](https://niryo.com/product/educational-desktop-robotic-arm/)
robot arm, controlled from Python via [PyNiryo](https://github.com/NiryoRobotics/pyniryo).

## Installation

Requires Python >= 3.11.

```bash
git clone https://github.com/LUH-AI/ned_template.git
cd ned_template
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"     # or just `pip install -e .` without dev tooling
```

This installs `pyniryo` along with the rest of the dependencies.

If you also want to use NiryoStudio for a better graphical overview of the robot (and for nicer demo interfacing), you need to download that separately from the Niryo site.

## Connecting to the Robot

PyNiryo talks to the robot over TCP (port 40001), so your computer and the Ned2 only
need to be on the same network. The easiest option is to use an ethernet cable. Switch the robot on (switch on the back) and wait
about a minute until it has finished booting, then pick one of:

| Mode | How | Robot IP |
|------|-----|----------|
| **Hotspot** (default) | Join the robot's own Wi-Fi (`NiryoRobot ...`, default password `niryorobot`) | `10.10.10.10` |
| **Ethernet** | Plug a cable directly between laptop and robot | `169.254.200.200` |
| **Shared Wi-Fi / LAN** | Connect the robot to a network in Niryo Studio (*Network settings*); read its IP there | as shown in Niryo Studio |

Check that the robot is reachable:

```bash
ping 10.10.10.10
nc -vz 10.10.10.10 40001     # PyNiryo port must be open
```
or directly use the `robot_init.py` script for this.

Set `export NED2_IP=<ip>` to change the default IP for all scripts.
See [docs/basic_usage/index.rst](docs/basic_usage/index.rst) for details and troubleshooting.

## Test Example

With the robot connected, keep the space around it clear and run:

```bash
python examples/lift_and_grip.py --ip 10.10.10.10
```

The arm moves home, lifts 8 cm, opens/closes/opens the gripper, and goes back to sleep.
Options: `--lift <metres>`, `--speed <percent>`. Press the robot's emergency stop if
anything looks wrong.

Offline unit tests (no robot needed): `make test`.