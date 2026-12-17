Connecting to Ned
=================

PyNiryo sends commands to the robot over TCP on port ``40001``, so all you need
is a network connection between your computer and the robot. The easiest option
is an Ethernet cable.

Connection modes
----------------

==================  ===============================================  =====================
Mode                How                                              Robot IP
==================  ===============================================  =====================
Hotspot (default)   Join the robot's Wi-Fi (``NiryoRobot ...``,      ``10.10.10.10``
                    default password ``niryorobot``)
Ethernet            Cable directly between computer and robot        ``169.254.200.200``
Shared Wi-Fi / LAN  Add the robot to a network in Niryo Studio       shown in Niryo Studio
                    (*Network settings*)
==================  ===============================================  =====================

With the hotspot you lose your normal internet connection, so for longer
sessions Ethernet or a shared network is more convenient. For a direct Ethernet
link your computer needs an address in ``169.254.0.0/16``. Most systems assign
one automatically; otherwise set it by hand (e.g. ``169.254.200.1``, netmask
``255.255.0.0``).

Checking the connection
-----------------------

.. code-block:: bash

    ping 10.10.10.10
    nc -vz 10.10.10.10 40001     # the PyNiryo port must be open

Connecting from Python
----------------------

``robot_init.py`` in the repository root wraps :class:`pyniryo.NiryoRobot` and
takes care of calibration, tool detection, a speed limit and closing the
connection:

.. code-block:: python

    from robot_init import connect

    with connect("10.10.10.10") as robot:
        robot.move_to_home_pose()
        print(robot.get_joints())

When the block finishes normally, the arm returns home and switches to learning
mode. If an exception is raised, the robot is not moved, only disconnected.

The IP defaults to the ``NED2_IP`` environment variable, then to
``10.10.10.10``. Set ``export NED2_IP=<ip>`` to change it for all scripts.

Without the helper, plain PyNiryo looks like this:

.. code-block:: python

    from pyniryo import NiryoRobot

    robot = NiryoRobot("10.10.10.10")
    robot.calibrate_auto()
    robot.update_tool()
    ...
    robot.close_connection()
