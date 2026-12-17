# Examples

All examples need a reachable Ned2 (see the main README for how to connect).
Set the robot IP with `--ip` or `export NED2_IP=<ip>` (default: `10.10.10.10`, the hotspot IP).

| Script | What it does |
|--------|--------------|
| `lift_and_grip.py` | Smoke test: home pose, lift the arm 8 cm, open/close the gripper, back to sleep |

```bash
python examples/lift_and_grip.py --ip 10.10.10.10
```
