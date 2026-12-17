# Demos

All demos need a reachable Ned2 (see the main README for how to connect).
Set the robot IP with `--ip` or `export NED2_IP=<ip>` (default: `10.10.10.10`, the hotspot IP).

| Script | What it does |
|--------|--------------|
| `lift_and_grip.py` | Smoke test: home pose, lift the arm 8 cm, open/close the gripper, back to sleep |
| [`tic_tac_toe/`](tic_tac_toe/README.md) | Play tic-tac-toe against Ned with red/blue chips on a printed playmat (camera + vacuum pump or gripper) |
| [`tic_tac_toe/duel.py`](tic_tac_toe/README.md#robot-vs-robot-the-duel) | Two Neds (pump vs gripper) play tic-tac-toe against each other |

```bash
pip install -e ".[demos]"     # extra packages for the demos
python demos/lift_and_grip.py --ip 10.10.10.10
```
