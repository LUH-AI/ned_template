Tic-Tac-Toe
===========

Visitors play **red**, Ned plays **blue**, with real chips (about 39 mm across and
7 mm high) on a printed playmat. Ned watches the board with its wrist camera. It
plays the best move 80 % of the time and a random move otherwise, so people can
win.

.. image:: https://raw.githubusercontent.com/LUH-AI/ned_template/main/demos/tic_tac_toe/playmat.png
   :width: 600
   :alt: The tic-tac-toe playmat

What you need
-------------

* Ned2 with the wrist camera and the **vacuum pump** (recommended for flat chips),
  or a gripper that opens wider than a chip
* about 5 blue and 5 red chips
* ``demos/tic_tac_toe/playmat.pdf`` printed on matte A4 paper at **100 % / actual
  size**; check that its scale bar measures 100 mm

The mat is black on white only, so the chips are the only coloured things the
camera sees. This keeps detection reliable with a poor camera.

Setup (once per location)
-------------------------

#. Tape the mat down in front of the robot, with "ROBOT SIDE" facing Ned.
#. In Niryo Studio, create a workspace named ``tictactoe`` by teaching the four
   marker centres **in the order printed next to them**.
#. Teach the camera position. The arm goes limp: move it until all four markers
   are visible and the mat width reads ``good``, then press ``s``:

   .. code-block:: bash

       python demos/tic_tac_toe/play.py --setup

#. Put 5 blue chips into the "robot's chips" area.

Playing
-------

.. code-block:: bash

    python demos/tic_tac_toe/play.py            # visitor starts, then alternate
    python demos/tic_tac_toe/play.py --show     # with a live view of what Ned sees

The LED ring is green while it is the visitor's turn, blue while Ned moves and
orange when something needs fixing (the terminal says what). Ned detects a move
once a new red chip has lain still for two camera frames. After each game Ned
puts its chips back and waits until the red chips are removed. Stop with
``Ctrl+C``.

Tuning
------

All settings are in ``demos/tic_tac_toe/config.yaml``:

* ``best_move_probability``: how strong Ned plays (``1.0`` = unbeatable).
* ``colors`` / ``min_chip_fraction`` / ``camera``: colour detection. Use
  ``--show`` to see the colour masks while adjusting.
* ``pick_height_offset`` / ``place_height_offset``: tool height when picking
  and placing, in metres.
* ``playmat``: mat geometry. Afterwards, regenerate the mat with
  ``python demos/tic_tac_toe/make_playmat.py`` (``--paper A3`` for larger
  cells).

The demo is a from-scratch rework of Niryo's
`Vision Tic-Tac-Toe <https://github.com/NiryoRobotics/ned_applications/tree/master/examples/Vision_Tic_Tac_Toe>`_
example.
