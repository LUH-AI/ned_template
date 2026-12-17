# Tic-tac-toe against Ned2

You play **red**, Ned plays **blue**, with real chips on a printed playmat. Ned watches
the board with its wrist camera and plays the best move 80 % of the time; otherwise it
plays a random move, so visitors can actually win.

This is a rework of Niryo's
[Vision Tic-Tac-Toe example](https://github.com/NiryoRobotics/ned_applications/tree/master/examples/Vision_Tic_Tac_Toe).
The code was written from scratch (theirs is GPL-3.0). Differences from Niryo's version:

- **Red/blue chips.** Your turn ends when a new red chip has been lying still in a cell
  for two camera frames, so you don't need the red "done" token, a button or arm nudging.
- **Controllable difficulty.** An exact 80/20 split between best and random moves
  instead of noise added to the scores.
- **Poor cameras.** Black-on-white playmat, white balance taken from the paper, and
  per-cell colour reading instead of blob detection.
- **Any tool.** It picks and places with the vacuum pump or a gripper, and resets the
  board itself after each game.

## What you need

- Ned2 with the wrist camera, and the **vacuum pump** (recommended for flat chips) or a
  gripper whose fingers open wider than a chip
- ~5 blue and ~5 red round chips, about 39 mm across and 7 mm high
- The playmat printed on matte paper: [`playmat.pdf`](playmat.pdf), A4 landscape.
  Print it at **100 % / actual size**, then check that the scale bar measures 100 mm.

## One-time setup

1. **Print and place the mat** in front of the robot with "ROBOT SIDE" facing Ned. Tape
   it down: if it moves, the robot will miss.
2. **Create the workspace in Niryo Studio.** Name it `tictactoe` and teach the four
   marker centres **in the order printed next to them (1, 2, 3, 4)**.
3. **Teach the camera position:**

   ```bash
   python demos/tic_tac_toe/play.py --setup
   ```

   The arm goes limp. Move it until the camera window shows all 4 markers and the mat
   width reads `good` (at least ~450 px), then press `s`. The position is stored in
   `config.yaml`.
4. **Put 5 blue chips** in the "robot's chips" area.

## Playing

```bash
python demos/tic_tac_toe/play.py           # you start, then you alternate
python demos/tic_tac_toe/play.py --show    # also show what Ned sees
```

- The LED ring is **green** while it's your turn, **blue** while Ned moves, and
  **orange** when something needs fixing; the terminal says what.
- After each game Ned puts its own chips back. You remove your red chips, and the next
  game starts by itself.
- Stop with `Ctrl+C`: Ned goes back to its rest position.

## Robot vs robot: the duel

Two Neds play each other: **Pumpy** (vacuum pump, blue) at the left edge and **Grippy**
(gripper, red) at the right edge of the A3 duel mat, each next to its own chip area.
They take turns, and only one arm is ever over the mat. The robot that isn't playing
first parks at its `rest_joints` (by default turned 90° away from the mat).

1. **Print [`playmat_duel.pdf`](playmat_duel.pdf)** on A3 at 100 %. Place the robots at
   the two short edges, facing each other across the mat.
2. **Put both robots on the same network** with different IPs, e.g. both joined to one
   Wi-Fi router via Niryo Studio. Their hotspots are separate networks, and both use the
   same default Ethernet address, so neither works for two robots.
3. **Teach the workspace on each robot** in Niryo Studio: `tictactoe`, markers 1→4 as
   printed. Both robots use the same marker order.
4. **Check that the rest pose is free space** next to each robot. Edit `rest_joints` in
   [`config_duel.yaml`](config_duel.yaml) if needed.
5. **Teach each camera position**, one robot at a time:

   ```bash
   python demos/tic_tac_toe/duel.py --setup 1 --ip1 <left robot IP>
   python demos/tic_tac_toe/duel.py --setup 2 --ip2 <right robot IP>
   ```

   The duel mat is wider, so the camera has to look from higher up. Aim for the
   `px/mm` reading to say `good`.
6. **Put 5 blue chips** on the left and **5 red chips** on the right, then start:

   ```bash
   python demos/tic_tac_toe/duel.py --ip1 <left IP> --ip2 <right IP>
   ```

   (or put the IPs into `config_duel.yaml`). After each game both robots put their
   chips back, and the next game starts with the other robot.

Each robot checks that it has its expected tool (`expected_tool`). With both at
`best_move_probability: 0.8`, about half the games have a winner; lower it for more
decisive games.

## Tuning

Everything is in [`config.yaml`](config.yaml):

| Problem | Change |
|---|---|
| Ned wins too often / too rarely | `best_move_probability` |
| Chips not detected, or detected in empty cells | run with `--show`, adjust `colors` HSV ranges or `min_chip_fraction`; `camera.saturation` / `brightness` |
| Suction cup / fingers too high or too low | `pick_height_offset` / `place_height_offset` (metres) |
| Bigger chips or paper | `playmat` section, then regenerate the mat |

Regenerate the playmat after changing its geometry:

```bash
python demos/tic_tac_toe/make_playmat.py              # A4
python demos/tic_tac_toe/make_playmat.py --paper A3
python demos/tic_tac_toe/make_playmat.py --config demos/tic_tac_toe/config_duel.yaml \
    --paper A3 --out demos/tic_tac_toe/playmat_duel
```

## Files

| File | What it does |
|---|---|
| `play.py` | Human vs robot game loop, setup mode |
| `duel.py` | Robot vs robot (pump vs gripper) |
| `game.py` | Rules and the 80/20 minimax player (no robot code) |
| `vision.py` | Finds the mat markers, reads cells and stock slots |
| `layout.py` | Mat geometry shared by the playmat and the vision code |
| `make_playmat.py` | Generates the playmats (`playmat*.pdf` / `.png`) |
| `config.yaml`, `config_duel.yaml` | Settings for the human game and the duel |

Offline tests (no robot needed, including fully simulated games):
`pytest tests/test_tic_tac_toe.py`.
