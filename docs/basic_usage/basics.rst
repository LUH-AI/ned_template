Basics
======

Turning Ned on
--------------

Switch the robot on with the switch on its back and wait about a minute until it
has finished booting. Make sure the arm can move freely before you send any
commands: after powering on, Ned2 has to calibrate its motors, which moves the arm.

Safety
------

* Keep the area around the arm clear before running a script.
* Know where the emergency stop button is and press it if anything looks wrong.
* Start with a low speed when trying new motions (``max_velocity`` in
  ``robot_init.connect`` or ``--speed`` in the example script).
* Ned2 stops on collisions. After a collision, clear the obstacle and re-run
  your script.

Learning mode
-------------

In learning mode the motors are relaxed and you can move the arm by hand. Our
helper puts the robot into learning mode when a script finishes normally, so the
arm is left in a safe state.
