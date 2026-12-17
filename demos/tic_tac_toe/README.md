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
```

## Files

| File | What it does |
|---|---|
| `play.py` | Robot game loop, setup mode |
| `game.py` | Rules and the 80/20 minimax player (no robot code) |
| `vision.py` | Finds the mat markers, reads cells and stock slots |
| `layout.py` | Mat geometry shared by the playmat and the vision code |
| `make_playmat.py` | Generates `playmat.pdf` / `playmat.png` |

Offline tests (no robot needed, including fully simulated games):
`pytest tests/test_tic_tac_toe.py`.
