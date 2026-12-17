"""Smoke test for a Ned2: lift the arm, then open and close the gripper.

Run from the repository root (keep ~50 cm around the robot clear)::

    python examples/lift_and_grip.py --ip 10.10.10.10

The robot will:
    1. calibrate (if needed) and detect the mounted tool,
    2. move to its home pose,
    3. lift the end effector straight up by ``--lift`` metres,
    4. open, close and open the gripper again,
    5. return home and switch to learning mode (arm goes limp, safe to touch).
"""

import argparse
import logging
import time

from pyniryo import RobotAxis, ToolID

from ned_template.robot import connect, default_ip

GRIPPERS = {ToolID.GRIPPER_1, ToolID.GRIPPER_2, ToolID.GRIPPER_3}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--ip",
        default=default_ip(),
        help="Robot IP (default: $NED2_IP or 10.10.10.10, the hotspot IP)",
    )
    parser.add_argument(
        "--lift",
        type=float,
        default=0.08,
        help="How far to lift the arm along Z, in metres (default: 0.08)",
    )
    parser.add_argument(
        "--speed",
        type=int,
        default=50,
        help="Max arm velocity in percent (default: 50)",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    with connect(args.ip, max_velocity=args.speed) as robot:
        tool = robot.get_current_tool_id()
        print(f"Connected. Mounted tool: {tool.name}")

        print("Moving to home pose ...")
        robot.move_to_home_pose()
        print(f"  pose:   {robot.get_pose()}")

        print(f"Lifting the arm by {args.lift:.2f} m ...")
        robot.shift_pose(RobotAxis.Z, args.lift)
        print(f"  pose:   {robot.get_pose()}")
        print(f"  joints: {robot.get_joints()}")

        if tool in GRIPPERS:
            print("Opening gripper ...")
            robot.open_gripper()
            time.sleep(0.5)
            print("Closing gripper ...")
            robot.close_gripper()
            time.sleep(0.5)
            print("Opening gripper ...")
            robot.open_gripper()
        else:
            print(f"No gripper mounted ({tool.name}), skipping the gripper test.")

        print("Done, going back to sleep.")


if __name__ == "__main__":
    main()
