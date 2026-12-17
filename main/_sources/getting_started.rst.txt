Getting Started
===============

Ned is controlled from Python with `PyNiryo <https://github.com/NiryoRobotics/pyniryo>`_,
which this template installs for you. You need Python 3.11 or newer.

.. code-block:: bash

    git clone https://github.com/LUH-AI/ned_template.git
    cd ned_template
    python -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"

``pip install -e .`` installs only the runtime dependencies; the ``dev`` extra adds
testing, linting and documentation tools.

If you also want a graphical overview of the robot (and nicer demo interfacing),
download `Niryo Studio <https://niryo.com/>`_ separately from the Niryo site.

Once everything is installed, continue with :doc:`basic_usage/index`.
