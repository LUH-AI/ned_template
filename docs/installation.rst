Installation
============

The project needs Python 3.11 or newer. Install it into a virtual environment:

.. code-block:: bash

    git clone https://github.com/LUH-AI/ned_template.git
    cd ned_template
    python -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"

``pip install -e .`` installs only the runtime dependencies (including
`PyNiryo <https://github.com/NiryoRobotics/pyniryo>`_); the ``dev`` extra adds
testing, linting and documentation tools.

Check that PyNiryo is available:

.. code-block:: bash

    python -c "import pyniryo; print(pyniryo.__version__)"

PyNiryo talks to the robot software running on the Ned2. If commands fail with
errors about unknown commands, update the robot software with
`Niryo Studio <https://niryo.com/>`_.
