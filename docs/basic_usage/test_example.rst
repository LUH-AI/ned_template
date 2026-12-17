Test Example
============

``examples/lift_and_grip.py`` checks that everything works. With the robot
connected and the space around it clear, run:

.. code-block:: bash

    python examples/lift_and_grip.py --ip 10.10.10.10

The robot will:

#. calibrate (if needed) and detect the mounted tool,
#. move to its home pose,
#. lift the end effector straight up by 8 cm,
#. open, close and open the gripper again,
#. return home and switch to learning mode.

Options: ``--lift <metres>`` changes the lift height and ``--speed <percent>``
the maximum arm velocity (default 50 %). If no gripper is mounted, the gripper
part is skipped.
