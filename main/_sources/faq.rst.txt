Frequently Asked Questions
==========================

``Unable to connect to the robot``
    Wrong IP or not on the same network. Check with ``ping`` and ``nc`` as
    described in :doc:`basic_usage/connection`, and make sure the robot has
    finished booting.

The robot does not move after connecting
    It may be in learning mode or need calibration; ``robot_init.connect``
    calibrates automatically. Check Niryo Studio for hardware errors.

The gripper does not react
    The tool must be detected with ``robot.update_tool()`` (done by
    ``robot_init.connect``). ``robot.get_current_tool_id()`` should return a
    ``GRIPPER_*`` id.

Commands fail with errors about unknown commands
    The robot software is too old for this PyNiryo version. Update it with
    Niryo Studio.
