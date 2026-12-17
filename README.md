# ned-template

[![PyPI Version](https://img.shields.io/pypi/v/ned_template.svg)](https://pypi.python.org/pypi/ned_template)
[![Test](https://github.com/theeimer/ned_template/actions/workflows/pytest.yaml/badge.svg)](https://github.com/theeimer/ned_template/actions/workflows/pytest.yaml)
[![Doc Status](https://github.com/theeimer/ned_template/actions/workflows/docs.yaml/badge.svg)](https://github.com/theeimer/ned_template/actions/workflows/docs.yaml)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Commitizen friendly](https://img.shields.io/badge/commitizen-friendly-brightgreen.svg)](http://commitizen.github.io/cz-cli/)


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

## Connecting to the robot

PyNiryo talks to the robot over TCP (port 40001), so your computer and the Ned2 only
need to be on the same network. Switch the robot on (switch on the back) and wait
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

Then, in Python:

```python
from ned_template.robot import connect

with connect("10.10.10.10") as robot:   # calibrates, detects the tool, limits speed to 50 %
    robot.move_to_home_pose()
    print(robot.get_pose())
# on exit: back home, learning mode on, connection closed
```

Set `export NED2_IP=<ip>` to change the default IP for all scripts.
See [docs/basic_usage/index.rst](docs/basic_usage/index.rst) for details and troubleshooting.

## Test example

With the robot connected, keep the space around it clear and run:

```bash
python examples/lift_and_grip.py --ip 10.10.10.10
```

The arm moves home, lifts 8 cm, opens/closes/opens the gripper, and goes back to sleep.
Options: `--lift <metres>`, `--speed <percent>`. Press the robot's emergency stop if
anything looks wrong.

Offline unit tests (no robot needed): `make test`.

## Credits

This package was created with Cookiecutter_ and the `audreyr/cookiecutter-pypackage`_ project template.

.. _Cookiecutter: https://github.com/audreyr/cookiecutter
.. _`audreyr/cookiecutter-pypackage`: https://github.com/audreyr/cookiecutter-pypackage
