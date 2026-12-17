Basic Usage
===========

.. toctree::
   :hidden:
   :maxdepth: 2


Connecting to the Ned2
----------------------

PyNiryo sends commands to the robot over TCP on port ``40001``. All you need is
a network connection between your computer and the robot.

1. Switch the robot on with the switch on its back and wait about a minute until
   it has finished booting.
2. Connect your computer in one of these ways:

   ==================  ===============================================  =====================
   Mode                How                                              Robot IP
   ==================  ===============================================  =====================
   Hotspot (default)   Join the robot's Wi-Fi (``NiryoRobot ...``,      ``10.10.10.10``
                       default password ``niryorobot``)
   Ethernet            Cable directly between computer and robot        ``169.254.200.200``
   Shared Wi-Fi / LAN  Add the robot to a network in Niryo Studio       shown in Niryo Studio
                       (*Network settings*)
   ==================  ===============================================  =====================

   With the hotspot you lose your normal internet connection; for longer
   sessions, Ethernet or a shared network is more convenient. For a direct
   Ethernet link your computer needs an address in ``169.254.0.0/16``; most
   systems assign one automatically, otherwise set it by hand (e.g.
   ``169.254.200.1``, netmask ``255.255.0.0``).

3. Check that the robot is reachable:

   .. code-block:: bash

       ping 10.10.10.10
       nc -vz 10.10.10.10 40001

4. Connect from Python. :func:`ned_template.robot.connect` wraps
   :class:`pyniryo.NiryoRobot` and takes care of calibration, tool detection,
   a speed limit and closing the connection:

   .. code-block:: python

       from ned_template.robot import connect

       with connect("10.10.10.10") as robot:
           robot.move_to_home_pose()
           print(robot.get_joints())

   When the block finishes normally the arm returns home and switches to
   learning mode (motors relaxed). If an exception is raised the robot is not
   moved, only disconnected.

   The IP defaults to the ``NED2_IP`` environment variable, then to
   ``10.10.10.10``.

   Without the helper, plain PyNiryo looks like this:

   .. code-block:: python

       from pyniryo import NiryoRobot

       robot = NiryoRobot("10.10.10.10")
       robot.calibrate_auto()
       robot.update_tool()
       ...
       robot.close_connection()

Test example
------------

``examples/lift_and_grip.py`` checks that everything works: it moves home,
lifts the arm along Z, opens/closes the gripper and goes back to sleep.

.. code-block:: bash

    python examples/lift_and_grip.py --ip 10.10.10.10 --lift 0.08 --speed 50

Safety
------

* Keep the area around the arm clear before running a script.
* Know where the emergency stop button is.
* Start with a low speed (``max_velocity`` / ``--speed``) when trying new motions.
* Ned2 stops on collisions; after a collision, clear it and re-run the script.

Troubleshooting
---------------

``Unable to connect to the robot``
    Wrong IP or not on the same network. Check with ``ping`` and ``nc`` above.
    Make sure the robot has finished booting.
Robot does not move after connecting
    It may be in learning mode or need calibration; ``connect()`` calibrates
    automatically. Check Niryo Studio for hardware errors.
Gripper does not react
    The tool must be detected with ``robot.update_tool()`` (done by
    ``connect()``). ``robot.get_current_tool_id()`` should return a
    ``GRIPPER_*`` id.
