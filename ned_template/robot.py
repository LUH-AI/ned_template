"""Helpers for connecting to a Niryo Ned2 via PyNiryo."""
from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from contextlib import contextmanager

from pyniryo import NiryoRobot

logger = logging.getLogger(__name__)

#: IP of the robot when you are connected to its own Wi-Fi hotspot.
HOTSPOT_IP = "10.10.10.10"
#: IP of the robot when it is plugged directly into your computer by Ethernet.
ETHERNET_IP = "169.254.200.200"
#: Environment variable that overrides the default robot IP.
IP_ENV_VAR = "NED2_IP"


def default_ip() -> str:
    """Return the robot IP from ``$NED2_IP``, falling back to the hotspot IP."""
    return os.environ.get(IP_ENV_VAR, HOTSPOT_IP)


@contextmanager
def connect(
    ip: str | None = None,
    *,
    calibrate: bool = True,
    max_velocity: int | None = 50,
    sleep_on_exit: bool = True,
) -> Iterator[NiryoRobot]:
    """Connect to a Ned2 and make sure the connection is closed again.

    Example::

        with connect("10.10.10.10") as robot:
            robot.move_to_home_pose()

    Args:
        ip: Robot IP. Defaults to ``$NED2_IP`` or the hotspot IP ``10.10.10.10``.
        calibrate: Run the automatic calibration (no-op if already calibrated) and
            detect the mounted tool.
        max_velocity: Arm speed limit in percent (1-100). ``None`` keeps the
            robot's current setting.
        sleep_on_exit: Move back to home and enable learning mode before
            disconnecting, so the arm is left in a safe, relaxed state.

    Yields:
        The connected :class:`pyniryo.NiryoRobot`.
    """
    ip = ip or default_ip()
    logger.info("Connecting to Ned2 at %s ...", ip)
    robot = NiryoRobot(ip)
    try:
        if calibrate:
            robot.calibrate_auto()
            robot.update_tool()
        if max_velocity is not None:
            robot.set_arm_max_velocity(max_velocity)
        yield robot
        if sleep_on_exit:
            robot.go_to_sleep()
    finally:
        robot.close_connection()
